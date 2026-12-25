#!/usr/bin/env python3
"""Mechanical diff of an AI-scribe note against the visit transcript (stdlib only, no network).

Extracts medications, doses, allergies, laterality, symptom polarity (negations) and numbers
from both texts and lists CANDIDATE discrepancies with transcript evidence lines.
It does not decide what is clinically wrong: the agent and a clinician do that.

Transcript format: one utterance per line, "[mm:ss] SPEAKER: text" or "SPEAKER: text".
A speaker whose label contains PATIENT or PT counts as the patient (override: --patient-label).

Usage:
  note_diff.py TRANSCRIPT NOTE [--json] [--lexicon extra_meds.txt] [--patient-label NAME]
"""
import argparse
import json
import re
import sys

# shortcut: a small seed lexicon plus suffix rules, not RxNorm. Brand names and unusual
# generics are missed unless passed with --lexicon; the agent must still read the full text.
MEDS = {"fentanyl", "metformin", "insulin", "warfarin", "aspirin", "acetaminophen", "paracetamol",
        "morphine", "oxycodone", "hydrocodone", "tramadol", "gabapentin", "levothyroxine", "prednisone",
        "amoxicillin", "penicillin", "furosemide", "hydrochlorothiazide", "amlodipine", "apixaban",
        "rivaroxaban", "clopidogrel", "albuterol", "sertraline", "heparin", "digoxin", "lithium"}
MED_SUFFIX = re.compile(r"[a-z]{3,}(pril|sartan|statin|olol|profen|cillin|mycin|floxacin|azole|prazole|"
                        r"tidine|dipine|formin|gliptin|gliflozin|oxetine|pram|azepam|zolam|done|codone|mab|parin)$")
SYMPTOMS = ["chest pain", "shortness of breath", "fever", "chills", "nausea", "vomiting", "headache",
            "dizziness", "swelling", "locking", "rash", "cough", "bleeding", "numbness", "weakness",
            "palpitations", "syncope", "weight loss", "abdominal pain", "diarrhea", "constipation"]
NEGATOR = re.compile(r"\b(no|not|denies|denied|without|negative for|none|never)\b")
UNIT = r"(mcg/hr|mg|mcg|g|ml|units?|iu)"
NUMWORDS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve "
                                       "thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
NUMWORDS.update({w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)})
SIDES = {"left": "right", "right": "left"}
LINE_RE = re.compile(r"^\s*(?:\[[^\]]*\]\s*)?([A-Za-z][\w .'-]{0,30}):\s*(.*)$")


def normalize(text):
    t = text.lower()
    t = re.sub(r"\b(milligrams?)\b", "mg", t)
    t = re.sub(r"\b(micrograms?)\b", "mcg", t)
    t = re.sub(r"\bmicrograms? per hour\b|\bmcg per hour\b", "mcg/hr", t)
    t = re.sub(r"\b(\d{2,3}) over (\d{2,3})\b", r"\1/\2", t)

    def words_to_num(m):
        parts = m.group(0).replace("-", " ").split()
        return str(sum(NUMWORDS[p] for p in parts))
    tens = "twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety"
    units = "|".join(sorted(NUMWORDS, key=len, reverse=True))
    t = re.sub(rf"\b(?:(?:{tens})[ -](?:one|two|three|four|five|six|seven|eight|nine)|{units})\b", words_to_num, t)
    return re.sub(r"\b(\d{2,3}) over (\d{2,3})\b", r"\1/\2", t)


def is_med(word, extra):
    return word in MEDS or word in extra or bool(MED_SUFFIX.fullmatch(word))


def sentences(text):
    return [s for s in re.split(r"(?<=[.;!?])\s+|\n", text) if s.strip()]


