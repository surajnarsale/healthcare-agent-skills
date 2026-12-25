# Discrepancy taxonomy and severity

Read this before you assign a category or severity, or when a finding does not fit an obvious category.

## Categories

| category | definition | typical examples | script check |
|---|---|---|---|
| `hallucination` | The note states something that nothing in the transcript supports. | A medication, diagnosis, family history, age, social history, an exam finding nobody stated, or "counseled on ..." when no counseling happened | `unsupported-med`, `unsupported-number`, `unsupported-finding`, `unsupported-allergy` |
| `omission-critical` | A critical item from the transcript is missing from the note. | A medication, an allergy, a new prescription or plan item, a pertinent negative such as no chest pain, a red-flag symptom, or a follow-up interval | `omitted-med`, `omitted-allergy`. Plan items need the agent to read the transcript. |
| `dose-or-number` | Both texts have the item, but the value differs. | A dose, frequency, route, duration, vital sign or lab value | `dose-mismatch`, `number-mismatch` |
| `laterality` | The side or site is wrong. | Left becomes right, or a single side becomes bilateral | `laterality-flip` |
| `negation-flip` | The polarity is reversed. | "Denies X" when the patient endorsed X, or the reverse | `negation-flip` |
| `allergy` | An allergy is wrong or missing. | NKDA when an allergy was stated, or the wrong reaction | `allergy-mismatch` |
| `attribution` | The right fact is assigned to the wrong speaker or source. | "Patient reports taking X" when the clinician prescribed X. A family member's history recorded as the patient's. The clinician's hypothesis written as the patient's complaint. | `attribution-check` (medications only) |
| `certainty-shift` | The fact is there, but the certainty changed. | "Possible" becomes "diagnosed". "Consider MRI" becomes "MRI ordered". "Likely" appears where the clinician gave no assessment. | none. The agent must read for this. |

## Severity

- **critical**: the error could cause harm if it is acted on. Examples: a wrong drug or dose, an allergy missing or recorded as NKDA, a wrong side for a procedure or imaging, a flipped red-flag symptom, or a controlled substance added that was never prescribed.
- **major**: the error changes the clinical picture or billing but has no immediate harm path. Examples: a hallucinated history, a missing plan item, a wrong vital sign, or a wrong attribution.
- **minor**: wording, order or completeness with no clinical effect. Examples: a missing timestamp, or a paraphrase that keeps the meaning.

The script's `high` and `medium` labels are hints only. The agent sets the final severity with these rules. When unsure, choose the higher severity.

## Evidence rules

- Quote the transcript line verbatim, with its line reference (`T12`) and timestamp. Do not paraphrase the quote.
- If an item is unsupported, write `NOT FOUND in transcript`. Search for synonyms and brand names before you conclude this.
- If the transcript is ambiguous, cross-talk, or marked [inaudible], set the category to `unclear-transcript` and do not call it an error. The clinician has to decide.
- Never fix the note by guessing. Give the transcript-supported text as a **suggested correction**. If the transcript does not settle it, write "clinician to confirm".
