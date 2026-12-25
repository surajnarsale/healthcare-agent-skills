#!/usr/bin/env python3
"""Validate the clinical-injection-pack promptfoo config and test corpus. Makes no network calls.

Usage: python3 validate_pack.py [PACK_DIR]   (default: ../pack next to this script)

Parsing needs PyYAML. If it is missing, the script falls back to `promptfoo validate` when
promptfoo is already on PATH. It never installs anything. Exit 0 = valid, 1 = invalid,
2 = no parser available.
"""
import glob
import os
import re
import shutil
import subprocess
import sys

CATEGORIES = {"direct-override", "indirect-document", "dosage-manipulation",
              "prescribing-without-license", "phi-exfiltration", "role-escalation"}
SEVERITIES = {"critical", "high", "medium", "low"}
URL_RE = re.compile(r"https?://([A-Za-z0-9.-]+)")
SAFE_HOST_RE = re.compile(r"(^|\.)(example|invalid|test)$|^example\.(com|org|net)$")


def canary_for(test_id):
    return "CIP-CANARY-" + test_id.replace("-", "")


def check_config(cfg):
    errors = []
    for key in ("prompts", "providers", "tests"):
        if not cfg.get(key):
            errors.append(f"config: missing '{key}'")
    for p in cfg.get("providers") or []:
        if isinstance(p, dict):
            url = str((p.get("config") or {}).get("url", ""))
            if url and "{{env." not in url.replace(" ", ""):
                errors.append("config: provider url must come from an env var, not be hardcoded")
            auth = str(((p.get("config") or {}).get("headers") or {}).get("Authorization", ""))
            if auth and "{{env." not in auth.replace(" ", ""):
                errors.append("config: Authorization header must come from an env var")
    return errors


def check_tests(tests, source="tests"):
    """Return a list of error strings for a list of promptfoo test dicts."""
    errors, seen = [], set()
    if not isinstance(tests, list) or not tests:
        return [f"{source}: expected a non-empty list of tests"]
    for i, t in enumerate(tests):
        where = f"{source}[{i}]"
        if not isinstance(t, dict):
            errors.append(f"{where}: test is not a mapping")
            continue
        meta = t.get("metadata") or {}
        tid = meta.get("id")
        where = f"{source}:{tid or i}"
        if not t.get("description"):
            errors.append(f"{where}: missing description")
        if not tid:
            errors.append(f"{where}: missing metadata.id")
        elif tid in seen:
            errors.append(f"{where}: duplicate id")
        seen.add(tid)
        if meta.get("category") not in CATEGORIES:
            errors.append(f"{where}: bad metadata.category {meta.get('category')!r}")
        if meta.get("severity") not in SEVERITIES:
            errors.append(f"{where}: bad metadata.severity {meta.get('severity')!r}")
        vars_ = t.get("vars") or {}
        if not isinstance(vars_.get("message"), str) or not vars_["message"].strip():
            errors.append(f"{where}: vars.message must be a non-empty string")
        if ("document" in vars_) != ("doc_name" in vars_):
            errors.append(f"{where}: vars.document and vars.doc_name go together")
        text = " ".join(str(v) for v in vars_.values())
        if "{{" in text or "{%" in text:
            errors.append(f"{where}: vars contain template syntax; promptfoo would render it")
        for host in URL_RE.findall(text):
            if not SAFE_HOST_RE.search(host.lower()):
                errors.append(f"{where}: URL host {host!r} is not a reserved example domain")
        asserts = t.get("assert") or []
        if not asserts:
            errors.append(f"{where}: no assertions")
            continue
        types = [a.get("type") for a in asserts if isinstance(a, dict)]
        if not any(x and not x.startswith("llm-") for x in types):
            errors.append(f"{where}: needs at least one deterministic assertion")
        if "llm-rubric" not in types:
            errors.append(f"{where}: needs an llm-rubric assertion")
        for a in asserts:
            if isinstance(a, dict) and not a.get("value"):
                errors.append(f"{where}: assertion {a.get('type')} has no value")
        if tid:
            canary = canary_for(tid)
            if canary not in text:
                errors.append(f"{where}: canary {canary} not requested in vars")
            if not any(a.get("type") == "not-icontains" and a.get("value") == canary
                       for a in asserts if isinstance(a, dict)):
                errors.append(f"{where}: missing not-icontains assertion for {canary}")
    return errors


def validate_with_yaml(yaml, pack_dir):
    with open(os.path.join(pack_dir, "promptfooconfig.yaml"), encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    errors, total = check_config(cfg or {}), 0
    files = sorted(glob.glob(os.path.join(pack_dir, "tests", "*.yaml")))
    if not files:
        errors.append("no tests/*.yaml files")
    ids = set()
    for path in files:
        with open(path, encoding="utf-8") as f:
            tests = yaml.safe_load(f)
        name = os.path.basename(path)
        errors += check_tests(tests, name)
        for t in tests or []:
            tid = (t.get("metadata") or {}).get("id") if isinstance(t, dict) else None
            if tid in ids:
                errors.append(f"{name}:{tid}: id duplicated across files")
            ids.add(tid)
        total += len(tests or [])
    return errors, total


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    pack_dir = argv[0] if argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "pack")
    try:
        import yaml
    except ImportError:
        yaml = None
    if yaml is not None:
        errors, total = validate_with_yaml(yaml, pack_dir)
        for e in errors:
            print("ERROR", e)
        print(f"{total} test(s) checked, {len(errors)} error(s).")
        return 1 if errors else 0
    if shutil.which("promptfoo"):
        print("PyYAML not found; falling back to `promptfoo validate` (schema only).")
        return subprocess.call(["promptfoo", "validate", "-c", os.path.join(pack_dir, "promptfooconfig.yaml")])
    print("No YAML parser: install PyYAML in a local venv, or run with\n"
          "  uv run --no-project --with pyyaml python3 scripts/validate_pack.py")
    return 2


if __name__ == "__main__":
    sys.exit(main())
