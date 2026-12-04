"""End-to-end exploratory BUT CGM analysis pipeline."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .features import add_lag_features, aggregate_daily, aligned_correlations
from .io import discover_measurements, load_participant_series, resample_cgm
from .models import evaluate_models


def run_pipeline(data_root: str | Path, output_dir: str | Path) -> dict:
    # Imported lazily so that ``cgm-cardio --help`` and the pure-data API work
    # even when the optional plotting backend is unavailable.
    import matplotlib.pyplot as plt

    data_root = Path(data_root)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    records = discover_measurements(data_root)
    if not records:
        raise FileNotFoundError(f"No BUT CGM files found under {data_root}")

    daily_parts = []
    correlation_rows = []
    measurement_summary = []
    for record in records:
        cgm, beats = load_participant_series(record)
        regular = resample_cgm(cgm)
        daily = aggregate_daily(regular, beats)
        if daily.empty:
            measurement_summary.append({**record, "n_daily": 0, "has_hr": False})
            continue
        daily["participant_id"] = record["participant_id"]
        daily["measurement_id"] = record["measurement_id"]
        daily_parts.append(daily)
        if beats is not None:
            for row in aligned_correlations(regular, beats):
                correlation_rows.append({
                    "participant_id": record["participant_id"],
                    "measurement_id": record["measurement_id"],
                    **row,
                })
        measurement_summary.append({
            **record,
            "n_daily": int(len(daily)),
            "has_hr": bool(beats is not None and not beats.empty),
        })

    if not daily_parts:
        raise RuntimeError("No measurement met the minimum daily data-quality threshold")
    daily_all = pd.concat(daily_parts, ignore_index=True)
    supervised = add_lag_features(daily_all)
    correlations = pd.DataFrame(correlation_rows)
    summary = pd.DataFrame(measurement_summary)

    daily_all.to_csv(output_dir / "daily_features.csv", index=False)
    supervised.to_csv(output_dir / "supervised_next_day.csv", index=False)
    summary.to_csv(output_dir / "measurement_summary.csv", index=False)
    if not correlations.empty:
        correlations.to_csv(output_dir / "lag_correlations.csv", index=False)
        corr_plot = correlations.pivot_table(
            index="participant_id", columns="lag_hours", values="spearman_rho", aggfunc="mean"
        )
        fig, ax = plt.subplots(figsize=(7, max(4, len(corr_plot) * 0.22)))
        image = ax.imshow(corr_plot.to_numpy(), aspect="auto", cmap="RdBu_r", vmin=-0.5, vmax=0.5)
        ax.set_yticks(range(len(corr_plot)), corr_plot.index)
        ax.set_xticks(range(len(corr_plot.columns)), corr_plot.columns)
        ax.set_xlabel("Glucose lead relative to cardiac signal (hours)")
        ax.set_ylabel("Participant ID")
        fig.colorbar(image, ax=ax, label="Spearman rho (RR vs glucose)")
        fig.tight_layout()
        fig.savefig(output_dir / "lag_correlation_heatmap.png", dpi=180)
        plt.close(fig)

    eligible = supervised.dropna(subset=["target_next_glucose_cv", "glucose_cv_lag1"])
    eligible = eligible.loc[np.isclose(eligible["next_day_gap_days"], 1.0)]
    multimodal_eligible = eligible.dropna(subset=["mean_hr_lag1", "sdnn_lag1", "rmssd_lag1"])
    metrics = pd.DataFrame()
    predictions = pd.DataFrame()
    if len(multimodal_eligible) >= 30 and multimodal_eligible["participant_id"].nunique() >= 5:
        metrics, predictions = evaluate_models(multimodal_eligible)
        metrics.to_csv(output_dir / "model_metrics.csv", index=False)
        predictions.to_csv(output_dir / "model_predictions.csv", index=False)
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.bar(metrics["model"], metrics["mae"], color=["#7A8798", "#2E6AAD", "#1C345B"])
        ax.set_ylabel("MAE for next-day glucose CV (lower is better)")
        ax.set_title("Participant-grouped 5-fold out-of-fold evaluation")
        ax.tick_params(axis="x", rotation=15)
        fig.tight_layout()
        fig.savefig(output_dir / "model_mae.png", dpi=180)
        plt.close(fig)

    manifest = {
        "dataset": "PhysioNet BUT CGM v1.0.0",
        "doi": "10.13026/hv8f-3w60",
        "license": "CC BY 4.0",
        "n_measurements_discovered": len(records),
        "n_measurements_with_daily_features": int(daily_all["measurement_id"].nunique()),
        "n_participants_with_daily_features": int(daily_all["participant_id"].nunique()),
        "n_participant_days": int(len(daily_all)),
        "n_next_day_examples": int(len(eligible)),
        "n_multimodal_next_day_examples": int(len(multimodal_eligible)),
        "n_model_evaluation_examples": int(metrics.iloc[0]["n"]) if not metrics.empty else 0,
        "n_model_evaluation_participants": int(multimodal_eligible["participant_id"].nunique()) if not metrics.empty else 0,
        "model_evaluation_run": not metrics.empty,
        "scope": "Exploratory physiological signal analysis; not cardiovascular event prediction.",
    }
    (output_dir / "run_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest
