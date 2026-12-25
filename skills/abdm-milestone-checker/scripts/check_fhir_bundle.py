#!/usr/bin/env python3
"""Sanity-check an ABDM FHIR document bundle for required NRCeS India IG elements.

Usage: python3 check_fhir_bundle.py bundle.json [--json]
Exit 0 = no failures, 1 = at least one failure, 2 = unreadable input.

Pre-screen only. The HL7 FHIR validator with package ndhm.in decides conformance
(see references/fhir-validation.md). Python 3 stdlib only; never sends data anywhere.
"""
import json
import re
import sys

CANON = "https://nrces.in/ndhm/fhir/r4/StructureDefinition/"
SNOMED = "http://snomed.info/sct"
# Fixed Composition.type codes read from NRCeS IG 6.5.0 profile pages.
TYPE_CODES = {
    "OPConsultRecord": "371530004",
    "DischargeSummaryRecord": "373942005",
    "PrescriptionRecord": "440545006",
    "ImmunizationRecord": "41000179103",
    "HealthDocumentRecord": "419891008",
    "DiagnosticReportRecord": None,  # system fixed, code not fixed
}
# Composition.encounter 1..1 confirmed by the HL7 validator for OPConsultRecord only; others not checked.
REQUIRES_ENCOUNTER = {"OPConsultRecord"}
# 12 digits, optionally grouped 4-4-4; first digit 2-9 per UIDAI format.
AADHAAR_RE = re.compile(r"^[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}$")


def _strings(node, path="$"):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from _strings(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _strings(v, f"{path}[{i}]")
    elif isinstance(node, str):
        yield path, node


def check(bundle):
    """Return a list of {id, status: pass|fail|warn, message}."""
    out = []

    def add(cid, ok, msg, warn=False):
        out.append({"id": cid, "status": "pass" if ok else ("warn" if warn else "fail"), "message": msg})

    if not isinstance(bundle, dict) or bundle.get("resourceType") != "Bundle":
        add("bundle.resourceType", False, f"resourceType is {bundle.get('resourceType') if isinstance(bundle, dict) else type(bundle).__name__!r}, expected 'Bundle'")
        return out
    add("bundle.resourceType", True, "Bundle")
    add("bundle.type", bundle.get("type") == "document", f"type={bundle.get('type')!r}, expected 'document'")
    ident = bundle.get("identifier") or {}
    add("bundle.identifier", bool(ident.get("system") and ident.get("value")), "identifier.system and identifier.value required")
    add("bundle.timestamp", bool(bundle.get("timestamp")), "timestamp required")
    meta = bundle.get("meta") or {}
    add("bundle.meta", bool(meta.get("versionId")), "meta.versionId required by DocumentBundle")
    add("bundle.meta.profile", CANON + "DocumentBundle" in (meta.get("profile") or []),
        f"meta.profile should list {CANON}DocumentBundle", warn=True)

    entries = bundle.get("entry") or []
    resources = [e.get("resource") or {} for e in entries]
    first = resources[0].get("resourceType") if resources else None
    add("entry.first-composition", first == "Composition", f"first entry is {first!r}, expected 'Composition'")
    urls = [e.get("fullUrl") for e in entries]
    missing = [i for i, u in enumerate(urls) if not u]
    hist = [u for u in urls if u and "/_history/" in u]
    add("entry.fullUrl", not missing and not hist,
        f"entries without fullUrl: {missing}; version-specific fullUrls: {hist}" if missing or hist else "all entries have fullUrl")
    dupes = sorted({u for u in urls if u and urls.count(u) > 1})
    add("entry.unique", not dupes, f"duplicate fullUrl: {dupes}" if dupes else "fullUrls unique")

    # A reference resolves if it equals a fullUrl or Type/id of an entry.
    known = {u for u in urls if u}
    known |= {f"{r.get('resourceType')}/{r.get('id')}" for r in resources if r.get("id")}

    if first == "Composition":
        comp = resources[0]
        need = [k for k in ("status", "type", "subject", "date", "author", "title") if not comp.get(k)]
        add("composition.required", not need, f"Composition missing: {need}" if need else "status, type, subject, date, author, title present")
        codings = (comp.get("type") or {}).get("coding") or []
        sn = [c for c in codings if c.get("system") == SNOMED]
        profiles = [p[len(CANON):] for p in (comp.get("meta") or {}).get("profile", []) if p.startswith(CANON)]
        prof = next((p for p in profiles if p in TYPE_CODES), None)
        expected = TYPE_CODES.get(prof)
        if not sn:
            add("composition.type", False, f"Composition.type.coding needs system {SNOMED}")
        elif expected and not any(c.get("code") == expected for c in sn):
            add("composition.type", False, f"{prof} requires code {expected}, got {[c.get('code') for c in sn]}")
        else:
            add("composition.type", True, f"SNOMED type {[c.get('code') for c in sn]}" + (f" matches {prof}" if expected else ""))
        if prof in REQUIRES_ENCOUNTER:
            add("composition.encounter", bool(comp.get("encounter")), f"{prof} requires Composition.encounter")
        refs = [comp.get("subject"), comp.get("encounter"), comp.get("custodian")] + list(comp.get("author") or [])
        for sec in comp.get("section") or []:
            refs += sec.get("entry") or []
        bad = [r.get("reference") for r in refs if isinstance(r, dict) and r.get("reference") and r.get("reference") not in known]
        add("references.resolve", not bad, f"unresolved references: {bad}" if bad else "Composition references resolve inside the bundle")

    patients = [r for r in resources if r.get("resourceType") == "Patient"]
    if not patients:
        add("patient.identifier", False, "no Patient resource in bundle")
    for i, p in enumerate(patients):
        ids = p.get("identifier") or []
        ok = bool(ids) and all(
            idf.get("value") and all(c.get(k) for c in ((idf.get("type") or {}).get("coding") or [{}]) for k in ("system", "code", "display"))
            for idf in ids)
        add("patient.identifier", ok, f"Patient[{i}] identifier needs type.coding system/code/display and value")
        add("patient.name", any(n.get("text") for n in p.get("name") or []), f"Patient[{i}] needs name.text")

    # NRCeS Practitioner and Organization profiles make identifier 1..* (HL7 validator, IG 6.5.0).
    for rt in ("Practitioner", "Organization"):
        for i, r in enumerate(x for x in resources if x.get("resourceType") == rt):
            ok = any(idf.get("system") and idf.get("value") for idf in r.get("identifier") or [])
            add(f"{rt.lower()}.identifier", ok, f"{rt}[{i}] needs identifier with system and value")

    leaks = [path for path, s in _strings(bundle) if AADHAAR_RE.match(s.strip())]
    add("privacy.aadhaar", not leaks, f"Aadhaar-like value at {leaks} - remove it and treat as a red flag" if leaks else "no Aadhaar-like values")
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    as_json = "--json" in argv
    paths = [a for a in argv if a != "--json"]
    if len(paths) != 1:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    try:
        with open(paths[0], encoding="utf-8") as f:
            bundle = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"cannot read {paths[0]}: {e}", file=sys.stderr)
        return 2
    results = check(bundle)
    if as_json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            print(f"{r['status'].upper():5} {r['id']:26} {r['message']}")
        fails = sum(r["status"] == "fail" for r in results)
        print(f"\n{fails} fail(s). Pre-screen only: run the HL7 validator with -ig ndhm.in for conformance.")
    return 1 if any(r["status"] == "fail" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
