import hashlib
import uuid
from datetime import datetime, time, timezone

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import FileResponse

from auth import issue_token, make_qr_base64, verify_token
from blockchain import web3_client
from database import get_conn
from models import (
    OTPInitiateIn,
    OTPResendIn,
    OTPVerifyIn,
    TouristOut,
    TouristRegister,
)
from otp_service import (
    assert_both_verified,
    consume_otp_session,
    initiate_dual_otp,
    resend_single_otp,
    verify_single_otp,
)
from rules_pdf import build_application_pdf, generate_rules_content
from validators import (
    validate_email_strict,
    validate_gov_id,
    validate_phone_strict,
)

router = APIRouter(prefix="/api", tags=["tourist-id"])


def _data_hash(tourist_id: str, name: str, phone: str, trip_start: datetime, trip_end: datetime) -> str:
    raw = f"{tourist_id}|{name}|{phone}|{trip_start}|{trip_end}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _check_duplicates(conn, phone_e164: str, email: str, id_hash: str) -> None:
    dup_phone = conn.execute(
        "SELECT id FROM tourists WHERE phone = ? AND status = 'active'", (phone_e164,)
    ).fetchone()
    if dup_phone:
        raise HTTPException(409, "This mobile number is already registered with an active Tourist Digital ID.")

    dup_email = conn.execute(
        "SELECT id FROM tourists WHERE lower(email) = ? AND status = 'active'", (email.lower(),)
    ).fetchone()
    if dup_email:
        raise HTTPException(409, "This email address is already registered with an active Tourist Digital ID.")

    if id_hash:
        dup_id = conn.execute(
            "SELECT id FROM tourists WHERE id_hash = ? AND status = 'active'", (id_hash,)
        ).fetchone()
        if dup_id:
            raise HTTPException(409, "This Government ID / Passport is already linked to an active Tourist Digital ID.")


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("/otp/initiate")
def otp_initiate(payload: OTPInitiateIn, request: Request):
    try:
        phone_e164 = validate_phone_strict(payload.phone, payload.country_iso)
        clean_email = validate_email_strict(payload.email)
        _, id_hash = validate_gov_id(payload.nationality, payload.id_type, payload.id_number)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    with get_conn() as conn:
        _check_duplicates(conn, phone_e164, clean_email, id_hash)
        try:
            result = initiate_dual_otp(
                conn, phone_e164, clean_email, payload.name.strip(), _client_ip(request)
            )
        except ValueError as exc:
            raise HTTPException(429, str(exc)) from exc

    result["normalized_phone"] = phone_e164
    result["normalized_email"] = clean_email
    return result


@router.post("/otp/verify")
def otp_verify(payload: OTPVerifyIn, request: Request):
    with get_conn() as conn:
        try:
            return verify_single_otp(
                conn,
                payload.session_id,
                payload.channel,
                payload.target,
                payload.code,
                _client_ip(request),
            )
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc


@router.post("/otp/resend")
def otp_resend(payload: OTPResendIn, request: Request):
    with get_conn() as conn:
        try:
            return resend_single_otp(
                conn,
                payload.session_id,
                payload.channel,
                payload.target,
                payload.name,
                _client_ip(request),
            )
        except ValueError as exc:
            raise HTTPException(429, str(exc)) from exc


@router.post("/register", response_model=TouristOut)
def register_tourist(payload: TouristRegister):
    trip_start_dt = datetime.combine(payload.trip_start, time.min, tzinfo=timezone.utc)
    trip_end_dt = datetime.combine(payload.trip_end, time.max, tzinfo=timezone.utc)

    if payload.trip_end < payload.trip_start:
        raise HTTPException(422, "Departure date cannot be before Arrival date.")

    try:
        phone_e164 = validate_phone_strict(payload.phone, payload.country_iso)
        clean_email = validate_email_strict(payload.email)
        id_masked, id_hash = validate_gov_id(
            payload.nationality or "India",
            payload.id_type or "passport",
            payload.id_number or "",
        )
        emergency_e164 = (
            validate_phone_strict(payload.emergency_contact_phone, payload.emergency_country_iso)
            if payload.emergency_contact_phone
            else None
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    with get_conn() as conn:
        try:
            assert_both_verified(conn, payload.otp_session_id, phone_e164, clean_email)
        except ValueError as exc:
            raise HTTPException(403, str(exc)) from exc

        _check_duplicates(conn, phone_e164, clean_email, id_hash)

        tourist_id = str(uuid.uuid4())
        token = issue_token(tourist_id, trip_start_dt, trip_end_dt)
        qr_b64 = make_qr_base64(token)
        data_hash = _data_hash(tourist_id, payload.name.strip(), phone_e164, trip_start_dt, trip_end_dt)

        onchain_tx_hash = None
        if web3_client.is_configured():
            try:
                onchain_tx_hash = web3_client.issue_onchain(
                    tourist_id,
                    int(trip_start_dt.timestamp()),
                    int(trip_end_dt.timestamp()),
                    data_hash,
                )
            except Exception as exc:
                print(f"[blockchain] on-chain issuance fallback to signed JWT: {exc}")

        conn.execute(
            """INSERT INTO tourists (
                   id, name, phone, email, dob, nationality, id_type, id_masked, id_hash,
                   accommodation, itinerary, emergency_contact_name, emergency_contact_phone,
                   trip_start, trip_end, phone_verified, email_verified, status,
                   created_at, onchain_tx_hash, data_hash
               )
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 1, 'active', ?, ?, ?)""",
            (
                tourist_id,
                payload.name.strip(),
                phone_e164,
                clean_email,
                payload.dob.isoformat() if payload.dob else None,
                payload.nationality,
                payload.id_type,
                id_masked,
                id_hash,
                payload.accommodation,
                payload.itinerary,
                payload.emergency_contact_name,
                emergency_e164,
                trip_start_dt.isoformat(),
                trip_end_dt.isoformat(),
                datetime.now(timezone.utc).isoformat(),
                onchain_tx_hash,
                data_hash,
            ),
        )
        try:
            consume_otp_session(conn, payload.otp_session_id)
        except ValueError as exc:
            raise HTTPException(403, str(exc)) from exc

    return TouristOut(
        id=tourist_id,
        name=payload.name.strip(),
        phone=phone_e164,
        email=clean_email,
        nationality=payload.nationality,
        id_type=payload.id_type,
        id_masked=id_masked,
        itinerary=payload.itinerary,
        accommodation=payload.accommodation,
        emergency_contact_name=payload.emergency_contact_name,
        emergency_contact_phone=emergency_e164,
        trip_start=trip_start_dt,
        trip_end=trip_end_dt,
        phone_verified=True,
        email_verified=True,
        token=token,
        qr_code_base64=qr_b64,
        onchain_tx_hash=onchain_tx_hash,
    )


def _authorized_tourist(tourist_id: str, authorization: str | None) -> tuple[dict, str]:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "A valid Tourist Digital ID token is required.")
    token = authorization[7:].strip()
    token_payload = verify_token(token)
    if not token_payload or token_payload.get("sub") != tourist_id:
        raise HTTPException(401, "This Digital ID token does not match the requested report.")

    with get_conn() as conn:
        row = conn.execute(
            """SELECT id, name, phone, email, dob, nationality, id_type, id_masked,
                      itinerary, accommodation, emergency_contact_name,
                      emergency_contact_phone, trip_start, trip_end
               FROM tourists WHERE id = ? AND status = 'active'""",
            (tourist_id,),
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Tourist record not found.")
    return dict(row), token


@router.get("/application-report/{tourist_id}")
def application_report(tourist_id: str, authorization: str | None = Header(default=None)):
    tourist, _ = _authorized_tourist(tourist_id, authorization)
    rules, generation_mode = generate_rules_content(tourist)
    tourist["reference"] = f"TSM-2026-{tourist_id[:8].upper()}"
    return {
        "reference": tourist["reference"],
        "generation_mode": generation_mode,
        "applicant": {
            "name": tourist["name"],
            "phone": tourist["phone"],
            "email": tourist["email"],
            "nationality": tourist["nationality"],
            "id_type": tourist["id_type"],
            "id_masked": tourist["id_masked"],
            "trip_start": tourist["trip_start"],
            "trip_end": tourist["trip_end"],
            "itinerary": tourist["itinerary"],
        },
        "rules": rules,
    }


@router.get("/application-pdf/{tourist_id}")
def application_pdf(tourist_id: str, authorization: str | None = Header(default=None)):
    tourist, token = _authorized_tourist(tourist_id, authorization)
    pdf_path = build_application_pdf(tourist, make_qr_base64(token))
    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=pdf_path.name,
    )


@router.get("/verify/{token}")
def verify_id(token: str):
    payload = verify_token(token)
    if payload is None:
        raise HTTPException(401, "Invalid or expired Digital ID")

    with get_conn() as conn:
        row = conn.execute(
            """SELECT id, name, phone, email, nationality, id_type, id_masked,
                      itinerary, accommodation, trip_start, trip_end,
                      phone_verified, email_verified, status, onchain_tx_hash
               FROM tourists WHERE id = ?""",
            (payload["sub"],),
        ).fetchone()

    if row is None:
        raise HTTPException(404, "Tourist not found")

    result = dict(row)
    onchain_status = None
    if web3_client.is_configured():
        try:
            onchain_status = web3_client.is_valid_onchain(payload["sub"])
        except Exception as exc:
            print(f"[blockchain] on-chain verification check failed: {exc}")

    result["onchain_verified"] = onchain_status
    return result