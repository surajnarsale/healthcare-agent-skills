#!/usr/bin/env python3
"""Pre-submission check of an AB PM-JAY claim packet against cited rules.

Usage:
  python3 precheck.py claim.json --master package-master.json [--rules DIR] [--as-of YYYY-MM-DD] [--json]

Exit 0 = no failures, 1 = at least one failure, 2 = bad input or bad rules file.
Python 3 stdlib only. Reads local files, never sends data anywhere.
The result is a draft for the hospital's PM-JAY desk (MEDCO) to review, not an adjudication.
"""
import argparse
import datetime as dt
import glob
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_RULES = os.path.join(HERE, "..", "rules")
AADHAAR_RE = re.compile(r"(?<!\d)[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}(?!\d)")


class InputError(Exception):
    pass


def ts(value, field):
    if not value:
        return None
    try:
        t = dt.datetime.fromisoformat(value)
    except (TypeError, ValueError):
        raise InputError(f"{field}: {value!r} is not an ISO date/time")
    return t.replace(tzinfo=None)  # shortcut: assumes one time zone (IST) across the packet


def pkgs(claim, master):
    """Booked packages joined with their master entry (None if not in master)."""
    return [(p, master["packages"].get(p.get("code"))) for p in claim.get("packages") or []]


def doc_types(claim, stage=None):
    return {d.get("type") for d in claim.get("documents") or [] if stage is None or d.get("stage") == stage}


def stay_hours(claim):
    a, d = ts(claim.get("admission_at"), "admission_at"), ts(claim.get("discharge_at"), "discharge_at")
    return (d - a).total_seconds() / 3600 if a and d else None


# Each check returns a list of (ok, detail). ok=None means not applicable / skipped.
def c_package_in_master(claim, master, p):
    out = [(m is not None, f"{pk.get('code')}: " + ("in master" if m else "not in master")) for pk, m in pkgs(claim, master)]
    return out or [(False, "no package booked")]


def c_hbp_version_match(claim, master, p):
    cv, mv = claim.get("hbp_version"), master.get("hbp_version")
    return [(cv == mv, f"claim {cv!r} vs master {mv!r}")]


def _types(claim, master):
    return [m.get("type") for _, m in pkgs(claim, master) if m]


def c_no_medical_surgical_mix(claim, master, p):
    t = _types(claim, master)
    return [(not ("medical" in t and "surgical" in t), f"package types {t}")]


def c_single_medical_package(claim, master, p):
    n = _types(claim, master).count("medical")
    return [(n <= 1, f"{n} medical package(s)")] if n else [(None, "no medical package")]


def c_multi_surgical_payout(claim, master, p):
    n = _types(claim, master).count("surgical")
    return [(False, f"{n} surgical packages booked")] if n > 1 else [(None, "single surgical package or none")]


def c_gender_match(claim, master, p):
    g = (claim.get("patient") or {}).get("gender")
    out = []
    for pk, m in pkgs(claim, master):
        if m and m.get("gender"):
            out.append((g == m["gender"], f"{pk['code']} restricted to {m['gender']}, patient {g!r}"))
    return out or [(None, "no gender-restricted package")]


def c_procedure_in_package(claim, master, p):
    out = []
    for pk, m in pkgs(claim, master):
        if m:
            proc = pk.get("procedure_code")
            out.append((proc in (m.get("procedures") or []), f"{pk.get('code')}: procedure {proc!r}"))
    return out or [(None, "no package in master")]


def c_mandatory_docs(claim, master, p):
    stage = p["stage"]
    have = doc_types(claim, stage)
    out = []
    for pk, m in pkgs(claim, master):
        if not m:
            continue
        if stage == "preauth" and not m.get("preauth_required", True):
            out.append((None, f"{pk['code']}: pre-auth not required (auto-approved package)"))
            continue
        need = (m.get("mandatory_docs") or {}).get(stage) or []
        missing = [d for d in need if d not in have]
        out.append((not missing, f"{pk['code']}: {len(need) - len(missing)}/{len(need)} present" + (f", missing {missing}" if missing else "")))
    return out or [(None, "no package in master")]


def c_biometric_photo(claim, master, p):
    if (claim.get("registration") or {}).get("biometric_auth", True):
        return [(None, "registered with biometric authentication")]
    return [("patient_photo" in doc_types(claim), "registered without biometrics; patient_photo " + ("attached" if "patient_photo" in doc_types(claim) else "missing"))]


def c_implant_barcode(claim, master, p):
    used = [pk["code"] for pk in claim.get("packages") or [] if pk.get("implant_used")]
    if not used:
        return [(None, "no implant used")]
    return [("implant_barcode" in doc_types(claim), f"implant used in {used}")]