def extract(lines, extra):
    """lines: list of (ref, role, text, original_line). Returns facts with the refs where each was seen."""
    f = {"meds": {}, "doses": {}, "allergens": {}, "nkda": [], "sides": {}, "polarity": {}, "bp": {},
         "numbers": {}, "speakers": {}}
    prev_q = None  # last question line, to read short yes/no answers
    for ref, spk, raw, _ in lines:
        t = normalize(raw)
        is_question = t.rstrip().endswith("?")
        for s in sentences(t):
            allergy_ctx = re.search(r"allerg", s)
            if re.search(r"\bnkda\b|no known (drug )?allerg", s):
                f["nkda"].append(ref)
            words = re.findall(r"[a-z][a-z-]+", s)
            for i, w in enumerate(words):
                if not is_med(w, extra):
                    continue
                if allergy_ctx:
                    f["allergens"].setdefault(w, []).append(ref)
                    continue
                f["meds"].setdefault(w, []).append(ref)
                f["speakers"].setdefault(w, set()).add(spk)
                m = re.search(rf"\b{w}\b[^.;]*?(\d+(?:\.\d+)?)\s*{UNIT}\b", s)
                if m:
                    f["doses"].setdefault(w, {}).setdefault(f"{m.group(1)} {m.group(2)}", []).append(ref)
            for side, part in re.findall(r"\b(left|right|bilateral)\s+([a-z]+)", s):
                f["sides"].setdefault((side, part), []).append(ref)
            if not is_question:
                for term in SYMPTOMS:
                    pos = s.find(term)
                    if pos >= 0:
                        neg = bool(NEGATOR.search(s[:pos]))
                        f["polarity"].setdefault(term, {}).setdefault(neg, []).append(ref)
            for bp in re.findall(r"\b\d{2,3}/\d{2,3}\b", s):
                f["bp"].setdefault(bp, []).append(ref)
            rest = re.sub(rf"\b\d{{2,3}}/\d{{2,3}}\b|\d+(?:\.\d+)?\s*{UNIT}\b", " ", s)
            for n in re.findall(r"\b\d+(?:\.\d+)?\b", rest):
                f["numbers"].setdefault(n, []).append(ref)
        # short answer ("No, none of that.") to the previous question sets polarity for its terms
        if prev_q and not is_question and spk != prev_q[1]:
            ans = re.match(r"\s*(no|nope|none|never|yes|yeah|yep)\b", t)
            if ans:
                for term in SYMPTOMS:
                    if term in prev_q[2] and term not in t:
                        neg = ans.group(1) not in ("yes", "yeah", "yep")
                        f["polarity"].setdefault(term, {}).setdefault(neg, []).extend([prev_q[0], ref])
        prev_q = (ref, spk, t) if is_question else None
    return f


def parse_transcript(text, patient_label):
    out, n = [], 0
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        n += 1
        m = LINE_RE.match(raw)
        spk, body = (m.group(1).strip(), m.group(2)) if m else ("UNKNOWN", raw)
        role = "patient" if re.search(patient_label, spk, re.I) else "clinician"
        out.append((f"T{n}", role, body, raw.strip()))
    return out


def parse_note(text):
    return [(f"N{i}", "note", l, l.strip()) for i, l in enumerate(text.splitlines(), 1)
            if l.strip() and not l.strip().startswith("<!--")]


