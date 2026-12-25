#!/usr/bin/env python3
"""Presidio adapter for phi-trace-audit. Requires presidio-analyzer (MIT, tested with 2.2.366).

Reuses Presidio's own recognizers where they exist (IN_AADHAAR with Verhoeff, IN_PAN, US_NPI with
Luhn; these are not loaded by default) and adds only what Presidio lacks: IN_ABHA_NUMBER,
IN_ABHA_ADDRESS and MRN_OR_UHID.

  python3 presidio_adapter.py FILE [FILE ...] [--pattern-only] [--json]

--pattern-only  run pattern recognizers without spaCy NER (no PERSON/LOCATION/DATE). Use it when
                no spaCy model is installed; the full mode needs one (see references/presidio-setup.md).
Output is masked with phi_scan.mask(); full identifiers are never printed.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from phi_scan import mask  # noqa: E402

try:
    from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer, RecognizerRegistry
    from presidio_analyzer.predefined_recognizers import InAadhaarRecognizer, InPanRecognizer, UsNpiRecognizer
except ImportError:  # handled in main() so the module can still be imported by tests
    PatternRecognizer = None

ABHA_CONTEXT = ["abha", "health id", "healthid", "abdm", "ndhm", "phr"]
MRN_KEYS = r"(?:mrn|mr_?no|mr ?#|medical[_ ]record[_ ](?:number|no)|uhid|patient[_ ]?id|ip[_ ]?no)"


def custom_recognizers():
    """Recognizers Presidio does not ship (checked against presidio-analyzer 2.2.366)."""
    return [
        PatternRecognizer(
            supported_entity="IN_ABHA_NUMBER", name="InAbhaNumberRecognizer", supported_language="en",
            patterns=[Pattern("abha_hyphenated", r"(?<![\d-])\d{2}-\d{4}-\d{4}-\d{4}(?![-\d])", 0.6),
                      Pattern("abha_plain", r"(?<!\d)\d{14}(?!\d)", 0.1)],
            context=ABHA_CONTEXT),
        PatternRecognizer(
            supported_entity="IN_ABHA_ADDRESS", name="InAbhaAddressRecognizer", supported_language="en",
            patterns=[Pattern("abha_address", r"\b[A-Za-z0-9][A-Za-z0-9._]{2,31}@(?:abdm|sbx|ndhm)\b(?![.\w])", 0.85)],
            context=ABHA_CONTEXT),
        # Presidio's regex engine supports variable-length lookbehind, so the key stays out of the match.
        PatternRecognizer(
            supported_entity="MRN_OR_UHID", name="MrnUhidRecognizer", supported_language="en",
            patterns=[Pattern("mrn_keyed", r"(?<=\b" + MRN_KEYS + r"\b[\"']?\s*[:=#]?\s*[\"']?)"
                              r"(?=[A-Za-z0-9-]*\d)[A-Za-z0-9][A-Za-z0-9-]{3,19}\b", 0.85)],
            context=["mrn", "medical record", "uhid", "patient"]),
    ]


def all_recognizers():
    return [InAadhaarRecognizer(), InPanRecognizer(), UsNpiRecognizer()] + custom_recognizers()


def build_analyzer():
    """Full AnalyzerEngine: Presidio defaults (needs a spaCy model) + India/US health recognizers."""
    registry = RecognizerRegistry()
    registry.load_predefined_recognizers()
    for r in all_recognizers():
        registry.add_recognizer(r)
    return AnalyzerEngine(registry=registry)


def analyze_line(line, analyzer=None):
    """Return Presidio results for one line. analyzer=None means pattern-only mode."""
    if analyzer is not None:
        return analyzer.analyze(text=line, language="en")
    out = []
    for r in all_recognizers():
        out.extend(r.analyze(line, r.supported_entities, None))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--pattern-only", action="store_true")
    ap.add_argument("--min-score", type=float, default=0.4)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if PatternRecognizer is None:
        print("presidio-analyzer is not installed. Install it in a local venv (references/presidio-setup.md) "
              "or use scripts/phi_scan.py logs instead.", file=sys.stderr)
        return 3
    analyzer = None if args.pattern_only else build_analyzer()
    rows = []
    for path in args.files:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for n, line in enumerate(fh, 1):
                for r in analyze_line(line, analyzer):
                    if r.score >= args.min_score:
                        rows.append({"file": path, "line": n, "entity": r.entity_type,
                                     "masked": mask(line[r.start:r.end]), "score": round(r.score, 2)})
    if args.json:
        json.dump(rows, sys.stdout, indent=1)
        print()
    else:
        print("| file | line | entity | masked | score |\n|---|---|---|---|---|")
        for r in rows:
            print(f"| {r['file']} | {r['line']} | {r['entity']} | {r['masked']} | {r['score']} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
