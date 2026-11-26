# PWP Viva Guide

**PWP — Programming With Python**  
**Built by Harsh Parmar, ICT Semester 3, Marwadi University**

## Architecture

The application has four main layers:

1. **Frontend:** Plain HTML, CSS and JavaScript served directly by FastAPI. It includes a responsive PWA with a manifest, service worker and offline fallback.
2. **Backend:** FastAPI validates requests, applies identity and OTP rules, creates signed IDs, checks geofences and runs anomaly logic.
3. **Database:** SQLite stores tourists, locations, risk zones, OTP sessions, alerts and incident reports.
4. **Safety services:** The ML module scores movement patterns, ReportLab creates the PDF, and optional integrations prepare for SMS, email, AI and blockchain.

```text
Browser/PWA
    |
    | HTTP / WebSocket
    v
FastAPI
    |
    +--> Pydantic validation
    +--> OTP and identity services
    +--> Geofence and SMS logic
    +--> IsolationForest anomaly service
    +--> JWT and ReportLab PDF service
    |
    v
SQLite database
```

## Anomaly Detection

The system uses two complementary approaches:

- **Fixed rules:** Detect no recent ping, implausible speed and repeated geofence entries.
- **IsolationForest:** Learns synthetic normal movement patterns and scores unusual combinations of average speed, maximum speed, ping gap, route spread and recent zone entries.

Feature order is:

`[avg_speed_kmh, max_speed_kmh, gap_minutes, path_std_km, zone_entries_24h]`

A lower model score is more anomalous. The demo model is real inference code trained on synthetic data. It demonstrates anomaly detection and should not be described as production-trained.

## Authentication and OTP Security

Police authentication uses badge ID and password. Passwords are stored using PBKDF2-HMAC-SHA256 with a random salt and are never stored as plain text. Police API routes require a JWT officer token.

Tourist verification is a two-channel OTP flow:

1. The backend validates phone, email and government ID.
2. It creates one session for the phone and email channels.
3. It hashes each six-digit OTP with HMAC/SHA-256.
4. Each OTP expires in five minutes.
5. The resend path has a 30-second cooldown.
6. Three incorrect attempts can lock the session.
7. The ID is issued only after both channels are verified.

The signed Tourist ID is a JWT containing the tourist ID and trip validity. Aadhaar is masked and represented by a duplicate-detection hash.

## Step-by-Step Demo Flow

1. Open `http://127.0.0.1:8000`.
2. Open **Application Form**.
3. Enter a valid name, India mobile number, email, Aadhaar or passport and trip dates.
4. Start verification and copy the two development Demo OTP codes shown by the backend/UI.
5. Verify phone, verify email and submit the registration.
6. Show the Tourist Digital ID, QR code, trip validity and `Signed ID: fallback` or blockchain status.
7. Download the signed/stamped Rules and Regulations PDF.
8. Open **Safety Map** and submit a location ping.
9. Explain that a high/medium zone creates a real geofence alert row and can display SMS status.
10. Open **AI Detection** or run the AI anomaly scenario in the police dashboard.
11. Open **Police Dashboard**, login with `ADMIN001` and the demo password.
12. Show live locations, alerts, the incident table and the scenario simulator.
13. Move an incident from Reported to Acknowledged, Unit dispatched and Resolved.
14. Open SOS and explain that the app logs an alert, while real SMS/police dispatch remains a future integration.

## Simulation and Real Modes

| Component | Demo/Simulation Mode | What Changes in Real Mode |
|---|---|---|
| Twilio SMS | OTP/SMS delivery is unavailable unless Twilio keys exist; demo codes may be shown | Configure SID, token and sender number |
| Gmail SMTP | Development mode has no real email delivery | Configure app password and SMTP environment values |
| Claude API | Built-in ReportLab rules are used unless an API key exists | Configure Anthropic key and add provider policy review |
| Blockchain | Signed JWT fallback is used without RPC/wallet/contract configuration | Deploy and verify the smart contract, then configure RPC and contract values |
| IoT band | Panic actions are simulated through the API/UI | Register authenticated hardware and transmit secure device events |
| Police dispatch | Alerts appear in SQLite/dashboard only | Connect approved police dispatch and escalation infrastructure |
| Family tracking | The demo creates an expiring tracking concept only | Add a signed token, expiry, consent and live location authorization |
| Emergency SMS | SMS status is simulated/not configured | Configure tested SMS routes and authorized dispatch numbers |

## 10 Possible Viva Questions

1. **Why FastAPI?** It provides Pydantic validation, clear API schemas and high-performance Python ASGI serving.
2. **How are government IDs protected?** The app validates, masks or hashes IDs and does not display full Aadhaar.
3. **How does Aadhaar verification work?** The backend applies Verhoeff checksum validation and rejects invalid leading digits.
4. **Why HMAC for OTP?** It verifies codes while avoiding plaintext OTP storage.
5. **How does the Digital ID remain time-bound?** The JWT contains trip start/end dates and verification checks expiry.
6. **How does geofencing work?** Haversine distance compares a GPS point to the latitude, longitude and radius of each zone.
7. **Why IsolationForest?** It detects unusual combinations without requiring a fully labelled anomaly dataset.
8. **How does the police dashboard update?** WebSocket pushes snapshots and HTTP polling acts as a fallback.
9. **How is the PDF generated?** ReportLab creates the branded A4 application report with QR, masked identity and rules.
10. **What is real and what is simulated?** Core backend logic is real; external emergency, hardware and paid API integrations are simulation/fallback modes.

## Future Scope

- Train anomaly models on approved anonymized real movement data.
- Integrate authorized emergency dispatch APIs.
- Deploy an audited blockchain network.
- Add certified IoT hardware and secure device identity.
- Add role-based audit logging and consent management.
- Add production secrets management and HTTPS deployment.
- Add family tracking authentication and live location expiry.
- Add real-time multilingual support and accessibility review.
- Add periodic backups, monitoring and database migration tooling.
