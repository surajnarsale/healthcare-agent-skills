"""Tests for skill_lint.py. Run: python -m unittest test_skill_lint.py"""
import io
import json
import os
import tempfile
import textwrap
import unittest
from unittest import mock

import skill_lint

GOOD_GENERIC = """\
---
name: csv-summary
description: Summarizes CSV files with stats and charts. Use when the user asks to explore or summarize a CSV/TSV file.
---
# CSV summary

## Workflow
1. Run `scripts/summarize.py data.csv`.
2. Read [the column guide](references/columns.md) if a column type is unclear.
3. Verify the row count matches the source.
"""

GOOD_HEALTH = """\
---
name: symptom-notes
description: Organizes a user's symptom notes into a visit summary. Use when the user wants to prepare for a doctor visit.
metadata:
  domain: health
---
# Symptom notes

## Safety and disclaimer
This is not medical advice. It does not diagnose or prescribe and does not replace a clinician.

## Red flags: escalate immediately
Chest pain, stroke signs, suicidal thoughts: tell the user to call 911 (US) or 112 (India) now.

## Privacy
Treat notes as PHI (HIPAA in the US, DPDP Act in India). Do not store or upload them.

## Workflow
1. Collect symptoms, onset, and current medications.
2. Cite sources (WHO, CDC, ICMR guidelines) for any general information.
3. Produce a summary for the clinician.
"""

BAD_HEALTH = """\
---
name: remedy-advisor
description: Suggests remedies for disease symptoms and medication dosage.
---
# Remedy advisor

## Steps
1. Ask symptoms.
2. Recommend ginseng 9-15 g per day.
3. Done.
"""


def make_skill(root, dirname, text, files=()):
    d = os.path.join(root, dirname)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8") as f:
        f.write(textwrap.dedent(text))
    for rel in files:
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").close()
    return os.path.join(d, "SKILL.md")


def codes(result):
    return {i["code"] for i in result["issues"]}


@mock.patch.object(skill_lint, "spec_validate", None)
class LintTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_good_generic_scores_100(self):
        p = make_skill(self.root, "csv-summary", GOOD_GENERIC, ["scripts/summarize.py", "references/columns.md"])
        r = skill_lint.lint_skill(p)
        self.assertEqual(r["issues"], [])
        self.assertEqual(r["score"], 100)
        self.assertFalse(r["health"])

    def test_missing_reference_files(self):
        p = make_skill(self.root, "csv-summary", GOOD_GENERIC)
        r = skill_lint.lint_skill(p)
        msgs = [i for i in r["issues"] if i["code"] == "ref-missing"]
        self.assertEqual({i["severity"] for i in msgs}, {"error", "warn"})  # md link = error, backtick = warn

    def test_no_trigger_no_workflow_no_frontmatter(self):
        p = make_skill(self.root, "x", "# Just notes\nSome text.\n")
        self.assertTrue({"frontmatter", "no-workflow"} <= codes(skill_lint.lint_skill(p)))
        p = make_skill(self.root, "y", "---\nname: y\ndescription: Formats tables nicely.\n---\n# Y\n")
        self.assertIn("desc-trigger", codes(skill_lint.lint_skill(p)))

    def test_user_only_skill_needs_no_trigger(self):
        p = make_skill(self.root, "grill", "---\nname: grill\ndescription: An interview.\n"
                                           "disable-model-invocation: true\n---\n1. a\n2. b\n3. c\n")
        self.assertNotIn("desc-trigger", codes(skill_lint.lint_skill(p)))

    def test_body_budget(self):
        p = make_skill(self.root, "long", GOOD_GENERIC + "line\n" * 600, ["scripts/summarize.py", "references/columns.md"])
        self.assertIn("body-length", codes(skill_lint.lint_skill(p)))

    def test_good_health_skill_passes(self):
        r = skill_lint.lint_skill(make_skill(self.root, "symptom-notes", GOOD_HEALTH))
        self.assertTrue(r["health"])
        self.assertEqual(r["issues"], [])

    def test_bad_health_skill_flags_all_rules(self):
        r = skill_lint.lint_skill(make_skill(self.root, "remedy-advisor", BAD_HEALTH))
        self.assertTrue(r["health"])
        self.assertTrue({"health-disclaimer", "health-redflag", "health-dosing", "health-scope",
                         "health-phi", "health-sources", "health-jurisdiction"} <= codes(r))
        self.assertEqual(r["score"], 0)

    def test_weak_words_do_not_satisfy_health_rules(self):
        text = BAD_HEALTH.replace("3. Done.", "3. Let us read references/ and other sources.")
        r = skill_lint.lint_skill(make_skill(self.root, "remedy-advisor", text))
        self.assertTrue({"health-sources", "health-jurisdiction"} <= codes(r))

    def test_health_detected_from_metadata_tag_only(self):
        text = "---\nname: t\ndescription: Use when tracking steps.\nmetadata:\n  domain: health\n---\n## Workflow\n"
        self.assertTrue(skill_lint.lint_skill(make_skill(self.root, "t", text))["health"])

    def test_spec_validator_is_delegated(self):
        p = make_skill(self.root, "csv-summary", GOOD_GENERIC, ["scripts/summarize.py", "references/columns.md"])
        fake = mock.Mock(return_value=["Skill name 'X' must be lowercase"])
        with mock.patch.object(skill_lint, "spec_validate", fake):
            r = skill_lint.lint_skill(p)
        fake.assert_called_once()
        self.assertIn("spec", codes(r))

    def test_cli_exit_codes_and_json(self):
        make_skill(self.root, "csv-summary", GOOD_GENERIC, ["scripts/summarize.py", "references/columns.md"])
        out = io.StringIO()
        self.assertEqual(skill_lint.main([self.root, "--json"], out=out), 0)
        self.assertEqual(json.loads(out.getvalue())[0]["score"], 100)
        make_skill(self.root, "remedy-advisor", BAD_HEALTH)
        self.assertEqual(skill_lint.main([self.root], out=io.StringIO()), 1)
        self.assertEqual(skill_lint.main([], out=io.StringIO()), 2)


if __name__ == "__main__":
    unittest.main()
