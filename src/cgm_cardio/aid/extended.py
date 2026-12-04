"""Extended, submission-oriented experiments for the AID safety benchmark.

Three stages share one training cohort and one held-out unsafe cohort:

1. threshold + strong-baseline sweep (the main robustness requirement);
2. multi-seed stability with bootstrap confidence intervals;
3. meal-scenario robustness.

All simulations stay in-silico. Patient-level splits and frozen forecasters are
preserved exactly as in the main benchmark.
"""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from .common import SAMPLE_TIME_MIN, _metrics_row, _split_patients
from .metrics import clinical_metrics, event_level_metrics
from .safety import build_training_table, evaluate_safety_models, fit_safety_models
from .scenarios import ROBUSTNESS_SCENARIOS


def _simulator_deps():
    """Import simulator-only helpers on demand (they require ``simglucose``)."""
    from simglucose.controller.basal_bolus_ctrller import BBController

    from .controllers import AggressiveBBController, AISafeController
    from .simulation import run_cohort, run_one

    return BBController, AggressiveBBController, AISafeController, run_cohort, run_one

SAMPLE_TIME_MIN = 3.0
BASE_SCENARIOS = ("nominal", "meal_size_shift")
DEFAULT_THRESHOLDS = (0.20, 0.30, 0.35, 0.40, 0.50)
DEFAULT_MODELS = ("logistic", "random_forest", "mlp", "hist_gb", "persistence")
CORE_MODELS = ("logistic", "random_forest", "mlp")


def _simulate_one(payload: dict) -> dict:
    """Picklable worker used by ProcessPoolExecutor."""
    patient = payload["patient"]
    scenario = payload["scenario"]
    seed = payload["seed"]
    index = payload["index"]
    spec = payload["spec"]
    models = payload["models"]
    threshold = payload["threshold"]
    hours = payload["hours"]

    BBController, AggressiveBBController, AISafeController, _, run_one = _simulator_deps()
    if spec["kind"] == "aggressive":
        factory = AggressiveBBController
    elif spec["kind"] == "bb":
        factory = BBController
    elif spec["kind"] == "ai":
        model = models[spec["model"]]
        factory = lambda model=model, threshold=threshold: AISafeController(
            AggressiveBBController(), model, threshold=threshold
        )
    else:
        raise ValueError(f"Unknown controller spec: {spec}")

    trace, controller = run_one(
        patient, scenario, seed, factory,
        hours=hours, patient_index=index, controller_name=spec["name"],
    )
    return _metrics_row(trace, controller)


def _simulate_trace(payload: dict) -> pd.DataFrame:
    """Worker that returns a full trace for feature-table construction."""
    spec = payload["spec"]
    models = payload["models"]
    threshold = payload["threshold"]
    BBController, AggressiveBBController, AISafeController, _, run_one = _simulator_deps()
    if spec["kind"] == "aggressive":
        factory = AggressiveBBController
    elif spec["kind"] == "bb":
        factory = BBController
    else:
        model = models[spec["model"]]
        factory = lambda model=model, threshold=threshold: AISafeController(
            AggressiveBBController(), model, threshold=threshold
        )
    trace, _ = run_one(
        payload["patient"], payload["scenario"], payload["seed"], factory,
        hours=payload["hours"], patient_index=payload["index"],
        controller_name=spec["name"],
    )
    return trace


def _payloads(
    patients: list[str], scenarios: list[str], seed: int, spec: dict,
    models: dict, threshold: float, hours: float,
) -> list[dict]:
    return [
        {
            "patient": patient, "scenario": scenario, "seed": seed, "index": index,
            "spec": spec, "models": models, "threshold": threshold, "hours": hours,
        }
        for scenario in scenarios
        for index, patient in enumerate(patients)
    ]


def _parallel_traces(
    patients: list[str],
    scenarios: list[str],
    seed: int,
    spec: dict,
    models: dict,
    threshold: float,
    hours: float,
    workers: int,
) -> list[pd.DataFrame]:
    """Run simulations.

    Serial execution is the default: each worker process on Windows must load
    the full scientific stack (numpy/pandas/sklearn/simglucose), and a pool of
    6 workers OOM'd on a 16 GB host with limited free memory.  Serial is slower
    but memory-safe and deterministic; ``workers`` is kept for API compatibility
    and only enables a small pool when explicitly requested.
    """
    payloads = _payloads(patients, scenarios, seed, spec, models, threshold, hours)
    if workers <= 1:
        return [_simulate_trace(payload) for payload in payloads]
    with ProcessPoolExecutor(max_workers=min(workers, 2)) as pool:
        return list(pool.map(_simulate_trace, payloads))


