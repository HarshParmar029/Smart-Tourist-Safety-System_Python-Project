import sqlite3
from datetime import date, timedelta

import pytest
import warnings
import joblib
from fastapi import HTTPException
from pydantic import ValidationError

import database
from database import SCHEMA
from models import OTPInitiateIn, OTPVerifyIn, TouristRegister
from otp_service import assert_both_verified, initiate_dual_otp, verify_single_otp
from routers.tourist_id import register_tourist
from validators import validate_email_strict, validate_gov_id, validate_phone_strict, validate_verhoeff


@pytest.fixture
def conn():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.executescript(SCHEMA)
    yield connection
    connection.close()


def _initiate(conn, monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("JWT_SECRET_KEY", "unit-test-secret")
    for key in ("TWILIO_SID", "TWILIO_TOKEN", "TWILIO_FROM", "SMTP_EMAIL", "SMTP_APP_PASSWORD"):
        monkeypatch.delenv(key, raising=False)
    return initiate_dual_otp(
        conn,
        "+919876543210",
        "tourist@example.com",
        "Demo Tourist",
        "127.0.0.1",
    )


def test_phone_and_aadhaar_validators():
    assert validate_phone_strict("9876543210", "IN") == "+919876543210"
    assert validate_verhoeff("234567890124")
    assert not validate_verhoeff("134567890124")

    with pytest.raises(ValueError, match="starting with 6-9"):
        validate_phone_strict("5123456789", "IN")


@pytest.mark.parametrize(
    "phone,country",
    [
        ("98765432101", "IN"),
        ("987654321", "IN"),
        ("9876543210987654321098765", "IN"),
        ("98AB543210", "IN"),
        ("987 654 3210", "IN"),
        ("5123456789", "IN"),
        ("", "IN"),
        ("+9184013578541111111", "IN"),
        ("+14155552671", "IN"),
    ],
)
def test_strict_phone_validation_rejects_invalid_numbers(phone, country):
    with pytest.raises(ValueError):
        validate_phone_strict(phone, country)


def test_phone_validation_normalizes_valid_india_and_us_numbers():
    assert validate_phone_strict("9876543210", "IN") == "+919876543210"
    assert validate_phone_strict("+1 415 555 2671", "US") == "+14155552671"

    initiated = OTPInitiateIn(
        name="Demo Tourist",
        phone="4155552671",
        country_iso="US",
        email="tourist@example.com",
        nationality="United States",
        id_type="passport",
        id_number="A1234567",
    )
    assert initiated.phone == "+14155552671"


def test_registration_rejects_same_mobile_and_emergency_phone():
    today = date.today()
    with pytest.raises(ValidationError, match="Emergency contact must be different"):
        TouristRegister(
            name="Demo Tourist",
            phone="9876543210",
            country_iso="IN",
            email="tourist@example.com",
            emergency_contact_phone="+919876543210",
            emergency_country_iso="IN",
            trip_start=(today + timedelta(days=1)).isoformat(),
            trip_end=(today + timedelta(days=2)).isoformat(),
            otp_session_id="a" * 36,
        )


def test_dual_otp_registration_stores_both_numbers_as_e164(tmp_path, monkeypatch):
    database.DB_PATH = tmp_path / "phone-registration.sqlite"
    database.init_db()
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("JWT_SECRET_KEY", "unit-test-secret")
    for key in ("CHAIN_RPC_URL", "CHAIN_PRIVATE_KEY", "CHAIN_CONTRACT_ADDRESS"):
        monkeypatch.delenv(key, raising=False)

    with database.get_conn() as conn:
        otp = initiate_dual_otp(
            conn,
            "+919876543210",
            "tourist@example.com",
            "Demo Tourist",
            "127.0.0.1",
        )
        for channel, target in (
            ("phone", "+919876543210"),
            ("email", "tourist@example.com"),
        ):
            verify_single_otp(
                conn,
                otp["session_id"],
                channel,
                target,
                otp["delivery"][channel]["demo_otp"],
                "127.0.0.1",
            )

    today = date.today()
    payload = TouristRegister(
        name="Demo Tourist",
        phone="9876543210",
        country_iso="IN",
        email="tourist@example.com",
        nationality="India",
        id_type="passport",
        id_number="A1234567",
        emergency_contact_name="Emergency Contact",
        emergency_contact_phone="9876543211",
        emergency_country_iso="IN",
        trip_start=(today + timedelta(days=1)).isoformat(),
        trip_end=(today + timedelta(days=5)).isoformat(),
        otp_session_id=otp["session_id"],
    )
    tourist = register_tourist(payload)

    assert tourist.phone == "+919876543210"
    assert tourist.emergency_contact_phone == "+919876543211"
    with database.get_conn() as conn:
        row = conn.execute(
            "SELECT phone, emergency_contact_phone FROM tourists WHERE id = ?",
            (tourist.id,),
        ).fetchone()
    assert row["phone"] == "+919876543210"
    assert row["emergency_contact_phone"] == "+919876543211"


def test_dual_otp_is_hashed_and_both_channels_are_required(conn, monkeypatch):
    result = _initiate(conn, monkeypatch)
    session = conn.execute(
        "SELECT * FROM otp_sessions WHERE session_id = ?", (result["session_id"],)
    ).fetchone()

    assert result["delivery"]["phone"]["mode"] == "demo"
    assert result["delivery"]["email"]["mode"] == "demo"
    assert result["delivery"]["phone"]["demo_otp"] not in session["phone_otp_hash"]
    assert result["delivery"]["email"]["demo_otp"] not in session["email_otp_hash"]
    with pytest.raises(ValueError, match="both"):
        assert_both_verified(conn, result["session_id"], "+919876543210", "tourist@example.com")

    for channel, target in (
        ("phone", "+919876543210"),
        ("email", "tourist@example.com"),
    ):
        verified = verify_single_otp(
            conn,
            result["session_id"],
            channel,
            target,
            result["delivery"][channel]["demo_otp"],
            "127.0.0.1",
        )
        assert verified["verified"] is True

    assert_both_verified(conn, result["session_id"], "+919876543210", "tourist@example.com")


def test_three_wrong_codes_lock_verification_session(conn, monkeypatch):
    result = _initiate(conn, monkeypatch)
    correct = result["delivery"]["phone"]["demo_otp"]
    wrong_code = "000000" if correct != "000000" else "111111"

    for _ in range(3):
        with pytest.raises(ValueError, match="Incorrect code"):
            verify_single_otp(
                conn,
                result["session_id"],
                "phone",
                "+919876543210",
                wrong_code,
                "127.0.0.1",
            )

    with pytest.raises(ValueError, match="locked"):
        verify_single_otp(
            conn,
            result["session_id"],
            "phone",
            "+919876543210",
            correct,
            "127.0.0.1",
        )


def test_production_mode_never_returns_or_logs_demo_codes(conn, monkeypatch, capsys):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "unit-test-secret")
    for key in ("TWILIO_SID", "TWILIO_TOKEN", "TWILIO_FROM", "SMTP_EMAIL", "SMTP_APP_PASSWORD"):
        monkeypatch.delenv(key, raising=False)

    result = initiate_dual_otp(
        conn,
        "+919876543210",
        "tourist@example.com",
        "Demo Tourist",
        "127.0.0.1",
    )

    assert result["delivery"]["phone"]["mode"] == "unavailable"
    assert result["delivery"]["email"]["mode"] == "unavailable"
    assert "demo_otp" not in result["delivery"]["phone"]
    assert "demo_otp" not in result["delivery"]["email"]
    assert "code=" not in capsys.readouterr().out


