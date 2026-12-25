# ABDM milestone checklist (M1, M2, M3)

Contents: 1. Sources and verification status · 2. M1 · 3. M2 · 4. M3 · 5. Cross-cutting

## 1. Sources and verification status

| Source | What it gives | Status |
|---|---|---|
| ABDM sandbox (sandbox.abdm.gov.in, now redirects to https://sandbox.nha.gov.in/) | Entry to HIE-CM, UHI and NHCX sandboxes. Milestone docs and test sheets are shared during onboarding. | Official. The public landing page did not list milestone test cases when checked. |
| ABDM Sandbox Docs mirror: https://kiranma72.github.io/abdm-docs/11-test-cases/milestone-1 , `/milestone-2` , `/milestone-3` | Test-case IDs and wording used below | **Unofficial mirror** of sandbox docs. Names no maintainer. Treat IDs as `(unverified)` until matched against the sheet NHA gave the team. |
| ABDM HIP/HIU guidelines PDF: https://abdm.gov.in:8081/uploads/HIP_HIU_Guidelines_f85df336ec.pdf | Points to the sandbox "Integration and Exit process" and build_hip / build_hiu docs | Official. The server timed out when this skill was written; content not re-read. |
| DHIS operational guidelines: https://abdm.gov.in:8081/uploads/Operational_Guidelines_DHIS_0500f58100.pdf | Integration needs M1, M2 and M3 plus an NHA production key | Official |
| ABDM Health Data Management Policy: https://abdm.gov.in:8081/uploads/health_management_policy_bac9429a79.pdf | Consent, purpose limitation, HIP/HIU duties | Official |
| ABDM dev forum: https://devforum.abdm.gov.in/t/regarding-m1-m2-m3-testcases/7525 , https://devforum.abdm.gov.in/t/will-m1-alone-get-prod-license/7004 , https://devforum.abdm.gov.in/t/how-to-implement-m3/7537 | Real developer questions; a reply says M1 and M2 come before M3 | Community, not policy |

Rule for the report: when an item's only source is the mirror or the forum, append `(unverified)` to the item name.

## 2. M1: ABHA creation, verification, linking

Applies to every integrator. Optional items are marked "(opt)" in the mirror; record them but do not count them as blocking.

| ID | Item (paraphrased from mirror) | Evidence to look for |
|---|---|---|
| CRT_ABHA_101 | Create ABHA through Aadhaar OTP | Backend handler for the Aadhaar OTP enrolment flow |
| CRT_ABHA_102 | Show ABDM-published consent text and record agreement | Consent text constant + stored agreement flag/timestamp |
| CRT_ABHA_103 | Consent in languages other than English (opt) | i18n strings |
| CRT_ABHA_104 | Accept Aadhaar number; error on invalid input | Input validation (12 digits, Verhoeff check if implemented); never logged |
| CRT_ABHA_105 | Receive and enter Aadhaar OTP | OTP input UI + server-side submit |
| CRT_ABHA_106 | Resend OTP at least twice, after 60 s | Timer + resend counter |
| CRT_ABHA_107 | Verify the OTP | Server-side verify call; error handling |
| CRT_ABHA_108 | Communication mobile same as Aadhaar mobile: proceed | Branch in flow |
| CRT_ABHA_109 | Different mobile: send and verify OTP on it | Second OTP path |
| CRT_ABHA_112 | Suggest at least three ABHA addresses | Suggestion API use + UI |
| CRT_ABHA_113 | Show 14-digit ABHA number and ABHA address | Display component; masking in logs |
| CRT_ABHA_114 / 115 | View/download ABHA card, or print number and address on own card | Card download handler |
| CRT_ABHA_2xx | Biometric (fingerprint/face) creation (mostly opt) | Only if the team claims biometric support |
| CRT_ABHA_3xx | Demographic/offline creation (trusted entities only) | Only for entities NHA has allowed |
| CRT_ABHA_4xx | Document-based creation: verify document number, name, date of birth, gender; upload front and back (opt) | Document upload + verification |
| VER/LOGIN items | Verify/login with existing ABHA number or address (OTP) | Verification handler (see the team's sheet for IDs) |
| PROF_ABHA_6xx | Profile view/update, re-KYC (mostly opt) | Profile endpoints |
| LINK_ABHA_701 | Link new ABHA number to an existing ABHA address | Link handler |

Section headings and the 1xx-7xx groups come from the mirror. Pull exact IDs for verification/login and profile items from the team's sheet; the mirror's list was long and is summarised here.

## 3. M2: HIP (care-context linking, consent, health-information push)

| ID | Item (from mirror) | Evidence to look for |
|---|---|---|
| Health_RECORD_CREATION_101 | Create digital health records | Records exist in a structured form that can map to FHIR |
| HIP_INTI_LINK_201/203/205 | HIP-initiated linking: link record to ABHA, user shares OTP, HIP links | Link-init + link-confirm handlers, OTP flow |
| HIP_INTI_LINK_301/303/305 | Same flow via another entry path (per sheet) | As above |
| HIP_INTI_LINK_401/404 | Link via ABHA address | As above |
| HIP_INTI_LINK_501/503/505 | Link after HIP validates demographics | Demographic match logic (name, gender, year of birth) |
| HIP_INIT_NOTIFY_HIECM | Notify HIE-CM when a new record is created and ABHA address not available | Notification call on record creation |
| HIP_INIT_GRANT_CONSENT_ | Save consents granted for an ABHA address | Consent-notify handler persists artefact |
| HIP_INIT_REVOKE_CONSENT | Delete consents when revoked | Revoke handler + test |
| HIP_INIT_EXPIRE_CONSENT | Delete consents when expired | Expiry job or check + test |
| HIP_INIT_ABHA_OPTOUT_DEACTIVATE | Delete ABHA address and all consents when patient opts out | Opt-out handler |
| HIP_INIT_SHARE_CARECONTEXT | Share records for a care context on request | Health-information request handler: validates consent, builds FHIR document bundle, encrypts, pushes to the HIU data-push URL, sends transfer notification |

Also check user-initiated linking (discovery: `on-discover`, `on-init`, `on-confirm` or the V3 equivalents) if the team's sheet includes it. Bundle content for the push is checked in `fhir-validation.md`.

## 4. M3: HIU (consent request, data pull)

| ID | Item (from mirror) | Evidence to look for |
|---|---|---|
| HIU_FLOW_101 | Find patient by ABHA number or address | Patient lookup |
| HIU_FLOW_102 | Create consent request | Consent-request builder: purpose, hiTypes, date range, expiry |
| HIU_FLOW_104 | List initiated consent requests | UI/API listing with status |
| HIU_FLOW_105 | Do not fetch data for a denied request | Guard on status before fetch |
| HIU_FLOW_106 | Fetch data for an approved request | Health-information request + data-push receiver |
| HIU_FLOW_107..113 | Fetch each hiType: DiagnosticReport, Prescription, DischargeSummary, OPConsultation, ImmunizationRecord, HealthDocumentRecord, WellnessRecord | Decrypt + parse + render per hiType |
| HIU_FLOW_202 | Cannot view records once consent is revoked | Revocation purges or hides data |
| HIU_FLOW_301 | Cannot view records after consent expiry | Expiry enforcement |

The mirror lists no HIU_FLOW_103.

## 5. Cross-cutting (all milestones)

- Public HTTPS callback URLs registered for the bridge; callbacks verified (gateway token checked) before processing.
- Request IDs and timestamps on every gateway call; idempotent callback handling.
- Error handling for gateway timeouts and retries.
- Exit process: functional test sign-off, then security audit, then production key. Order and paperwork per the team's sandbox onboarding mail `(unverified)`.
