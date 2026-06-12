"""Reusable memetic experiment runner helpers."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, median, stdev
from typing import Any

from .grasp_vnd_experiment import exact_noneuclidean_instance_paths
from .memetic import MemeticConfig, run_memetic
from .parser import read_car_file
from .results import read_results


@dataclass(frozen=True)
class MemeticExperimentConfig:
    """Configuration for reproducible local memetic experiment batches."""

    runs: int = 10
    population_size: int = 50
    iterations: int = 10
    local_passes: int = 2
    seed_base: int = 20260612
    protocol_label: str = "memetic_p50_i10_r10_exact_noneuclidean"
    evidence_label: str = "baseline_reference"
    analysis_scope: str = "run_level_baseline"
    exact_source: str = "experiments/runs/rust_exact_noneuclidean_upto14.csv"
    max_cities: int = 14


def run_memetic_experiment(
    root: str | Path,
    instance_paths: list[str],
    config: MemeticExperimentConfig,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Run the Python memetic heuristic and return raw and summary rows."""

    root = Path(root)
    exact_costs = _read_exact_costs(root / config.exact_source)
    paper_memetic = _read_paper_memetic(root)
    algorithm_config = MemeticConfig(
        population_size=config.population_size,
        iterations=config.iterations,
        local_passes=config.local_passes,
    )

    run_rows: list[dict[str, Any]] = []
    for instance_index, relative_path in enumerate(instance_paths):
        parsed = read_car_file(root / relative_path)
        instance = parsed.instance
        exact_cost = exact_costs.get(instance.name)
        paper_memetic_min = paper_memetic.get(instance.name)
        for run in range(config.runs):
            seed = config.seed_base + instance_index * 1000 + run
            result = run_memetic(instance, seed=seed, config=algorithm_config)
            exact_gap = _gap(result.cost, exact_cost)
            paper_gap = _gap(result.cost, paper_memetic_min)
            run_rows.append(
                {
                    "protocol_label": config.protocol_label,
                    "algorithm": "memetic",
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
                    "population_size": config.population_size,
                    "iterations": config.iterations,
                    "local_passes": config.local_passes,
                    "evaluations": result.evaluations,
                    "elapsed_s": f"{result.elapsed_s:.6f}",
                    "exact_source": config.exact_source,
                    "evidence_label": config.evidence_label,
                    "analysis_scope": config.analysis_scope,
                    "status": "ok",
                }
            )

    return run_rows, summarize_memetic_runs(run_rows)


def summarize_memetic_runs(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Summarize memetic run rows by instance."""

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
                "population_size": first["population_size"],
                "iterations": first["iterations"],
                "local_passes": first["local_passes"],
                "best": best,
                "mean": mean(costs),
                "stdev": stdev(costs) if len(costs) > 1 else 0.0,
                "median": median(costs),
                "frequency": sum(1 for cost in costs if cost == best),
                "exact_match_runs": _count_exact_match_runs(group),
                "mean_time_s": mean(times),
                "total_time_s": sum(times),
                "mean_evaluations": mean(float(row["evaluations"]) for row in group),
                "total_evaluations": sum(int(row["evaluations"]) for row in group),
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


def write_memetic_experiment(
    root: str | Path,
    output: str | Path,
    summary_output: str | Path,
    config: MemeticExperimentConfig,
    *,
    instance_paths: list[str] | None = None,
) -> tuple[Path, Path, int, int]:
    """Run and write a memetic experiment batch."""

    root = Path(root)
    if instance_paths is None:
        instance_paths = exact_noneuclidean_instance_paths(
            root,
            exact_source=config.exact_source,
            max_cities=config.max_cities,
        )
    run_rows, summary_rows = run_memetic_experiment(root, instance_paths, config)
    output_path = root / output
    summary_path = root / summary_output
    _write_csv(output_path, run_rows)
    _write_csv(summary_path, summary_rows)
    return output_path, summary_path, len(run_rows), len(summary_rows)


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