def test_otp_schema_accepts_only_six_digits():
    with pytest.raises(ValueError):
        OTPVerifyIn(
            session_id="a" * 36,
            channel="phone",
            target="+919876543210",
            code="12AB56",
        )


def test_registration_rejects_departure_before_arrival():
    today = date.today()
    arrival = today + timedelta(days=10)
    departure = arrival - timedelta(days=1)
    with pytest.raises(ValidationError) as error:
        TouristRegister(
            name="Demo Tourist",
            phone="+919876543210",
            country_iso="IN",
            email="tourist@example.com",
            id_type="passport",
            id_number="A1234567",
            emergency_contact_phone="9876543211",
            emergency_country_iso="IN",
            trip_start=arrival.isoformat(),
            trip_end=departure.isoformat(),
            otp_session_id="a" * 36,
        )
    assert "Departure date" in str(error.value)


def test_strict_calendar_date_and_trip_range_validation():
    for invalid in ("222222-11-21", "0000-11-21", "2026-02-31", "", "2026-11", "2026-13-01"):
        with pytest.raises(ValidationError):
            TouristRegister(
                name="Demo Tourist",
                phone="+919876543210",
                email="tourist@example.com",
                trip_start=invalid,
                trip_end="2026-12-01",
                otp_session_id="a" * 36,
            )

    today = date.today()
    with pytest.raises(ValidationError, match="past"):
        TouristRegister(
            name="Demo Tourist",
            phone="+919876543210",
            emergency_contact_phone="+919876543211",
            email="tourist@example.com",
            trip_start=(today - timedelta(days=1)).isoformat(),
            trip_end=today.isoformat(),
            otp_session_id="a" * 36,
        )

    with pytest.raises(ValidationError, match="1 year"):
        TouristRegister(
            name="Demo Tourist",
            phone="+919876543210",
            email="tourist@example.com",
            trip_start=today.isoformat(),
            trip_end=(today + timedelta(days=366)).isoformat(),
            otp_session_id="a" * 36,
        )


