#!/usr/bin/env python3
"""skill-lint: gap-filler checks for Agent Skills (SKILL.md) that existing OSS tools don't cover.

Usage: python skill_lint.py <skill-dir-or-root> [--json]
Exit 1 if any skill has an error, 2 on bad usage. Python 3 stdlib only.

Checks done here (see OVERLAP.md for why only these):
  * healthcare safety rules (disclaimer, red-flag escalation, scope, PHI, sources, jurisdiction)
  * referenced relative files exist (no OSS validator does this)
  * description has a "Use when ..." trigger, body <= 500 lines, a workflow/steps section
    (deterministic CI versions of SkillCheck heuristics, which only run as an LLM prompt)
Spec checks (name/description limits, allowed fields) are delegated to the agentskills reference
validator when it is installed (`pip install skills-ref`). Security scanning is out of scope:
use cisco-ai-skill-scanner or snyk-agent-scan.
"""
import json
import os
import re
import sys

try:  # reuse the spec validator instead of re-implementing it
    from skills_ref.validator import validate as spec_validate
except ImportError:
    spec_validate = None

ERROR, WARN = "error", "warn"
PENALTY = {ERROR: 25, WARN: 10}
BODY_LINE_BUDGET = 500
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}

TRIGGER_RE = re.compile(
    r"\b(use|invoke|apply|load|trigger(s|ed)?|activate)\b[^.]{0,40}?\b(when|whenever|if|before|after)\b"
    r"|\bwhen (the )?(user|you|asked|working|someone)\b|\btriggers? on\b", re.I)
WORKFLOW_HEAD_RE = re.compile(
    r"workflow|steps?\b|process|procedure|instructions|how (it|to)|quick ?start|usage|checklist|phase|流程|步骤", re.I)

# --- healthcare rules ---
HEALTH_MARK_RE = re.compile(r"\b(health|medical|clinical|healthcare|medicine)\b", re.I)
# Name/description terms that mean "this skill gives health guidance". Bare "health", "diagnose",
# "symptom", "clinical" are left out: they hit debugging, SEO, and "project health" skills.
HEALTH_RE = re.compile(
    r"\b(medical|medicine|healthcare|clinicians?|patients?|medications?|dosage|nutrition|wellness)\b"
    r"|\b(personal|family|mental|oral|skin|sexual|sleep|occupational|travel|public|reproductive|maternal|child) health\b"
    r"|\bhealth (data|records?|conditions?|analy\w*|advice|trends?|information|metrics|profile|status|"
    r"monitoring|tracking|goals?|risks?|questions?)\b|健康|医疗|疾病|中医|体质", re.I)
# (code, severity, where, regex, message). where="head" = must match a heading; "text" = anywhere in prose.
HEALTH_RULES = [
    ("health-disclaimer", ERROR, "head", re.compile(r"disclaim|safety|not medical advice|免责|安全", re.I),
     "no Safety/Disclaimer section heading"),
    ("health-redflag", ERROR, "head", re.compile(r"red.?flag|escalat|emergenc|urgent|when to seek|危险信号|就医|急", re.I),
     "no Red flags/Escalation section heading"),
    ("health-scope", WARN, "text", re.compile(
        r"(not|never|does not|doesn't|cannot|won't)\s+(\w+\s+){0,3}(diagnos|prescrib|replace|substitute)", re.I),
     "no explicit 'does not diagnose/prescribe/replace a clinician' scope statement"),
    ("health-phi", WARN, "text", re.compile(r"\bPHI\b|HIPAA|DPDP|personal (health )?(data|information)|privacy|de-?identif|隐私", re.I),
     "no PHI/privacy handling guidance (HIPAA / India DPDP Act)"),
    ("health-sources", WARN, "text", re.compile(
        r"\b(cite|citations?|guidelines?|evidence|PubMed|doi)\b|\b(?-i:WHO|CDC|NICE|ICMR|FDA|CDSCO|USPSTF)\b", re.I),
     "no instruction to cite sources/guidelines"),
    ("health-jurisdiction", WARN, "text", re.compile(
        r"\b(United States|India|jurisdiction|local regulations?)\b|\b(?-i:US|USA|FDA|CDSCO|ICMR)\b", re.I),
     "no jurisdiction note (US/India rules, emergency numbers 911/112 differ)"),
]
DOSE_RE = re.compile(r"\b\d+(\.\d+)?\s?(-\s?\d+\s?)?(mg|mcg|µg|g|ml|IU|units?)\b(?!\w)", re.I)
CLINICIAN_RE = re.compile(r"consult|clinician|doctor|physician|pharmacist|healthcare (provider|professional)|医生|医师", re.I)


