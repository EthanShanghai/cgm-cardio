"""Data adapters for PhysioNet BUT CGM files.

The raw data are not distributed with this repository. See docs/DATA_CARD.md.
"""
from __future__ import annotations

from pathlib import Path
import re

import pandas as pd

from .alignment import interpolate_short_gaps


CGM_GAP_LIMIT_MIN = 15


def load_but_cgm(path: str | Path) -> pd.DataFrame:
    """Load one BUT CGM CSV and return a clean 5-minute glucose series.

    Parameters
    ----------
    path:
        File ending in ``*_CGM.csv``. Values are glucose in mmol/L.

    Returns
    -------
    pandas.DataFrame
        Columns ``timestamp`` (datetime64) and ``glucose`` (float, mmol/L).
        Rows outside the pre-specified plausible range [1.5, 30] are removed.
        Duplicate timestamps are aggregated by median.
    """
    frame = pd.read_csv(path, sep=";", encoding="utf-8-sig")
    required = {"Timestamp", "Glycemia"}
    if not required.issubset(frame.columns):
        raise ValueError(f"{path}: expected columns {sorted(required)}, got {list(frame.columns)}")
    out = frame.loc[:, ["Timestamp", "Glycemia"]].copy()
    out.columns = ["timestamp", "glucose"]
    out["timestamp"] = pd.to_datetime(out["timestamp"], errors="coerce")
    out["glucose"] = pd.to_numeric(out["glucose"], errors="coerce")
    out = out.dropna(subset=["timestamp"])
    out = out.loc[out["glucose"].between(1.5, 30.0)]
    out = out.groupby("timestamp", as_index=False)["glucose"].median()
    return out.sort_values("timestamp").reset_index(drop=True)


def load_but_hr_file(path: str | Path) -> pd.DataFrame:
    """Load one daily BUT HR CSV and return beat timestamps and clean RR.

    QRS positions are sample indices from midnight at 1,000 Hz. RR intervals
    outside [300, 2000] ms are treated as artifacts/ectopic beats and removed.
    """
    frame = pd.read_csv(path, sep=";")
    required = {"HR", "RR", "QRS"}
    if not required.issubset(frame.columns):
        raise ValueError(f"{path}: expected columns {sorted(required)}, got {list(frame.columns)}")
    qrs = pd.to_numeric(frame["QRS"], errors="coerce")
    rr = pd.to_numeric(frame["RR"], errors="coerce")
    valid = qrs.notna() & rr.between(300, 2000)
    frame = frame.loc[valid, ["RR", "QRS"]].copy()
    match = re.search(r"(\d{4}-\d{2}-\d{2})", Path(path).name)
    if match is None:
        raise ValueError(f"{path}: cannot find measurement date in filename")
    day = pd.Timestamp(match.group(1))
    seconds = qrs.loc[valid].astype(float) / 1000.0
    frame["rr_ms"] = frame.pop("RR").astype(float)
    frame["timestamp"] = day + pd.to_timedelta(seconds, unit="s")
    return frame.sort_values("timestamp").reset_index(drop=True)


def load_but_hr(folder: str | Path, measurement_id: str) -> pd.DataFrame:
    """Load and concatenate all daily HR files for one measurement folder."""
    folder = Path(folder)
    paths = sorted(path for path in folder.glob(f"{measurement_id}_*_HR.csv") if path.stat().st_size > 0)
    if not paths:
        raise FileNotFoundError(f"No non-empty HR files for {measurement_id} in {folder}")
    parts = [load_but_hr_file(path) for path in paths]
    beats = pd.concat(parts, ignore_index=True)
    return beats.drop_duplicates("timestamp").sort_values("timestamp").reset_index(drop=True)


def discover_measurements(data_root: str | Path) -> list[dict[str, str]]:
    """Discover BUT CGM measurement folders and their CGM CSV paths."""
    root = Path(data_root)
    records = []
    for path in sorted(root.glob("*/*_CGM.csv")):
        measurement_id = path.name.split("_")[0]
        if len(measurement_id) != 6 or not measurement_id.isdigit():
            continue
        records.append({
            "measurement_id": measurement_id,
            "participant_id": measurement_id[:3],
            "cgm_path": str(path),
        })
    return records


def load_participant_series(record: dict[str, str]) -> tuple[pd.DataFrame, pd.DataFrame | None]:
    """Load CGM and optional beat data for a discovered measurement record."""
    cgm = load_but_cgm(record["cgm_path"])
    beats = None
    hr_path = Path(record["cgm_path"]).parent
    if list(hr_path.glob(f"{record['measurement_id']}_*_HR.csv")):
        beats = load_but_hr(hr_path, record["measurement_id"])
    return cgm, beats


def resample_cgm(cgm: pd.DataFrame, max_gap_minutes: int = CGM_GAP_LIMIT_MIN) -> pd.DataFrame:
    """Resample CGM to a regular 5-minute grid, interpolating only short gaps."""
    if cgm.empty:
        return pd.DataFrame(columns=["timestamp", "glucose", "interpolated"])
    frame = cgm.copy()
    # Device timestamps drift by a few seconds; align to the nominal 5-minute grid.
    frame["timestamp"] = frame["timestamp"].dt.floor("5min")
    series = frame.groupby("timestamp")["glucose"].median().sort_index()
    grid = pd.date_range(series.index.min().floor("5min"), series.index.max().floor("5min"), freq="5min")
    regular = series.reindex(grid)
    # A gap is filled only if the bounding observations are within the limit.
    filled = interpolate_short_gaps(regular, freq="5min", max_gap=f"{max_gap_minutes}min")
    out = filled.rename("glucose").reset_index().rename(columns={"index": "timestamp"})
    out["interpolated"] = out["glucose"].notna() & regular.isna().to_numpy()
    return out
