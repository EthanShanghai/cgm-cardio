"""End-to-end task-aware AID safety benchmark."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from simglucose.controller.basal_bolus_ctrller import BBController

from .controllers import AggressiveBBController, AISafeController
from .metrics import clinical_metrics, clinical_target_check
from .safety import build_training_table, evaluate_safety_models, fit_safety_models
from .simulation import PATIENT_NAMES, SCENARIOS, run_cohort


SAMPLE_TIME_MIN = 3.0


def _split_patients(seed: int, test_size: float = 0.33) -> tuple[list[str], list[str]]:
    rng = np.random.default_rng(seed)
    order = rng.permutation(PATIENT_NAMES)
    n_test = max(2, int(round(len(order) * test_size)))
    return list(order[n_test:]), list(order[:n_test])


def _metrics_row(trace: pd.DataFrame, controller) -> dict:
    metrics = clinical_metrics(trace, sample_time_min=SAMPLE_TIME_MIN)
    first = trace.iloc[0]
    row = {
        "trace_id": first.get("trace_id", ""),
        "patient_id": first.get("patient_id", ""),
        "scenario": first.get("scenario", ""),
        "seed": int(first.get("seed", 0)),
        "controller": first.get("controller", ""),
        **metrics,
    }
    if hasattr(controller, "suspend_fraction"):
        row["safety_suspend_fraction"] = controller.suspend_fraction
        row["mean_predicted_risk"] = controller.mean_risk
    row.update({f"target_{k}": v for k, v in clinical_target_check(metrics).items()})
    return row


def _evaluate_controller(
    controller_factory: Callable,
    controller_name: str,
    test_patients: list[str],
    scenarios: list[str],
    seed: int,
    hours: float,
) -> tuple[list[dict], list[pd.DataFrame]]:
    traces, controllers = run_cohort(
        controller_factory,
        test_patients,
        scenarios,
        seed=seed,
        hours=hours,
        controller_name=controller_name,
    )
    rows = [_metrics_row(trace, controller) for trace, controller in zip(traces, controllers)]
    return rows, traces


def run_benchmark(
    output_dir: str | Path,
    seed: int = 42,
    hours: float = 24.0,
    train_scenarios: tuple[str, ...] = ("nominal",),
    test_scenarios: tuple[str, ...] = ("nominal", "meal_size_shift"),
    model_names: tuple[str, ...] = ("logistic", "random_forest", "mlp"),
    threshold: float = 0.35,
) -> dict:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    train_patients, test_patients = _split_patients(seed)

    # Training traces come only from the training-partition patients.
    train_traces, _ = run_cohort(
        AggressiveBBController,
        train_patients,
        list(train_scenarios),
        seed=seed,
        hours=hours,
        controller_name="aggressive_train",
    )
    training_table = build_training_table(train_traces, horizon_steps=10, hypo_threshold=70.0)
    models = fit_safety_models(training_table, model_names=model_names)

    # Unsafe-controller traces on the held-out patient cohort serve both as the
    # clinical control arm and as the forecasting hold-out set.
    aggressive_rows, aggressive_traces = _evaluate_controller(
        AggressiveBBController,
        "aggressive_no_safety",
        test_patients,
        list(test_scenarios),
        seed,
        hours,
    )
    heldout_table = build_training_table(aggressive_traces, horizon_steps=10, hypo_threshold=70.0)
    model_metrics, heldout_predictions = evaluate_safety_models(models, heldout_table, threshold=threshold)
    model_metrics["n_train"] = int(len(training_table))

    evaluation_rows = list(aggressive_rows)
    all_traces = list(aggressive_traces)
    controller_specs = [("bb_baseline", BBController)]
    for name in model_names:
        controller_specs.append((
            f"ai_{name}",
            lambda model=models[name]: AISafeController(AggressiveBBController(), model, threshold=threshold),
        ))
    for name, factory in controller_specs:
        rows, traces = _evaluate_controller(factory, name, test_patients, list(test_scenarios), seed, hours)
        evaluation_rows.extend(rows)
        all_traces.extend(traces)

    clinical = pd.DataFrame(evaluation_rows)
    traces = pd.concat(all_traces, ignore_index=True)
    model_metrics.to_csv(output_dir / "aid_model_metrics.csv", index=False)
    heldout_predictions.to_csv(output_dir / "aid_heldout_predictions.csv", index=False)
    clinical.to_csv(output_dir / "aid_clinical_metrics.csv", index=False)
    traces.to_csv(output_dir / "aid_traces.csv", index=False)

    summary = clinical.groupby("controller").agg({
        "tir": "mean",
        "tbr_70": "mean",
        "tbr_54": "mean",
        "hypo_events_70": "mean",
        "severe_hypo_events_54": "mean",
        "cv_percent": "mean",
        "total_insulin_u": "mean",
        "safety_suspend_fraction": "mean",
        "mean_predicted_risk": "mean",
    }).reset_index()
    aggressive = summary.loc[summary["controller"] == "aggressive_no_safety"].iloc[0]
    summary["delta_tbr_70_vs_aggressive"] = aggressive["tbr_70"] - summary["tbr_70"]
    summary["delta_tir_vs_aggressive"] = summary["tir"] - aggressive["tir"]
    summary.to_csv(output_dir / "aid_task_aware_summary.csv", index=False)

    utility_rows = []
    for _, row in model_metrics.iterrows():
        ctrl = f"ai_{row['model']}"
        ctrl_row = summary.loc[summary["controller"] == ctrl].iloc[0]
        utility_rows.append({
            "model": row["model"],
            "roc_auc": row["roc_auc"],
            "auprc": row["auprc"],
            "event_recall": row["event_recall"],
            "false_alarms_per_patient_day": row["false_alarms_per_patient_day"],
            "downstream_tbr_70": ctrl_row["tbr_70"],
            "downstream_tbr_reduction": ctrl_row["delta_tbr_70_vs_aggressive"],
            "downstream_tir": ctrl_row["tir"],
            "safety_suspend_fraction": ctrl_row["safety_suspend_fraction"],
        })
    utility = pd.DataFrame(utility_rows)
    utility.to_csv(output_dir / "aid_model_vs_utility.csv", index=False)

    fig, ax = plt.subplots(figsize=(9, 4.5))
    controller_order = ["aggressive_no_safety", "bb_baseline"] + [f"ai_{name}" for name in model_names]
    ordered = summary.set_index("controller").loc[controller_order]
    x = np.arange(len(ordered))
    ax.bar(x - 0.2, ordered["tir"], width=0.4, label="TIR", color="#2E6AAD")
    ax.bar(x + 0.2, ordered["tbr_70"], width=0.4, label="TBR <70", color="#C0504D")
    ax.set_xticks(x, [c.replace("_", "\n") for c in ordered.index])
    ax.set_ylabel("Fraction of CGM readings")
    ax.set_title("In-silico AID safety benchmark: clinical endpoints")
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_dir / "aid_tir_tbr_by_controller.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.scatter(utility["auprc"], utility["downstream_tbr_reduction"], s=80, color="#1C345B")
    for _, row in utility.iterrows():
        ax.annotate(
            row["model"],
            (row["auprc"], row["downstream_tbr_reduction"]),
            fontsize=9,
            xytext=(6, 6),
            textcoords="offset points",
            ha="left",
        )
    ax.axhline(0, color="#7A8798", linewidth=0.8)
    ax.set_xlabel("Held-out AUPRC (forecast discrimination)")
    ax.set_ylabel("TBR reduction vs unsafe controller")
    ax.set_title("Prediction quality vs downstream safety utility")
    ax.margins(x=0.15)
    fig.tight_layout()
    fig.savefig(output_dir / "aid_model_vs_utility.png", dpi=180)
    plt.close(fig)

    manifest = {
        "simulator": "simglucose 0.2.11",
        "simulator_provenance": "Open-source Python implementation of UVA/Padova 2008 T1D simulator; research use only",
        "simulator_license": "MIT",
        "cohort_size": len(PATIENT_NAMES),
        "train_patients": len(train_patients),
        "test_patients": len(test_patients),
        "train_scenarios": list(train_scenarios),
        "test_scenarios": list(test_scenarios),
        "hours_per_trace": hours,
        "sample_time_minutes": SAMPLE_TIME_MIN,
        "seed": seed,
        "safety_threshold": threshold,
        "model_names": list(model_names),
        "n_training_rows": int(len(training_table)),
        "n_heldout_forecast_rows": int(len(heldout_table)),
        "hypoglycemia_prevalence_train": float(training_table["label"].mean()),
        "n_evaluation_traces": int(len(clinical)),
        "scope": "In-silico methodological benchmark; not a clinical trial, not a regulatory submission, and not evidence of real-patient safety.",
    }
    (output_dir / "aid_run_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest
