#!/usr/bin/env python3
"""Run the exact DP smoke solver on paper instances until a state cap is hit."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.exact import solve_exact_dp  # noqa: E402
from graph_optimization.parser import read_car_file  # noqa: E402
from graph_optimization.results import read_results  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-states", type=int, default=2_000_000)
    parser.add_argument("--max-cities", type=int, default=13)
    parser.add_argument("--class-filter", choices=["euclidean", "noneuclidean", "all"], default="noneuclidean")
    parser.add_argument("--output", default="experiments/runs/exact_dp_partial.csv")
    args = parser.parse_args()

    paper_rows = []
    paper_rows.extend(read_results(ROOT / "data" / "processed" / "paper_results_euclidean.csv"))
    paper_rows.extend(read_results(ROOT / "data" / "processed" / "paper_results_noneuclidean.csv"))

    rows = []
    for row in paper_rows:
        class_dir = "euclidean" if row.name.endswith("e") else "noneuclidean"
        if args.class_filter != "all" and class_dir != args.class_filter:
            continue
        path = ROOT / "data" / "instances" / class_dir / f"{row.name}.car"
        instance = read_car_file(path).instance
        if instance.n_cities > args.max_cities:
            continue
        record = {
            "name": row.name,
            "class": class_dir,
            "cities": instance.n_cities,
            "paper_glpk_min": row.glpk_min,
            "cost": "",
            "elapsed_s": "",
            "states": "",
            "status": "ok",
        }
        try:
            result = solve_exact_dp(instance, max_states=args.max_states)
            record.update({"cost": result.cost, "elapsed_s": result.elapsed_s, "states": result.states})
            print(f"{row.name}: cost={result.cost} states={result.states} time={result.elapsed_s:.2f}s", flush=True)
        except Exception as error:
            record["status"] = f"{type(error).__name__}: {error}"
            print(f"{row.name}: {record['status']}", flush=True)
        rows.append(record)

    out_path = ROOT / args.output
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        print("no instances matched the requested filters", flush=True)
        return 1
    with out_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {out_path.relative_to(ROOT)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
