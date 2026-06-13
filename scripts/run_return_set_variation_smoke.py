#!/usr/bin/env python3
"""Run smoke checks for arbitrary returnable-city CaRS variants."""

from __future__ import annotations

import argparse
import csv
from itertools import combinations
from pathlib import Path
from statistics import mean, median
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.baselines import build_baseline_manifest  # noqa: E402
from graph_optimization.exact import solve_exact_dp  # noqa: E402
from graph_optimization.grasp_vnd import GRASPVNDConfig, run_grasp_vnd  # noqa: E402
from graph_optimization.ils import ILSConfig, ils_neighborhoods_for_profile, run_ils  # noqa: E402
from graph_optimization.parser import read_car_file  # noqa: E402
from graph_optimization.variants import (  # noqa: E402
    ReturnSetScenario,
    apply_return_set_definition,
    load_return_set_scenarios,
    return_set_scenario,
)


DEFAULT_SCENARIOS = ("paper_odd", "all", "start_only")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-cities", type=int, default=12)
    parser.add_argument("--max-states", type=int, default=2_000_000)
    parser.add_argument("--scenarios", nargs="*", default=list(DEFAULT_SCENARIOS))
    parser.add_argument(
        "--scenario-config",
        action="append",
        default=[],
        help="JSON file with explicit return-set scenarios.",
    )
    parser.add_argument(
        "--heuristic",
        action="append",
        choices=("none", "grasp_vnd", "ils", "all"),
        default=[],
        help="Heuristic to run. Repeat for multiple heuristics, or use 'all'.",
    )
    parser.add_argument("--heuristic-runs", type=int, default=3)
    parser.add_argument("--heuristic-budget", type=int, default=600)
    parser.add_argument("--heuristic-iterations", type=int, default=20)
    parser.add_argument("--heuristic-rcl-size", type=int, default=2)
    parser.add_argument("--heuristic-local-search-passes", type=int, default=1)
    parser.add_argument("--ils-iterations", type=int, default=100)
    parser.add_argument("--ils-perturbation-strength", type=int, default=2)
    parser.add_argument("--ils-local-search-passes", type=int, default=1)
    parser.add_argument("--ils-initialization", default="greedy")
    parser.add_argument("--ils-rcl-size", type=int, default=2)
    parser.add_argument("--ils-neighborhood-profile", default="default")
    parser.add_argument("--ils-acceptance", default="improvement")
    parser.add_argument("--ils-perturbation-profile", default="block_reinsert")
    parser.add_argument("--seed-base", type=int, default=20260612)
    parser.add_argument("--analysis-scope", default="return_set_variation_smoke")
    parser.add_argument(
        "--output",
        default="experiments/runs/return_set_variation_smoke.csv",
        help="CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--instance-output",
        default="",
        help="Optional per-instance, per-scenario aggregate CSV path.",
    )
    parser.add_argument(
        "--summary-output",
        default="",
        help="Optional per-scenario aggregate CSV path.",
    )
    parser.add_argument(
        "--comparison-output",
        default="",
        help="Optional paired heuristic comparison CSV path.",
    )
    parser.add_argument(
        "--comparison-summary-output",
        default="",
        help="Optional paired heuristic comparison summary CSV path.",
    )
    parser.add_argument(
        "--instances",
        nargs="*",
        help="Optional instance paths relative to the repository root.",
    )
    args = parser.parse_args()

    if args.heuristic_runs < 1:
        raise ValueError("return-set variation smoke requires --heuristic-runs >= 1")
    if args.heuristic_budget < 1:
        raise ValueError("return-set variation smoke requires --heuristic-budget >= 1")
    if args.heuristic_iterations < 1:
        raise ValueError("return-set variation smoke requires --heuristic-iterations >= 1")
    if args.heuristic_rcl_size < 1:
        raise ValueError("return-set variation smoke requires --heuristic-rcl-size >= 1")
    if args.heuristic_local_search_passes < 1:
        raise ValueError("return-set variation smoke requires --heuristic-local-search-passes >= 1")
    if args.ils_iterations < 1:
        raise ValueError("return-set variation smoke requires --ils-iterations >= 1")
    if args.ils_perturbation_strength < 1:
        raise ValueError("return-set variation smoke requires --ils-perturbation-strength >= 1")
    if args.ils_local_search_passes < 1:
        raise ValueError("return-set variation smoke requires --ils-local-search-passes >= 1")
    if args.ils_rcl_size < 1:
        raise ValueError("return-set variation smoke requires --ils-rcl-size >= 1")
    heuristics = _selected_heuristics(args.heuristic)

    manifest = build_baseline_manifest(ROOT)
    instance_paths = args.instances or manifest["recommended_first_research_cycle"]["validation_instances"]
    rows = []
    for instance_index, relative_path in enumerate(instance_paths):
        path = ROOT / relative_path
        base = read_car_file(path).instance
        if base.n_cities > args.max_cities:
            continue

        scenarios = _scenario_definitions(base, args.scenarios, args.scenario_config)
        exact_costs: dict[str, float] = {}
        paper_odd_exact_cost: float | None = None
        instance_rows: list[dict[str, object]] = []
        variants = []
        for scenario in scenarios:
            variant = apply_return_set_definition(base, scenario)
            variants.append((variant, scenario))
            result = solve_exact_dp(variant, max_states=args.max_states)
            exact_costs[scenario.name] = result.cost
            if scenario.name == "paper_odd":
                paper_odd_exact_cost = result.cost
            instance_rows.append(
                _row(
                    base,
                    relative_path,
                    scenario,
                    algorithm="exact_dp",
                    run="",
                    seed="",
                    cost=result.cost,
                    exact_cost=result.cost,
                    paper_odd_exact_cost="",
                    paper_odd_same_algorithm_cost="",
                    states=result.states,
                    max_evaluations="",
                    evaluations="",
                    elapsed_s=result.elapsed_s,
                    budget_exhausted="",
                    evidence_label="new_variant_exact_result",
                    analysis_scope=args.analysis_scope,
                )
            )

        heuristic_rows: list[dict[str, object]] = []
        if heuristics:
            heuristic_rows = _heuristic_rows(
                base,
                relative_path,
                variants,
                exact_costs,
                instance_index=instance_index,
                heuristics=heuristics,
                runs=args.heuristic_runs,
                seed_base=args.seed_base,
                budget=args.heuristic_budget,
                iterations=args.heuristic_iterations,
                rcl_size=args.heuristic_rcl_size,
                local_search_passes=args.heuristic_local_search_passes,
                ils_iterations=args.ils_iterations,
                ils_perturbation_strength=args.ils_perturbation_strength,
                ils_local_search_passes=args.ils_local_search_passes,
                ils_initialization=args.ils_initialization,
                ils_rcl_size=args.ils_rcl_size,
                ils_neighborhood_profile=args.ils_neighborhood_profile,
                ils_acceptance=args.ils_acceptance,
                ils_perturbation_profile=args.ils_perturbation_profile,
                analysis_scope=args.analysis_scope,
            )

        for row in instance_rows:
            if paper_odd_exact_cost is not None:
                row["paper_odd_exact_cost"] = paper_odd_exact_cost
                row["delta_vs_paper_odd_exact"] = float(row["cost"]) - paper_odd_exact_cost
                row["paper_odd_same_algorithm_cost"] = paper_odd_exact_cost
                row["delta_vs_paper_odd_same_algorithm"] = float(row["cost"]) - paper_odd_exact_cost
        for row in heuristic_rows:
            if paper_odd_exact_cost is not None:
                row["paper_odd_exact_cost"] = paper_odd_exact_cost
                row["delta_vs_paper_odd_exact"] = float(row["cost"]) - paper_odd_exact_cost
        rows.extend(instance_rows)
        rows.extend(heuristic_rows)
        print(
            f"{base.name}: {len(scenarios)} return-set scenarios solved"
            f" with heuristics={','.join(heuristics) if heuristics else 'none'}",
            flush=True,
        )

    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=_FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {_display_path(output)}")

    if args.instance_output:
        instance_rows = _instance_rows(rows)
        instance_output = ROOT / args.instance_output
        instance_output.parent.mkdir(parents=True, exist_ok=True)
        with instance_output.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=_AGGREGATE_FIELDNAMES)
            writer.writeheader()
            writer.writerows(instance_rows)
        print(f"wrote {len(instance_rows)} instance rows to {_display_path(instance_output)}")

    if args.summary_output:
        summary_rows = _summary_rows(rows)
        summary_output = ROOT / args.summary_output
        summary_output.parent.mkdir(parents=True, exist_ok=True)
        with summary_output.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=_SUMMARY_FIELDNAMES)
            writer.writeheader()
            writer.writerows(summary_rows)
        print(f"wrote {len(summary_rows)} summary rows to {_display_path(summary_output)}")

    comparison_rows = []
    if args.comparison_output or args.comparison_summary_output:
        comparison_rows = _comparison_rows(rows)

    if args.comparison_output:
        comparison_output = ROOT / args.comparison_output
        comparison_output.parent.mkdir(parents=True, exist_ok=True)
        with comparison_output.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=_COMPARISON_FIELDNAMES)
            writer.writeheader()
            writer.writerows(comparison_rows)
        print(f"wrote {len(comparison_rows)} comparison rows to {_display_path(comparison_output)}")

    if args.comparison_summary_output:
        comparison_summary_rows = _comparison_summary_rows(comparison_rows)
        comparison_summary_output = ROOT / args.comparison_summary_output
        comparison_summary_output.parent.mkdir(parents=True, exist_ok=True)
        with comparison_summary_output.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=_COMPARISON_SUMMARY_FIELDNAMES)
            writer.writeheader()
            writer.writerows(comparison_summary_rows)
        print(
            f"wrote {len(comparison_summary_rows)} comparison summary rows to "
            f"{_display_path(comparison_summary_output)}"
        )
    return 0


