#!/usr/bin/env python3
"""Run a small instrumentation smoke for objective-evaluation budgets."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.grasp_vnd import GRASPVNDConfig, run_grasp_vnd  # noqa: E402
from graph_optimization.grasp_vnd_experiment import exact_noneuclidean_instance_paths  # noqa: E402
from graph_optimization.memetic import MemeticConfig, run_memetic  # noqa: E402
from graph_optimization.parser import read_car_file  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--seed-base", type=int, default=20260612)
    parser.add_argument("--max-cities", type=int, default=10)
    parser.add_argument("--grasp-iterations", type=int, default=3)
    parser.add_argument("--grasp-rcl-size", type=int, default=2)
    parser.add_argument("--grasp-local-search-passes", type=int, default=1)
    parser.add_argument("--memetic-population", type=int, default=10)
    parser.add_argument("--memetic-iterations", type=int, default=2)
    parser.add_argument("--memetic-local-passes", type=int, default=1)
    parser.add_argument(
        "--exact-source",
        default="experiments/runs/rust_exact_noneuclidean_upto14.csv",
        help="Exact-reference CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--output",
        default="experiments/runs/evaluation_budget_smoke.csv",
        help="Output CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--instances",
        nargs="*",
        help="Optional instance paths relative to the repository root.",
    )
    args = parser.parse_args()

    instance_paths = args.instances or exact_noneuclidean_instance_paths(
        ROOT,
        exact_source=args.exact_source,
        max_cities=args.max_cities,
    )[:3]
    exact_costs = _read_exact_costs(ROOT / args.exact_source)
    rows = []

    grasp_config = GRASPVNDConfig(
        iterations=args.grasp_iterations,
        rcl_size=args.grasp_rcl_size,
        local_search_passes=args.grasp_local_search_passes,
    )
    memetic_config = MemeticConfig(
        population_size=args.memetic_population,
        iterations=args.memetic_iterations,
        local_passes=args.memetic_local_passes,
    )

    for instance_index, relative_path in enumerate(instance_paths):
        instance = read_car_file(ROOT / relative_path).instance
        exact_cost = exact_costs.get(instance.name)
        for run in range(args.runs):
            seed = args.seed_base + instance_index * 1000 + run
            grasp = run_grasp_vnd(instance, seed=seed, config=grasp_config)
            rows.append(
                _row(
                    instance,
                    relative_path,
                    run,
                    seed,
                    "grasp_vnd",
                    grasp.cost,
                    grasp.elapsed_s,
                    grasp.evaluations,
                    exact_cost,
                    (
                        f"iterations={args.grasp_iterations};rcl_size={args.grasp_rcl_size};"
                        f"local_search_passes={args.grasp_local_search_passes}"
                    ),
                    construction_evaluations=grasp.construction_evaluations,
                    local_search_evaluations=grasp.local_search_evaluations,
                )
            )

            memetic = run_memetic(instance, seed=seed, config=memetic_config)
            rows.append(
                _row(
                    instance,
                    relative_path,
                    run,
                    seed,
                    "memetic",
                    memetic.cost,
                    memetic.elapsed_s,
                    memetic.evaluations,
                    exact_cost,
                    (
                        f"population={args.memetic_population};iterations={args.memetic_iterations};"
                        f"local_passes={args.memetic_local_passes}"
                    ),
                )
            )

    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    output_label = output.relative_to(ROOT) if output.is_relative_to(ROOT) else output
    print(f"instances: {len(instance_paths)}")
    print(f"wrote {len(rows)} rows to {output_label}")
    return 0


def _row(
    instance,
    relative_path: str,
    run: int,
    seed: int,
    algorithm: str,
    cost: float,
    elapsed_s: float,
    evaluations: int,
    exact_cost: float | None,
    parameter_signature: str,
    *,
    construction_evaluations: int | str = "",
    local_search_evaluations: int | str = "",
) -> dict[str, object]:
    gap = "" if exact_cost is None else f"{_gap(cost, exact_cost):.6f}"
    return {
        "protocol_label": "evaluation_budget_smoke",
        "algorithm": algorithm,
        "name": instance.name,
        "class": "noneuclidean" if instance.name.endswith("n") else "euclidean",
        "path": relative_path,
        "cities": instance.n_cities,
        "cars": instance.n_cars,
        "run": run,
        "seed": seed,
        "best_cost": cost,
        "exact_cost": "" if exact_cost is None else exact_cost,
        "gap_to_exact_percent": gap,
        "evaluations": evaluations,
        "construction_evaluations": construction_evaluations,
        "local_search_evaluations": local_search_evaluations,
        "work_units_kind": "solution_cost_calls",
        "elapsed_s": f"{elapsed_s:.6f}",
        "parameter_signature": parameter_signature,
        "budget_note": "counts_full_solution_cost_calls_excludes_edge_cost_probes",
        "evidence_label": "diagnostic_evidence",
        "analysis_scope": "budget_instrumentation_smoke",
        "status": "ok",
    }


def _read_exact_costs(path: Path) -> dict[str, float]:
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as handle:
        return {
            row["name"]: float(row["cost"])
            for row in csv.DictReader(handle)
            if row.get("status") == "ok"
        }


def _gap(observed: float, reference: float) -> float:
    return 100.0 * (observed - reference) / reference


if __name__ == "__main__":
    raise SystemExit(main())
