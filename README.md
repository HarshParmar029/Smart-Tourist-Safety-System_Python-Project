# PWP — Programming With Python

**Tourist Safety Monitoring & Incident Response System**

Built by **Harsh Parmar, ICT Semester 3, Marwadi University**
Student project for PWP — Programming With Python

This project is a working demo of tourist safety registration, dual phone/email verification,
time-bound signed Digital IDs, QR verification, geofencing, anomaly detection, SOS logging,
offline support and a police incident dashboard.

## Key Features

- Four-step registration with Aadhaar/passport/driving licence/voter validation
- Six-digit phone and email OTP verification
- Hashed OTP storage, expiry, resend timer and attempt lockout
- JWT-signed, time-bound Tourist Digital ID with QR code
- Application of Rules and Regulations PDF with dynamic template/optional Claude mode
- Dark obsidian/navy PWP theme across every page
- Mobile-responsive PWA, service worker and offline fallback
- Risk zones and live location pings
- IsolationForest anomaly model
- Police login, live map/heatmap and incident lifecycle
- Demo simulator for lost phone, danger zone, low battery, offline SOS, IoT SOS and AI anomaly
- Optional blockchain integration with automatic signed-ID fallback

## Real vs Simulated

| Component | Status |
|---|---|
| Tourist registration and SQLite data | Real |
| OTP logic and hashed OTP values | Real; Twilio/SMTP can deliver in production |
| Demo OTP | Shown only in development |
| Signed JWT Digital ID and QR | Real demo credential |
| Blockchain | Optional; simulated/fallback when RPC or keys are absent |
| IsolationForest inference | Real model; synthetic training data |
| Geofence checks | Real coordinate/radius logic |
| Twilio SMS | Real only with configured Twilio credentials |
| Email/PDF email | Real with configured Gmail SMTP credentials |
| IoT band | Simulated HTTP endpoint/device state |
| Police SMS/emergency dispatch | Not connected to a real police command system |
| Family tracking link | Demo route/status only until production backend is completed |

## Architecture

```mermaid
flowchart LR
    Tourist[Tourist Browser/PWA] --> API[FastAPI]
    API --> OTP[Dual OTP Service]
    API --> DB[(SQLite)]
    API --> ML[IsolationForest]
    API --> GEO[Geo-fence Engine]
    API --> PDF[Rules PDF]
    API --> SMS[Twilio / SMTP Optional]
    API --> JWT[Signed JWT ID]
    API --> CHAIN[Blockchain Optional]
    Police[Police Dashboard] --> API
    API --> Police
```

## Run in Windows CMD

```cmd
cd /d C:\Users\HARSH\Tourist-Safety\backend
venv\Scripts\activate
python -m pip install -r requirements.txt
python ml\train_model.py
set APP_ENV=development
set JWT_SECRET_KEY=replace-with-a-long-random-secret
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

Or use the project launcher:

```cmd
cd /d C:\Users\HARSH\Tourist-Safety
start.bat
```

Open: `http://127.0.0.1:8000`

Police demo login: `ADMIN001`; set the password in the initial database setup or use the console seed.

## Environment Variables

| Variable | Purpose |
|---|---|
| APP_ENV | `development` shows demo OTP; `production` hides demo codes |
| JWT_SECRET_KEY | Signs JWT IDs and secures OTP hashes |
| OWNER_PHONE | Applicant PDF/stamp contact |
| OWNER_EMAIL | Applicant PDF/stamp email |
| TWILIO_SID/TWILIO_TOKEN/TWILIO_FROM | Phone OTP and SMS delivery |
| DISPATCH_TO_NUMBER | Emergency dispatch SMS destination |
| SMTP_EMAIL/SMTP_APP_PASSWORD | Gmail SMTP email OTP/report delivery |
| ANTHROPIC_API_KEY | Optional Claude-assisted rule wording |
| CHAIN_RPC_URL/CHAIN_PRIVATE_KEY/CHAIN_CONTRACT_ADDRESS | Optional blockchain ID |

Copy `backend\.env.example` to `.env` and fill only the keys you use.

## API Overview

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Server health |
| POST | `/api/otp/initiate` | Start phone/email verification |
| POST | `/api/otp/verify` | Verify one OTP channel |
| POST | `/api/otp/resend` | Resend a channel OTP |
| POST | `/api/register` | Issue signed Tourist Digital ID |
| GET | `/api/application-report/{id}` | Protected rules report |
| GET | `/api/application-pdf/{id}` | Protected PDF download |
| GET | `/api/verify/{token}` | Verify a signed tourist token |
| POST | `/api/location/ping` | Submit location/geofence ping |
| POST | `/api/sos` | Log SOS |
| POST | `/api/auth/login` | Police login |
| GET | `/api/dashboard/alerts` | Officer alert feed |
| GET | `/api/dashboard/live-locations` | Latest tourist positions |
| POST | `/api/demo/scenario` | Create visible demo scenario |
| PATCH | `/api/reports/{id}/status` | Move incident lifecycle status |

## Three-Minute Demo

1. Open the home page and register a tourist.
2. Use the development Demo OTP shown on the phone and email steps.
3. Complete registration and show the QR, validity and signed-ID/fallback mode.
4. Download the Rules and Regulations PDF.
5. Open the police dashboard and run one or more scenario simulator buttons.
6. Move an incident from Reported to Resolved.
7. Explain that blockchain, Twilio, SMTP and IoT hardware are optional or simulated when keys/devices are absent.

## Tests

```cmd
cd /d C:\Users\HARSH\Tourist-Safety\backend
venv\Scripts\activate
python -m pytest -q tests\test_registration_otp.py
```

## Documentation

- [Judge viva and Q&A](JUDGE_QA.md)
- [Final test checklist](FINAL_TEST_CHECKLIST.md)
- [Progress](PROGRESS.md)
- [Viva and judge demo guide](VIVA_DEMO_GUIDE.md)
- [Viva guide](VIVA_GUIDE.md)
- [Final checklist](FINAL_CHECKLIST.md)