_FIELDNAMES = [
    "name",
    "class",
    "path",
    "scenario",
    "scenario_source",
    "description",
    "cities",
    "cars",
    "returnable_count",
    "returnable_cities",
    "algorithm",
    "run",
    "seed",
    "cost",
    "exact_cost",
    "gap_to_exact_percent",
    "paper_odd_exact_cost",
    "delta_vs_paper_odd_exact",
    "paper_odd_same_algorithm_cost",
    "delta_vs_paper_odd_same_algorithm",
    "states",
    "max_evaluations",
    "evaluations",
    "elapsed_s",
    "budget_exhausted",
    "over_budget",
    "work_units_kind",
    "evidence_label",
    "analysis_scope",
    "status",
]

_AGGREGATE_FIELDNAMES = [
    "analysis_scope",
    "algorithm",
    "name",
    "class",
    "path",
    "scenario",
    "scenario_source",
    "cities",
    "cars",
    "returnable_count",
    "runs",
    "exact_cost",
    "paper_odd_exact_cost",
    "best_cost",
    "mean_cost",
    "median_cost",
    "best_gap_to_exact_percent",
    "mean_gap_to_exact_percent",
    "median_gap_to_exact_percent",
    "exact_match_runs",
    "mean_delta_vs_paper_odd_exact",
    "mean_delta_vs_paper_odd_same_algorithm",
    "max_evaluations",
    "budget_exhausted_runs",
    "over_budget_runs",
    "mean_evaluations",
    "max_observed_evaluations",
    "mean_time_s",
    "work_units_kind",
    "evidence_label",
    "status",
]

