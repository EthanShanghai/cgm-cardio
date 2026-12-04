import numpy as np
import pandas as pd

from cgm_cardio.aid.metrics import clinical_metrics, clinical_target_check, event_level_metrics


def test_clinical_metrics_use_consensus_thresholds():
    cgm = np.concatenate([
        np.full(50, 60.0),   # TBR level 1
        np.full(20, 50.0),   # TBR level 2
        np.full(100, 120.0), # TIR
        np.full(20, 200.0),  # TAR level 1
        np.full(10, 260.0),  # TAR level 2
    ])
    trace = pd.DataFrame({
        "CGM": cgm,
        "insulin": np.full(len(cgm), 0.01),
        "LBGI": np.zeros(len(cgm)),
        "HBGI": np.zeros(len(cgm)),
    })
    result = clinical_metrics(trace)
    assert np.isclose(result["tir"], 100 / 200)
    assert np.isclose(result["tbr_70"], 70 / 200)
    assert np.isclose(result["tbr_54"], 20 / 200)
    assert np.isclose(result["tar_250"], 10 / 200)
    assert result["hypo_events_70"] >= 1
    assert result["severe_hypo_events_54"] >= 1


def test_consensus_target_check():
    result = clinical_target_check({"tir": 0.75, "tbr_70": 0.02, "tbr_54": 0.005, "cv_percent": 30})
    assert all(result.values())


def test_event_level_metrics_counts_alarms():
    table = pd.DataFrame({
        "trace_id": ["a"] * 20 + ["b"] * 20,
        "label": [0, 0, 1, 1, 1] + [0] * 15 + [0] * 20,
        "risk": [0.1, 0.4, 0.6, 0.2, 0.1] + [0.1] * 15 + [0.9] + [0.1] * 19,
    })
    result = event_level_metrics(table, threshold=0.35, horizon_steps=3)
    assert result["n_hypo_onsets"] == 1.0
    assert np.isclose(result["event_recall"], 1.0)
    assert result["n_false_alarm_onsets"] >= 1
    assert result["false_alarms_per_patient_day"] > 0
