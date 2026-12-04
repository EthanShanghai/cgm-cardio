"""Dependency-free helpers shared by the AID benchmark modules.

Kept separate from simulator-dependent modules so that base-install test
collection (CI without ``simglucose``) can import metadata and helper logic.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .metrics import clinical_metrics, clinical_target_check
from .scenarios import PATIENT_NAMES

SAMPLE_TIME_MIN = 3.0


def _split_patients(seed: int, test_size: float = 0.33) -> tuple[list[str], list[str]]:
    """Deterministically split the virtual cohort into train / held-out patients."""
    rng = np.random.default_rng(seed)
    order = rng.permutation(PATIENT_NAMES)
    n_test = max(2, int(round(len(order) * test_size)))
    return list(order[n_test:]), list(order[:n_test])


def _metrics_row(trace: pd.DataFrame, controller) -> dict:
    """Summarise one closed-loop trace into consensus clinical endpoints."""
    metrics = clinical_metrics(trace, sample_time_min=SAMPLE_TIME_MIN)
    first = trace.iloc[0]
    row = {
        "trace_id": first.get("trace_id", ""),
        "patient_id": first.get("patient_id", ""),
        "scenario": first.get("scenario", ""),
        "seed": int(first.get("seed", 0)),
        "controller": first.get("controller", ""),
        **metrics,
    }
    if hasattr(controller, "suspend_fraction"):
        row["safety_suspend_fraction"] = controller.suspend_fraction
        row["mean_predicted_risk"] = controller.mean_risk
    row.update({f"target_{k}": v for k, v in clinical_target_check(metrics).items()})
    return row
