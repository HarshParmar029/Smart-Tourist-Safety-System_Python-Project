# Judge Viva — PWP: Programming With Python

Built by Harsh Parmar, ICT Semester 3, Marwadi University.

## 1. Which problem does this solve?

It provides a single working demo for tourist registration, dual verification, location safety,
emergency logging and police incident monitoring.

## 2. Why did you use IsolationForest?

IsolationForest is unsupervised: it can detect unusual combinations of speed, location gaps,
route deviation and zone activity without needing a fully labelled dataset.

## 3. Why are there fixed rules and AI together?

Fixed rules are transparent and immediate. The model adds pattern scoring for combinations
that fixed thresholds may miss. Judges should still treat the model as trained on synthetic demo data.

## 4. How does geofencing work?

The backend compares a tourist's GPS coordinates with stored circular risk-zone coordinates
using the haversine distance formula. No zone-detection result is trusted only in the browser.

## 5. How are OTPs secured?

OTP values are random six-digit codes, stored only as HMAC/SHA-256 hashes. They expire after five
minutes, use resend timers and attempt lockouts, and production mode hides demo codes.

## 6. What happens if Twilio or SMTP is missing?

Development mode displays Demo OTPs on the screen and prints them in the backend console.
Production mode reports unavailable delivery and does not expose demo codes.

## 7. How does the Digital ID work?

It is a JWT signed with `JWT_SECRET_KEY`, bound to the tourist and trip end date. The QR opens
verification data. This is a signed digital identity, not a government document.

## 8. What does blockchain add?

The optional blockchain code can record a hash and validity period on a smart contract.
When RPC/wallet/contract values are absent, the app remains usable through the signed JWT.

## 9. Is the blockchain live?

No in the default demo. It is real integration code but needs a deployed testnet contract and
credentials. The UI explicitly displays `Blockchain: ON` or `Signed ID: fallback`.

## 10. How is Aadhaar protected?

The backend validates the format and Verhoeff checksum, masks the display value, and stores a
hashed duplicate-detection value rather than storing the plaintext Aadhaar.

## 11. How is phone verification validated?

The backend uses `phonenumbers` and country-specific rules. India requires exactly ten digits
starting with 6, 7, 8 or 9. Values are normalized to E.164.

## 12. How does offline SOS work?

The browser stores SOS payloads in `localStorage` while offline. It retries sending on network
return. This is a prototype queue; real emergency dispatch needs authorized infrastructure.

## 13. Is the IoT band real?

No hardware is connected. `iot.html` and the demo endpoint simulate a panic signal and create
the same backend alert shape used by the app.

## 14. How are incidents handled?

Incident statuses move from Reported to Acknowledged, Unit dispatched and Resolved.
The police dashboard and tourist report views show the state stored in SQLite.

## 15. What are the main privacy and limitation decisions?

Tracking is tied to an application workflow and trip dates, government IDs are masked/hashed,
OTP codes are never stored plaintext, and optional integrations are clearly labeled.
The prototype is not approved for real emergency dispatch or official identity issuance.
