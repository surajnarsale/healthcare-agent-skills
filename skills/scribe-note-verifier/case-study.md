# Case study: scribe-note-verifier

## Problem

Clinics use AI scribes to draft visit notes. A clinician then signs each note, often without checking it line by line against what was said. The evidence:

- **Scribe errors make the news.** "Error by AI scribe during medical appointment leaves patient devastated" got 157 points and 129 comments on HN. Source: [HN 49294441](https://news.ycombinator.com/item?id=49294441).
- **Scribes invent medications.** One HN comment reports "the AI had mistakenly transcribed that she was on fentanyl patches". Source: [HN 49370325](https://news.ycombinator.com/item?id=49370325).
- **Errors may be common.** One claim says "One in three AI scribe notes carries a verified clinical error". This is a study claim posted with 2 points and was not checked further. Source: [HN 49531257](https://news.ycombinator.com/item?id=49531257).
- **Some clinicians stop using scribes.** One post is titled "I Was an Enthusiastic Early Adopter of AI Scribes. Here's Why I Stopped". Source: [HN 47790679](https://news.ycombinator.com/item?id=47790679).
- **No open-source verifier exists.** GitHub searches for "ai scribe verification" and "scribe hallucination" returned 0 repos. Scribes themselves are open source, for example 1984Doc/AI-Scribe (GPL-3.0), but they do not verify their output.

## What it does

The skill is a standalone checker that works with any scribe's output:

1. **`note_diff.py`.** A deterministic pass in stdlib Python with no network calls. It extracts medications, doses, allergies, blood pressure, numbers, laterality and symptom polarity from both the note and the transcript. It reads yes/no answers in the context of the question before them. It lists candidate discrepancies with the transcript lines as evidence.
2. **An agent full-read workflow.** The agent checks every statement in the note against the transcript, and then reads the transcript for omissions. This catches what the script cannot: hallucinated history, certainty shifts and missing plan items.
3. **A taxonomy and severity rules.** There are 8 categories. Severity is critical, major or minor, based on the path to harm.
4. **A report.** It gives a verdict and a discrepancy table with a verbatim, timestamped transcript quote in every row. It also lists the statements that were checked and supported.

## Demo walkthrough (synthetic data)

`examples/visit-001/` is a fictional 75-second knee-pain visit. The scribe draft has 12 planted errors.

1. Run `python3 scripts/note_diff.py examples/visit-001/transcript.txt examples/visit-001/ai-draft-note.md`. It returns 9 candidates:
   - fentanyl not in the transcript;
   - atorvastatin omitted;
   - lisinopril 20 mg vs 10 mg ("ten milligrams" turned into digits);
   - NKDA vs a penicillin allergy;
   - right knee vs left knee;
   - shortness of breath affirmed, while the transcript shows T5 "Any chest pain or shortness of breath...?" and T6 "No, none of that.";
   - BP 130/92 vs 150/92;
   - age 58 not in the transcript;
   - ibuprofen attributed to the patient, though only the doctor said it.
2. The agent's full read adds 3 errors the script cannot see:
   - "Family history of colon cancer" is not in the transcript;
   - "likely osteoarthritis" is unsupported;
   - the ibuprofen prescription is missing from Plan.
3. The report is `examples/visit-001/verification-report.md`. The verdict is **do not sign**. It has 6 critical and 6 major rows, each with evidence. It also lists 7 statements that were checked and supported.
4. A faithful version of the note gives 0 script candidates. This is checked in `scripts/test_note_diff.py`.

## Limits

- **English only.** The medication list is a small seed lexicon plus suffix rules, not RxNorm, so brand names need `--lexicon`. Spoken numbers of 100 or more are not parsed. The full list of misses is in `references/script-limits.md`.
- **The script only proposes candidates.** An empty result does not mean the note is correct, and the workflow requires a full read.
- **The transcript is treated as ground truth.** ASR and diarization errors in the transcript are not detected. Speaker attribution needs speaker labels.
- **Tested only on synthetic data.** This includes 8 unit tests and 1 worked example. There is no measured precision or recall on real notes. The evals in `evals/evals.json` are prompts with expected behavior and have not been scored by a harness.
- **It does not edit notes, write to an EHR or replace clinician review.** The treating clinician must confirm each finding and sign.
