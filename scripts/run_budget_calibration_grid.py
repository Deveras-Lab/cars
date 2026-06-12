#!/usr/bin/env python3
"""Run a small parameter grid to calibrate objective-evaluation budgets."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, median, stdev
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.grasp_vnd import GRASPVNDConfig, run_grasp_vnd  # noqa: E402
from graph_optimization.grasp_vnd_experiment import exact_noneuclidean_instance_paths  # noqa: E402
from graph_optimization.memetic import MemeticConfig, run_memetic  # noqa: E402
from graph_optimization.parser import read_car_file  # noqa: E402


@dataclass(frozen=True)
class GraspGridConfig:
    label: str
    iterations: int
    rcl_size: int
    local_search_passes: int


@dataclass(frozen=True)
class MemeticGridConfig:
    label: str
    population_size: int
    iterations: int
    local_passes: int


DEFAULT_GRASP_CONFIGS = (
    "grasp_i1_rcl2_lsp1:1:2:1",
    "grasp_i3_rcl2_lsp1:3:2:1",
    "grasp_i5_rcl3_lsp1:5:3:1",
)
DEFAULT_MEMETIC_CONFIGS = (
    "memetic_p6_i1_lp1:6:1:1",
    "memetic_p10_i2_lp1:10:2:1",
    "memetic_p20_i3_lp1:20:3:1",
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=2)
    parser.add_argument("--seed-base", type=int, default=20260612)
    parser.add_argument("--max-cities", type=int, default=10)
    parser.add_argument("--grasp-config", action="append", default=[])
    parser.add_argument("--memetic-config", action="append", default=[])
    parser.add_argument(
        "--exact-source",
        default="experiments/runs/rust_exact_noneuclidean_upto14.csv",
        help="Exact-reference CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--output",
        default="experiments/runs/budget_calibration_grid.csv",
        help="Raw run CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--summary-output",
        default="experiments/runs/budget_calibration_grid_summary.csv",
        help="Summary CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--instances",
        nargs="*",
        help="Optional instance paths relative to the repository root.",
    )
    args = parser.parse_args()

    grasp_configs = [
        _parse_grasp_config(text)
        for text in (args.grasp_config if args.grasp_config else DEFAULT_GRASP_CONFIGS)
    ]
    memetic_configs = [
        _parse_memetic_config(text)
        for text in (args.memetic_config if args.memetic_config else DEFAULT_MEMETIC_CONFIGS)
    ]
    instance_paths = args.instances or exact_noneuclidean_instance_paths(
        ROOT,
        exact_source=args.exact_source,
        max_cities=args.max_cities,
    )[:3]
    exact_costs = _read_exact_costs(ROOT / args.exact_source)

    rows: list[dict[str, Any]] = []
    for instance_index, relative_path in enumerate(instance_paths):
        instance = read_car_file(ROOT / relative_path).instance
        exact_cost = exact_costs.get(instance.name)
        for config_index, config in enumerate(grasp_configs):
            algorithm_config = GRASPVNDConfig(
                iterations=config.iterations,
                rcl_size=config.rcl_size,
                local_search_passes=config.local_search_passes,
            )
            for run in range(args.runs):
                seed = args.seed_base + instance_index * 1000 + config_index * 100 + run
                result = run_grasp_vnd(instance, seed=seed, config=algorithm_config)
                rows.append(
                    _row(
                        instance,
                        relative_path,
                        run,
                        seed,
                        "grasp_vnd",
                        config.label,
                        result.cost,
                        result.elapsed_s,
                        result.evaluations,
                        exact_cost,
                        (
                            f"iterations={config.iterations};rcl_size={config.rcl_size};"
                            f"local_search_passes={config.local_search_passes}"
                        ),
                        construction_evaluations=result.construction_evaluations,
                        local_search_evaluations=result.local_search_evaluations,
                    )
                )
        for config_index, config in enumerate(memetic_configs):
            algorithm_config = MemeticConfig(
                population_size=config.population_size,
                iterations=config.iterations,
                local_passes=config.local_passes,
            )
            for run in range(args.runs):
                seed = args.seed_base + instance_index * 1000 + config_index * 100 + run
                result = run_memetic(instance, seed=seed, config=algorithm_config)
                rows.append(
                    _row(
                        instance,
                        relative_path,
                        run,
                        seed,
                        "memetic",
                        config.label,
                        result.cost,
                        result.elapsed_s,
                        result.evaluations,
                        exact_cost,
                        (
                            f"population={config.population_size};iterations={config.iterations};"
                            f"local_passes={config.local_passes}"
                        ),
                    )
                )

    summary_rows = _summarize(rows)
    output = ROOT / args.output
    summary_output = ROOT / args.summary_output
    _write_csv(output, rows)
    _write_csv(summary_output, summary_rows)
    print(f"instances: {len(instance_paths)}")
    print(f"configs: {len(grasp_configs) + len(memetic_configs)}")
    print(f"wrote {len(rows)} rows to {_display_path(output)}")
    print(f"wrote {len(summary_rows)} summary rows to {_display_path(summary_output)}")
    return 0


def _parse_grasp_config(text: str) -> GraspGridConfig:
    parts = text.split(":")
    if len(parts) != 4:
        raise ValueError("GRASP config format must be label:iterations:rcl_size:local_search_passes")
    return GraspGridConfig(parts[0], int(parts[1]), int(parts[2]), int(parts[3]))


def _parse_memetic_config(text: str) -> MemeticGridConfig:
    parts = text.split(":")
    if len(parts) != 4:
        raise ValueError("memetic config format must be label:population:iterations:local_passes")
    return MemeticGridConfig(parts[0], int(parts[1]), int(parts[2]), int(parts[3]))


def _row(
    instance,
    relative_path: str,
    run: int,
    seed: int,
    algorithm: str,
    config_label: str,
    cost: float,
    elapsed_s: float,
    evaluations: int,
    exact_cost: float | None,
    parameter_signature: str,
    *,
    construction_evaluations: int | str = "",
    local_search_evaluations: int | str = "",
) -> dict[str, Any]:
    gap = "" if exact_cost is None else _gap(cost, exact_cost)
    return {
        "protocol_label": "budget_calibration_grid",
        "algorithm": algorithm,
        "config_label": config_label,
        "name": instance.name,
        "class": "noneuclidean" if instance.name.endswith("n") else "euclidean",
        "path": relative_path,
        "cities": instance.n_cities,
        "cars": instance.n_cars,
        "run": run,
        "seed": seed,
        "best_cost": cost,
        "exact_cost": "" if exact_cost is None else exact_cost,
        "gap_to_exact_percent": "" if gap == "" else f"{gap:.6f}",
        "evaluations": evaluations,
        "construction_evaluations": construction_evaluations,
        "local_search_evaluations": local_search_evaluations,
        "work_units_kind": "solution_cost_calls",
        "elapsed_s": f"{elapsed_s:.6f}",
        "parameter_signature": parameter_signature,
        "budget_note": "calibration_grid_not_equal_budget",
        "evidence_label": "diagnostic_evidence",
        "analysis_scope": "budget_calibration_grid",
        "status": "ok",
    }


def _summarize(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault((row["algorithm"], row["config_label"]), []).append(row)

    summaries: list[dict[str, Any]] = []
    for (algorithm, config_label), group in sorted(grouped.items()):
        costs = [float(row["best_cost"]) for row in group]
        times = [float(row["elapsed_s"]) for row in group]
        evaluations = [float(row["evaluations"]) for row in group]
        gaps = [_float_or_none(row["gap_to_exact_percent"]) for row in group]
        gaps = [gap for gap in gaps if gap is not None]
        exact_best_by_instance = _exact_best_count(group)
        summaries.append(
            {
                "protocol_label": "budget_calibration_grid",
                "algorithm": algorithm,
                "config_label": config_label,
                "instances": len({row["name"] for row in group}),
                "rows": len(group),
                "runs_per_instance": _runs_per_instance(group),
                "exact_match_rows": sum(
                    1
                    for row in group
                    if row["exact_cost"] != "" and float(row["best_cost"]) == float(row["exact_cost"])
                ),
                "exact_best_instances": exact_best_by_instance,
                "mean_best_cost": mean(costs),
                "mean_gap_to_exact_percent": "" if not gaps else mean(gaps),
                "median_gap_to_exact_percent": "" if not gaps else median(gaps),
                "worst_gap_to_exact_percent": "" if not gaps else max(gaps),
                "mean_time_s": mean(times),
                "mean_evaluations": mean(evaluations),
                "median_evaluations": median(evaluations),
                "stdev_evaluations": stdev(evaluations) if len(evaluations) > 1 else 0.0,
                "work_units_kind": "solution_cost_calls",
                "parameter_signature": group[0]["parameter_signature"],
                "evidence_label": "diagnostic_evidence",
                "analysis_scope": "budget_calibration_grid",
                "budget_note": "calibration_grid_not_equal_budget",
            }
        )
    return summaries


def _exact_best_count(group: list[dict[str, Any]]) -> int:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in group:
        grouped.setdefault(row["name"], []).append(row)
    count = 0
    for rows in grouped.values():
        exact_cost = _float_or_none(rows[0]["exact_cost"])
        if exact_cost is None:
            continue
        if min(float(row["best_cost"]) for row in rows) == exact_cost:
            count += 1
    return count


def _runs_per_instance(group: list[dict[str, Any]]) -> str:
    counts: dict[str, int] = {}
    for row in group:
        counts[row["name"]] = counts.get(row["name"], 0) + 1
    values = sorted(set(counts.values()))
    return ";".join(str(value) for value in values)


def _read_exact_costs(path: Path) -> dict[str, float]:
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as handle:
        return {
            row["name"]: float(row["cost"])
            for row in csv.DictReader(handle)
            if row.get("status") == "ok"
        }


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"no rows to write: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _gap(observed: float, reference: float) -> float:
    return 100.0 * (observed - reference) / reference


def _float_or_none(value: object) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def _display_path(path: Path) -> Path:
    return path.relative_to(ROOT) if path.is_relative_to(ROOT) else path


if __name__ == "__main__":
    raise SystemExit(main())
