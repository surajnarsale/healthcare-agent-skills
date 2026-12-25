#!/usr/bin/env python3
"""Deterministic helpers for denial-appeal-pack. Stdlib only, runs locally, sends nothing anywhere.

  triage  DENIALS.csv [--today YYYY-MM-DD]   code -> action/strategy, due date, queue order
  summary TRACKER.csv                        outcome counts, overturn rate, recovered amount

Data comes from ../references/*.md tables (single source of truth).
DENIALS.csv columns: claim_id,payer,payer_type,level,notice_date,receipt_date,carc,rarc,denied_amount
  carc/rarc may hold several codes separated by ';'. Group prefix (CO-, PR-, OA-, PI-) is optional.
"""
import argparse
import csv
import datetime as dt
import os
import re
import sys

REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references")
URGENT_DAYS = 14
DECIDED = {"overturned", "partial", "upheld"}


def md_tables(path):
    """Return every pipe table in a markdown file as a list of dicts (header row = keys)."""
    tables, rows = [], []
    for line in open(path, encoding="utf-8").read().splitlines() + [""]:
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not all(set(c) <= set("-: ") for c in cells):  # skip the |---| separator
                rows.append(cells)
        elif rows:
            tables.append([dict(zip(rows[0], r)) for r in rows[1:]])
            rows = []
    return tables


def load_codes():
    carc, rarc = md_tables(os.path.join(REF, "carc-rarc-strategy.md"))
    return {r["code"]: r for r in carc}, {r["code"]: r for r in rarc}


def load_windows():
    (rows,) = md_tables(os.path.join(REF, "appeal-deadlines.md"))
    return {(r["payer_type"], r["level"]): r for r in rows}


def split_codes(s):
    """'CO-50; N115' -> ['50', 'N115']; strips group codes."""
    codes = (re.sub(r"^(CO|PR|OA|PI|CR)-?", "", c.upper()) for c in re.split(r"[;,\s]+", s or ""))
    return [c for c in codes if c]  # "PR 1" splits into "PR" + "1"; drop the bare group token


def due_date(row, windows):
    """Return (due_date or None, source text). None means unknown: a human must supply the window."""
    w = windows.get((row["payer_type"], row["level"]))
    if not w or w["days"] == "UNKNOWN":
        return None, (w or {}).get("source", "no rule for payer_type/level: ask the user")
    if row.get("receipt_date"):
        start = dt.date.fromisoformat(row["receipt_date"])
    else:
        start = dt.date.fromisoformat(row["notice_date"])
        if w["clock_start"] == "receipt" and w["presumed_receipt_days"]:
            start += dt.timedelta(days=int(w["presumed_receipt_days"]))
    return start + dt.timedelta(days=int(w["days"])), w["source"]


def triage(rows, today, codes=None, windows=None):
    carc_map, rarc_map = codes or load_codes()
    windows = windows or load_windows()
    out = []
    for r in rows:
        due, src = due_date(r, windows)
        actions, strategy = [], []
        for c in split_codes(r.get("carc")):
            m = carc_map.get(c)
            actions.append(m["action"] if m else "UNKNOWN")
            strategy.append(f"CARC {c}: " + (m["strategy"] if m else "not in map - look up on x12.org"))
        for c in split_codes(r.get("rarc")):
            m = rarc_map.get(c)
            if m and m["action"] in ("correct-resubmit", "appeal"):
                actions.append(m["action"])
            strategy.append(f"RARC {c}: " + (m["strategy"] if m else "not in map - look up on x12.org"))
        # MA130 = no appeal rights; correct-resubmit beats appeal when both appear.
        action = next((a for a in ("UNKNOWN", "correct-resubmit", "bill-other-payer", "verify", "appeal",
                                   "not-appealable") if a in actions), "UNKNOWN")
        days_left = (due - today).days if due else None
        flag = ("UNKNOWN-DEADLINE" if due is None else "EXPIRED" if days_left < 0
                else "URGENT" if days_left <= URGENT_DAYS else "")
        out.append({"claim_id": r["claim_id"], "action": action, "due": due.isoformat() if due else "UNKNOWN",
                    "days_left": "" if days_left is None else days_left, "flag": flag,
                    "denied_amount": float(r.get("denied_amount") or 0), "deadline_source": src,
                    "strategy": " | ".join(strategy)})
    # Queue order: unknown deadlines first (need a human), then soonest due, then highest amount.
    out.sort(key=lambda x: (x["due"] != "UNKNOWN", x["due"], -x["denied_amount"]))
    return out


def summary(rows):
    by_status, by_carc = {}, {}
    denied = recovered = 0.0
    for r in rows:
        s = (r.get("status") or "pending").strip().lower()
        by_status[s] = by_status.get(s, 0) + 1
        denied += float(r.get("denied_amount") or 0)
        recovered += float(r.get("recovered_amount") or 0)
        c = ";".join(split_codes(r.get("carc"))) or "?"
        won, total = by_carc.get(c, (0, 0))
        if s in DECIDED:
            by_carc[c] = (won + (s in ("overturned", "partial")), total + 1)
    decided = sum(by_status.get(s, 0) for s in DECIDED)
    wins = by_status.get("overturned", 0) + by_status.get("partial", 0)
    return {"claims": len(rows), "by_status": by_status, "decided": decided,
            "overturn_rate": round(wins / decided, 3) if decided else None,
            "denied_total": round(denied, 2), "recovered_total": round(recovered, 2),
            "by_carc_won_of_decided": {k: f"{w}/{t}" for k, (w, t) in sorted(by_carc.items())}}


def md_row(cells):
    return "| " + " | ".join(str(c).replace("|", "/") for c in cells) + " |"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("triage")
    t.add_argument("csv")
    t.add_argument("--today", default=dt.date.today().isoformat())
    s = sub.add_parser("summary")
    s.add_argument("csv")
    a = ap.parse_args(argv)
    rows = list(csv.DictReader(open(a.csv, newline="", encoding="utf-8")))
    if a.cmd == "triage":
        res = triage(rows, dt.date.fromisoformat(a.today))
        cols = ["claim_id", "flag", "due", "days_left", "action", "denied_amount", "deadline_source", "strategy"]
        print(md_row(cols))
        print(md_row(["---"] * len(cols)))
        for r in res:
            print(md_row([r[c] for c in cols]))
    else:
        for k, v in summary(rows).items():
            print(f"{k}: {v}")


if __name__ == "__main__":
    sys.exit(main())
