"""Reusable GRASP+VND experiment runner helpers."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, median, stdev
from typing import Any

from .grasp_vnd import GRASPVNDConfig, run_grasp_vnd
from .parser import read_car_file
from .results import read_results


@dataclass(frozen=True)
class GRASPVNDExperimentConfig:
    """Configuration for a reproducible GRASP+VND experiment batch."""

    runs: int = 10
    iterations: int = 20
    rcl_size: int = 3
    local_search_passes: int = 1
    seed_base: int = 20260612
    protocol_label: str = "grasp_vnd_candidate_noneuclidean_upto14"
    evidence_label: str = "new_heuristic_result"
    analysis_scope: str = "candidate_experiment"
    exact_source: str = "experiments/runs/rust_exact_noneuclidean_upto14.csv"
    class_filter: str = "noneuclidean"
    max_cities: int = 14


@dataclass(frozen=True)
class GRASPVNDSensitivityCase:
    """One parameter setting in a GRASP+VND sensitivity grid."""

    label: str
    runs: int
    iterations: int
    rcl_size: int
    local_search_passes: int


def default_arabia14n_sensitivity_cases(runs: int = 5) -> list[GRASPVNDSensitivityCase]:
    """Return a small auditable grid focused on the Arabia14n gap case."""

    return [
        GRASPVNDSensitivityCase("baseline_i20_rcl3_lsp1", runs, 20, 3, 1),
        GRASPVNDSensitivityCase("more_iterations_i40_rcl3_lsp1", runs, 40, 3, 1),
        GRASPVNDSensitivityCase("wider_rcl_i20_rcl5_lsp1", runs, 20, 5, 1),
        GRASPVNDSensitivityCase("more_vnd_i20_rcl3_lsp2", runs, 20, 3, 2),
        GRASPVNDSensitivityCase("combined_i40_rcl5_lsp2", runs, 40, 5, 2),
    ]


def exact_noneuclidean_instance_paths(
    root: str | Path,
    *,
    exact_source: str = "experiments/runs/rust_exact_noneuclidean_upto14.csv",
    max_cities: int = 14,
) -> list[str]:
    """Return exact-known non-Euclidean instance paths from a Rust DP artifact."""

    root = Path(root)
    rows = _read_csv(root / exact_source)
    instance_paths = []
    for row in rows:
        if row.get("status") != "ok":
            continue
        if row.get("class") != "noneuclidean":
            continue
        if int(row["cities"]) > max_cities:
            continue
        relative_path = f"data/instances/noneuclidean/{row['name']}.car"
        if not (root / relative_path).exists():
            raise FileNotFoundError(relative_path)
        instance_paths.append(relative_path)
    return instance_paths


def run_grasp_vnd_experiment(
    root: str | Path,
    instance_paths: list[str],
    config: GRASPVNDExperimentConfig,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Run GRASP+VND on selected instances and return raw and summary rows."""

    root = Path(root)
    exact_costs = _read_exact_costs(root / config.exact_source)
    paper_memetic = _read_paper_memetic(root)
    algorithm_config = GRASPVNDConfig(
        iterations=config.iterations,
        rcl_size=config.rcl_size,
        local_search_passes=config.local_search_passes,
    )

    run_rows: list[dict[str, Any]] = []
    for instance_index, relative_path in enumerate(instance_paths):
        parsed = read_car_file(root / relative_path)
        instance = parsed.instance
        exact_cost = exact_costs.get(instance.name)
        paper_memetic_min = paper_memetic.get(instance.name)
        for run in range(config.runs):
            seed = config.seed_base + instance_index * 1000 + run
            result = run_grasp_vnd(instance, seed=seed, config=algorithm_config)
            exact_gap = _gap(result.cost, exact_cost)
            paper_gap = _gap(result.cost, paper_memetic_min)
            run_rows.append(
                {
                    "protocol_label": config.protocol_label,
                    "algorithm": "grasp_vnd",
                    "name": instance.name,
                    "class": _class_from_name(instance.name),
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
                    "rcl_size": config.rcl_size,
                    "local_search_passes": config.local_search_passes,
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
                    "exact_source": config.exact_source,
                    "evidence_label": config.evidence_label,
                    "analysis_scope": config.analysis_scope,
                    "status": "ok",
                }
            )

    return run_rows, summarize_grasp_vnd_runs(run_rows)


