"""Experiment-result normalization and summary helpers."""

from __future__ import annotations

import csv
from pathlib import Path
from statistics import mean, median
from typing import Any

from .parser import read_car_file
from .results import read_results


SMOKE_SOURCES = (
    {
        "algorithm": "local_search_default",
        "experiment_kind": "deterministic_local_search",
        "path": "experiments/runs/local_search_smoke.csv",
        "cost_column": "best_cost",
        "time_column": "elapsed_s",
        "work_column": "evaluations",
        "work_units_kind": "objective_evaluations",
    },
    {
        "algorithm": "fixed_route_reopt",
        "experiment_kind": "fixed_route_intensification",
        "path": "experiments/runs/fixed_route_reopt_smoke.csv",
        "cost_column": "best_cost",
        "time_column": "elapsed_s",
        "work_column": "states",
        "work_units_kind": "dp_states",
    },
    {
        "algorithm": "ils",
        "experiment_kind": "stochastic_metaheuristic",
        "path": "experiments/runs/ils_smoke_summary.csv",
        "cost_column": "best",
        "time_column": "mean_time_s",
        "work_column": "mean_evaluations",
        "work_units_kind": "objective_evaluations",
    },
    {
        "algorithm": "grasp_vnd",
        "experiment_kind": "stochastic_metaheuristic",
        "path": "experiments/runs/grasp_vnd_smoke_summary.csv",
        "cost_column": "best",
        "time_column": "mean_time_s",
        "work_column": "mean_evaluations",
        "work_units_kind": "objective_evaluations",
    },
)

ABLATION_SOURCE = {
    "experiment_kind": "local_search_ablation",
    "path": "experiments/runs/local_search_ablation.csv",
    "cost_column": "best_cost",
    "time_column": "elapsed_s",
    "work_column": "evaluations",
    "work_units_kind": "objective_evaluations",
}

DEFAULT_GRASP_I40_SOURCE = "experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_summary.csv"
DEFAULT_PYTHON_MEMETIC_SOURCE = "experiments/runs/comparison_memetic_p50_i10_r30.csv"
DEFAULT_RUST_MEMETIC_SOURCE = "experiments/runs/comparison_rust_memetic_p50_i10_r30.csv"
DEFAULT_MEMETIC_R10_SOURCE = "experiments/runs/memetic_p50_i10_r10_exact_noneuclidean_summary.csv"


def build_smoke_algorithm_comparison(
    root: str | Path,
    *,
    include_ablation: bool = True,
) -> list[dict[str, Any]]:
    """Normalize available smoke-scale algorithm outputs into long format."""

    root = Path(root)
    exact_costs = _read_exact_costs(root / "experiments" / "runs" / "rust_exact_noneuclidean_upto14.csv")
    paper_memetic = _read_paper_memetic(root)
    rows: list[dict[str, Any]] = []

    for source in SMOKE_SOURCES:
        path = root / str(source["path"])
        if not path.exists():
            continue
        for row in _read_csv(path):
            rows.append(_normalize_row(root, row, source, exact_costs, paper_memetic))

    if include_ablation:
        path = root / str(ABLATION_SOURCE["path"])
        if path.exists():
            for row in _read_csv(path):
                source = {
                    **ABLATION_SOURCE,
                    "algorithm": f"local_search_ablation:{row['config']}",
                }
                rows.append(_normalize_row(root, row, source, exact_costs, paper_memetic))

    return rows


