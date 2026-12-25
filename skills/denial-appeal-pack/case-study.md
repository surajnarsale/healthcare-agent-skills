# Case study: denial-appeal-pack

## Problem

Claim denials cost small US practices time and money. The evidence:

- **Denials take clinician time.** One clinician said denials "doubles the time a doc has to fight over denials and has to hire extra billing staff". Source: [HN comment](https://news.ycombinator.com/item?id=48128914).
- **Denials are rising.** The claim denial rate rose from 9% (2016) to 15% (2023), per Experian. This is a vendor-reported figure. Source: [medwave.io](https://medwave.io/2026/04/denied-claim-appeal-letter/).
- **Appeals often work, but few people file them.** About 54% of private-insurance denials were overturned when appealed, but few patients appeal. Source: [PIRG](https://pirg.org/?p=15034).
- **Open source covers part of the job.** Microsoft's MIT [`denials-appeals-response`](https://github.com/microsoft/cat-agent-skills/tree/main/submissions/denials-appeals-response) covers about 65% of it. Its payer appeal windows ship unset, as `[TO CONFIGURE]`.

## What it does

The skill extends the Microsoft skill and Anthropic's CMS Coverage connector, and does not rebuild either. It adds:

1. **A CARC/RARC to action map.** It covers 22 CARCs and 9 RARCs. Each code gets one action: appeal, correct-and-resubmit, bill another payer, verify, or not appealable. Each code also lists the evidence to gather. The meanings were checked against x12.org on 2026-12-22.
2. **A deadline table with sources.** It covers Medicare FFS (5 levels plus reopening), Medicare Advantage, Medicaid managed care (2 levels) and ERISA group health. Every row cites the regulation, which was checked against eCFR. Commercial contract windows are marked `UNKNOWN` until the user supplies one.
3. **`appeal_helper.py`**, a stdlib script with no network calls. `triage` gives each claim an action, a due date, a flag and a queue order. `summary` reports outcomes from the tracker.
4. **A letter template.** Every sentence carries a `[Policy|LCD|NCD|Chart|Remit]` citation, with one criteria-table row per policy criterion.
5. **A tracker CSV.** It records the deadline source and the outcome for each claim.

## Demo walkthrough (synthetic data)

1. Run `python3 scripts/appeal_helper.py triage examples/denials.csv --today 2026-12-22`. It returns five claims in work order:
   - SYN-1004 has no contract window, so it is flagged `UNKNOWN-DEADLINE`.
   - SYN-1005 (Medicaid MCO) was due 2026-12-09, so it is `EXPIRED`.
   - SYN-1002 (Medicare, N115) is due 2026-12-23, so it is `URGENT`. The date is the notice date + 5 days presumed receipt + 120 days, per 42 CFR 405.942.
   - SYN-1003 has MA130, so the action is `correct-resubmit` with no appeal rights.
   - SYN-1001 is a normal appeal.
2. For SYN-1001, the agent reads the synthetic remit (CO-50/N130 on CPT 72148), the fictional policy EHP-MP-114 and the chart note.
3. The agent maps each criterion to chart lines:
   - §3.1(a) maps to lines 2-3 (7 weeks of PT);
   - §3.1(b) maps to line 4 (worsening);
   - §3.1(c) maps to lines 5-6 (neurological exam).
4. The output is `examples/case-001/appeal-letter.md`. It is marked DRAFT and lists open items for the reviewer. The due date is 2027-05-05, from the ERISA 180-day floor.
5. Run `python3 scripts/appeal_helper.py summary examples/tracker.csv`. On 4 synthetic claims it reports 3 decided, an overturn rate of 0.667 and $1,310 recovered. These are synthetic numbers and not a performance claim.

## Limits

- **US only.** The table covers federal rules only. State rules, plan documents and contracts can override it. India claim rejections are out of scope.
- **The map is partial.** It covers 22 CARCs and 9 RARCs out of hundreds. Any other code returns `UNKNOWN`.
- **No live checks.** It does not fetch payer policies or check X12 code updates. The user or a connector must supply the current text.
- **No 835 parser.** Denials go into a CSV by hand, or come from the upstream `denial-classify` skill.
- **The Medicare amount-in-controversy thresholds are not included**, because they change each year.
- **Not tested on real claims.** No outcome data exists yet. The evals in `evals/evals.json` are prompts with expected behavior. They have not been scored by a harness.
- **The output is a draft.** A human must review, sign and submit it. It is not legal or billing-compliance advice.
