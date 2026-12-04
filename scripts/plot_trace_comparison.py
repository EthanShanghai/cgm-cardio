"""Plot a paired 24-hour CGM trace: unsafe controller vs AI safety layer.

Uses the already-saved row-level traces, so no re-simulation is needed.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--traces", default="results/aid/aid_traces.csv")
    parser.add_argument("--output", default="results/aid_trace_comparison.png")
    parser.add_argument("--patient", default="adult#001")
    parser.add_argument("--scenario", default="nominal")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    frame = pd.read_csv(args.traces)
    subset = frame.loc[
        (frame["patient_id"] == args.patient)
        & (frame["scenario"] == args.scenario)
        & (frame["seed"] == args.seed)
    ]
    unsafe = subset.loc[subset["controller"] == "aggressive_no_safety"].copy()
    safe = subset.loc[subset["controller"] == "ai_logistic"].copy()
    if unsafe.empty or safe.empty:
        raise SystemExit(
            f"Missing paired traces for {args.patient}/{args.scenario}/seed{args.seed}: "
            f"unsafe={len(unsafe)}, ai_logistic={len(safe)}"
        )

    for part in (unsafe, safe):
        part["Time"] = pd.to_datetime(part["Time"])
        part["hour"] = part["Time"].dt.hour + part["Time"].dt.minute / 60.0
        part["CGM"] = pd.to_numeric(part["CGM"], errors="coerce")

    fig, axes = plt.subplots(2, 1, figsize=(10, 6.5), sharex=True)
    ax = axes[0]
    ax.plot(unsafe["hour"], unsafe["CGM"], color="#C0504D", linewidth=1.3, label="Aggressive, no safety")
    ax.plot(safe["hour"], safe["CGM"], color="#2E6AAD", linewidth=1.3, label="AI logistic safety layer")
    ax.axhline(70, color="#8B1A1A", linestyle="--", linewidth=0.9, label="70 mg/dL")
    ax.axhline(180, color="#B8860B", linestyle="--", linewidth=0.9, label="180 mg/dL")
    ax.set_ylabel("CGM (mg/dL)")
    ax.set_ylim(40, 350)
    ax.legend(fontsize=8, ncol=2, loc="upper right")
    ax.set_title(f"Paired 24 h in-silico trace: {args.patient}, {args.scenario}, seed {args.seed}")

    ax = axes[1]
    ax.fill_between(unsafe["hour"], 0, unsafe["insulin"], color="#C0504D", alpha=0.35, label="No safety")
    ax.fill_between(safe["hour"], 0, safe["insulin"], color="#2E6AAD", alpha=0.35, label="AI safety")
    ax.set_ylabel("Insulin rate (U/h)")
    ax.set_xlabel("Hour of day")
    ax.set_xlim(0, 24)
    ax.legend(fontsize=8, loc="upper right")
    fig.tight_layout()

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=180)
    print(f"wrote {output} ({len(unsafe)} points per arm)")


if __name__ == "__main__":
    main()
