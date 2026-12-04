"""Hypoglycemia forecasting and task-aware safety-layer training."""
from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .metrics import event_level_metrics


FEATURE_COLUMNS = [
    "cgm",
    "cgm_delta",
    "cgm_slope_6",
    "cgm_mean_6",
    "cgm_std_6",
    "insulin_rate",
    "meal",
    "hour_sin",
    "hour_cos",
]


def _slope(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    x = np.arange(len(values), dtype=float)
    return float(np.polyfit(x, np.asarray(values, dtype=float), 1)[0])


def build_training_table(
    traces: Iterable[pd.DataFrame],
    horizon_steps: int = 10,
    hypo_threshold: float = 70.0,
    history_steps: int = 6,
) -> pd.DataFrame:
    """Create point-in-time features and future hypoglycemia labels.

    Features use only information available at time t. The label is 1 when any
    CGM value in the next horizon_steps is below hypo_threshold. Rows already
    below threshold are excluded to avoid trivial alarms.
    """
    rows = []
    for trace in traces:
        if "Time" in trace.columns:
            frame = trace.copy()
        else:
            frame = trace.reset_index()
            if "Time" not in frame.columns:
                frame = frame.rename(columns={"index": "Time"})
        cgm = pd.to_numeric(frame["CGM"], errors="coerce").to_numpy(dtype=float)
        insulin = pd.to_numeric(frame.get("insulin", pd.Series(0.0, index=frame.index)), errors="coerce").fillna(0).to_numpy(dtype=float)
        meal = pd.to_numeric(frame.get("CHO", pd.Series(0.0, index=frame.index)), errors="coerce").fillna(0).to_numpy(dtype=float)
        times = pd.to_datetime(frame["Time"], errors="coerce")
        future_min = np.full(len(cgm), np.nan)
        for idx in range(len(cgm) - horizon_steps):
            future_min[idx] = np.nanmin(cgm[idx + 1 : idx + 1 + horizon_steps])
        for idx in range(history_steps, len(cgm) - horizon_steps):
            if not np.isfinite(cgm[idx]) or cgm[idx] < hypo_threshold or not np.isfinite(future_min[idx]):
                continue
            window = cgm[idx - history_steps : idx + 1]
            if not np.isfinite(window).all():
                continue
            hour = times.iloc[idx].hour + times.iloc[idx].minute / 60.0 if pd.notna(times.iloc[idx]) else 0.0
            rows.append({
                "trace_id": str(trace.attrs.get("trace_id", id(trace))),
                "patient_id": str(trace.attrs.get("patient_id", "unknown")),
                "scenario": str(trace.attrs.get("scenario", "unknown")),
                "seed": int(trace.attrs.get("seed", 0)),
                "cgm": float(cgm[idx]),
                "cgm_delta": float(cgm[idx] - cgm[idx - 1]),
                "cgm_slope_6": _slope(window.tolist()),
                "cgm_mean_6": float(np.mean(window)),
                "cgm_std_6": float(np.std(window, ddof=1)),
                "insulin_rate": float(insulin[idx]),
                "meal": float(meal[idx]),
                "hour_sin": float(np.sin(2 * np.pi * hour / 24.0)),
                "hour_cos": float(np.cos(2 * np.pi * hour / 24.0)),
                "label": int(future_min[idx] < hypo_threshold),
            })
    return pd.DataFrame(rows)


class PersistenceRiskClassifier(BaseEstimator, ClassifierMixin):
    """A non-learned rule baseline: lower current CGM implies higher risk.

    This intentionally simple comparator is used to check whether fitted
    forecasters add value beyond a monotonic threshold rule. It reads the raw
    ``cgm`` column and is therefore fitted outside the scaling pipeline.
    """

    def fit(self, X, y=None):
        self.classes_ = np.array([0, 1])
        return self

    def predict_proba(self, X):
        if hasattr(X, "columns"):
            cgm = np.asarray(X["cgm"], dtype=float)
        else:
            cgm = np.asarray(X)[:, 0]
        risk = 1.0 / (1.0 + np.exp((cgm - 95.0) / 8.0))
        risk = np.clip(risk, 0.0, 1.0)
        return np.column_stack([1.0 - risk, risk])


def _classifier(name: str):
    if name == "persistence":
        return PersistenceRiskClassifier()
    if name == "hist_gb":
        try:
            return HistGradientBoostingClassifier(
                max_iter=150, learning_rate=0.08, max_leaf_nodes=15,
                class_weight="balanced", random_state=42,
            )
        except TypeError:
            return HistGradientBoostingClassifier(
                max_iter=150, learning_rate=0.08, max_leaf_nodes=15, random_state=42,
            )
    if name == "logistic":
        return LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)
    if name == "random_forest":
        return RandomForestClassifier(
            n_estimators=200,
            min_samples_leaf=10,
            class_weight="balanced_subsample",
            random_state=42,
            n_jobs=-1,
        )
    if name == "mlp":
        return MLPClassifier(
            hidden_layer_sizes=(32, 16),
            activation="relu",
            max_iter=300,
            early_stopping=True,
            random_state=42,
        )
    raise ValueError(f"Unknown model: {name}")


