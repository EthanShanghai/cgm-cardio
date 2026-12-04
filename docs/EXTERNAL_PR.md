# External open-source contribution package

## Goal

Create the first externally reviewable contribution record: an issue, a focused pull request, tests and a maintainer review trail. A merged PR is helpful but not the only valid evidence; a substantive review discussion also demonstrates engineering competence.

## Primary target: miriamkw/GluPredKit (AID-relevant contribution)

GluPredKit is an MIT-licensed blood-glucose prediction framework with a published JOSS paper. It already defines standardized parsers, models, metrics and plots. The most valuable external contribution for the upgraded AID主线 is a **task-aware evaluation metric** or a **simglucose trace parser**, rather than another visualization.

**Proposed issue title**

> Feature request: event-level hypoglycemia alarm metrics and simglucose trace parser

**Proposed issue body**

I am building a reproducible task-aware benchmark for AI hypoglycemia safety layers in automated insulin delivery. GluPredKit already standardizes point-wise forecasting metrics, but safety layers are evaluated as alarm events: event recall, false alarms per patient-day and downstream clinical utility. I would also like to import deterministic simglucose traces through the standard parser interface.

Before implementing, I would like maintainer guidance on:

1. Whether a new metric module for event-level recall/false-alarm burden fits the project scope.
2. Whether a `simglucose` parser should output the existing `CGM`, `carbs`, `insulin` 5-minute schema.
3. Preferred configuration for prediction horizon and event-onset definitions.
4. Whether a small synthetic test fixture is preferred over a simulator dependency.

Proposed minimal PR:

- One `Metric` class for event-level alarm evaluation.
- One `Parser` class for simglucose CSV traces, with no raw patient data.
- Four to six unit tests covering event onsets, false alarms, empty traces and unit conversion.
- Documentation update only; no dependency upgrade or unrelated refactor.

This contribution is directly aligned with the AID safety benchmark and can be reviewed independently of the larger `cgm-cardio` repository.

## Secondary target: vurhd2/Glucose360 (signal-module contribution)

**Proposed issue title**

> Feature request: time-aligned CGM + wearable HR/IBI/BVP adapter with gap handling and tests

**Proposed issue body**

I am working on a reproducible CGM–cardiac signal pipeline using public PhysioNet data. Glucose360 already provides strong CGM visualization and analysis, but I could not find a utility that aligns CGM timestamps with wearable beat/HR/BVP data while preserving source timestamps and limiting interpolation across long gaps.

Before implementing, I would like maintainer guidance on:

1. Whether this fits the project scope and preferred module location.
2. Preferred handling of timezone-naive versus timezone-aware timestamps.
3. Whether a 15-minute maximum interpolation gap is consistent with existing conventions.
4. Preferred test style and whether an example notebook is desired.

Proposed behavior:

- Input: two pandas Series/DataFrames with datetime indices.
- Output: aligned 5-minute table with provenance columns (`observed_cgm`, `observed_cardiac`, `interpolated`).
- No silent forward-fill beyond a configurable gap limit.
- Unit tests for clock drift, duplicates, long gaps, empty inputs and timezone mismatch.
- A small synthetic example that does not require private data.

I am happy to adapt the scope to the project's conventions.

## Proposed minimal PR scope

1. New module for time alignment.
2. Four to six unit tests.
3. One synthetic-data example notebook or script.
4. Documentation update with definition of maximum gap and missingness output.
5. No unrelated refactoring and no dependency upgrades.

## Acceptance checklist

- [ ] Read LICENSE and CONTRIBUTING.
- [ ] Run existing tests before changes.
- [ ] Open issue and wait for scope feedback where practical.
- [ ] Create a branch named `feature/cgm-wearable-time-alignment`.
- [ ] Keep the diff focused and add tests first.
- [ ] Run lint/test commands used by the repository.
- [ ] Include before/after behavior in the PR description.
- [ ] Respond to review with commit-level changes, not force-pushed rewrites.
- [ ] Record final state accurately: draft / open / changes requested / merged / closed.

For the primary GluPredKit PR, also confirm:

- [ ] Metric output handles NaN, zero and negative predictions as required by the project.
- [ ] Parser emits `CGM` in mg/dL, `carbs`, `insulin` and a 5-minute datetime index.
- [ ] No simglucose installation is required to run the unit tests.
- [ ] The PR description distinguishes point-wise error from event-level alarm burden.

## Target B: DigitalBiomarkerDiscoveryPipeline/cgmquantify

Lower-risk alternative: add a BUT CGM CSV adapter or boundary-condition tests for an existing metric. Confirm the repository license and maintainer willingness before coding.

## Public-record discipline

- Never upload patient-level data, private clinical records or identifiable screenshots.
- Synthetic fixtures only in public tests.
- Cite the PhysioNet DOI and license in documentation.
- Do not describe an unmerged PR as an accepted contribution.
