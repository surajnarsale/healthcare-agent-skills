# What `note_diff.py` catches and misses

Read this before relying on an empty or short script result, or when the transcript is not in `SPEAKER: text` lines.

## What it catches

- **Medications.** It finds a seed list of about 27 generic names, plus suffix rules such as `-pril`, `-statin`, `-olol`, `-profen` and `-cillin`. Add more names with `--lexicon file.txt`, one name per line.
- **Doses.** It reads a number plus a unit (mg, mcg, mcg/hr, g, ml, units, iu) in the same sentence as the drug name. It turns spoken numbers from zero to ninety-nine into digits.
- **Blood pressure.** It reads `NNN/NN` and spoken "NNN over NN".
- **Other numbers.** It flags any number in the note that is absent from the transcript. Doses and blood pressures are excluded, because they have their own checks.
- **Laterality.** It reads left, right or bilateral followed by the next word, for example `left knee`.
- **Polarity.** It reads about 21 symptom terms. A term is negated when a negator comes before it in the same sentence: no, not, denies, without, negative for, none or never. Questions assert nothing. A short answer (no, none, yes) sets the polarity of the terms in the question before it, and the evidence lists both lines.
- **Allergies.** Any sentence with "allerg" holds allergens, not medications. It also reads `NKDA` and "no known allergies".
- **Attribution.** It flags a medication the note gives to the patient ("Patient reports ...") when only the clinician mentioned it.

## What it misses (the agent must read for these)

- Hallucinated history, diagnoses or exam findings outside the symptom list. Example: "Family history of colon cancer".
- A missing plan item, for example a prescription that appears in Subjective but not in Plan.
- Certainty shifts, for example "likely osteoarthritis" when the clinician gave no diagnosis.
- Frequency, route and duration mismatches. It compares dose amounts only.
- Brand names and misspellings, unless you pass them in the lexicon.
- Numbers of 100 or more spoken as words ("one hundred fifty").
- Negation scope across sentences, double negatives, and "no change in ...".
- Body sites without a side word, for example "the knee" when the side was said earlier.
- Speaker-diarization errors in the transcript itself.
- Languages other than English.

**An empty result does not mean the note is correct.** Always read the full note against the full transcript.
