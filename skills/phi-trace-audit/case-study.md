# Case study: phi-trace-audit

An agent skill that audits a health app's code and logs, offline, for patient data leaking into LLM
prompts, logs, analytics, error trackers and other third-party SDKs. It reports each leak with
masked evidence, mapped to HIPAA and India's DPDP Act 2023.

## Problem

Health teams adding LLM features need to know where patient data goes. The evidence:

- **Sending patient data to an LLM is the blocker.** An HN commenter: "it would be unthinkable for a
  hospital to send patient data to something like ChatGPT"
  ([HN 44816035](https://news.ycombinator.com/item?id=44816035)). Builders keep asking how HIPAA
  applies to AI ([HN 46425114](https://news.ycombinator.com/item?id=46425114),
  [HN 49742520](https://news.ycombinator.com/item?id=49742520)).
- **Breaches keep happening at vendors.** A medical billing firm breach affected 360k people
  ([HN 42904244](https://news.ycombinator.com/item?id=42904244)).
- **Detection exists; the audit does not.** Presidio (MIT, 12,442 stars) detects entities and has
  Aadhaar and PAN recognizers. It has no ABHA, UHID or MRN recognizers, no code-sink mapping and no
  HIPAA/DPDP report.

## What it does

1. **Maps sinks in code.** `scripts/phi_scan.py sinks` finds LLM calls (OpenAI, Anthropic, Gemini,
   Bedrock, LangChain, Vercel AI SDK), loggers, analytics (Mixpanel, Segment, GA, PostHog), error
   trackers (Sentry, Datadog, Bugsnag), LLM tracing (Langfuse, LangSmith, Helicone) and messaging
   SDKs. It flags lines that also name PHI-like fields.
2. **Scans sample logs.** The stdlib scanner detects Aadhaar (Verhoeff checksum), ABHA number and
   address, PAN, MRN/UHID, NPI (Luhn with the `80840` prefix), SSN and email. Every value is masked.
3. **Extends Presidio, does not rebuild it.** `scripts/presidio_adapter.py` registers Presidio's own
   Aadhaar, PAN and NPI recognizers (not loaded by default) and adds three custom ones: ABHA number,
   ABHA address and keyed MRN/UHID. With NER on, Presidio adds names, dates, places and phones.
   Presidio installs only into a local venv or an ephemeral `uv run`.
4. **Writes a findings report.** Each finding has severity, `file:line` evidence, the data fields,
   the HIPAA and DPDP sections, one fix and the vendor action (BAA / processor contract).

## Demo walkthrough (synthetic data)

All data in `examples/` is invented. The demo app is deliberately leaky.

```bash
python3 scripts/phi_scan.py sinks examples/sample-app
python3 scripts/phi_scan.py logs examples/sample-logs/app.jsonl
```

Results:

- **14 sink lines, 8 with PHI-like fields.** These include an OpenAI prompt built from name, MRN, DOB
  and Aadhaar; `send_default_pii=True` in Sentry; `mp.track` keyed on MRN; and `diagnosis` sent to gtag.
- **9 identifiers in 8 log lines**, all masked: Aadhaar `**** **** 0124` (checksum verified),
  ABHA `**-****-****-1234`, PAN `******234F`, NPI `******7893` (Luhn verified), and MRN/UHID values.
- **No false positives on decoys.** An Aadhaar-format and an NPI-format number that fail their
  checksums, and a bare 14-digit order number, are not flagged.
- The agent writes `examples/sample-report.md`: 2 Critical, 4 High, 1 Medium and 1 Low findings.
  BAA status for OpenAI, Sentry, Mixpanel and Google is marked "unknown: confirm".

Tests: 20 unit tests. The checksum logic is tested against known-valid values, single-digit
substitutions and adjacent transpositions. The Presidio adapter tests run against presidio-analyzer
2.2.366.

## Limits

- **Not legal compliance certification.** It is an engineering aid for a privacy officer, DPO or counsel.
- **Pattern-based by default.** Names, addresses and free-text diagnoses need Presidio NER (spaCy
  model), which the stdlib path does not run.
- **The sink map is regex over source.** It misses dynamic dispatch, custom gateways and languages
  outside the patterns. `references/sink-patterns.md` gives manual search commands.
- **ABHA numbers have no public checksum**, so detection relies on format and context.
- **Sample logs cover only the routes they contain.** Infra config, DB encryption at rest and mobile
  apps are out of scope.
- **The regulatory mapping is US + India only.** GDPR and US state privacy laws are not mapped.
