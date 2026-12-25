# Claim packet and package master format

Use in workflow step 2. All times are ISO 8601 (`2026-11-02T09:00:00+05:30` or `2026-11-02`). The script assumes one time zone (IST) across the packet. Leave a field out if it is unknown; do not guess.

## Claim packet (`claim.json`)

| Field | Type | Used by |
|---|---|---|
| `synthetic` | bool | Marks test data. Set `true` for examples |
| `as_of` | datetime | Date used to age open queries (`--as-of` overrides) |
| `hbp_version` | string, e.g. `"HBP 2022"` | PKG-002 |
| `beneficiary_id` | string, synthetic (`SYN-BEN-0001`) | BEN-001 |
| `patient.gender` | `"M"` / `"F"` / other | PKG-006 |
| `registration.registered_at` | datetime | DATE-002 |
| `registration.biometric_auth` | bool | DOC-003 |
| `registration.offline` | bool, offline TMS | DATE-002 |
| `admission_at`, `discharge_at` | datetime | DATE-001, LOS-* |
| `treatment_started_at` | datetime | DATE-003 |
| `discharge_type` | `normal` / `LAMA` / `DAMA` / `death` | DOC-005 |
| `preauth.raised_at` | datetime | DATE-001, DATE-003 |
| `preauth.emergency` | bool | DATE-003 |
| `preauth.docs_uploaded_at` | datetime, emergency only | DATE-003 |
| `preauth.approved_days` | int, medical; default 1 | LOS-002 |
| `preauth.enhancements[].days` | int | LOS-002 |
| `preauth.beneficiary_id` | string | BEN-001 |
| `packages[].code` | package code from the master | PKG-* |
| `packages[].procedure_code` | procedure code under the package | PKG-007 |
| `packages[].procedure_at` | datetime | DATE-001 |
| `packages[].procedure_done` | bool | DOC-005 |
| `packages[].implant_used` | bool | DOC-004 |
| `documents[].type` | string matching the master's document names | DOC-* |
| `documents[].stage` | `preauth` / `claim` | DOC-001, DOC-002 |
| `documents[].beneficiary_id` | string, as printed on the document | BEN-001 |
| `queries[].raised_at`, `queries[].responded_at` | datetime | QRY-001 |
| `claim_submitted_at` | datetime | SUB-001 |

Document `type` values are free text but must match the master exactly. LAMA/DAMA rules expect `daily_case_sheets`, `operative_notes`, `daily_clinical_notes`, `indemnity_consent`. Missing biometrics expects `patient_photo`. Implants expect `implant_barcode`. These names are set in `rules/core.json` (DOC-005) and `scripts/precheck.py`.

## Package master (`package-master.json`)

```json
{
  "hbp_version": "HBP 2022",
  "packages": {
    "<code>": {
      "type": "surgical | medical",
      "preauth_required": true,
      "gender": "F | M | null",
      "typical_los_days": 3,
      "procedures": ["<procedure code>"],
      "mandatory_docs": {"preauth": ["..."], "claim": ["..."]}
    }
  }
}
```

Fill it from the state's TMS package master (MIS tab) and each package's STG mandatory-document list. `examples/synthetic-package-master.json` uses invented `SYN-` codes and must not be used for a real claim.