_SUMMARY_FIELDNAMES = [
    "analysis_scope",
    "algorithm",
    "scenario",
    "scenario_source",
    "instances",
    "total_runs",
    "exact_best_instances",
    "run_level_exact_matches",
    "mean_run_cost",
    "mean_run_gap_to_exact_percent",
    "median_run_gap_to_exact_percent",
    "mean_delta_vs_paper_odd_exact",
    "mean_delta_vs_paper_odd_same_algorithm",
    "max_evaluations",
    "budget_exhausted_runs",
    "over_budget_runs",
    "mean_evaluations",
    "max_observed_evaluations",
    "work_units_kind",
    "evidence_label",
]

_COMPARISON_FIELDNAMES = [
    "analysis_scope",
    "name",
    "class",
    "path",
    "scenario",
    "scenario_source",
    "run",
    "seed",
    "first_algorithm",
    "second_algorithm",
    "first_cost",
    "second_cost",
    "delta_cost_first_minus_second",
    "exact_cost",
    "first_gap_to_exact_percent",
    "second_gap_to_exact_percent",
    "delta_gap_first_minus_second",
    "first_evaluations",
    "second_evaluations",
    "first_max_evaluations",
    "second_max_evaluations",
    "first_budget_exhausted",
    "second_budget_exhausted",
    "first_over_budget",
    "second_over_budget",
    "work_units_kind",
    "evidence_label",
]

