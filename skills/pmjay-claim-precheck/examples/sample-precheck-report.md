# PM-JAY pre-submission check: SYN-CASE-0002 (synthetic)

Date: 2026-11-20 · State: (synthetic) · HBP: claim says HBP 2.0 · Master: `examples/synthetic-package-master.json` (invented codes)
Draft for MEDCO review. Not an adjudication, legal or medical advice.

Produced by: `python3 scripts/precheck.py examples/synthetic-claim-flawed.json --master examples/synthetic-package-master.json`

## Result

14 fail · 3 warn · 0 info · 4 skipped · Documents: 5/9 mandatory present (pre-auth 2/3, claim 3/6)

## Must fix before submission

| Rule | Finding | Source | Fix (real records only) |
|---|---|---|---|
| PKG-002 | Claim says HBP 2.0, master is HBP 2022 | PIB 21 Mar 2023 | Confirm which HBP applies to the admission date with the SHA; re-book under the right version |
| PKG-003 | Medical SYN-MG-01 and surgical SYN-SG-02 booked together | CAF Q5, Q28 | Cancel the medical pre-auth and raise a surgical one (Q5) |
| PKG-007 | Procedure SYN-SG-01A is not under package SYN-SG-02 | CAF Q2, Q56 | Ask the treating doctor which procedure was done; re-book before discharge |
| DOC-001 | SYN-MG-01 pre-auth missing `blood_report` | CAF Q15 | Upload the real report, if it exists |
| DOC-002 | Claim missing `blood_report`, `daily_clinical_notes` (MG-01), `intraop_photo` (SG-02) | CAF Q47, Q57 | Upload real documents; do not create them after the fact |
| DOC-003 | No biometric auth and no patient photo | CAF Q15 | Attach the photo taken at registration |
| DATE-001 | SG-02 procedure on 2026-11-11, after discharge on 2026-11-10 | Logic | Check which date is wrong in the source record. Do not edit to fit |
| DATE-002 | Registered 7 days after admission (limit 5) | CAF Q1 | Escalate to SHA; online back-dating is capped |
| DATE-003 | Pre-auth 15:00, treatment 11:00, not an emergency | CAF Q13 | Explain to the PPD; if it was an emergency, document it |
| LOS-002 | Stay 9 days, approved 8; one enhancement of 7 days (max 5) | CAF Q12 | Raise enhancements in steps of 5 days or fewer |
| BEN-001 `[UNVERIFIED]` | Discharge summary carries SYN-BEN-0020, claim SYN-BEN-0002 | Logic | Red flag: possible wrong-patient document. Check before anything else |
| QRY-001 | Query open 8.9 days (rejection possible after 7) | STG FAQ Q18, CAF Q41 | Answer today with the real notes |

## Likely queries or deductions

| Rule | Finding | Source | Note |
|---|---|---|---|
| DOC-004 | Implant used in SG-02, no `implant_barcode` | STG FAQ Q5 | Attach the barcode sticker |
| LOS-003 `[UNVERIFIED]` | 8.1 days vs typical 3 (MG-01) and 2 (SG-02) | Logic | Expect a query; daily notes must justify the stay |

## Unverified rules (confirm with SHA)

- SUB-001 claim-submission window: skipped, no public NHA number. Set it from the SHA circular.
- LOS-003 and BEN-001 as above.

## Red flags

- BEN-001: a document carries another beneficiary ID. Escalate to the PM-JAY nodal officer before submitting.
- DATE-001: procedure date after discharge. Treat as a record error to investigate, not a field to edit.
