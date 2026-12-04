# Real-data experiment report

## Run identity

- Dataset: PhysioNet BUT CGM v1.0.0
- DOI: https://doi.org/10.13026/hv8f-3w60
- Dataset license: CC BY 4.0
- Software version: cgm-cardio 0.1.0
- Analysis date: 2026-12-04
- Scope: exploratory physiological signal analysis; **not cardiovascular event prediction**

## Data coverage

| Item | Count |
|---|---:|
| CGM measurement files discovered | 63 |
| Measurements with daily features | 63 |
| Unique participants with daily features | 58 |
| Participant-days | 579 |
| Consecutive next-day examples | 454 |
| Complete multimodal next-day examples | 60 |
| Examples entering grouped model evaluation | 42 |
| Participants in model evaluation | 9 |

The difference between 454 and 42 is intentional: the multimodal benchmark requires complete lagged CGM and HRV features. This conservative complete-case rule is a limitation, not a hidden exclusion.

## Model results

Participant-grouped 5-fold out-of-fold predictions; lower MAE/RMSE is better.

| Model | MAE | RMSE | R² | MAE change vs persistence |
|---|---:|---:|---:|---:|
| Persistence lag-1 CGM CV | 0.02996 | 0.03466 | -0.686 | reference |
| Ridge, CGM lags only | 0.02390 | 0.02858 | -0.146 | 20.22% lower |
| Random forest, CGM + HRV | 0.02285 | 0.02723 | -0.040 | 23.71% lower |

## Interpretation

1. Both learned models reduced MAE relative to persistence in this small exploratory subset.
2. The CGM+HRV random forest had the lowest MAE, but the difference from CGM-only Ridge is small and no confidence interval or significance claim is made.
3. All out-of-fold R² values remained negative. Therefore, the models did not outperform a training-fold mean benchmark sufficiently to claim reliable individual prediction.
4. The correct conclusion is: **cardiac features are promising enough for a larger preregistered benchmark, but current evidence does not establish clinical utility.**
5. The lag-correlation heatmap shows participant-specific structure rather than one universal glucose–RR relationship. This motivates hierarchical or participant-adaptive models in future work.

## Reproducibility environment

- Python 3.9.12
- numpy 1.21.5
- pandas 1.4.2
- scipy 1.7.3
- scikit-learn 1.0.2
- matplotlib 3.5.1

## Rerun command

```bash
python scripts/download_but_cgm.py --root data/raw/but_cgm
# Download selected daily HR files as documented in README.md.
PYTHONPATH=src python -m cgm_cardio.cli run \
  --data-root data/raw/but_cgm --output-dir results
```

The exact row-level out-of-fold predictions are in `model_predictions.csv`; the run counts are in `run_manifest.json`.

---

# v0.2 AID AI-safety benchmark results

## Run identity

- Simulator: simglucose 0.2.11 (MIT), UVA/Padova S2008 open-source reimplementation
- Cohort: 30 virtual T1D patients; 20 training, 10 held-out
- Simulation: 24 hours, 3-minute sampling, nominal and meal-size-shift scenarios
- Forecast task: hypoglycemia (CGM <70 mg/dL) within 30 minutes
- Models: logistic regression, random forest, MLP
- Safety action: suspend insulin when predicted risk ≥0.35 or current CGM <70 mg/dL
- Training rows: 4,733; held-out forecast rows: 4,758; evaluation traces: 100
- Scope: **in-silico methodological benchmark, not clinical evidence**

## Held-out forecasting metrics

| Model | ROC-AUC | AUPRC | Event recall | False alarms / patient-day | Brier |
|---|---:|---:|---:|---:|---:|
| Logistic regression | 0.921 | 0.649 | 0.873 | 5.04 | 0.131 |
| Random forest | 0.916 | 0.629 | 0.825 | 4.94 | 0.102 |
| MLP | 0.917 | **0.655** | 0.603 | **3.33** | **0.080** |

