# Presidio setup (local venv only)

Read this in step 3 if the user wants Presidio's NER (names, locations, dates) on top of the
pattern recognizers. Presidio is MIT-licensed: https://github.com/microsoft/presidio

Never install globally. Never use `sudo pip`. Ask before downloading anything; the spaCy model is about 400 MB for `en_core_web_lg` and about 12 MB for `en_core_web_sm`.

## Option A: uv (ephemeral, nothing left behind)

```bash
uv run --no-project --with presidio-analyzer==2.2.366 \
  python scripts/presidio_adapter.py sample.log --pattern-only
```

## Option B: project-local venv

```bash
python3 -m venv .phi-audit-venv
.phi-audit-venv/bin/pip install presidio-analyzer==2.2.366
.phi-audit-venv/bin/python -m spacy download en_core_web_sm   # only for full NER mode
.phi-audit-venv/bin/python scripts/presidio_adapter.py sample.log
```

Add `.phi-audit-venv/` to `.gitignore`. Delete it after the audit.

Presidio's default NLP config loads `en_core_web_lg`. With only `en_core_web_sm` installed, use `--pattern-only` or configure an `NlpEngineProvider` for the small model.

## If install fails or is not allowed

Use `scripts/phi_scan.py logs`. It covers the India/US ID recognizers and email with no
dependencies. Say in the report that name/date/location detection was **not run**.

## What the adapter adds

Presidio 2.2.366 already ships `InAadhaarRecognizer` (Verhoeff), `InPanRecognizer` and
`UsNpiRecognizer` (Luhn), but `load_predefined_recognizers()` does not enable them. The adapter
enables them. It adds only `IN_ABHA_NUMBER`, `IN_ABHA_ADDRESS` and `MRN_OR_UHID`, which Presidio lacks.
Re-check this list when you upgrade Presidio, and drop any custom recognizer that upstream now ships.

## Verify

```bash
uv run --no-project --with presidio-analyzer==2.2.366 \
  python -m unittest discover -s scripts -p 'test_*.py'
```