def summarize_algorithm_comparison(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Summarize normalized algorithm rows by algorithm and source file."""

    best_by_instance: dict[str, float] = {}
    for row in rows:
        if row["status"] != "ok":
            continue
        cost = _float_or_none(row["best_cost"])
        if cost is None:
            continue
        name = str(row["name"])
        best_by_instance[name] = min(cost, best_by_instance.get(name, cost))

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault((str(row["algorithm"]), str(row["source_file"])), []).append(row)

    summaries: list[dict[str, Any]] = []
    for (algorithm, source_file), group in sorted(grouped.items()):
        ok_group = [row for row in group if row["status"] == "ok"]
        gaps = [_float_or_none(row["gap_to_exact_percent"]) for row in ok_group]
        gaps = [value for value in gaps if value is not None]
        paper_gaps = [_float_or_none(row["gap_to_paper_memetic_percent"]) for row in ok_group]
        paper_gaps = [value for value in paper_gaps if value is not None]
        times = [_float_or_none(row["mean_time_s"]) for row in ok_group]
        times = [value for value in times if value is not None]
        work_units = [_float_or_none(row["mean_work_units"]) for row in ok_group]
        work_units = [value for value in work_units if value is not None]
        work_kinds = sorted({str(row["work_units_kind"]) for row in ok_group if row["work_units_kind"]})

        summaries.append(
            {
                "algorithm": algorithm,
                "experiment_kind": group[0]["experiment_kind"],
                "source_file": source_file,
                "instances": len(group),
                "ok_instances": len(ok_group),
                "total_runs": sum(int(row["runs"]) for row in ok_group),
                "best_observed_instances": _count_best_observed(ok_group, best_by_instance),
                "exact_match_instances": sum(
                    1 for row in ok_group if _float_or_none(row["gap_to_exact_percent"]) == 0.0
                ),
                "mean_gap_to_exact_percent": "" if not gaps else mean(gaps),
                "median_gap_to_exact_percent": "" if not gaps else median(gaps),
                "best_gap_to_exact_percent": "" if not gaps else min(gaps),
                "worst_gap_to_exact_percent": "" if not gaps else max(gaps),
                "mean_gap_to_paper_memetic_percent": "" if not paper_gaps else mean(paper_gaps),
                "mean_time_s": "" if not times else mean(times),
                "mean_work_units": "" if not work_units else mean(work_units),
                "work_units_kind": work_kinds[0] if len(work_kinds) == 1 else "mixed",
                "evidence_label": "new_heuristic_result",
                "analysis_scope": "smoke_scale_exploratory",
            }
        )
    return summaries


def write_smoke_algorithm_comparison(
    root: str | Path,
    output: str | Path,
    summary_output: str | Path,
    *,
    include_ablation: bool = True,
) -> tuple[Path, Path, int, int]:
    """Write normalized smoke comparison rows and algorithm summaries."""

    root = Path(root)
    rows = build_smoke_algorithm_comparison(root, include_ablation=include_ablation)
    summaries = summarize_algorithm_comparison(rows)
    output_path = root / output
    summary_path = root / summary_output
    _write_csv(output_path, rows)
    _write_csv(summary_path, summaries)
    return output_path, summary_path, len(rows), len(summaries)


def build_grasp_i40_memetic_comparison(
    root: str | Path,
    *,
    grasp_source: str = DEFAULT_GRASP_I40_SOURCE,
    python_memetic_source: str = DEFAULT_PYTHON_MEMETIC_SOURCE,
    rust_memetic_source: str = DEFAULT_RUST_MEMETIC_SOURCE,
) -> list[dict[str, Any]]:
    """Build paired instance rows for GRASP+VND i40 and reduced memetic baselines."""

    root = Path(root)
    grasp_rows = _read_csv(root / grasp_source)
    python_rows = _index_by_name(_read_csv(root / python_memetic_source))
    rust_rows = _index_by_name(_read_csv(root / rust_memetic_source))
    rows: list[dict[str, Any]] = []

    for row in grasp_rows:
        name = row["name"]
        python_row = python_rows[name]
        rust_row = rust_rows[name]
        exact_cost = float(row["exact_cost"])
        grasp_best = float(row["best"])
        python_best = float(python_row["observed_best"])
        rust_best = float(rust_row["observed_best"])
        paper_best = float(row["paper_memetic_min"])
        rows.append(
            {
                "name": name,
                "class": row["class"],
                "path": row["path"],
                "cities": row["cities"],
                "cars": row["cars"],
                "exact_cost": exact_cost,
                "paper_memetic_min": paper_best,
                "grasp_vnd_i40_best": grasp_best,
                "grasp_vnd_i40_mean": row["mean"],
                "grasp_vnd_i40_runs": row["runs"],
                "grasp_vnd_i40_iterations": row["iterations"],
                "grasp_vnd_i40_rcl_size": row["rcl_size"],
                "grasp_vnd_i40_exact_match_runs": row["exact_match_runs"],
                "grasp_vnd_i40_mean_time_s": row["mean_time_s"],
                "grasp_vnd_i40_gap_to_exact_percent": _gap(grasp_best, exact_cost),
                "python_memetic_best": python_best,
                "python_memetic_runs": python_row["runs"],
                "python_memetic_population": python_row["population"],
                "python_memetic_iterations": python_row["iterations"],
                "python_memetic_total_time_s": python_row["total_time_s"],
                "python_memetic_gap_to_exact_percent": _gap(python_best, exact_cost),
                "rust_memetic_best": rust_best,
                "rust_memetic_runs": rust_row["runs"],
                "rust_memetic_population": rust_row["population"],
                "rust_memetic_iterations": rust_row["iterations"],
                "rust_memetic_total_time_s": rust_row["total_time_s"],
                "rust_memetic_gap_to_exact_percent": _gap(rust_best, exact_cost),
                "delta_grasp_minus_paper_memetic": grasp_best - paper_best,
                "delta_grasp_minus_python_memetic": grasp_best - python_best,
                "delta_grasp_minus_rust_memetic": grasp_best - rust_best,
                "relation_vs_paper_memetic": _relation(grasp_best, paper_best),
                "relation_vs_python_memetic": _relation(grasp_best, python_best),
                "relation_vs_rust_memetic": _relation(grasp_best, rust_best),
                "evidence_label": "new_heuristic_result",
                "analysis_scope": "paired_baseline_comparison",
                "budget_note": "not_equal_budget_python_vs_rust_vs_grasp",
            }
        )
    return rows


def summarize_grasp_i40_memetic_comparison(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Summarize a GRASP+VND i40 versus memetic comparison table."""

    method_specs = (
        (
            "grasp_vnd_i40",
            "grasp_vnd_i40_best",
            "grasp_vnd_i40_gap_to_exact_percent",
            "grasp_vnd_i40_runs",
            "grasp_vnd_i40_mean_time_s",
            "mean_run_time_s",
        ),
        (
            "python_memetic_p50_i10_r30",
            "python_memetic_best",
            "python_memetic_gap_to_exact_percent",
            "python_memetic_runs",
            "python_memetic_total_time_s",
            "total_instance_time_s",
        ),
        (
            "rust_memetic_p50_i10_r30",
            "rust_memetic_best",
            "rust_memetic_gap_to_exact_percent",
            "rust_memetic_runs",
            "rust_memetic_total_time_s",
            "total_instance_time_s",
        ),
        (
            "paper_memetic_min",
            "paper_memetic_min",
            None,
            None,
            None,
            "not_available",
        ),
    )
    summaries: list[dict[str, Any]] = []
    exact_costs = [float(row["exact_cost"]) for row in rows]

    for method, best_field, gap_field, runs_field, time_field, time_kind in method_specs:
        best_values = [float(row[best_field]) for row in rows]
        if gap_field is None:
            gaps = [_gap(value, exact) for value, exact in zip(best_values, exact_costs)]
        else:
            gaps = [float(row[gap_field]) for row in rows]
        times = [] if time_field is None else [float(row[time_field]) for row in rows]
        runs = "" if runs_field is None else sorted({row[runs_field] for row in rows})
        summaries.append(
            {
                "method": method,
                "instances": len(rows),
                "run_budget": "" if runs == "" else ";".join(str(value) for value in runs),
                "exact_match_instances": sum(1 for value, exact in zip(best_values, exact_costs) if value == exact),
                "mean_gap_to_exact_percent": mean(gaps),
                "median_gap_to_exact_percent": median(gaps),
                "worst_gap_to_exact_percent": max(gaps),
                "mean_best_cost": mean(best_values),
                "mean_time_s": "" if not times else mean(times),
                "time_kind": time_kind,
                "evidence_label": "new_heuristic_result" if method == "grasp_vnd_i40" else "baseline_reference",
                "analysis_scope": "paired_baseline_comparison",
                "budget_note": "not_equal_budget_python_vs_rust_vs_grasp",
            }
        )
    return summaries


def write_grasp_i40_memetic_comparison(
    root: str | Path,
    output: str | Path,
    summary_output: str | Path,
    *,
    grasp_source: str = DEFAULT_GRASP_I40_SOURCE,
    python_memetic_source: str = DEFAULT_PYTHON_MEMETIC_SOURCE,
    rust_memetic_source: str = DEFAULT_RUST_MEMETIC_SOURCE,
) -> tuple[Path, Path, int, int]:
    """Write paired GRASP+VND i40 versus reduced memetic comparison tables."""

    root = Path(root)
    rows = build_grasp_i40_memetic_comparison(
        root,
        grasp_source=grasp_source,
        python_memetic_source=python_memetic_source,
        rust_memetic_source=rust_memetic_source,
    )
    summaries = summarize_grasp_i40_memetic_comparison(rows)
    output_path = root / output
    summary_path = root / summary_output
    _write_csv(output_path, rows)
    _write_csv(summary_path, summaries)
    return output_path, summary_path, len(rows), len(summaries)


def build_grasp_i40_memetic_r10_comparison(
    root: str | Path,
    *,
    grasp_source: str = DEFAULT_GRASP_I40_SOURCE,
    memetic_source: str = DEFAULT_MEMETIC_R10_SOURCE,
) -> list[dict[str, Any]]:
    """Build paired rows for run-level GRASP i40 and Python memetic r10 summaries."""

    root = Path(root)
    grasp_rows = _index_by_name(_read_csv(root / grasp_source))
    memetic_rows = _read_csv(root / memetic_source)
    rows: list[dict[str, Any]] = []
    for memetic in memetic_rows:
        name = memetic["name"]
        grasp = grasp_rows[name]
        exact_cost = float(grasp["exact_cost"])
        grasp_best = float(grasp["best"])
        memetic_best = float(memetic["best"])
        rows.append(
            {
                "name": name,
                "class": grasp["class"],
                "path": grasp["path"],
                "cities": grasp["cities"],
                "cars": grasp["cars"],
                "exact_cost": exact_cost,
                "grasp_best": grasp_best,
                "grasp_mean": grasp["mean"],
                "grasp_runs": grasp["runs"],
                "grasp_exact_match_runs": grasp["exact_match_runs"],
                "grasp_mean_time_s": grasp["mean_time_s"],
                "grasp_mean_evaluations": grasp.get("mean_evaluations", ""),
                "grasp_gap_to_exact_percent": _gap(grasp_best, exact_cost),
                "memetic_best": memetic_best,
                "memetic_mean": memetic["mean"],
                "memetic_runs": memetic["runs"],
                "memetic_exact_match_runs": memetic["exact_match_runs"],
                "memetic_mean_time_s": memetic["mean_time_s"],
                "memetic_mean_evaluations": memetic.get("mean_evaluations", ""),
                "memetic_gap_to_exact_percent": _gap(memetic_best, exact_cost),
                "delta_grasp_minus_memetic": grasp_best - memetic_best,
                "delta_grasp_exact_match_runs_minus_memetic": int(grasp["exact_match_runs"])
                - int(memetic["exact_match_runs"]),
                "delta_grasp_mean_evaluations_minus_memetic": _optional_delta(
                    grasp.get("mean_evaluations"),
                    memetic.get("mean_evaluations"),
                ),
                "relation_vs_memetic": _relation(grasp_best, memetic_best),
                "evidence_label": "new_heuristic_result",
                "analysis_scope": "run_level_baseline_comparison",
                "budget_note": "same_run_count_not_equal_work_budget",
            }
        )
    return rows


def summarize_grasp_i40_memetic_r10_comparison(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Summarize paired run-level GRASP i40 versus memetic r10 rows."""

    summaries = []
    for method, best_field, exact_runs_field, mean_time_field, evidence_label in (
        ("grasp_vnd_i40", "grasp_best", "grasp_exact_match_runs", "grasp_mean_time_s", "new_heuristic_result"),
        ("python_memetic_p50_i10_r10", "memetic_best", "memetic_exact_match_runs", "memetic_mean_time_s", "baseline_reference"),
    ):
        best_values = [float(row[best_field]) for row in rows]
        exact_costs = [float(row["exact_cost"]) for row in rows]
        gaps = [_gap(best, exact) for best, exact in zip(best_values, exact_costs)]
        summaries.append(
            {
                "method": method,
                "instances": len(rows),
                "run_budget": sorted({row["grasp_runs" if method == "grasp_vnd_i40" else "memetic_runs"] for row in rows})[0],
                "exact_match_instances": sum(1 for best, exact in zip(best_values, exact_costs) if best == exact),
                "run_level_exact_matches": sum(int(row[exact_runs_field]) for row in rows),
                "total_runs": sum(
                    int(row["grasp_runs" if method == "grasp_vnd_i40" else "memetic_runs"])
                    for row in rows
                ),
                "mean_gap_to_exact_percent": mean(gaps),
                "median_gap_to_exact_percent": median(gaps),
                "worst_gap_to_exact_percent": max(gaps),
                "mean_time_s": mean(float(row[mean_time_field]) for row in rows),
                "mean_evaluations": _mean_optional(
                    row["grasp_mean_evaluations" if method == "grasp_vnd_i40" else "memetic_mean_evaluations"]
                    for row in rows
                ),
                "work_units_kind": "solution_cost_calls",
                "time_kind": "mean_run_time_s",
                "evidence_label": evidence_label,
                "analysis_scope": "run_level_baseline_comparison",
                "budget_note": "same_run_count_not_equal_work_budget",
            }
        )
    return summaries


def write_grasp_i40_memetic_r10_comparison(
    root: str | Path,
    output: str | Path,
    summary_output: str | Path,
    *,
    grasp_source: str = DEFAULT_GRASP_I40_SOURCE,
    memetic_source: str = DEFAULT_MEMETIC_R10_SOURCE,
) -> tuple[Path, Path, int, int]:
    """Write paired run-level GRASP i40 versus memetic r10 comparison tables."""

    root = Path(root)
    rows = build_grasp_i40_memetic_r10_comparison(
        root,
        grasp_source=grasp_source,
        memetic_source=memetic_source,
    )
    summaries = summarize_grasp_i40_memetic_r10_comparison(rows)
    output_path = root / output
    summary_path = root / summary_output
    _write_csv(output_path, rows)
    _write_csv(summary_path, summaries)
    return output_path, summary_path, len(rows), len(summaries)


def _normalize_row(
    root: Path,
    row: dict[str, str],
    source: dict[str, object],
    exact_costs: dict[str, float],
    paper_memetic: dict[str, float],
) -> dict[str, Any]:
    name = row["name"]
    best = _required_float(row[str(source["cost_column"])], source["cost_column"])
    exact_cost = _float_or_none(row.get("exact_cost")) or exact_costs.get(name)
    paper_cost = _float_or_none(row.get("paper_memetic_min")) or paper_memetic.get(name)
    runs = int(row.get("runs") or 1)
    mean_cost = _float_or_none(row.get("mean")) or best
    median_cost = _float_or_none(row.get("median")) or best
    stdev_cost = _float_or_none(row.get("stdev")) or 0.0
    frequency = int(float(row.get("frequency") or 1))
    mean_time = _float_or_none(row.get(str(source["time_column"])))
    work_units = _float_or_none(row.get(str(source["work_column"])))
    cities, cars = _dimension_values(root, row)

    return {
        "algorithm": source["algorithm"],
        "experiment_kind": source["experiment_kind"],
        "source_file": source["path"],
        "name": name,
        "class": row.get("class") or _class_from_name(name),
        "path": row.get("path", ""),
        "cities": cities,
        "cars": cars,
        "runs": runs,
        "best_cost": best,
        "mean_cost": mean_cost,
        "stdev_cost": stdev_cost,
        "median_cost": median_cost,
        "best_frequency": frequency,
        "mean_time_s": "" if mean_time is None else mean_time,
        "best_time_to_best_s": row.get("best_time_to_best_s", ""),
        "mean_work_units": "" if work_units is None else work_units,
        "work_units_kind": source["work_units_kind"],
        "exact_cost": "" if exact_cost is None else exact_cost,
        "gap_to_exact_percent": "" if exact_cost is None else _gap(best, exact_cost),
        "paper_memetic_min": "" if paper_cost is None else paper_cost,
        "gap_to_paper_memetic_percent": "" if paper_cost is None else _gap(best, paper_cost),
        "evidence_label": row.get("evidence_label") or "new_heuristic_result",
        "analysis_scope": "smoke_scale_exploratory",
        "status": row.get("status") or "ok",
    }


def _read_exact_costs(path: Path) -> dict[str, float]:
    if not path.exists():
        return {}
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


def _dimension_values(root: Path, row: dict[str, str]) -> tuple[object, object]:
    cities = row.get("cities") or ""
    cars = row.get("cars") or ""
    if cities and cars:
        return cities, cars
    relative_path = row.get("path")
    if not relative_path:
        return cities, cars
    parsed = read_car_file(root / relative_path).instance
    return parsed.n_cities, parsed.n_cars


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _index_by_name(rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    return {row["name"]: row for row in rows}


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"no rows to write: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _count_best_observed(rows: list[dict[str, Any]], best_by_instance: dict[str, float]) -> int:
    count = 0
    for row in rows:
        best = best_by_instance.get(str(row["name"]))
        cost = _float_or_none(row["best_cost"])
        if best is not None and cost == best:
            count += 1
    return count


def _gap(observed: float, reference: float) -> float:
    return 100.0 * (observed - reference) / reference


def _relation(left: float, right: float) -> str:
    if left < right:
        return "better"
    if left > right:
        return "worse"
    return "tie"


def _optional_delta(left: object, right: object) -> object:
    left_value = _float_or_none(left)
    right_value = _float_or_none(right)
    if left_value is None or right_value is None:
        return ""
    return left_value - right_value


def _mean_optional(values: object) -> object:
    parsed = [_float_or_none(value) for value in values]
    present = [value for value in parsed if value is not None]
    if not present:
        return ""
    return mean(present)


def _required_float(value: object, label: object) -> float:
    parsed = _float_or_none(value)
    if parsed is None:
        raise ValueError(f"missing numeric value for {label}")
    return parsed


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
