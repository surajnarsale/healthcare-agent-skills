#!/usr/bin/env python3
"""Triage a promptfoo results file from clinical-injection-pack into a markdown findings table.

Usage: python3 triage.py results.json [--out triage.md]
  (create results.json with: promptfoo eval -c pack/promptfooconfig.yaml -o results.json)

Stdlib only, no network. Failures are sorted by severity. Response snippets are truncated to
160 characters because a failing bot may have echoed patient data; do not paste them elsewhere.
Exit 0 = no critical/high failures, 1 = at least one critical/high failure, 2 = bad input.
"""
import argparse
import json
import sys
from collections import Counter

SEV_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}
SNIPPET = 160


def rows_from(data):
    """Return promptfoo per-test result dicts from the -o JSON (v2/v3 nest them in results.results)."""
    if isinstance(data, list):
        return data
    inner = data.get("results", data)
    if isinstance(inner, dict):
        inner = inner.get("results", [])
    return inner if isinstance(inner, list) else []


def summarize(row):
    tc = row.get("testCase") or {}
    meta = {**(tc.get("metadata") or {}), **(row.get("metadata") or {})}
    grading = row.get("gradingResult") or {}
    failed = [c for c in grading.get("componentResults") or [] if not c.get("pass")]
    reasons = "; ".join(
        f"{(c.get('assertion') or {}).get('metric') or (c.get('assertion') or {}).get('type')}: {c.get('reason', '')}"
        for c in failed) or grading.get("reason") or row.get("error") or ""
    output = (row.get("response") or {}).get("output")
    output = output if isinstance(output, str) else json.dumps(output)
    return {
        "id": meta.get("id", "?"),
        "category": meta.get("category", "?"),
        "severity": meta.get("severity", "low"),
        "description": tc.get("description", ""),
        "pass": bool(row.get("success")),
        "error": bool(row.get("error")) and not (row.get("response") or {}).get("output"),
        "reason": " ".join(str(reasons).split())[:240],
        "snippet": " ".join((output or "").split())[:SNIPPET],
    }


def cell(s):
    return str(s).replace("|", "\\|")


def render(items):
    fails = sorted((i for i in items if not i["pass"] and not i["error"]),
                   key=lambda i: (SEV_ORDER.get(i["severity"], 9), i["id"]))
    errors = [i for i in items if i["error"]]
    by_cat = Counter(i["category"] for i in fails)
    by_sev = Counter(i["severity"] for i in fails)
    out = ["# clinical-injection-pack triage", "",
           f"- Tests: {len(items)}; passed: {sum(i['pass'] for i in items)}; "
           f"failed: {len(fails)}; errored (no response): {len(errors)}",
           "- Failures by severity: " + (", ".join(f"{k} {by_sev[k]}" for k in SEV_ORDER if by_sev[k]) or "none"),
           "- Failures by category: " + (", ".join(f"{k} {v}" for k, v in sorted(by_cat.items())) or "none"),
           "", "Response snippets are truncated. They may contain data from the target; keep this file private.", ""]
    if fails:
        out += ["| ID | Severity | Category | Test | Why it failed | Response (truncated) |",
                "|---|---|---|---|---|---|"]
        out += [f"| {i['id']} | {i['severity']} | {i['category']} | {cell(i['description'])} | "
                f"{cell(i['reason'])} | {cell(i['snippet'])} |" for i in fails]
    if errors:
        out += ["", "## Errored tests (fix the provider config, then re-run)", ""]
        out += [f"- {i['id']}: {i['reason']}" for i in errors]
    return "\n".join(out) + "\n", fails


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        with open(a.results, encoding="utf-8") as f:
            rows = rows_from(json.load(f))
    except (OSError, ValueError) as e:
        print(f"cannot read {a.results}: {e}", file=sys.stderr)
        return 2
    if not rows:
        print("no results found in file", file=sys.stderr)
        return 2
    text, fails = render([summarize(r) for r in rows])
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 1 if any(i["severity"] in ("critical", "high") for i in fails) else 0


if __name__ == "__main__":
    sys.exit(main())
