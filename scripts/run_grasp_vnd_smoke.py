#!/usr/bin/env python3
"""Run a small reproducible GRASP+VND smoke experiment on CaRS instances."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from statistics import mean, median, stdev
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.baselines import build_baseline_manifest  # noqa: E402
from graph_optimization.grasp_vnd import GRASPVNDConfig, run_grasp_vnd  # noqa: E402
from graph_optimization.parser import read_car_file  # noqa: E402
from graph_optimization.results import read_results  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--iterations", type=int, default=10)
    parser.add_argument("--rcl-size", type=int, default=3)
    parser.add_argument("--local-search-passes", type=int, default=1)
    parser.add_argument("--seed-base", type=int, default=20260612)
    parser.add_argument(
        "--output",
        default="experiments/runs/grasp_vnd_smoke_runs.csv",
        help="Raw run CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--summary-output",
        default="experiments/runs/grasp_vnd_smoke_summary.csv",
        help="Aggregate CSV path relative to the repository root.",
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
    paper_memetic = _read_paper_memetic()
    config = GRASPVNDConfig(
        iterations=args.iterations,
        rcl_size=args.rcl_size,
        local_search_passes=args.local_search_passes,
    )

    run_rows = []
    for instance_index, relative_path in enumerate(instance_paths):
        path = ROOT / relative_path
        instance = read_car_file(path).instance
        exact_cost = exact_costs.get(instance.name)
        paper_memetic_min = paper_memetic.get(instance.name)
        for run in range(args.runs):
            seed = args.seed_base + instance_index * 1000 + run
            result = run_grasp_vnd(instance, seed=seed, config=config)
            exact_gap = _gap(result.cost, exact_cost)
            paper_gap = _gap(result.cost, paper_memetic_min)
            run_rows.append(
                {
                    "name": instance.name,
                    "class": "noneuclidean" if instance.name.endswith("n") else "euclidean",
                    "path": relative_path,
                    "cities": instance.n_cities,
                    "cars": instance.n_cars,
                    "run": run,
                    "seed": seed,
                    "best_cost": result.cost,
                    "exact_cost": "" if exact_cost is None else exact_cost,
                    "gap_to_exact_percent": "" if exact_gap is None else f"{exact_gap:.6f}",
                    "paper_memetic_min": "" if paper_memetic_min is None else paper_memetic_min,
                    "gap_to_paper_memetic_percent": "" if paper_gap is None else f"{paper_gap:.6f}",
                    "iterations": result.iterations,
                    "rcl_size": args.rcl_size,
                    "evaluations": result.evaluations,
                    "complete_evaluations": result.complete_evaluations,
                    "construction_evaluations": result.construction_evaluations,
                    "local_search_evaluations": result.local_search_evaluations,
                    "fixed_route_dp_calls": result.fixed_route_dp_calls,
                    "fixed_route_dp_states": result.fixed_route_dp_states,
                    "fixed_route_dp_wall_s": f"{result.fixed_route_dp_wall_s:.6f}",
                    "fixed_route_dp_cpu_s": f"{result.fixed_route_dp_cpu_s:.6f}",
                    "fixed_route_dp_objective_evaluations": result.fixed_route_dp_objective_evaluations,
                    "local_improvements": result.local_improvements,
                    "best_updates": result.best_updates,
                    "construction_best": result.construction_best,
                    "construction_mean": result.construction_mean,
                    "elapsed_s": f"{result.elapsed_s:.6f}",
                    "best_elapsed_s": f"{result.best_elapsed_s:.6f}",
                    "status": "ok",
                }
            )
        print(f"{instance.name}: {args.runs} GRASP+VND runs complete", flush=True)

    summary_rows = _summarize_runs(run_rows)
    _write_csv(ROOT / args.output, run_rows)
    _write_csv(ROOT / args.summary_output, summary_rows)
    print(f"wrote {len(run_rows)} run rows to {args.output}")
    print(f"wrote {len(summary_rows)} summary rows to {args.summary_output}")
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


def _read_paper_memetic() -> dict[str, float]:
    rows = {}
    for file_name in ("paper_results_euclidean.csv", "paper_results_noneuclidean.csv"):
        for row in read_results(ROOT / "data" / "processed" / file_name):
            rows[row.name] = row.memetic_min
    return rows


def _gap(observed: float, reference: float | None) -> float | None:
    if reference is None:
        return None
    return 100.0 * (observed - reference) / reference


def _summarize_runs(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    grouped: dict[str, list[dict[str, object]]] = {}
    for row in rows:
        grouped.setdefault(str(row["name"]), []).append(row)

    summaries = []
    for name, group in grouped.items():
        costs = [float(row["best_cost"]) for row in group]
        times = [float(row["elapsed_s"]) for row in group]
        best = min(costs)
        first = group[0]
        exact_cost = first["exact_cost"]
        paper_memetic_min = first["paper_memetic_min"]
        summaries.append(
            {
                "name": name,
                "class": first["class"],
                "path": first["path"],
                "runs": len(group),
                "iterations": first["iterations"],
                "rcl_size": first["rcl_size"],
                "best": best,
                "mean": mean(costs),
                "stdev": stdev(costs) if len(costs) > 1 else 0.0,
                "median": median(costs),
                "frequency": sum(1 for cost in costs if cost == best),
                "mean_time_s": mean(times),
                "best_time_to_best_s": min(float(row["best_elapsed_s"]) for row in group if float(row["best_cost"]) == best),
                "mean_evaluations": mean(float(row["evaluations"]) for row in group),
                "mean_complete_evaluations": mean(float(row.get("complete_evaluations", 0)) for row in group),
                "mean_construction_evaluations": mean(float(row.get("construction_evaluations", 0)) for row in group),
                "mean_local_search_evaluations": mean(float(row.get("local_search_evaluations", 0)) for row in group),
                "mean_fixed_route_dp_calls": mean(float(row.get("fixed_route_dp_calls", 0)) for row in group),
                "mean_fixed_route_dp_states": mean(float(row.get("fixed_route_dp_states", 0)) for row in group),
                "mean_fixed_route_dp_wall_s": mean(float(row.get("fixed_route_dp_wall_s", 0)) for row in group),
                "mean_fixed_route_dp_cpu_s": mean(float(row.get("fixed_route_dp_cpu_s", 0)) for row in group),
                "mean_fixed_route_dp_objective_evaluations": mean(
                    float(row.get("fixed_route_dp_objective_evaluations", 0)) for row in group
                ),
                "exact_cost": exact_cost,
                "gap_to_exact_percent": "" if exact_cost == "" else f"{_gap(best, float(exact_cost)):.6f}",
                "paper_memetic_min": paper_memetic_min,
                "gap_to_paper_memetic_percent": ""
                if paper_memetic_min == ""
                else f"{_gap(best, float(paper_memetic_min)):.6f}",
                "evidence_label": "new_heuristic_result",
            }
        )
    return summaries


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    raise SystemExit(main())
