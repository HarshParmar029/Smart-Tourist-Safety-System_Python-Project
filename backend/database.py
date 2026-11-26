"""SQLite database setup for the Tourist Safety System."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent / "tourist_safety.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS tourists (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT,
    dob TEXT,
    nationality TEXT,
    id_type TEXT,
    id_masked TEXT,
    id_hash TEXT,
    accommodation TEXT,
    itinerary TEXT,
    emergency_contact_name TEXT,
    emergency_contact_phone TEXT,
    trip_start TEXT NOT NULL,
    trip_end TEXT NOT NULL,
    phone_verified INTEGER NOT NULL DEFAULT 0,
    email_verified INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL,
    onchain_tx_hash TEXT,
    data_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS locations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tourist_id TEXT NOT NULL REFERENCES tourists(id),
    lat REAL NOT NULL,
    lng REAL NOT NULL,
    recorded_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tourist_id TEXT NOT NULL REFERENCES tourists(id),
    alert_type TEXT NOT NULL,
    reason TEXT NOT NULL,
    lat REAL,
    lng REAL,
    created_at TEXT NOT NULL,
    resolved INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS risk_zones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    lat REAL NOT NULL,
    lng REAL NOT NULL,
    radius_m REAL NOT NULL,
    risk_level TEXT NOT NULL DEFAULT 'medium',
    sms_guidance TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS officers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    badge_id TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS incident_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tourist_id TEXT REFERENCES tourists(id),
    reporter_name TEXT,
    reporter_phone TEXT,
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    lat REAL,
    lng REAL,
    created_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open'
);

CREATE TABLE IF NOT EXISTS otp_sessions (
    session_id TEXT PRIMARY KEY,
    phone TEXT NOT NULL,
    email TEXT NOT NULL,
    applicant_name TEXT NOT NULL,
    phone_otp_hash TEXT NOT NULL,
    email_otp_hash TEXT NOT NULL,
    phone_verified INTEGER NOT NULL DEFAULT 0,
    email_verified INTEGER NOT NULL DEFAULT 0,
    phone_expires_at TEXT NOT NULL,
    email_expires_at TEXT NOT NULL,
    phone_attempts INTEGER NOT NULL DEFAULT 0,
    email_attempts INTEGER NOT NULL DEFAULT 0,
    phone_sent_at TEXT NOT NULL,
    email_sent_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    ip_hash TEXT,
    locked_until TEXT,
    consumed_at TEXT
);

CREATE TABLE IF NOT EXISTS otp_rate_limits (
    scope TEXT NOT NULL,
    identity_hash TEXT NOT NULL,
    window_started_at TEXT NOT NULL,
    request_count INTEGER NOT NULL DEFAULT 0,
    blocked_until TEXT,
    PRIMARY KEY (scope, identity_hash)
);

CREATE INDEX IF NOT EXISTS idx_locations_tourist ON locations(tourist_id);
CREATE INDEX IF NOT EXISTS idx_alerts_tourist ON alerts(tourist_id);
CREATE INDEX IF NOT EXISTS idx_otp_sessions_phone ON otp_sessions(phone, created_at);
CREATE INDEX IF NOT EXISTS idx_otp_sessions_email ON otp_sessions(email, created_at);
"""

TOURIST_MIGRATIONS = {
    "email": "TEXT",
    "dob": "TEXT",
    "id_type": "TEXT",
    "id_masked": "TEXT",
    "id_hash": "TEXT",
    "accommodation": "TEXT",
    "phone_verified": "INTEGER NOT NULL DEFAULT 0",
    "email_verified": "INTEGER NOT NULL DEFAULT 0",
    "status": "TEXT NOT NULL DEFAULT 'active'",
}


def _ensure_tourist_columns(conn: sqlite3.Connection) -> None:
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(tourists)")}
    for column, definition in TOURIST_MIGRATIONS.items():
        if column not in columns:
            conn.execute(f"ALTER TABLE tourists ADD COLUMN {column} {definition}")


def _seed_default_zones(conn: sqlite3.Connection) -> None:
    existing = conn.execute("SELECT COUNT(*) AS c FROM risk_zones").fetchone()["c"]
    if existing:
        return

    now = datetime.now(timezone.utc).isoformat()
    zones = [
        (
            "Charminar Old City",
            17.3616,
            78.4747,
            400,
            "high",
            "Stay with your group, keep valuables out of sight, and avoid isolated lanes after dark.",
        ),
        (
            "Golconda Fort Outskirts",
            17.3753,
            78.4019,
            500,
            "high",
            "Use marked paths and avoid the area after sunset.",
        ),
        (
            "Hitech City Late-Night Zone",
            17.4435,
            78.3772,
            600,
            "medium",
            "Prefer well-lit main roads and registered cabs after 10 PM.",
        ),
    ]
    conn.executemany(
        """INSERT INTO risk_zones (name, lat, lng, radius_m, risk_level, sms_guidance, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        [(*zone, now) for zone in zones],
    )


def _seed_default_officer(conn: sqlite3.Connection) -> None:
    if conn.execute("SELECT COUNT(*) AS c FROM officers").fetchone()["c"]:
        return

    from auth import hash_password

    default_password = "ChangeMe123!"
    conn.execute(
        """INSERT INTO officers (badge_id, name, password_hash, created_at)
           VALUES (?, ?, ?, ?)""",
        ("ADMIN001", "Demo Officer", hash_password(default_password), datetime.now(timezone.utc).isoformat()),
    )
    print(
        f"[seed] Created demo officer login - badge_id=ADMIN001 password={default_password} "
        "(change this before any real deployment)"
    )


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(SCHEMA)
        _ensure_tourist_columns(conn)
        incident_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(incident_reports)")
        }
        if "status" not in incident_columns:
            conn.execute(
                "ALTER TABLE incident_reports ADD COLUMN status TEXT NOT NULL DEFAULT 'Reported'"
            )
        _seed_default_zones(conn)
        _seed_default_officer(conn)


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
