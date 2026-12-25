# FHIR bundle validation against the NRCeS India IG

Use in workflow step 4. Do not rebuild a profile validator: reuse the official tools below.

## 1. What decides conformance: the HL7 FHIR validator

- Tool: HL7 FHIR Validator CLI, part of [hapifhir/org.hl7.fhir.core](https://github.com/hapifhir/org.hl7.fhir.core) (Apache-2.0). Download `validator_cli.jar` from that repo's releases. Needs Java 11+.
- IG: NRCeS "ABDM FHIR IG", package **`ndhm.in`**, current version **6.5.0** (FHIR R4). Published at https://nrces.in/ndhm/fhir/r4/index.html and on the FHIR package registry (packages.fhir.org lists `ndhm.in`, latest 6.5.0).
- Command (the user runs it; it downloads the package on first use):

```bash
java -jar validator_cli.jar bundle.json -version 4.0.1 -ig ndhm.in#6.5.0 \
  -profile https://nrces.in/ndhm/fhir/r4/StructureDefinition/DocumentBundle
```

Report its error count per bundle. Any `error` = `fail`. Warnings = note them. If Java or network is not available, mark "profile conformance" `unknown`.

Pin the IG version the team's sandbox expects. Ask if unsure; older integrations may target earlier `ndhm.in` versions.

## 2. What the bundled script checks (pre-screen only)

`scripts/check_fhir_bundle.py` is stdlib Python. It catches common structural mistakes fast, before the validator runs, and it adds one check the validator does not: **no Aadhaar-like numbers anywhere in the bundle**.

| Check id | Rule | Source |
|---|---|---|
| bundle.resourceType | `resourceType` is `Bundle` | FHIR R4 |
| bundle.type | `type` = `document` (fixed in DocumentBundle) | NRCeS DocumentBundle |
| bundle.identifier | `identifier.system` and `identifier.value` present (1..1) | DocumentBundle; invariant bdl-9 |
| bundle.timestamp | `timestamp` present (1..1) | DocumentBundle; bdl-10 |
| bundle.meta | `meta.versionId` present (meta 1..1, versionId 1..1) | DocumentBundle |
| bundle.meta.profile | `meta.profile` lists the DocumentBundle canonical (warn only; it is 0..*) | DocumentBundle |
| entry.first-composition | first entry is a `Composition` | bdl-11 |
| entry.fullUrl | every entry has `fullUrl`, none contain `/_history/` | bdl-8 |
| entry.unique | no duplicate `fullUrl` | bdl-7 (simplified) |
| composition.required | `status`, `type`, `subject`, `date`, `author`, `title` present | FHIR R4 Composition (1..1 / 1..*) |
| composition.type | `type.coding` has system `http://snomed.info/sct`; if the Composition declares a known NRCeS profile, the code must match its fixed code (table below) | NRCeS profiles |
| references.resolve | `Composition.subject`, `author`, `encounter`, `custodian`, `section.entry` references resolve to an entry in the bundle | FHIR document rules (documents are self-contained) |
| patient.identifier | each Patient has `identifier` (1..*) with `type.coding` system/code/display and `value` | NRCeS Patient profile |
| patient.name | each Patient has `name.text` | NRCeS Patient profile |
| composition.encounter | `encounter` present when the Composition declares OPConsultRecord | NRCeS OPConsultRecord (found by the HL7 validator; other profiles not checked) |
| practitioner.identifier / organization.identifier | each Practitioner and Organization has an `identifier` with `system` and `value` (1..*) | NRCeS Practitioner and Organization profiles (found by the HL7 validator) |
| privacy.aadhaar | no string value is a 12-digit Aadhaar-like number (with or without spaces) | Red-flag rule; Aadhaar never belongs in a health record bundle |

Fixed Composition.type codes (read from the NRCeS profile pages, IG 6.5.0):

| Profile canonical | SNOMED code | Display |
|---|---|---|
| `.../StructureDefinition/OPConsultRecord` | 371530004 | Clinical consultation report |
| `.../StructureDefinition/DischargeSummaryRecord` | 373942005 | Discharge summary |
| `.../StructureDefinition/PrescriptionRecord` | 440545006 | Prescription record |
| `.../StructureDefinition/ImmunizationRecord` | 41000179103 | Immunization record |
| `.../StructureDefinition/HealthDocumentRecord` | 419891008 | Record artifact |
| `.../StructureDefinition/DiagnosticReportRecord` | system fixed, code not fixed | - |

WellnessRecord and InvoiceRecord are not in the script's code table: their type codes were not confirmed. The validator covers them.

**Why the validator still decides.** On 2026-12-22 an earlier draft of `examples/synthetic-opconsult-bundle.json` passed every script check, but the HL7 validator (`validator_cli.jar` 7.0.10, `ndhm.in#6.5.0`, `-tx n/a`) reported 3 errors: missing `Composition.encounter`, and no `identifier` on Practitioner or Organization. The script now checks those three. The fixed example gives `Success: 0 errors`, plus `dom-6` "should have narrative" best-practice warnings. Expect the validator to find more gaps than the script on real bundles.

Prefix for all canonicals: `https://nrces.in/ndhm/fhir/r4/StructureDefinition/`.

## 3. Reusable test data (do not hand-write big fixtures)

| Repo | License | Use |
|---|---|---|
| [Nirmitee-tech/abdm-fhir-bundle-examples](https://github.com/Nirmitee-tech/abdm-fhir-bundle-examples) | MIT | Example bundles for several hiTypes; run the script and validator over them as a baseline |
| [HL7India/nrces-fhir-samples](https://github.com/HL7India/nrces-fhir-samples) | none stated | Older NRCeS samples; read only, do not copy into a product |
| NRCeS IG "Examples" pages on nrces.in | NRCeS terms | Canonical examples per profile |
| [VenuAjitesh/FHIR-Mapper](https://github.com/VenuAjitesh/FHIR-Mapper) | Apache-2.0 | Mapping HMIS data to NRCeS R4 bundles, if the team has no mapper |

Other open-source ABDM implementations to compare against (reference only, not dependencies): [ohcnetwork/care](https://github.com/ohcnetwork/care) (MIT, HMIS with ABDM plugin), [dimagi/abdm-python-integrator](https://github.com/dimagi/abdm-python-integrator) (BSD-3-Clause, Django app for milestones).
