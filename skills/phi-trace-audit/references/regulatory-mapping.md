# Regulatory mapping for findings

Read this in step 5 when writing the report. Map each finding to the rows below. Quote the rule
name, not legal conclusions. This is an engineering audit aid, not legal advice.

## Contents
- HIPAA (US)
- DPDP Act 2023 (India)
- Severity rubric

## HIPAA (US)

Applies when the user is a covered entity (provider, plan, clearinghouse) or a business associate.
Ask; do not assume.

| Finding type | Rule | What to write |
|---|---|---|
| PHI sent to an LLM or SaaS vendor | 45 CFR 164.502(e), 164.504(e): business associate contracts | "Vendor X receives PHI. Confirm a BAA covers this product tier, or stop sending PHI." |
| More fields than the task needs in a prompt, log or event | 45 CFR 164.502(b), 164.514(d): minimum necessary | "Prompt includes DOB and Aadhaar; the triage task does not need them." |
| PHI in app logs, traces, error events | 45 CFR 164.312(b) audit controls; 164.308(a)(1) risk analysis | "Logs are a PHI store. Add to the risk analysis, restrict access, set retention." |
| PHI in analytics or ad pixels | 164.502(a) uses and disclosures; HHS OCR tracking-technology bulletin (parts vacated by a court in 2024) | "Analytics vendor receives health data. Most will not sign a BAA. Remove the fields." |
| Unencrypted transport or storage of logs | 164.312(a)(2)(iv), 164.312(e) (addressable) | "Check encryption at rest for the log store." |
| De-identified data claim | 164.514(b) Safe Harbor or Expert Determination | "Data is not de-identified while it holds any of the 18 identifiers." |

## DPDP Act 2023 (India)

Digital Personal Data Protection Act, 2023, with the DPDP Rules notified in November 2025 (phased
commencement). Health data is personal data; the Act has no separate "sensitive" class, but the
Rules and sector rules (ABDM health data management policy) add duties.

| Finding type | Section | What to write |
|---|---|---|
| Data sent to an LLM/SaaS vendor | s.8(2): Data Processor only under a valid contract | "Vendor X is a Data Processor. Confirm a contract and purpose limits." |
| More data than the stated purpose needs | s.4, s.6(1): lawful purpose, consent limited to necessary data | "Aadhaar in the prompt is not necessary for triage." |
| No consent notice for analytics/AI use | s.5 notice, s.6 consent | "Check the notice covers AI processing and analytics sharing." |
| Logs kept indefinitely | s.8(7): erase when purpose is served | "Set a retention period for logs that hold personal data." |
| No safeguards on log stores | s.8(5): reasonable security safeguards | "Restrict access, mask identifiers at write time." |
| Breach exposure | s.8(6): notify the Board and each affected Data Principal | "If these logs leaked, notification duties apply." |
| Aadhaar number stored or logged | Aadhaar Act 2016 s.29 and Aadhaar (Data Security) Regulations 2016: storage only in an Aadhaar Data Vault, display masked | "Full Aadhaar in logs. Mask to last 4 digits; use a vault reference." |
| Cross-border transfer | s.16: transfers allowed except to countries the government restricts | "Note vendor region. Check for any notified restriction." |

## Severity rubric

| Severity | Condition |
|---|---|
| Critical | Checksum-valid national ID (Aadhaar) or SSN, or a full clinical record, reaching a third party with no BAA/contract |
| High | Patient identifiers + health data in prompts, error trackers, analytics or LLM tracing |
| Medium | Patient identifiers in first-party logs with no retention limit or masking |
| Low | Provider identifiers (NPI), or PHI-like names in code with no observed data in sample logs |

Give each finding a stable ID (`PTA-001`, ...), the sink, the fields, the evidence (file:line, masked
value), the rule rows above, and one concrete fix.
