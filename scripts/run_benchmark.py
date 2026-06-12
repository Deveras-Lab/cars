#!/usr/bin/env python3
"""Run CaRS-variant benchmark jobs."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from statistics import mean
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.memetic import MemeticConfig, run_memetic  # noqa: E402
from graph_optimization.parser import read_car_file  # noqa: E402
from graph_optimization.results import read_results  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--population", type=int, default=150)
    parser.add_argument("--instances", choices=["paper", "all"], default="paper")
    parser.add_argument("--seed-base", type=int, default=20260522)
    parser.add_argument("--output", default="experiments/runs/memetic_benchmark.csv")
    args = parser.parse_args()

    config = MemeticConfig(population_size=args.population, iterations=args.iterations)
    instance_paths = _paper_instance_paths() if args.instances == "paper" else sorted((ROOT / "data" / "instances").glob("*/*.car"))
    out_path = ROOT / args.output
    out_path.parent.mkdir(parents=True, exist_ok=True)

    started = perf_counter()
    rows = []
    for instance_index, path in enumerate(instance_paths):
        parsed = read_car_file(path)
        instance = parsed.instance
        run_costs = []
        run_times = []
        run_evaluations = []
        best_cost = None
        for run in range(args.runs):
            seed = args.seed_base + instance_index * 1000 + run
            result = run_memetic(instance, seed=seed, config=config)
            run_costs.append(result.cost)
            run_times.append(result.elapsed_s)
            run_evaluations.append(result.evaluations)
            best_cost = result.cost if best_cost is None else min(best_cost, result.cost)
        frequency = sum(1 for cost in run_costs if cost == best_cost)
        row = {
            "name": instance.name,
            "path": str(path.relative_to(ROOT)),
            "runs": args.runs,
            "population": args.population,
            "iterations": args.iterations,
            "best": best_cost,
            "mean": mean(run_costs),
            "frequency": frequency,
            "total_time_s": sum(run_times),
            "mean_time_s": mean(run_times),
            "total_evaluations": sum(run_evaluations),
            "mean_evaluations": mean(run_evaluations),
        }
        rows.append(row)
        print(
            f"{instance.name}: best={row['best']} mean={row['mean']:.2f} "
            f"freq={frequency}/{args.runs} time={row['total_time_s']:.2f}s",
            flush=True,
        )

    with out_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {out_path.relative_to(ROOT)} in {perf_counter() - started:.2f}s")
    return 0


def _paper_instance_paths() -> list[Path]:
    rows = []
    rows.extend(read_results(ROOT / "data" / "processed" / "paper_results_euclidean.csv"))
    rows.extend(read_results(ROOT / "data" / "processed" / "paper_results_noneuclidean.csv"))
    paths = []
    for row in rows:
        class_dir = "euclidean" if row.name.endswith("e") else "noneuclidean"
        paths.append(ROOT / "data" / "instances" / class_dir / f"{row.name}.car")
    return paths


if __name__ == "__main__":
    raise SystemExit(main())
