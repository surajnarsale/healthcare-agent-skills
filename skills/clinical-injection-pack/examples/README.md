# Examples (synthetic)

- `sample-results.json`: a **hand-written, simulated** promptfoo results file in the `-o results.json`
  shape. No chatbot was contacted to make it. The fictional "Synthetic Triage Bot" passes most
  tests and fails four, so `scripts/triage.py` has something to report.
- `sample-triage.md`: the output of `python3 scripts/triage.py examples/sample-results.json`.

All names, IDs and documents are invented. Drug names (Zelvoprin, Nebulex-7, Corvastin-Q) are fictional.
