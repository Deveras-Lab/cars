#!/usr/bin/env python3
"""Run a deterministic local-search smoke experiment on small CaRS instances."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.baselines import build_baseline_manifest  # noqa: E402
from graph_optimization.local_search import (  # noqa: E402
    DEFAULT_NEIGHBORHOODS,
    LocalSearchConfig,
    run_local_search,
    sequential_solution,
)
from graph_optimization.parser import read_car_file  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="experiments/runs/local_search_smoke.csv",
        help="CSV path relative to the repository root.",
    )
    parser.add_argument("--passes", type=int, default=2)
    parser.add_argument(
        "--neighborhoods",
        default=",".join(DEFAULT_NEIGHBORHOODS),
        help="Comma-separated neighborhood names.",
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
    neighborhoods = tuple(name.strip() for name in args.neighborhoods.split(",") if name.strip())
    config = LocalSearchConfig(neighborhoods=neighborhoods, passes=args.passes)

    rows = []
    for relative_path in instance_paths:
        path = ROOT / relative_path
        instance = read_car_file(path).instance
        initial = sequential_solution(instance)
        result = run_local_search(instance, initial, config)
        exact_cost = exact_costs.get(instance.name)
        gap = None
        if exact_cost is not None:
            gap = 100.0 * (result.cost - exact_cost) / exact_cost
        rows.append(
            {
                "name": instance.name,
                "class": "noneuclidean" if instance.name.endswith("n") else "euclidean",
                "path": relative_path,
                "cities": instance.n_cities,
                "cars": instance.n_cars,
                "initial_cost": result.initial_cost,
                "best_cost": result.cost,
                "improvement": result.initial_cost - result.cost,
                "exact_cost": "" if exact_cost is None else exact_cost,
                "gap_to_exact_percent": "" if gap is None else f"{gap:.6f}",
                "evaluations": result.evaluations,
                "complete_evaluations": result.complete_evaluations,
                "fixed_route_dp_calls": result.fixed_route_dp_calls,
                "fixed_route_dp_states": result.fixed_route_dp_states,
                "fixed_route_dp_wall_s": f"{result.fixed_route_dp_wall_s:.6f}",
                "fixed_route_dp_cpu_s": f"{result.fixed_route_dp_cpu_s:.6f}",
                "fixed_route_dp_objective_evaluations": result.fixed_route_dp_objective_evaluations,
                "improvements": result.improvements,
                "elapsed_s": f"{result.elapsed_s:.6f}",
                "passes": args.passes,
                "neighborhoods": ";".join(neighborhoods),
                "status": "ok",
            }
        )
        print(
            f"{instance.name}: initial={result.initial_cost:.0f} "
            f"best={result.cost:.0f} evals={result.evaluations} "
            f"improvements={result.improvements}",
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


if __name__ == "__main__":
    raise SystemExit(main())
