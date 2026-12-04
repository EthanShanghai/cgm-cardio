"""Reproducible simglucose cohort simulation helpers."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Callable, Iterable

import pandas as pd
from simglucose.actuator.pump import InsulinPump
from simglucose.controller.base import Controller
from simglucose.patient.t1dpatient import T1DPatient
from simglucose.sensor.cgm import CGMSensor
from simglucose.simulation.env import T1DSimEnv
from simglucose.simulation.scenario import CustomScenario
from simglucose.simulation.sim_engine import SimObj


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

# Scenarios used for robustness checks in the extended benchmark. They are
# perturbations of the same meal schedule, not physiological manipulations.
ROBUSTNESS_SCENARIOS = ("meal_timing_shift", "missed_meal", "late_snack")


def build_env(patient_name: str, scenario_name: str, seed: int, patient_index: int = 0) -> T1DSimEnv:
    """Construct one deterministic virtual-patient environment."""
    if scenario_name not in SCENARIOS:
        raise ValueError(f"Unknown scenario {scenario_name}; choose from {sorted(SCENARIOS)}")
    start_time = datetime(2018, 1, 1, 0, 0, 0)
    scenario = CustomScenario(start_time=start_time, scenario=SCENARIOS[scenario_name])
    patient = T1DPatient.withName(patient_name, random_init_bg=True, seed=seed + patient_index * 17)
    sensor = CGMSensor.withName("Dexcom", seed=seed + patient_index * 31)
    pump = InsulinPump.withName("Insulet")
    return T1DSimEnv(patient, sensor, pump, scenario)


def run_one(
    patient_name: str,
    scenario_name: str,
    seed: int,
    controller_factory: Callable[[], Controller],
    hours: float = 24.0,
    patient_index: int = 0,
    controller_name: str = "controller",
) -> tuple[pd.DataFrame, Controller]:
    """Run one 24-hour in-silico experiment and return its trace."""
    env = build_env(patient_name, scenario_name, seed, patient_index)
    controller = controller_factory()
    sim = SimObj(env, controller, timedelta(hours=hours), animate=False, path=None)
    sim.simulate()
    trace = sim.results().reset_index()
    trace_id = f"{patient_name}_{scenario_name}_seed{seed}_{controller_name}"
    trace.attrs.update({
        "trace_id": trace_id,
        "patient_id": patient_name,
        "patient_name": patient_name,
        "scenario": scenario_name,
        "seed": seed,
        "controller": controller_name,
        "hours": hours,
    })
    for key, value in trace.attrs.items():
        trace[key] = value
    return trace, controller


def run_cohort(
    controller_factory: Callable[[], Controller],
    patient_names: Iterable[str],
    scenarios: Iterable[str],
    seed: int = 42,
    hours: float = 24.0,
    controller_name: str = "controller",
) -> tuple[list[pd.DataFrame], list[Controller]]:
    """Run a controller across a virtual cohort and scenario set."""
    traces, controllers = [], []
    patient_names = list(patient_names)
    scenarios = list(scenarios)
    for scenario_name in scenarios:
        for index, patient_name in enumerate(patient_names):
            trace, controller = run_one(
                patient_name,
                scenario_name,
                seed,
                controller_factory,
                hours=hours,
                patient_index=index,
                controller_name=controller_name,
            )
            traces.append(trace)
            controllers.append(controller)
    return traces, controllers