def c_lama_dama(claim, master, p):
    kind = (claim.get("discharge_type") or "normal").upper()
    if kind not in ("LAMA", "DAMA"):
        return [(None, f"discharge type {kind.lower()}")]
    have, out = doc_types(claim), []
    for pk, m in pkgs(claim, master):
        if not m:
            continue
        if m.get("type") == "surgical" and not pk.get("procedure_done", False):
            out.append((False, f"{pk['code']}: {kind} before surgery - no payment"))
            continue
        need = p["surgical_docs"] if m.get("type") == "surgical" else p["medical_docs"]
        missing = [d for d in need if d not in have]
        payout = "75% of package rate" if m.get("type") == "surgical" else "per-day rate for full days admitted"
        out.append((not missing, f"{pk['code']}: {kind}, expect {payout}" + (f"; missing {missing}" if missing else "")))
    return out or [(None, "no package in master")]


def c_date_order(claim, master, p):
    a, d = ts(claim.get("admission_at"), "admission_at"), ts(claim.get("discharge_at"), "discharge_at")
    if not a or not d:
        return [(False, "admission_at and discharge_at are required")]
    out = [(a <= d, f"admission {a:%Y-%m-%d %H:%M} -> discharge {d:%Y-%m-%d %H:%M}")]
    for pk in claim.get("packages") or []:
        pd_ = ts(pk.get("procedure_at"), "procedure_at")
        if pd_:
            out.append((a <= pd_ <= d, f"{pk.get('code')}: procedure {pd_:%Y-%m-%d %H:%M} within stay"))
    pre = ts((claim.get("preauth") or {}).get("raised_at"), "preauth.raised_at")
    if pre:
        out.append((pre <= d, f"pre-auth raised {pre:%Y-%m-%d %H:%M} before discharge"))
    return out


def c_registration_backdate(claim, master, p):
    reg = claim.get("registration") or {}
    r, a = ts(reg.get("registered_at"), "registration.registered_at"), ts(claim.get("admission_at"), "admission_at")
    if not r or not a:
        return [(None, "registration time not given")]
    limit = p["offline_max_days"] if reg.get("offline") else p["max_days"]
    lag = (r - a).total_seconds() / 86400
    return [(lag <= limit, f"registered {lag:.1f} day(s) after admission (limit {limit})")]


def c_preauth_before_treatment(claim, master, p):
    if not any(m and m.get("preauth_required", True) for _, m in pkgs(claim, master)):
        return [(None, "no package needs pre-auth")]
    pa = claim.get("preauth") or {}
    raised, start = ts(pa.get("raised_at"), "preauth.raised_at"), ts(claim.get("treatment_started_at"), "treatment_started_at")
    if not raised or not start:
        return [(False, "preauth.raised_at and treatment_started_at are required")]
    if not pa.get("emergency"):
        return [(raised <= start, f"pre-auth {raised:%Y-%m-%d %H:%M}, treatment {start:%Y-%m-%d %H:%M}")]
    up = ts(pa.get("docs_uploaded_at"), "preauth.docs_uploaded_at")
    if not up:
        return [(False, "emergency pre-auth: docs_uploaded_at missing")]
    h = (up - start).total_seconds() / 3600
    return [(h <= p["emergency_doc_hours"], f"emergency: documents uploaded {h:.1f} h after treatment start (limit {p['emergency_doc_hours']} h)")]


def c_medical_min_stay(claim, master, p):
    if "medical" not in _types(claim, master):
        return [(None, "no medical package")]
    h = stay_hours(claim)
    if h is None:
        return [(False, "stay length unknown")]
    return [(h >= p["min_hours"], f"stay {h:.1f} h (minimum {p['min_hours']} h)")]


def c_medical_enhancement(claim, master, p):
    if "medical" not in _types(claim, master):
        return [(None, "no medical package")]
    pa = claim.get("preauth") or {}
    enh = [e.get("days", 0) for e in pa.get("enhancements") or []]
    allowed = pa.get("approved_days", 1) + sum(enh)
    h = stay_hours(claim)
    days = math.ceil(h / 24) if h else 0
    out = [(days <= allowed, f"stay {days} day(s), approved {allowed} (initial {pa.get('approved_days', 1)} + enhancements {enh})")]
    big = [e for e in enh if e > p["max_days_per_enhancement"]]
    if big:
        out.append((False, f"enhancement(s) {big} exceed {p['max_days_per_enhancement']} days per request"))
    return out


def c_los_outlier(claim, master, p):
    h, out = stay_hours(claim), []
    for pk, m in pkgs(claim, master):
        if m and m.get("typical_los_days") and h is not None:
            los = h / 24
            out.append((los <= p["factor"] * m["typical_los_days"], f"{pk['code']}: {los:.1f} days vs typical {m['typical_los_days']}"))
    return out or [(None, "no typical LOS in master")]


def c_beneficiary_id_match(claim, master, p):
    ids = {"claim": claim.get("beneficiary_id"), "preauth": (claim.get("preauth") or {}).get("beneficiary_id")}
    for i, d in enumerate(claim.get("documents") or []):
        if d.get("beneficiary_id"):
            ids[f"documents[{i}]:{d.get('type')}"] = d["beneficiary_id"]
    vals = {v for v in ids.values() if v}
    odd = [k for k, v in ids.items() if v and v != ids["claim"]]
    return [(bool(ids["claim"]) and len(vals) == 1, "all match" if len(vals) == 1 and ids["claim"] else f"mismatch in {odd or ['claim (missing)']}")]


