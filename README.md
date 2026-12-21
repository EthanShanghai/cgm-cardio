# cgm-cardio

**Reproducible CGM analysis and task-aware AI safety benchmarks for automated insulin delivery.**

`cgm-cardio` is an open-source research platform with two connected modules:

1. **Signal module (v0.1):** CGM–cardiac time alignment, feature extraction and leakage-aware exploratory prediction on [PhysioNet BUT CGM v1.0.0](https://doi.org/10.13026/hv8f-3w60).
2. **AID module (v0.2, flagship):** an in-silico benchmark for AI hypoglycemia safety layers in automated insulin delivery, using [simglucose 0.2.11](https://pypi.org/project/simglucose/0.2.11/) — an MIT-licensed Python implementation of the UVA/Padova 2008 T1D simulator. The original S2008 simulator was accepted by the FDA in 2008 as a substitute for certain preclinical closed-loop algorithm tests.

> **Scope boundary:** this is methodological, in-silico research. It is not a clinical trial, not a regulatory submission, not a medical device, and not evidence of real-patient safety. No myocardial infarction, stroke or cardiovascular-death prediction is claimed.

## Why v0.2 exists

A CGM–HRV correlation pipeline is useful but small: it does not touch insulin dosing, closed-loop control or clinical endpoints. The upgraded project asks a more valuable question:

> Does a glucose forecaster that looks good by AUROC/AUPRC actually reduce hypoglycemia exposure when embedded as an insulin-suspension safety layer?

This is a **task-aware evaluation** problem. Recent work shows that aggregate forecast accuracy can hide dangerous failures in post-bolus or high-insulin-on-board states. Our benchmark tests the downstream clinical utility of the model, not only its prediction error.

**Headline in-silico result:** across 30 virtual patients, three AI safety layers reduced TBR <70 mg/dL by 26.4–30.1 percentage points versus an unsafe controller. The MLP had the best AUPRC but the lowest event recall and the smallest downstream TBR reduction — a concrete example of prediction–utility discordance. See `results/RESULTS.md`.

## What is implemented

### Signal module

- General CGM–cardiac alignment utility with timezone checks, short-gap interpolation and explicit provenance.
- BUT CGM adapter, ECG-derived beat/RR adapter, artifact rules and daily quality thresholds.
- CGM metrics: mean, SD, CV, TIR/TAR/TBR, GRADE, IQR, min/max.
- HRV metrics: mean HR, SDNN, RMSSD, pNN50.
- Within-participant lag correlations and next-day glucose CV prediction.
- Participant-grouped out-of-fold evaluation against a persistence baseline.

### AID module

- Deterministic 30-virtual-patient cohort simulation with meal-size and meal-timing scenarios.
- Basal-bolus and deliberately hypo-prone controller baselines.
- 30-minute hypoglycemia forecasting with logistic regression, random forest and MLP.
- An AI safety layer that suspends insulin when predicted risk exceeds a threshold.
- Patient-level train/test split; the forecaster never sees held-out patients during training.
- Clinical endpoints based on the 2019 international consensus: TIR 70–180, TBR <70/<54, TAR >180/>250, CV ≤36%.
- Task-aware event metrics: event recall and false alarms per patient-day.
- Downstream utility: TBR/TIR change, hypoglycemia events, insulin delivery and suspension fraction.
- Unit tests, run manifests, row-level predictions and reproducible figures.

## Install

Base signal module:

```bash
python -m pip install -e ".[dev]"
pytest
```

AID module requires a separate environment because `simglucose 0.2.11` pins `gym==0.9.4` and needs `numpy<2`:

```bash
uv venv .venv-aid --python 3.12
uv pip install --python .venv-aid/Scripts/python.exe setuptools==68.2.2 wheel
uv pip install --python .venv-aid/Scripts/python.exe --no-build-isolation \
  "numpy<2" pandas scipy scikit-learn matplotlib pytest simglucose==0.2.11
PYTHONPATH=src .venv-aid/Scripts/python.exe -m pytest
```

## Run the signal pipeline

```bash
python scripts/download_but_cgm.py --root data/raw/but_cgm
cgm-cardio run --data-root data/raw/but_cgm --output-dir results
```

## Run the AID benchmark

```bash
PYTHONPATH=src MPLBACKEND=Agg .venv-aid/Scripts/python.exe -m cgm_cardio.cli aid-run \
  --output-dir results/aid \
  --train-scenarios nominal \
  --test-scenarios nominal meal_size_shift \
  --models logistic random_forest mlp
```

Key outputs:

| File | Purpose |
|---|---|
| `aid_run_manifest.json` | Simulator, cohort, split, scenarios, seed and scope |
| `aid_model_metrics.csv` | Held-out AUROC/AUPRC, event recall, false alarms/day |
| `aid_clinical_metrics.csv` | Per-trace TIR/TBR/TAR/CV, hypo events and insulin |
| `aid_task_aware_summary.csv` | Controller-level clinical endpoints |
| `aid_model_vs_utility.csv` | Forecast quality vs downstream TBR reduction |
| `aid_heldout_predictions.csv` | Auditable row-level held-out predictions |
| `aid_traces.csv` | Full simulated CGM/insulin/meal traces |
| `*.png` | Clinical endpoint and model-utility figures |

### Submission-oriented extended experiments

Four pre-registered robustness checks extend the primary run without overwriting it:

```bash
# Install the simulator extra first: pip install -e ".[aid]"
# Serial by default: each Windows worker loads the full scientific stack,
# so a large process pool can exhaust memory. Run stages independently so a
# failure in one stage does not discard completed results.
for STAGE in thresholds seeds scenarios; do
  PYTHONPATH=src MPLBACKEND=Agg python \
    scripts/run_extended_benchmark.py --stage $STAGE --workers 1 --hours 24
done

# Paired 24 h CGM/insulin trace from saved results; no re-simulation.
PYTHONPATH=src MPLBACKEND=Agg python \
  scripts/plot_trace_comparison.py
```

All three stages are complete in this release; their results are in `results/aid_extended/`.
The multi-seed stage checkpoints after every seed, and the scenario stage after every
scenario, so an interruption cannot discard completed simulation work.

| Stage | Output directory | What it tests |
|---|---|---|
| `thresholds` | `results/aid_extended/thresholds/` | Alarm thresholds 0.20–0.50 plus `hist_gb` and a non-learned `persistence` baseline; rank stability of AUPRC vs downstream utility |
| `seeds` | `results/aid_extended/seeds/` | Seeds 7/13/21 added to primary 42, with bootstrap 95% intervals |
| `scenarios` | `results/aid_extended/scenarios/` | Meal-timing shift, missed meal and late snack |
| trace figure | `results/aid_trace_comparison.png` | Paired unsafe vs AI-safety CGM and insulin traces |

The analysis choices are registered in `docs/PROTOCOL.md` (`Extended benchmark protocol v0.2.1`) before execution.

## Methodological rules

1. Forecaster training uses only training-partition virtual patients.
2. Labels are future hypoglycemia within 30 minutes; features use only current/past CGM, insulin, meal and clock time.
3. The held-out forecast set comes from the unsafe-controller traces of separate test patients.
4. The safety layer is frozen during closed-loop evaluation; no test outcomes are used to retune it.
5. Prediction quality and clinical utility are reported separately.
6. All clinical claims are limited to in-silico results.

See [protocol](docs/PROTOCOL.md), [data card](docs/DATA_CARD.md) and [publication strategy & paper outline](docs/PAPER_OUTLINE.md).

## Contribution route

- One-page external evidence card: [docs/EVIDENCE_CARD.md](docs/EVIDENCE_CARD.md)
- Plain-language glossary for non-specialist readers: [docs/GLOSSARY.md](docs/GLOSSARY.md)
- External contribution package: [docs/EXTERNAL_PR.md](docs/EXTERNAL_PR.md)
- Public evidence status: [docs/PUBLIC_EVIDENCE.md](docs/PUBLIC_EVIDENCE.md)
- Technical capability map: [docs/TECHNICAL_LEARNING_PATH.md](docs/TECHNICAL_LEARNING_PATH.md)
- Issues and pull requests should contain no patient-level or identifiable data.

## Preprint draft

`paper/main.tex` + `paper/refs.bib` contain a complete English preprint draft titled *Does better hypoglycemia forecasting improve closed-loop safety? An in-silico benchmark of model selection for a predictive low-glucose suspend layer*. It reports the primary run plus all three extended experiments (threshold sweep, multi-seed bootstrap, meal perturbations), explicitly cites arXiv:2605.00645 as complementary controller-side evidence, and includes a full AI usage disclosure. `paper/preview.html` is a self-contained reading version with the figures inlined from `results/`.

Status: **draft, not submitted, not peer reviewed.** Author name, affiliation, corresponding email and ORCID are filled in `main.tex` and `CITATION.cff` (Hu Jianping, ORCID 0009-0002-8163-5237, hujpsh@163.com) and published on this repository's `main` branch. No local TeX compiler is required: Overleaf compiles the source for free. Subjects proposed: cs.LG + q-bio.QM.

## Citation

- BUT CGM: Šaclová et al. (2026), PhysioNet, DOI [10.13026/hv8f-3w60](https://doi.org/10.13026/hv8f-3w60).
- simglucose: Xie, J. *simglucose v0.2.1* (2018); package version 0.2.11, MIT license.
- UVA/Padova S2008: Visentin et al., *Diabetes Technology & Therapeutics* (2014), PMID 24571584.
- GluPredKit: Wolff et al., *JOSS* (2024), DOI [10.21105/joss.06904](https://doi.org/10.21105/joss.06904).
- Software: cite the repository release/Zenodo DOI once archived. Until then, record the exact commit SHA.

## License

Code: MIT. BUT CGM dataset: CC BY 4.0. simglucose: MIT. Dataset and simulator terms continue to apply to derived data.
