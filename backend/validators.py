import hashlib
import os
import re
import phonenumbers
from phonenumbers import NumberParseException

# Country-specific phone digit lengths and passport regex rules
COUNTRY_RULES = {
    "IN": {
        "name": "India",
        "dial": "+91",
        "min_digits": 10,
        "max_digits": 10,
        "national_regex": r"^[6-9]\d{9}$",
        "passport_regex": r"^[A-Z][0-9]{7}$",
        "passport_hint": "1 uppercase letter followed by 7 digits",
    },
    "US": {
        "name": "United States",
        "dial": "+1",
        "min_digits": 10,
        "max_digits": 10,
        "national_regex": r"^[2-9]\d{9}$",
        "passport_regex": r"^[A-Z0-9]{9}$",
        "passport_hint": "Exact 9 alphanumeric characters",
    },
    "GB": {
        "name": "United Kingdom",
        "dial": "+44",
        "min_digits": 10,
        "max_digits": 10,
        "national_regex": r"^7\d{9}$",
        "passport_regex": r"^[0-9]{9}$",
        "passport_hint": "Exact 9 digits",
    },
    "AE": {
        "name": "United Arab Emirates",
        "dial": "+971",
        "min_digits": 9,
        "max_digits": 9,
        "national_regex": r"^5\d{8}$",
        "passport_regex": r"^[A-Z0-9]{7,9}$",
        "passport_hint": "7 to 9 alphanumeric characters",
    },
    "CA": {
        "name": "Canada",
        "dial": "+1",
        "min_digits": 10,
        "max_digits": 10,
        "national_regex": r"^[2-9]\d{9}$",
        "passport_regex": r"^[A-Z]{2}[0-9]{6}$",
        "passport_hint": "2 uppercase letters followed by 6 digits",
    },
    "AU": {
        "name": "Australia",
        "dial": "+61",
        "min_digits": 9,
        "max_digits": 9,
        "national_regex": r"^4\d{8}$",
        "passport_regex": r"^[A-Z]{1,2}[0-9]{7}$",
        "passport_hint": "1-2 uppercase letters followed by 7 digits",
    },
    "SG": {
        "name": "Singapore",
        "dial": "+65",
        "min_digits": 8,
        "max_digits": 8,
        "national_regex": r"^[89]\d{7}$",
        "passport_regex": r"^[A-Z][0-9]{7}[A-Z]$",
        "passport_hint": "Letter + 7 digits + Letter (9 characters)",
    },
    "DE": {
        "name": "Germany",
        "dial": "+49",
        "min_digits": 10,
        "max_digits": 11,
        "national_regex": r"^1\d{9,10}$",
        "passport_regex": r"^[A-Z0-9]{9}$",
        "passport_hint": "Exact 9 alphanumeric characters",
    },
    "FR": {
        "name": "France",
        "dial": "+33",
        "min_digits": 9,
        "max_digits": 9,
        "national_regex": r"^[67]\d{8}$",
        "passport_regex": r"^[0-9]{2}[A-Z]{2}[0-9]{5}$",
        "passport_hint": "2 digits + 2 uppercase letters + 5 digits",
    },
    "JP": {
        "name": "Japan",
        "dial": "+81",
        "min_digits": 10,
        "max_digits": 10,
        "national_regex": r"^[789]0\d{8}$",
        "passport_regex": r"^[A-Z]{2}[0-9]{7}$",
        "passport_hint": "2 uppercase letters followed by 7 digits",
    },
    "SA": {
        "name": "Saudi Arabia",
        "dial": "+966",
        "min_digits": 9,
        "max_digits": 9,
        "national_regex": r"^5\d{8}$",
        "passport_regex": r"^[A-Z][0-9]{8}$",
        "passport_hint": "1 uppercase letter followed by 8 digits",
    },
    "NP": {
        "name": "Nepal",
        "dial": "+977",
        "min_digits": 10,
        "max_digits": 10,
        "national_regex": r"^9[78]\d{8}$",
        "passport_regex": r"^[0-9]{8}$",
        "passport_hint": "Exact 8 digits",
    },
    "BT": {
        "name": "Bhutan",
        "dial": "+975",
        "min_digits": 8,
        "max_digits": 8,
        "national_regex": r"^[17]\d{7}$",
        "passport_regex": r"^[A-Z0-9]{8,9}$",
        "passport_hint": "8 to 9 alphanumeric characters",
    },
    "LK": {
        "name": "Sri Lanka",
        "dial": "+94",
        "min_digits": 9,
        "max_digits": 9,
        "national_regex": r"^7\d{8}$",
        "passport_regex": r"^[A-Z][0-9]{7}$",
        "passport_hint": "1 uppercase letter followed by 7 digits",
    },
    "BD": {
        "name": "Bangladesh",
        "dial": "+880",
        "min_digits": 10,
        "max_digits": 10,
        "national_regex": r"^1\d{9}$",
        "passport_regex": r"^[A-Z]{1,2}[0-9]{7}$",
        "passport_hint": "1-2 uppercase letters followed by 7 digits",
    },
}

NAME_TO_ISO = {v["name"].lower(): k for k, v in COUNTRY_RULES.items()}