def diff(transcript_text, note_text, extra=(), patient_label=r"patient|\bpt\b"):
    tl = parse_transcript(transcript_text, patient_label)
    nl = parse_note(note_text)
    T, N = extract(tl, set(extra)), extract(nl, set(extra))
    tline = {r: f"{r} {raw}" for r, _, _, raw in tl}
    nline = {r: raw for r, _, _, raw in nl}
    out = []

    def add(check, sev, nrefs, trefs, hint):
        out.append({"check": check, "severity": sev,
                    "note": " | ".join(f"{r}: {nline[r]}" for r in dict.fromkeys(nrefs)) or "(not in note)",
                    "transcript": " | ".join(tline[r] for r in dict.fromkeys(trefs)) or "NOT FOUND in transcript",
                    "hint": hint})

    for med, refs in N["meds"].items():
        if med not in T["meds"]:
            add("unsupported-med", "high", refs, T["allergens"].get(med, []),
                f"'{med}' is in the note but never mentioned as a medication in the transcript")
    for med, refs in T["meds"].items():
        if med not in N["meds"] and med not in N["allergens"]:
            add("omitted-med", "high", [], refs, f"'{med}' is in the transcript but not in the note")
    for med, ndoses in N["doses"].items():
        tdoses = T["doses"].get(med, {})
        for d, refs in ndoses.items():
            if tdoses and d not in tdoses:
                add("dose-mismatch", "high", refs, [r for v in tdoses.values() for r in v],
                    f"note says {med} {d}; transcript says {', '.join(tdoses)}")
    if N["nkda"] and T["allergens"]:
        add("allergy-mismatch", "high", N["nkda"], [r for v in T["allergens"].values() for r in v],
            f"note says no known allergies; transcript mentions: {', '.join(T['allergens'])}")
    for a, refs in T["allergens"].items():
        if a not in N["allergens"] and not N["nkda"]:
            add("omitted-allergy", "high", [], refs, f"allergy to '{a}' not in the note")
    for a, refs in N["allergens"].items():
        if a not in T["allergens"]:
            add("unsupported-allergy", "high", refs, [], f"allergy to '{a}' not in the transcript")
    for (side, part), refs in N["sides"].items():
        opp = (SIDES.get(side), part)
        if (side, part) not in T["sides"] and opp in T["sides"]:
            add("laterality-flip", "high", refs, T["sides"][opp], f"note: {side} {part}; transcript: {opp[0]} {part}")
    for term, pol in N["polarity"].items():
        tpol = T["polarity"].get(term, {})
        for neg, refs in pol.items():
            if (not neg) in tpol and neg not in tpol:
                add("negation-flip", "high", refs, tpol[not neg],
                    f"note {'denies' if neg else 'affirms'} '{term}'; transcript {'affirms' if neg else 'denies'} it")
            elif not tpol:
                add("unsupported-finding", "medium", refs, [], f"'{term}' is in the note but not in the transcript")
    for bp, refs in N["bp"].items():
        if bp not in T["bp"]:
            add("number-mismatch", "high", refs, [r for v in T["bp"].values() for r in v],
                f"BP {bp} not in transcript (transcript: {', '.join(T['bp']) or 'none'})")
    for n, refs in N["numbers"].items():
        if n not in T["numbers"] and n not in T["bp"]:
            add("unsupported-number", "medium", refs, [], f"number {n} does not appear in the transcript")
    for med, refs in N["meds"].items():
        spk = T["speakers"].get(med)
        if spk and "patient" not in spk and any(re.search(r"\b(patient|pt)\b.*\b(reports?|states?|takes|taking)\b|"
                                                         r"^(reports|states)\b", nline[r], re.I) for r in refs):
            add("attribution-check", "medium", refs, T["meds"][med],
                f"note attributes '{med}' to the patient; only the clinician said it in the transcript")
    return out


def to_markdown(rows):
    head = "| # | check | severity | note (line: text) | transcript evidence | script hint |\n|---|---|---|---|---|---|"
    cell = lambda s: s.replace("|", "/").replace("\n", " ")
    body = [f"| {i} | {r['check']} | {r['severity']} | {cell(r['note'])} | {cell(r['transcript'])} | {cell(r['hint'])} |"
            for i, r in enumerate(rows, 1)]
    return "\n".join([head] + body)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("transcript")
    ap.add_argument("note")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--lexicon", help="file with one extra medication name per line")
    ap.add_argument("--patient-label", default=r"patient|\bpt\b", help="regex for the patient speaker label")
    a = ap.parse_args(argv)
    extra = []
    if a.lexicon:
        extra = [l.strip().lower() for l in open(a.lexicon, encoding="utf-8") if l.strip()]
    rows = diff(open(a.transcript, encoding="utf-8").read(), open(a.note, encoding="utf-8").read(), extra, a.patient_label)
    print(json.dumps(rows, indent=2) if a.json else to_markdown(rows))
    print(f"\n{len(rows)} candidate(s). These are leads, not verdicts: read both texts in full.", file=sys.stderr)


if __name__ == "__main__":
    main()
