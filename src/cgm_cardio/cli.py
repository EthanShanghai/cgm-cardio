"""Command-line interface for cgm-cardio."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import __version__
from .pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(prog="cgm-cardio", description="Reproducible CGM and AID safety analysis")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run = subparsers.add_parser("run", help="Run the BUT CGM exploratory signal pipeline")
    run.add_argument("--data-root", type=Path, default=Path("data/raw/but_cgm"))
    run.add_argument("--output-dir", type=Path, default=Path("results"))

    aid = subparsers.add_parser("aid-run", help="Run the simglucose AID AI-safety benchmark")
    aid.add_argument("--output-dir", type=Path, default=Path("results/aid"))
    aid.add_argument("--seed", type=int, default=42)
    aid.add_argument("--hours", type=float, default=24.0)
    aid.add_argument("--train-scenarios", nargs="+", default=["nominal"])
    aid.add_argument("--test-scenarios", nargs="+", default=["nominal", "meal_size_shift"])
    aid.add_argument("--models", nargs="+", default=["logistic", "random_forest", "mlp"])
    aid.add_argument("--threshold", type=float, default=0.35)

    args = parser.parse_args()
    if args.command == "run":
        manifest = run_pipeline(args.data_root, args.output_dir)
        print(json.dumps(manifest, indent=2, ensure_ascii=False))
    elif args.command == "aid-run":
        from .aid.benchmark import run_benchmark

        manifest = run_benchmark(
            output_dir=args.output_dir,
            seed=args.seed,
            hours=args.hours,
            train_scenarios=tuple(args.train_scenarios),
            test_scenarios=tuple(args.test_scenarios),
            model_names=tuple(args.models),
            threshold=args.threshold,
        )
        print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