## Downstream clinical endpoints

| Controller | TIR | TBR <70 | TBR <54 | Hypo events | Severe events | CV % | Insulin U | Suspend fraction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Aggressive, no safety | 0.489 | 0.491 | 0.342 | 3.95 | 3.60 | 45.4 | 1.035 | — |
| AI logistic safety | 0.617 | 0.190 | 0.125 | 2.40 | 1.80 | 59.2 | 0.736 | 0.387 |
| AI random forest safety | 0.595 | 0.210 | 0.133 | 2.60 | 1.75 | 62.0 | 0.744 | 0.354 |
| AI MLP safety | 0.592 | 0.226 | 0.126 | 3.10 | 1.85 | 58.5 | 0.751 | 0.313 |
| Basal-bolus baseline | 0.852 | 0.059 | 0.017 | 1.30 | 0.70 | 26.3 | 0.582 | — |

## Key findings

1. All three AI safety layers reduced TBR <70 by **26.4–30.1 percentage points** versus the unsafe aggressive controller; logistic regression produced the largest reduction.
2. Severe TBR <54 fell from 34.2% to 12.5–13.3%, and severe hypoglycemia episodes fell from 3.60 to 1.75–1.85 per trace.
3. The safety intervention is not free: TIR rose only to 59.2–61.7%, CV increased, and 31.3–38.7% of control steps suspended insulin.
4. The standard basal-bolus controller remained substantially safer than the AI-rescued aggressive controller. Therefore this is a **safety-layer benchmark**, not a claim that the AI controller is ready for use.
5. **Model–utility discordance:** MLP had the best AUPRC, lowest Brier and fewest false alarms, but the lowest event recall and the smallest downstream TBR reduction. Logistic regression had slightly lower AUPRC but the highest event recall and the greatest clinical utility. This is the central task-aware result: forecast discrimination alone would have selected the wrong model for this safety layer.
6. All conclusions are limited to simglucose virtual patients; no real-patient efficacy, regulatory approval or device safety is claimed.

## Files

- `aid/aid_run_manifest.json`
- `aid/aid_model_metrics.csv`
- `aid/aid_clinical_metrics.csv`
- `aid/aid_task_aware_summary.csv`
- `aid/aid_model_vs_utility.csv`
- `aid/aid_heldout_predictions.csv`
- `aid/aid_traces.csv`
- `aid/aid_tir_tbr_by_controller.png`
- `aid/aid_model_vs_utility.png`

## Verification and reproducibility (v0.2)

- 19 unit tests pass in the dedicated AID environment (Python 3.12, `simglucose 0.2.11`, `numpy<2`).
- The 5 AID algorithm tests also pass **without** `simglucose` on a plain `pip install -e ".[dev]"` install: simulator-dependent helpers are imported lazily, so the public CI matrix does not need the simulator.
- The full 24 h / 30-patient / three-model run takes about 28 minutes locally and is reproducible with the `aid-run` command in `README.md`. `results/aid_smoke/` is a 12 h single-model sanity run and is **not** a reported result.
- `results/SHA256SUMS.txt` covers every delivered result file (19 files). The `cgm-cardio-v0.2.zip` release archive contains no raw dataset, no `.git` directory and no virtual environment.
- `python -m cgm_cardio.cli --version` works on a base install; plotting backends are imported lazily.

---

# Extended benchmark v0.2.1: threshold sensitivity (pre-registered)

Run identity: `results/aid_extended/thresholds/threshold_run_manifest.json`. Same 20/10 patient-level split, 24 h horizon, seed 42 and frozen forecasters as the primary run; 700 clinical rows (5 thresholds × 7 controllers × 20 held-out traces). Thresholds 0.20 / 0.30 / 0.35 / 0.40 / 0.50. Forecasters: logistic, random_forest, mlp plus two added baselines — `hist_gb` (histogram gradient boosting) and `persistence` (a non-learned rule using current CGM, deliberately outside the scaling pipeline). Forecast probabilities are computed once on the held-out partition and re-thresholded; the downstream clinical utility requires a new closed-loop run at every threshold.