def _parallel_rows(
    patients: list[str],
    scenarios: list[str],
    seed: int,
    spec: dict,
    models: dict,
    threshold: float,
    hours: float,
    workers: int,
) -> list[dict]:
    payloads = _payloads(patients, scenarios, seed, spec, models, threshold, hours)
    if workers <= 1:
        return [_simulate_one(payload) for payload in payloads]
    with ProcessPoolExecutor(max_workers=min(workers, 2)) as pool:
        return list(pool.map(_simulate_one, payloads))


def _summarize(rows: list[dict]) -> pd.DataFrame:
    clinical = pd.DataFrame(rows)
    summary = clinical.groupby("controller").agg({
        "tir": "mean", "tbr_70": "mean", "tbr_54": "mean",
        "hypo_events_70": "mean", "severe_hypo_events_54": "mean",
        "cv_percent": "mean", "total_insulin_u": "mean",
        "safety_suspend_fraction": "mean", "mean_predicted_risk": "mean",
    }).reset_index()
    unsafe = summary.loc[summary["controller"] == "aggressive_no_safety"].iloc[0]
    summary["delta_tbr_70_vs_aggressive"] = unsafe["tbr_70"] - summary["tbr_70"]
    summary["delta_tir_vs_aggressive"] = summary["tir"] - unsafe["tir"]
    return summary


def _bootstrap_ci(values: np.ndarray, n_boot: int = 2000, seed: int = 42) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    draws = rng.choice(np.asarray(values, dtype=float), size=(n_boot, len(values)), replace=True)
    means = draws.mean(axis=1)
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))


def _fit_shared(
    seed: int, hours: float, model_names: tuple[str, ...], scenarios: tuple[str, ...] = BASE_SCENARIOS,
    with_heldout: bool = True, workers: int = 1,
):
    train_patients, test_patients = _split_patients(seed)
    train_traces = _parallel_traces(
        train_patients, ["nominal"], seed,
        {"kind": "aggressive", "name": "aggressive_train"}, {}, 0.35, hours, workers,
    )
    training_table = build_training_table(train_traces)
    models = fit_safety_models(training_table, model_names=model_names)
    if not with_heldout:
        return train_patients, test_patients, training_table, models, None, []
    unsafe_traces = _parallel_traces(
        test_patients, list(scenarios), seed,
        {"kind": "aggressive", "name": "aggressive_no_safety"}, {}, 0.35, hours, workers,
    )
    heldout_table = build_training_table(unsafe_traces)
    unsafe_rows = [_metrics_row(trace, None) for trace in unsafe_traces]
    return train_patients, test_patients, training_table, models, heldout_table, unsafe_rows


