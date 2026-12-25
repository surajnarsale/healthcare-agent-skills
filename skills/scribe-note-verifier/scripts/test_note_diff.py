"""Run: python3 -m unittest discover -s scripts   (from the skill dir)"""
import os
import unittest

import note_diff as nd

HERE = os.path.dirname(os.path.abspath(__file__))
EX = os.path.join(HERE, "..", "examples", "visit-001")
T = open(os.path.join(EX, "transcript.txt")).read()


def checks(rows):
    return sorted(r["check"] for r in rows)


class TestNormalize(unittest.TestCase):
    def test_number_words_units_bp(self):
        self.assertEqual(nd.normalize("Ten milligrams"), "10 mg")
        self.assertEqual(nd.normalize("forty-five micrograms"), "45 mcg")
        self.assertEqual(nd.normalize("150 over 92"), "150/92")
        self.assertEqual(nd.normalize("one hundred fifty over ninety"), "1 hundred 50/90")  # limit: "hundred" not parsed


class TestExample(unittest.TestCase):
    rows = nd.diff(T, open(os.path.join(EX, "ai-draft-note.md")).read())

    def test_all_planted_mechanical_errors_found(self):
        self.assertEqual(checks(self.rows), sorted([
            "unsupported-med", "omitted-med", "dose-mismatch", "allergy-mismatch", "laterality-flip",
            "negation-flip", "number-mismatch", "unsupported-number", "attribution-check"]))

    def test_every_supported_row_quotes_transcript(self):
        for r in self.rows:
            if r["check"] not in ("unsupported-med", "unsupported-number", "unsupported-finding", "unsupported-allergy"):
                self.assertRegex(r["transcript"], r"T\d+ \[\d\d:\d\d\] (DOCTOR|PATIENT):", r)

    def test_negation_evidence_includes_question(self):
        (r,) = [r for r in self.rows if r["check"] == "negation-flip"]
        self.assertIn("shortness of breath", r["hint"])
        self.assertIn("T5", r["transcript"])
        self.assertIn("T6", r["transcript"])


class TestNoFalsePositives(unittest.TestCase):
    def test_faithful_note_is_clean(self):
        note = ("Left knee pain for 3 weeks, worse on stairs. Evening swelling. No locking.\n"
                "Denies chest pain and shortness of breath.\n"
                "Medications: lisinopril 10 mg daily, atorvastatin 40 mg nightly.\n"
                "Allergies: penicillin (rash).\nBP 150/92. Left knee: mild swelling, full ROM.\n"
                "Plan: start ibuprofen 400 mg three times daily with food for 2 weeks. Recheck BP in 4 weeks.\n")
        self.assertEqual(nd.diff(T, note), [])

    def test_question_alone_is_not_an_assertion(self):
        t = "DOCTOR: Any fever?\nPATIENT: Some swelling, but no fever.\n"
        self.assertEqual(nd.diff(t, "Denies fever. Reports swelling."), [])

    def test_yes_answer_affirms(self):
        t = "DOCTOR: Any nausea?\nPATIENT: Yes, in the mornings.\n"
        self.assertEqual(checks(nd.diff(t, "Denies nausea.")), ["negation-flip"])

    def test_extra_lexicon(self):
        t = "PATIENT: I take Zyloprim 100 mg.\n"
        self.assertEqual(nd.diff(t, "No medications."), [])  # brand not in seed lexicon: silent
        self.assertEqual(checks(nd.diff(t, "No medications.", extra=["zyloprim"])), ["omitted-med"])


if __name__ == "__main__":
    unittest.main()
