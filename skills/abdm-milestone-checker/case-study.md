# Case study: abdm-milestone-checker

## Problem

- India's ABDM is large and still growing. ABHA IDs passed 79.9 crore in Aug 2025 ([DD News](https://ddnews.gov.in/en/over-79-9-crore-ayushman-bharat-health-accounts-created-centre/)). Records linked to ABHA passed 100 crore in May 2026 ([IANS](https://ianslive.in/ayushman-bharat-milestone-100-crore-health-records-linked-with-abha-accounts--20260522184803)).
- To go live, an integrator has to pass milestones M1, M2 and M3 and then get an NHA production key ([DHIS operational guidelines](https://abdm.gov.in:8081/uploads/Operational_Guidelines_DHIS_0500f58100.pdf)).
- Developers keep asking on the official dev forum what the test cases are and whether M1 alone is enough ([M1/M2/M3 test cases](https://devforum.abdm.gov.in/t/regarding-m1-m2-m3-testcases/7525), [Will M1 alone get Prod License](https://devforum.abdm.gov.in/t/will-m1-alone-get-prod-license/7004)).
- A GitHub search on 2026-12-22 found SDKs, FHIR mappers and milestone implementations, but no open-source readiness checker that maps a codebase to the milestone test cases. The closest are [dimagi/abdm-python-integrator](https://github.com/dimagi/abdm-python-integrator) and [ohcnetwork/care](https://github.com/ohcnetwork/care). Both implement milestones; neither audits them.

## What it does

An agent skill that reads a team's code and redacted sandbox logs. It produces a readiness report with `pass` / `fail` / `unknown` for each item:

- M1 ABHA creation and verification, M2 HIP linking, consent and push, and M3 HIU consent and pull. Item IDs come from a public mirror of the sandbox docs and are marked unverified until checked against the team's official sheet.
- FHIR document bundles. A stdlib Python script pre-screens them for NRCeS DocumentBundle basics: bundle type, identifier, timestamp, Composition first, fixed SNOMED type codes per profile, references that resolve, Patient identifier, and Aadhaar leaks. It then hands off to the official HL7 FHIR validator with package `ndhm.in#6.5.0`, and does not reimplement it.
- Security items: no ABDM calls from the browser, server-side token handling, Aadhaar/OTP RSA-OAEP on the server, consent artefact checks before data moves, and no identifiers in logs.

Its rule is "no pass without evidence". An item with code but no test or log stays `unknown`.

## Demo walkthrough (synthetic data)

1. `python3 scripts/check_fhir_bundle.py examples/synthetic-opconsult-bundle.json` prints 18 PASS lines and "0 fail(s)".
2. Change `"type": "document"` to `"collection"` in a copy. The script prints `FAIL bundle.type ... expected 'document'` and exits 1.
3. Put a 12-digit Aadhaar-like value in a Patient identifier. `privacy.aadhaar` fails, and the skill treats it as a red flag.
4. As a calibration check, the six MIT example bundles in [Nirmitee-tech/abdm-fhir-bundle-examples](https://github.com/Nirmitee-tech/abdm-fhir-bundle-examples) were run through the script on 2026-12-22. All passed with 0 failures, so it raised no false positives on third-party bundles.
5. The HL7 validator (7.0.10, `-ig ndhm.in#6.5.0`) was run on the example on 2026-12-22. An earlier draft passed the script but failed the validator with 3 errors (OPConsult `encounter`, Practitioner and Organization `identifier`). The script now checks those, and the fixed example validates with 0 errors. This is why the skill treats the validator, not the script, as the source of truth.
6. `examples/sample-readiness-report.md` shows the report format on an invented HMIS.

Tests: `python3 -m unittest discover -s scripts` runs 13 tests.

## Limits

- It is not an NHA certification or a security audit. A human reviews every report.
- Test-case IDs come from an unofficial mirror. NHA's current sheet wins.
- Some security rules are documented only on the dev forum: the RSA padding mode, certificate rotation and the Fidelius scheme. They are marked `(unverified)`.
- The script is a pre-screen. Profile conformance needs the HL7 validator. Without Java, that item stays `unknown`.
- The skill never calls ABDM APIs, so it cannot prove runtime behaviour. The team runs the sandbox tests themselves.
- The `abdm.gov.in:8081` guideline PDFs timed out when this was written, so their text was not re-read.
