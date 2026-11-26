from datetime import datetime, timedelta

from auth import issue_token
from database import get_conn, init_db


def seed() -> None:
    init_db()
    now = datetime.utcnow()
    with get_conn() as conn:
        sample = conn.execute(
            "SELECT id FROM tourists WHERE email = 'demo.tourist@pwp.local'"
        ).fetchone()
        if sample:
            tourist_id = sample["id"]
        else:
            import uuid

            tourist_id = str(uuid.uuid4())
            conn.execute(
                """INSERT INTO tourists (
                       id, name, phone, email, dob, nationality, id_type, id_masked,
                       id_hash, accommodation, itinerary, emergency_contact_name,
                       emergency_contact_phone, trip_start, trip_end, phone_verified,
                       email_verified, status, created_at, onchain_tx_hash, data_hash
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 1, 'active', ?, NULL, ?)""",
                (
                    tourist_id,
                    "Aarav Shah",
                    "+919876543210",
                    "demo.tourist@pwp.local",
                    "2004-05-18",
                    "India",
                    "aadhaar",
                    "XXXX XXXX 0124",
                    "demo-id-hash",
                    "PWP Demo Hotel, Rajkot",
                    "Rajkot - Dwarka - Somnath",
                    "Priya Shah",
                    "+919876543211",
                    (now - timedelta(days=1)).isoformat(),
                    (now + timedelta(days=4)).isoformat(),
                    now.isoformat(),
                    "pwp-demo-data-hash",
                ),
            )

        conn.execute("DELETE FROM locations WHERE tourist_id = ?", (tourist_id,))
        conn.execute(
            "INSERT INTO locations (tourist_id, lat, lng, recorded_at) VALUES (?, ?, ?, ?)",
            (tourist_id, 22.3039, 70.8022, now.isoformat()),
        )
        conn.execute("DELETE FROM alerts WHERE tourist_id = ?", (tourist_id,))
        alerts = [
            ("geofence", "Demo geofence warning near a caution zone.", 22.3050, 70.8040),
            ("ml_pattern", "Demo IsolationForest pattern: unusual route deviation.", 22.3150, 70.8120),
            ("sos", "Demo IoT/SOS simulation: tourist assistance requested.", 22.3010, 70.7990),
        ]
        conn.executemany(
            """INSERT INTO alerts
               (tourist_id, alert_type, reason, lat, lng, created_at, resolved)
               VALUES (?, ?, ?, ?, ?, ?, 0)""",
            [
                (tourist_id, kind, reason, lat, lng, now.isoformat())
                for kind, reason, lat, lng in alerts
            ],
        )
        conn.execute("DELETE FROM incident_reports WHERE tourist_id = ?", (tourist_id,))
        conn.executemany(
            """INSERT INTO incident_reports
               (tourist_id, reporter_name, reporter_phone, category, description, lat, lng, created_at, status)
               VALUES (?, 'PWP Demo', '+919876543211', 'medical', ?, ?, ?, ?, ?)""",
            [
                (tourist_id, "Demo medical assistance request.", 22.3039, 70.8022, now.isoformat(), "Reported"),
                (tourist_id, "Demo route deviation follow-up.", 22.3150, 70.8120, now.isoformat(), "Acknowledged"),
                (tourist_id, "Demo patrol dispatch simulation.", 22.3010, 70.7990, now.isoformat(), "Unit dispatched"),
            ],
        )

    token = issue_token(tourist_id, now - timedelta(days=1), now + timedelta(days=4))
    print("PWP demo seed completed.")
    print("Tourist ID:", tourist_id)
    print("Demo tourist token:", token)


if __name__ == "__main__":
    seed()
