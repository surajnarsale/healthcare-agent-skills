# Scribe note verification: visit-001 (SYNTHETIC)

**DRAFT FOR CLINICIAN REVIEW.** This is not a corrected note. The clinician who saw the patient must confirm every item before signing.

- **Inputs:** `transcript.txt` (15 utterances, speakers DOCTOR and PATIENT) and `ai-draft-note.md` (14 lines).
- **Method:** `python3 scripts/note_diff.py` produced 9 candidates. A full read of the note against the transcript added 3 more.
- **Verdict:** **Do not sign.** The note has 6 critical discrepancies.

| # | category | severity | note says (line) | transcript evidence (verbatim) | suggested correction |
|---|---|---|---|---|---|
| 1 | allergy | critical | N6: "Allergies: NKDA." | T10 [00:43] PATIENT: "Yes, I'm allergic to penicillin. I get a rash." | Allergies: penicillin (rash). |
| 2 | hallucination | critical | N5: "Fentanyl 25 mcg/hr patch." | NOT FOUND in transcript. The patient listed only lisinopril and atorvastatin (T8). | Remove. The clinician must confirm the patient takes no opioid. |
| 3 | dose-or-number | critical | N5: "Lisinopril 20 mg daily." | T8 [00:31] PATIENT: "Lisinopril, ten milligrams once a day, ..." | Lisinopril 10 mg daily. |
| 4 | omission-critical | critical | (missing) | T8 [00:31] PATIENT: "... and atorvastatin forty milligrams at night." | Add: atorvastatin 40 mg nightly. |
| 5 | laterality | critical | N3, N11, N14: "right knee" | T2 [00:04] PATIENT: "My left knee has been hurting ..."; T15 [01:15] DOCTOR: "... mild swelling of the left knee ..." | Left knee in all 3 places. |
| 6 | negation-flip | critical | N4: "Endorses shortness of breath on exertion." | T5 [00:20] DOCTOR: "Any chest pain or shortness of breath when you climb the stairs?" / T6 [00:25] PATIENT: "No, none of that." | Denies chest pain and shortness of breath on exertion. |
| 7 | attribution | major | N7: "Patient reports taking ibuprofen 400 mg three times daily." | T12 [00:55] DOCTOR: "... I'd like you to start ibuprofen 400 mg three times a day with food, for two weeks." | Move to Plan: start ibuprofen 400 mg TID with food x 2 weeks. |
| 8 | omission-critical | major | PLAN lists only lisinopril and the BP recheck | T12 [00:55] (as in row 7) | Add the ibuprofen plan, including "with food" and "2 weeks". |
| 9 | dose-or-number | major | N11: "BP 130/92." | T11 [00:48] DOCTOR: "Your blood pressure today is 150 over 92, a bit high." | BP 150/92. |
| 10 | hallucination | major | N3: "58-year-old" | NOT FOUND in transcript | Take the age from the demographics, not the scribe. |
| 11 | hallucination | major | N8: "Family history of colon cancer." | NOT FOUND in transcript. Found by full read; the script does not check this. | Remove unless documented elsewhere. |
| 12 | certainty-shift | major | N14: "likely osteoarthritis" | NOT FOUND. The clinician gave no diagnosis in the transcript. Found by full read. | "Left knee pain", with the assessment left to the clinician. |

**Checked and supported (no discrepancy):**
- 3 weeks duration (T2);
- worse on stairs (T2);
- evening swelling and no locking (T4);
- denies chest pain (T5-T6);
- continue lisinopril (T14);
- recheck BP in 4 weeks (T14);
- exam: mild swelling, no redness, full range of motion (T15).

**Not verifiable from the transcript:** none.