def summarize_grasp_vnd_runs(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Summarize GRASP+VND run rows by instance."""

    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(str(row["name"]), []).append(row)

    summaries: list[dict[str, Any]] = []
    for name, group in grouped.items():
        costs = [float(row["best_cost"]) for row in group]
        times = [float(row["elapsed_s"]) for row in group]
        best = min(costs)
        first = group[0]
        exact_cost = _float_or_none(first["exact_cost"])
        paper_memetic_min = _float_or_none(first["paper_memetic_min"])
        exact_gap = _gap(best, exact_cost)
        paper_gap = _gap(best, paper_memetic_min)
        summaries.append(
            {
                "protocol_label": first["protocol_label"],
                "algorithm": first["algorithm"],
                "name": name,
                "class": first["class"],
                "path": first["path"],
                "cities": first["cities"],
                "cars": first["cars"],
                "runs": len(group),
                "iterations": first["iterations"],
                "rcl_size": first["rcl_size"],
                "local_search_passes": first["local_search_passes"],
                "best": best,
                "mean": mean(costs),
                "stdev": stdev(costs) if len(costs) > 1 else 0.0,
                "median": median(costs),
                "frequency": sum(1 for cost in costs if cost == best),
                "exact_match_runs": _count_exact_match_runs(group),
                "mean_time_s": mean(times),
                "best_time_to_best_s": min(
                    float(row["best_elapsed_s"])
                    for row in group
                    if float(row["best_cost"]) == best
                ),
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
                "exact_cost": "" if exact_cost is None else exact_cost,
                "gap_to_exact_percent": "" if exact_gap is None else f"{exact_gap:.6f}",
                "paper_memetic_min": "" if paper_memetic_min is None else paper_memetic_min,
                "gap_to_paper_memetic_percent": "" if paper_gap is None else f"{paper_gap:.6f}",
                "exact_source": first["exact_source"],
                "evidence_label": first["evidence_label"],
                "analysis_scope": first["analysis_scope"],
            }
        )
    return summaries


def run_grasp_vnd_sensitivity(
    root: str | Path,
    instance_path: str,
    cases: list[GRASPVNDSensitivityCase],
    *,
    seed_base: int = 20260612,
    exact_source: str = "experiments/runs/rust_exact_noneuclidean_upto14.csv",
    protocol_label: str = "grasp_vnd_arabia14n_sensitivity",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Run a sensitivity grid for one instance."""

    run_rows: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []
    for case_index, case in enumerate(cases):
        config = GRASPVNDExperimentConfig(
            runs=case.runs,
            iterations=case.iterations,
            rcl_size=case.rcl_size,
            local_search_passes=case.local_search_passes,
            seed_base=seed_base + case_index * 10000,
            protocol_label=protocol_label,
            analysis_scope="sensitivity_experiment",
            exact_source=exact_source,
        )
        case_rows, case_summaries = run_grasp_vnd_experiment(
            root,
            [instance_path],
            config,
        )
        run_rows.extend(_tag_sensitivity_rows(case_rows, case))
        summary_rows.extend(_tag_sensitivity_rows(case_summaries, case))
    return run_rows, summary_rows


def write_grasp_vnd_sensitivity(
    root: str | Path,
    output: str | Path,
    summary_output: str | Path,
    instance_path: str,
    cases: list[GRASPVNDSensitivityCase],
    *,
    seed_base: int = 20260612,
    exact_source: str = "experiments/runs/rust_exact_noneuclidean_upto14.csv",
    protocol_label: str = "grasp_vnd_arabia14n_sensitivity",
) -> tuple[Path, Path, int, int]:
    """Run and write a GRASP+VND sensitivity grid."""

    root = Path(root)
    run_rows, summary_rows = run_grasp_vnd_sensitivity(
        root,
        instance_path,
        cases,
        seed_base=seed_base,
        exact_source=exact_source,
        protocol_label=protocol_label,
    )
    output_path = root / output
    summary_path = root / summary_output
    _write_csv(output_path, run_rows)
    _write_csv(summary_path, summary_rows)
    return output_path, summary_path, len(run_rows), len(summary_rows)


def write_grasp_vnd_experiment(
    root: str | Path,
    output: str | Path,
    summary_output: str | Path,
    config: GRASPVNDExperimentConfig,
    *,
    instance_paths: list[str] | None = None,
) -> tuple[Path, Path, int, int]:
    """Run and write a GRASP+VND experiment batch."""

    root = Path(root)
    if instance_paths is None:
        instance_paths = exact_noneuclidean_instance_paths(
            root,
            exact_source=config.exact_source,
            max_cities=config.max_cities,
        )
    run_rows, summary_rows = run_grasp_vnd_experiment(root, instance_paths, config)
    output_path = root / output
    summary_path = root / summary_output
    _write_csv(output_path, run_rows)
    _write_csv(summary_path, summary_rows)
    return output_path, summary_path, len(run_rows), len(summary_rows)


def _tag_sensitivity_rows(
    rows: list[dict[str, Any]],
    case: GRASPVNDSensitivityCase,
) -> list[dict[str, Any]]:
    signature = (
        f"runs={case.runs};iterations={case.iterations};"
        f"rcl_size={case.rcl_size};local_search_passes={case.local_search_passes}"
    )
    return [
        {
            "sensitivity_label": case.label,
            "parameter_signature": signature,
            **row,
        }
        for row in rows
    ]


def _read_exact_costs(path: Path) -> dict[str, float]:
    rows = {}
    for row in _read_csv(path):
        if row.get("status") == "ok":
            rows[row["name"]] = float(row["cost"])
    return rows


def _read_paper_memetic(root: Path) -> dict[str, float]:
    rows = {}
    for file_name in ("paper_results_euclidean.csv", "paper_results_noneuclidean.csv"):
        for row in read_results(root / "data" / "processed" / file_name):
            rows[row.name] = row.memetic_min
    return rows


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"no rows to write: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _count_exact_match_runs(group: list[dict[str, Any]]) -> int:
    count = 0
    for row in group:
        exact_cost = _float_or_none(row["exact_cost"])
        if exact_cost is not None and float(row["best_cost"]) == exact_cost:
            count += 1
    return count


def _gap(observed: float, reference: float | None) -> float | None:
    if reference is None:
        return None
    return 100.0 * (observed - reference) / reference


def _float_or_none(value: object) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def _class_from_name(name: str) -> str:
    if name.endswith("e"):
        return "euclidean"
    if name.endswith("n"):
        return "noneuclidean"
    return "unknown"
