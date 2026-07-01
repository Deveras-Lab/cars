#!/usr/bin/env python3
"""Run fixed-route car/segment reoptimization on validation CaRS instances."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.baselines import build_baseline_manifest  # noqa: E402
from graph_optimization.cars import solution_cost  # noqa: E402
from graph_optimization.fixed_route import optimize_cars_for_solution  # noqa: E402
from graph_optimization.local_search import sequential_solution  # noqa: E402
from graph_optimization.parser import read_car_file  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="experiments/runs/fixed_route_reopt_smoke.csv",
        help="CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--instances",
        nargs="*",
        help="Optional instance paths relative to the repository root.",
    )
    args = parser.parse_args()

    manifest = build_baseline_manifest(ROOT)
    instance_paths = args.instances or manifest["recommended_first_research_cycle"]["validation_instances"]
    exact_costs = _read_exact_costs(ROOT / "experiments" / "runs" / "rust_exact_noneuclidean_upto14.csv")
    rows = []

    for relative_path in instance_paths:
        path = ROOT / relative_path
        instance = read_car_file(path).instance
        initial = sequential_solution(instance)
        initial_cost = solution_cost(instance, initial)
        result = optimize_cars_for_solution(instance, initial)
        exact_cost = exact_costs.get(instance.name)
        gap = _gap(result.cost, exact_cost)
        rows.append(
            {
                "name": instance.name,
                "class": "noneuclidean" if instance.name.endswith("n") else "euclidean",
                "path": relative_path,
                "cities": instance.n_cities,
                "cars": instance.n_cars,
                "initial_cost": initial_cost,
                "best_cost": result.cost,
                "improvement": initial_cost - result.cost,
                "exact_cost": "" if exact_cost is None else exact_cost,
                "gap_to_exact_percent": "" if gap is None else f"{gap:.6f}",
                "segments": result.segments,
                "start_city": result.start_city,
                "states": result.states,
                "objective_evaluations": result.objective_evaluations,
                "elapsed_s": f"{result.elapsed_s:.6f}",
                "cpu_s": f"{result.cpu_s:.6f}",
                "evidence_label": "new_heuristic_result",
                "status": "ok",
            }
        )
        print(
            f"{instance.name}: initial={initial_cost:.0f} "
            f"fixed-route={result.cost:.0f} segments={result.segments}",
            flush=True,
        )

    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {output.relative_to(ROOT)}")
    return 0


def _read_exact_costs(path: Path) -> dict[str, float]:
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as handle:
        return {
            row["name"]: float(row["cost"])
            for row in csv.DictReader(handle)
            if row.get("status") == "ok"
        }


def _gap(observed: float, reference: float | None) -> float | None:
    if reference is None:
        return None
    return 100.0 * (observed - reference) / reference


if __name__ == "__main__":
    raise SystemExit(main())