def fit_safety_models(
    table: pd.DataFrame,
    model_names: tuple[str, ...] = ("logistic", "random_forest", "mlp"),
) -> dict[str, object]:
    """Fit all forecasters on a training table."""
    if table.empty or table["label"].nunique() < 2:
        raise ValueError("Training table needs both positive and negative labels")
    models = {}
    for name in model_names:
        if name == "persistence":
            # Rule baseline consumes raw CGM; scaling would destroy its meaning.
            estimator = _classifier(name)
            estimator.fit(table[FEATURE_COLUMNS], table["label"])
            models[name] = estimator
        else:
            pipeline = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), _classifier(name))
            pipeline.fit(table[FEATURE_COLUMNS], table["label"])
            models[name] = pipeline
    return models


def evaluate_safety_models(
    models: dict[str, object],
    table: pd.DataFrame,
    threshold: float = 0.35,
    horizon_steps: int = 10,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Evaluate fitted forecasters on a separate held-out table."""
    if table.empty or table["label"].nunique() < 2:
        raise ValueError("Held-out table needs both positive and negative labels")
    predictions = table.copy()
    metric_rows = []
    for name, model in models.items():
        probability = model.predict_proba(table[FEATURE_COLUMNS])[:, 1]
        predictions[f"risk_{name}"] = probability
        metrics = event_level_metrics(
            predictions,
            probability_col=f"risk_{name}",
            label_col="label",
            trace_col="trace_id",
            threshold=threshold,
            horizon_steps=horizon_steps,
        )
        metrics.update({
            "model": name,
            "roc_auc": float(roc_auc_score(table["label"], probability)),
            "auprc": float(average_precision_score(table["label"], probability)),
            "brier": float(brier_score_loss(table["label"], probability)),
            "prevalence": float(table["label"].mean()),
            "n_test": int(len(table)),
        })
        metric_rows.append(metrics)
    return pd.DataFrame(metric_rows), predictions


def train_safety_models(
    table: pd.DataFrame,
    model_names: tuple[str, ...] = ("logistic", "random_forest", "mlp"),
    test_size: float = 0.3,
    threshold: float = 0.35,
    seed: int = 42,
) -> tuple[dict[str, object], pd.DataFrame, pd.DataFrame]:
    """Convenience wrapper: patient-level split, fit, and held-out evaluation."""
    if table.empty:
        raise ValueError("Training table is empty")
    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=seed)
    train_idx, test_idx = next(splitter.split(table, table["label"], table["patient_id"]))
    train = table.iloc[train_idx]
    test = table.iloc[test_idx].copy()
    models = fit_safety_models(train, model_names=model_names)
    metrics, predictions = evaluate_safety_models(models, test, threshold=threshold)
    metrics["n_train"] = int(len(train))
    return models, metrics, predictions
