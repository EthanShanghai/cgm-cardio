"""AID simulation and AI safety benchmark tools.

The pure-algorithm modules (``metrics`` and ``safety``) are imported eagerly and
work with the base scientific stack only. Closed-loop simulation helpers are
loaded lazily because ``simglucose`` needs a dedicated environment
(Python 3.12, ``numpy<2``, ``gym==0.9.4``). This keeps ``pytest`` on a plain
``pip install -e ".[dev]"`` installation green, while ``cgm-cardio aid-run``
still imports the full simulator on demand.
"""

from __future__ import annotations

import importlib

from .metrics import clinical_metrics, clinical_target_check, event_level_metrics
from .safety import (
    FEATURE_COLUMNS,
    build_training_table,
    evaluate_safety_models,
    fit_safety_models,
    train_safety_models,
)

_LAZY_EXPORTS = {
    "run_benchmark": ("benchmark", "run_benchmark"),
    "AggressiveBBController": ("controllers", "AggressiveBBController"),
    "AISafeController": ("controllers", "AISafeController"),
    "PATIENT_NAMES": ("scenarios", "PATIENT_NAMES"),
    "SCENARIOS": ("scenarios", "SCENARIOS"),
    "ROBUSTNESS_SCENARIOS": ("scenarios", "ROBUSTNESS_SCENARIOS"),
    "build_env": ("simulation", "build_env"),
    "run_cohort": ("simulation", "run_cohort"),
    "run_one": ("simulation", "run_one"),
    "run_threshold_sweep": ("extended", "run_threshold_sweep"),
    "run_seed_stability": ("extended", "run_seed_stability"),
    "run_scenario_robustness": ("extended", "run_scenario_robustness"),
}

__all__ = [
    "run_benchmark",
    "AggressiveBBController",
    "AISafeController",
    "clinical_metrics",
    "clinical_target_check",
    "event_level_metrics",
    "FEATURE_COLUMNS",
    "build_training_table",
    "fit_safety_models",
    "evaluate_safety_models",
    "train_safety_models",
    "PATIENT_NAMES",
    "SCENARIOS",
    "ROBUSTNESS_SCENARIOS",
    "build_env",
    "run_cohort",
    "run_one",
    "run_threshold_sweep",
    "run_seed_stability",
    "run_scenario_robustness",
]


def __getattr__(name: str):
    """Load simulator-dependent helpers only when they are actually used."""
    target = _LAZY_EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attribute = target
    value = getattr(importlib.import_module(f".{module_name}", __name__), attribute)
    globals()[name] = value
    return value
