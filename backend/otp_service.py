"""Dual-channel OTP issuance and verification."""

import hashlib
import hmac
import os
import secrets
import smtplib
import ssl
import uuid
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

OTP_TTL = timedelta(minutes=5)
SESSION_TTL = timedelta(minutes=30)
RESEND_COOLDOWN = timedelta(seconds=30)
RATE_WINDOW = timedelta(minutes=15)
RATE_LIMIT = 3
FAILURE_LOCK = timedelta(minutes=15)
MAX_ATTEMPTS = 3


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.isoformat()


def _parse(value: str | None) -> datetime | None:
    if not value:
        return None
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _secret() -> bytes:
    return os.environ.get("JWT_SECRET_KEY", "dev-only-otp-secret").encode("utf-8")


def _identity_hash(value: str) -> str:
    return hmac.new(_secret(), value.encode("utf-8"), hashlib.sha256).hexdigest()


def _otp_hash(session_id: str, channel: str, target: str, code: str) -> str:
    message = f"{session_id}:{channel}:{target}:{code}".encode("utf-8")
    return hmac.new(_secret(), message, hashlib.sha256).hexdigest()


def _is_production() -> bool:
    return os.environ.get("APP_ENV", "development").strip().lower() in {"prod", "production"}


def _check_block(conn, scope: str, identity: str, now: datetime) -> None:
    row = conn.execute(
        "SELECT blocked_until FROM otp_rate_limits WHERE scope = ? AND identity_hash = ?",
        (scope, _identity_hash(identity)),
    ).fetchone()
    blocked_until = _parse(row["blocked_until"]) if row else None
    if blocked_until and blocked_until > now:
        raise ValueError("Too many attempts. Please wait 15 minutes before trying again.")


def _consume_rate(conn, scope: str, identity: str, now: datetime, limit: int = RATE_LIMIT) -> None:
    identity_hash = _identity_hash(identity)
    row = conn.execute(
        """SELECT window_started_at, request_count, blocked_until
           FROM otp_rate_limits WHERE scope = ? AND identity_hash = ?""",
        (scope, identity_hash),
    ).fetchone()

    blocked_until = _parse(row["blocked_until"]) if row else None
    if blocked_until and blocked_until > now:
        raise ValueError("Too many OTP requests. Please wait 15 minutes and try again.")

    window_start = _parse(row["window_started_at"]) if row else None
    if not window_start or now - window_start >= RATE_WINDOW:
        conn.execute(
            """INSERT OR REPLACE INTO otp_rate_limits
               (scope, identity_hash, window_started_at, request_count, blocked_until)
               VALUES (?, ?, ?, 1, NULL)""",
            (scope, identity_hash, _iso(now)),
        )
        return

    if row["request_count"] >= limit:
        conn.execute(
            """UPDATE otp_rate_limits SET blocked_until = ?
               WHERE scope = ? AND identity_hash = ?""",
            (_iso(now + FAILURE_LOCK), scope, identity_hash),
        )
        raise ValueError("Too many OTP requests. Please wait 15 minutes and try again.")

    conn.execute(
        """UPDATE otp_rate_limits SET request_count = request_count + 1
           WHERE scope = ? AND identity_hash = ?""",
        (scope, identity_hash),
    )


def _record_failure(conn, channel: str, target: str, ip_address: str | None, now: datetime) -> None:
    identities = [(f"failed_{channel}", target)]
    if ip_address:
        identities.append(("failed_ip", ip_address))

    for scope, identity in identities:
        identity_hash = _identity_hash(identity)
        row = conn.execute(
            """SELECT window_started_at, request_count
               FROM otp_rate_limits WHERE scope = ? AND identity_hash = ?""",
            (scope, identity_hash),
        ).fetchone()

        if not row or now - (_parse(row["window_started_at"]) or now) >= RATE_WINDOW:
            conn.execute(
                """INSERT OR REPLACE INTO otp_rate_limits
                   (scope, identity_hash, window_started_at, request_count, blocked_until)
                   VALUES (?, ?, ?, 1, NULL)""",
                (scope, identity_hash, _iso(now)),
            )
            continue

        attempts = row["request_count"] + 1
        blocked_until = _iso(now + FAILURE_LOCK) if attempts >= MAX_ATTEMPTS else None
        conn.execute(
            """UPDATE otp_rate_limits
               SET request_count = ?, blocked_until = ?
               WHERE scope = ? AND identity_hash = ?""",
            (attempts, blocked_until, scope, identity_hash),
        )


def _clear_failures(conn, channel: str, target: str, ip_address: str | None) -> None:
    identities = [(f"failed_{channel}", target)]
    if ip_address:
        identities.append(("failed_ip", ip_address))
    for scope, identity in identities:
        conn.execute(
            "DELETE FROM otp_rate_limits WHERE scope = ? AND identity_hash = ?",
            (scope, _identity_hash(identity)),
        )


