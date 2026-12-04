import pandas as pd
import pytest

from cgm_cardio.alignment import align_cgm_cardiac


def test_align_cgm_cardiac_marks_interpolation_and_provenance():
    times = pd.to_datetime(["2139-03-02 12:00", "2139-03-02 12:05", "2139-03-02 12:10"])
    cgm = pd.Series([5.0, 6.0, 7.0], index=times)
    cardiac = pd.Series([800.0, 810.0, 820.0], index=times)
    result = align_cgm_cardiac(cgm, cardiac)
    assert result["cgm"].tolist() == [5.0, 6.0, 7.0]
    assert result["cgm_observed"].all()
    assert not result["cgm_interpolated"].any()


def test_align_cgm_cardiac_does_not_fill_long_gap():
    cgm = pd.Series([5.0, 7.0], index=pd.to_datetime(["2139-03-02 12:00", "2139-03-02 12:30"]))
    cardiac = pd.Series([800.0, 820.0], index=cgm.index)
    result = align_cgm_cardiac(cgm, cardiac, max_gap="15min")
    assert pd.isna(result.loc["2139-03-02 12:10", "cgm"])
    assert pd.isna(result.loc["2139-03-02 12:20", "cgm"])


def test_align_cgm_cardiac_rejects_timezone_mismatch():
    naive = pd.Series([5.0], index=pd.to_datetime(["2139-03-02 12:00"]))
    aware = pd.Series([800.0], index=pd.to_datetime(["2139-03-02 12:00"], utc=True))
    with pytest.raises(ValueError, match="Timezone mismatch"):
        align_cgm_cardiac(naive, aware)


def test_align_cgm_cardiac_empty_input():
    empty = pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    result = align_cgm_cardiac(empty, empty)
    assert result.empty
    assert "cgm_observed" in result.columns
