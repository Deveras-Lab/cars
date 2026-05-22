#!/usr/bin/env python3
"""Compare a benchmark CSV with the paper tables."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.results import read_results  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("benchmark_csv")
    parser.add_argument("--output", default="experiments/runs/comparison.csv")
    args = parser.parse_args()

    paper = {}
    for file_name in ["paper_results_euclidean.csv", "paper_results_noneuclidean.csv"]:
        for row in read_results(ROOT / "data" / "processed" / file_name):
            paper[row.name] = row

    rows = []
    with (ROOT / args.benchmark_csv).open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            paper_row = paper[row["name"]]
            best = float(row["best"])
            rows.append(
                {
                    "name": row["name"],
                    "paper_memetic_min": paper_row.memetic_min,
                    "observed_best": best,
                    "observed_minus_paper": best - paper_row.memetic_min,
                    "paper_glpk_min": paper_row.glpk_min,
                    "observed_minus_glpk": best - paper_row.glpk_min,
                    "runs": row["runs"],
                    "population": row["population"],
                    "iterations": row["iterations"],
                    "total_time_s": row["total_time_s"],
                }
            )

    out_path = ROOT / args.output
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    better_or_equal = sum(1 for row in rows if float(row["observed_minus_paper"]) <= 0)
    print(f"wrote {len(rows)} rows to {out_path.relative_to(ROOT)}")
    print(f"observed best <= paper memetic min on {better_or_equal}/{len(rows)} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
