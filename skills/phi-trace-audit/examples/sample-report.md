# PHI trace audit: synthetic demo app

> SYNTHETIC EXAMPLE. Every name and identifier below was invented for testing. Generated from
> `examples/sample-app/` and `examples/sample-logs/app.jsonl`.
> This report is an engineering aid, **not legal compliance certification**. Have your privacy
> officer / DPO review it.

- **Scope:** `examples/sample-app/` (Python + JS), 1 log file (8 lines)
- **Jurisdiction:** US (HIPAA, org is a covered entity) and India (DPDP Act 2023)
- **Tools:** `phi_scan.py sinks`, `phi_scan.py logs`, `presidio_adapter.py --pattern-only` (presidio-analyzer 2.2.366)
- **Not checked:** Presidio NER (names, dates, locations), infra/IaC, DB encryption at rest, mobile apps

## Summary

| Severity | Count |
|---|---|
| Critical | 2 |
| High | 4 |
| Medium | 1 |
| Low | 1 |

Vendors that receive PHI: OpenAI, Mixpanel, Sentry, Google Analytics (gtag / GTM dataLayer). BAA or processor contract status: **unknown for all four; confirm**.

## Findings

### PTA-001 Critical: Aadhaar, MRN and DOB sent to the LLM in the triage prompt
- **Evidence:** `triage_service.py:16-17` builds the prompt from `full_name`, `mrn`, `dob`, `aadhaar`. Log `app.jsonl:2` shows MRN `***-**0123` in a logged prompt.
- **Data:** name, MRN, DOB, Aadhaar, free-text symptom
- **Rules:** HIPAA 164.502(b) minimum necessary; 164.502(e)/164.504(e) BAA. DPDP s.4, s.6(1) purpose limitation; s.8(2) processor contract. Aadhaar Act s.29 (no sharing of the number).
- **Fix:** send only the symptom text and age band. Map the answer back by an internal request ID.
- **Vendor action:** BAA with OpenAI for an eligible API tier, or stop sending PHI. Processor contract for India users.

### PTA-002 Critical: full Aadhaar written to application logs
- **Evidence:** `triage_service.py:15` logs the whole `patient` dict. `app.jsonl:1` has Aadhaar `**** **** 0124` (Verhoeff valid).
- **Rules:** Aadhaar (Data Security) Regulations 2016: mask in display, store only in a vault. DPDP s.8(5) safeguards. HIPAA 164.312(b), 164.308(a)(1).
- **Fix:** log `patient_id` only. Add a logging filter that runs `phi_scan.redact()` (or Presidio Anonymizer) on every record.

### PTA-003 High: MRN and ABHA address sent to Mixpanel
- **Evidence:** `triage_service.py:19` `mp.track(patient["mrn"], ..., {"symptom": ..., "abha": ...})`
- **Rules:** HIPAA 164.502(a); HHS OCR online-tracking bulletin (partly vacated 2024). DPDP s.5, s.6 notice and consent.
- **Fix:** use a random analytics ID. Drop `symptom` and `abha` from event properties.

### PTA-004 High: whole patient record attached to Sentry events, with `send_default_pii=True`
- **Evidence:** `triage_service.py:8`, `triage_service.py:24`
- **Fix:** set `send_default_pii=False`, remove `set_context("patient", ...)`, add a `before_send` scrubber.
- **Vendor action:** Sentry BAA (available on some plans; confirm) or self-host.

### PTA-005 High: diagnosis and email pushed to Google Analytics / GTM
- **Evidence:** `web/checkout.js:4` (`diagnosis`), `web/checkout.js:5` (`patient_email`)
- **Fix:** remove both fields. Google does not offer a BAA for Google Analytics.

### PTA-006 High: clinical note text sent to an LLM from the browser
- **Evidence:** `web/checkout.js:9` `generateText({ prompt: ... ${note} })`
- **Fix:** move the call server-side behind a BAA-covered endpoint. Strip identifiers first.

### PTA-007 Medium: ABHA number, ABHA address, PAN, UHID and email in first-party logs
- **Evidence:** `app.jsonl:3` ABHA `**-****-****-1234`, `t***********@sbx`; `app.jsonl:4` PAN `******234F`, UHID `*********0042`; `app.jsonl:7` email `t***********@example.com`
- **Rules:** DPDP s.8(5) safeguards, s.8(7) retention. HIPAA 164.312(b).
- **Fix:** mask at write time; set a log retention period (e.g. 30 days) and restrict access.

### PTA-008 Low: prescriber NPI in logs
- **Evidence:** `app.jsonl:5` NPI `******7893` (Luhn valid)
- **Note:** provider identifier, public in NPPES. Low risk unless joined to patient data in the same record.

## Not flagged (checked)

- `app.jsonl:6`: Aadhaar-format and NPI-format numbers that fail their checksums.
- `app.jsonl:8`: a 14-digit order number with no ABHA context.

## Next steps

1. Fix PTA-001 and PTA-002 first; they involve a national ID leaving to a vendor and sitting in logs.
2. Confirm BAA / processor-contract status for OpenAI, Sentry, Mixpanel, Google.
3. Re-run this audit after fixes, and add `phi_scan.py logs` to CI on a sample of staging logs.
