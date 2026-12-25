# Overlap check: existing skill validators and scanners

Rule: do not rebuild what open source already ships. Data checked 2026-12-22 with `gh api` and PyPI.

| Tool | Stars | License | Install | What it covers | Custom rules? |
|---|---|---|---|---|---|
| [agentskills/agentskills `skills-ref`](https://github.com/agentskills/agentskills/tree/main/skills-ref) (reference validator for the spec) | 28,346 (repo) | Apache-2.0 | `pip install skills-ref` (0.1.1) | Frontmatter parse; `name` required, ≤64 chars, lowercase, letters/digits/hyphens, no leading/trailing/double hyphen, matches dir name; `description` required, ≤1024 chars; `compatibility` ≤500; unknown top-level fields rejected | No |
| [anthropics/skills `quick_validate.py`](https://github.com/anthropics/skills/blob/main/skills/skill-creator/scripts/quick_validate.py) (ships with skill-creator) | 210,724 (repo) | Apache-2.0 | copy script | Same spec checks plus no `<`/`>` in description | No |
| [cisco-ai-defense/skill-scanner](https://github.com/cisco-ai-defense/skill-scanner) | 2,878 | Apache-2.0 (LICENSE file; GitHub shows NOASSERTION) | `pip install cisco-ai-skill-scanner` (2.3.4) | Security: prompt injection, Unicode steganography, data exfiltration, sensitive files (`~/.ssh`, `.env`), hardcoded secrets, obfuscation/base64, command injection, `curl \| sh` supply chain, autonomy abuse. Static + YARA + behavioral dataflow + optional LLM | Yes: YAML signature packs, YARA, policy YAML |
| [snyk/agent-scan](https://github.com/snyk/agent-scan) (was Invariant `mcp-scan`) | 3,377 | Apache-2.0 | `uvx snyk-agent-scan` | Security for MCP servers and skills: tool poisoning, prompt injection, toxic flows, malware payloads | No local rules; needs a Snyk API token and sends skill text to Snyk's API |
| [olgasafonova/SkillCheck-Free](https://github.com/olgasafonova/SkillCheck-Free) (local copy: `~/.claude/skills/skill-check`) | 47 | MIT | install as a skill | ~50 quality checks: description WHAT+WHEN, 500-line warning, vague terms, gerund names, workflow-in-description, stale dates. Runs as an LLM prompt, not a CLI; security and other checks are in the paid Pro tier | No |
| `~/.claude/skills/skill-scanner` | n/a (local) | n/a | skill | Security review of skills done by an LLM, using the same categories as Cisco | No |
| `~/.claude/skills/skill-sentinel`, `audit-skills` | n/a (local) | n/a | skill | Skill-library auditing: quality, cost, governance, and scope or permission review. Done by an LLM | No |

GitHub search for `skill linter SKILL.md` and `agent skills validator` turned up only small projects (≤2 stars), such as `zhengqiuyang/skill-ci` (MIT) and a PHP port of the spec validator.

## Decision

**Path taken: thin gap-filler plus delegation.** `skill_lint.py` does not re-implement:

- **Spec checks** (name/description format and limits, name matches dir, allowed fields). When `skills-ref` is importable, `skill_lint.py` calls `skills_ref.validator.validate` and reports its messages as `spec` errors. If it is not installed, the run prints a note and skips spec checks.
- **Security checks** (injection, hidden Unicode, curl|sh, base64 exec, credential paths, secrets, network hosts, disabling safety). Cisco skill-scanner already covers every item on that list and supports custom YAML/YARA packs. Run it beside the linter:
  `skill-scanner scan <skill-dir> --fail-on-severity high`.
  A first draft of security regexes was written and then deleted after this check. Do not add them back.

## Gaps nobody covers (what `skill_lint.py` does)

1. **Healthcare safety rules.** No tool checks these:
   - disclaimer section
   - red-flag/escalation section
   - "does not diagnose/prescribe" scope
   - unguarded dosing
   - PHI handling (HIPAA / DPDP Act)
   - cite-sources instruction
   - US/India jurisdiction
2. **Referenced relative files exist.** Markdown links and `` `scripts/...` `` / `` `references/...` `` paths are checked. Neither `skills-ref` nor `quick_validate.py` looks inside the body.
3. **Deterministic quality heuristics for CI.** These cover the "Use when" trigger, the 500-line body budget and the workflow section. SkillCheck-Free has similar rules but only runs as an LLM prompt, so it cannot gate CI.
4. **0-100 score per skill**, plus JSON output.

Future option: express the healthcare rules as a Cisco skill-scanner policy pack. That is not possible today. Its rules match patterns that are present, and the healthcare rules need "required section is absent" checks.
