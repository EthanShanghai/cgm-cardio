"""Run the submission-oriented extended AID experiments.

All stages are in-silico and reuse the original patient-level split rules.
Run from the repository root with PYTHONPATH=src.
"""
from __future__ import annotations

import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=["thresholds", "seeds", "scenarios", "all"], default="all")
    parser.add_argument("--output-dir", default="results/aid_extended")
    parser.add_argument("--workers", type=int, default=1,
                        help="Serial by default. Values >1 use a small 2-process pool; "
                             "each Windows worker loads the full scientific stack and "
                             "large pools exhaust memory.")
    parser.add_argument("--hours", type=float, default=24.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--seeds", nargs="+", type=int, default=[7, 13, 21])
    args = parser.parse_args()

    from cgm_cardio.aid.extended import (
        run_scenario_robustness,
        run_seed_stability,
        run_threshold_sweep,
    )

    root = Path(args.output_dir)
    if args.stage in ("thresholds", "all"):
        print("[1/3] threshold sweep + strong baselines", flush=True)
        manifest = run_threshold_sweep(
            root / "thresholds", seed=args.seed, hours=args.hours, workers=args.workers
        )
        print("  ->", manifest["n_clinical_rows"], "clinical rows", flush=True)
    if args.stage in ("seeds", "all"):
        print("[2/3] multi-seed stability", flush=True)
        manifest = run_seed_stability(
            root / "seeds", seeds=tuple(args.seeds), base_seed=args.seed,
            hours=args.hours, workers=args.workers,
        )
        print("  ->", manifest["n_seed_model_pairs"], "seed-model pairs", flush=True)
    if args.stage in ("scenarios", "all"):
        print("[3/3] meal-scenario robustness", flush=True)
        manifest = run_scenario_robustness(
            root / "scenarios", seed=args.seed, hours=args.hours, workers=args.workers
        )
        print("  ->", manifest["n_clinical_rows"], "clinical rows", flush=True)
    print("done:", root.resolve(), flush=True)


if __name__ == "__main__":
    main()
