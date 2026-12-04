# Analysis protocol v0.1

## Research question

Can temporal features from CGM and ECG-derived heart-rate variability improve exploratory prediction of next-day glucose variability in a healthy sporting cohort?

This is a methods benchmark, not a cardiovascular event-prediction study.

## Unit of analysis

- **Primary unit:** participant-day.
- **Supervised unit:** a transition from day *t* to consecutive calendar day *t+1* within the same participant.
- **Grouping variable:** first three digits of the six-digit measurement ID.

## Signal preparation

### CGM

1. Parse `Timestamp;Glycemia` with semicolon delimiter and UTF-8 BOM handling.
2. Convert timestamps to datetime and glycemia to numeric.
3. Remove values outside 1.5–30.0 mmol/L.
4. Aggregate duplicate timestamps by median.
5. Floor timestamps to the nominal 5-minute grid to correct device clock drift.
6. Reindex to a regular 5-minute grid.
7. Interpolate only internal gaps up to 15 minutes (three grid intervals).
8. Retain participant-days with at least 192 valid values (80% of 288).

### ECG-derived beats

1. Parse `HR;RR;QRS` with semicolon delimiter.
2. Reconstruct beat time as measurement date + QRS sample index / 1,000 seconds.
3. Remove RR intervals outside 300–2,000 ms.
4. Aggregate to 5-minute bins using median RR.
5. Require at least 20 beats in a bin.
6. Retain participant-days with at least 144 valid bins (12 hours).

## Features

### CGM

- Mean glucose, SD, CV, minimum, maximum, IQR.
- TIR 3.9–10.0 mmol/L, TAR >10.0 mmol/L, TBR <3.9 mmol/L, stored as fractions.
- GRADE composite score.
- Valid-sample count and daily coverage.

### Cardiac

- Mean HR derived as 60,000 / mean RR (ms).
- SDNN, RMSSD and pNN50 calculated on 5-minute median RR series.
- Beat count and daily HR coverage.

### Temporal

- Within-participant Spearman correlation between glucose and RR at glucose leads of −2, −1, 0, +1 and +2 hours.
- Lagged CGM and HRV features at 1, 2 and 3 days.
- Target: next-day glucose CV.

## Prediction benchmark

The first benchmark uses only participants with complete lagged CGM and lagged HRV features. This deliberately conservative complete-case rule reduces sample size and must be reported as a limitation.

| Model | Features | Purpose |
|---|---|---|
| Persistence lag-1 CGM CV | Yesterday's CV predicts today's CV | Reference benchmark |
| Ridge regression | Lag-1/2/3 CGM CV | Tests whether CGM history adds information |
| Random forest | Lag-1/2/3 CGM CV + lag-1 mean HR, SDNN, RMSSD | Tests whether cardiac features add information |

Evaluation:

- Participant-grouped 5-fold cross-validation.
- All repeated records and days from one participant stay in one fold.
- Median imputation and standardization are fitted within each training fold.
- Metrics: MAE (primary), RMSE and R².
- Out-of-fold predictions are saved for audit and recalculation.

## Interpretation rules

1. A lower MAE than persistence is necessary but not sufficient evidence of usefulness.
2. Negative out-of-fold R² means the model performs worse than predicting the training-fold mean and must not be described as a successful risk model.
3. The complete-case HRV subset is small; estimates are unstable and hypothesis-generating.
4. No p-value or causal claim is made for the lag correlations.
5. No clinical or cardiovascular outcome claim is permitted.

## Reproducibility record

- Exact dataset version and DOI are stored in `run_manifest.json`.
- The raw files are excluded from Git and downloaded by `scripts/download_but_cgm.py`.
- Results are regenerated with `cgm-cardio run`.
- Any publication must cite the exact software commit SHA and dataset version.

---

# AID safety benchmark protocol v0.2

## Research question

Does a 30-minute hypoglycemia forecaster that performs well on held-out discrimination metrics actually reduce hypoglycemia exposure when embedded as an insulin-suspension layer in an automated insulin delivery controller?

## Simulator and cohort

- Simulator: simglucose 0.2.11, MIT, Python implementation of UVA/Padova S2008.
- Cohort: 30 virtual patients (10 adolescents, 10 adults, 10 children).
- Simulation: 24 hours, 3-minute CGM sampling, Dexcom sensor model, Insulet pump model.
- Scenarios: nominal meals; meal-size shift; meal-timing shift.
- Deterministic seed and patient-specific sensor/initial-glucose seeds.

> The S2008 simulator was accepted by the FDA for certain preclinical closed-loop tests, but simglucose is an open-source research reimplementation. Results are not clinical evidence.

## Controllers

| Controller | Purpose |
|---|---|
| Basal-bolus (BBController) | Standard-care reference |
| AggressiveBBController | Deliberately hypo-prone stress-test controller |
| AI safety layer + AggressiveBBController | Intervention arm: predictive low-glucose suspend |

