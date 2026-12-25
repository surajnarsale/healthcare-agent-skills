# healthcare-agent-skills

Open-source agent skills (Agent Skills `SKILL.md` format) for US and India healthcare operations and for healthcare AI security.
Each skill builds on existing open source where it exists and links upstream. It does not rebuild it.

> These skills are not medical, legal or compliance advice. Every output needs review by a qualified person before use.
> All examples use synthetic data. Do not put real patient data into a tool without a BAA (US) or a lawful basis under the DPDP Act 2023 (India).

## Skills

| Skill | Market | What it does | Builds on |
|-------|--------|--------------|-----------|
| [`denial-appeal-pack`](skills/denial-appeal-pack) | US | Turns a denied claim into a cited appeal pack: CARC/RARC strategy, deadlines, letter, outcome tracker | Microsoft denials skill (MIT), CMS Coverage connector |
| [`scribe-note-verifier`](skills/scribe-note-verifier) | US | Checks an AI scribe's draft note against the transcript for hallucinations, omissions, flipped negations | none |
| [`phi-trace-audit`](skills/phi-trace-audit) | US + IN | Offline audit of code and logs for PHI/PII reaching LLM prompts, logs and SDKs (Aadhaar, ABHA, PAN, MRN, NPI) | Microsoft Presidio (MIT) |
| [`clinical-injection-pack`](skills/clinical-injection-pack) | Global | 30 synthetic clinical prompt-injection and jailbreak tests for an authorized chatbot | promptfoo (MIT) |
| [`abdm-milestone-checker`](skills/abdm-milestone-checker) | IN | Readiness self-check for ABDM M1/M2/M3, including FHIR bundle checks against the NRCeS IG | HL7 FHIR validator |
| [`pmjay-claim-precheck`](skills/pmjay-claim-precheck) | IN | Pre-submission check of a PM-JAY claim packet against 22 cited rules | none |

Each skill folder has `SKILL.md`, `references/`, `scripts/` (Python stdlib, with tests), `evals/`, synthetic `examples/` and a `case-study.md`.

## Install

Copy a skill folder into your agent's skills directory, for example `~/.claude/skills/<name>/`.

## Checks

```bash
python3 tools/skill-lint/skill_lint.py skills                              # structure + healthcare safety rules
uvx --from cisco-ai-skill-scanner skill-scanner scan-all skills             # security (Cisco, Apache-2.0)
cd skills/<name>/scripts && python3 -m unittest discover -p 'test*.py'      # script tests
```

`skill-scanner` reports expected findings on intentional test fixtures. These are a fake Sentry DSN in the `phi-trace-audit` sample app, "You are now ..." attack strings and fake hosts in `clinical-injection-pack`, and a promptfoo Nunjucks template saved as `.txt`.

`tools/skill-lint` only adds what other tools do not cover. See [`OVERLAP.md`](tools/skill-lint/OVERLAP.md).

## License

MIT. See [LICENSE](LICENSE).
