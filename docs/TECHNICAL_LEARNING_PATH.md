# Technical capability evidence map

The goal is not to become a algorithm engineer by title. The goal is to demonstrate that you can specify, inspect, challenge and reproduce technical work—and leave evidence that others can verify.

| Capability | Concrete artifact | What you should be able to explain |
|---|---|---|
| Time-series alignment | `alignment.py` + tests | Clock drift, timezone mismatch, resampling, interpolation and missingness provenance |
| Clinical metric semantics | `features.py` + tests | mmol/L units, TIR/TAR/TBR fractions, CV, GRADE, SDNN/RMSSD/pNN50 and their limits |
| Data-quality governance | `io.py`, `pipeline.py`, data card | Why thresholds are pre-specified, how artifacts are removed, why raw data stay out of Git |
| Leakage prevention | `models.py` + tests | Participant-grouped CV, repeated measurements, fold-local imputation/scaling |
| Baseline selection | `models.py`, protocol | Why persistence is mandatory and why MAE/R² must both be reported |
| Reproducibility | manifest, pinned dataset version, CI | How another person reruns the exact analysis and audits row-level predictions |
| Scientific communication | protocol, paper outline | Negative results, scope boundary, exploratory versus clinical claims |

## Self-check before calling this a technical strength

You should be able to answer without notes:

1. Why can two CGM devices recording every five minutes still fail to align?
2. Why is forward-filling a long gap different from interpolating a short internal gap?
3. Why can a model have lower MAE but still be clinically useless?
4. Why must repeated measurements from one participant stay in the same fold?
5. Why is negative out-of-fold R² a warning even when MAE improves over persistence?
6. What additional data are required before using the words “myocardial infarction prediction”?
7. What would a reviewer check first in your GitHub repository?

## Next technical increments

1. Add calibration plots and fold-level confidence intervals.
2. Add nested participant-grouped cross-validation for model selection.
3. Add a baseline using only demographic/activity variables.
4. Add signal-quality sensitivity analyses rather than one fixed threshold.
5. Reproduce the pipeline in a clean environment and archive a release with Zenodo.
6. Submit the alignment utility as a focused external pull request.

---

## AID capability map (v0.2)

| Capability | Concrete artifact | What you should be able to explain |
|---|---|---|
| Closed-loop control | `controllers.py`, `simulation.py` | CGM sensor → controller → pump → patient feedback; basal vs bolus; why a hypo-prone controller is useful for stress testing |
| Clinical endpoint semantics | `metrics.py` | TIR/TBR/TAR thresholds, level 1/2 hypoglycemia, CV target, event duration and why TBR matters more than mean glucose |
| Forecast-to-action translation | `safety.py`, `AISafeController` | Label horizon, event onset, alarm burden, threshold trade-off and why AUROC is not a clinical endpoint |
| Patient-level generalization | train/test split in `benchmark.py` | Why virtual-patient leakage is as dangerous as real-patient leakage |
| In-silico evidence hierarchy | data card and protocol | FDA acceptance of S2008 vs open-source reimplementation; why simulation cannot replace a clinical trial |
| Medical AI governance | scope notes in README and paper outline | No device claim, no treatment recommendation, no patient data, no overstatement of simulation results |

## Additional self-check questions

1. Why can a forecaster with high AUROC fail to reduce TBR?
2. What is the difference between point-wise RMSE and event-level false alarms per patient-day?
3. Why must the safety model be frozen before closed-loop evaluation?
4. What would change if the simulator's hypoglycemia counterregulation were inaccurate?
5. Which additional evidence would a regulator require before real-patient use?
6. Why is a deliberately unsafe controller a legitimate benchmark arm?
7. How would you explain "in-silico methodological benchmark" to a clinician without overclaiming?
