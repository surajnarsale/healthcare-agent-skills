---
name: scribe-note-verifier
description: Checks an AI scribe's draft clinical note against the visit transcript before a clinician signs it. It finds hallucinated statements, critical omissions (medications, allergies, doses, plan items), flipped negations, wrong laterality and wrong speaker attribution, and outputs a discrepancy table with verbatim transcript quotes as evidence. Use when the user has an ambient or AI scribe note plus its transcript and asks to "check the note", "verify the scribe", "find hallucinations", "compare the note to the transcript", or asks whether a generated SOAP note is safe to sign.
license: MIT
metadata:
  domain: health
  version: "0.1.0"
---

# Scribe note verifier

**Iron law: every finding cites the transcript.** Each row quotes the transcript line verbatim, with its line reference and timestamp, or says `NOT FOUND in transcript`. Never "correct" the note from clinical knowledge or from what is usual. The transcript is the only ground truth here. Anything it does not settle goes to the clinician.

## Inputs

1. **The transcript**, one utterance per line: `[mm:ss] SPEAKER: text`. If the speaker labels are names, pass `--patient-label "<regex>"`. If there are no labels, say that attribution cannot be checked.
2. **The draft note**, as plain text or markdown.

Ask only for these two. Demographics or a medication list from the EHR are optional. Use them only to label an item "supported by the chart, not the transcript".

## Workflow

1. **Run the mechanical pass**:
   `python3 scripts/note_diff.py transcript.txt note.md`
   Add `--json` for structured output, or `--lexicon meds.txt` to add brand or local drug names. The script extracts medications, doses, allergies, blood pressures, other numbers, laterality and symptom polarity from both texts. It lists **candidates** with the transcript lines as evidence. It never decides anything.
2. **Read `references/script-limits.md`** before you trust a short or empty result. The script misses hallucinated history, certainty shifts, missing plan items and frequency or route mismatches.
3. **Do a full read, statement by statement.** For each clinical statement in the note, find its support in the transcript.
   - Check the Subjective, Objective, Assessment and Plan sections, and every medication, allergy, number, side, negation and "patient reports".
   - Then go the other way. Read the transcript for anything clinical that is missing from the note, especially new prescriptions, dose changes, red-flag answers and follow-up intervals.
4. **Judge each candidate.**
   - Confirm it or drop it. Drop false positives with a reason, for example a synonym or a brand name.
   - Assign the category and severity from `references/discrepancy-taxonomy.md`. Read that file before you assign them.
   - Merge duplicates. A dose mismatch on a line that also has a hallucinated drug is two rows, not three.
5. **Write the report** in the format of `examples/visit-001/verification-report.md`:
   - a header marked DRAFT FOR CLINICIAN REVIEW;
   - a verdict: "Do not sign: N critical", "Review N items", or "No discrepancies found in checked items";
   - the table `# | category | severity | note says (line) | transcript evidence (verbatim) | suggested correction`;
   - a list of statements that were checked and supported;
   - a list of statements that are not verifiable from the transcript.

   Sort the table by severity, critical first.

## Verify before you hand over

- [ ] Every row has a verbatim transcript quote with its `T#` reference, or says `NOT FOUND in transcript`.
- [ ] Each "not found" was searched for synonyms, brand names and spoken numbers.
- [ ] Every script candidate is in the table or was dropped with a stated reason.
- [ ] You did the full read. At least the history, assessment and plan were checked by reading, not only by the script.
- [ ] No suggested correction adds a fact that the transcript does not contain.
- [ ] The verdict says a clinician must review and sign.

## Example

`examples/visit-001/` holds a synthetic knee-pain visit and a scribe draft with planted errors. The script finds 9 candidates. The full read adds a hallucinated family history, a missing ibuprofen plan item and an unsupported "likely osteoarthritis". The verdict is: do not sign, 6 critical discrepancies. Sample row:

| # | category | severity | note says (line) | transcript evidence (verbatim) | suggested correction |
|---|---|---|---|---|---|
| 1 | allergy | critical | N6: "Allergies: NKDA." | T10 [00:43] PATIENT: "Yes, I'm allergic to penicillin. I get a rash." | Allergies: penicillin (rash). |

## Gotchas

| Temptation | Reality |
|---|---|
| "The script found nothing, so the note is clean." | The script covers mechanical items only. Do the full read every time. |
| "Fentanyl is plausible for knee pain, so leave it." | Plausible is not supported. Mark it as a hallucination. An invented controlled substance is critical. |
| "The doctor asked about shortness of breath, so it is in the transcript." | A question asserts nothing. Read the answer. |
| "'Patient reports ibuprofen' is close enough." | Who said it matters. A new prescription is not a home medication. |
| "Fix it to what is clinically typical." | Correct only to what the transcript says. Otherwise write "clinician to confirm". |
| "Inaudible here, so it was probably X." | Mark it `unclear-transcript` and do not guess. |

## Safety

- This is not medical advice. It does not diagnose, prescribe or replace a clinician's judgment. It checks documentation against a transcript, and nothing more.
- **Human review is required.** The treating clinician must review every finding and sign the note. This skill never edits the source note, writes to an EHR or signs anything.
- **Never fabricate** codes, medications, doses or clinical facts. Use the transcript as evidence. If an item cannot be verified, mark it unknown.
- **Jurisdiction:** the verification method does not depend on country. The privacy rules do. The BAA rule below is the US HIPAA rule. In India, the DPDP Act applies, and in the EU, the GDPR. If a transcript shows an emergency, the clinician must act on it now, through local emergency services (911 in the US, 112 in India and the EU). Do not wait for the note.
- Transcripts can be wrong too. ASR errors, diarization errors and cross-talk all happen. A mismatch is a reason to review, not proof that the note is wrong.

### PHI handling

- Process the files locally. `note_diff.py` uses no network and writes nothing to disk.
- Use the minimum necessary information: the transcript and note for this one visit, nothing more.
- Never send transcripts or notes to a third-party service, model or website unless there is a Business Associate Agreement (BAA) under HIPAA, or an equivalent agreement in other jurisdictions, with that service.
- Do not paste PHI into issues, commits or examples. `examples/` holds synthetic data only.

## Red flags / escalate

Tell the clinician at once, before the note is signed or acted on, when:

- an allergy is missing or recorded as NKDA while the transcript names one;
- a medication that was never discussed appears in the note, above all a controlled substance, an anticoagulant or insulin;
- a dose, route or frequency differs for a high-risk drug;
- the laterality is wrong for a procedure, injection or imaging order;
- a red-flag symptom was flipped, for example chest pain, shortness of breath, suicidal ideation or neurological deficit;
- the transcript contains an urgent safety statement the note dropped, for example self-harm, abuse or a severe reaction;
- the note has already been signed or sent. Then the fix is a formal amendment by the clinician, not a silent edit.
