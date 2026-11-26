import uuid
from datetime import datetime

from fastapi import APIRouter, HTTPException

from database import get_conn
from models import DemoScenarioIn

router = APIRouter(prefix="/api/demo", tags=["demo"])


@router.get("/active-tourist")
def active_demo_tourist():
    with get_conn() as conn:
        tourist = conn.execute(
            "SELECT id, name, phone, email FROM tourists WHERE status = 'active' ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
    if not tourist:
        raise HTTPException(404, "No active Tourist ID found. Register on the Registration page first.")
    return dict(tourist)


@router.post("/scenario")
def trigger_scenario(payload: DemoScenarioIn):
    allowed = {
        "silent",
        "danger-zone",
        "low-battery",
        "offline-sos",
        "iot-sos",
        "family-tracking",
        "fake-duplicate",
        "ai-anomaly",
    }
    if payload.scenario not in allowed:
        raise HTTPException(400, "Unknown scenario")

    now = datetime.utcnow().isoformat()
    with get_conn() as conn:
        tourist = conn.execute(
            "SELECT id, name, phone, email FROM tourists WHERE status = 'active' ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
        tourist_id = tourist["id"] if tourist else None
        tourist_name = tourist["name"] if tourist else "Demo Tourist"

        if tourist_id:
            scenario_text = {
                "silent": "Silent status: no location ping received beyond the configured timeout.",
                "danger-zone": "Danger zone entry: 60-second acknowledgement countdown started.",
                "low-battery": "Low battery: final location ping captured before shutdown.",
                "offline-sos": "Offline SOS queued on the browser and awaiting network recovery.",
                "iot-sos": "IoT band panic endpoint simulated: SOS received without a phone UI.",
                "family-tracking": "Expiring read-only family tracking timeline created.",
                "fake-duplicate": "Duplicate/abuse check evaluated; duplicate registration blocked.",
                "ai-anomaly": "AI IsolationForest anomaly demo: teleported GPS pattern.",
            }
            conn.execute(
                """INSERT INTO alerts
                   (tourist_id, alert_type, reason, lat, lng, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    tourist_id,
                    "demo",
                    f"{payload.scenario}: {scenario_text[payload.scenario]}",
                    payload.lat or 17.3850,
                    payload.lng or 78.4867,
                    now,
                ),
            )

        report = conn.execute(
            """INSERT INTO incident_reports
               (tourist_id, reporter_name, reporter_phone, category, description, lat, lng, created_at, status)
               VALUES (?, ?, ?, 'other', ?, ?, ?, ?, 'Reported')""",
            (
                tourist_id,
                "PWP Demo",
                None,
                f"Scenario demo: {payload.scenario}",
                payload.lat or 17.3850,
                payload.lng or 78.4867,
                now,
            ),
        )

    return {
        "status": "demo-created",
        "scenario": payload.scenario,
        "tourist": tourist_name,
        "incident_id": report.lastrowid,
        "simulation": True,
        "message": "Demo scenario created for police-dashboard verification.",
        "tracking_link": (
            f"/family/{uuid.uuid4().hex}" if payload.scenario == "family-tracking" else None
        ),
    }
