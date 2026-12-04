"""General time-alignment utilities suitable for CGM and wearable signals."""
from __future__ import annotations

import pandas as pd


def interpolate_short_gaps(series: pd.Series, freq: str = "5min", max_gap: str = "15min") -> pd.Series:
    """Interpolate only missing spans whose bounding observations are close enough."""
    step = pd.Timedelta(freq)
    max_gap_td = pd.Timedelta(max_gap)
    if step <= pd.Timedelta(0) or max_gap_td < step:
        raise ValueError("freq must be positive and max_gap must be at least one freq interval")
    observed = series.dropna()
    if observed.empty:
        return series.copy()
    observed_times = pd.Series(observed.index, index=observed.index)
    previous = observed_times.reindex(series.index, method="ffill")
    following = observed_times.reindex(series.index, method="bfill")
    allowed = series.isna() & (following - previous <= max_gap_td)
    interpolated = series.interpolate(method="time", limit_area="inside")
    return interpolated.where(series.notna() | allowed)


def align_cgm_cardiac(
    cgm: pd.Series,
    cardiac: pd.Series,
    freq: str = "5min",
    max_gap: str = "15min",
    cardiac_agg: str = "median",
) -> pd.DataFrame:
    """Align CGM and cardiac series on a shared grid with explicit provenance.

    Parameters
    ----------
    cgm, cardiac:
        Numeric pandas Series with DatetimeIndex. Timezone awareness must match.
    freq:
        Output grid frequency, default 5 minutes.
    max_gap:
        Maximum internal gap to interpolate. Default 15 minutes.
    cardiac_agg:
        Aggregation used when multiple cardiac samples fall in one grid bin.

    Returns
    -------
    pandas.DataFrame
        Columns ``cgm``, ``cardiac``, ``cgm_observed``, ``cardiac_observed``,
        ``cgm_interpolated`` and ``cardiac_interpolated``. Values are never
        forward-filled beyond ``max_gap``.
    """
    if not isinstance(cgm.index, pd.DatetimeIndex) or not isinstance(cardiac.index, pd.DatetimeIndex):
        raise TypeError("Both inputs must have a pandas DatetimeIndex")
    if cgm.index.tz is None and cardiac.index.tz is not None:
        raise ValueError("Timezone mismatch: CGM is naive but cardiac is timezone-aware")
    if cgm.index.tz is not None and cardiac.index.tz is None:
        raise ValueError("Timezone mismatch: CGM is timezone-aware but cardiac is naive")
    if cgm.index.tz is not None and cardiac.index.tz is not None and cgm.index.tz != cardiac.index.tz:
        raise ValueError("Timezone mismatch: input timezones differ")
    if cgm.empty or cardiac.empty:
        return pd.DataFrame(columns=[
            "cgm", "cardiac", "cgm_observed", "cardiac_observed",
            "cgm_interpolated", "cardiac_interpolated",
        ], index=pd.DatetimeIndex([], name="timestamp"))

    step = pd.Timedelta(freq)
    max_gap_td = pd.Timedelta(max_gap)
    if step <= pd.Timedelta(0) or max_gap_td < step:
        raise ValueError("freq must be positive and max_gap must be at least one freq interval")

    start = max(cgm.index.min(), cardiac.index.min()).floor(freq)
    end = min(cgm.index.max(), cardiac.index.max()).floor(freq)
    if end < start:
        return pd.DataFrame(columns=[
            "cgm", "cardiac", "cgm_observed", "cardiac_observed",
            "cgm_interpolated", "cardiac_interpolated",
        ], index=pd.DatetimeIndex([], name="timestamp"))
    grid = pd.date_range(start, end, freq=freq, name="timestamp")

    cgm_clean = pd.to_numeric(cgm, errors="coerce").groupby(level=0).median().sort_index()
    cardiac_clean = pd.to_numeric(cardiac, errors="coerce").groupby(level=0).agg(cardiac_agg).sort_index()
    cgm_grid = cgm_clean.reindex(grid)
    cardiac_grid = cardiac_clean.reindex(grid)
    cgm_observed = cgm_grid.notna()
    cardiac_observed = cardiac_grid.notna()
    cgm_filled = interpolate_short_gaps(cgm_grid, freq=freq, max_gap=max_gap)
    cardiac_filled = interpolate_short_gaps(cardiac_grid, freq=freq, max_gap=max_gap)

    return pd.DataFrame({
        "cgm": cgm_filled,
        "cardiac": cardiac_filled,
        "cgm_observed": cgm_observed,
        "cardiac_observed": cardiac_observed,
        "cgm_interpolated": cgm_filled.notna() & ~cgm_observed,
        "cardiac_interpolated": cardiac_filled.notna() & ~cardiac_observed,
    })