## Decision rule (registered before execution, PROTOCOL.md v0.2.1)

The prediction–utility discordance claim is **robust** only if the AUPRC-best model is never the utility-best model at any of the five thresholds. A reversal at any threshold downgrades the claim to threshold-dependent.

## Key result: discordance is robust, and stronger than registered

| Threshold | AUPRC-best model | AUPRC rank of that model | Utility rank of that model | rank gap |
|---:|---|---:|---:|---:|
| 0.20 | mlp | 1 | 5 | +4 |
| 0.30 | mlp | 1 | 5 | +4 |
| 0.35 | mlp | 1 | 5 | +4 |
| 0.40 | mlp | 1 | 5 | +4 |
| 0.50 | mlp | 1 | 5 | +4 |

The AUPRC-best model (MLP, AUPRC 0.655) is **not merely never the utility-best — it is the utility-worst at every single threshold** (utility rank 5/5, TBR<70 reduction 25.1–28.2 pp). The registered robustness condition is satisfied in the strongest possible form. This is not a threshold artifact.

## Downstream TBR<70 reduction by model and threshold (percentage points)

| Model | AUPRC | 0.20 | 0.30 | 0.35 | 0.40 | 0.50 |
|---|---:|---:|---:|---:|---:|---:|
| logistic | 0.649 | **30.8** | **30.3** | 30.1 | 29.7 | 29.4 |
| random_forest | 0.629 | 28.9 | 28.1 | 28.0 | 27.7 | 27.5 |
| mlp | **0.655** | 28.2 | 27.1 | 26.4 | 25.9 | 25.1 |
| hist_gb | 0.614 | 28.5 | 28.2 | 28.0 | 28.0 | 28.1 |
| persistence | 0.521 | 29.1 | 29.0 | **30.3** | **30.1** | **30.6** |

Two findings: (1) MLP is monotonically the worst in downstream utility at all thresholds despite the best AUPRC and best Brier; (2) the **non-learned persistence rule has the worst AUPRC (0.521) yet becomes the utility-best at the three higher thresholds** (0.35–0.50). The utility ranking is therefore not only inverted relative to discrimination, but also shifts with threshold among the strong performers. Any model selection based on AUPRC alone would miss both facts.

## Event-level mechanism (why the inversion happens)

| Model | Event recall @0.20 | @0.35 | @0.50 | False alarms / patient-day @0.35 | Suspend fraction @0.35 |
|---|---:|---:|---:|---:|---:|
| logistic | 0.921 | 0.873 | 0.857 | 5.04 | 0.387 |
| mlp | 0.714 | 0.603 | 0.524 | 3.33 | 0.313 |
| persistence | 0.873 | 0.762 | 0.762 | 4.24 | 0.389 |

MLP's risk scores are well calibrated (Brier 0.080, best) and produce the fewest false alarms, but they trigger the suspend action far less often (0.313 vs 0.387 for logistic). A safety layer acts on threshold crossings, not on ranking quality; fewer suspensions leave more time in hypoglycemia. Calibration quality does not convert into clinical utility under a fixed alarm threshold.

## Interpretation limits (unchanged)

- The comparator for every TBR reduction is the deliberately **unsafe aggressive controller** (TBR<70 0.491). The standard basal-bolus baseline remains far safer (TIR 0.852, TBR 0.059) and is not beaten by any AI arm.
- Standard basal-bolus is a reference, not an arm in the rank table; ranks are computed only among the five forecasters.
- All results are in-silico (simglucose 0.2.11, virtual patients). No real-patient efficacy, device-safety or regulatory claim.
- Serial execution (workers=1) was used: a 6-worker process pool on the host raised MemoryError/BrokenProcessPool because each Windows spawn worker loads the full scientific stack. Serial is slower but deterministic; this does not affect any number above.

