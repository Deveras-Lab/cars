"""Reusable memetic experiment runner helpers."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from statistics import mean, median, stdev
from typing import Any

from .cars import PAPER_ODD_RETURNS
from .memetic import MEMETIC_PAPER_FAITHFUL, MemeticConfig, memetic_profile, run_memetic
from .parser import read_car_file
from .results import read_results


@dataclass(frozen=True)
class MemeticExperimentConfig:
    """Configuration for reproducible local memetic experiment batches."""

    runs: int = 10
    population_size: int | None = None
    iterations: int | None = None
    local_passes: int | None = None
    seed_base: int = 20260612
    protocol_label: str = "memetic_paper_faithful_exact_noneuclidean"
    evidence_label: str = "baseline_reference"
    analysis_scope: str = "run_level_baseline"
    exact_source: str = "experiments/runs/rust_exact_noneuclidean_upto14.csv"
    exact_semantic_profile: str = PAPER_ODD_RETURNS
    memetic_profile_label: str = MEMETIC_PAPER_FAITHFUL
    max_cities: int = 14
    instance_class: str = "noneuclidean"
    max_evaluations: int | None = None
    budget_note: str = "unbounded_profile_run"


def run_memetic_experiment(
    root: str | Path,
    instance_paths: list[str],
    config: MemeticExperimentConfig,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Run the Python memetic heuristic and return raw and summary rows."""

    root = Path(root)
    profile = memetic_profile(config.memetic_profile_label)
    exact_costs = (
        _read_exact_costs(root / config.exact_source, semantic_profile=profile.semantic_profile)
        if config.exact_semantic_profile == profile.semantic_profile
        else {}
    )
    paper_memetic = _read_paper_memetic(root) if profile.semantic_profile == PAPER_ODD_RETURNS else {}
    algorithm_config = _algorithm_config(profile.default_config, config)
    parameter_profile = _parameter_profile(algorithm_config, profile.default_config)

    run_rows: list[dict[str, Any]] = []
    for instance_index, relative_path in enumerate(instance_paths):
        parsed = read_car_file(root / relative_path, returnable_rule=profile.returnable_rule)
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
                    "algorithm_profile": profile.label,
                    "semantic_profile": profile.semantic_profile,
                    "returnable_rule": profile.returnable_rule,
                    "profile_claim_scope": profile.claim_scope,
                    "parameter_profile": parameter_profile,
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
                    "population_size": algorithm_config.population_size,
                    "recombination_rate": algorithm_config.recombination_rate,
                    "elite_rate": algorithm_config.elite_rate,
                    "iterations": algorithm_config.iterations,
                    "local_passes": algorithm_config.local_passes,
                    "max_evaluations": "" if algorithm_config.max_evaluations is None else algorithm_config.max_evaluations,
                    "evaluations": result.evaluations,
                    "iterations_completed": result.iterations_completed,
                    "budget_exhausted": result.budget_exhausted,
                    "work_units_kind": "solution_cost_calls" if algorithm_config.max_evaluations is not None else "",
                    "budget_note": config.budget_note,
                    "elapsed_s": f"{result.elapsed_s:.6f}",
                    "exact_source": config.exact_source,
                    "exact_semantic_profile": config.exact_semantic_profile,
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
                "algorithm_profile": first["algorithm_profile"],
                "semantic_profile": first["semantic_profile"],
                "returnable_rule": first["returnable_rule"],
                "profile_claim_scope": first["profile_claim_scope"],
                "parameter_profile": first["parameter_profile"],
                "name": name,
                "class": first["class"],
                "path": first["path"],
                "cities": first["cities"],
                "cars": first["cars"],
                "runs": len(group),
                "population_size": first["population_size"],
                "recombination_rate": first["recombination_rate"],
                "elite_rate": first["elite_rate"],
                "iterations": first["iterations"],
                "local_passes": first["local_passes"],
                "max_evaluations": first["max_evaluations"],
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
                "mean_iterations_completed": mean(float(row["iterations_completed"]) for row in group),
                "budget_exhausted_runs": _count_true(group, "budget_exhausted"),
                "work_units_kind": first["work_units_kind"],
                "budget_note": first["budget_note"],
                "exact_cost": "" if exact_cost is None else exact_cost,
                "gap_to_exact_percent": "" if exact_gap is None else f"{exact_gap:.6f}",
                "paper_memetic_min": "" if paper_memetic_min is None else paper_memetic_min,
                "gap_to_paper_memetic_percent": "" if paper_gap is None else f"{paper_gap:.6f}",
                "exact_source": first["exact_source"],
                "exact_semantic_profile": first["exact_semantic_profile"],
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
        instance_paths = instance_paths_from_exact_source(
            root,
            exact_source=config.exact_source,
            max_cities=config.max_cities,
            instance_class=config.instance_class,
        )
    run_rows, summary_rows = run_memetic_experiment(root, instance_paths, config)
    output_path = root / output
    summary_path = root / summary_output
    _write_csv(output_path, run_rows)
    _write_csv(summary_path, summary_rows)
    return output_path, summary_path, len(run_rows), len(summary_rows)


def _read_exact_costs(path: Path, *, semantic_profile: str) -> dict[str, float]:
    rows = {}
    for row in _read_csv(path):
        row_profile = row.get("semantic_profile", "")
        if row_profile and row_profile != semantic_profile:
            continue
        if row.get("status") == "ok":
            rows[row["name"]] = float(row["cost"])
    return rows


def instance_paths_from_exact_source(
    root: str | Path,
    *,
    exact_source: str,
    max_cities: int,
    instance_class: str,
) -> list[str]:
    root = Path(root)
    paths: list[str] = []
    for row in _read_csv(root / exact_source):
        if row.get("class") != instance_class:
            continue
        n_cities = int(row.get("cities") or row.get("n_cities") or "0")
        if n_cities > max_cities:
            continue
        relative_path = row.get("path") or _default_instance_path(instance_class, row["name"])
        if not (root / relative_path).exists():
            raise FileNotFoundError(relative_path)
        paths.append(relative_path)
    return paths


def _default_instance_path(instance_class: str, name: str) -> str:
    if instance_class == "synthetic_euclidean":
        return f"data/synthetic/euclidean/{name}.car"
    return f"data/instances/{instance_class}/{name}.car"


def _algorithm_config(defaults: MemeticConfig, config: MemeticExperimentConfig) -> MemeticConfig:
    return MemeticConfig(
        population_size=defaults.population_size
        if config.population_size is None
        else config.population_size,
        recombination_rate=defaults.recombination_rate,
        elite_rate=defaults.elite_rate,
        iterations=defaults.iterations
        if config.iterations is None
        else config.iterations,
        local_passes=defaults.local_passes
        if config.local_passes is None
        else config.local_passes,
        max_evaluations=config.max_evaluations,
    )


def _parameter_profile(config: MemeticConfig, defaults: MemeticConfig) -> str:
    if config == defaults:
        return "profile_default_parameters"
    return "explicit_parameter_override"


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


def _count_true(group: list[dict[str, Any]], key: str) -> int:
    return sum(1 for row in group if str(row.get(key, "")).lower() == "true")


def _gap(observed: float, reference: float | None) -> float | None:
    if reference is None:
        return None
    return 100.0 * (observed - reference) / reference


def _float_or_none(value: object) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def _class_from_name(name: str) -> str:
    if name.endswith("e_synth"):
        return "synthetic_euclidean"
    if name.endswith("n_synth"):
        return "synthetic_noneuclidean"
    if name.endswith("e"):
        return "euclidean"
    if name.endswith("n"):
        return "noneuclidean"
    return "unknown"