def _delivery_configured(channel: str) -> bool:
    if channel == "phone":
        return all(os.environ.get(key) for key in ("TWILIO_SID", "TWILIO_TOKEN", "TWILIO_FROM"))
    return all(os.environ.get(key) for key in ("SMTP_EMAIL", "SMTP_APP_PASSWORD"))


def _deliver(channel: str, target: str, name: str, code: str) -> dict:
    if not _delivery_configured(channel):
        if _is_production():
            return {"mode": "unavailable", "message": "Delivery is not configured for this channel."}
        label = "phone" if channel == "phone" else "email"
        print(f"[OTP-DEV] {label} target ending {target[-4:]} code={code}")
        return {"mode": "demo", "demo_otp": code, "message": "Demo OTP: use the code shown here."}

    try:
        if channel == "phone":
            from twilio.rest import Client

            client = Client(os.environ["TWILIO_SID"], os.environ["TWILIO_TOKEN"])
            client.messages.create(
                body=f"Your Tourist Safety verification code is {code}. It expires in 5 minutes.",
                from_=os.environ["TWILIO_FROM"],
                to=target,
            )
        else:
            message = EmailMessage()
            message["Subject"] = "Your Tourist Safety verification code"
            message["From"] = os.environ["SMTP_EMAIL"]
            message["To"] = target
            message.set_content(
                f"Hello {name},\n\nYour verification code is {code}. "
                "It expires in 5 minutes. Do not share it with anyone."
            )
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context, timeout=15) as server:
                server.login(os.environ["SMTP_EMAIL"], os.environ["SMTP_APP_PASSWORD"])
                server.send_message(message)
        return {"mode": "sent", "message": "Verification code sent."}
    except Exception as exc:
        print(f"[OTP] {channel} delivery failed: {type(exc).__name__}")
        return {"mode": "failed", "message": "Could not send the code. Check delivery settings and resend."}


