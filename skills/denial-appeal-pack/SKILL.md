---
name: denial-appeal-pack
description: Turns a denied US health insurance claim into a cited appeal pack for a small practice or billing team. The pack has a CARC/RARC triage with an appeal-or-resubmit decision, a sourced appeal deadline, a draft letter that cites the policy, LCD or NCD and the chart line by line, and an outcomes tracker. Use when the user has a denial, EOB, remittance (835), "CO-50", "medical necessity" or "prior auth" rejection, asks "should we appeal this", "how long do we have to appeal", "write an appeal letter", wants to rank a denial queue, or wants to track appeal win rates.
license: MIT
metadata:
  domain: health
  jurisdiction: US
  version: "0.1.0"
  extends: "microsoft/cat-agent-skills denials-appeals-response (MIT); Anthropic Claude for Healthcare CMS Coverage connector"
---

# Denial appeal pack

**Iron law: no citation, no claim.** Every fact in an appeal must point to the remit, the policy (or LCD/NCD) or the chart. If you cannot cite it, mark it `[UNVERIFIED]` and list it for the human reviewer. Never invent a code, a policy section, a deadline or a clinical fact.

This skill is a thin layer for small practices that work denials themselves. It **extends** two upstream tools and does not rebuild them.

## Use upstream first

| Need | Use this when available | What this skill adds |
|---|---|---|
| Classify the denial, retrieve policy, assemble evidence, draft by level | Microsoft [`denials-appeals-response`](https://github.com/microsoft/cat-agent-skills/tree/main/submissions/denials-appeals-response) (MIT): `denial-classify`, `policy-retrieve`, `evidence-assemble`, `deadline-track`, `appeal-draft` | Self-serve flow for one person in one sitting. A ready CARC/RARC to action map. A sourced deadline table: upstream ships `payer-appeal-windows.json` as `[TO CONFIGURE]`. An outcomes tracker. |
| Medicare LCD / NCD text and IDs | Anthropic CMS Coverage MCP connector in [anthropics/healthcare](https://github.com/anthropics/healthcare) (`https://hcls.mcp.claude.com/cms_coverage/mcp`). Use the ICD-10 and NPI Registry connectors from the same plugin to check codes and NPIs. | Line-item mapping of LCD/NCD criteria to chart lines |

- Check whether these are installed or connected. If they are, call them for their steps and use this skill for the gaps above.
- If they are not, run the workflow below on its own.
- Do not copy upstream text into outputs or into this skill. The anthropics/healthcare repo has no license file, so install it and use it, but never copy from it.

## Inputs to ask for (minimum necessary)

1. The denial notice, EOB or remit lines: claim ID, line, codes, amounts, group code, CARC, RARC, payer message, notice date and the date received.
2. Payer type: `medicare-ffs`, `medicare-advantage`, `medicaid-managed-care`, `erisa-group-health`, `commercial-contracted` or `other`.
3. The governing policy text, or its ID so you can fetch it.
4. The chart documents for the denied date of service. Ask only for those.

## Workflow

1. **Triage.** Put the denials in a CSV in the `examples/denials.csv` format, then run:
   `python3 scripts/appeal_helper.py triage denials.csv --today YYYY-MM-DD`
   For each claim it returns:
   - an action: `appeal`, `correct-resubmit`, `bill-other-payer`, `verify`, `not-appealable` or `UNKNOWN`;
   - the due date, days left, a flag (`EXPIRED`, `URGENT` for 14 days or less, `UNKNOWN-DEADLINE`) and the regulation it used;
   - the queue order: unknown deadlines first, then the soonest due date, then the highest amount.

   For the meaning of any code the script calls `UNKNOWN`, read `references/carc-rarc-strategy.md`, then check x12.org.
2. **Stop if the claim should not be appealed.**
   - `correct-resubmit` (for example MA130 or CO-16): fix the claim and resubmit it. The timely filing limit applies, not the appeal window.
   - `bill-other-payer`: send the claim to the right payer.
   - `not-appealable`: post the adjustment.
   - Tell the user why, and cite the code.
3. **Get the deadline right.** Read `references/appeal-deadlines.md` whenever the payer type, level or clock start is unclear, or the result is `UNKNOWN`. A contract or plan document can override the table. Ask for it when it exists.
4. **Get the governing policy.**
   - Medicare FFS with N115 or N386: get the LCD or NCD and its billing article from the CMS Coverage connector. Record the ID, version and section.
   - Other payers: use the policy the user supplies or names. If you cannot get the text, stop and ask. Never paraphrase from memory.
5. **Map each criterion to evidence.** Make one row per policy criterion with three parts: the criterion quote, the chart fact, and both citations. If a criterion is **not met**, say so. Do not argue around it. Escalate (see below).
6. **Draft the letter** with `references/letter-template.md`. Read it before drafting. Put `DRAFT - FOR HUMAN REVIEW` at the top and fill "Open items for reviewer".
7. **Log it** in a tracker CSV copied from `assets/tracker-template.csv`. Fill `source_of_deadline`. To report outcomes, run:
   `python3 scripts/appeal_helper.py summary tracker.csv`
   It reports counts by status, the overturn rate among decided appeals, the total recovered, and wins by CARC.

## Verify before you hand over

- [ ] Every sentence in the letter has a `[Remit|Policy|LCD|NCD|Chart ...]` citation, or it is listed in Open items.
- [ ] Each code in the letter appears in the source remit, and its meaning was checked on x12.org or is labeled a paraphrase.
- [ ] The due date comes from the script or a cited contract. The days left are stated.
- [ ] No diagnosis or procedure code was changed to fit the policy.
- [ ] The output says it is a draft that a human must review, sign and submit.

## Example

Input: `examples/case-001/` holds a synthetic remit (CO-50/N130 on CPT 72148), a synthetic payer policy and a synthetic chart note. Output: `examples/case-001/appeal-letter.md`. Triage of `examples/denials.csv` with `--today 2026-12-22` gives:

| claim | flag | due | action |
|---|---|---|---|
| SYN-1004 | UNKNOWN-DEADLINE | UNKNOWN | verify (CO-197: find the auth number) |
| SYN-1005 | EXPIRED | 2026-12-09 | verify |
| SYN-1002 | URGENT | 2026-12-23 | appeal (N115: get the LCD) |
| SYN-1003 | | 2027-02-03 | correct-resubmit (MA130: no appeal rights) |
| SYN-1001 | | 2027-05-05 | appeal |

## Gotchas

| Temptation | Reality |
|---|---|
| "The diagnosis on the policy list is close, so swap it in." | That is upcoding, and it is fraud. Code only what is documented. |
| "I remember roughly what this LCD says." | LCDs change. Fetch the current text and cite its ID and section, or mark it unknown. |
| "MA130 is a denial, so appeal it." | MA130 means no appeal rights. Correct the claim and submit a new one. |
| "The deadline is probably 90 days." | Use the table or the contract. If you have neither, it is `UNKNOWN`. Ask. |
| "Add a stronger clinical story." | Add nothing that is not in the chart. A query to the clinician is the right route. |
| "The deadline passed, but write it anyway." | Say it expired. Check for reopening (Medicare: 1 year, 42 CFR 405.980) or good cause, and escalate. |

## Safety

- This is not legal, billing-compliance or medical advice. It does not diagnose, prescribe or replace a clinician's judgment or a certified coder's review.
- **Human review is required before submission.** A licensed or authorized person must check, sign and submit every letter. This skill never submits, emails, faxes or uploads anything.
- **Never fabricate.** Codes, policy IDs, sections, deadlines and clinical facts must come from cited sources. Use the current official text: x12.org code lists, eCFR, the CMS Coverage database and the payer's policy. If something is not available, write `UNKNOWN`.
- **Jurisdiction:** the deadlines here are US federal rules. State law, plan documents and provider contracts can change them. This skill does not cover India or other countries.

### PHI handling

- Process files locally. The helper script uses no network.
- Use the minimum necessary information. Ask only for the denied claim's remit lines and the chart for that date of service. In logs and trackers, use the member ID, not the full identity.
- Never send PHI to a third-party service, model, connector or website unless the practice has a Business Associate Agreement (BAA) with it under HIPAA. Policy lookups such as LCD/NCD search need no PHI, so send only codes.
- Keep `examples/` synthetic. Never commit real claims to this repo.

## Red flags / escalate

Stop drafting and hand over to the practice lead, the compliance officer or a lawyer when:

- the deadline is `EXPIRED`, or 7 days or less remain;
- a policy criterion is not met by the chart, or the chart contradicts the claim;
- someone asks you to change codes, dates or documentation to win;
- a CO-197 denial has no auth on file, for a non-urgent service;
- B7 or other credentialing or enrollment denials come up;
- the denial pattern suggests a payer audit, overpayment demand, or fraud or abuse concern;
- the appeal is at the ALJ level or higher (formal hearing), or involves an ERISA lawsuit;
- the patient's safety or care is at risk because of the denial. Tell the clinician now. Do not wait for the appeal.
