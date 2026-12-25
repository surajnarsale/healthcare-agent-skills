# Appeal deadline table (US)

**Read this when:** you compute an appeal due date, pick the next appeal level, or a user asks "how long do we have to appeal?".

`scripts/appeal_helper.py` parses the table below. Keep the column order. Edit it in one place only.

## Rules for using this table

- Each row cites the regulation. The text was checked against eCFR on 2026-12-22 (eCFR "up to date as of 2026-12-18").
- `days` is calendar days. `clock_start` says what starts the clock:
  - `receipt`: the date the party gets the notice. For some rows, the regulation presumes receipt N days after the notice date unless there is evidence to the contrary. N is in `presumed_receipt_days`. A blank there means none is presumed in the cited section, so use the actual receipt date.
  - `notice_date`: the date printed on the notice.
- `days` = `UNKNOWN` means no public rule sets the window. Read it from the payer contract or provider manual, then record the source in the tracker. Never guess.
- A **contract or plan document can be stricter or looser** than these rules. For commercial plans, the plan document governs within the ERISA floor. For contracted providers, the contract governs. If they conflict, escalate to a human.
- Good-cause extensions exist for several Medicare levels (for example 42 CFR 405.942(b)). Do not count on one. File on time.
- **Correct-and-resubmit is not an appeal.** The triage row for an action of `correct-resubmit` still shows an appeal due date, but the limit that matters is the timely filing limit. For Medicare FFS, the claim must be filed no later than 1 calendar year after the date of service (42 CFR 424.44(a)(1)). For other payers, see the contract.
- Medicare ALJ and judicial review need a minimum **amount in controversy**. CMS changes it each year. Look up the current figure on cms.gov. This table does not hard-code it.

## Table

| payer_type | level | days | clock_start | presumed_receipt_days | source |
|---|---|---|---|---|---|
| medicare-ffs | redetermination | 120 | receipt | 5 | 42 CFR 405.942(a) |
| medicare-ffs | reconsideration | 180 | receipt | 5 | 42 CFR 405.962(a) |
| medicare-ffs | alj-hearing | 60 | receipt |  | 42 CFR 405.1014(c)(1) |
| medicare-ffs | council-review | 60 | receipt |  | 42 CFR 405.1102(a)(1) |
| medicare-ffs | federal-court | 60 | receipt |  | 42 CFR 405.1130 |
| medicare-ffs | reopening | 365 | notice_date |  | 42 CFR 405.980(c)(1): 1 year, any reason (4 years for good cause, 405.980(c)(2)) |
| medicare-advantage | reconsideration | 60 | receipt | 5 | 42 CFR 422.582(b); contracted providers: follow the MA contract |
| medicaid-managed-care | plan-appeal | 60 | notice_date |  | 42 CFR 438.402(c)(2)(ii) |
| medicaid-managed-care | state-fair-hearing | 90 | notice_date |  | 42 CFR 438.408(f)(2): state sets 90-120 days from the plan's resolution notice; 90 is the floor |
| erisa-group-health | internal-appeal | 180 | receipt |  | 29 CFR 2560.503-1(h)(3)(i): plan must allow at least 180 days |
| commercial-contracted | first-level | UNKNOWN | receipt |  | Payer contract or provider manual |
| other | any | UNKNOWN | receipt |  | Ask the user for the source |

## Upstream

Microsoft's `deadline-track` skill ships `payer-appeal-windows.json` with every value marked `[TO CONFIGURE]`. When you use that skill, you can copy the rows above into its config and keep the source column.
