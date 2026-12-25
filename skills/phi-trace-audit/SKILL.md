---
name: phi-trace-audit
description: Audits a codebase and sample logs offline for patient data (PHI/PII) flowing into LLM prompts, logs, analytics, error trackers, LLM tracing and third-party SDKs. Extends Microsoft Presidio with India (Aadhaar with Verhoeff, ABHA, PAN) and US (MRN, NPI with Luhn) recognizers, and writes a findings report mapped to HIPAA and India's DPDP Act 2023. Use when the user asks whether their health app or AI chatbot leaks PHI, wants a HIPAA or DPDP check of LLM/logging data flows, needs to scan logs or traces (Langfuse, OpenTelemetry, Sentry, JSONL) for Aadhaar/ABHA/MRN/NPI, or asks which vendors need a BAA.
license: MIT
compatibility: Python 3.8+ stdlib for the core scanner. Presidio is optional and installs only into a local venv.
metadata:
  domain: health
  version: "0.1.0"
  extends: "microsoft/presidio (MIT)"
---

# PHI trace audit

**Iron law: never print, copy or send a full identifier.** All script output is masked. Your report
quotes masked values and `file:line` only.

This is an **offline audit of existing code and logs**. It is not a runtime proxy or redaction
gateway. It makes no network calls and sends nothing to any vendor.

## Safety and disclaimer

- **Authorized use only.** Audit only code and logs the user owns or is authorized to review. Ask once
  if this is unclear.
- **Findings are not legal compliance certification.** The report is an engineering aid. It does not
  certify HIPAA or DPDP compliance. Tell the user to have their privacy officer, DPO or counsel review it.
- **This skill does not diagnose, prescribe or give clinical advice.** It inspects data flows only.
- **PHI handling during the audit:**
  - Prefer synthetic or already-redacted sample logs. If the user supplies production logs, work on a
    local copy and do not paste raw lines into chat, memory files, issues or any external service.
  - Never commit sample logs to the repo. Delete working copies when done if the user agrees.
  - `examples/` contains only synthetic data. Do not add real data to it.
- **Jurisdiction:** the mapping covers US (HIPAA) and India (DPDP Act 2023, Aadhaar Act). Ask which
  applies. Other regimes (GDPR, state laws) are out of scope; say so in the report.

## Red flags: escalate immediately

Stop the audit and tell the user to escalate to their security lead and privacy officer/DPO the same day if you see:

- PHI in a **publicly reachable** place: a public bucket, a client-side bundle, public logs or a public repo.
- Signs the data has **already been accessed** by someone unauthorized (unknown IPs in access logs, a leaked key in git history).
- **Full Aadhaar numbers** or SSNs in third-party tools (analytics, error trackers, LLM tracing).
- Clinical records in an LLM vendor account with no BAA (US) or processor contract (India).

Say plainly that breach-notification clocks may apply (HIPAA Breach Notification Rule; DPDP s.8(6)).
Do not try to delete or rotate anything yourself.

## Workflow

Copy this checklist into your reply and tick items as you go:

```
- [ ] 1. Scope and consent
- [ ] 2. Map sinks in code
- [ ] 3. Scan sample logs
- [ ] 4. Trace each PHI flow
- [ ] 5. Write the findings report
- [ ] 6. Verify before done
```

### 1. Scope and consent

Ask for: repo path, sample log paths (JSONL, text, exported traces), jurisdiction (US, India or both),
and whether the org is a HIPAA covered entity or business associate. Confirm authorization.

### 2. Map sinks in code

```bash
python3 scripts/phi_scan.py sinks <repo-path>
```

The output lists each line that sends data to an LLM, a logger, analytics, an error tracker, LLM
observability or another third-party SDK. `phi_hint=True` means the line also names PHI-like
fields (`patient`, `mrn`, `dob`, `diagnosis`, `aadhaar`, `abha`, ...). Start with those.

The script matches common SDKs only. Read `references/sink-patterns.md` if the stack is not covered
(Go, Java, a custom gateway) and run the manual `rg` commands there.

### 3. Scan sample logs

Always run the stdlib scanner first:

```bash
python3 scripts/phi_scan.py logs <log files> --min-confidence medium
```

