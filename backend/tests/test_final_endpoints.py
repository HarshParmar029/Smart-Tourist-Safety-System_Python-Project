import tempfile
from datetime import datetime, timezone
from pathlib import Path

import database
from main import app
from routers.anomaly import run_anomaly_check
from routers.dashboard import live_locations


def test_health_and_anomaly_routes_are_registered():
    schema = app.openapi()
    paths = set(schema["paths"])
    assert "/api/health" in paths
    assert "/api/anomaly/check/{tourist_id}" in paths
    assert "/api/dashboard/alerts" in paths
    assert "/api/dashboard/live-locations" in paths


def test_anomaly_check_and_dashboard_live_location(monkeypatch):
    with tempfile.TemporaryDirectory() as temp:
        database.DB_PATH = Path(temp) / "verification.sqlite"
        database.init_db()

        with database.get_conn() as conn:
            tourist_id = "test-tourist"
            conn.execute(
                """INSERT INTO tourists (
                       id, name, phone, nationality, trip_start, trip_end,
                       status, created_at, data_hash
                   ) VALUES (?, ?, ?, ?, ?, ?, 'active', ?, ?)""",
                (
                    tourist_id,
                    "Verification Tourist",
                    "+919876543210",
                    "India",
                    datetime.now(timezone.utc).isoformat(),
                    datetime.now(timezone.utc).isoformat(),
                    datetime.now(timezone.utc).isoformat(),
                    "test-data-hash",
                ),
            )
            conn.execute(
                """INSERT INTO locations (tourist_id, lat, lng, recorded_at)
                   VALUES (?, 17.385, 78.4867, ?)""",
                (tourist_id, datetime.now(timezone.utc).isoformat()),
            )

        result = run_anomaly_check(tourist_id)
        assert result["tourist_id"] == tourist_id
        assert isinstance(result["findings"], list)

        locations = live_locations()
        assert isinstance(locations, list)
