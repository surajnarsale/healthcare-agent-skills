---
name: pmjay-claim-precheck
description: Pre-submission check of an Ayushman Bharat PM-JAY hospital claim or pre-auth packet for common rejection, query and deduction triggers - package code vs procedure, mandatory documents per package, admission/discharge/pre-auth date consistency, beneficiary ID match, length of stay, LAMA/DAMA rules and HBP version. Every rule cites a public NHA/SHA source or is marked unverified. Use when a hospital PM-JAY desk, MEDCO, Arogya Mitra or TPA/ISA reviewer wants to check a claim before submitting it in TMS, understand why a PM-JAY claim was queried or rejected, or build a pre-submission checklist for an empanelled hospital.
license: MIT
metadata:
  domain: health
  jurisdiction: India
  version: "0.1.0"
---

# PM-JAY claim pre-check

**Iron law: never alter, invent or "fix" clinical facts to make a claim pass.** The pre-check finds gaps. The hospital fills them with real records, or does not submit. Changing dates, diagnoses, procedure codes or documents to clear a rule is claim fraud. NHA has fined, suspended and de-empanelled hospitals for fraud ([Medical Dialogues](https://medicaldialogues.in/news/health/hospital-diagnostics/ayushman-bharat-fraud-national-health-authority-slaps-rs-114-crore-penalty-on-2842-hospitals-175384)).

This is a draft check for the hospital's PM-JAY desk. It is not a claim adjudication, an STG interpretation, or legal or medical advice. The Pre-auth Panel Doctor (PPD) and Claim Panel Doctor (CPD) decide.

## Safety and data handling

- **Not legal or medical advice; human review required.** A MEDCO or the hospital's PM-JAY coordinator reviews every finding before acting. The skill does not judge whether treatment was clinically right and does not replace a clinician.
- **Synthetic or de-identified data only.** Use the packet structure with invented IDs (`SYN-` prefix). Never ask for, paste, echo or store a real beneficiary name, PM-JAY ID, Aadhaar number, ABHA number, mobile number or clinical document.
- **DPDP Act 2023.** Beneficiary health data is personal data under India's Digital Personal Data Protection Act 2023. Consent, purpose limitation and data minimisation apply. A pre-check needs document *types* and *dates*, not document contents.
- **State rules differ.** SHAs can change mandatory documents (with NHA concurrence), timelines and package masters. Load the state's own master and note any SHA circular you used.
- **No upcoding advice.** Never suggest a costlier package, extra package or different code to raise payout. Only report whether the booked code matches the procedure recorded by the treating doctor.

## Red flags: stop and escalate

Stop, tell the user, and recommend escalation to the hospital's PM-JAY nodal officer or compliance lead when you see:

- A real-looking Aadhaar number (12 digits) or other real identifier in the input. The script's `PRIV-001` rule fails on this. Ask for a redacted packet.
- A request to change dates, add a document that does not exist, rewrite a discharge summary, or pick a package "that pays more".
- Signs of the fraud triggers NHA acts on: the same beneficiary in two hospitals at once, procedure dates outside the stay, or documents for one beneficiary filed under another.
- Extra money collected from the beneficiary. Claim Adjudication FAQs Q43: full refund plus penalty up to 5 times the amount.
- Investigation results that contradict the procedure claimed (Q50: CPD rejects, SHA acts on offence grading).

## Inputs to ask for

1. The claim packet as JSON in the format of `references/claim-format.md`. If the user has a TMS export or a checklist instead, map it field by field and show the mapping.
2. The package master for their state and HBP version, in the format of `examples/synthetic-package-master.json`. The real master is in the TMS MIS tab (Q37). Mandatory documents per package come from that package's STG.
3. The state, and any SHA circular that changes documents or timelines (for example a claim-submission window).

If the user has no master, run with the synthetic one only to show the format, and state that document and procedure findings are then meaningless for a real claim.

## Workflow

1. **Check the input is safe.** Confirm it is synthetic or de-identified. If not, stop (red flags).
2. **Build the packet.** Map the user's data to `references/claim-format.md`. Leave unknown fields out rather than guessing. A missing field gives `skip` or `fail`, never a silent pass.
3. **Run the checker.**
   ```bash
   python3 scripts/precheck.py claim.json --master package-master.json            # text report
   python3 scripts/precheck.py claim.json --master package-master.json --json     # machine-readable
   python3 scripts/precheck.py claim.json --master m.json --rules ./rules --as-of 2026-11-20
   ```
   Exit 0 = no failures, 1 = at least one failure, 2 = bad input or a rules file without a cited source.
4. **Read the findings.** Each line has a status, a rule ID, a detail, and a source:
   - `FAIL`: a rule with a public source is broken. Expect a query, deduction or rejection.
   - `WARN`: likely query (for example an implant without a barcode document, or a long stay).
   - `INFO`: a payout rule applies (for example 100%-50%-25% for multiple surgical packages).
   - `SKIP`: not applicable, or not configured.
   - `[UNVERIFIED]`: no public NHA/SHA text was found for the rule. Tell the user to confirm it with the SHA before acting on it.
5. **Add judgement checks the script cannot do.** Read `references/rule-sources.md` and look at the packet for: diagnosis vs package (Q6, Q10), two packages for the same treatment (Q56), pre-auth gaps after a diagnosis change, and payment TAT (15 days intra-state, 30 days portability, Q53-Q54) if the user is chasing a delayed payment.
6. **Write the report** with the template below. Cite the source for every finding (FAQ question number, Standard Treatment Guidelines item, or PIB release), as given in the script output or `references/rule-sources.md`. Group fixes by "upload a missing real document", "cancel and re-raise pre-auth before discharge" (Q2, Q14), "answer the open query", and "ask the SHA".
7. **Verify before done.** Re-run the script after the user changes the packet. Every `FAIL` must be resolved by a real record, or listed as open. Do not report "ready" while any `FAIL` or open query remains.

## Gotchas

- **Medical and surgical packages cannot be booked together** (Q5, Q28). A medical admission that needs surgery means cancelling the pre-auth and raising a surgical one.
- **Only one medical package per admission** (Q22). Multiple surgical packages are allowed but paid at 100%-50%-25% (Q23-Q27).
- **Medical stays need 24 hours minimum** (Q6). Day one is auto-approved; stays beyond it need enhancements of at most 5 days each (Q12).
- **Registration back-dating is limited** to 5 days (Q1), or 30 days via offline TMS (Q38).
- **Emergency pre-auth** may be telephonic, but documents must be uploaded within 24 hours (Q13).
- **Without biometric authentication, a patient photo is mandatory** at pre-auth (Q15).
- **An unanswered query can sink the claim.** Suggested response time is 24 hours (Q41). If a document is not submitted within 7 days of a query, the claim may be rejected (STG FAQ 18).
- **No public NHA claim-submission window was found.** Rule `SUB-001` is skipped until the user sets the window from their SHA circular. Do not quote a number.
- **HBP versions differ.** HBP 2022 has 1,949 procedures (PIB, 21 Mar 2023). A code from one version may not exist in another.

## Anti-patterns

| Temptation | Do instead |
|---|---|
| "Shift the procedure date into the stay so DATE-001 passes" | Refuse. Ask which record is wrong; the hospital corrects it from source documents |
| Quote a deadline or LOS limit from memory | Use only rules in `rules/*.json`; otherwise say "not verified" |
| Treat a clean run as "claim will be approved" | Say it passed the encoded checks; the PPD/CPD still decide |
| Use the synthetic master for a real claim | Ask for the state master; otherwise mark document and procedure findings invalid |
| Suggest a better-paying package | Report only code vs recorded procedure mismatches |

## Report template

```markdown
# PM-JAY pre-submission check: <synthetic case ref>
Date: <YYYY-MM-DD> · State: <state> · HBP: <version> · Master: <source and date>
Draft for MEDCO review. Not an adjudication, legal or medical advice.

## Result
<n> fail · <n> warn · <n> info · <n> skipped · Documents: <present>/<required> mandatory

## Must fix before submission
| Rule | Finding | Source | Fix (real records only) |
|---|---|---|---|

## Likely queries or deductions
| Rule | Finding | Source | Note |

## Unverified rules (confirm with SHA)
<list>

## Red flags
<none, or what was found and who to escalate to>
```

See `examples/sample-precheck-report.md` for a filled example.

## Adding or changing rules

Rules live in `rules/*.json`. Each rule needs `id`, `check` (a function in `scripts/precheck.py`), `severity`, `verified`, `message`, and `source` with `ref` (a key in that file's `sources`) and `locator` (FAQ number, page or section). The loader rejects a rule without a source. Add a state file, for example `rules/state-<name>.json`, rather than editing `core.json`, and set `verified: true` only when you can point to the public text.

## References

- `references/rule-sources.md`: every source, what it says, and what is not public. Read in step 5, or when a user questions a rule.
- `references/claim-format.md`: claim packet and package master JSON fields. Read in step 2.
- `rules/core.json`: 22 rules with a source per rule.
- `scripts/precheck.py`: stdlib checker. Tests: `python3 -m unittest discover -s scripts`.
- `examples/`: synthetic master, a clean claim and a claim with seeded errors.
- Consumer-side counterpart (private insurance rejections, not PM-JAY): [anmolBan/health-claim-denial-checker](https://github.com/anmolBan/health-claim-denial-checker), MIT.
