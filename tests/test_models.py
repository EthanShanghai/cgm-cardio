import numpy as np
import pandas as pd

from cgm_cardio.models import evaluate_models


def test_grouped_evaluation_runs_and_returns_oof_predictions():
    rows = []
    for participant in range(6):
        for day in range(8):
            cv = 0.15 + participant * 0.01 + 0.005 * day
            rows.append({
                "participant_id": f"{participant:03d}",
                "measurement_id": f"{participant:03d}001",
                "date": pd.Timestamp("2139-01-01") + pd.Timedelta(days=day),
                "target_date": pd.Timestamp("2139-01-02") + pd.Timedelta(days=day),
                "glucose_cv_lag1": cv,
                "glucose_cv_lag2": cv + 0.001,
                "glucose_cv_lag3": cv + 0.002,
                "mean_hr_lag1": 60 + participant,
                "sdnn_lag1": 40 + day,
                "rmssd_lag1": 30 + participant,
                "target_next_glucose_cv": cv + 0.004,
                "next_day_gap_days": 1.0,
            })
    metrics, predictions = evaluate_models(pd.DataFrame(rows), n_splits=3)
    assert set(metrics["model"]) == {"persistence_lag1", "ridge_cgm", "random_forest_multimodal"}
    assert len(predictions) == 6 * 8 * 3
    assert predictions.groupby("model")["prediction"].apply(lambda x: x.notna().all()).all()
