from datetime import date, datetime, timedelta, timezone
import re

from pydantic import BaseModel, Field, field_validator, model_validator

from validators import validate_phone_strict


class OTPInitiateIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    phone: str = Field(..., min_length=7, max_length=20)
    country_iso: str = Field(default="IN", min_length=2, max_length=3)
    email: str = Field(..., min_length=5, max_length=150)
    nationality: str = Field(default="India", min_length=2, max_length=80)
    id_type: str = Field(default="aadhaar")
    id_number: str = Field(..., min_length=4, max_length=30)

    @model_validator(mode="after")
    def normalize_phone(self):
        self.phone = validate_phone_strict(self.phone, self.country_iso)
        return self


class OTPVerifyIn(BaseModel):
    session_id: str = Field(..., min_length=10, max_length=64)
    channel: str = Field(..., pattern="^(phone|email)$")
    target: str = Field(..., min_length=4, max_length=150)
    code: str = Field(..., pattern=r"^\d{6}$")


class OTPResendIn(BaseModel):
    session_id: str = Field(..., min_length=10, max_length=64)
    channel: str = Field(..., pattern="^(phone|email)$")
    target: str = Field(..., min_length=4, max_length=150)
    name: str = Field(default="Tourist", max_length=100)


class TouristRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    phone: str = Field(..., min_length=7, max_length=20)
    country_iso: str | None = "IN"
    email: str = Field(..., min_length=5, max_length=150)
    dob: date | None = None
    nationality: str | None = "India"
    id_type: str | None = "passport"
    id_number: str | None = None
    accommodation: str | None = None
    itinerary: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = Field(default=None, min_length=7, max_length=30)
    emergency_country_iso: str | None = "IN"
    trip_start: date
    trip_end: date
    otp_session_id: str = Field(..., min_length=10, max_length=64)

    @field_validator("dob", mode="before")
    @classmethod
    def validate_dob(cls, value):
        if value in (None, ""):
            return None
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("Date of birth must use a valid 4-digit YYYY-MM-DD year.")
        try:
            parsed = date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Enter a real Date of Birth; 4-digit year is required.") from exc

        today = datetime.now(timezone.utc).date()
        minimum = date(1900, 1, 1)
        if parsed < minimum:
            raise ValueError("Date of Birth cannot be before 1900-01-01.")
        if parsed > today:
            raise ValueError("Date of Birth cannot be in the future.")
        if parsed == today:
            raise ValueError("Date of Birth age must be greater than 0.")
        return parsed

    @field_validator("trip_start", "trip_end", mode="before")
    @classmethod
    def validate_trip_date_shape(cls, value):
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("Use a valid date with a 4-digit YYYY-MM-DD year.")
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("Enter a real calendar date with a 4-digit year.") from exc

    @field_validator("trip_start", mode="before")
    @classmethod
    def reject_past_arrival_before_other_validation(cls, value):
        if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            try:
                arrival = date.fromisoformat(value)
            except ValueError:
                return value
            if arrival < date.today():
                raise ValueError("Arrival date cannot be in the past.")
        elif isinstance(value, date):
            if value < date.today():
                raise ValueError("Arrival date cannot be in the past.")
        return value

    @field_validator("trip_start", mode="after")
    @classmethod
    def validate_arrival_is_not_past(cls, value):
        today = date.today()
        if value < today:
            raise ValueError("Arrival date cannot be in the past.")
        return value

    @model_validator(mode="after")
    def validate_trip_dates(self):
        today = date.today()
        arrival_max = today + timedelta(days=365 * 2)

        if self.trip_start < today:
            raise ValueError("Arrival date cannot be in the past.")
        if self.trip_start > arrival_max:
            raise ValueError("Arrival date cannot be more than 2 years from today.")
        if self.trip_end < self.trip_start:
            raise ValueError("Departure date cannot be before Arrival date.")
        if self.trip_end > self.trip_start + timedelta(days=365):
            raise ValueError("Trip length cannot exceed 1 year.")
        if self.dob is not None:
            age = self.trip_start.year - self.dob.year - (
                (self.trip_start.month, self.trip_start.day)
                < (self.dob.month, self.dob.day)
            )
            if age <= 0:
                raise ValueError("Date of Birth age must be greater than 0.")
        return self

    @model_validator(mode="after")
    def normalize_registration_phones(self):
        today = date.today()
        if self.trip_start < today:
            raise ValueError("Arrival date cannot be in the past.")
        self.phone = validate_phone_strict(self.phone, self.country_iso)
        if not self.emergency_contact_phone:
            raise ValueError("Emergency contact phone number is required.")
        self.emergency_contact_phone = validate_phone_strict(
            self.emergency_contact_phone, self.emergency_country_iso
        )
        if self.phone == self.emergency_contact_phone:
            raise ValueError(
                "Emergency contact must be different from your mobile number."
            )
        return self


class TouristOut(BaseModel):
    id: str
    name: str
    phone: str
    email: str | None = None
    nationality: str | None = None
    id_type: str | None = None
    id_masked: str | None = None
    itinerary: str | None = None
    accommodation: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    trip_start: datetime
    trip_end: datetime
    phone_verified: bool = True
    email_verified: bool = True
    token: str
    qr_code_base64: str
    onchain_tx_hash: str | None = None


class LocationPing(BaseModel):
    tourist_id: str
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)


class GeofenceResult(BaseModel):
    inside_risk_zone: bool
    zone_name: str | None = None
    risk_level: str | None = None
    alert_created: bool = False
    sms_guidance: str | None = None
    sms_status: str | None = None


class AlertOut(BaseModel):
    id: int
    tourist_id: str
    alert_type: str
    reason: str
    lat: float | None
    lng: float | None
    created_at: str
    resolved: bool


class SOSRequest(BaseModel):
    tourist_id: str
    service: str = Field(..., pattern="^(police|ambulance|fire|helpline)$")
    lat: float
    lng: float


class OfficerLogin(BaseModel):
    badge_id: str
    password: str


class RiskZoneIn(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    radius_m: float = Field(..., gt=0, le=50_000)
    risk_level: str = Field(..., pattern="^(high|medium)$")
    sms_guidance: str = Field(..., min_length=10, max_length=500)


class IncidentReportIn(BaseModel):
    tourist_id: str | None = None
    reporter_name: str | None = None
    reporter_phone: str | None = None
    category: str = Field(..., pattern="^(theft|harassment|medical|scam|other)$")
    description: str = Field(..., min_length=5, max_length=2000)
    lat: float | None = None
    lng: float | None = None


class DemoScenarioIn(BaseModel):
    scenario: str = Field(..., min_length=3, max_length=40)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)