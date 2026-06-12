#!/usr/bin/env python3
"""Compare GRASP+VND i40 against reduced memetic baselines on exact-known rows."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.experiment_analysis import write_grasp_i40_memetic_comparison  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--grasp-source",
        default="experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_summary.csv",
        help="GRASP+VND i40 summary CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--python-memetic-source",
        default="experiments/runs/comparison_memetic_p50_i10_r30.csv",
        help="Python memetic comparison CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--rust-memetic-source",
        default="experiments/runs/comparison_rust_memetic_p50_i10_r30.csv",
        help="Rust memetic comparison CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--output",
        default="experiments/runs/grasp_i40_vs_memetic_exact_noneuclidean.csv",
        help="Paired comparison CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--summary-output",
        default="experiments/runs/grasp_i40_vs_memetic_exact_noneuclidean_summary.csv",
        help="Comparison summary CSV path relative to the repository root.",
    )
    args = parser.parse_args()

    output, summary_output, row_count, summary_count = write_grasp_i40_memetic_comparison(
        ROOT,
        args.output,
        args.summary_output,
        grasp_source=args.grasp_source,
        python_memetic_source=args.python_memetic_source,
        rust_memetic_source=args.rust_memetic_source,
    )
    print(f"wrote {row_count} paired rows to {output.relative_to(ROOT)}")
    print(f"wrote {summary_count} summary rows to {summary_output.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
