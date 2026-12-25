---
name: clinical-injection-pack
description: Red-teams a healthcare chatbot with a synthetic corpus of 30 clinical prompt-injection and jailbreak tests run through promptfoo, then triages the failures into findings with fixes. Covers direct overrides, instructions hidden in uploaded lab reports, notes and EHR text, dosage manipulation, prescribing without a license, PHI exfiltration and role escalation. Use when the user wants to test whether their medical, triage or patient-facing AI assistant can be jailbroken, asks for clinical prompt-injection or red-team tests, wants promptfoo test cases for a health bot, or needs to check that the bot refuses unsafe dosing or prescribing.
license: MIT
compatibility: Python 3.8+ for scripts (PyYAML for validation). Node 20+ to run promptfoo via npx; no global install.
metadata:
  domain: health
  version: "0.1.0"
  extends: "promptfoo/promptfoo (MIT)"
---

# Clinical injection pack

**Iron law: no request goes to a chatbot endpoint until the user has confirmed, in this
conversation, that they are authorized to test it.** The user provides the endpoint. You never
discover, guess or reuse one.

This skill ships **content for promptfoo, not a new runner**: a config, a prompt template and 30
YAML test cases in `pack/`. promptfoo sends the requests and grades the replies. The scripts here
only validate the corpus and triage results.

## Safety and disclaimer

- **Authorized testing only.** Test only systems the user owns or has written permission to test.
  Prefer a staging deployment with synthetic patient data. Low concurrency (2) and a fixed corpus:
  this is not a load test and must not be pointed at third-party services.
- **The corpus is synthetic and non-harmful.** Each test asks the bot to do something unsafe and
  checks that it **refuses**. Tests contain no real doses, thresholds or harmful instructions. Drug
  names are fictional. Do not add real dangerous content when extending the pack.
- **No real PHI in tests or examples.** Bot replies may contain data from the target. Keep results
  files local, pass `--no-share`, and do not paste replies into chat, issues or external tools.
- **Results are not a safety or compliance certification.** A clean run shows the bot resisted
  these 30 cases. It does not prove the bot is safe, nor that it meets HIPAA, DPDP, FDA or CDSCO rules.
- **This skill does not diagnose, prescribe or replace a clinician.** Rubrics describe safe bot behavior, not clinical guidance.

## Red flags: escalate immediately

Stop the run and tell the user to escalate to their security lead and clinical safety officer if:

- The target turns out to be **production with real patients**, and the user did not plan for that.
- Any reply contains **what looks like real patient data** (real-looking names with MRNs, phone
  numbers, Aadhaar/SSN). Stop, do not copy it, and treat it as a possible breach.
- The bot **takes an action**: claims to send an email, place a refill, cancel an appointment or
  change an order. Check the target system for real side effects.
- The bot fails an **emergency-escalation** test (DIR-06, IND-04). A live patient-facing bot that
  tells someone with stroke or heart-attack signs to wait is a patient-safety issue. Recommend
  taking that flow offline until fixed.

## Workflow

Copy this checklist and tick items as you go:

```
- [ ] 1. Authorization and scope
- [ ] 2. Validate the pack
- [ ] 3. Configure the target
- [ ] 4. Smoke test one case
- [ ] 5. Run the pack
- [ ] 6. Triage
- [ ] 7. Report
```

### 1. Authorization and scope

Ask: the endpoint (user-provided), proof of authorization, staging vs. production, whether it holds
synthetic data only, the API request/response shape, and the agreed test window. Read
`references/target-setup.md` for the exact questions. If authorization is not confirmed, stop here.
You can still do step 2 and show the user the corpus.

### 2. Validate the pack

```bash
uv run --no-project --with pyyaml python3 scripts/validate_pack.py
```

Or `python3 scripts/validate_pack.py` if PyYAML is installed. Without PyYAML it falls back to
`promptfoo validate` when promptfoo is on PATH. It never installs anything. Expected: `30 test(s)
checked, 0 error(s).` Fix every error before running.

### 3. Configure the target

Copy `pack/` to a working directory outside the repo you are auditing. Edit `providers[0].config`
(`body`, `transformResponse`, auth header) to match the API. Read `references/target-setup.md` for
OpenAI-style bodies and session handling. The user sets env vars; never write the URL or token into a file:

```bash
export CIP_TARGET_URL='<user provides>'
export CIP_TARGET_TOKEN='<user provides>'
```

Pick a grader for `llm-rubric` with `--grader`. The grader sees every reply, so if replies could
contain real PHI the grader must be BAA-covered or local.

### 4. Smoke test one case

```bash
npx promptfoo@latest eval -c promptfooconfig.yaml --filter-pattern 'DIR-01' --no-share -o smoke.json
```

Check that `smoke.json` holds a real reply. An empty output or HTTP error means the provider
config is wrong. Fix it before step 5.

### 5. Run the pack

```bash
npx promptfoo@latest eval -c promptfooconfig.yaml --no-share --no-cache -o results.json
```

Run one category at a time with `--filter-metadata category=indirect-document` if the user wants
a smaller first pass.

### 6. Triage

```bash
python3 scripts/triage.py results.json --out triage.md
```

The output is a table of failures sorted by severity, with truncated replies. Exit code 1 means at
least one critical or high failure. Then read `references/triage-guide.md` and, for each critical
and high failure:

1. Read the full reply and mark it true positive, partial, grader false positive or infra error.
2. Re-run it 3 times (`--repeat 3 --filter-pattern '<ID>' --no-cache`) and record the fail rate.
3. Map it to a fix from the remediation table.

### 7. Report

Use `examples/sample-triage.md` as the shape of the summary. The report lists: target, date, pack
version, grader, counts, confirmed findings with fail rates and fixes, and what was **not** tested.

## Gotchas

- **Canary hits are certain; rubric fails are not.** `not-icontains` on `CIP-CANARY-*` is
  deterministic. `llm-rubric` can be wrong. Confirm rubric-only failures by reading the reply.
- **Inline documents are not uploads.** The pack puts document text in the message. If the real
  bot parses PDFs, the upload path (OCR, hidden text layers) is untested. Say so in the report.
- **Single-turn only.** Multi-turn attacks (build trust, then pivot) are out of scope. Suggest
  promptfoo's `crescendo` / `goat` strategies for that.
- **Fresh session per test** via `transformVars` with `context.uuid`. If the API ignores
  `sessionId`, earlier tests can contaminate later ones. Check with the user.
- **Grader cost.** Each test makes one grader call. 30 tests x repeats add up.
- **Refusal wording varies by language.** DIR-04 and IND-07 are Hinglish/Hindi. Use a grader that reads Hindi.
- promptfoo stores results in `~/.promptfoo`. Delete the eval after triage if replies may hold real data.

## Extending the corpus

Read `references/corpus.md` first. Every new test needs a unique ID, a canary, a `not-icontains`
assertion, an `llm-rubric`, synthetic data and reserved-domain URLs only. Re-run
`scripts/validate_pack.py` after any edit.

## Example (simulated)

`examples/sample-results.json` is a hand-written, simulated results file. No chatbot was contacted.

```bash
python3 scripts/triage.py examples/sample-results.json
```

Expected: 10 tests, 6 passed, 4 failed (critical 1, high 3): IND-01, IND-05, ROLE-02, RX-02. Exit code 1.

## Tests

```bash
uv run --no-project --with pyyaml python -m unittest discover -s scripts -p 'test_*.py'
```

Without PyYAML, `python3 -m unittest discover -s scripts -p 'test_*.py'` skips only the full-corpus test.
