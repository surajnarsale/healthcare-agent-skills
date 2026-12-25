# Identifier formats and checks

Read this when a finding is disputed, or before adding a recognizer.
All examples below are synthetic test values, not real people.

| Entity | Format | Validation | Source of truth |
|---|---|---|---|
| `IN_AADHAAR` | 12 digits, first digit 2-9, often `XXXX XXXX XXXX` | Verhoeff checksum on all 12 digits | UIDAI. Presidio ships `InAadhaarRecognizer` with the same check |
| `IN_ABHA_NUMBER` | 14 digits, usually `XX-XXXX-XXXX-XXXX` | No public checksum. Bare 14 digits need ABHA/ABDM/health-id context | ABDM (NHA) |
| `IN_ABHA_ADDRESS` | `handle@abdm` (production) or `handle@sbx` (sandbox). Older docs use `@ndhm` | Suffix match | ABDM |
| `IN_PAN` | `AAAAA9999A`. 4th char is holder type (`P` = person) | Format plus context (`pan`, `income tax`) | Income Tax Dept. Presidio ships `InPanRecognizer` |
| `US_NPI` | 10 digits, starts with 1 or 2 | Luhn over `80840` + first 9 digits | CMS NPPES. Presidio ships `UsNpiRecognizer` |
| `MRN_OR_UHID` | Free-form, per hospital | Needs a key such as `mrn`, `uhid`, `patient_id`, `ip_no`; must contain a digit | Local |
| `US_SSN` | `XXX-XX-XXXX` | Excludes 000/666/9xx area, 00 group, 0000 serial | SSA |

## Checksum notes

- **Verhoeff** catches all single-digit errors and all adjacent transpositions. Synthetic valid
  Aadhaar-format values for tests: `234567890124`, `987654321012`. Change the last digit and they fail.
- **NPI Luhn**: the constant `80840` is the ISO card-issuer prefix for US health. `1234567893` is the
  CMS-documented example and is valid. `1234567890` is invalid.
- An NPI is a **provider** identifier, published in NPPES. It is not patient PHI by itself. Report it as
  "provider identifier" with low severity unless it is paired with patient data.

## HIPAA Safe Harbor identifiers (45 CFR 164.514(b)(2))

Names; geographic units smaller than a state (with the 3-digit ZIP rule); dates other than year
related to the individual, and ages over 89; phone; fax; email; SSN; medical record number; health
plan beneficiary number; account number; certificate/license number; vehicle identifiers; device
identifiers; URLs; IP addresses; biometric identifiers; full-face photos; any other unique identifying number.

`phi_scan.py` covers emails, SSN, MRN and the India/US IDs above. Names, dates, locations, phone and IP
need Presidio's NER and pattern recognizers (`presidio_adapter.py` without `--pattern-only`).
