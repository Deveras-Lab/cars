#!/usr/bin/env python3
"""Build a consolidated smoke-scale comparison of current CaRS algorithms."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.experiment_analysis import write_smoke_algorithm_comparison  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="experiments/runs/algorithm_smoke_comparison.csv",
        help="Normalized row output path relative to the repository root.",
    )
    parser.add_argument(
        "--summary-output",
        default="experiments/runs/algorithm_smoke_comparison_summary.csv",
        help="Summary output path relative to the repository root.",
    )
    parser.add_argument(
        "--without-ablation",
        action="store_true",
        help="Compare only main smoke algorithms and skip local-search ablation configs.",
    )
    args = parser.parse_args()

    output, summary_output, row_count, summary_count = write_smoke_algorithm_comparison(
        ROOT,
        args.output,
        args.summary_output,
        include_ablation=not args.without_ablation,
    )
    print(f"wrote {row_count} normalized rows to {output.relative_to(ROOT)}")
    print(f"wrote {summary_count} summary rows to {summary_output.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