def test_valid_registration_dates_are_accepted():
    today = date.today()
    arrival = today + timedelta(days=10)
    departure = arrival + timedelta(days=5)
    payload = TouristRegister(
        name="Demo Tourist",
        phone="+919876543210",
        email="tourist@example.com",
        dob="2000-01-01",
        nationality="India",
        id_type="passport",
        id_number="A1234567",
        emergency_contact_phone="9876543211",
        emergency_country_iso="IN",
        trip_start=arrival.isoformat(),
        trip_end=departure.isoformat(),
        otp_session_id="a" * 36,
    )
    assert payload.dob == date(2000, 1, 1)
    assert payload.trip_start == arrival
    assert payload.trip_end == departure


def test_dob_phone_email_and_id_edge_cases():
    today = date.today()
    with pytest.raises(ValidationError, match="Date of Birth"):
        TouristRegister(
            name="Demo Tourist",
            phone="+919876543210",
            email="tourist@example.com",
            dob=(today + timedelta(days=1)).isoformat(),
            trip_start=(today + timedelta(days=1)).isoformat(),
            trip_end=(today + timedelta(days=2)).isoformat(),
            otp_session_id="a" * 36,
        )

    with pytest.raises(ValidationError):
        TouristRegister(
            name="Demo Tourist",
            phone="+919876543210",
            email="tourist@example.com",
            dob="222222-11-21",
            trip_start=(today + timedelta(days=1)).isoformat(),
            trip_end=(today + timedelta(days=2)).isoformat(),
            otp_session_id="a" * 36,
        )

    with pytest.raises(ValueError):
        validate_phone_strict("1234567890", "IN")
    with pytest.raises(ValueError):
        validate_phone_strict("987654321", "IN")
    with pytest.raises(ValueError):
        validate_email_strict("invalid@")
    with pytest.raises(ValueError):
        validate_gov_id("India", "passport", "A12")


def test_model_loads_without_inconsistent_version_warning():
    model_path = __import__("pathlib").Path(__file__).parent.parent / "ml" / "model.joblib"
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        model = joblib.load(model_path)

    inconsistent = [
        warning
        for warning in caught
        if "InconsistentVersionWarning" in warning.category.__name__
    ]
    assert not inconsistent
    assert model.predict([[10, 15, 8, 0.6, 0]])[0] in (-1, 1)
