#!/usr/bin/env python3
"""Run a focused GRASP+VND sensitivity grid for Arabia14n."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.grasp_vnd_experiment import (  # noqa: E402
    default_arabia14n_sensitivity_cases,
    write_grasp_vnd_sensitivity,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--seed-base", type=int, default=20260612)
    parser.add_argument(
        "--instance",
        default="data/instances/noneuclidean/Arabia14n.car",
        help="Instance path relative to the repository root.",
    )
    parser.add_argument(
        "--exact-source",
        default="experiments/runs/rust_exact_noneuclidean_upto14.csv",
        help="Exact-reference CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--output",
        default="experiments/runs/grasp_vnd_arabia14n_sensitivity_runs.csv",
        help="Raw sensitivity CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--summary-output",
        default="experiments/runs/grasp_vnd_arabia14n_sensitivity_summary.csv",
        help="Sensitivity summary CSV path relative to the repository root.",
    )
    args = parser.parse_args()

    cases = default_arabia14n_sensitivity_cases(runs=args.runs)
    output, summary_output, run_count, summary_count = write_grasp_vnd_sensitivity(
        ROOT,
        args.output,
        args.summary_output,
        args.instance,
        cases,
        seed_base=args.seed_base,
        exact_source=args.exact_source,
    )
    print(f"instance: {args.instance}")
    print(f"cases: {len(cases)}")
    print(f"wrote {run_count} run rows to {output.relative_to(ROOT)}")
    print(f"wrote {summary_count} summary rows to {summary_output.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
