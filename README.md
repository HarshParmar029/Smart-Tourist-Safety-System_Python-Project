<div align="center">

<img src="docs/assets/banner.svg" alt="Smart Tourist Safety System" width="100%"/>

# Smart Tourist Safety System
### Tourist Safety Monitoring & Incident Response Platform

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-IsolationForest-F7931E?logo=scikitlearn&logoColor=white)
![JWT](https://img.shields.io/badge/Auth-JWT%20Signed%20ID-black?logo=jsonwebtokens)
![PWA](https://img.shields.io/badge/PWA-Offline%20Ready-5A0FC8?logo=pwa&logoColor=white)
![Tests](https://img.shields.io/badge/pytest-14%20tests-0A9EDC?logo=pytest&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

**Course:** PWP - Programming With Python | **University:** Marwadi University, Rajkot

</div>

---

## Table of Contents

1. [Overview](#overview)
2. [Problem Statement](#problem-statement)
3. [Key Features](#key-features)
4. [Screenshots](#screenshots)
5. [System Architecture](#system-architecture)
6. [How It Works (Flow Diagrams)](#how-it-works-flow-diagrams)
7. [AI Anomaly Detection and Accuracy](#ai-anomaly-detection-and-accuracy)
8. [Security Design](#security-design)
9. [Database Design](#database-design)
10. [Tech Stack](#tech-stack)
11. [Project Structure](#project-structure)
12. [Installation and Setup](#installation-and-setup)
13. [Environment Variables](#environment-variables)
14. [API Reference](#api-reference)
15. [Testing](#testing)
16. [Three-Minute Demo Script](#three-minute-demo-script)
17. [Real vs Simulated](#real-vs-simulated)
18. [Future Scope](#future-scope)
19. [Team and Credits](#team-and-credits)
20. [License](#license)

---

## Overview

The **Smart Tourist Safety System** is a full-stack Python web application that helps keep tourists safe and gives police a live picture of incidents. A tourist registers once, verifies **both phone and email with OTP**, and receives a **time-bound, cryptographically signed Digital ID with a QR code**. After that the system watches the trip: **geofencing** warns about risk zones, an **IsolationForest AI model** flags abnormal movement, and an **SOS** button (also offline and IoT-band) alerts authorities. Officers use a **live police dashboard** with a map, heatmap and incident lifecycle.

> Built end to end in Python (FastAPI backend, scikit-learn ML, ReportLab PDF) with an installable, offline-capable PWA frontend.

---

## Problem Statement

Tourists in unfamiliar areas face risks such as entering unsafe zones, losing their phone, going silent for long periods, or being unable to reach help. Authorities lack a single trustworthy place to verify who a tourist is, see where trouble is developing, and track an incident from report to resolution.

This project answers with:

| Problem | Solution in this project |
|---|---|
| Fake or duplicate identities | Strict ID validation, hashed ID storage, duplicate detection, signed Digital ID |
| Unverified contact details | Dual OTP: phone **and** email must both be verified |
| Entering danger zones | Haversine geofencing with risk levels and guidance |
| Silent or suspicious movement | IsolationForest anomaly detection on movement features |
| Cannot call for help | One-tap SOS, offline SOS queue, IoT band endpoint |
| Slow police response | Live dashboard with map, heatmap and incident status workflow |

---

## Key Features

### For Tourists
- **Four-step registration** with validation for Aadhaar (Verhoeff checksum), passport, driving licence and voter ID
- **Strict phone validation** for all countries with flags and country codes (`phonenumbers`, `intl-tel-input`), stored in E.164 format
- **Dual OTP verification** (6-digit phone OTP and email OTP)
- **Signed Tourist Digital ID** (JWT) that is **valid only for the trip dates**, with a **QR code** anyone can verify
- **Rules and Regulations PDF** generated per applicant with official stamp and signature
- **Safety map** with risk zones and live location pings
- **SOS emergency** (police, ambulance, etc.) with coordinates
- **Incident reporting** form
- **IoT band** page for a simulated panic-button wearable
- **AI translator / tips**, multi-language page
- **Installable PWA** with service worker and offline fallback page

### For Police
- **Officer login** (badge ID and hashed password) with expiring tokens
- **Live alert feed** and live tourist locations (WebSocket and REST)
- **Map and heatmap** (Leaflet)
- **Incident lifecycle:** Reported -> Acknowledged -> Unit dispatched -> Resolved
- **Risk zone management** (add and delete zones)
- **Demo scenario simulator** for the judges (8 scenarios)

### Engineering Quality
- OTP never stored in plain text, with expiry, resend cooldown, rate limit and attempt lockout
- Production mode never returns or logs demo OTPs (covered by a test)
- Optional integrations (Twilio, SMTP, Claude, blockchain) fail gracefully with clean fallbacks
- Automated tests for validators, OTP flow, date rules and API routes

---

## Screenshots

> Real screenshots of the running application.

| Home | Registration |
|:---:|:---:|
| ![Home](docs/screenshots/01-home.png) | ![Registration](docs/screenshots/02-registration.png) |

| OTP Verification | Digital ID + QR |
|:---:|:---:|
| ![OTP](docs/screenshots/03-otp.png) | ![Digital ID](docs/screenshots/04-digital-id.png) |

| Rules and Regulations PDF | Police Dashboard |
|:---:|:---:|
| ![PDF](docs/screenshots/05-rules-pdf.png) | ![Police Dashboard](docs/screenshots/06-police-dashboard.png) |

| Demo Scenario Simulator | Tests Passing |
|:---:|:---:|
| ![Simulator](docs/screenshots/07-simulator.png) | ![Tests](docs/screenshots/08-tests-passing.png) |

---

## System Architecture

```mermaid
flowchart TB
    subgraph CLIENT["Client Layer (PWA - HTML, CSS, JS, Bootstrap, Leaflet)"]
        T1["Tourist Pages<br/>Registration, Digital ID, Map, SOS, Report, IoT"]
        P1["Police Dashboard<br/>Alerts, Live Map, Heatmap, Incidents"]
        SW["Service Worker<br/>Offline cache and SOS queue"]
    end

    subgraph API["Application Layer (FastAPI)"]
        R1["tourist_id router<br/>OTP, Register, Verify, PDF"]
        R2["geofence router<br/>Location ping"]
        R3["anomaly router<br/>AI check"]
        R4["sos / reports routers"]
        R5["dashboard / auth / zones routers"]
        R6["demo router<br/>Scenario simulator"]
    end

    subgraph CORE["Core Services"]
        OTP["otp_service.py<br/>Hashed OTP, rate limit, lockout"]
        VAL["validators.py<br/>Phone, Email, Aadhaar, Passport"]
        AUTH["auth.py<br/>JWT signing, password hashing"]
        GEO["zones.py<br/>Haversine geofence"]
        ML["ml/<br/>IsolationForest model"]
        PDF["rules_pdf.py<br/>ReportLab PDF"]
    end

    subgraph DATA["Data Layer"]
        DB[("SQLite<br/>tourists, locations, alerts,<br/>risk_zones, officers,<br/>incident_reports, otp_sessions")]
    end

    subgraph OPT["Optional Integrations (graceful fallback)"]
        TW["Twilio SMS"]
        SM["Gmail SMTP"]
        CL["Claude API<br/>rule wording"]
        BC["Blockchain<br/>TouristID.sol"]
    end

    T1 --> API
    P1 --> API
    SW -.-> API
    API --> CORE
    CORE --> DB
    OTP -.-> TW
    OTP -.-> SM
    PDF -.-> CL
    R1 -.-> BC
```

---

## How It Works (Flow Diagrams)

### 1. Registration and Digital ID

```mermaid
sequenceDiagram
    autonumber
    actor Tourist
    participant UI as Registration Form
    participant API as FastAPI
    participant OTP as OTP Service
    participant DB as SQLite

    Tourist->>UI: Enter details, ID, phone, email
    UI->>API: POST /api/otp/initiate
    API->>API: Validate phone, email, ID, dates
    API->>OTP: Create session, generate 2 OTPs
    OTP->>DB: Store only HASHED OTPs with expiry
    OTP-->>Tourist: Phone OTP and Email OTP
    Tourist->>API: POST /api/otp/verify (phone)
    Tourist->>API: POST /api/otp/verify (email)
    API->>DB: Mark both channels verified
    Tourist->>API: POST /api/register
    API->>API: Check duplicate ID, sign JWT valid for trip dates
    API->>DB: Save tourist, masked ID, ID hash
    API-->>Tourist: Digital ID, QR code and Rules PDF
```

### 2. Location, Geofence and AI Check

```mermaid
flowchart LR
    A["Location ping<br/>lat, lng"] --> B{"Inside a<br/>risk zone?"}
    B -- Yes --> C["Create geofence alert<br/>and send guidance"]
    B -- No --> D["Store location"]
    C --> D
    D --> E["Build 5 features from<br/>recent track"]
    E --> F{"IsolationForest<br/>anomaly?"}
    F -- Yes --> G["Raise AI anomaly alert"]
    F -- No --> H["Normal"]
    C --> P["Police dashboard<br/>live feed"]
    G --> P
```

### 3. SOS and Incident Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Reported: Tourist presses SOS or files report
    Reported --> Acknowledged: Officer sees alert
    Acknowledged --> UnitDispatched: Patrol sent
    UnitDispatched --> Resolved: Incident closed
    Resolved --> [*]
```

---

## AI Anomaly Detection and Accuracy

The system learns what **normal tourist movement** looks like and flags anything that does not fit, without needing labelled attack data. Model: **IsolationForest** (200 trees, scikit-learn).

**Five input features** computed from each tourist's recent location history:

| Feature | Meaning |
|---|---|
| `avg_speed_kmh` | Average travel speed |
| `max_speed_kmh` | Peak speed (catches GPS teleporting) |
| `gap_minutes` | Time since last ping (catches going silent) |
| `path_std_km` | Spread of the route (catches wandering) |
| `zone_entries_24h` | Repeated risk-zone entries |

**Anomaly types detected:** prolonged inactivity, implausible speed jumps, erratic route deviation, repeated risk-zone entries.

### Measured Performance

![Model performance](docs/assets/model-performance.png)

| Metric | Result (mean of 10 random seeds) |
|---|---|
| Accuracy | **99.8%** |
| Precision | **96.7%** |
| Recall | **98.6%** |
| F1-score | **97.6%** |

Evaluation set: 2,000 samples (1,900 normal and 100 anomalous). The shipped `model.joblib`, tested on a fresh held-out set, caught 98 of 100 anomalies with 2 false alarms out of 1,900 normal tourists.

> **Honest note:** no public dataset of real tourist movement exists, so the model is trained **and evaluated on synthetic data** generated in `backend/ml/train_model.py`. These numbers show the pipeline works as designed, not real-world accuracy. The code is built so real anonymised location logs can replace the synthetic generator without any other change.

---

## Security Design

| Area | Protection |
|---|---|
| OTP storage | Only **hashed** OTPs are stored, never plain codes |
| OTP abuse | 5-minute expiry, 30-second resend cooldown, rate limit (3 requests per 15 min), lock after 3 wrong attempts |
| Production safety | `APP_ENV=production` never returns or logs demo OTPs |
| Digital ID | **JWT-signed**, tamper-evident, valid only between trip start and end |
| ID documents | Stored **masked** (e.g. `XXXX XXXX 0124`) plus a **hash** for duplicate detection |
| Aadhaar | Verified with the **Verhoeff checksum**, not just length |
| Phone | Strict per-country validation, normalised to E.164 |
| Passwords | Salted hash with constant-time comparison |
| Officer access | Token with expiry; dashboard, report and zone-management endpoints protected |
| Secrets | Loaded from environment (`.env` is git-ignored), nothing hard-coded |

---

## Database Design

```mermaid
erDiagram
    TOURISTS ||--o{ LOCATIONS : "sends pings"
    TOURISTS ||--o{ ALERTS : "triggers"
    TOURISTS ||--o{ INCIDENT_REPORTS : "files"
    TOURISTS {
        text id PK
        text name
        text phone
        text email
        text id_type
        text id_masked
        text id_hash
        text trip_start
        text trip_end
        int phone_verified
        int email_verified
        text status
    }
    LOCATIONS {
        int id PK
        text tourist_id FK
        real lat
        real lng
        text recorded_at
    }
    ALERTS {
        int id PK
        text tourist_id FK
        text alert_type
        text reason
        int resolved
    }
    RISK_ZONES {
        int id PK
        text name
        real lat
        real lng
        real radius_m
        text risk_level
    }
    OFFICERS {
        int id PK
        text badge_id
        text password_hash
    }
    INCIDENT_REPORTS {
        int id PK
        text category
        text description
        text status
    }
    OTP_SESSIONS {
        text session_id PK
        text phone_otp_hash
        text email_otp_hash
        int phone_attempts
        int email_attempts
    }
    OTP_RATE_LIMITS {
        text scope PK
        text identity_hash PK
        int request_count
        text blocked_until
    }
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3 |
| Backend | FastAPI, Uvicorn, Pydantic v2 |
| Database | SQLite (raw `sqlite3`, indexed) |
| Authentication | python-jose (JWT), salted password hashing |
| Machine Learning | scikit-learn (IsolationForest), NumPy, joblib |
| Validation | phonenumbers, custom Verhoeff and ID validators |
| Documents | ReportLab (PDF), qrcode, Pillow |
| Notifications | Twilio (SMS), Gmail SMTP (email) - optional |
| Blockchain | web3.py, Solidity `TouristID.sol` - optional |
| Frontend | HTML5, CSS3, JavaScript, Bootstrap 5, Leaflet and leaflet.heat, intl-tel-input |
| PWA | Service worker, web manifest, offline page |
| Testing | pytest |

---

## Project Structure

```text
Smart-Tourist-Safety-System/
├── backend/
│   ├── main.py               # FastAPI app, routers, 404 handling
│   ├── database.py           # SQLite schema and init
│   ├── models.py             # Pydantic request/response models
│   ├── auth.py               # JWT and password hashing
│   ├── otp_service.py        # Hashed OTP, rate limit, lockout
│   ├── validators.py         # Phone, email, Aadhaar (Verhoeff), passport
│   ├── rules_pdf.py          # Rules and Regulations PDF generator
│   ├── zones.py              # Haversine geofencing
│   ├── sms.py                # Twilio wrapper with simulated fallback
│   ├── seed_demo.py          # Demo data seeder
│   ├── routers/              # tourist_id, geofence, anomaly, sos, reports,
│   │                         # dashboard, zones, auth, demo
│   ├── ml/                   # features.py, train_model.py, anomaly_model.py
│   ├── blockchain/           # TouristID.sol, web3 client, deploy script
│   ├── assets/               # official stamp and signature
│   ├── tests/                # pytest suites
│   └── requirements.txt
├── frontend/
│   ├── index.html, form.html, id.html, map.html, sos.html, report.html
│   ├── dbpolice.html, bdtourist.html, iot.html, AI.html, tips.html
│   ├── css/style.css, js/app.js
│   ├── sw.js, manifest.webmanifest, offline.html
│   └── static/intl-tel-input/
├── docs/
│   ├── assets/               # banner, model performance chart
│   └── screenshots/          # app screenshots
├── JUDGE_QA.md, VIVA_GUIDE.md, VIVA_DEMO_GUIDE.md
├── FINAL_CHECKLIST.md, FINAL_TEST_CHECKLIST.md, PROGRESS.md
├── start.bat, reset_demo.bat
├── .env.example
└── README.md
```

---

## Installation and Setup

### Prerequisites
- Python 3.10 or newer
- Git

### Windows (CMD)

```bat
git clone https://github.com/HarshParmar029/Smart-Tourist-Safety-System.git
cd Smart-Tourist-Safety-System\backend

python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt

python ml\train_model.py

set APP_ENV=development
set JWT_SECRET_KEY=replace-with-a-long-random-secret
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

### Linux / macOS

```bash
git clone https://github.com/HarshParmar029/Smart-Tourist-Safety-System.git
cd Smart-Tourist-Safety-System/backend

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

python3 ml/train_model.py

export APP_ENV=development
export JWT_SECRET_KEY=replace-with-a-long-random-secret
python3 -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

Open **http://127.0.0.1:8000** in your browser. Interactive API docs are at **http://127.0.0.1:8000/docs**.

### Demo data (optional)

```bat
cd backend
python seed_demo.py
```

### Police login

| Field | Value |
|---|---|
| Badge ID | `ADMIN001` |
| Password | `ChangeMe123!` (created on first start, **change before any real deployment**) |

---

## Environment Variables

Copy `backend/.env.example` to `.env` and fill only the keys you use.

| Variable | Purpose |
|---|---|
| `APP_ENV` | `development` shows demo OTP, `production` hides demo codes |
| `JWT_SECRET_KEY` | Signs Digital IDs and secures OTP hashes |
| `OWNER_PHONE`, `OWNER_EMAIL` | Contact printed on the PDF and stamp |
| `TWILIO_SID`, `TWILIO_TOKEN`, `TWILIO_FROM` | Real SMS delivery |
| `DISPATCH_TO_NUMBER` | Emergency dispatch SMS destination |
| `SMTP_EMAIL`, `SMTP_APP_PASSWORD` | Gmail SMTP for email OTP and PDF delivery |
| `ANTHROPIC_API_KEY` | Optional Claude-assisted rules wording |
| `CHAIN_RPC_URL`, `CHAIN_PRIVATE_KEY`, `CHAIN_CONTRACT_ADDRESS` | Optional blockchain Digital ID |

---

## API Reference

| Method | Endpoint | Purpose | Auth |
|---|---|---|---|
| GET | `/api/health` | Server health | - |
| POST | `/api/otp/initiate` | Start phone and email verification | - |
| POST | `/api/otp/verify` | Verify one OTP channel | - |
| POST | `/api/otp/resend` | Resend an OTP | - |
| POST | `/api/register` | Issue signed Tourist Digital ID | - |
| GET | `/api/application-report/{id}` | Rules report | Protected |
| GET | `/api/application-pdf/{id}` | Download Rules PDF | Protected |
| GET | `/api/verify/{token}` | Verify a signed tourist token | - |
| POST | `/api/location/ping` | Submit location, run geofence check | - |
| POST | `/api/anomaly/check/{tourist_id}` | Run AI anomaly check | - |
| POST | `/api/sos` | Log an SOS alert | - |
| POST | `/api/reports` | Submit an incident report | - |
| GET | `/api/reports` | List incident reports | Officer |
| PATCH | `/api/reports/{id}/status` | Move incident status | Officer |
| POST | `/api/auth/login` | Police login | - |
| GET | `/api/dashboard/alerts` | Officer alert feed | Officer |
| POST | `/api/dashboard/alerts/{id}/resolve` | Resolve an alert | Officer |
| GET | `/api/dashboard/live-locations` | Latest tourist positions | Officer |
| WS | `/api/dashboard/ws` | Live updates | - |
| GET | `/api/zones` | List risk zones | - |
| POST / DELETE | `/api/zones` | Add / remove a zone | Officer |
| POST | `/api/demo/scenario` | Trigger a demo scenario | - |

---

## Testing

```bat
cd backend
venv\Scripts\activate
python -m pytest -q tests
```

**14 automated tests** cover:

- Phone validation for India and US numbers, rejection of invalid numbers
- Aadhaar (Verhoeff) validation and ID edge cases
- Dual-OTP registration with E.164 storage
- OTP hashing, both channels required, lockout after 3 wrong codes
- Production mode never leaking demo OTPs
- Strict calendar-date and trip-range validation (departure before arrival rejected)
- Mobile number and emergency contact cannot be the same
- API route registration, anomaly check and live-location endpoints
- ML model loads without a version mismatch warning

---

## Three-Minute Demo Script

1. Open the home page and **register** a tourist.
2. Use the development **demo OTP** on the phone and email steps.
3. Complete registration, show the **QR code**, validity dates and signed-ID mode.
4. **Download the Rules and Regulations PDF.**
5. Open the **police dashboard** and run the scenario simulator buttons: lost phone, danger zone, low battery, offline SOS, IoT SOS, family tracking, duplicate attempt, AI anomaly.
6. Move an incident from **Reported** to **Resolved**.
7. Explain which integrations (Twilio, SMTP, blockchain, IoT) are optional or simulated.

Viva and judge preparation: [JUDGE_QA.md](JUDGE_QA.md), [VIVA_GUIDE.md](VIVA_GUIDE.md), [VIVA_DEMO_GUIDE.md](VIVA_DEMO_GUIDE.md).

---

## Real vs Simulated

| Component | Status |
|---|---|
| Tourist registration and SQLite data | Real |
| OTP logic and hashed OTP values | Real (Twilio/SMTP deliver when configured) |
| Demo OTP | Shown only in development |
| Signed JWT Digital ID and QR | Real demo credential |
| Geofence checks | Real coordinate and radius logic |
| IsolationForest inference | Real model, **synthetic training data** |
| Twilio SMS | Real only with Twilio credentials |
| Email and PDF email | Real with Gmail SMTP credentials |
| Blockchain | Optional, automatic signed-ID fallback |
| IoT band | Simulated HTTP endpoint and device state |
| Police dispatch | Not connected to a real police command system |
| Family tracking link | Demo route and status only |

---

## Future Scope

- Train the anomaly model on real anonymised movement data
- Polygon-based risk zones instead of circles
- Production database (PostgreSQL) and full role-based access
- Real IoT wearable integration over MQTT
- Native mobile app with background location
- Integration with an official police dispatch system
- Multilingual SMS guidance for each risk zone

---

## Team and Credits

| Role | Name | Details |
|---|---|---|
| **Developer and Project Lead** | **Harsh Parmar** | B.Tech ICT, Semester 3, Marwadi University. Design, backend, AI model, frontend, security, testing and documentation. [GitHub](https://github.com/HarshParmar029) |
| **Team Partner** | **Kakshil Adeshara** | B.Tech ICT, Semester 3, Marwadi University |

**Base repository:** this project started from the open-source repository [syednzaheer/Tourist-Safety](https://github.com/syednzaheer/Tourist-Safety) and was substantially extended. Additions in this version include the dual OTP system, strict validators (Verhoeff Aadhaar, phone, email), Rules and Regulations PDF, demo scenario simulator, PWA and offline support, police dashboard improvements and the automated test suite.

**Libraries and assets:** FastAPI, scikit-learn, ReportLab, Leaflet, Bootstrap and intl-tel-input (MIT).

---

## License

Released under the [MIT License](LICENSE).

<div align="center">

**Made by Harsh Parmar & Kakshil Adeshara | Marwadi University | PWP - Programming With Python**

</div>
