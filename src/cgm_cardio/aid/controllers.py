"""AID controllers and an AI hypoglycemia-safety wrapper."""
from __future__ import annotations

from collections import deque
from datetime import datetime

import numpy as np
import pandas as pd
from simglucose.controller.base import Action, Controller
from simglucose.controller.basal_bolus_ctrller import BBController

from .safety import FEATURE_COLUMNS


class AggressiveBBController(Controller):
    """A deliberately hypo-prone basal-bolus controller used to stress-test safety layers."""

    def __init__(self, factor: float = 1.8, target: float = 110.0):
        super().__init__(init_state=0)
        self.factor = factor
        self.base = BBController(target=target)

    def policy(self, observation, reward, done, **info):
        action = self.base.policy(observation, reward, done, **info)
        return Action(basal=max(0.0, action.basal * self.factor), bolus=max(0.0, action.bolus * self.factor))

    def reset(self):
        self.base.reset()
        self.state = self.init_state


class AISafeController(Controller):
    """Wrap a base controller with a predictive low-glucose suspend layer.

    The model sees only current and past CGM, insulin, meal and clock time.
    When predicted 30-minute hypoglycemia risk exceeds the threshold, the
    safety layer suspends insulin for that control step.
    """

    def __init__(self, base_controller: Controller, model, threshold: float = 0.35, hard_low: float = 70.0):
        super().__init__(init_state=0)
        self.base_controller = base_controller
        self.model = model
        self.threshold = threshold
        self.hard_low = hard_low
        self.history: deque[float] = deque(maxlen=6)
        self.risk_scores: list[float] = []
        self.suspend_flags: list[bool] = []

    def reset(self):
        self.base_controller.reset()
        self.history.clear()
        self.risk_scores = []
        self.suspend_flags = []
        self.state = self.init_state

    def _features(self, cgm: float, insulin_rate: float, meal: float, timestamp) -> pd.DataFrame:
        self.history.append(float(cgm))
        values = list(self.history)
        delta = values[-1] - values[-2] if len(values) >= 2 else 0.0
        if len(values) >= 2:
            slope = float(np.polyfit(np.arange(len(values)), np.asarray(values), 1)[0])
        else:
            slope = 0.0
        hour = 0.0
        if isinstance(timestamp, (datetime, pd.Timestamp)):
            hour = timestamp.hour + timestamp.minute / 60.0
        features = {
            "cgm": float(cgm),
            "cgm_delta": float(delta),
            "cgm_slope_6": slope,
            "cgm_mean_6": float(np.mean(values)),
            "cgm_std_6": float(np.std(values, ddof=1)) if len(values) >= 2 else 0.0,
            "insulin_rate": float(insulin_rate),
            "meal": float(meal),
            "hour_sin": float(np.sin(2 * np.pi * hour / 24.0)),
            "hour_cos": float(np.cos(2 * np.pi * hour / 24.0)),
        }
        return pd.DataFrame([features], columns=FEATURE_COLUMNS)

    def policy(self, observation, reward, done, **info):
        base_action = self.base_controller.policy(observation, reward, done, **info)
        cgm = float(observation.CGM)
        insulin_rate = float(base_action.basal + base_action.bolus)
        meal = float(info.get("meal", 0.0))
        timestamp = info.get("time")
        frame = self._features(cgm, insulin_rate, meal, timestamp)
        risk = float(self.model.predict_proba(frame)[0, 1])
        low_now = cgm < self.hard_low
        suspend = bool(risk >= self.threshold or low_now)
        self.risk_scores.append(risk)
        self.suspend_flags.append(suspend)
        if suspend:
            return Action(basal=0.0, bolus=0.0)
        return base_action

    @property
    def suspend_fraction(self) -> float:
        return float(np.mean(self.suspend_flags)) if self.suspend_flags else np.nan

    @property
    def mean_risk(self) -> float:
        return float(np.mean(self.risk_scores)) if self.risk_scores else np.nan