def c_query_pending(claim, master, p, as_of=None):
    out = []
    for i, q in enumerate(claim.get("queries") or []):
        raised = ts(q.get("raised_at"), f"queries[{i}].raised_at")
        if q.get("responded_at"):
            h = (ts(q["responded_at"], f"queries[{i}].responded_at") - raised).total_seconds() / 3600
            out.append((True, f"query {i} answered after {h:.0f} h (suggested {p['suggested_hours']} h)"))
            continue
        age = (as_of - raised).total_seconds() / 86400
        out.append((age <= p["reject_after_days"], f"query {i} open {age:.1f} day(s) (claim may be rejected after {p['reject_after_days']})"))
    return out or [(None, "no queries")]


def c_claim_submission_window(claim, master, p):
    limit = p.get("max_days_after_discharge")
    if limit is None:
        return [(None, "skipped: set max_days_after_discharge from your SHA circular")]
    d, s = ts(claim.get("discharge_at"), "discharge_at"), ts(claim.get("claim_submitted_at"), "claim_submitted_at")
    if not d or not s:
        return [(None, "claim_submitted_at not given")]
    lag = (s - d).total_seconds() / 86400
    return [(lag <= limit, f"submitted {lag:.1f} day(s) after discharge (limit {limit})")]


def _strings(node):
    if isinstance(node, dict):
        for v in node.values():
            yield from _strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from _strings(v)
    elif isinstance(node, str):
        yield node


def c_no_aadhaar(claim, master, p):
    hits = sum(bool(AADHAAR_RE.search(s)) for s in _strings(claim))
    return [(hits == 0, f"{hits} Aadhaar-like value(s)" if hits else "none found")]


CHECKS = {name[2:]: fn for name, fn in globals().items() if name.startswith("c_")}


def load_rules(rules_dir):
    files = sorted(glob.glob(os.path.join(rules_dir, "*.json")))
    if not files:
        raise InputError(f"no rules/*.json in {rules_dir}")
    rules = []
    for path in files:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        sources = data.get("sources") or {}
        for r in data.get("rules") or []:
            # Trust boundary: every rule must name a known check and a cited source.
            src = r.get("source") or {}
            if r.get("check") not in CHECKS:
                raise InputError(f"{path}: rule {r.get('id')} has unknown check {r.get('check')!r}")
            if src.get("ref") not in sources or not src.get("locator"):
                raise InputError(f"{path}: rule {r.get('id')} needs source.ref in 'sources' and a locator")
            if r.get("severity") not in ("error", "warn", "info") or not isinstance(r.get("verified"), bool):
                raise InputError(f"{path}: rule {r.get('id')} needs severity error|warn|info and verified true|false")
            rules.append(dict(r, source_title=sources[src["ref"]]["title"], source_url=sources[src["ref"]].get("url", "")))
    return rules


def run(claim, master, rules, as_of):
    findings = []
    for r in rules:
        fn = CHECKS[r["check"]]
        params = r.get("params") or {}
        results = fn(claim, master, params, as_of) if r["check"] == "query_pending" else fn(claim, master, params)
        for ok, detail in results:
            if ok is None:
                status = "skip"
            elif ok:
                status = "pass"
            else:
                status = {"error": "fail", "warn": "warn", "info": "info"}[r["severity"]]
            findings.append({
                "rule": r["id"], "status": status, "verified": r["verified"], "detail": detail,
                "message": r["message"] if status in ("fail", "warn", "info") else "",
                "source": f"{r['source']['ref']} {r['source']['locator']}", "source_url": r["source_url"],
            })
    return findings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("claim")
    ap.add_argument("--master", required=True)
    ap.add_argument("--rules", default=DEFAULT_RULES)
    ap.add_argument("--as-of", help="date for open-query ageing (default: claim as_of, else today)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        with open(a.claim, encoding="utf-8") as f:
            claim = json.load(f)
        with open(a.master, encoding="utf-8") as f:
            master = json.load(f)
        if not isinstance(master.get("packages"), dict):
            raise InputError("package master needs a 'packages' object")
        rules = load_rules(a.rules)
        as_of = ts(a.as_of or claim.get("as_of"), "as_of") or dt.datetime.now()
        findings = run(claim, master, rules, as_of)
    except (OSError, json.JSONDecodeError, InputError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(findings, indent=2))
    else:
        for f in findings:
            tag = "" if f["verified"] else " [UNVERIFIED]"
            line = f"{f['status'].upper():4} {f['rule']:9} {f['detail']}{tag}"
            if f["message"]:
                line += f"\n     -> {f['message']} Source: {f['source']}"
            print(line)
        n = {s: sum(f["status"] == s for f in findings) for s in ("fail", "warn", "info", "skip")}
        print(f"\n{n['fail']} fail, {n['warn']} warn, {n['info']} info, {n['skip']} skipped. "
              "Draft for MEDCO review; not an adjudication. State SHA rules may differ.")
    return 1 if any(f["status"] == "fail" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
