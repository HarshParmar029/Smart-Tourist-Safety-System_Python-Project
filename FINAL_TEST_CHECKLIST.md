# Final Test Checklist

## Registration

- [ ] Open `/index.html` and confirm PWP branding in title, hero and footer.
- [ ] Open `/form.html` and confirm four-step stepper.
- [ ] Confirm India phone rejects invalid starting digits and allows 10-digit 987... numbers.
- [ ] Confirm Aadhaar checksum works and invalid Aadhaar is rejected.
- [ ] Initiate OTP and confirm Demo OTP or real delivery mode.
- [ ] Enter a wrong OTP and confirm shake/error behavior.
- [ ] Verify phone, then email.
- [ ] Complete registration and confirm QR/ID mode.
- [ ] Download PDF and confirm PWP footer, masked ID and prototype label.

## Pages

- [ ] Home
- [ ] Registration
- [ ] Digital ID
- [ ] Safety map
- [ ] SOS
- [ ] Tourist dashboard
- [ ] Report incident
- [ ] IoT band
- [ ] Police dashboard
- [ ] AI detection
- [ ] Languages
- [ ] About
- [ ] Offline fallback
- [ ] 404

## Police Dashboard

- [ ] Login with seeded officer account.
- [ ] Confirm live/HTTP polling status.
- [ ] Run lost-phone scenario.
- [ ] Run danger-zone scenario.
- [ ] Run low-battery scenario.
- [ ] Run offline-SOS, IoT-SOS and AI-anomaly scenarios.
- [ ] Move an incident through all four lifecycle states.

## PWA

- [ ] Manifest loads without a 404.
- [ ] Service worker registers on localhost.
- [ ] Offline page appears when network is unavailable.
- [ ] Offline SOS queue flushes after network returns.

## Responsive and Accessibility

- [ ] Test at 360px mobile width.
- [ ] Test at tablet and desktop widths.
- [ ] Keyboard can move through form controls.
- [ ] Focus outline is visible.
- [ ] Reduced-motion setting is respected.
- [ ] No console JavaScript errors.
- [ ] No broken links or missing local assets.

## Honest Demo Label Check

- [ ] Twilio absent: delivery is shown as development/simulated.
- [ ] Blockchain absent: UI says signed-ID fallback.
- [ ] IoT: UI says device signal is simulated.
- [ ] AI: UI explains synthetic training data.

## Final 2026 Verification

- [x] IsolationForest retrained with the installed scikit-learn version.
- [x] Server startup completed without ML InconsistentVersionWarning.
- [x] `/api/health` returned HTTP 200.
- [x] `/api/anomaly/check/{tourist_id}` returned findings successfully.
- [x] `/api/dashboard/live-locations` returned seeded demo locations.
- [x] Unknown HTML routes render the custom 404 page.
- [x] Unknown API routes return JSON status 404.
- [x] PWA manifest and service worker returned HTTP 200.
- [x] All 9 pytest tests passed.
