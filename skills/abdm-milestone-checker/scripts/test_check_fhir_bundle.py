"""Tests for check_fhir_bundle.py. Run: python3 -m unittest discover -s scripts"""
import copy
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(__file__))
import check_fhir_bundle as cfb  # noqa: E402

GOOD = os.path.join(os.path.dirname(__file__), "..", "examples", "synthetic-opconsult-bundle.json")


def load():
    with open(GOOD, encoding="utf-8") as f:
        return json.load(f)


def status(results, cid):
    return [r["status"] for r in results if r["id"] == cid]


class TestCheck(unittest.TestCase):
    def test_synthetic_bundle_passes(self):
        res = cfb.check(load())
        self.assertEqual([r for r in res if r["status"] != "pass"], [])

    def test_wrong_bundle_type(self):
        b = load()
        b["type"] = "collection"
        self.assertEqual(status(cfb.check(b), "bundle.type"), ["fail"])

    def test_missing_identifier_timestamp_meta(self):
        b = load()
        del b["identifier"], b["timestamp"], b["meta"]
        res = cfb.check(b)
        for cid in ("bundle.identifier", "bundle.timestamp", "bundle.meta"):
            self.assertEqual(status(res, cid), ["fail"], cid)
        self.assertEqual(status(res, "bundle.meta.profile"), ["warn"])

    def test_first_entry_not_composition(self):
        b = load()
        b["entry"].reverse()
        self.assertEqual(status(cfb.check(b), "entry.first-composition"), ["fail"])

    def test_history_fullurl_and_duplicates(self):
        b = load()
        b["entry"][2]["fullUrl"] = "https://x.example/Practitioner/1/_history/2"
        b["entry"][3]["fullUrl"] = b["entry"][1]["fullUrl"]
        res = cfb.check(b)
        self.assertEqual(status(res, "entry.fullUrl"), ["fail"])
        self.assertEqual(status(res, "entry.unique"), ["fail"])

    def test_composition_type_code_mismatch(self):
        b = load()
        b["entry"][0]["resource"]["type"]["coding"][0]["code"] = "373942005"
        self.assertEqual(status(cfb.check(b), "composition.type"), ["fail"])

    def test_diagnostic_report_any_snomed_code_ok(self):
        b = load()
        comp = b["entry"][0]["resource"]
        comp["meta"]["profile"] = [cfb.CANON + "DiagnosticReportRecord"]
        comp["type"]["coding"][0]["code"] = "721981007"
        self.assertEqual(status(cfb.check(b), "composition.type"), ["pass"])

    def test_unresolved_reference(self):
        b = load()
        b["entry"][0]["resource"]["section"][0]["entry"].append({"reference": "urn:uuid:missing"})
        self.assertEqual(status(cfb.check(b), "references.resolve"), ["fail"])

    def test_patient_identifier_without_type(self):
        b = load()
        del b["entry"][1]["resource"]["identifier"][0]["type"]
        self.assertEqual(status(cfb.check(b), "patient.identifier"), ["fail"])

    def test_aadhaar_like_value_flagged(self):
        b = load()
        # Synthetic digits only; not a real Aadhaar.
        b["entry"][1]["resource"]["identifier"].append(copy.deepcopy(b["entry"][1]["resource"]["identifier"][0]))
        b["entry"][1]["resource"]["identifier"][1]["value"] = "2000 0000 0000"
        res = cfb.check(b)
        self.assertEqual(status(res, "privacy.aadhaar"), ["fail"])

    def test_opconsult_needs_encounter_and_ids(self):
        # These three gaps were found by the HL7 validator on an earlier draft of the example.
        b = load()
        del b["entry"][0]["resource"]["encounter"]
        del b["entry"][2]["resource"]["identifier"], b["entry"][3]["resource"]["identifier"]
        res = cfb.check(b)
        for cid in ("composition.encounter", "practitioner.identifier", "organization.identifier"):
            self.assertEqual(status(res, cid), ["fail"], cid)

    def test_not_a_bundle(self):
        self.assertEqual(status(cfb.check({"resourceType": "Patient"}), "bundle.resourceType"), ["fail"])

    def test_cli_exit_codes(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(cfb.main([GOOD]), 0)
            b = load()
            b["type"] = "collection"
            with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
                json.dump(b, f)
            try:
                self.assertEqual(cfb.main([f.name, "--json"]), 1)
            finally:
                os.unlink(f.name)
            self.assertEqual(cfb.main(["/nonexistent.json"]), 2)


if __name__ == "__main__":
    unittest.main()