VERHOEFF_D = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
    [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
    [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
    [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
    [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
    [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
]

VERHOEFF_P = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
    [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
    [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
    [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
]


def validate_verhoeff(num_str: str) -> bool:
    """Validates 12-digit Indian Aadhaar format (cannot start with 0/1) and Verhoeff checksum."""
    clean = re.sub(r"\s+", "", num_str or "")
    if not re.match(r"^[2-9]\d{11}$", clean):
        return False
    c = 0
    for idx, ch in enumerate(reversed(clean)):
        c = VERHOEFF_D[c][VERHOEFF_P[idx % 8][int(ch)]]
    return c == 0


def mask_id_number(id_type: str, raw: str) -> str:
    """Returns masked representation so full sensitive IDs are never stored or displayed."""
    clean = re.sub(r"\s+", "", (raw or "")).upper()
    if len(clean) <= 4:
        return "****"
    if id_type == "aadhaar":
        return f"XXXX XXXX {clean[-4:]}"
    return ("*" * (len(clean) - 4)) + clean[-4:]


def hash_id_number(id_type: str, raw: str) -> str:
    """Salted SHA-256 hash used strictly for duplicate detection without storing raw IDs."""
    salt = os.environ.get("JWT_SECRET_KEY", "pwp-python-tourist-salt")
    clean = re.sub(r"\s+", "", (raw or "")).upper()
    digest_input = f"{salt}:{id_type.lower()}:{clean}".encode("utf-8")
    return hashlib.sha256(digest_input).hexdigest()


def validate_phone_strict(phone_input: str, country_iso: str | None = None) -> str:
    """
    Validates a national or international phone number against libphonenumber metadata.
    Returns normalized E.164 string (e.g., '+919876543210') or raises ValueError.
    """
    raw = (phone_input or "").strip()
    region = (country_iso or "").strip().upper()
    if region not in phonenumbers.SUPPORTED_REGIONS:
        raise ValueError("Select a valid phone country.")

    if raw.startswith("+"):
        if not re.fullmatch(r"\+[0-9\s().-]+", raw):
            raise ValueError("Enter a phone number using digits and a valid country code.")
    else:
        if not raw.isdigit():
            raise ValueError("Enter a phone number using digits only.")
        if region == "IN" and not re.fullmatch(r"[6-9]\d{9}", raw):
            raise ValueError(
                "Enter a valid 10-digit Indian mobile number starting with 6-9."
            )

    try:
        parsed = phonenumbers.parse(raw, None if raw.startswith("+") else region)
    except NumberParseException as exc:
        raise ValueError("Enter a valid phone number for the selected country.") from exc

    if not phonenumbers.is_valid_number_for_region(parsed, region):
        raise ValueError("Phone number is not valid for the selected country.")

    if region == "IN":
        national_digits = str(parsed.national_number)
        if not re.fullmatch(r"[6-9]\d{9}", national_digits):
            raise ValueError(
                "Enter a valid 10-digit Indian mobile number starting with 6-9."
            )

    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)


def validate_email_strict(email: str) -> str:
    clean = (email or "").strip().lower()
    if not re.match(r"^[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}$", clean):
        raise ValueError("Please enter a valid email address.")
    return clean


def validate_gov_id(nationality: str, id_type: str, raw_id: str) -> tuple[str, str]:
    """
    Validates Aadhaar, country-specific Passport, Driving Licence, or Voter ID.
    Returns (masked_id, salted_hash) and discards the raw identifier.
    """
    nat = (nationality or "India").strip()
    t = (id_type or "passport").strip().lower()
    clean = re.sub(r"\s+", "", (raw_id or "")).upper()

    if not clean:
        raise ValueError("Government ID / Passport number is required.")

    iso = NAME_TO_ISO.get(nat.lower(), "IN" if nat.lower() == "india" else None)

    if t == "aadhaar":
        if nat.lower() != "india":
            raise ValueError("Aadhaar is only valid for Indian nationals.")
        if not validate_verhoeff(clean):
            raise ValueError("Invalid 12-digit Aadhaar number (checksum or leading digit failed).")
    elif t == "passport":
        if iso and iso in COUNTRY_RULES:
            rule = COUNTRY_RULES[iso]
            if not re.match(rule["passport_regex"], clean):
                raise ValueError(f"Invalid {rule['name']} Passport: {rule['passport_hint']}.")
        else:
            if not re.match(r"^[A-Z0-9]{6,12}$", clean):
                raise ValueError("Foreign passport must be 6 to 12 alphanumeric characters.")
    elif t == "driving_licence":
        if not re.match(r"^[A-Z]{2}[0-9]{2}[0-9]{11}$", clean):
            raise ValueError("Invalid Indian Driving Licence format (expected 15 alphanumeric chars).")
    elif t == "voter_id":
        if not re.match(r"^[A-Z]{3}[0-9]{7}$", clean):
            raise ValueError("Invalid Voter ID format (expected 3 letters + 7 digits).")
    else:
        raise ValueError("Unsupported ID proof type.")

    return mask_id_number(t, clean), hash_id_number(t, clean)