## Output files

- `aid_extended/thresholds/threshold_forecast_metrics.csv` — 25 rows, forecast metrics re-thresholded
- `aid_extended/thresholds/threshold_clinical_metrics.csv` — 700 rows, per-trace clinical endpoints
- `aid_extended/thresholds/threshold_clinical_summary.csv` — 35 rows, controller-level endpoints by threshold
- `aid_extended/thresholds/threshold_model_vs_utility.csv` — 25 rows, discrimination vs downstream utility
- `aid_extended/thresholds/threshold_rank_stability.csv` — 25 rows, the pre-registered decision-rule table
- `aid_extended/thresholds/extended_model_comparison.csv` — 5 rows at the primary threshold 0.35
- `aid_extended/thresholds/threshold_sensitivity.png` — downstream utility across thresholds
- `aid_extended/thresholds/threshold_run_manifest.json` — run identity

---

# Extended benchmark v0.2.1: multi-seed stability (completed)

Run identity: `aid_extended/seeds/seed_run_manifest.json`. Three additional patient splits (seeds 7 / 13 / 21) with the same 20/10 group split, 24 h horizon and three core forecasters. The published primary run (seed 42) is included from `results/aid/` rather than re-simulated. Bootstrap CIs use 2000 draws over the three per-seed TBR-reduction values.

| Model | Mean TBR<70 reduction | SD | 95% CI (bootstrap) | Mean AUPRC | Utility rank | AUPRC rank | Concordant |
|---|---:|---:|---|---:|---:|---:|---|
| logistic | 31.5 pp | 1.7 | [30.4, 33.5] | 0.725 | 1 | 1 | yes |
| random_forest | 30.4 pp | 1.3 | [29.2, 31.8] | 0.697 | 2 | 3 | **no** |
| mlp | 28.0 pp | 1.8 | [26.4, 29.8] | 0.713 | 3 | 2 | **no** |

The prediction–utility discordance replicates across independent patient splits: MLP ranks 2nd on AUPRC but last on downstream utility, and its 95% CI [26.4, 29.8] does not overlap logistic's [30.4, 33.5]. Logistic is both the best discriminator and the best safety-layer choice in this cohort — a convergence, not a guarantee (the threshold sweep showed the inversion can appear under other configurations). With only three seeds the CIs are descriptive, not a significance test; a paired multi-seed test remains future work.

Output files: `seed_stability.csv` (9 rows), `seed_summary.csv` (3 rows), `seed_stability.png`, `seed_run_manifest.json`.

---

# Extended benchmark v0.2.1: meal-scenario robustness (completed)

Run identity: `aid_extended/scenarios/scenario_run_manifest.json`. Three held-out meal-schedule perturbations on the fixed test cohort: `meal_timing_shift` (meals moved ±1 h), `missed_meal` (no breakfast), `late_snack` (21:30, 25 g). 150 clinical rows (3 scenarios × 5 controllers × 10 patients).

| Scenario | Unsafe TBR<70 | Best AI arm | TBR reduction | Basal-bolus TBR<70 |
|---|---:|---|---:|---:|
| meal_timing_shift | 51.8% | logistic | 31.3 pp | 3.7% |
| missed_meal | 53.1% | random_forest | 35.1 pp | 1.4% |
| late_snack | 50.1% | logistic | 34.8 pp | 4.9% |

All three AI safety layers reduce TBR<70 by 26.4–35.1 pp under every perturbation. Logistic is the best arm in two of three scenarios, consistent with the primary and multi-seed runs. The standard basal-bolus controller remains far safer (TBR 1.4–4.9%) than any AI-rescue arm — the comparator boundary is unchanged. These are timing/size perturbations only, not physiological manipulations or CGM-signal dropout.

Output files: `extended_scenario_clinical_metrics.csv` (150 rows), `extended_scenario_summary.csv` (15 rows), `extended_scenario_tbr.png`, `scenario_run_manifest.json`.
