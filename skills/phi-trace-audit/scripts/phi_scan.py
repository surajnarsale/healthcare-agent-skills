#!/usr/bin/env python3
"""Offline PHI/PII audit helper. Python 3 stdlib only. Never prints a full identifier.

  python3 phi_scan.py logs FILE [FILE ...] [--json] [--min-confidence low|medium|high]
  python3 phi_scan.py sinks DIR [--json]

`logs`  finds India IDs (Aadhaar with Verhoeff check, ABHA number/address, PAN) and US IDs
        (NPI with Luhn check, MRN/UHID by context, SSN) plus email in text/JSONL logs.
`sinks` maps code lines that send data to LLMs, logs, analytics, error trackers, LLM
        observability and other third-party SDKs, and flags lines that also touch PHI-like names.
This is the no-Presidio fallback. When Presidio is installed, also run presidio_adapter.py.
"""
import argparse
import json
import os
import re
import sys

# ---------- checksums ----------
# Verhoeff tables (dihedral group D5): multiplication, permutation.
_VD = [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 2, 3, 4, 0, 6, 7, 8, 9, 5], [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
       [3, 4, 0, 1, 2, 8, 9, 5, 6, 7], [4, 0, 1, 2, 3, 9, 5, 6, 7, 8], [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
       [6, 5, 9, 8, 7, 1, 0, 4, 3, 2], [7, 6, 5, 9, 8, 2, 1, 0, 4, 3], [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
       [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]]
_VP = [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 5, 7, 6, 2, 8, 3, 0, 9, 4], [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
       [8, 9, 1, 6, 0, 4, 3, 5, 2, 7], [9, 4, 5, 3, 1, 2, 6, 8, 7, 0], [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
       [2, 7, 9, 3, 8, 0, 6, 4, 1, 5], [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]]
_VINV = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]


def verhoeff_valid(num):
    """True if the digit string (check digit last) passes Verhoeff. Aadhaar uses this."""
    if not num.isdigit():
        return False
    c = 0
    for i, d in enumerate(reversed(num)):
        c = _VD[c][_VP[i % 8][int(d)]]
    return c == 0


def verhoeff_check_digit(num):
    """Check digit to append to `num` (used to build synthetic test data)."""
    c = 0
    for i, d in enumerate(reversed(num)):
        c = _VD[c][_VP[(i + 1) % 8][int(d)]]
    return str(_VINV[c])


def luhn_valid(num):
    if not num.isdigit():
        return False
    total = 0
    for i, d in enumerate(reversed(num)):
        n = int(d)
        if i % 2:
            n = n * 2 - 9 if n > 4 else n * 2
        total += n
    return total % 10 == 0


def npi_valid(npi):
    """CMS NPI check: Luhn over '80840' + the 10 digits."""
    return len(npi) == 10 and npi[0] in "12" and luhn_valid("80840" + npi)


_digits = lambda s: re.sub(r"\D", "", s)

# ---------- recognizers ----------
# (entity, regex, value_group, validator, context_regex, needs_context)
# needs_context=True: report only when a context word is within 60 chars before the match.
RECOGNIZERS = [
    ("IN_AADHAAR", re.compile(r"(?<![\d-])[2-9]\d{3}([ -]?)\d{4}\1\d{4}(?![-\s]?\d)"), 0,
     lambda v: verhoeff_valid(_digits(v)), re.compile(r"aadh?aar|\buid\b|uidai|आधार", re.I), False),
    ("IN_ABHA_NUMBER", re.compile(r"(?<![\d-])\d{2}-\d{4}-\d{4}-\d{4}(?![-\d])"), 0,
     None, re.compile(r"abha|health ?id|abdm|ndhm", re.I), False),
    ("IN_ABHA_NUMBER", re.compile(r"(?<!\d)\d{14}(?!\d)"), 0,
     None, re.compile(r"abha|health ?id|abdm|ndhm", re.I), True),
    ("IN_ABHA_ADDRESS", re.compile(r"\b[A-Za-z0-9][A-Za-z0-9._]{2,31}@(?:abdm|sbx|ndhm)\b(?![.\w])"), 0,
     None, re.compile(r"abha|phr|health ?id|abdm", re.I), False),
    ("IN_PAN", re.compile(r"\b[A-Z]{3}[ABCFGHJLPT][A-Z]\d{4}[A-Z]\b"), 0,
     None, re.compile(r"\bpan\b|permanent account|income tax", re.I), False),
    ("US_NPI", re.compile(r"(?<![\d-])[12]\d{9}(?![-\d])"), 0,
     npi_valid, re.compile(r"\bnpi\b|national provider|provider_?id|prescriber", re.I), False),
    ("MRN_OR_UHID", re.compile(
        r"\b(?:mrn|mr_?no|mr ?#|medical[_ ]record[_ ](?:number|no)|uhid|patient[_ ]?id|ip[_ ]?no)\b[\"']?\s*[:=#]?\s*[\"']?"
        r"((?=[A-Za-z0-9-]*\d)[A-Za-z0-9][A-Za-z0-9-]{3,19})", re.I), 1, None, None, False),
    ("US_SSN", re.compile(r"(?<![\d-])(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?![-\d])"), 0,
     None, re.compile(r"ssn|social security", re.I), False),
    ("EMAIL_ADDRESS", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), 0, None, None, False),
]
CONFIDENCE = {"low": 0, "medium": 1, "high": 2}


def mask(value):
    """Keep the last 4 alphanumerics (or the first char of an @-handle); star the rest."""
    if "@" in value:
        user, _, dom = value.partition("@")
        return user[:1] + "*" * max(len(user) - 1, 3) + "@" + dom
    keep, out = 4, []
    for ch in reversed(value):
        if ch.isalnum() and keep > 0:
            out.append(ch)
            keep -= 1
        else:
            out.append("*" if ch.isalnum() else ch)
    return "".join(reversed(out))


def find_identifiers(text):
    """Yield dicts {entity, start, end, masked, confidence, checksum} for one line of text."""
    taken = []
    for entity, rx, group, validator, ctx, needs_ctx in RECOGNIZERS:
        for m in rx.finditer(text):
            start, end = m.span(group)
            if any(s < end and start < e for s, e in taken):
                continue  # an earlier (more specific) recognizer already claimed this span
            value = m.group(group)
            ctx_hit = bool(ctx and ctx.search(text[max(0, start - 60):start]))
            if needs_ctx and not ctx_hit:
                continue
            checksum = None
            if validator:
                if not validator(value):
                    continue
                checksum = entity in ("IN_AADHAAR", "US_NPI")
            conf = "high" if (ctx_hit or entity in ("MRN_OR_UHID", "IN_ABHA_ADDRESS", "EMAIL_ADDRESS")) else \
                "medium" if checksum or entity in ("IN_PAN", "IN_ABHA_NUMBER", "US_SSN") else "low"
            taken.append((start, end))
            yield {"entity": entity, "start": start, "end": end, "masked": mask(value),
                   "confidence": conf, "checksum_verified": checksum}


def redact(text):
    """Replace every identifier in text with its masked form (for snippets in reports)."""
    for f in sorted(find_identifiers(text), key=lambda f: -f["start"]):
        text = text[:f["start"]] + f["masked"] + text[f["end"]:]
    return text


def scan_logs(paths, min_conf="low"):
    findings = []
    for path in paths:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for n, line in enumerate(fh, 1):
                for f in find_identifiers(line):
                    if CONFIDENCE[f["confidence"]] >= CONFIDENCE[min_conf]:
                        findings.append({"file": path, "line": n, **{k: f[k] for k in
                                         ("entity", "masked", "confidence", "checksum_verified")}})
    return findings


# ---------- sinks ----------
SINKS = {
    "llm_call": r"chat\.completions\.create|responses\.create|messages\.create|\bOpenAI\(|\bAnthropic\(|AzureOpenAI|"
                r"\bgenerateText\(|\bstreamText\(|generateObject\(|litellm\.(a?completion)|Chat(OpenAI|Anthropic|VertexAI|Bedrock)\b|"
                r"invoke_model|\.converse\(|GenerativeModel\(|generate_content\(|ollama\.(chat|generate)|\bgroq\b|cohere\.chat",
    "logging": r"console\.(log|info|warn|error|debug)\(|\blogger\.(info|debug|warn|warning|error|exception|critical)\(|"
               r"\blogging\.(info|debug|warning|error|exception)\(|^\s*print\(|\b(winston|pino|bunyan|logrus|zap)\b|"
               r"\blog\.(Print|Info|Debug|Error)|Log\.[dievw]\(|NSLog\(|os_log\(",
    "analytics": r"mixpanel|\.track\(|analytics\.(track|identify|page)\(|amplitude|posthog\.(capture|identify)|\bgtag\(|"
                 r"dataLayer\.push|\bfbq\(|ttq\.track|\bclarity\(|hotjar|heap\.(track|identify)|rudderanalytics|segment\.(track|identify|io)",
    "error_tracker": r"Sentry\.(init|captureException|captureMessage|setUser|setContext|setExtra)|sentry_sdk|"
                     r"send_?[dD]efault_?[pP]ii|Bugsnag|Rollbar|dd-trace|ddtrace|datadog|newrelic|LogRocket|FullStory|honeybadger",
    "llm_observability": r"langfuse|langsmith|LANGCHAIN_TRACING|helicone|traceloop|opentelemetry|\barize\b|phoenix\.|weave\.init|"
                         r"wandb\.log|promptlayer",
    "third_party_sdk": r"\btwilio\b|sendgrid|mailgun|intercom|zendesk|freshdesk|hubspot|salesforce|firebase|supabase|"
                       r"put_object|putObject|webhook",
}
SINK_RX = {k: re.compile(v, re.I if k != "logging" else re.M) for k, v in SINKS.items()}
PHI_HINT = re.compile(r"patient|\bmrn\b|uhid|\bdob\b|birth|diagnos|symptom|prescri|medication|allerg|lab_?result|"
                      r"clinical|\bnote\b|notes\b|transcript|aadh?aar|abha|\bssn\b|insurance|member_?id|\bphone\b|\bemail\b|"
                      r"full_?name|address|health|record|\bbody\b|req\.body|request\.(json|data|form)|messages?\b|prompt", re.I)
CODE_EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".java", ".kt", ".rb", ".php", ".cs",
            ".swift", ".m", ".dart", ".rs", ".scala", ".yaml", ".yml", ".toml", ".env.example", ".html", ".vue", ".svelte"}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next", "vendor", "coverage"}