def parse_frontmatter(text):
    """Return (dict, body) or (None, text). YAML subset: scalars, block scalars, quoted strings,
    one level of nested maps, inline/dash lists. Enough to read name/description/metadata."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, text
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return None, text
    fm, key = {}, None
    for raw in lines[1:end]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", raw)
        if m and not raw[0].isspace():
            key, val = m.group(1), m.group(2).strip()
            fm[key] = "" if val in ("|", ">", "|-", ">-", "|+", ">+") else _scalar(val)
            continue
        if key is None:
            continue
        sub = re.match(r"^\s+([A-Za-z0-9_-]+):\s*(.*)$", raw)
        item = re.match(r"^\s*-\s+(.*)$", raw)
        if sub and isinstance(fm[key], (dict, str)) and not (isinstance(fm[key], str) and fm[key]):
            fm[key] = fm[key] or {}
            fm[key][sub.group(1)] = _scalar(sub.group(2).strip())
        elif item and (fm[key] == "" or isinstance(fm[key], list)):
            fm[key] = (fm[key] or []) + [_scalar(item.group(1).strip())]
        elif isinstance(fm[key], str):  # block scalar or folded plain continuation
            fm[key] = (fm[key] + " " + raw.strip()).strip()
    return fm, "\n".join(lines[end + 1:])


def _scalar(v):
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    if v.startswith("[") and v.endswith("]"):
        return [_scalar(x.strip()) for x in v[1:-1].split(",") if x.strip()]
    return v


def _flat(v):
    if isinstance(v, dict):
        return " ".join(_flat(x) for x in v.values())
    if isinstance(v, list):
        return " ".join(_flat(x) for x in v)
    return str(v)


def strip_code(body):
    return re.sub(r"^(```|~~~).*?^\1", "", body, flags=re.S | re.M)


def is_health(fm, body):
    """Health if `domain:` (top level or under metadata) says so, if tags/keywords/category or
    name/description use clinical terms,
    or if the body uses 3+ distinct clinical terms (patient, medication, dosage, ...)."""
    meta = fm.get("metadata") if isinstance(fm.get("metadata"), dict) else {}
    if HEALTH_MARK_RE.search(_flat(fm.get("domain", "")) + " " + _flat(meta.get("domain", ""))):
        return True
    # bare "health" tags are skipped: "project health", "skill-health" are not medical
    tags = " ".join(_flat(d.get(k, "")) for d in (fm, meta) for k in ("tags", "keywords", "category"))
    if HEALTH_RE.search(tags):
        return True
    if HEALTH_RE.search(str(fm.get("name", "")) + " " + str(fm.get("description", ""))):
        return True
    terms = {m.lower() for m in re.findall(
        r"\b(patients?|medications?|dosage|clinicians?|physicians?|diseases?|prescriptions?|contraindicat\w+)\b", body, re.I)}
    return len({t.rstrip("s")[:7] for t in terms}) >= 3


def lint_skill(path):
    """Lint one SKILL.md. Returns dict with name, path, health, score, issues."""
    skill_dir = os.path.dirname(os.path.abspath(path))
    issues = []
    add = lambda sev, code, msg: issues.append({"severity": sev, "code": code, "message": msg})
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    fm, body = parse_frontmatter(text)
    if fm is None:
        add(ERROR, "frontmatter", "missing or unterminated YAML frontmatter (--- ... ---)")
        fm = {}
    if spec_validate:
        for msg in spec_validate(skill_dir):
            add(ERROR, "spec", msg)

    desc = fm.get("description")
    user_only = str(fm.get("disable-model-invocation", "")).lower() == "true"
    if isinstance(desc, str) and desc.strip() and not user_only and not TRIGGER_RE.search(desc):
        add(WARN, "desc-trigger", "description has no 'Use when ...' trigger clause")
    elif not (isinstance(desc, str) and desc.strip()) and not spec_validate:
        add(ERROR, "desc-missing", "frontmatter has no description")

    n_lines = body.count("\n") + 1
    if n_lines > BODY_LINE_BUDGET:
        add(WARN, "body-length", f"body is {n_lines} lines (budget {BODY_LINE_BUDGET}); move detail to references/")

    prose = strip_code(body)
    links = re.findall(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", prose)
    ticks = re.findall(r"`((?:scripts|references|assets)/[^`\s]+)", prose)  # also `scripts/x.py --args`
    for ref, sev in [(l, ERROR) for l in links] + [(t, WARN) for t in ticks]:
        target = ref.split("#")[0]
        if not target or re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or "{" in target or "*" in target:
            continue  # URLs, anchors, templated or glob paths
        if os.path.isabs(target) or target.startswith("~"):
            continue  # shortcut: absolute paths aren't portable but aren't "missing"; flag if it bites
        if not os.path.exists(os.path.normpath(os.path.join(skill_dir, target))):
            add(sev, "ref-missing", f"referenced file not found: {target}")

    headings = re.findall(r"^#{1,6}\s+(.+)$", prose, re.M)
    steps = re.findall(r"^\s*\d+[.)]\s+\S", prose, re.M)
    if not any(WORKFLOW_HEAD_RE.search(h) for h in headings) and len(steps) < 3:
        add(WARN, "no-workflow", "no workflow/steps section or numbered steps")

    health = is_health(fm, body)
    if health:
        head_text = "\n".join(headings)
        for code, sev, where, rx, msg in HEALTH_RULES:
            if not rx.search(head_text if where == "head" else prose):
                add(sev, code, msg)
        if DOSE_RE.search(prose) and not CLINICIAN_RE.search(prose):
            add(ERROR, "health-dosing", "gives doses/amounts with no 'consult a clinician/pharmacist' guard")

    score = max(0, 100 - sum(PENALTY[i["severity"]] for i in issues))
    name = fm.get("name")
    return {"name": name if isinstance(name, str) and name else os.path.basename(skill_dir),
            "path": path, "health": health, "score": score, "issues": issues}


def find_skills(root):
    if os.path.isfile(root):
        return [root]
    if os.path.isfile(os.path.join(root, "SKILL.md")):
        return [os.path.join(root, "SKILL.md")]
    found, seen = [], set()
    for d, subdirs, files in os.walk(root, followlinks=True):  # installed skills are often symlinks
        real = os.path.realpath(d)
        if real in seen:
            subdirs[:] = []
            continue
        seen.add(real)
        subdirs[:] = sorted(s for s in subdirs if s not in SKIP_DIRS)
        if "SKILL.md" in files:
            found.append(os.path.join(d, "SKILL.md"))
    return found


def main(argv=None, out=sys.stdout):
    argv = sys.argv[1:] if argv is None else argv
    as_json = "--json" in argv
    args = [a for a in argv if a != "--json"]
    if len(args) != 1:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    paths = find_skills(args[0])
    if not paths:
        print(f"no SKILL.md found under {args[0]}", file=sys.stderr)
        return 2
    if not spec_validate:
        print("note: skills-ref not installed; spec checks skipped (pip install skills-ref)", file=sys.stderr)
    results = [lint_skill(p) for p in paths]
    if as_json:
        json.dump(results, out, indent=2, ensure_ascii=False)
        out.write("\n")
    else:
        for r in results:
            tag = " [health]" if r["health"] else ""
            out.write(f"{r['score']:3d}  {r['name']}{tag}  ({r['path']})\n")
            for i in r["issues"]:
                out.write(f"     {i['severity']:5s} {i['code']}: {i['message']}\n")
        n_err = sum(any(i["severity"] == ERROR for i in r["issues"]) for r in results)
        avg = sum(r["score"] for r in results) / len(results)
        out.write(f"\n{len(results)} skill(s), {n_err} with errors, mean score {avg:.0f}\n")
    return 1 if any(i["severity"] == ERROR for r in results for i in r["issues"]) else 0


if __name__ == "__main__":
    sys.exit(main())
