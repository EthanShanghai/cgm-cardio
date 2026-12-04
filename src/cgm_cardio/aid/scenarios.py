"""Dependency-free scenario definitions for the in-silico AID cohort.

These constants live apart from ``simulation.py`` so that base-install test
collection (CI without ``simglucose``) can import scenario metadata without
pulling in the simulator. The simulator-dependent re-exports in
``simulation.py`` point here.
"""
from __future__ import annotations

PATIENT_NAMES = (
    [f"adolescent#{i:03d}" for i in range(1, 11)]
    + [f"adult#{i:03d}" for i in range(1, 11)]
    + [f"child#{i:03d}" for i in range(1, 11)]
)

SCENARIOS = {
    "nominal": [(7.0, 45.0), (12.0, 70.0), (18.0, 60.0)],
    "meal_size_shift": [(7.0, 65.0), (12.0, 90.0), (18.0, 45.0)],
    "meal_timing_shift": [(6.5, 45.0), (13.0, 70.0), (19.0, 60.0)],
    "missed_meal": [(7.0, 45.0), (18.0, 60.0)],
    "late_snack": [(7.0, 45.0), (12.0, 70.0), (18.0, 60.0), (21.5, 25.0)],
}

# Meal-schedule perturbations used for robustness checks in the extended
# benchmark. They are timing/size changes only, not physiological manipulations.
ROBUSTNESS_SCENARIOS = ("meal_timing_shift", "missed_meal", "late_snack")
