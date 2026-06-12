#!/usr/bin/env python3
"""Run an approximate-budget paired pilot for GRASP+VND and memetic CaRS heuristics."""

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
class GraspConfigSpec:
    label: str
    iterations: int
    rcl_size: int
    local_search_passes: int


@dataclass(frozen=True)
class MemeticConfigSpec:
    label: str
    population_size: int
    iterations: int
    local_passes: int


DEFAULT_GRASP_CONFIG = "grasp_i1_rcl2_lsp1:1:2:1"
DEFAULT_MEMETIC_CONFIG = "memetic_p20_i3_lp1:20:3:1"
ANALYSIS_SCOPE = "approx_budget_pilot"
EVIDENCE_LABEL = "diagnostic_evidence"
BUDGET_NOTE = "calibrated_parameter_pair_not_hard_budget_stop"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--seed-base", type=int, default=20260612)
    parser.add_argument("--max-cities", type=int, default=14)
    parser.add_argument("--grasp-config", default=DEFAULT_GRASP_CONFIG)
    parser.add_argument("--memetic-config", default=DEFAULT_MEMETIC_CONFIG)
    parser.add_argument(
        "--exact-source",
        default="experiments/runs/rust_exact_noneuclidean_upto14.csv",
        help="Exact-reference CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--output",
        default="experiments/runs/approx_budget_pilot_runs.csv",
        help="Raw run CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--paired-output",
        default="experiments/runs/approx_budget_pilot_paired.csv",
        help="Per-instance paired comparison CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--summary-output",
        default="experiments/runs/approx_budget_pilot_summary.csv",
        help="Per-algorithm summary CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--instances",
        nargs="*",
        help="Optional instance paths relative to the repository root.",
    )
    args = parser.parse_args()

    grasp_spec = _parse_grasp_config(args.grasp_config)
    memetic_spec = _parse_memetic_config(args.memetic_config)
    instance_paths = args.instances or exact_noneuclidean_instance_paths(
        ROOT,
        exact_source=args.exact_source,
        max_cities=args.max_cities,
    )
    exact_costs = _read_exact_costs(ROOT / args.exact_source)

    rows: list[dict[str, Any]] = []
    grasp_config = GRASPVNDConfig(
        iterations=grasp_spec.iterations,
        rcl_size=grasp_spec.rcl_size,
        local_search_passes=grasp_spec.local_search_passes,
    )
    memetic_config = MemeticConfig(
        population_size=memetic_spec.population_size,
        iterations=memetic_spec.iterations,
        local_passes=memetic_spec.local_passes,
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
                    grasp_spec.label,
                    grasp.cost,
                    grasp.elapsed_s,
                    grasp.evaluations,
                    exact_cost,
                    (
                        f"iterations={grasp_spec.iterations};rcl_size={grasp_spec.rcl_size};"
                        f"local_search_passes={grasp_spec.local_search_passes}"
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
                    memetic_spec.label,
                    memetic.cost,
                    memetic.elapsed_s,
                    memetic.evaluations,
                    exact_cost,
                    (
                        f"population={memetic_spec.population_size};iterations={memetic_spec.iterations};"
                        f"local_passes={memetic_spec.local_passes}"
                    ),
                )
            )

    paired_rows = _paired_rows(rows)
    summary_rows = _summary_rows(rows)
    output = ROOT / args.output
    paired_output = ROOT / args.paired_output
    summary_output = ROOT / args.summary_output
    _write_csv(output, rows)
    _write_csv(paired_output, paired_rows)
    _write_csv(summary_output, summary_rows)
    print(f"instances: {len(instance_paths)}")
    print(f"runs per algorithm per instance: {args.runs}")
    print(f"wrote {len(rows)} rows to {_display_path(output)}")
    print(f"wrote {len(paired_rows)} paired rows to {_display_path(paired_output)}")
    print(f"wrote {len(summary_rows)} summary rows to {_display_path(summary_output)}")
    return 0


def _parse_grasp_config(text: str) -> GraspConfigSpec:
    parts = text.split(":")
    if len(parts) != 4:
        raise ValueError("GRASP config format must be label:iterations:rcl_size:local_search_passes")
    return GraspConfigSpec(parts[0], int(parts[1]), int(parts[2]), int(parts[3]))


def _parse_memetic_config(text: str) -> MemeticConfigSpec:
    parts = text.split(":")
    if len(parts) != 4:
        raise ValueError("memetic config format must be label:population:iterations:local_passes")
    return MemeticConfigSpec(parts[0], int(parts[1]), int(parts[2]), int(parts[3]))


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
        "protocol_label": "approx_budget_pilot",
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
        "budget_note": BUDGET_NOTE,
        "evidence_label": EVIDENCE_LABEL,
        "analysis_scope": ANALYSIS_SCOPE,
        "status": "ok",
    }


