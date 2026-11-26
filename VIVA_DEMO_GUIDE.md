# PWP Viva and Judge Demo Guide

**PWP — Programming With Python**  
**Built by Harsh Parmar, ICT Semester 3, Marwadi University**

## Fresh Demo Setup

Run these commands from Command Prompt.

```cmd
cd /d C:\Users\HARSH\Tourist-Safety
reset_demo.bat
start.bat
```

Expected:
- `reset_demo.bat` recreates the SQLite demo database and prints a demo tourist ID.
- `start.bat` activates the virtual environment and starts FastAPI at `http://127.0.0.1:8000`.
- Open `http://127.0.0.1:8000`.

## 3-Minute Live Demo

1. **0:00–0:25 — Registration**
   - Open the home page and select Application Form.
   - Enter a name, valid India mobile number, email, Aadhaar/passport and future trip dates.
   - Explain that Pydantic validates request structure and backend validators validate the actual identity values.

2. **0:25–0:55 — Dual verification**
   - Continue to phone verification.
   - Show Demo OTP mode when Twilio is not configured.
   - Enter the phone code, then the email code.
   - Explain that OTPs are random, expire after five minutes and are stored as hashes.

3. **0:55–1:25 — Signed Digital ID and PDF**
   - Submit registration.
   - Show QR code, trip validity and the explicit Blockchain: ON or Signed ID: fallback label.
   - Download the Rules and Regulations PDF.
   - Explain that PDF data is generated locally and Claude is optional.

4. **1:25–2:10 — Live geofence**
   - Open the Safety Map.
   - Explain that `/api/location/ping` writes a real SQLite location and checks haversine distance against stored zones.
   - Trigger a geofence ping or show a zone inside the map.
   - Explain that Twilio SMS is only real when configured; otherwise it is clearly simulation mode.

5. **2:10–2:45 — Police dashboard**
   - Open the Police Dashboard.
   - Login as `ADMIN001` with the seeded/current demo password.
   - Show the location table, heatmap and anomaly alerts.
   - Run the AI-anomaly scenario.

6. **2:45–3:00 — Incident resolution**
   - Open the incident lifecycle table.
   - Change a sample incident from Reported to Acknowledged, Unit dispatched and Resolved.
   - Clearly describe IoT hardware and emergency dispatch as simulated unless a real integration is supplied.

## Top 10 Viva Questions

### 1. Why FastAPI?

FastAPI provides automatic Pydantic validation, clear status codes, Swagger documentation and asynchronous support. It is lightweight and suitable for the Python-based prototype.

### 2. Why Pydantic?

Pydantic checks types and constraints at API boundaries, preventing malformed requests from reaching database or safety logic.

### 3. What is Verhoeff checksum?

It is an error-detection algorithm for Aadhaar-like numeric identifiers. The backend applies tables to the reversed digits and rejects values with an incorrect checksum or invalid leading digit.

### 4. Why use SHA-256/HMAC for sensitive values?

Full Aadhaar values are not retained as plaintext: the app stores a masked display value and a salted/hash duplicate key. OTP codes use HMAC hashing so database records do not contain usable plaintext codes.

### 5. How does JWT Digital ID work?

The server signs a payload containing the tourist ID and trip dates using `JWT_SECRET_KEY`. The signature detects tampering and trip expiry is checked during verification. It is a demo signed ID, not a government credential.

### 6. How is the PDF created?

ReportLab builds a branded A4 PDF from verified applicant data, rules, QR code, generated signature/stamp assets and PWP branding. External AI personalization is optional.

### 7. Why IsolationForest?

IsolationForest learns normal movement patterns and isolates unusual records without requiring a fully labelled dataset. It scores speed, GPS gap, route deviation and zone-entry patterns.

### 8. Why are there fixed rules and ML together?

Fixed rules provide transparent explanations for inactivity and implausible speed. ML combines multiple features and detects unusual patterns. The demo model is trained on synthetic data.

### 9. How does geofencing work?

The server calculates haversine distance between a live GPS point and each risk zone. It returns the matching zone level and creates an alert row when coordinates fall inside the radius.

### 10. What is real and what is simulated?

Real: FastAPI, SQLite, OTP logic, validator logic, geofence calculations, signed JWT, QR, PDF and anomaly inference.  
Simulation: external SMS/email delivery, Claude personalization, blockchain deployment, IoT hardware and live police dispatch until credentials/devices are connected.
