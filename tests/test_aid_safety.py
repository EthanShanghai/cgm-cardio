import numpy as np
import pandas as pd

from cgm_cardio.aid.safety import FEATURE_COLUMNS, build_training_table


def test_build_training_table_labels_future_hypoglycemia_without_leakage():
    values = np.concatenate([np.linspace(120, 80, 20), np.linspace(65, 60, 15)])
    times = pd.date_range("2018-01-01", periods=len(values), freq="3min")
    trace = pd.DataFrame({
        "Time": times,
        "CGM": values,
        "insulin": np.full(len(values), 0.01),
        "CHO": np.zeros(len(values)),
    })
    trace.attrs.update({"trace_id": "test", "patient_id": "adult#001", "scenario": "nominal", "seed": 1})
    table = build_training_table([trace], horizon_steps=10, hypo_threshold=70.0, history_steps=6)
    assert not table.empty
    assert set(FEATURE_COLUMNS).issubset(table.columns)
    assert "label" in table.columns
    assert table["label"].sum() > 0
    # The feature CGM must equal the value at time t, not a future value.
    first = table.iloc[0]
    assert np.isclose(first["cgm"], values[6])
    assert first["label"] == int(values[7:17].min() < 70)


def test_build_training_table_excludes_rows_already_hypoglycemic():
    values = np.concatenate([np.linspace(120, 80, 20), np.linspace(65, 60, 15)])
    trace = pd.DataFrame({
        "Time": pd.date_range("2018-01-01", periods=len(values), freq="3min"),
        "CGM": values,
        "insulin": 0.01,
        "CHO": 0.0,
    })
    table = build_training_table([trace], horizon_steps=10)
    assert (table["cgm"] >= 70).all()
