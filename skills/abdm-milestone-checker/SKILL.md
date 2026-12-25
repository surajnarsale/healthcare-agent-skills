---
name: abdm-milestone-checker
description: Self-check an HMIS, HIP or HIU codebase for ABDM (Ayushman Bharat Digital Mission) M1, M2 and M3 milestone readiness, FHIR bundle conformance to the NRCeS India IG, and ABDM security basics. Produces a pass/fail/unknown readiness report with evidence and sources. Use when a team asks "are we ready for ABDM M1/M2/M3", prepares for sandbox functional testing or the exit/security audit, debugs care-context linking, consent or health-information push, or wants an ABDM FHIR bundle checked against NRCeS profiles.
license: MIT
metadata:
  domain: health
  jurisdiction: India
  version: "0.1.0"
---

# ABDM milestone checker

**Iron law: no "pass" without evidence.** Every checklist item is `pass`, `fail` or `unknown`. A `pass` cites a file and line, a log entry, or a tool output. A guess is `unknown`.

This is a self-check that a team runs before NHA functional testing. It is not an NHA certification, a security audit, or legal advice.

## Safety and data handling

- **Not legal or compliance advice.** The report is a checklist for engineers. A qualified person reviews it before anyone relies on it. NHA's sandbox team and empanelled auditors make the real decision.
- **Synthetic data only.** Work on code, configs, sandbox logs and synthetic bundles. Never ask for, paste, echo or store a real ABHA number, ABHA address, Aadhaar number, OTP, mobile number or health record.
- **DPDP Act 2023.** Health data about a person is personal data under India's Digital Personal Data Protection Act 2023. Consent and purpose limitation apply. If logs might hold real identifiers, stop and ask the team to redact them first (see red flags).
- **Never call ABDM APIs.** Do not hit sandbox or production gateways, and do not use the team's client ID or secret. Read code and logs only. The team runs live tests themselves.
- **Does not diagnose or replace a clinician.** The skill checks software plumbing, not clinical content.

## Red flags: stop and escalate

Stop the review, tell the user, and recommend escalation to their security lead or Data Protection Officer when you see any of these:

- A real-looking Aadhaar number (12 digits) or ABHA number (14 digits) in logs, fixtures, prompts, screenshots or git history.
- ABDM client secret, gateway token or private key committed to the repo or shipped in frontend code.
- Browser or mobile-app code that calls the ABDM gateway or ABHA APIs directly with the client secret.
- Health data sent to an HIU without a matching, unexpired, unrevoked consent artefact.
- Production keys used in a sandbox test, or sandbox keys in production config.

Do not try to "fix" a leaked secret by editing history yourself. Recommend rotation through NHA and the team's incident process.

## Inputs to ask for

1. Role: HIP (M1+M2), HIU (M1+M3), or both. M3 assumes M1 and M2 are already in place (see `references/milestone-checklist.md`).
2. Repo path(s) for backend and frontend, and the stack.
3. Optional: redacted sandbox request/response logs, sample FHIR bundles, the test-case sheet the team got from the sandbox team.
4. Which ABDM API version they integrate (V1/V2 vs V3). Item names below follow the published test-case IDs. Endpoints differ by version.

## Workflow

1. **Scope.** Confirm role and milestones. Copy the template at the end of this file into the report.
2. **Inventory the code.** Search for the ABDM surface. Start with these patterns, then follow call sites:
   ```bash
   rg -n -i "abdm|abha|healthid|gateway|consent|care-?context|hip|hiu|on-?discover|on-?init|on-?confirm|health-information|fidelius|curve25519" <repo>
   ```
   Record each endpoint or callback the code implements, with file:line. Mark where it runs: server, browser or mobile.
