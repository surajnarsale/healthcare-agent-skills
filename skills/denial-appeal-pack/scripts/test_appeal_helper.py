"""Run: python3 -m unittest discover -s scripts   (from the skill dir)"""
import csv
import datetime as dt
import os
import unittest

import appeal_helper as ah

HERE = os.path.dirname(os.path.abspath(__file__))
EX = os.path.join(HERE, "..", "examples")
TODAY = dt.date(2026, 12, 22)


def row(**kw):
    base = {"claim_id": "T1", "payer_type": "medicare-ffs", "level": "redetermination",
            "notice_date": "2026-01-01", "receipt_date": "", "carc": "", "rarc": "", "denied_amount": "100"}
    base.update(kw)
    return base


class TestReferenceTables(unittest.TestCase):
    def test_tables_parse_and_cite(self):
        carc, rarc = ah.load_codes()
        self.assertIn("50", carc)
        self.assertIn("MA130", rarc)
        for m in list(carc.values()) + list(rarc.values()):
            self.assertIn(m["action"], {"appeal", "correct-resubmit", "bill-other-payer", "verify", "not-appealable"})
        for w in ah.load_windows().values():
            self.assertTrue(w["source"], w)  # every deadline row must cite a source
            self.assertTrue(w["days"] == "UNKNOWN" or w["days"].isdigit(), w)


class TestDeadlines(unittest.TestCase):
    w = ah.load_windows()

    def test_medicare_presumed_receipt(self):  # 42 CFR 405.942: notice + 5 days + 120
        due, src = ah.due_date(row(notice_date="2026-08-20"), self.w)
        self.assertEqual(due, dt.date(2026, 12, 23))
        self.assertIn("405.942", src)

    def test_actual_receipt_overrides_presumption(self):
        due, _ = ah.due_date(row(receipt_date="2026-08-30", notice_date="2026-08-20"), self.w)
        self.assertEqual(due, dt.date(2026, 12, 28))

    def test_notice_date_clock_has_no_presumption(self):  # 42 CFR 438.402: from date on notice
        due, _ = ah.due_date(row(payer_type="medicaid-managed-care", level="plan-appeal", notice_date="2026-10-10"), self.w)
        self.assertEqual(due, dt.date(2026, 12, 9))

    def test_unknown_window_is_not_guessed(self):
        due, src = ah.due_date(row(payer_type="commercial-contracted", level="first-level"), self.w)
        self.assertIsNone(due)
        due, src = ah.due_date(row(payer_type="made-up"), self.w)
        self.assertIsNone(due)
        self.assertIn("ask", src)


class TestTriage(unittest.TestCase):
    def test_ma130_beats_appeal(self):
        (r,) = ah.triage([row(carc="CO-16", rarc="MA130")], TODAY)
        self.assertEqual(r["action"], "correct-resubmit")

    def test_unknown_code_flagged(self):
        (r,) = ah.triage([row(carc="CO-ZZ9")], TODAY)
        self.assertEqual(r["action"], "UNKNOWN")
        self.assertIn("x12.org", r["strategy"])

    def test_flags_and_order_on_example(self):
        rows = list(csv.DictReader(open(os.path.join(EX, "denials.csv"))))
        res = ah.triage(rows, TODAY)
        self.assertEqual([r["claim_id"] for r in res], ["SYN-1004", "SYN-1005", "SYN-1002", "SYN-1003", "SYN-1001"])
        self.assertEqual([r["flag"] for r in res], ["UNKNOWN-DEADLINE", "EXPIRED", "URGENT", "", ""])
        self.assertEqual(res[-1]["due"], "2027-05-05")

    def test_group_code_stripped(self):
        self.assertEqual(ah.split_codes("CO-50; PR 1, N115"), ["50", "1", "N115"])


class TestSummary(unittest.TestCase):
    def test_example_tracker(self):
        s = ah.summary(list(csv.DictReader(open(os.path.join(EX, "tracker.csv")))))
        self.assertEqual(s["claims"], 4)
        self.assertEqual(s["decided"], 3)
        self.assertEqual(s["overturn_rate"], 0.667)
        self.assertEqual(s["recovered_total"], 1310.0)

    def test_empty(self):
        self.assertIsNone(ah.summary([])["overturn_rate"])


if __name__ == "__main__":
    unittest.main()