def scan_sinks(root):
    hits = []
    for dirpath, dirnames, files in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in sorted(files):
            if os.path.splitext(name)[1] not in CODE_EXT:
                continue
            path = os.path.join(dirpath, name)
            if os.path.islink(path):  # audited repos are untrusted: don't follow links out of root
                continue
            with open(path, encoding="utf-8", errors="replace") as fh:
                for n, line in enumerate(fh, 1):
                    for cat, rx in SINK_RX.items():
                        if rx.search(line):
                            hits.append({"file": os.path.relpath(path, root), "line": n, "category": cat,
                                         "phi_hint": bool(PHI_HINT.search(line)),
                                         "snippet": redact(line.strip())[:160]})
    return hits


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    lg = sub.add_parser("logs", help="find identifiers in log/trace files")
    lg.add_argument("files", nargs="+")
    lg.add_argument("--min-confidence", choices=list(CONFIDENCE), default="low")
    sk = sub.add_parser("sinks", help="map data sinks in a code directory")
    sk.add_argument("root")
    for p in (lg, sk):
        p.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.cmd == "logs":
        missing = [f for f in args.files if not os.path.isfile(f)]
        if missing:
            ap.error(f"not a file: {', '.join(missing)}")
        rows = scan_logs(args.files, args.min_confidence)
        cols = ("file", "line", "entity", "masked", "confidence", "checksum_verified")
    else:
        if not os.path.isdir(args.root):
            ap.error(f"not a directory: {args.root}")
        rows = scan_sinks(args.root)
        cols = ("file", "line", "category", "phi_hint", "snippet")
    if args.json:
        json.dump(rows, sys.stdout, indent=1)
        print()
    else:
        print("| " + " | ".join(cols) + " |\n|" + "---|" * len(cols))
        for r in rows:
            print("| " + " | ".join(str(r[c]).replace("|", "\\|") for c in cols) + " |")
        print(f"\n{len(rows)} {'identifier(s)' if args.cmd == 'logs' else 'sink line(s)'} found.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
