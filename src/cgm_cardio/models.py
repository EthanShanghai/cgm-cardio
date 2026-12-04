"""Leakage-aware baseline models for exploratory next-day glucose CV prediction."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


TARGET = "target_next_glucose_cv"
PERSISTENCE = "glucose_cv_lag1"
BASELINE_FEATURES = ["glucose_cv_lag1", "glucose_cv_lag2", "glucose_cv_lag3"]
MULTIMODAL_FEATURES = BASELINE_FEATURES + ["mean_hr_lag1", "sdnn_lag1", "rmssd_lag1"]


def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "r2": float(r2_score(y_true, y_pred)),
        "n": int(len(y_true)),
    }


def evaluate_models(table: pd.DataFrame, n_splits: int = 5, seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Evaluate persistence and two models with participant-grouped CV.

    Rows must already represent next-day examples. All days from a participant
    remain in the same fold. Feature imputation/scaling are fit inside each fold.
    """
    data = table.dropna(subset=[TARGET, "next_day_gap_days"]).copy()
    data = data.loc[np.isclose(data["next_day_gap_days"], 1.0)]
    data = data.dropna(subset=BASELINE_FEATURES)
    if data["participant_id"].nunique() < 2:
        raise ValueError("At least two participants are required for grouped evaluation")
    n_splits = min(n_splits, data["participant_id"].nunique())
    splitter = GroupKFold(n_splits=n_splits)
    estimators = {
        "ridge_cgm": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=10.0)),
        "random_forest_multimodal": make_pipeline(
            SimpleImputer(strategy="median"),
            RandomForestRegressor(n_estimators=300, min_samples_leaf=5, max_features=0.8, random_state=seed, n_jobs=-1),
        ),
    }
    metrics = []
    predictions = []
    groups = data["participant_id"].to_numpy()
    y = data[TARGET].to_numpy(dtype=float)

    # Persistence needs no fitting and is the clinically relevant benchmark.
    oof = data[PERSISTENCE].to_numpy(dtype=float)
    metrics.append({"model": "persistence_lag1", **regression_metrics(y, oof)})
    pred = data.loc[:, ["participant_id", "measurement_id", "date", "target_date", TARGET]].copy()
    pred["model"] = "persistence_lag1"
    pred["prediction"] = oof
    predictions.append(pred)

    for name, estimator in estimators.items():
        features = BASELINE_FEATURES if name == "ridge_cgm" else MULTIMODAL_FEATURES
        oof = np.full(len(data), np.nan)
        for fold, (train_idx, test_idx) in enumerate(splitter.split(data, y, groups)):
            model = clone(estimator)
            model.fit(data.iloc[train_idx][features], y[train_idx])
            oof[test_idx] = model.predict(data.iloc[test_idx][features])
        metrics.append({"model": name, **regression_metrics(y, oof)})
        pred = data.loc[:, ["participant_id", "measurement_id", "date", "target_date", TARGET]].copy()
        pred["model"] = name
        pred["prediction"] = oof
        predictions.append(pred)
    return pd.DataFrame(metrics), pd.concat(predictions, ignore_index=True)
