#!/usr/bin/env python3
"""Tests for presidio_adapter.py. Skipped when presidio-analyzer is not installed.
Run inside the audit venv, or ephemerally: uv run --no-project --with presidio-analyzer==2.2.366 \
  python -m unittest discover -s scripts -p 'test_*.py'"""
import os
import sys
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import presidio_adapter as pa  # noqa: E402


def found(text):
    return sorted({r.entity_type for r in pa.analyze_line(text) if r.score >= 0.4})


@unittest.skipIf(pa.PatternRecognizer is None, "presidio-analyzer not installed")
class PatternOnly(unittest.TestCase):
    def test_reuses_presidio_builtins_with_checksums(self):
        self.assertEqual(found("aadhaar 2345 6789 0124"), ["IN_AADHAAR"])
        self.assertEqual(found("aadhaar 2345 6789 0123"), [])  # Presidio's Verhoeff rejects it
        self.assertIn("US_NPI", found("npi 1234567893"))
        self.assertNotIn("US_NPI", found("npi 1234567890"))  # Presidio's Luhn rejects it

    def test_custom_abha(self):
        self.assertEqual(found("ABHA 12-3456-7890-1234"), ["IN_ABHA_NUMBER"])
        self.assertEqual(found("linked phr test.patient@sbx"), ["IN_ABHA_ADDRESS"])

    def test_custom_mrn_excludes_key_from_span(self):
        line = '{"mrn": "SYN-000123"}'
        hits = [r for r in pa.analyze_line(line) if r.entity_type == "MRN_OR_UHID"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(line[hits[0].start:hits[0].end], "SYN-000123")
        self.assertEqual(found("patient_id=abcdef"), [])
        self.assertIn("MRN_OR_UHID", found("\"uhid\":\"UHID: PNQ2026000042\""))

    def test_cli_masks(self):
        log = os.path.join(os.path.dirname(__file__), "..", "examples", "sample-logs", "app.jsonl")
        with open(os.devnull, "w") as null, redirect_stdout(null):
            self.assertEqual(pa.main([log, "--pattern-only", "--json"]), 0)


if __name__ == "__main__":
    unittest.main()
