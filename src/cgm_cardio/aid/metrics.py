"""Clinical and task-aware metrics for in-silico AID benchmarks."""
from __future__ import annotations

import numpy as np
import pandas as pd


def _episode_counts(values: np.ndarray, threshold: float, min_samples: int) -> int:
    below = values < threshold
    count = 0
    run = 0
    for flag in below:
        if flag:
            run += 1
            if run == min_samples:
                count += 1
        else:
            run = 0
    return count


def clinical_metrics(trace: pd.DataFrame, sample_time_min: float = 3.0) -> dict[str, float]:
    """Calculate standardized CGM and insulin metrics from one simulation trace.

    Glucose is in mg/dL. Insulin is a rate in U/min. The 2019 international
    consensus thresholds are used: TIR 70-180, TBR level 1 54-69, level 2 <54,
    TAR level 1 >180, level 2 >250 mg/dL.
    """
    cgm = pd.to_numeric(trace["CGM"], errors="coerce").dropna().to_numpy(dtype=float)
    if len(cgm) == 0:
        return {"n": 0}
    mean = float(cgm.mean())
    sd = float(cgm.std(ddof=1)) if len(cgm) > 1 else 0.0
    insulin = pd.to_numeric(trace.get("insulin", pd.Series(dtype=float)), errors="coerce").fillna(0).to_numpy(dtype=float)
    total_insulin = float(insulin.sum() * sample_time_min / 60.0)
    suspended = float((insulin <= 1e-9).mean()) if len(insulin) else np.nan
    hypo_min_samples = max(1, int(np.ceil(15.0 / sample_time_min)))
    return {
        "n": int(len(cgm)),
        "mean_cgm": mean,
        "sd_cgm": sd,
        "cv_percent": 100.0 * sd / mean if mean > 0 else np.nan,
        "tir": float(((cgm >= 70) & (cgm <= 180)).mean()),
        "tar_180": float((cgm > 180).mean()),
        "tar_250": float((cgm > 250).mean()),
        "tbr_70": float((cgm < 70).mean()),
        "tbr_54": float((cgm < 54).mean()),
        "tbr_level1": float(((cgm >= 54) & (cgm < 70)).mean()),
        "hypo_events_70": _episode_counts(cgm, 70.0, hypo_min_samples),
        "severe_hypo_events_54": _episode_counts(cgm, 54.0, hypo_min_samples),
        "mean_lbgi": float(pd.to_numeric(trace.get("LBGI", pd.Series(dtype=float)), errors="coerce").fillna(0).mean()),
        "mean_hbgi": float(pd.to_numeric(trace.get("HBGI", pd.Series(dtype=float)), errors="coerce").fillna(0).mean()),
        "total_insulin_u": total_insulin,
        "suspended_fraction": suspended,
    }


def clinical_target_check(metrics: dict[str, float]) -> dict[str, bool]:
    """Compare one trace against common adult T1D/T2D consensus targets."""
    return {
        "tir_gt_70pct": metrics.get("tir", 0.0) > 0.70,
        "tbr_70_lt_4pct": metrics.get("tbr_70", 1.0) < 0.04,
        "tbr_54_lt_1pct": metrics.get("tbr_54", 1.0) < 0.01,
        "cv_le_36pct": metrics.get("cv_percent", 999.0) <= 36.0,
    }


def event_level_metrics(
    table: pd.DataFrame,
    probability_col: str = "risk",
    label_col: str = "label",
    trace_col: str = "trace_id",
    threshold: float = 0.35,
    horizon_steps: int = 10,
) -> dict[str, float]:
    """Evaluate hypoglycemia alarms as events, not as independent time points."""
    required = {probability_col, label_col, trace_col}
    if not required.issubset(table.columns):
        raise ValueError(f"Expected columns {sorted(required)}")
    recall_hits = 0
    recall_total = 0
    false_alarm_onsets = 0
    total_patient_days = 0.0
    for _, group in table.groupby(trace_col, sort=False):
        group = group.sort_index().reset_index(drop=True)
        label = group[label_col].to_numpy(dtype=int)
        alarm = (group[probability_col].to_numpy(dtype=float) >= threshold).astype(int)
        onset = (label == 1) & (np.r_[0, label[:-1]] == 0)
        alarm_onset = (alarm == 1) & (np.r_[0, alarm[:-1]] == 0)
        for idx in np.flatnonzero(onset):
            recall_total += 1
            start = max(0, idx - horizon_steps)
            if alarm[start : idx + 1].any():
                recall_hits += 1
        for idx in np.flatnonzero(alarm_onset):
            end = min(len(label), idx + horizon_steps + 1)
            if not label[idx:end].any():
                false_alarm_onsets += 1
        total_patient_days += len(group) * 3.0 / (60.0 * 24.0)
    return {
        "event_recall": recall_hits / recall_total if recall_total else np.nan,
        "false_alarms_per_patient_day": false_alarm_onsets / total_patient_days if total_patient_days else np.nan,
        "n_hypo_onsets": float(recall_total),
        "n_false_alarm_onsets": float(false_alarm_onsets),
        "threshold": float(threshold),
    }