def _new_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def initiate_dual_otp(conn, phone: str, email: str, name: str, ip_address: str | None = None) -> dict:
    now = _now()
    _check_block(conn, "failed_phone", phone, now)
    _check_block(conn, "failed_email", email.lower(), now)
    if ip_address:
        _check_block(conn, "failed_ip", ip_address, now)

    _consume_rate(conn, "initiate_phone", phone, now)
    _consume_rate(conn, "initiate_email", email.lower(), now)
    if ip_address:
        _consume_rate(conn, "initiate_ip", ip_address, now)

    session_id = str(uuid.uuid4())
    phone_code = _new_code()
    email_code = _new_code()
    conn.execute(
        """INSERT INTO otp_sessions (
               session_id, phone, email, applicant_name, phone_otp_hash, email_otp_hash,
               phone_expires_at, email_expires_at, phone_sent_at, email_sent_at,
               created_at, expires_at, ip_hash
           ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            session_id,
            phone,
            email.lower(),
            name,
            _otp_hash(session_id, "phone", phone, phone_code),
            _otp_hash(session_id, "email", email.lower(), email_code),
            _iso(now + OTP_TTL),
            _iso(now + OTP_TTL),
            _iso(now),
            _iso(now),
            _iso(now),
            _iso(now + SESSION_TTL),
            _identity_hash(ip_address) if ip_address else None,
        ),
    )

    return {
        "session_id": session_id,
        "normalized_phone": phone,
        "normalized_email": email.lower(),
        "expires_in": int(OTP_TTL.total_seconds()),
        "resend_after": int(RESEND_COOLDOWN.total_seconds()),
        "delivery": {
            "phone": _deliver("phone", phone, name, phone_code),
            "email": _deliver("email", email.lower(), name, email_code),
        },
    }


def verify_single_otp(
    conn,
    session_id: str,
    channel: str,
    target: str,
    code: str,
    ip_address: str | None = None,
) -> dict:
    now = _now()
    row = conn.execute("SELECT * FROM otp_sessions WHERE session_id = ?", (session_id,)).fetchone()
    if not row:
        raise ValueError("This verification session was not found. Start registration again.")

    locked_until = _parse(row["locked_until"])
    if locked_until and locked_until > now:
        raise ValueError("Too many incorrect codes. This verification session is temporarily locked.")

    if _parse(row["expires_at"]) <= now:
        raise ValueError("This verification session expired. Start registration again.")

    expected_target = row["phone"] if channel == "phone" else row["email"]
    normalized_target = target.strip() if channel == "phone" else target.strip().lower()
    if normalized_target != expected_target:
        raise ValueError("The phone or email does not match this verification session.")

    verified_column = f"{channel}_verified"
    if row[verified_column]:
        return {"verified": True, "channel": channel, "message": "This channel is already verified."}

    expires_at = _parse(row[f"{channel}_expires_at"])
    if not expires_at or expires_at <= now:
        raise ValueError("This code expired. Request a new code.")

    attempts_column = f"{channel}_attempts"
    attempts = row[attempts_column] + 1
    actual_hash = _otp_hash(session_id, channel, expected_target, code)
    expected_hash = row[f"{channel}_otp_hash"]
    if not hmac.compare_digest(actual_hash, expected_hash):
        locked_until_value = _iso(now + FAILURE_LOCK) if attempts >= MAX_ATTEMPTS else None
        conn.execute(
            f"""UPDATE otp_sessions SET {attempts_column} = ?, locked_until = ?
                WHERE session_id = ?""",
            (attempts, locked_until_value, session_id),
        )
        _record_failure(conn, channel, expected_target, ip_address, now)
        if attempts >= MAX_ATTEMPTS:
            raise ValueError("Incorrect code. Three attempts used; this session is locked for 15 minutes.")
        raise ValueError(f"Incorrect code. {MAX_ATTEMPTS - attempts} attempt(s) remaining.")

    conn.execute(
        f"UPDATE otp_sessions SET {verified_column} = 1 WHERE session_id = ?",
        (session_id,),
    )
    _clear_failures(conn, channel, expected_target, ip_address)
    return {"verified": True, "channel": channel, "message": f"{channel.title()} verified."}


def resend_single_otp(
    conn,
    session_id: str,
    channel: str,
    target: str,
    name: str = "Tourist",
    ip_address: str | None = None,
) -> dict:
    now = _now()
    row = conn.execute("SELECT * FROM otp_sessions WHERE session_id = ?", (session_id,)).fetchone()
    if not row:
        raise ValueError("This verification session was not found. Start registration again.")
    if _parse(row["expires_at"]) <= now:
        raise ValueError("This verification session expired. Start registration again.")
    if row["locked_until"] and _parse(row["locked_until"]) > now:
        raise ValueError("This verification session is temporarily locked.")

    expected_target = row["phone"] if channel == "phone" else row["email"]
    normalized_target = target.strip() if channel == "phone" else target.strip().lower()
    if normalized_target != expected_target:
        raise ValueError("The phone or email does not match this verification session.")
    if row[f"{channel}_verified"]:
        raise ValueError(f"{channel.title()} is already verified.")

    last_sent_at = _parse(row[f"{channel}_sent_at"])
    if last_sent_at and now - last_sent_at < RESEND_COOLDOWN:
        seconds_left = int((RESEND_COOLDOWN - (now - last_sent_at)).total_seconds())
        raise ValueError(f"Please wait {max(seconds_left, 1)} seconds before requesting another code.")

    _check_block(conn, "failed_phone" if channel == "phone" else "failed_email", expected_target, now)
    _consume_rate(conn, f"resend_{channel}", expected_target, now, limit=6)
    if ip_address:
        _consume_rate(conn, f"resend_ip_{channel}", ip_address, now, limit=6)

    code = _new_code()
    conn.execute(
        f"""UPDATE otp_sessions
            SET {channel}_otp_hash = ?, {channel}_expires_at = ?,
                {channel}_sent_at = ?, {channel}_attempts = 0, locked_until = NULL
            WHERE session_id = ?""",
        (
            _otp_hash(session_id, channel, expected_target, code),
            _iso(now + OTP_TTL),
            _iso(now),
            session_id,
        ),
    )
    delivery = _deliver(channel, expected_target, name or row["applicant_name"], code)
    return {
        "channel": channel,
        "expires_in": int(OTP_TTL.total_seconds()),
        "resend_after": int(RESEND_COOLDOWN.total_seconds()),
        "delivery": delivery,
    }


def assert_both_verified(conn, session_id: str, phone: str, email: str) -> None:
    row = conn.execute("SELECT * FROM otp_sessions WHERE session_id = ?", (session_id,)).fetchone()
    if not row:
        raise ValueError("OTP verification session was not found.")
    if _parse(row["expires_at"]) <= _now():
        raise ValueError("OTP verification session expired. Please verify both channels again.")
    if row["consumed_at"]:
        raise ValueError("This verified session has already been used.")
    if row["phone"] != phone or row["email"] != email.lower():
        raise ValueError("Verified phone and email do not match the registration details.")
    if not row["phone_verified"] or not row["email_verified"]:
        raise ValueError("Verify both your phone number and email before registration.")


def consume_otp_session(conn, session_id: str) -> None:
    cursor = conn.execute(
        """UPDATE otp_sessions SET consumed_at = ?
           WHERE session_id = ? AND consumed_at IS NULL
             AND phone_verified = 1 AND email_verified = 1""",
        (_iso(_now()), session_id),
    )
    if cursor.rowcount != 1:
        raise ValueError("This verified session was already used. Start registration again.")
