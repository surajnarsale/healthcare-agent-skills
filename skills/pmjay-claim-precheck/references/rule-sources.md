# Rule sources

Use in workflow step 5, or when a user questions a rule. Every rule in `rules/core.json` points to one of these sources. Sources were read on 2026-12-22.

## Contents

1. Sources used
2. What each source says (rules encoded)
3. Rules a reviewer applies by judgement (not scripted)
4. Not verified from a public source
5. Sources tried but not read

## 1. Sources used

| Ref | Source | Publisher, date | Notes |
|---|---|---|---|
| CAF | [Claim Adjudication FAQs (AB PM-JAY)](https://sha.uk.gov.in/ScannedDocs/WebSite/Uploads/CLAIM_ADJ/Claims%20Adjudication%20FAQs.pdf) | Hosted by State Health Agency Uttarakhand. The text says "As per NHA guidelines" throughout. PDF dated 2019-12-13 | 67 Q&As on admission, pre-auth, packages, queries, fraud, claim processing. Older than HBP 2022, so check whether your SHA has updated any figure |
| STGFAQ | [FAQs for Standard Treatment Guidelines](https://sha.uk.gov.in/ScannedDocs/WebSite/Uploads/STAND_TREAT/FAQs-for-STG-Approved.pdf) | National Health Authority, Version 1.1, 2020 | STGs define per-package mandatory documents and TMS questionnaires |
| PIB-HBP2022 | [PIB release, 21 Mar 2023](https://pib.gov.in/PressReleasePage.aspx?PRID=1909082) | MoHFW via PIB | "launched revised Health Benefit Packages (HBPs) on 06th April, 2022. HBP 2022 consists of 1,949 treatment procedures" |
| LOGIC | Internal consistency | - | Used only where no public rule text was found. Such rules are `verified: false`, except pure date order and the privacy rule |

Per-package mandatory documents live in each package's STG on pmjay.gov.in (`/standard_treatment_guidelines`, per STGFAQ Q6). They are **not** bundled here. Load them into the package master.

## 2. What each source says (rules encoded)

| Rule | Source text (short quote or paraphrase) |
|---|---|
| PKG-001, PKG-007 | CAF Q2: a wrong package is cancelled and a new pre-auth/claim raised "with right package code before discharge". Q56: hospital "paid only for the surgery performed". Q37: package master in the MIS tab |
| PKG-002 | PIB-HBP2022: HBP 2022 is a distinct, revised package list |
| PKG-003 | CAF Q5: "Medical and Surgical packages cannot be booked together." Q28 repeats it |
| PKG-004 | CAF Q22: "Booking of multiple medical packages is not allowed under PMJAY." |
| PKG-005 | CAF Q23-Q27: multiple surgical packages allowed; "rule of 100%-50%-25%" by cost |
| PKG-006 | STGFAQ process Q20: TMS warns on package vs gender mismatch for MEDCO, PPD and CPD |
| DOC-001 | CAF Q15: "uploading of all mandatory documents for the selected package is compulsory" when raising pre-auth |
| DOC-002 | CAF Q47: if mandatory documents are not provided, "The claim can be justifiably repudiated". Q57: each package has a defined document set. STGFAQ process Q15 |
| DOC-003 | CAF Q15: without biometric authorization, "patient's photograph is also required" |
| DOC-004 | STGFAQ process Q5: "Barcode for implant is asked only in those cases where implant has been used" |
| DOC-005 | CAF Q46: LAMA/DAMA before surgery, no payment; after surgery, 75% with daily case sheets, surgical notes and indemnity consent; medical, per-day rate with daily clinical notes and indemnity consent |
| DATE-002 | CAF Q1: TMS registration "back dated, up to 5 days maximum". Q38: offline TMS up to 30 days |
| DATE-003 | CAF Q13: pre-auth before treatment for packages that need it; emergency telephonic pre-auth with documents "uploaded within 24 hours" |
| LOS-001 | CAF Q6: "Minimum of 24 hours stay is required" for medical packages |
| LOS-002 | CAF Q12: first day auto-approved; enhancement "approved maximum up to 5 days at a time" |
| QRY-001 | STGFAQ process Q18: if a queried document "is not submitted in 7 days, the claim may be rejected". CAF Q41: suggested query response time 24 hours |

## 3. Rules a reviewer applies by judgement (not scripted)

These need reading the packet, not field comparison. Mention them in the report when relevant.

- CAF Q6 and Q10: the diagnosis must match the package. If a medical package was auto-approved and the diagnosis changed, cancel and re-book, "otherwise the claim may be rejected by the CPD".
- CAF Q14: an extra surgery found after pre-auth means cancelling and re-raising.
- CAF Q16-Q19: 3 days pre-hospitalisation and 15 days post-hospitalisation are inside the package; the beneficiary must not be charged.
- CAF Q31: what cannot go under the unspecified surgical package (medical treatment, standalone diagnostics, medicines, government-reserved packages).
- CAF Q43: extra money collected means full refund plus penalty up to 5 times. Treat it as a red flag.
- CAF Q50: adverse investigation findings mean CPD rejection and SHA action.
- CAF Q53-Q54: claims are adjudicated and paid within 15 days of submission (30 for portability), queries included. Use this when a user chases a delayed payment.
- STGFAQ process Q4, Q9, Q13: SHAs can relax mandatory documents only with NHA concurrence. Portability cases use the national list.

## 4. Not verified from a public source

| Rule | Status | What to do |
|---|---|---|
| SUB-001 claim-submission window after discharge | No public NHA number found | Skipped until `max_days_after_discharge` is set from the user's SHA circular |
| LOS-003 LOS outlier | No public NHA threshold found | Warn only, using `typical_los_days` from the master and a 2x factor |
| BEN-001 beneficiary ID consistency | Common-sense check; no rule text found that lists it | Fails as a consistency error, tagged `[UNVERIFIED]` |
| Geo-tagged or time-stamped photo requirements | Not found in the sources read | Not encoded. Follow the package STG |
| The full Claims Adjudication Manual | Referenced by STGFAQ Q17 at pmjay.gov.in/resources/documents; not read | Read it if accessible and add rules with exact section numbers |

## 5. Sources tried but not read

- `nha.gov.in/img/resources/Operation Manual for AB PM-JAY.pdf` and `HBP-2.2-manual.pdf` returned an HTML page instead of a PDF on 2026-12-22.
- `pmjay.gov.in/standard_treatment_guidelines` did not respond on 2026-12-22.
- No rule in `core.json` relies on these.