def _paired_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for row in rows:
        grouped.setdefault(row["name"], {}).setdefault(row["algorithm"], []).append(row)

    paired = []
    for name, by_algorithm in sorted(grouped.items()):
        grasp_rows = by_algorithm["grasp_vnd"]
        memetic_rows = by_algorithm["memetic"]
        first = grasp_rows[0]
        exact_cost = _float_or_none(first["exact_cost"])
        grasp_best = min(float(row["best_cost"]) for row in grasp_rows)
        memetic_best = min(float(row["best_cost"]) for row in memetic_rows)
        grasp_mean = mean(float(row["best_cost"]) for row in grasp_rows)
        memetic_mean = mean(float(row["best_cost"]) for row in memetic_rows)
        paired.append(
            {
                "protocol_label": "approx_budget_pilot",
                "name": name,
                "class": first["class"],
                "path": first["path"],
                "cities": first["cities"],
                "cars": first["cars"],
                "exact_cost": "" if exact_cost is None else exact_cost,
                "grasp_config_label": grasp_rows[0]["config_label"],
                "grasp_best": grasp_best,
                "grasp_mean": grasp_mean,
                "grasp_exact_match_runs": _exact_match_runs(grasp_rows),
                "grasp_mean_gap_to_exact_percent": _mean_gap(grasp_rows),
                "grasp_mean_time_s": mean(float(row["elapsed_s"]) for row in grasp_rows),
                "grasp_mean_evaluations": mean(float(row["evaluations"]) for row in grasp_rows),
                "memetic_config_label": memetic_rows[0]["config_label"],
                "memetic_best": memetic_best,
                "memetic_mean": memetic_mean,
                "memetic_exact_match_runs": _exact_match_runs(memetic_rows),
                "memetic_mean_gap_to_exact_percent": _mean_gap(memetic_rows),
                "memetic_mean_time_s": mean(float(row["elapsed_s"]) for row in memetic_rows),
                "memetic_mean_evaluations": mean(float(row["evaluations"]) for row in memetic_rows),
                "delta_best_grasp_minus_memetic": grasp_best - memetic_best,
                "delta_mean_grasp_minus_memetic": grasp_mean - memetic_mean,
                "delta_mean_evaluations_grasp_minus_memetic": mean(float(row["evaluations"]) for row in grasp_rows)
                - mean(float(row["evaluations"]) for row in memetic_rows),
                "evaluation_ratio_grasp_to_memetic": mean(float(row["evaluations"]) for row in grasp_rows)
                / mean(float(row["evaluations"]) for row in memetic_rows),
                "relation_best_vs_memetic": _relation(grasp_best, memetic_best),
                "work_units_kind": "solution_cost_calls",
                "evidence_label": EVIDENCE_LABEL,
                "analysis_scope": ANALYSIS_SCOPE,
                "budget_note": BUDGET_NOTE,
            }
        )
    return paired


def _summary_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault((row["algorithm"], row["config_label"]), []).append(row)

    summaries = []
    for (algorithm, config_label), group in sorted(grouped.items()):
        costs = [float(row["best_cost"]) for row in group]
        gaps = [_float_or_none(row["gap_to_exact_percent"]) for row in group]
        gaps = [gap for gap in gaps if gap is not None]
        times = [float(row["elapsed_s"]) for row in group]
        evaluations = [float(row["evaluations"]) for row in group]
        summaries.append(
            {
                "protocol_label": "approx_budget_pilot",
                "algorithm": algorithm,
                "config_label": config_label,
                "instances": len({row["name"] for row in group}),
                "runs_per_instance": _runs_per_instance(group),
                "total_runs": len(group),
                "exact_best_instances": _exact_best_instances(group),
                "run_level_exact_matches": _exact_match_runs(group),
                "mean_run_cost": mean(costs),
                "mean_run_gap_to_exact_percent": "" if not gaps else mean(gaps),
                "median_run_gap_to_exact_percent": "" if not gaps else median(gaps),
                "worst_run_gap_to_exact_percent": "" if not gaps else max(gaps),
                "mean_time_s": mean(times),
                "mean_evaluations": mean(evaluations),
                "median_evaluations": median(evaluations),
                "stdev_evaluations": stdev(evaluations) if len(evaluations) > 1 else 0.0,
                "work_units_kind": "solution_cost_calls",
                "parameter_signature": group[0]["parameter_signature"],
                "evidence_label": EVIDENCE_LABEL,
                "analysis_scope": ANALYSIS_SCOPE,
                "budget_note": BUDGET_NOTE,
            }
        )
    return summaries


def _runs_per_instance(group: list[dict[str, Any]]) -> str:
    counts: dict[str, int] = {}
    for row in group:
        counts[row["name"]] = counts.get(row["name"], 0) + 1
    return ";".join(str(value) for value in sorted(set(counts.values())))


def _exact_best_instances(group: list[dict[str, Any]]) -> int:
    by_name: dict[str, list[dict[str, Any]]] = {}
    for row in group:
        by_name.setdefault(row["name"], []).append(row)
    count = 0
    for rows in by_name.values():
        exact_cost = _float_or_none(rows[0]["exact_cost"])
        if exact_cost is not None and min(float(row["best_cost"]) for row in rows) == exact_cost:
            count += 1
    return count


def _exact_match_runs(group: list[dict[str, Any]]) -> int:
    count = 0
    for row in group:
        exact_cost = _float_or_none(row["exact_cost"])
        if exact_cost is not None and float(row["best_cost"]) == exact_cost:
            count += 1
    return count


def _mean_gap(group: list[dict[str, Any]]) -> object:
    gaps = [_float_or_none(row["gap_to_exact_percent"]) for row in group]
    present = [gap for gap in gaps if gap is not None]
    if not present:
        return ""
    return mean(present)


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


def _relation(left: float, right: float) -> str:
    if left < right:
        return "better"
    if left > right:
        return "worse"
    return "tie"


def _float_or_none(value: object) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def _display_path(path: Path) -> Path:
    return path.relative_to(ROOT) if path.is_relative_to(ROOT) else path


if __name__ == "__main__":
    raise SystemExit(main())
