import pandas as pd

from cgm_cardio.io import load_but_cgm, load_but_hr_file, resample_cgm


def test_load_but_cgm_parses_semicolon_and_filters_implausible(tmp_path):
    path = tmp_path / "101001_CGM.csv"
    path.write_text("Timestamp;Glycemia\n2139-03-02 12:00:00;5.0\n2139-03-02 12:05:00;5.5\n2139-03-02 12:10:00;99\n", encoding="utf-8-sig")
    result = load_but_cgm(path)
    assert len(result) == 2
    assert result["glucose"].tolist() == [5.0, 5.5]


def test_resample_cgm_interpolates_short_gap():
    frame = pd.DataFrame({
        "timestamp": pd.to_datetime(["2139-03-02 12:00", "2139-03-02 12:10"]),
        "glucose": [5.0, 7.0],
    })
    result = resample_cgm(frame)
    assert len(result) == 3
    assert result["glucose"].tolist() == [5.0, 6.0, 7.0]
    assert result["interpolated"].tolist() == [False, True, False]


def test_resample_cgm_aligns_timestamp_drift():
    frame = pd.DataFrame({
        "timestamp": pd.to_datetime(["2139-03-02 12:00:14", "2139-03-02 12:05:13", "2139-03-02 12:10:12"]),
        "glucose": [5.0, 6.0, 7.0],
    })
    result = resample_cgm(frame)
    assert result["timestamp"].tolist() == list(pd.to_datetime([
        "2139-03-02 12:00", "2139-03-02 12:05", "2139-03-02 12:10"
    ]))
    assert result["glucose"].tolist() == [5.0, 6.0, 7.0]


def test_load_but_hr_file_uses_filename_date_and_qrs_sampling(tmp_path):
    path = tmp_path / "101001_2139-03-02_HR.csv"
    path.write_text("HR;RR;QRS\n75;800;1000\n75;810;2000\n1;100;3000\n", encoding="utf-8")
    result = load_but_hr_file(path)
    assert len(result) == 2
    assert result.loc[0, "timestamp"] == pd.Timestamp("2139-03-02 00:00:01")
    assert result.loc[1, "timestamp"] == pd.Timestamp("2139-03-02 00:00:02")
