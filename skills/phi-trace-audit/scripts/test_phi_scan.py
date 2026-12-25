#!/usr/bin/env python3
"""Tests for phi_scan.py. Run: python3 -m unittest discover -s scripts -p 'test_*.py'
All identifiers below are synthetic (built with the checksum helpers), not real people."""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import phi_scan as p  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLES = os.path.join(HERE, "..", "examples")


def entities(text):
    return [f["entity"] for f in p.find_identifiers(text)]


class Checksums(unittest.TestCase):
    def test_verhoeff_reference_vector(self):
        # Textbook vector: check digit of 236 is 3.
        self.assertEqual(p.verhoeff_check_digit("236"), "3")
        self.assertTrue(p.verhoeff_valid("2363"))
        self.assertFalse(p.verhoeff_valid("2364"))

    def test_verhoeff_catches_single_digit_and_transposition_errors(self):
        good = "234567890124"
        self.assertTrue(p.verhoeff_valid(good))
        for i in range(len(good)):
            for d in "0123456789":
                if d != good[i]:
                    self.assertFalse(p.verhoeff_valid(good[:i] + d + good[i + 1:]), (i, d))
        for i in range(len(good) - 1):
            if good[i] != good[i + 1]:
                swapped = good[:i] + good[i + 1] + good[i] + good[i + 2:]
                self.assertFalse(p.verhoeff_valid(swapped), i)

    def test_verhoeff_rejects_non_digits(self):
        self.assertFalse(p.verhoeff_valid("2345-6789-0124"))
        self.assertFalse(p.verhoeff_valid(""))

    def test_luhn(self):
        self.assertTrue(p.luhn_valid("79927398713"))  # standard Luhn example
        self.assertFalse(p.luhn_valid("79927398710"))

    def test_npi_cms_example(self):
        # CMS documents 123456789 -> check digit 3 using the 80840 prefix.
        self.assertTrue(p.npi_valid("1234567893"))
        self.assertFalse(p.npi_valid("1234567890"))
        self.assertFalse(p.npi_valid("3234567893"))  # must start with 1 or 2
        self.assertFalse(p.npi_valid("123456789"))


class Recognizers(unittest.TestCase):
    def test_aadhaar_valid_and_invalid(self):
        self.assertEqual(entities("aadhaar: 2345 6789 0124"), ["IN_AADHAAR"])
        self.assertEqual(entities("id 234567890124"), ["IN_AADHAAR"])
        self.assertEqual(entities("aadhaar: 2345 6789 0123"), [])  # bad check digit
        self.assertEqual(entities("ref 1345 6789 0124"), [])  # Aadhaar never starts with 0 or 1
        self.assertEqual(entities("mixed 2345 6789-0124"), [])  # inconsistent separators

    def test_aadhaar_confidence_depends_on_context(self):
        with_ctx = next(p.find_identifiers("Aadhaar 2345 6789 0124"))
        without = next(p.find_identifiers("ref 2345 6789 0124"))
        self.assertEqual(with_ctx["confidence"], "high")
        self.assertEqual(without["confidence"], "medium")
        self.assertTrue(with_ctx["checksum_verified"])

    def test_abha_number_and_address(self):
        self.assertEqual(entities("ABHA 12-3456-7890-1234"), ["IN_ABHA_NUMBER"])
        self.assertEqual(entities("abha_number=12345678901234"), ["IN_ABHA_NUMBER"])
        self.assertEqual(entities("order 12345678901234"), [])  # bare 14 digits need context
        self.assertEqual(entities("phr test.patient@sbx linked"), ["IN_ABHA_ADDRESS"])
        self.assertEqual(entities("mail ops@abdm.gov.in"), ["EMAIL_ADDRESS"])  # email, not ABHA address

    def test_pan(self):
        self.assertEqual(entities("PAN ABCPE1234F"), ["IN_PAN"])
        self.assertEqual(entities("code ABCXE1234F"), [])  # X is not a valid PAN holder type

    def test_npi(self):
        self.assertEqual(entities("prescriber npi=1234567893"), ["US_NPI"])
        self.assertEqual(entities("npi=1234567890"), [])  # fails Luhn

    def test_mrn_uhid(self):
        self.assertEqual(entities('{"mrn": "SYN-000123"}'), ["MRN_OR_UHID"])
        self.assertEqual(entities("UHID: PNQ2026000042"), ["MRN_OR_UHID"])
        self.assertEqual(entities("patient_id=abcdef"), [])  # no digit -> not an ID
        self.assertEqual(entities('"uhid":"UHID: PNQ2026000042"'), ["MRN_OR_UHID"])  # key then label

    def test_ssn_and_email(self):
        self.assertEqual(entities("ssn 123-45-6789"), ["US_SSN"])
        self.assertEqual(entities("ssn 000-12-3456"), [])
        self.assertEqual(entities("to test.patient@example.com"), ["EMAIL_ADDRESS"])

    def test_mask_never_reveals_full_value(self):
        self.assertEqual(p.mask("2345 6789 0124"), "**** **** 0124")
        self.assertEqual(p.mask("ABCPE1234F"), "******234F")
        self.assertEqual(p.mask("test.patient@sbx"), "t***********@sbx")
        self.assertNotIn("6789", p.redact("aadhaar 2345 6789 0124"))


class Commands(unittest.TestCase):
    def test_logs_on_synthetic_example(self):
        log = os.path.join(EXAMPLES, "sample-logs", "app.jsonl")
        found = {f["entity"] for f in p.scan_logs([log])}
        for e in ("IN_AADHAAR", "IN_ABHA_NUMBER", "IN_ABHA_ADDRESS", "IN_PAN", "US_NPI", "MRN_OR_UHID"):
            self.assertIn(e, found)

    def test_sinks_on_synthetic_app(self):
        hits = p.scan_sinks(os.path.join(EXAMPLES, "sample-app"))
        cats = {h["category"] for h in hits}
        for c in ("llm_call", "logging", "analytics", "error_tracker"):
            self.assertIn(c, cats)
        self.assertTrue(any(h["phi_hint"] for h in hits if h["category"] == "llm_call"))

    def test_cli_json_output_is_masked(self):
        with tempfile.NamedTemporaryFile("w", suffix=".log", delete=False) as fh:
            fh.write("aadhaar 2345 6789 0124 npi 1234567893\n")
        try:
            buf = io.StringIO()
            with redirect_stdout(buf):
                self.assertEqual(p.main(["logs", fh.name, "--json"]), 0)
            out = buf.getvalue()
            self.assertEqual(len(json.loads(out)), 2)
            self.assertNotIn("2345 6789", out)
            self.assertNotIn("1234567893", out)
        finally:
            os.unlink(fh.name)


if __name__ == "__main__":
    unittest.main()
