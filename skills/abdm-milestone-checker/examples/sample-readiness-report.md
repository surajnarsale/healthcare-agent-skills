# ABDM readiness self-check: SyntheticHMIS (example)

Date: 2026-12-22 · Role: HIP · API version: V3 · Reviewer: agent draft, human review pending
**Synthetic example.** The repo, file paths and findings below are invented to show the format. Not an NHA certification. Human review required before use.

## Summary

| Milestone | pass | fail | unknown |
|---|---|---|---|
| M1 (core, non-optional rows) | 6 | 1 | 3 |
| M2 | 5 | 2 | 4 |
| Security | 4 | 2 | 6 |

## Items (excerpt)

| ID | Item | Status | Evidence | Next step |
|---|---|---|---|---|
| CRT_ABHA_101 | Create ABHA via Aadhaar OTP | pass | `backend/abha/EnrolController.java:41`; redacted sandbox log 2026-12-10 shows 200 on enrol | - |
| CRT_ABHA_106 | Resend OTP at least twice after 60 s `(unverified)` | fail | `web/src/abha/OtpStep.tsx:88` timer is 30 s | Set resend timer to 60 s; add test |
| CRT_ABHA_112 | At least 3 ABHA address suggestions `(unverified)` | unknown | Suggestion call found at `AbhaAddressService.java:57`; UI shows list but no test | Add UI test or share screenshot |
| HIP_INIT_GRANT_CONSENT_ | Save granted consents `(unverified)` | pass | `ConsentNotifyHandler.java:33` persists artefact; test `ConsentNotifyTest` | - |
| HIP_INIT_REVOKE_CONSENT | Delete consents on revoke `(unverified)` | fail | Handler sets `status=REVOKED` but data-push path does not check status (`HiRequestHandler.java:72`) | Guard push on consent status; add test |
| HIP_INIT_EXPIRE_CONSENT | Delete consents on expiry `(unverified)` | unknown | No expiry job found (`rg -n -i "expir" backend/consent` returned nothing) | Add scheduled check or check-at-use |
| HIP_INIT_SHARE_CARECONTEXT | Share records for care context `(unverified)` | pass | `HiRequestHandler.java:40-110`; redacted log of push + notify | - |

## FHIR bundles

`python3 scripts/check_fhir_bundle.py samples/opconsult.json`: 0 fail, 1 warn (`bundle.meta.profile` missing).
HL7 validator (`-ig ndhm.in#6.5.0`): not run in this review, so profile conformance = **unknown**.

## Security (excerpt)

| # | Check | Status | Evidence |
|---|---|---|---|
| S1 | No ABDM calls from browser | pass | `rg` over `web/` finds no `abdm.gov.in` or secret; all calls via `/api/abdm/*` |
| S4 | Aadhaar/OTP RSA-OAEP on server `(unverified)` | pass | `AadhaarCrypto.java:19` uses `RSA/ECB/OAEPWithSHA-1AndMGF1Padding` |
| S5 | Certificate refreshed | fail | PEM hard-coded in `AadhaarCrypto.java:8` |
| S7 | Consent artefact verified before push | fail | See HIP_INIT_REVOKE_CONSENT |
| S10 | No identifiers in logs | unknown | Logback has no mask pattern; no real values seen in the redacted sample |

## Red flags found

None in the material reviewed. Logs were redacted by the team before sharing.

## Sources

- Test-case IDs: ABDM Sandbox Docs mirror, https://kiranma72.github.io/abdm-docs/11-test-cases/milestone-2 `(unverified)`
- NRCeS IG: https://nrces.in/ndhm/fhir/r4/index.html (package ndhm.in 6.5.0)
- ABDM Health Data Management Policy: https://abdm.gov.in:8081/uploads/health_management_policy_bac9429a79.pdf
