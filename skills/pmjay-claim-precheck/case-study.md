# Case study: PM-JAY claim pre-check

## Problem

Empanelled hospitals lose time and money to queried, deducted and rejected PM-JAY claims. The evidence:

- **Scale.** 31,466 hospitals are empanelled under AB PM-JAY, about 14,194 of them private (Jul 2025). ([PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2149693))
- **Strict enforcement.** 3.56 lakh fraudulent claims were rejected (Mar 2025). NHA has fined, suspended or de-empanelled thousands of hospitals, with ₹114-122 crore in penalties. ([Business Today](https://www.businesstoday.in/personal-finance/insurance/story/centre-rejects-356-lakh-fraudulent-claims-under-ayushman-bharat-scheme-check-details-467748-2025-03-12), [Medical Dialogues](https://medicaldialogues.in/news/health/hospital-diagnostics/ayushman-bharat-fraud-national-health-authority-slaps-rs-114-crore-penalty-on-2842-hospitals-175384))
- **Payment delays.** Hospitals report delays and debt. ([Scroll](https://scroll.in/article/1064819/modi-governments-insurance-scheme-pushes-hospitals-into-debt-threatening-patient-admissions)) NHA's target is payment within 15 days of submission, 30 for portability, queries included (Claim Adjudication FAQs Q53-Q54).
- **The payer side is automating, the hospital side is not.** NHA ran an AI auto-adjudication hackathon in 2026. No public hospital-side pre-submission product was found. ([Medical Dialogues](https://medicaldialogues.in/news/health/ab-pm-jay-hackathon-2026-nha-recognises-winners-for-ai-solutions-in-healthcare-claims-170392))

## What it does

An agent skill plus a stdlib Python checker. It reads a de-identified claim packet (JSON) and the state package master. It runs 22 rules from `rules/core.json`. Each rule cites a public source:

- **Package:** code in the master, HBP version, no medical + surgical mix, one medical package only, 100%-50%-25% for multiple surgeries, gender fit, procedure under the booked package.
- **Documents:** mandatory pre-auth and claim documents per package, patient photo without biometrics, implant barcode, LAMA/DAMA documents and payout.
- **Dates:** procedure inside the stay, registration back-dating limit (5 days, 30 offline), pre-auth before treatment, emergency documents within 24 hours.
- **Stay:** 24-hour minimum for medical packages, enhancements of at most 5 days each, an outlier warning.
- **Beneficiary and queries:** the same ID on every document; open queries against the 7-day rejection risk.
- **Privacy:** fails on any Aadhaar-like number.

Rules without public text are tagged `[UNVERIFIED]` (beneficiary ID match, LOS outlier), or skipped until configured (claim-submission window). The skill refuses to change clinical facts to make a rule pass.

## Demo walkthrough (synthetic data)

1. `python3 scripts/precheck.py examples/synthetic-claim-clean.json --master examples/synthetic-package-master.json` gives "0 fail, 0 warn" and exit 0.
2. The same command on `examples/synthetic-claim-flawed.json` gives 14 fail, 3 warn, exit 1. It catches a medical + surgical mix, a procedure under the wrong package, a procedure dated after discharge, a 7-day registration back-date, pre-auth after treatment, a 7-day enhancement, missing documents, a discharge summary filed under another beneficiary ID, and a query open for 8.9 days.
3. `examples/sample-precheck-report.md` shows that output as the MEDCO-facing report, with fixes grouped and red flags called out.
4. Delete a rule's `source` in a copy of `rules/core.json`. The loader exits 2 with "needs source.ref and source.locator".

Tests: `python3 -m unittest discover -s scripts` runs 17 tests.

## Limits

- The package master and per-package STG documents are not bundled. The example master is invented. Real use needs the state's TMS master.
- The main rule source (Claim Adjudication FAQs) is a 2019 document hosted by SHA Uttarakhand that cites NHA guidelines. Figures may have changed since. The full Claims Adjudication Manual was not read.
- No public NHA claim-submission window or LOS ceiling was found. Those rules are unverified or off by default.
- It compares fields only. It does not judge clinical appropriateness or read document contents, and it cannot see TMS-side fraud analytics.
- It is not legal or medical advice, and not an adjudication. The PPD/CPD decide. A human reviews every report.