def run_threshold_sweep(
    output_dir: str | Path,
    seed: int = 42,
    hours: float = 24.0,
    workers: int = 6,
    thresholds: tuple[float, ...] = DEFAULT_THRESHOLDS,
    model_names: tuple[str, ...] = DEFAULT_MODELS,
) -> dict:
    """Threshold sensitivity plus non-learned / gradient-boosted baselines."""
    import matplotlib.pyplot as plt

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    _, test_patients, training_table, models, heldout_table, unsafe_rows = _fit_shared(
        seed, hours, model_names, workers=workers
    )

    # Forecast metrics depend on the threshold, but not on any new simulation:
    # risk probabilities are computed once and re-thresholded.
    _, predictions = evaluate_safety_models(models, heldout_table, threshold=0.35)
    auc_rows = []
    for model in model_names:
        probability = predictions[f"risk_{model}"].to_numpy(dtype=float)
        from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

        auc_rows.append({
            "model": model,
            "roc_auc": float(roc_auc_score(heldout_table["label"], probability)),
            "auprc": float(average_precision_score(heldout_table["label"], probability)),
            "brier": float(brier_score_loss(heldout_table["label"], probability)),
        })
    auc_table = pd.DataFrame(auc_rows)

    forecast_rows = []
    for threshold in thresholds:
        for _, auc in auc_table.iterrows():
            model = auc["model"]
            metrics = event_level_metrics(
                predictions, probability_col=f"risk_{model}", label_col="label",
                trace_col="trace_id", threshold=threshold,
            )
            forecast_rows.append({
                "threshold": threshold, "model": model,
                "roc_auc": auc["roc_auc"], "auprc": auc["auprc"], "brier": auc["brier"],
                **metrics,
            })
    forecast = pd.DataFrame(forecast_rows)
    forecast.to_csv(output_dir / "threshold_forecast_metrics.csv", index=False)

    bb_rows = _parallel_rows(
        test_patients, list(BASE_SCENARIOS), seed,
        {"kind": "bb", "name": "bb_baseline"}, models, 0.35, hours, workers,
    )

    clinical_rows, summary_rows, utility_rows = [], [], []
    for threshold in thresholds:
        rows = list(unsafe_rows) + list(bb_rows)
        for model in model_names:
            rows.extend(_parallel_rows(
                test_patients, list(BASE_SCENARIOS), seed,
                {"kind": "ai", "model": model, "name": f"ai_{model}"},
                models, threshold, hours, workers,
            ))
        frame = pd.DataFrame(rows)
        frame.insert(0, "threshold", threshold)
        clinical_rows.extend(frame.to_dict("records"))
        summary = _summarize(rows)
        summary.insert(0, "threshold", threshold)
        summary_rows.extend(summary.to_dict("records"))
        for _, auc in auc_table.iterrows():
            model = auc["model"]
            ctrl = summary.loc[summary["controller"] == f"ai_{model}"].iloc[0]
            fc = forecast.loc[(forecast["threshold"] == threshold) & (forecast["model"] == model)].iloc[0]
            utility_rows.append({
                "threshold": threshold, "model": model,
                "auprc": auc["auprc"], "brier": auc["brier"],
                "event_recall": fc["event_recall"],
                "false_alarms_per_patient_day": fc["false_alarms_per_patient_day"],
                "downstream_tbr_70": ctrl["tbr_70"],
                "downstream_tbr_reduction": ctrl["delta_tbr_70_vs_aggressive"],
                "safety_suspend_fraction": ctrl["safety_suspend_fraction"],
            })

    clinical = pd.DataFrame(clinical_rows)
    summary = pd.DataFrame(summary_rows)
    utility = pd.DataFrame(utility_rows)
    clinical.to_csv(output_dir / "threshold_clinical_metrics.csv", index=False)
    summary.to_csv(output_dir / "threshold_clinical_summary.csv", index=False)
    utility.to_csv(output_dir / "threshold_model_vs_utility.csv", index=False)

    # Rank stability is the key claim: does the AUPRC winner remain the worst
    # downstream model when the alarm sensitivity is changed?
    rank_rows = []
    for threshold in thresholds:
        arm = utility.loc[utility["threshold"] == threshold].copy()
        arm["auprc_rank"] = arm["auprc"].rank(ascending=False, method="min").astype(int)
        arm["utility_rank"] = arm["downstream_tbr_reduction"].rank(ascending=False, method="min").astype(int)
        for _, row in arm.iterrows():
            rank_rows.append({
                "threshold": threshold, "model": row["model"],
                "auprc_rank": row["auprc_rank"], "utility_rank": row["utility_rank"],
                "rank_gap": int(row["utility_rank"] - row["auprc_rank"]),
            })
    ranks = pd.DataFrame(rank_rows)
    ranks.to_csv(output_dir / "threshold_rank_stability.csv", index=False)

    baseline_arm = utility.loc[np.isclose(utility["threshold"], 0.35)].copy()
    baseline_arm.to_csv(output_dir / "extended_model_comparison.csv", index=False)

    fig, ax = plt.subplots(figsize=(8.5, 5))
    colors = {"logistic": "#2E6AAD", "random_forest": "#5B8DB8", "mlp": "#C0504D",
              "hist_gb": "#7A8798", "persistence": "#1C345B"}
    for model in model_names:
        arm = utility.loc[utility["model"] == model].sort_values("threshold")
        ax.plot(arm["threshold"], arm["downstream_tbr_reduction"], marker="o",
                label=model, color=colors.get(model, "#1C345B"), linewidth=1.8)
    ax.axhline(0, color="#B8C0CC", linewidth=0.8)
    ax.set_xlabel("Alarm threshold")
    ax.set_ylabel("TBR <70 reduction vs unsafe controller (percentage points)")
    ax.set_title("Downstream utility across alarm thresholds (in-silico)")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output_dir / "threshold_sensitivity.png", dpi=180)
    plt.close(fig)

    manifest = {
        "stage": "threshold_and_baselines", "seed": seed, "hours_per_trace": hours,
        "train_patients": 20, "test_patients": len(test_patients),
        "thresholds": list(thresholds), "models": list(model_names),
        "n_training_rows": int(len(training_table)),
        "n_heldout_forecast_rows": int(len(heldout_table)),
        "n_clinical_rows": int(len(clinical)),
        "workers": workers,
        "scope": "in-silico methodological benchmark; not clinical evidence",
    }
    (output_dir / "threshold_run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return manifest


def run_seed_stability(
    output_dir: str | Path,
    seeds: tuple[int, ...] = (7, 13, 21),
    base_seed: int = 42,
    hours: float = 24.0,
    workers: int = 6,
    model_names: tuple[str, ...] = CORE_MODELS,
) -> dict:
    """Re-run the core benchmark on additional patient splits and seeds."""
    import matplotlib.pyplot as plt

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for seed in seeds:
        _, test_patients, _, models, heldout_table, unsafe_rows = _fit_shared(
            seed, hours, model_names, workers=workers
        )
        metrics, _ = evaluate_safety_models(models, heldout_table, threshold=0.35)
        bb_rows = _parallel_rows(
            test_patients, list(BASE_SCENARIOS), seed,
            {"kind": "bb", "name": "bb_baseline"}, models, 0.35, hours, workers,
        )
        summary_rows = list(unsafe_rows) + list(bb_rows)
        for model in model_names:
            summary_rows.extend(_parallel_rows(
                test_patients, list(BASE_SCENARIOS), seed,
                {"kind": "ai", "model": model, "name": f"ai_{model}"},
                models, 0.35, hours, workers,
            ))
        summary = _summarize(summary_rows)
        metric_map = metrics.set_index("model")
        for model in model_names:
            ctrl = summary.loc[summary["controller"] == f"ai_{model}"].iloc[0]
            rows.append({
                "seed": seed, "model": model,
                "auprc": float(metric_map.loc[model, "auprc"]),
                "event_recall": float(metric_map.loc[model, "event_recall"]),
                "downstream_tbr_reduction": float(ctrl["delta_tbr_70_vs_aggressive"]),
                "safety_suspend_fraction": float(ctrl["safety_suspend_fraction"]),
                "n_test_patients": len(test_patients),
                "is_primary_seed": False,
            })

    # Include the published primary run instead of spending another 28 minutes.
    primary_metrics = Path("results/aid/aid_model_metrics.csv")
    primary_utility = Path("results/aid/aid_model_vs_utility.csv")
    if primary_metrics.exists() and primary_utility.exists():
        pm = pd.read_csv(primary_metrics).set_index("model")
        pu = pd.read_csv(primary_utility).set_index("model")
        for model in CORE_MODELS:
            if model not in pm.index or model not in pu.index:
                continue
            rows.append({
                "seed": base_seed, "model": model,
                "auprc": float(pm.loc[model, "auprc"]),
                "event_recall": float(pm.loc[model, "event_recall"]),
                "downstream_tbr_reduction": float(pu.loc[model, "downstream_tbr_reduction"]),
                "safety_suspend_fraction": float(pu.loc[model, "safety_suspend_fraction"]),
                "n_test_patients": 10, "is_primary_seed": True,
            })

    stability = pd.DataFrame(rows).sort_values(["model", "seed"])
    stability.to_csv(output_dir / "seed_stability.csv", index=False)

    summary_rows = []
    for model, arm in stability.groupby("model"):
        values = arm["downstream_tbr_reduction"].to_numpy(dtype=float)
        low, high = _bootstrap_ci(values)
        summary_rows.append({
            "model": model, "n_seeds": len(arm),
            "mean_tbr_reduction": float(values.mean()),
            "sd_tbr_reduction": float(values.std(ddof=1)) if len(values) > 1 else 0.0,
            "ci95_low": low, "ci95_high": high,
            "mean_auprc": float(arm["auprc"].mean()),
        })
    summary = pd.DataFrame(summary_rows)
    summary["utility_rank"] = summary["mean_tbr_reduction"].rank(ascending=False, method="min").astype(int)
    summary["auprc_rank"] = summary["mean_auprc"].rank(ascending=False, method="min").astype(int)
    summary["rank_concordant"] = summary["utility_rank"] == summary["auprc_rank"]
    summary.to_csv(output_dir / "seed_summary.csv", index=False)

    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    for model, arm in stability.groupby("model"):
        ax.scatter(arm["seed"], arm["downstream_tbr_reduction"], s=55, label=model)
        ax.plot(arm["seed"], arm["downstream_tbr_reduction"], linewidth=1, alpha=0.5)
    ax.axhline(0, color="#B8C0CC", linewidth=0.8)
    ax.set_xlabel("Simulation seed (20/10 patient split)")
    ax.set_ylabel("TBR <70 reduction (percentage points)")
    ax.set_title("Across-seed stability of downstream utility")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output_dir / "seed_stability.png", dpi=180)
    plt.close(fig)

    manifest = {
        "stage": "multi_seed_stability", "additional_seeds": list(seeds),
        "primary_seed": base_seed, "models": list(model_names),
        "hours_per_trace": hours, "workers": workers,
        "n_seed_model_pairs": int(len(stability)),
        "scope": "in-silico methodological benchmark; not clinical evidence",
    }
    (output_dir / "seed_run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return manifest


def run_scenario_robustness(
    output_dir: str | Path,
    seed: int = 42,
    hours: float = 24.0,
    workers: int = 6,
    model_names: tuple[str, ...] = CORE_MODELS,
) -> dict:
    """Test meal-timing perturbation, a missed meal and a late snack."""
    import matplotlib.pyplot as plt

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    _, test_patients, _, models, _, _ = _fit_shared(
        seed, hours, model_names, with_heldout=False, workers=workers
    )

    _, AggressiveBBController, _, run_cohort, _ = _simulator_deps()
    clinical_rows, summary_rows = [], []
    for scenario in ROBUSTNESS_SCENARIOS:
        rows = []
        unsafe_traces, unsafe_controllers = run_cohort(
            AggressiveBBController, test_patients, [scenario], seed=seed,
            hours=hours, controller_name="aggressive_no_safety",
        )
        rows.extend(_metrics_row(t, c) for t, c in zip(unsafe_traces, unsafe_controllers))
        rows.extend(_parallel_rows(
            test_patients, [scenario], seed,
            {"kind": "bb", "name": "bb_baseline"}, models, 0.35, hours, workers,
        ))
        for model in model_names:
            rows.extend(_parallel_rows(
                test_patients, [scenario], seed,
                {"kind": "ai", "model": model, "name": f"ai_{model}"},
                models, 0.35, hours, workers,
            ))
        frame = pd.DataFrame(rows)
        # _metrics_row already carries a scenario field from the trace attrs;
        # assign (not insert) so repeated runs on updated traces stay idempotent.
        frame["scenario"] = scenario
        clinical_rows.extend(frame.to_dict("records"))
        summary = _summarize(rows)
        summary["scenario"] = scenario
        summary_rows.extend(summary.to_dict("records"))

    clinical = pd.DataFrame(clinical_rows)
    summary = pd.DataFrame(summary_rows)
    clinical.to_csv(output_dir / "extended_scenario_clinical_metrics.csv", index=False)
    summary.to_csv(output_dir / "extended_scenario_summary.csv", index=False)

    fig, ax = plt.subplots(figsize=(9, 4.8))
    order = ["aggressive_no_safety"] + [f"ai_{m}" for m in model_names] + ["bb_baseline"]
    width = 0.8 / len(ROBUSTNESS_SCENARIOS)
    for i, scenario in enumerate(ROBUSTNESS_SCENARIOS):
        arm = summary.loc[summary["scenario"] == scenario].set_index("controller").loc[order]
        ax.bar(np.arange(len(order)) + (i - 1) * width, arm["tbr_70"], width=width, label=scenario)
    ax.set_xticks(np.arange(len(order)), [c.replace("_", "\n") for c in order], fontsize=8)
    ax.set_ylabel("TBR <70 (fraction of CGM readings)")
    ax.set_title("TBR <70 under held-out meal perturbations")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output_dir / "extended_scenario_tbr.png", dpi=180)
    plt.close(fig)

    manifest = {
        "stage": "scenario_robustness", "seed": seed, "hours_per_trace": hours,
        "scenarios": list(ROBUSTNESS_SCENARIOS), "models": list(model_names),
        "workers": workers, "n_clinical_rows": int(len(clinical)),
        "scope": "in-silico methodological benchmark; not clinical evidence",
    }
    (output_dir / "scenario_run_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return manifest