## Forecasting task

- Label: any CGM <70 mg/dL in the next 30 minutes.
- Features at time t: current CGM, delta, 6-sample slope/mean/SD, current insulin rate, meal, clock sine/cosine.
- Exclusion: rows already <70 mg/dL at time t.
- Models: logistic regression, random forest, MLP classifier.
- Split: training on one patient partition; held-out forecasting and closed-loop evaluation on a separate patient partition.
- No future information enters features; the safety model is frozen during evaluation.

## Safety intervention

- Predicted risk ≥0.35, or current CGM <70 mg/dL, suspends insulin for that step.
- The base controller is otherwise unchanged.
- Suspension fraction and mean predicted risk are recorded.

## Evaluation

### Forecast metrics

- ROC-AUC, AUPRC, Brier score.
- Event recall for hypoglycemia onsets.
- False alarm onsets per patient-day.
- Held-out prevalence.

### Clinical endpoints

- TIR 70–180 mg/dL.
- TBR <70 and <54 mg/dL; level 1/2 fractions.
- TAR >180 and >250 mg/dL.
- CV ≤36% target flag.
- Hypoglycemia episodes lasting ≥15 minutes.
- Total insulin delivered and suspended fraction.

### Task-aware comparison

- `aid_model_vs_utility.csv` joins held-out AUPRC with downstream TBR reduction.
- A model may have higher AUPRC but lower clinical utility; this is a finding, not an error.

## Interpretation rules

1. In-silico TBR reduction is a methodological signal, not proof of real-patient safety.
2. No clinical trial, regulatory or medical-device claim is permitted.
3. The deliberately aggressive controller is a stress test, not a proposed therapy.
4. Negative or inconsistent downstream utility must be reported.
5. Real-world validation would require ethics approval, clinical data, insulin-pump integration and prospective monitoring.

---

# Extended benchmark protocol v0.2.1 (registered before execution)

This addendum fixes the analysis choices of the submission-oriented experiments in advance, so that the reported findings cannot be re-framed after seeing the results.

## Pre-specified experiments

1. **Alarm-threshold sensitivity.** Thresholds fixed at 0.20, 0.30, 0.35 (primary), 0.40 and 0.50. Forecast probabilities are computed once on the held-out patient partition and simply re-thresholded; only the downstream clinical utility requires a new closed-loop run. The same patient partition, models, base controller and 24 h horizon are used at every threshold.
2. **Strong baselines.** Two additional forecasters are added to the original three: `hist_gb` (histogram gradient boosting) and `persistence` (a non-learned monotonic risk rule using raw current CGM). The persistence model is deliberately outside the scaling pipeline because scaling would destroy its clinical meaning.
3. **Multi-seed stability.** The primary seed 42 is joined by seeds 7, 13 and 21. Each seed generates its own 20/10 patient split, its own training table and its own frozen models. Across-seed TBR reduction is summarized with mean, SD and a 2,000-draw bootstrap 95% interval (seed 42 for the bootstrap only).
4. **Meal-scenario robustness.** Three held-out perturbations of the same meal schedule: `meal_timing_shift`, `missed_meal` and `late_snack`. No physiological parameter is changed; the simulator remains simglucose 0.2.11.

## Decision rules fixed in advance

- At each threshold, rank the models by AUPRC and separately by downstream TBR<70 reduction. Compare ranks rather than only comparing point estimates.
- The "prediction–utility discordance" claim is **robust** only if the AUPRC-best model is never the utility-best model across all five thresholds. If the ordering reverses at any threshold, the finding must be reported as threshold-dependent, not robust.
- A forecaster is not described as better than another unless its across-seed bootstrap intervals are reported and the comparison is directionally consistent.
- The deliberately aggressive controller remains a stress arm; the standard basal-bolus controller remains the clinical reference. Any TBR improvement is relative to the aggressive arm only.
- All outputs remain in-silico methodological evidence. No clinical efficacy, device-safety or regulatory claim is permitted.

## Reproducibility

- Command (serial, memory-safe default): run each stage separately so a failure in one stage does not discard earlier results:
  `python scripts/run_extended_benchmark.py --stage thresholds --workers 1 --hours 24`, then `--stage seeds`, then `--stage scenarios`.
  On a 16 GB Windows host a 6-worker `ProcessPoolExecutor` raised `MemoryError` and `BrokenProcessPool`:
  each spawn worker loads the full numpy/pandas/sklearn/simglucose stack. Serial execution is slower but deterministic and memory-safe; `--workers 2` is the supported maximum for hosts with ample free memory.
- Paired visual trace: `python scripts/plot_trace_comparison.py` (reads saved traces; no re-simulation).
- Every stage writes its own manifest and a separate result CSV set under `results/aid_extended/`.
- The original primary results in `results/aid/` are not overwritten.
