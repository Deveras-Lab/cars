#!/usr/bin/env python3
"""Print a compact summary of the extracted paper benchmark tables."""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.results import read_results, summarize_results  # noqa: E402


def main() -> int:
    files = [
        ROOT / "data" / "processed" / "paper_results_euclidean.csv",
        ROOT / "data" / "processed" / "paper_results_noneuclidean.csv",
    ]
    all_rows = []
    for path in files:
        rows = read_results(path)
        all_rows.extend(rows)
        summary = summarize_results(rows)
        print(f"{path.name}: {summary}")

    print(f"combined: {summarize_results(all_rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