_COMPARISON_SUMMARY_FIELDNAMES = [
    "analysis_scope",
    "scenario",
    "first_algorithm",
    "second_algorithm",
    "instances",
    "paired_runs",
    "first_better_runs",
    "second_better_runs",
    "tie_runs",
    "mean_delta_cost_first_minus_second",
    "median_delta_cost_first_minus_second",
    "mean_delta_gap_first_minus_second",
    "median_delta_gap_first_minus_second",
    "mean_first_gap_to_exact_percent",
    "mean_second_gap_to_exact_percent",
    "first_exact_match_runs",
    "second_exact_match_runs",
    "first_over_budget_runs",
    "second_over_budget_runs",
    "work_units_kind",
    "evidence_label",
]


def _scenario_definitions(
    base,
    scenario_names: list[str],
    scenario_configs: list[str],
) -> tuple[ReturnSetScenario, ...]:
    definitions = [return_set_scenario(base, name) for name in scenario_names]
    for config in scenario_configs:
        definitions.extend(load_return_set_scenarios(base, ROOT / config))
    seen: set[str] = set()
    duplicates = []
    for scenario in definitions:
        if scenario.name in seen:
            duplicates.append(scenario.name)
        seen.add(scenario.name)
    if duplicates:
        raise ValueError(f"duplicate return-set scenario names: {sorted(set(duplicates))}")
    if "paper_odd" not in seen:
        raise ValueError("return-set variation smoke requires a paper_odd scenario for comparison")
    return tuple(definitions)


def _selected_heuristics(values: list[str]) -> tuple[str, ...]:
    if not values or values == ["none"]:
        return ()
    if "none" in values and len(values) > 1:
        raise ValueError("return-set variation smoke cannot combine heuristic 'none' with other values")
    if "all" in values:
        selected = ("grasp_vnd", "ils")
    else:
        selected = tuple(values)
    deduped: list[str] = []
    for heuristic in selected:
        if heuristic not in deduped:
            deduped.append(heuristic)
    return tuple(deduped)


