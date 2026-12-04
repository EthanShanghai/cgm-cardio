"""Small synthetic demonstration; contains no participant or patient data."""
import numpy as np
import pandas as pd

from cgm_cardio import align_cgm_cardiac, cgm_metrics, rr_hrv_metrics


def main() -> None:
    timestamps = pd.date_range("2139-03-02 12:00", periods=36, freq="5min")
    glucose = 5.5 + 0.4 * np.sin(np.arange(36) / 3.0)
    rr = 800.0 + 15.0 * np.sin(np.arange(36) / 4.0)
    aligned = align_cgm_cardiac(
        pd.Series(glucose, index=timestamps),
        pd.Series(rr, index=timestamps),
    )
    print("Aligned rows:", len(aligned))
    print("CGM metrics:", cgm_metrics(aligned["cgm"]))
    print("HRV metrics:", rr_hrv_metrics(aligned["cardiac"]))


if __name__ == "__main__":
    main()