3. **Map to checklist items.** Read `references/milestone-checklist.md`. For each item in scope, set `pass` / `fail` / `unknown` and cite the evidence. An item with code but no test or log evidence stays `unknown` with the note "code present, behaviour unverified".
4. **Check FHIR bundles** (M2 push, M3 pull). Read `references/fhir-validation.md`, then:
   - Run the sanity script on each sample bundle:
     ```bash
     python3 scripts/check_fhir_bundle.py path/to/bundle.json            # text report
     python3 scripts/check_fhir_bundle.py path/to/bundle.json --json     # machine-readable
     ```
     Exit code 0 means no failures. It catches the common structural mistakes and Aadhaar leaks. It is not a profile validator.
   - If Java is available, run the official HL7 FHIR validator with the NRCeS package `ndhm.in` (command in the reference). Its result decides conformance. If it was not run, mark the profile-conformance item `unknown`, not `pass`.
5. **Check security items.** Read `references/security-checklist.md` and work through it. These are the items that fail exit audits most often.
6. **Write the report** in the template below. Every `fail` gets a concrete next step. Every source is a link. Mark any rule you could not confirm from an official ABDM/NRCeS page as `(unverified)`.
7. **Verify before done.** Re-read the report. Check that every `pass` has evidence, no real identifiers appear, and each milestone summary counts match the rows.

## Gotchas

- **The official test-case sheet wins.** NHA shares the current test cases during sandbox onboarding, and they change between API versions. The IDs in the reference come from a public mirror. If the team has a newer sheet, use it and note the difference.
- **M1 alone is not enough for most roles.** Dev-forum threads ask "Will M1 alone get Prod License"; answer from the team's role and the current sandbox guidance, and mark it `unknown` if unclear.
- **`Bundle.type` must be `document`** for health-information bundles, and the first entry must be a `Composition`. This is the most common structural failure.
- **DiagnosticReportRecord has no fixed Composition.type code** in the IG; only the SNOMED system is fixed. Do not flag a "wrong" code there.
- **Consent artefact checks are behavioural.** Code that stores consents is not proof it deletes them on revoke/expiry. Look for the revoke/expire handlers and a test.
- **Callbacks are server-to-server.** ABDM calls the HIP/HIU back on public HTTPS endpoints. A setup that works only on localhost cannot pass.

## Anti-patterns

| Temptation | Do instead |
|---|---|
| Mark an item `pass` because a function with the right name exists | `unknown` until a test, log or trace shows the behaviour |
| Paste a real ABHA from a log "just to show the format" | Use `synthetic.patient@sbx` and redact the rest |
| Reimplement profile validation in Python | Run the HL7 validator with `ndhm.in`; the script only pre-screens |
| Call the sandbox to "confirm" an endpoint works | Ask the team to run it and share redacted logs |

## Report template

```markdown
# ABDM readiness self-check: <system name>
Date: <date> · Role: <HIP/HIU> · API version: <V3/...> · Reviewer: <agent + human reviewer>
Not an NHA certification. Human review required before use.

## Summary
| Milestone | pass | fail | unknown |
|---|---|---|---|
| M1 | | | |

## Items
| ID | Item | Status | Evidence | Next step |
|---|---|---|---|---|
| CRT_ABHA_101 | Create ABHA via Aadhaar OTP | pass | src/abha/create.ts:42; sandbox log 2026-..-.. (redacted) | - |

## FHIR bundles
<script output summary; validator result or "validator not run: unknown">

## Security
<rows from security checklist>

## Red flags found
<none / list, with escalation advice>

## Sources
<links; mark (unverified) where needed>
```

See `examples/sample-readiness-report.md` for a filled example on synthetic data.

## References

- `references/milestone-checklist.md`: M1/M2/M3 items with IDs and sources. Read in step 3.
- `references/fhir-validation.md`: NRCeS IG profiles, validator command, reusable OSS fixtures. Read in step 4.
- `references/security-checklist.md`: browser calls, tokens, Aadhaar encryption, consent artefacts, logging. Read in step 5.
- `scripts/check_fhir_bundle.py`: stdlib sanity checker. Tests: `python3 -m unittest discover -s scripts`.
- `examples/synthetic-opconsult-bundle.json`: synthetic OP consult bundle. It passes the script and the HL7 validator (0 errors, `ndhm.in#6.5.0`, checked 2026-12-22).

Compatible frontend option (not a dependency): [SwasthyaBridge](https://github.com/surajnarsale/swasthya-bridge), MIT, headless React components for ABHA flows. If the team uses it, still check that ABDM calls go through their backend.