Then, if Presidio is available or the user agrees to a local install, run the Presidio adapter too.
It adds names, dates, locations and phone numbers through Presidio's NER:

```bash
uv run --no-project --with presidio-analyzer==2.2.366 python scripts/presidio_adapter.py <log files> --pattern-only
```

Read `references/presidio-setup.md` for the venv option and full NER mode. **Never `pip install`
globally.** If install is refused or fails, continue with the stdlib results and note in the report
that NER was not run.

### 4. Trace each PHI flow

For every sink with `phi_hint=True` or a log hit, open the file and record:

- the source of the data (request body, DB row, form);
- the fields that reach the sink (names only, never values);
- the vendor, and whether the task needs those fields (minimum necessary).

Ask the user about BAAs, processor contracts, vendor tiers and retention. **Do not guess** whether a
vendor has signed a BAA. Mark it "unknown: confirm".

### 5. Write the findings report

Read `references/regulatory-mapping.md` and map each finding to HIPAA and DPDP rows. Use
`examples/sample-report.md` as the output template. Each finding needs:

| Field | Content |
|---|---|
| ID | `PTA-001`, `PTA-002`, ... |
| Severity | Critical / High / Medium / Low (rubric in the mapping reference) |
| Sink | e.g. "OpenAI chat completion", "Sentry `set_context`" |
| Evidence | `file:line` and masked value(s) |
| Data | field names that leave |
| Rules | HIPAA + DPDP rows, with section numbers |
| Fix | one concrete change, e.g. "pass `patient_id` hash, not name+DOB" |
| Vendor action | BAA / processor contract needed? (yes / no / unknown) |

Cite the rule source for each mapping (CFR section, DPDP section). If unsure, write "needs counsel review" rather than invent a rule.

### 6. Verify before done

- Re-run `python3 scripts/phi_scan.py logs ...` on the report file itself. It must show **0** unmasked identifiers.
- Every finding has `file:line` evidence that you opened and read.
- The report states what was **not** checked (e.g. NER skipped, infra config, mobile apps, DB at rest).

## What the scanners detect

| Entity | Check | Notes |
|---|---|---|
| `IN_AADHAAR` | Verhoeff checksum | Failing numbers are ignored |
| `IN_ABHA_NUMBER` | 14 digits, hyphenated or with ABHA context | No public checksum |
| `IN_ABHA_ADDRESS` | `@abdm`, `@sbx` suffix | |
| `IN_PAN` | format + context | |
| `US_NPI` | Luhn with `80840` prefix | Provider ID, not patient PHI alone |
| `MRN_OR_UHID` | keyed (`mrn`, `uhid`, `patient_id`) and contains a digit | |
| `US_SSN`, `EMAIL_ADDRESS` | format | |

Details and test values are in `references/identifiers.md`.

## Gotchas

- **Checksums cut false positives, not false negatives.** A typo'd Aadhaar still identifies a person to a human reader. Mention unvalidated 12-digit runs near the word "aadhaar" as a manual check.
- **Logs are not the only sink.** LLM tracing tools (Langfuse, LangSmith, Helicone) store full prompts by default. Each is a separate vendor.
- **`send_default_pii=True` in Sentry** attaches user and request data to every event.
- **Analytics vendors rarely sign BAAs.** Removing the field is usually the fix, not a contract.
- **Hashing is not de-identification** when the input space is small (MRNs, phone numbers).
- **An NPI identifies the provider.** Do not rate it as patient PHI unless it is joined to patient data.
- Sample logs may not cover every route. Code mapping (step 2) catches flows that logs miss.

## Example

Run on the bundled synthetic app and logs:

```bash
python3 scripts/phi_scan.py sinks examples/sample-app
python3 scripts/phi_scan.py logs examples/sample-logs/app.jsonl
```

Expected: 14 sink lines (8 with `phi_hint=True`) and 9 identifiers. The checksum-invalid Aadhaar and NPI on line 6 and the bare 14-digit order number on line 8 are **not** flagged. The full report from this run is `examples/sample-report.md`.

## Tests

```bash
python3 -m unittest discover -s scripts -p 'test_*.py'
uv run --no-project --with presidio-analyzer==2.2.366 python -m unittest discover -s scripts -p 'test_*.py'
```

The first command skips the Presidio adapter tests when Presidio is absent. The second runs all of them.