def _heuristic_rows(
    base,
    relative_path: str,
    variants,
    exact_costs: dict[str, float],
    *,
    instance_index: int,
    heuristics: tuple[str, ...],
    runs: int,
    seed_base: int,
    budget: int,
    iterations: int,
    rcl_size: int,
    local_search_passes: int,
    ils_iterations: int,
    ils_perturbation_strength: int,
    ils_local_search_passes: int,
    ils_initialization: str,
    ils_rcl_size: int,
    ils_neighborhood_profile: str,
    ils_acceptance: str,
    ils_perturbation_profile: str,
    analysis_scope: str,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    same_run_costs: dict[tuple[str, int, str], float] = {}
    grasp_config = GRASPVNDConfig(
        iterations=iterations,
        rcl_size=rcl_size,
        local_search_passes=local_search_passes,
        max_evaluations=budget,
    )
    ils_config = ILSConfig(
        iterations=ils_iterations,
        perturbation_strength=ils_perturbation_strength,
        local_search_passes=ils_local_search_passes,
        neighborhoods=ils_neighborhoods_for_profile(ils_neighborhood_profile),
        max_evaluations=budget,
        initialization=ils_initialization,
        rcl_size=ils_rcl_size,
        acceptance=ils_acceptance,
        perturbation_profile=ils_perturbation_profile,
    )
    for run in range(runs):
        seed = seed_base + instance_index * 10_000 + run
        for heuristic in heuristics:
            for variant, scenario in variants:
                if heuristic == "grasp_vnd":
                    result = run_grasp_vnd(variant, seed=seed, config=grasp_config)
                elif heuristic == "ils":
                    result = run_ils(variant, seed=seed, config=ils_config)
                else:
                    raise ValueError(f"unsupported return-set heuristic: {heuristic}")
                same_run_costs[(heuristic, run, scenario.name)] = result.cost
                paper_odd_same_run = same_run_costs.get((heuristic, run, "paper_odd"), "")
                rows.append(
                    _row(
                        base,
                        relative_path,
                        scenario,
                        algorithm=heuristic,
                        run=run,
                        seed=seed,
                        cost=result.cost,
                        exact_cost=exact_costs[scenario.name],
                        paper_odd_exact_cost="",
                        paper_odd_same_algorithm_cost=paper_odd_same_run,
                        states="",
                        max_evaluations=budget,
                        evaluations=result.evaluations,
                        elapsed_s=result.elapsed_s,
                        budget_exhausted=result.budget_exhausted,
                        evidence_label="new_variant_heuristic_result",
                        analysis_scope=analysis_scope,
                    )
                )
    for row in rows:
        reference = same_run_costs.get((str(row["algorithm"]), int(row["run"]), "paper_odd"))
        if reference is not None:
            row["paper_odd_same_algorithm_cost"] = reference
            row["delta_vs_paper_odd_same_algorithm"] = float(row["cost"]) - reference
    return rows


def _row(
    base,
    relative_path: str,
    scenario: ReturnSetScenario,
    *,
    algorithm: str,
    run,
    seed,
    cost: float,
    exact_cost,
    paper_odd_exact_cost,
    paper_odd_same_algorithm_cost,
    states,
    max_evaluations,
    evaluations,
    elapsed_s: float,
    budget_exhausted,
    evidence_label: str,
    analysis_scope: str,
) -> dict[str, object]:
    gap = ""
    if exact_cost not in ("", None):
        gap = _gap_percent(cost, float(exact_cost))
    return {
        "name": base.name,
        "class": "noneuclidean" if base.name.endswith("n") else "euclidean",
        "path": relative_path,
        "scenario": scenario.name,
        "scenario_source": scenario.source,
        "description": scenario.description,
        "cities": base.n_cities,
        "cars": base.n_cars,
        "returnable_count": len(scenario.returnable_cities),
        "returnable_cities": ";".join(str(city) for city in sorted(scenario.returnable_cities)),
        "algorithm": algorithm,
        "run": run,
        "seed": seed,
        "cost": cost,
        "exact_cost": exact_cost,
        "gap_to_exact_percent": gap,
        "paper_odd_exact_cost": paper_odd_exact_cost,
        "delta_vs_paper_odd_exact": "",
        "paper_odd_same_algorithm_cost": paper_odd_same_algorithm_cost,
        "delta_vs_paper_odd_same_algorithm": "",
        "states": states,
        "max_evaluations": max_evaluations,
        "evaluations": evaluations,
        "elapsed_s": f"{elapsed_s:.6f}",
        "budget_exhausted": budget_exhausted,
        "over_budget": _over_budget(evaluations, max_evaluations),
        "work_units_kind": "solution_cost_calls" if algorithm != "exact_dp" else "dp_states",
        "evidence_label": evidence_label,
        "analysis_scope": analysis_scope,
        "status": "ok",
    }


def _instance_rows(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    grouped: dict[tuple[str, str, str], list[dict[str, object]]] = {}
    for row in rows:
        key = (str(row["algorithm"]), str(row["name"]), str(row["scenario"]))
        grouped.setdefault(key, []).append(row)
    output = [_aggregate_instance_group(group) for _key, group in sorted(grouped.items())]
    output.sort(key=lambda row: (str(row["algorithm"]), str(row["name"]), str(row["scenario"])))
    return output


def _summary_rows(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    grouped: dict[tuple[str, str], list[dict[str, object]]] = {}
    for row in rows:
        key = (str(row["algorithm"]), str(row["scenario"]))
        grouped.setdefault(key, []).append(row)
    output = [_aggregate_summary_group(group) for _key, group in sorted(grouped.items())]
    output.sort(key=lambda row: (str(row["algorithm"]), str(row["scenario"])))
    return output


def _comparison_rows(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    grouped: dict[tuple[str, str, str], list[dict[str, object]]] = {}
    for row in rows:
        if row["algorithm"] == "exact_dp":
            continue
        key = (str(row["name"]), str(row["scenario"]), str(row["run"]))
        grouped.setdefault(key, []).append(row)

    output: list[dict[str, object]] = []
    for group in grouped.values():
        algorithms = sorted({str(row["algorithm"]) for row in group})
        by_algorithm = {str(row["algorithm"]): row for row in group}
        for first_algorithm, second_algorithm in combinations(algorithms, 2):
            first = by_algorithm[first_algorithm]
            second = by_algorithm[second_algorithm]
            first_gap = _as_float(first["gap_to_exact_percent"])
            second_gap = _as_float(second["gap_to_exact_percent"])
            output.append(
                {
                    "analysis_scope": first["analysis_scope"],
                    "name": first["name"],
                    "class": first["class"],
                    "path": first["path"],
                    "scenario": first["scenario"],
                    "scenario_source": first["scenario_source"],
                    "run": first["run"],
                    "seed": first["seed"],
                    "first_algorithm": first_algorithm,
                    "second_algorithm": second_algorithm,
                    "first_cost": first["cost"],
                    "second_cost": second["cost"],
                    "delta_cost_first_minus_second": _as_float(first["cost"]) - _as_float(second["cost"]),
                    "exact_cost": first["exact_cost"],
                    "first_gap_to_exact_percent": first_gap,
                    "second_gap_to_exact_percent": second_gap,
                    "delta_gap_first_minus_second": first_gap - second_gap,
                    "first_evaluations": first["evaluations"],
                    "second_evaluations": second["evaluations"],
                    "first_max_evaluations": first["max_evaluations"],
                    "second_max_evaluations": second["max_evaluations"],
                    "first_budget_exhausted": first["budget_exhausted"],
                    "second_budget_exhausted": second["budget_exhausted"],
                    "first_over_budget": first["over_budget"],
                    "second_over_budget": second["over_budget"],
                    "work_units_kind": first["work_units_kind"],
                    "evidence_label": first["evidence_label"],
                }
            )
    output.sort(
        key=lambda row: (
            str(row["scenario"]),
            str(row["name"]),
            int(row["run"]),
            str(row["first_algorithm"]),
            str(row["second_algorithm"]),
        )
    )
    return output


def _comparison_summary_rows(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    grouped: dict[tuple[str, str, str], list[dict[str, object]]] = {}
    for row in rows:
        key = (str(row["scenario"]), str(row["first_algorithm"]), str(row["second_algorithm"]))
        grouped.setdefault(key, []).append(row)
    output = [_aggregate_comparison_group(group) for _key, group in sorted(grouped.items())]
    output.sort(
        key=lambda row: (
            str(row["scenario"]),
            str(row["first_algorithm"]),
            str(row["second_algorithm"]),
        )
    )
    return output


def _aggregate_instance_group(group: list[dict[str, object]]) -> dict[str, object]:
    costs = [_as_float(row["cost"]) for row in group]
    gaps = [_as_float(row["gap_to_exact_percent"]) for row in group if _has_value(row["gap_to_exact_percent"])]
    deltas_exact = [
        _as_float(row["delta_vs_paper_odd_exact"])
        for row in group
        if _has_value(row["delta_vs_paper_odd_exact"])
    ]
    deltas_same = [
        _as_float(row["delta_vs_paper_odd_same_algorithm"])
        for row in group
        if _has_value(row["delta_vs_paper_odd_same_algorithm"])
    ]
    evaluations = [
        _as_float(row["evaluations"])
        for row in group
        if _has_value(row["evaluations"])
    ]
    elapsed = [_as_float(row["elapsed_s"]) for row in group if _has_value(row["elapsed_s"])]
    first = group[0]
    exact_cost = _as_float(first["exact_cost"]) if _has_value(first["exact_cost"]) else ""
    exact_matches = 0
    if exact_cost != "":
        exact_matches = sum(1 for cost in costs if cost == exact_cost)
    return {
        "analysis_scope": first["analysis_scope"],
        "algorithm": first["algorithm"],
        "name": first["name"],
        "class": first["class"],
        "path": first["path"],
        "scenario": first["scenario"],
        "scenario_source": first["scenario_source"],
        "cities": first["cities"],
        "cars": first["cars"],
        "returnable_count": first["returnable_count"],
        "runs": len(group),
        "exact_cost": exact_cost,
        "paper_odd_exact_cost": first["paper_odd_exact_cost"],
        "best_cost": min(costs),
        "mean_cost": mean(costs),
        "median_cost": median(costs),
        "best_gap_to_exact_percent": min(gaps) if gaps else "",
        "mean_gap_to_exact_percent": mean(gaps) if gaps else "",
        "median_gap_to_exact_percent": median(gaps) if gaps else "",
        "exact_match_runs": exact_matches,
        "mean_delta_vs_paper_odd_exact": mean(deltas_exact) if deltas_exact else "",
        "mean_delta_vs_paper_odd_same_algorithm": mean(deltas_same) if deltas_same else "",
        "max_evaluations": first["max_evaluations"],
        "budget_exhausted_runs": sum(1 for row in group if _as_bool(row["budget_exhausted"])),
        "over_budget_runs": sum(1 for row in group if _as_bool(row["over_budget"])),
        "mean_evaluations": mean(evaluations) if evaluations else "",
        "max_observed_evaluations": max(evaluations) if evaluations else "",
        "mean_time_s": mean(elapsed) if elapsed else "",
        "work_units_kind": first["work_units_kind"],
        "evidence_label": first["evidence_label"],
        "status": "ok" if all(row["status"] == "ok" for row in group) else "mixed",
    }


def _aggregate_summary_group(group: list[dict[str, object]]) -> dict[str, object]:
    costs = [_as_float(row["cost"]) for row in group]
    gaps = [_as_float(row["gap_to_exact_percent"]) for row in group if _has_value(row["gap_to_exact_percent"])]
    deltas_exact = [
        _as_float(row["delta_vs_paper_odd_exact"])
        for row in group
        if _has_value(row["delta_vs_paper_odd_exact"])
    ]
    deltas_same = [
        _as_float(row["delta_vs_paper_odd_same_algorithm"])
        for row in group
        if _has_value(row["delta_vs_paper_odd_same_algorithm"])
    ]
    evaluations = [
        _as_float(row["evaluations"])
        for row in group
        if _has_value(row["evaluations"])
    ]
    exact_by_instance = {
        str(row["name"]): _as_float(row["exact_cost"])
        for row in group
        if _has_value(row["exact_cost"])
    }
    best_by_instance: dict[str, float] = {}
    for row in group:
        name = str(row["name"])
        cost = _as_float(row["cost"])
        best_by_instance[name] = min(cost, best_by_instance.get(name, cost))
    first = group[0]
    exact_best_instances = sum(
        1
        for name, exact_cost in exact_by_instance.items()
        if best_by_instance.get(name) == exact_cost
    )
    run_exact_matches = sum(
        1
        for row in group
        if _has_value(row["exact_cost"]) and _as_float(row["cost"]) == _as_float(row["exact_cost"])
    )
    return {
        "analysis_scope": first["analysis_scope"],
        "algorithm": first["algorithm"],
        "scenario": first["scenario"],
        "scenario_source": first["scenario_source"],
        "instances": len({str(row["name"]) for row in group}),
        "total_runs": len(group),
        "exact_best_instances": exact_best_instances,
        "run_level_exact_matches": run_exact_matches,
        "mean_run_cost": mean(costs),
        "mean_run_gap_to_exact_percent": mean(gaps) if gaps else "",
        "median_run_gap_to_exact_percent": median(gaps) if gaps else "",
        "mean_delta_vs_paper_odd_exact": mean(deltas_exact) if deltas_exact else "",
        "mean_delta_vs_paper_odd_same_algorithm": mean(deltas_same) if deltas_same else "",
        "max_evaluations": first["max_evaluations"],
        "budget_exhausted_runs": sum(1 for row in group if _as_bool(row["budget_exhausted"])),
        "over_budget_runs": sum(1 for row in group if _as_bool(row["over_budget"])),
        "mean_evaluations": mean(evaluations) if evaluations else "",
        "max_observed_evaluations": max(evaluations) if evaluations else "",
        "work_units_kind": first["work_units_kind"],
        "evidence_label": first["evidence_label"],
    }


def _aggregate_comparison_group(group: list[dict[str, object]]) -> dict[str, object]:
    deltas = [_as_float(row["delta_cost_first_minus_second"]) for row in group]
    gap_deltas = [_as_float(row["delta_gap_first_minus_second"]) for row in group]
    first_gaps = [_as_float(row["first_gap_to_exact_percent"]) for row in group]
    second_gaps = [_as_float(row["second_gap_to_exact_percent"]) for row in group]
    first_costs = [_as_float(row["first_cost"]) for row in group]
    second_costs = [_as_float(row["second_cost"]) for row in group]
    exact_costs = [_as_float(row["exact_cost"]) for row in group]
    first = group[0]
    return {
        "analysis_scope": first["analysis_scope"],
        "scenario": first["scenario"],
        "first_algorithm": first["first_algorithm"],
        "second_algorithm": first["second_algorithm"],
        "instances": len({str(row["name"]) for row in group}),
        "paired_runs": len(group),
        "first_better_runs": sum(1 for delta in deltas if delta < 0),
        "second_better_runs": sum(1 for delta in deltas if delta > 0),
        "tie_runs": sum(1 for delta in deltas if delta == 0),
        "mean_delta_cost_first_minus_second": mean(deltas),
        "median_delta_cost_first_minus_second": median(deltas),
        "mean_delta_gap_first_minus_second": mean(gap_deltas),
        "median_delta_gap_first_minus_second": median(gap_deltas),
        "mean_first_gap_to_exact_percent": mean(first_gaps),
        "mean_second_gap_to_exact_percent": mean(second_gaps),
        "first_exact_match_runs": sum(
            1 for cost, exact_cost in zip(first_costs, exact_costs) if cost == exact_cost
        ),
        "second_exact_match_runs": sum(
            1 for cost, exact_cost in zip(second_costs, exact_costs) if cost == exact_cost
        ),
        "first_over_budget_runs": sum(1 for row in group if _as_bool(row["first_over_budget"])),
        "second_over_budget_runs": sum(1 for row in group if _as_bool(row["second_over_budget"])),
        "work_units_kind": first["work_units_kind"],
        "evidence_label": first["evidence_label"],
    }


def _has_value(value: object) -> bool:
    return value not in ("", None)


def _as_float(value: object) -> float:
    return float(value)


def _as_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def _over_budget(evaluations: object, max_evaluations: object) -> object:
    if not _has_value(evaluations) or not _has_value(max_evaluations):
        return ""
    return _as_float(evaluations) > _as_float(max_evaluations)


def _gap_percent(cost: float, exact_cost: float) -> float:
    if exact_cost == 0:
        return 0.0
    return ((cost - exact_cost) / exact_cost) * 100.0


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
