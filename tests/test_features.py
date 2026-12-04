import numpy as np
import pandas as pd

from cgm_cardio.features import add_lag_features, cgm_metrics, rr_hrv_metrics


def test_cgm_metrics_known_values():
    result = cgm_metrics(pd.Series([4.0] * 12 + [12.0] * 12), tir_range=(3.9, 10.0))
    assert result["n_valid"] == 24
    assert result["tir"] == 0.5
    assert result["tar"] == 0.5
    assert result["glucose_mean"] == 8.0
    assert np.isclose(result["glucose_cv"], np.sqrt(384 / 23) / 8)


def test_cgm_metrics_rejects_too_few_values():
    result = cgm_metrics(pd.Series([5.0, 5.0]))
    assert result["coverage"] == 0.0
    assert "tir" not in result


def test_rr_hrv_metrics_constant_rr():
    result = rr_hrv_metrics(pd.Series([800.0] * 100))
    assert result["mean_hr"] == 75.0
    assert result["sdnn"] == 0.0
    assert result["rmssd"] == 0.0


def test_rr_hrv_metrics_artifact_filtering():
    result = rr_hrv_metrics(pd.Series([800.0] * 100 + [100.0, 5000.0]))
    assert result["n_beats"] == 100.0


def test_lag_features_do_not_cross_participants():
    frame = pd.DataFrame({
        "participant_id": ["001", "001", "002", "002"],
        "date": pd.to_datetime(["2139-01-01", "2139-01-02", "2139-01-01", "2139-01-02"]),
        "glucose_cv": [0.1, 0.2, 0.3, 0.4],
        "glucose_mean": [5, 6, 7, 8],
        "mean_hr": [60, 61, 62, 63],
        "sdnn": [40, 41, 42, 43],
        "rmssd": [30, 31, 32, 33],
        "pnn50": [10, 11, 12, 13],
    })
    result = add_lag_features(frame)
    assert result.loc[0, "target_next_glucose_cv"] == 0.2
    assert np.isnan(result.loc[1, "target_next_glucose_cv"])
    assert result.loc[2, "target_next_glucose_cv"] == 0.4
