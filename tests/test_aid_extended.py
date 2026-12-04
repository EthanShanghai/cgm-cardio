"""Tests for the submission-oriented extended benchmark helpers."""
import numpy as np
import pandas as pd

from cgm_cardio.aid.safety import FEATURE_COLUMNS, _classifier
from cgm_cardio.aid.simulation import ROBUSTNESS_SCENARIOS, SCENARIOS


def test_persistence_baseline_is_monotone_in_cgm():
    model = _classifier("persistence")
    frame = pd.DataFrame([{col: 0.0 for col in FEATURE_COLUMNS} for _ in range(3)])
    frame["cgm"] = [60.0, 95.0, 160.0]
    risk = model.predict_proba(frame)[:, 1]
    assert risk[0] > risk[1] > risk[2]
    assert np.all((risk >= 0) & (risk <= 1))


def test_hist_gb_baseline_is_available():
    model = _classifier("hist_gb")
    assert hasattr(model, "fit") and hasattr(model, "predict_proba")


def test_robustness_scenarios_are_registered():
    assert set(ROBUSTNESS_SCENARIOS) <= set(SCENARIOS)
    assert len(ROBUSTNESS_SCENARIOS) == 3
    assert all(len(meals) >= 2 for meals in (SCENARIOS[s] for s in ROBUSTNESS_SCENARIOS))


def test_worker_payload_is_picklable():
    import pickle

    from cgm_cardio.aid.extended import _simulate_one

    payload = {
        "patient": "adult#001", "scenario": "nominal", "seed": 1, "index": 0,
        "spec": {"kind": "bb", "name": "bb_baseline"},
        "models": {}, "threshold": 0.35, "hours": 1.0,
    }
    restored = pickle.loads(pickle.dumps(payload))
    assert restored["spec"]["kind"] == "bb"
    assert callable(_simulate_one)
