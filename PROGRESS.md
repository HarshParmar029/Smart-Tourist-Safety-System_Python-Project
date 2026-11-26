# PWP Project Progress

**Project:** Tourist Safety Monitoring & Incident Response System  
**Subject:** PWP — Programming With Python  
**Built by:** Harsh Parmar, ICT Semester 3, Marwadi University

## Completed

- Recovered and verified FastAPI startup, SQLite database and tourist router.
- Added four-step registration with phone and email OTP verification.
- Added phone, Aadhaar, passport, driving licence and voter-ID validation.
- Added hashed OTP storage, expiry, resend cooldown and wrong-attempt lockout.
- Added JWT-signed, time-bound Digital ID and QR issuance.
- Added protected rules-report and PDF endpoints.
- Added PWP branding and obsidian/navy shared theme override.
- Added PWA manifest, service worker, offline page and offline SOS queue.
- Added police scenario simulator and incident lifecycle status updates.
- Added demo seed, reset and Windows startup scripts.
- Added focused pytest coverage.
- Removed old team/problem branding from user-facing and README content.
- Verified `/`, `/form.html`, `/map.html`, `/dbpolice.html`, `/bdtourist.html`,
  `/AI.html`, `/404.html`, `/offline.html`, manifest and service worker routes return HTTP 200.
- Seeded realistic PWP demo tourist, alerts and incident lifecycle records.
- Verified the police scenario API creates an AI-anomaly demo incident.
- Retrained the IsolationForest model with the current scikit-learn version.
- Added the custom dark 404 fallback and `/dashboard.html` alias.
- Added `VIVA_DEMO_GUIDE.md` and root `.env.example`.
- Added 360px overflow, table, map and OTP responsive rules.
- Finalized 404 HTML fallback and JSON fallback for unknown API routes.
- Retrained and verified IsolationForest with zero `InconsistentVersionWarning`.
- Created `VIVA_DEMO_GUIDE.md` with fresh setup, live walkthrough and 10 viva answers.
- Added the complete 9-test backend suite; health, anomaly, dashboard and OTP tests pass.
- Added `VIVA_GUIDE.md` and `FINAL_CHECKLIST.md`.
- Fixed timezone-aware timestamp display in the police alert feed.
- Completed desktop and 360px visual route checks; key pages have no horizontal overflow.
- Checked local navigation links across all main HTML pages; no broken local links found.

## Pending

- Verify all remaining pages visually in a running server.
- Add a real screenshot set for README.
- Configure real Twilio/Gmail keys only when the judge environment provides them.
- Deploy optional blockchain only when RPC/contract credentials are available.
- Replace synthetic IsolationForest training data with real approved telemetry before production.

## Environment Variables

See `backend/.env.example`.

Key variables: `APP_ENV`, `JWT_SECRET_KEY`, `OWNER_PHONE`, `OWNER_EMAIL`,
`TWILIO_SID`, `TWILIO_TOKEN`, `TWILIO_FROM`, `DISPATCH_TO_NUMBER`,
`SMTP_EMAIL`, `SMTP_APP_PASSWORD`, `ANTHROPIC_API_KEY`,
`CHAIN_RPC_URL`, `CHAIN_PRIVATE_KEY`, `CHAIN_CONTRACT_ADDRESS`.

## Endpoints Added

- `POST /api/otp/initiate`
- `POST /api/otp/verify`
- `POST /api/otp/resend`
- `POST /api/register`
- `GET /api/application-report/{tourist_id}`
- `GET /api/application-pdf/{tourist_id}`
- `GET /api/verify/{token}`
- `POST /api/demo/scenario`
- `PATCH /api/reports/{report_id}/status`

## Known Issues

- SMTP and Twilio delivery are optional and remain simulated unless keys are configured.
- Blockchain remains optional and falls back to the signed JWT.
- IoT hardware, police dispatch, family live tracking and SMS fallback are demonstrations, not live emergency integrations.
- Existing IsolationForest model emits a version warning; inference is still functional.
