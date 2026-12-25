"""Tests for precheck.py. Run: python3 -m unittest discover -s scripts"""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.dirname(__file__))
import precheck as pc  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
EX = os.path.join(ROOT, "examples")
MASTER = os.path.join(EX, "synthetic-package-master.json")
CLEAN = os.path.join(EX, "synthetic-claim-clean.json")
FLAWED = os.path.join(EX, "synthetic-claim-flawed.json")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def run(claim):
    master, rules = load(MASTER), pc.load_rules(pc.DEFAULT_RULES)
    return pc.run(claim, master, rules, pc.ts(claim.get("as_of"), "as_of"))


def statuses(findings, rule):
    return [f["status"] for f in findings if f["rule"] == rule]


class TestRulesFile(unittest.TestCase):
    def test_every_rule_cites_a_source(self):
        rules = pc.load_rules(pc.DEFAULT_RULES)
        self.assertGreaterEqual(len(rules), 20)
        for r in rules:
            self.assertTrue(r["source"]["locator"], r["id"])
            self.assertIn("verified", r)
        # Logic-only rules with no public text stay unverified, except pure date logic and privacy.
        for r in rules:
            if r["source"]["ref"] == "LOGIC" and r["id"] not in ("DATE-001", "PRIV-001"):
                self.assertFalse(r["verified"], r["id"])

    def test_rule_without_source_rejected(self):
        d = tempfile.mkdtemp()
        try:
            with open(os.path.join(d, "bad.json"), "w") as f:
                json.dump({"sources": {}, "rules": [{"id": "X", "check": "date_order", "severity": "error", "verified": True, "source": {"ref": "NOPE"}}]}, f)
            with self.assertRaises(pc.InputError):
                pc.load_rules(d)
        finally:
            shutil.rmtree(d)

    def test_unknown_check_rejected(self):
        d = tempfile.mkdtemp()
        try:
            with open(os.path.join(d, "bad.json"), "w") as f:
                json.dump({"sources": {"S": {"title": "t"}}, "rules": [{"id": "X", "check": "made_up", "severity": "error", "verified": False, "source": {"ref": "S", "locator": "l"}}]}, f)
            with self.assertRaises(pc.InputError):
                pc.load_rules(d)
        finally:
            shutil.rmtree(d)


class TestChecks(unittest.TestCase):
    def test_clean_claim_has_no_fail_or_warn(self):
        bad = [f for f in run(load(CLEAN)) if f["status"] in ("fail", "warn")]
        self.assertEqual(bad, [])

    def test_flawed_claim_catches_seeded_errors(self):
        f = run(load(FLAWED))
        for rule in ("PKG-002", "PKG-003", "PKG-007", "DOC-001", "DOC-002", "DOC-003", "DATE-001",
                     "DATE-002", "DATE-003", "LOS-002", "BEN-001", "QRY-001"):
            self.assertIn("fail", statuses(f, rule), rule)
        self.assertIn("warn", statuses(f, "DOC-004"))
        self.assertIn("warn", statuses(f, "LOS-003"))

    def test_unknown_package(self):
        c = load(CLEAN)
        c["packages"][0]["code"] = "SYN-XX-99"
        self.assertEqual(statuses(run(c), "PKG-001"), ["fail"])

    def test_gender_restricted_package(self):
        c = load(CLEAN)
        c["packages"] = [{"code": "SYN-OG-01", "procedure_code": "SYN-OG-01A", "procedure_at": "2026-11-03T10:00:00", "procedure_done": True}]
        self.assertEqual(statuses(run(c), "PKG-006"), ["fail"])

    def test_two_medical_packages(self):
        c = load(CLEAN)
        c["packages"] = [{"code": "SYN-MG-01", "procedure_code": "SYN-MG-01A"}] * 2
        self.assertEqual(statuses(run(c), "PKG-004"), ["fail"])

    def test_multi_surgical_is_info(self):
        c = load(CLEAN)
        c["packages"].append({"code": "SYN-SG-02", "procedure_code": "SYN-SG-02A", "procedure_at": "2026-11-03T11:00:00+05:30", "procedure_done": True})
        self.assertEqual(statuses(run(c), "PKG-005"), ["info"])

    def test_medical_stay_under_24h(self):
        c = load(CLEAN)
        c["packages"] = [{"code": "SYN-MG-01", "procedure_code": "SYN-MG-01A"}]
        c["discharge_at"] = "2026-11-02T20:00:00+05:30"
        self.assertEqual(statuses(run(c), "LOS-001"), ["fail"])

    def test_emergency_docs_late(self):
        c = load(CLEAN)
        c["preauth"].update({"emergency": True, "raised_at": "2026-11-02T15:00:00+05:30", "docs_uploaded_at": "2026-11-03T16:00:00+05:30"})
        self.assertEqual(statuses(run(c), "DATE-003"), ["fail"])
        c["preauth"]["docs_uploaded_at"] = "2026-11-03T10:00:00+05:30"
        self.assertEqual(statuses(run(c), "DATE-003"), ["pass"])

    def test_offline_registration_allows_30_days(self):
        c = load(CLEAN)
        c["registration"].update({"registered_at": "2026-11-12T09:00:00+05:30", "offline": True})
        self.assertEqual(statuses(run(c), "DATE-002"), ["pass"])

    def test_lama_before_surgery_and_after(self):
        c = load(CLEAN)
        c["discharge_type"] = "LAMA"
        c["packages"][0]["procedure_done"] = False
        self.assertEqual(statuses(run(c), "DOC-005"), ["fail"])
        c["packages"][0]["procedure_done"] = True
        self.assertEqual(statuses(run(c), "DOC-005"), ["fail"])  # daily case sheets + indemnity missing
        for t in ("daily_case_sheets", "indemnity_consent"):
            c["documents"].append({"type": t, "stage": "claim"})
        self.assertEqual(statuses(run(c), "DOC-005"), ["pass"])

    def test_submission_window_configurable(self):
        c, master = load(CLEAN), load(MASTER)
        rules = pc.load_rules(pc.DEFAULT_RULES)
        for r in rules:
            if r["id"] == "SUB-001":
                r["params"] = {"max_days_after_discharge": 0}
        f = pc.run(c, master, rules, pc.ts(c["as_of"], "as_of"))
        self.assertEqual(statuses(f, "SUB-001"), ["warn"])

    def test_aadhaar_like_value_fails(self):
        c = load(CLEAN)
        c["note"] = "id 2000 0000 0000"  # synthetic digits, not a real Aadhaar
        self.assertEqual(statuses(run(c), "PRIV-001"), ["fail"])

    def test_bad_date_is_input_error(self):
        c = load(CLEAN)
        c["admission_at"] = "02/11/2026"
        with self.assertRaises(pc.InputError):
            run(c)


class TestCli(unittest.TestCase):
    def test_exit_codes(self):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(pc.main([CLEAN, "--master", MASTER]), 0)
            self.assertEqual(pc.main([FLAWED, "--master", MASTER, "--json"]), 1)
            self.assertEqual(pc.main(["/nonexistent.json", "--master", MASTER]), 2)


if __name__ == "__main__":
    unittest.main()
