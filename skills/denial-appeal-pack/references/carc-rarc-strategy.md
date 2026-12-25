# CARC / RARC to appeal strategy map

**Read this when:** a denial has a Claim Adjustment Reason Code (CARC) or Remittance Advice Remark Code (RARC), and you must decide what to do: appeal, correct and resubmit, bill another payer, or write off.

`scripts/appeal_helper.py` parses the two tables below. Keep the column order.

## Rules

- The meanings are **short paraphrases**. They are not the official text. They were checked against the X12 code lists on 2026-12-22:
  - CARC: https://x12.org/codes/claim-adjustment-reason-codes
  - RARC: https://x12.org/codes/remittance-advice-remark-codes
- X12 updates these lists three times a year. Before you quote a meaning in a letter, check the code on x12.org. Quote the official text, or say you paraphrased it.
- A code that is **not in this table** is `UNKNOWN`. Look it up on x12.org. Never guess what it means.
- The group code changes who owes the money. It does not change the strategy below:
  - `CO`: contractual obligation, so the provider cannot bill the patient.
  - `PR`: patient responsibility.
  - `OA`: other adjustment.
  - `PI`: payer-initiated reduction.
- The CARC says *what* happened. The RARC often says *why*: N115 points to an LCD and N386 to an NCD. Read both.
- `action` values:
  - `appeal`: a formal appeal with evidence.
  - `correct-resubmit`: fix the claim and send a corrected or new claim. This is not an appeal and has no appeal rights.
  - `bill-other-payer`: send the claim to the right payer.
  - `verify`: get facts first, then pick an action.
  - `not-appealable`: usually a write-off or patient bill. Appeal only if the contract was applied wrongly.

## CARC

| code | meaning (paraphrase) | action | strategy | evidence to gather |
|---|---|---|---|---|
| 1 | Deductible amount | not-appealable | Patient owes it. Check only that the right plan year and accumulator were used. | EOB accumulator |
| 2 | Coinsurance amount | not-appealable | Patient owes it. Check the rate against the plan benefits. | Plan benefit summary |
| 3 | Co-payment amount | not-appealable | Patient owes it. | Plan benefit summary |
| 4 | Procedure code does not match the modifier used | correct-resubmit | Check the modifier rules. If the modifier was right, appeal with the coding guidance. | Coding guidance (CPT/HCPCS, NCCI policy manual), op/visit note |
| 11 | Diagnosis does not match the procedure | verify | Check that the coded diagnosis is the one documented. If the claim was miscoded, correct it. If the claim was right, appeal with the policy's covered-diagnosis list. | Chart note, policy covered-diagnosis list |
| 16 | Claim lacks information or has a billing error | correct-resubmit | Read the paired RARC to find the missing item. Fix it and resubmit. | Paired RARC, corrected claim |
| 18 | Exact duplicate claim or service | verify | Check whether the first claim was paid. If two services really happened, appeal with notes for each, plus times or a modifier. | Both claims, time-stamped notes |
| 22 | May be covered by another payer (coordination of benefits) | bill-other-payer | Confirm primary and secondary coverage with the patient. Bill the primary payer, then resubmit with the primary EOB. | Eligibility check, primary EOB |
| 27 | Expenses incurred after coverage ended | verify | Check eligibility on the date of service. If coverage was active, appeal with proof. | Eligibility response, member card |
| 29 | Time limit for filing has expired | verify | Appeal only with proof of timely filing, such as a clearinghouse acceptance report, or with a contract exception. | Clearinghouse acceptance report with dates |
| 45 | Charge exceeds the fee schedule or contracted rate | not-appealable | Contractual write-off. Appeal only if the allowed amount does not match the contract fee schedule. | Contract fee schedule |
| 50 | Not deemed a medical necessity by the payer | appeal | Find the governing policy (payer policy, LCD or NCD). Map each criterion to chart evidence, line by line. | Policy text with section IDs, chart notes, orders, prior treatment history |
| 96 | Non-covered charge(s) | verify | Read the paired RARC. If the service is a plan exclusion, an appeal rarely works. If it was misread as excluded, appeal with the benefit language. | Plan document, paired RARC |
| 97 | Service is included in payment for another service already adjudicated (bundling) | verify | Check NCCI edits and modifier use (for example 25, 59 or the X{EPSU} modifiers). If the service was separate and distinct, appeal with documentation. | NCCI edit table, note showing a separate service |
| 109 | Not covered by this payer; send to the correct payer | bill-other-payer | Find the right payer, such as a Medicare Advantage plan rather than Medicare FFS. | Eligibility check |
| 151 | Information does not support this many services or this frequency | appeal | Cite the frequency limit in the policy. Show why the extra services were needed. | Policy frequency limit, notes for each date |
| 167 | Diagnosis(es) not covered | verify | Check that coding is accurate. Never change a diagnosis to win coverage. Appeal only if the documented diagnosis is covered under the policy. | Chart note, policy diagnosis list |
| 197 | Precertification / authorization / notification absent | verify | Search for an auth number. If one exists, appeal with it. If the service was urgent or emergent, appeal on that basis. Otherwise escalate. | Auth record, emergency documentation |
| 236 | Procedure or modifier pair not compatible on the same day under NCCI | verify | Check the NCCI edit and its modifier indicator. If the indicator allows a modifier and the note supports one, correct and resubmit or appeal. | NCCI PTP edit, note |
| 252 | An attachment or other documentation is required | correct-resubmit | Send the requested records through the payer's attachment process. | Requested records |
| B7 | Provider not certified or eligible to be paid for this service on this date | verify | Check enrollment, credentialing and effective dates. Escalate to credentialing staff. | Enrollment record |
| B15 | Requires a qualifying service that was not received or adjudicated | verify | Find the qualifying claim. Resubmit once it has been adjudicated. | Qualifying claim status |

## RARC

| code | meaning (paraphrase) | action | strategy | evidence to gather |
|---|---|---|---|---|
| M80 | Not covered when done in the same session or on the same date as a service already processed | verify | Treat as bundling (see CARC 97 and 236). | NCCI edit, note |
| M86 | Denied because the same or a similar procedure was already paid within a set time frame | verify | Check the frequency rule. Show a medical reason for the repeat. | Policy frequency rule, notes |
| M127 | Missing patient medical record for this service | correct-resubmit | Send the records. | Medical record |
| MA130 | Claim has incomplete or invalid information and cannot be processed; no appeal rights | correct-resubmit | Do **not** appeal. Submit a new claim with the corrected data. | Corrected claim |
| N115 | Decision based on a Local Coverage Determination (LCD) | appeal | Get the LCD and its billing article from the CMS Coverage connector. Cite the LCD ID and section. | LCD ID, section text, chart |
| N130 | Consult plan benefit documents for restrictions on this service | verify | Get the plan document or medical policy. Cite the section. | Plan document |
| N290 | Rendering provider primary identifier missing, incomplete or invalid | correct-resubmit | Fix the rendering NPI and resubmit. The NPI Registry connector can check the NPI. | NPI lookup |
| N386 | Decision based on a National Coverage Determination (NCD) | appeal | Get the NCD from the CMS Coverage connector. Cite the NCD number and section. | NCD number, section text, chart |
| N657 | Should be billed with the right code for these services | correct-resubmit | Recode from the documentation. Never upcode. | Note, coding guidance |
