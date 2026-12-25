# skill-lint

A small, stdlib-only Python 3 linter for [Agent Skills](https://agentskills.io/specification) (`SKILL.md`). It only covers checks that existing open-source tools leave out: healthcare safety rules, broken file references, and deterministic quality heuristics. For spec and security checks it hands off to existing tools. [OVERLAP.md](OVERLAP.md) explains why.

## Usage

```bash
python skill_lint.py path/to/skill            # one skill dir (or a SKILL.md path)
python skill_lint.py ~/.claude/skills         # every SKILL.md under a root (follows symlinks)
python skill_lint.py ~/.claude/skills --json  # machine-readable output
```

Exit codes: `0` means no errors (warnings allowed), `1` means at least one skill has an error, `2` means bad usage or no `SKILL.md` was found.

Recommended full run:

```bash
pip install skills-ref cisco-ai-skill-scanner   # optional, see below
python skill_lint.py my-skill/                  # quality + healthcare + spec (via skills-ref)
skill-scanner scan my-skill/ --fail-on-severity high   # security
```

- **Spec checks:** if [`skills-ref`](https://github.com/agentskills/agentskills/tree/main/skills-ref) is installed, its validator runs automatically. It checks name format, ≤64 chars and match with the dir name; description ≤1024 chars; and allowed fields. Results are reported as `spec` errors. Without it, the linter prints a note and skips these checks.
- **Security:** not in scope. Use [Cisco skill-scanner](https://github.com/cisco-ai-defense/skill-scanner) or [Snyk agent-scan](https://github.com/snyk/agent-scan).

## Checks

| Code | Severity | Rule |
|---|---|---|
| `frontmatter` | error | YAML frontmatter `--- ... ---` missing or unterminated |
| `spec` | error | Any message from the `skills-ref` validator (if installed) |
| `desc-missing` | error | No `description` |
| `desc-trigger` | warn | Description has no "Use when ..." trigger clause. Skipped for `disable-model-invocation: true` skills |
| `body-length` | warn | Body over 500 lines: move detail to `references/` |
| `ref-missing` | error / warn | A markdown link to a relative file does not exist (error). A backticked `scripts/`, `references/` or `assets/` path does not exist (warn) |
| `no-workflow` | warn | No workflow/steps/process heading and no numbered list of 3+ steps |
| `health-disclaimer` | error | Health skill without a Safety/Disclaimer heading |
| `health-redflag` | error | Health skill without a Red flags/Escalation/Emergency heading |
| `health-dosing` | error | Gives doses (`mg`, `g/day`, `IU`...) with no "consult a clinician/pharmacist" guard |
| `health-scope` | warn | No "does not diagnose / prescribe / replace a clinician" statement |
| `health-phi` | warn | No PHI/privacy guidance (PHI, HIPAA, India DPDP Act, privacy, de-identify) |
| `health-sources` | warn | No instruction to cite sources or guidelines |
| `health-jurisdiction` | warn | No jurisdiction note (United States/US, India, FDA, CDSCO, ICMR, "jurisdiction") |

A skill counts as **health** if any of these hold:

- `domain:` (at top level or under `metadata`) is `health`, `medical`, `clinical`, `healthcare` or `medicine`;
- `tags`, `keywords`, `category`, `name` or `description` use clinical terms (medical, patient, medication, dosage, nutrition, "mental health", "health data", 健康/医疗, ...). Bare "health" and "diagnose" are ignored because they match "health check" and debugging skills;
- the body uses 3 or more distinct clinical terms (patient, medication, dosage, clinician, disease, prescription, ...).

Health skills are marked `[health]` in the output.

**Score:** 100, minus 25 per error and 10 per warning, with a floor of 0.

## Tests

```bash
python -m unittest test_skill_lint.py
```

The tests build fixture skills in a temp dir: a good generic skill, a good health skill, a bad health skill, missing references, a user-only skill, an over-budget body, the CLI/JSON output, and spec-validator delegation (mocked).

## Limits

- The frontmatter parser is a small YAML subset: scalars, one level of nested maps, lists and folded strings. When `skills-ref` is installed it does the strict YAML parse.
- Section detection uses headings and keywords. A skill can pass by having the right headings while the content under them is weak. Treat the result as a floor, not a review.
