"""Clinically interpretable CGM and HRV feature definitions."""
from __future__ import annotations

import numpy as np
import pandas as pd


DEFAULT_TIR = (3.9, 10.0)


def cgm_metrics(glucose: pd.Series | np.ndarray, tir_range: tuple[float, float] = DEFAULT_TIR) -> dict[str, float]:
    """Calculate transparent CGM summary metrics.

    Glucose must be in mmol/L. TIR/TAR/TBR are fractions (0--1), not percentages.
    GRADE is the graded diabetes risk score expressed in mmol/L.
    """
    values = pd.to_numeric(pd.Series(np.asarray(glucose, dtype=float)), errors="coerce").dropna()
    values = values[values.between(1.5, 30.0)]
    if len(values) < 12:
        return {"n_valid": float(len(values)), "coverage": 0.0}
    arr = values.to_numpy(dtype=float)
    mean = float(arr.mean())
    sd = float(arr.std(ddof=1))
    low, high = tir_range
    # GRADE: 50% weight below 3.9, optimal weight below 6.7, 50% above target.
    grade_components = np.where(
        arr < 3.9,
        50.0 * ((3.9 - arr) / 3.9) ** 2,
        np.where(arr <= 6.7, 0.0, 50.0 * ((arr - 6.7) / 6.7) ** 2),
    )
    return {
        "n_valid": float(len(arr)),
        "glucose_mean": mean,
        "glucose_sd": sd,
        "glucose_cv": sd / mean if mean > 0 else np.nan,
        "glucose_min": float(arr.min()),
        "glucose_max": float(arr.max()),
        "tir": float(((arr >= low) & (arr <= high)).mean()),
        "tar": float((arr > high).mean()),
        "tbr": float((arr < low).mean()),
        "grade": float(grade_components.mean()),
        "glucose_iqr": float(np.percentile(arr, 75) - np.percentile(arr, 25)),
    }


def rr_hrv_metrics(rr_ms: pd.Series | np.ndarray) -> dict[str, float]:
    """Calculate time-domain HRV metrics from RR intervals in milliseconds.

    RR values outside [300, 2000] ms are excluded as artifacts. Metrics are
    descriptive; they are not a diagnosis of autonomic dysfunction.
    """
    values = pd.to_numeric(pd.Series(np.asarray(rr_ms, dtype=float)), errors="coerce").dropna()
    values = values[values.between(300, 2000)]
    if len(values) < 20:
        return {"n_beats": float(len(values)), "hrv_quality": 0.0}
    rr = values.to_numpy(dtype=float)
    diff = np.diff(rr)
    diff = diff[np.abs(diff) <= 150]
    if len(diff) < 10:
        return {"n_beats": float(len(rr)), "hrv_quality": 0.0}
    return {
        "n_beats": float(len(rr)),
        "hrv_quality": 1.0,
        "mean_hr": float(60000.0 / rr.mean()),
        "sdnn": float(rr.std(ddof=1)),
        "rmssd": float(np.sqrt(np.mean(diff**2))),
        "pnn50": float((np.abs(diff) > 50).mean()),
    }


def aggregate_daily(cgm: pd.DataFrame, beats: pd.DataFrame | None = None) -> pd.DataFrame:
    """Aggregate aligned CGM and beat data into participant-day features.

    CGM days need at least 80% valid 5-minute samples (>=192 of 288).
    HRV days need at least 12 hours of valid 5-minute bins.
    """
    cgm = cgm.copy()
    cgm["date"] = cgm["timestamp"].dt.floor("D")
    rows = []
    for date, group in cgm.groupby("date"):
        values = group["glucose"].dropna()
        if len(values) < 192:
            continue
        row = {"date": date, **cgm_metrics(values)}
        row["cgm_coverage"] = float(len(values) / 288.0)
        rows.append(row)
    daily = pd.DataFrame(rows)
    if daily.empty:
        return daily

    if beats is None or beats.empty:
        for col in ["mean_hr", "sdnn", "rmssd", "pnn50", "hr_coverage", "n_beats"]:
            daily[col] = np.nan
        return daily

    beats = beats.copy()
    beats["date"] = beats["timestamp"].dt.floor("D")
    beat_rows = []
    for date, group in beats.groupby("date"):
        # One robust RR estimate per 5-minute bin; at least 20 beats per bin.
        binned = group.set_index("timestamp")["rr_ms"].resample("5min").agg(["median", "count"])
        binned = binned.loc[binned["count"] >= 20, "median"].dropna()
        row = {"date": date, **rr_hrv_metrics(binned)}
        row["hr_coverage"] = float(len(binned) / 288.0)
        beat_rows.append(row)
    hrv = pd.DataFrame(beat_rows)
    if not hrv.empty:
        hrv = hrv.loc[hrv["hr_coverage"] >= 0.5]
    daily = daily.merge(hrv, on="date", how="left")
    return daily.sort_values("date").reset_index(drop=True)


def add_lag_features(daily: pd.DataFrame, lags: tuple[int, ...] = (1, 2, 3)) -> pd.DataFrame:
    """Create lagged within-participant features and next-day glucose CV target."""
    out = daily.sort_values("date").copy()
    feature_cols = ["glucose_mean", "glucose_cv", "mean_hr", "sdnn", "rmssd", "pnn50"]
    for lag in lags:
        for col in feature_cols:
            out[f"{col}_lag{lag}"] = out.groupby("participant_id", group_keys=False)[col].shift(lag)
    out["target_next_glucose_cv"] = out.groupby("participant_id", group_keys=False)["glucose_cv"].shift(-1)
    out["target_date"] = out.groupby("participant_id", group_keys=False)["date"].shift(-1)
    # Only true consecutive calendar days are valid supervised examples.
    out["next_day_gap_days"] = (out["target_date"] - out["date"]).dt.total_seconds() / 86400.0
    return out


def aligned_correlations(cgm: pd.DataFrame, beats: pd.DataFrame | None, lags_hours: tuple[int, ...] = (-2, -1, 0, 1, 2)) -> list[dict[str, float | str]]:
    """Calculate within-participant Spearman correlations over 5-minute data.

    Positive lag means glucose leads the cardiac signal by that many hours.
    """
    if beats is None or beats.empty:
        return []
    g = cgm.set_index("timestamp")["glucose"].resample("5min").median()
    rr = beats.set_index("timestamp")["rr_ms"].resample("5min").agg(["median", "count"])
    rr = rr.loc[rr["count"] >= 20, "median"]
    joined = pd.concat([g.rename("glucose"), rr.rename("rr_ms")], axis=1).dropna()
    if len(joined) < 100:
        return []
    records = []
    for lag in lags_hours:
        # shift positive: value at t compares cardiac(t) with glucose(t-lag)
        pairs = pd.concat([joined["rr_ms"], joined["glucose"].shift(lag * 12)], axis=1).dropna()
        if len(pairs) < 100 or pairs.nunique().min() < 3:
            continue
        rho = pairs["rr_ms"].corr(pairs["glucose"], method="spearman")
        records.append({"lag_hours": lag, "spearman_rho": float(rho), "n_pairs": int(len(pairs))})
    return records
