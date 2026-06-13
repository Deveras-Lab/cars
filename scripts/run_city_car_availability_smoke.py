#!/usr/bin/env python3
"""Run exact-DP smoke checks for city-car availability CaRS variants."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from statistics import mean, median
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.baselines import build_baseline_manifest  # noqa: E402
from graph_optimization.cars import Solution, rental_segments  # noqa: E402
from graph_optimization.exact import solve_exact_dp  # noqa: E402
from graph_optimization.grasp_vnd import GRASPVNDConfig, run_grasp_vnd  # noqa: E402
from graph_optimization.ils import ILSConfig, ils_neighborhoods_for_profile, run_ils  # noqa: E402
from graph_optimization.local_search import LocalSearchConfig, run_local_search, sequential_solution  # noqa: E402
from graph_optimization.memetic import MemeticConfig, run_memetic  # noqa: E402
from graph_optimization.parser import read_car_file  # noqa: E402
from graph_optimization.variants import (  # noqa: E402
    CityCarAvailabilityScenario,
    apply_city_car_availability_definition,
    city_car_availability_scenario,
    load_city_car_availability_scenarios,
)


DEFAULT_SCENARIOS = ("all", "city_1_primary_only", "paper_odd_primary_only")

_FIELDNAMES = [
    "name",
    "class",
    "path",
    "scenario",
    "scenario_source",
    "description",
    "cities",
    "cars",
    "restricted_city_count",
    "available_pair_count",
    "total_possible_pairs",
    "availability_signature",
    "restricted_city_positions",
    "solution_segment_count",
    "segment_start_positions",
    "restricted_segment_start_count",
    "restricted_segment_start_ratio",
    "min_available_cars_at_segment_start",
    "mean_available_cars_at_segment_start",
    "segment_start_signature",
    "segment_return_signature",
    "algorithm",
    "run",
    "seed",
    "cost",
    "exact_cost",
    "gap_to_exact_percent",
    "all_available_exact_cost",
    "delta_vs_all_available_exact",
    "gap_vs_all_available_percent",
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

_SUMMARY_FIELDNAMES = [
    "analysis_scope",
    "algorithm",
    "scenario",
    "scenario_source",
    "instances",
    "total_runs",
    "restricted_city_count_mean",
    "available_pair_count_mean",
    "mean_solution_segment_count",
    "mean_restricted_segment_start_count",
    "mean_restricted_segment_start_ratio",
    "mean_available_cars_at_segment_start",
    "best_cost",
    "mean_cost",
    "median_cost",
    "mean_gap_to_exact_percent",
    "exact_match_runs",
    "mean_delta_vs_all_available_exact",
    "max_delta_vs_all_available_exact",
    "mean_gap_vs_all_available_percent",
    "max_evaluations",
    "budget_exhausted_runs",
    "over_budget_runs",
    "mean_evaluations",
    "total_states",
    "mean_time_s",
    "work_units_kind",
    "evidence_label",
    "status",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-cities", type=int, default=12)
    parser.add_argument("--max-states", type=int, default=2_000_000)
    parser.add_argument("--scenarios", nargs="*", default=list(DEFAULT_SCENARIOS))
    parser.add_argument(
        "--scenario-config",
        action="append",
        default=[],
        help="JSON file with city-car availability scenarios.",
    )
    parser.add_argument(
        "--heuristic",
        action="append",
        choices=(
            "none",
            "grasp_vnd",
            "grasp_pickup_lookahead",
            "grasp_segment_boundary",
            "ils",
            "ils_route_dp",
            "local_search",
            "memetic",
            "all",
            "all_with_memetic",
        ),
        default=[],
        help=(
            "Heuristic to run. Repeat for multiple heuristics, use 'all' for "
            "GRASP+VND/ILS/local-search, 'grasp_pickup_lookahead' for the "
            "availability-aware GRASP construction diagnostic, "
            "'grasp_segment_boundary' for the segment-boundary construction "
            "diagnostic, 'ils_route_dp' for ILS with fixed-route DP "
            "reoptimization in local search, or 'all_with_memetic' to include "
            "the availability-aware Python memetic baseline."
        ),
    )
    parser.add_argument("--heuristic-runs", type=int, default=3)
    parser.add_argument("--heuristic-budget", type=int, default=300)
    parser.add_argument("--seed-base", type=int, default=20260612)
    parser.add_argument("--grasp-iterations", type=int, default=20)
    parser.add_argument("--grasp-rcl-size", type=int, default=2)
    parser.add_argument("--grasp-local-search-passes", type=int, default=1)
    parser.add_argument("--ils-iterations", type=int, default=100)
    parser.add_argument("--ils-perturbation-strength", type=int, default=2)
    parser.add_argument("--ils-local-search-passes", type=int, default=1)
    parser.add_argument("--ils-initialization", default="greedy")
    parser.add_argument("--ils-rcl-size", type=int, default=2)
    parser.add_argument("--ils-neighborhood-profile", default="default")
    parser.add_argument("--ils-acceptance", default="improvement")
    parser.add_argument("--ils-perturbation-profile", default="block_reinsert")
    parser.add_argument("--local-search-passes", type=int, default=1)
    parser.add_argument("--memetic-population-size", type=int, default=50)
    parser.add_argument("--memetic-iterations", type=int, default=100)
    parser.add_argument("--memetic-local-passes", type=int, default=1)
    parser.add_argument(
        "--skip-exact",
        action="store_true",
        help=(
            "Run heuristic rows without solving exact DP references. Exact-cost, "
            "gap, and all-available exact fields are left blank."
        ),
    )
    parser.add_argument("--analysis-scope", default="city_car_availability_smoke")
    parser.add_argument(
        "--output",
        default="experiments/runs/city_car_availability_smoke.csv",
        help="CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--summary-output",
        default="experiments/runs/city_car_availability_smoke_summary.csv",
        help="Scenario summary CSV path relative to the repository root. Use '' to skip.",
    )
    parser.add_argument(
        "--instances",
        nargs="*",
        help="Optional instance paths relative to the repository root.",
    )
    args = parser.parse_args()

    if args.max_cities < 2:
        raise ValueError("city-car availability smoke requires --max-cities >= 2")
    if args.max_states < 1:
        raise ValueError("city-car availability smoke requires --max-states >= 1")
    if args.heuristic_runs < 1:
        raise ValueError("city-car availability smoke requires --heuristic-runs >= 1")
    if args.heuristic_budget < 1:
        raise ValueError("city-car availability smoke requires --heuristic-budget >= 1")
    if args.grasp_iterations < 1:
        raise ValueError("city-car availability smoke requires --grasp-iterations >= 1")
    if args.grasp_rcl_size < 1:
        raise ValueError("city-car availability smoke requires --grasp-rcl-size >= 1")
    if args.grasp_local_search_passes < 1:
        raise ValueError("city-car availability smoke requires --grasp-local-search-passes >= 1")
    if args.ils_iterations < 1:
        raise ValueError("city-car availability smoke requires --ils-iterations >= 1")
    if args.ils_perturbation_strength < 1:
        raise ValueError("city-car availability smoke requires --ils-perturbation-strength >= 1")
    if args.ils_local_search_passes < 1:
        raise ValueError("city-car availability smoke requires --ils-local-search-passes >= 1")
    if args.ils_rcl_size < 1:
        raise ValueError("city-car availability smoke requires --ils-rcl-size >= 1")
    if args.local_search_passes < 1:
        raise ValueError("city-car availability smoke requires --local-search-passes >= 1")
    if args.memetic_population_size < 1:
        raise ValueError("city-car availability smoke requires --memetic-population-size >= 1")
    if args.memetic_iterations < 1:
        raise ValueError("city-car availability smoke requires --memetic-iterations >= 1")
    if args.memetic_local_passes < 1:
        raise ValueError("city-car availability smoke requires --memetic-local-passes >= 1")
    heuristics = _selected_heuristics(args.heuristic)
    if args.skip_exact and not heuristics:
        raise ValueError("city-car availability --skip-exact requires at least one heuristic")

    manifest = build_baseline_manifest(ROOT)
    instance_paths = args.instances or manifest["recommended_first_research_cycle"]["validation_instances"]
    rows: list[dict[str, object]] = []
    for instance_index, relative_path in enumerate(instance_paths):
        path = ROOT / relative_path
        base = read_car_file(path).instance
        if base.n_cities > args.max_cities:
            continue

        scenarios = _scenario_definitions(base, args.scenarios, args.scenario_config)
        instance_rows: list[dict[str, object]] = []
        exact_costs: dict[str, object] = {}
        all_available_exact_cost: object = ""
        variants = [
            (apply_city_car_availability_definition(base, scenario), scenario)
            for scenario in scenarios
        ]
        if args.skip_exact:
            exact_costs = {scenario.name: "" for scenario in scenarios}
        else:
            for variant, scenario in variants:
                result = solve_exact_dp(variant, max_states=args.max_states)
                exact_costs[scenario.name] = result.cost
                if scenario.name == "all":
                    all_available_exact_cost = result.cost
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
                        states=result.states,
                        max_evaluations="",
                        evaluations="",
                        elapsed_s=result.elapsed_s,
                        budget_exhausted="",
                        all_available_exact_cost="",
                        solution=None,
                        evidence_label="new_variant_exact_result",
                        analysis_scope=args.analysis_scope,
                    )
                )
            if all_available_exact_cost == "":
                raise ValueError("city-car availability smoke requires an all scenario for comparison")

        for row in instance_rows:
            row["all_available_exact_cost"] = all_available_exact_cost
            row["delta_vs_all_available_exact"] = float(row["cost"]) - float(all_available_exact_cost)
            row["gap_vs_all_available_percent"] = _gap_percent(
                float(row["cost"]),
                float(all_available_exact_cost),
            )
        heuristic_rows = []
        if heuristics:
            heuristic_rows = _heuristic_rows(
                base,
                relative_path,
                variants,
                exact_costs,
                all_available_exact_cost=all_available_exact_cost,
                instance_index=instance_index,
                heuristics=heuristics,
                runs=args.heuristic_runs,
                seed_base=args.seed_base,
                budget=args.heuristic_budget,
                grasp_iterations=args.grasp_iterations,
                grasp_rcl_size=args.grasp_rcl_size,
                grasp_local_search_passes=args.grasp_local_search_passes,
                ils_iterations=args.ils_iterations,
                ils_perturbation_strength=args.ils_perturbation_strength,
                ils_local_search_passes=args.ils_local_search_passes,
                ils_initialization=args.ils_initialization,
                ils_rcl_size=args.ils_rcl_size,
                ils_neighborhood_profile=args.ils_neighborhood_profile,
                ils_acceptance=args.ils_acceptance,
                ils_perturbation_profile=args.ils_perturbation_profile,
                local_search_passes=args.local_search_passes,
                memetic_population_size=args.memetic_population_size,
                memetic_iterations=args.memetic_iterations,
                memetic_local_passes=args.memetic_local_passes,
                analysis_scope=args.analysis_scope,
                evidence_label=(
                    "new_variant_heuristic_result_without_exact_reference"
                    if args.skip_exact
                    else "new_variant_heuristic_result"
                ),
            )
        if all_available_exact_cost != "":
            for row in heuristic_rows:
                row["all_available_exact_cost"] = all_available_exact_cost
                row["delta_vs_all_available_exact"] = float(row["cost"]) - float(all_available_exact_cost)
                row["gap_vs_all_available_percent"] = _gap_percent(
                    float(row["cost"]),
                    float(all_available_exact_cost),
                )
        rows.extend(instance_rows)
        rows.extend(heuristic_rows)
        print(
            f"{base.name}: {len(scenarios)} availability scenarios "
            f"{'run without exact DP' if args.skip_exact else 'solved'}"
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

    if args.summary_output:
        summary_rows = _summary_rows(rows)
        summary_output = ROOT / args.summary_output
        summary_output.parent.mkdir(parents=True, exist_ok=True)
        with summary_output.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=_SUMMARY_FIELDNAMES)
            writer.writeheader()
            writer.writerows(summary_rows)
        print(f"wrote {len(summary_rows)} summary rows to {_display_path(summary_output)}")
    return 0


def _scenario_definitions(
    base,
    scenario_names: list[str],
    scenario_configs: list[str],
) -> tuple[CityCarAvailabilityScenario, ...]:
    definitions = [city_car_availability_scenario(base, name) for name in scenario_names]
    for config in scenario_configs:
        definitions.extend(load_city_car_availability_scenarios(base, ROOT / config))
    seen: set[str] = set()
    duplicates = []
    for scenario in definitions:
        if scenario.name in seen:
            duplicates.append(scenario.name)
        seen.add(scenario.name)
    if duplicates:
        raise ValueError(f"duplicate city-car availability scenario names: {sorted(set(duplicates))}")
    if "all" not in seen:
        raise ValueError("city-car availability smoke requires an all scenario for comparison")
    return tuple(definitions)


def _selected_heuristics(values: list[str]) -> tuple[str, ...]:
    if not values or values == ["none"]:
        return ()
    if "none" in values and len(values) > 1:
        raise ValueError("city-car availability smoke cannot combine heuristic 'none' with other values")
    if "all_with_memetic" in values:
        selected = ("grasp_vnd", "ils", "local_search", "memetic")
    elif "all" in values:
        selected = ("grasp_vnd", "ils", "local_search")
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
    exact_costs: dict[str, object],
    *,
    all_available_exact_cost: float,
    instance_index: int,
    heuristics: tuple[str, ...],
    runs: int,
    seed_base: int,
    budget: int,
    grasp_iterations: int,
    grasp_rcl_size: int,
    grasp_local_search_passes: int,
    ils_iterations: int,
    ils_perturbation_strength: int,
    ils_local_search_passes: int,
    ils_initialization: str,
    ils_rcl_size: int,
    ils_neighborhood_profile: str,
    ils_acceptance: str,
    ils_perturbation_profile: str,
    local_search_passes: int,
    memetic_population_size: int,
    memetic_iterations: int,
    memetic_local_passes: int,
    analysis_scope: str,
    evidence_label: str,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    grasp_config = GRASPVNDConfig(
        iterations=grasp_iterations,
        rcl_size=grasp_rcl_size,
        local_search_passes=grasp_local_search_passes,
        max_evaluations=budget,
    )
    grasp_pickup_lookahead_config = GRASPVNDConfig(
        iterations=grasp_iterations,
        rcl_size=grasp_rcl_size,
        construction_profile="pickup_lookahead",
        local_search_passes=grasp_local_search_passes,
        max_evaluations=budget,
    )
    grasp_segment_boundary_config = GRASPVNDConfig(
        iterations=grasp_iterations,
        rcl_size=grasp_rcl_size,
        construction_profile="segment_boundary",
        local_search_passes=grasp_local_search_passes,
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
    ils_route_dp_config = ILSConfig(
        iterations=ils_iterations,
        perturbation_strength=ils_perturbation_strength,
        local_search_passes=ils_local_search_passes,
        neighborhoods=ils_neighborhoods_for_profile("route_dp"),
        max_evaluations=budget,
        initialization=ils_initialization,
        rcl_size=ils_rcl_size,
        acceptance=ils_acceptance,
        perturbation_profile=ils_perturbation_profile,
    )
    local_config = LocalSearchConfig(passes=local_search_passes, max_evaluations=budget)
    memetic_config = MemeticConfig(
        population_size=memetic_population_size,
        iterations=memetic_iterations,
        local_passes=memetic_local_passes,
        max_evaluations=budget,
    )
    for run in range(runs):
        seed = seed_base + instance_index * 10_000 + run
        for heuristic in heuristics:
            for variant, scenario in variants:
                if heuristic == "grasp_vnd":
                    result = run_grasp_vnd(variant, seed=seed, config=grasp_config)
                    solution = result.solution
                    cost = result.cost
                    evaluations = result.evaluations
                    elapsed_s = result.elapsed_s
                    budget_exhausted = result.budget_exhausted
                elif heuristic == "grasp_pickup_lookahead":
                    result = run_grasp_vnd(
                        variant,
                        seed=seed,
                        config=grasp_pickup_lookahead_config,
                    )
                    solution = result.solution
                    cost = result.cost
                    evaluations = result.evaluations
                    elapsed_s = result.elapsed_s
                    budget_exhausted = result.budget_exhausted
                elif heuristic == "grasp_segment_boundary":
                    result = run_grasp_vnd(
                        variant,
                        seed=seed,
                        config=grasp_segment_boundary_config,
                    )
                    solution = result.solution
                    cost = result.cost
                    evaluations = result.evaluations
                    elapsed_s = result.elapsed_s
                    budget_exhausted = result.budget_exhausted
                elif heuristic == "ils":
                    result = run_ils(variant, seed=seed, config=ils_config)
                    solution = result.solution
                    cost = result.cost
                    evaluations = result.evaluations
                    elapsed_s = result.elapsed_s
                    budget_exhausted = result.budget_exhausted
                elif heuristic == "ils_route_dp":
                    result = run_ils(variant, seed=seed, config=ils_route_dp_config)
                    solution = result.solution
                    cost = result.cost
                    evaluations = result.evaluations
                    elapsed_s = result.elapsed_s
                    budget_exhausted = result.budget_exhausted
                elif heuristic == "local_search":
                    initial = sequential_solution(variant)
                    result = run_local_search(variant, initial, local_config)
                    solution = result.solution
                    cost = result.cost
                    evaluations = result.evaluations
                    elapsed_s = result.elapsed_s
                    budget_exhausted = result.budget_exhausted
                elif heuristic == "memetic":
                    result = run_memetic(variant, seed=seed, config=memetic_config)
                    solution = result.solution
                    cost = result.cost
                    evaluations = result.evaluations
                    elapsed_s = result.elapsed_s
                    budget_exhausted = result.budget_exhausted
                else:
                    raise ValueError(f"unsupported city-car availability heuristic: {heuristic}")
                if variant.name and solution is None:
                    raise ValueError("heuristic returned no solution")
                rows.append(
                    _row(
                        base,
                        relative_path,
                        scenario,
                        algorithm=heuristic,
                        run=run,
                        seed=seed,
                        cost=cost,
                        exact_cost=exact_costs[scenario.name],
                        states="",
                        max_evaluations=budget,
                        evaluations=evaluations,
                        elapsed_s=elapsed_s,
                        budget_exhausted=budget_exhausted,
                        all_available_exact_cost=all_available_exact_cost,
                        solution=solution,
                        evidence_label=evidence_label,
                        analysis_scope=analysis_scope,
                    )
                )
    return rows


def _row(
    base,
    relative_path: str,
    scenario: CityCarAvailabilityScenario,
    *,
    algorithm: str,
    run,
    seed,
    cost: float,
    exact_cost,
    states: int,
    max_evaluations,
    evaluations,
    elapsed_s: float,
    budget_exhausted,
    all_available_exact_cost,
    solution: Solution | None,
    evidence_label: str,
    analysis_scope: str,
) -> dict[str, object]:
    restricted_city_count = sum(
        1
        for cars in scenario.available_cars_by_city.values()
        if len(cars) < base.n_cars
    )
    available_pair_count = sum(len(cars) for cars in scenario.available_cars_by_city.values())
    total_possible_pairs = base.n_cities * base.n_cars
    solution_diagnostics = _solution_diagnostics(base, scenario, solution)
    return {
        "name": base.name,
        "class": "noneuclidean" if base.name.endswith("n") else "euclidean",
        "path": relative_path,
        "scenario": scenario.name,
        "scenario_source": scenario.source,
        "description": scenario.description,
        "cities": base.n_cities,
        "cars": base.n_cars,
        "restricted_city_count": restricted_city_count,
        "available_pair_count": available_pair_count,
        "total_possible_pairs": total_possible_pairs,
        "availability_signature": _availability_signature(scenario),
        **solution_diagnostics,
        "algorithm": algorithm,
        "run": run,
        "seed": seed,
        "cost": cost,
        "exact_cost": exact_cost,
        "gap_to_exact_percent": "" if exact_cost in ("", None) else _gap_percent(cost, float(exact_cost)),
        "all_available_exact_cost": all_available_exact_cost,
        "delta_vs_all_available_exact": "",
        "gap_vs_all_available_percent": "",
        "states": states,
        "max_evaluations": max_evaluations,
        "evaluations": evaluations,
        "elapsed_s": f"{elapsed_s:.6f}",
        "budget_exhausted": budget_exhausted,
        "over_budget": _over_budget(evaluations, max_evaluations),
        "work_units_kind": "dp_states" if algorithm == "exact_dp" else "solution_cost_calls",
        "evidence_label": evidence_label,
        "analysis_scope": analysis_scope,
        "status": "ok",
    }


def _summary_rows(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    grouped: dict[tuple[str, str], list[dict[str, object]]] = {}
    for row in rows:
        key = (str(row["algorithm"]), str(row["scenario"]))
        grouped.setdefault(key, []).append(row)
    output = [_aggregate_summary_group(group) for _key, group in sorted(grouped.items())]
    output.sort(key=lambda row: (str(row["algorithm"]), str(row["scenario"])))
    return output


def _aggregate_summary_group(group: list[dict[str, object]]) -> dict[str, object]:
    first = group[0]
    deltas = _present_floats(group, "delta_vs_all_available_exact")
    gaps = _present_floats(group, "gap_vs_all_available_percent")
    exact_gaps = _present_floats(group, "gap_to_exact_percent")
    costs = [_as_float(row["cost"]) for row in group]
    evaluations = [
        _as_float(row["evaluations"])
        for row in group
        if row["evaluations"] not in ("", None)
    ]
    segment_counts = _present_floats(group, "solution_segment_count")
    restricted_segment_counts = _present_floats(group, "restricted_segment_start_count")
    restricted_segment_ratios = _present_floats(group, "restricted_segment_start_ratio")
    mean_start_availability = _present_floats(group, "mean_available_cars_at_segment_start")
    return {
        "analysis_scope": first["analysis_scope"],
        "algorithm": first["algorithm"],
        "scenario": first["scenario"],
        "scenario_source": first["scenario_source"],
        "instances": len({str(row["name"]) for row in group}),
        "total_runs": len(group),
        "restricted_city_count_mean": mean(_as_float(row["restricted_city_count"]) for row in group),
        "available_pair_count_mean": mean(_as_float(row["available_pair_count"]) for row in group),
        "mean_solution_segment_count": mean(segment_counts) if segment_counts else "",
        "mean_restricted_segment_start_count": (
            mean(restricted_segment_counts) if restricted_segment_counts else ""
        ),
        "mean_restricted_segment_start_ratio": (
            mean(restricted_segment_ratios) if restricted_segment_ratios else ""
        ),
        "mean_available_cars_at_segment_start": (
            mean(mean_start_availability) if mean_start_availability else ""
        ),
        "best_cost": min(costs),
        "mean_cost": mean(costs),
        "median_cost": median(costs),
        "mean_gap_to_exact_percent": mean(exact_gaps) if exact_gaps else "",
        "exact_match_runs": (
            sum(
                1
                for row in group
                if _has_value(row["exact_cost"])
                and _as_float(row["cost"]) == _as_float(row["exact_cost"])
            )
            if exact_gaps
            else ""
        ),
        "mean_delta_vs_all_available_exact": mean(deltas) if deltas else "",
        "max_delta_vs_all_available_exact": max(deltas) if deltas else "",
        "mean_gap_vs_all_available_percent": mean(gaps) if gaps else "",
        "max_evaluations": first["max_evaluations"],
        "budget_exhausted_runs": sum(1 for row in group if _as_bool(row["budget_exhausted"])),
        "over_budget_runs": sum(1 for row in group if _as_bool(row["over_budget"])),
        "mean_evaluations": mean(evaluations) if evaluations else "",
        "total_states": sum(
            int(row["states"])
            for row in group
            if row["states"] not in ("", None)
        ),
        "mean_time_s": mean(_as_float(row["elapsed_s"]) for row in group),
        "work_units_kind": first["work_units_kind"],
        "evidence_label": first["evidence_label"],
        "status": "ok" if all(row["status"] == "ok" for row in group) else "mixed",
    }


def _availability_signature(scenario: CityCarAvailabilityScenario) -> str:
    parts = []
    for city in sorted(scenario.available_cars_by_city):
        cars = ",".join(str(car) for car in sorted(scenario.available_cars_by_city[city]))
        parts.append(f"{city}:{cars}")
    return ";".join(parts)


def _solution_diagnostics(
    base,
    scenario: CityCarAvailabilityScenario,
    solution: Solution | None,
) -> dict[str, object]:
    if solution is None:
        return {
            "restricted_city_positions": "",
            "solution_segment_count": "",
            "segment_start_positions": "",
            "restricted_segment_start_count": "",
            "restricted_segment_start_ratio": "",
            "min_available_cars_at_segment_start": "",
            "mean_available_cars_at_segment_start": "",
            "segment_start_signature": "",
            "segment_return_signature": "",
        }

    restricted_cities = {
        city
        for city, cars in scenario.available_cars_by_city.items()
        if len(cars) < base.n_cars
    }
    restricted_positions = [
        f"{position}:{city}"
        for position, city in enumerate(solution.tour)
        if city in restricted_cities
    ]
    route_positions = {city: position for position, city in enumerate(solution.tour)}
    segments = rental_segments(solution)
    start_widths = [
        len(scenario.available_cars_by_city[segment.pickup_city])
        for segment in segments
    ]
    restricted_segment_start_count = sum(width < base.n_cars for width in start_widths)
    segment_start_parts = []
    segment_return_parts = []
    for segment, width in zip(segments, start_widths):
        start_position = route_positions[segment.pickup_city]
        return_position = route_positions[segment.dropoff_city]
        available = ",".join(
            str(car) for car in sorted(scenario.available_cars_by_city[segment.pickup_city])
        )
        segment_start_parts.append(
            f"{start_position}:{segment.pickup_city}:car{segment.car}:avail{width}:{available}"
        )
        segment_return_parts.append(
            f"{return_position}:{segment.dropoff_city}:returnable{int(base.can_return(segment.dropoff_city))}"
        )

    return {
        "restricted_city_positions": "|".join(restricted_positions),
        "solution_segment_count": len(segments),
        "segment_start_positions": "|".join(
            f"{route_positions[segment.pickup_city]}:{segment.pickup_city}"
            for segment in segments
        ),
        "restricted_segment_start_count": restricted_segment_start_count,
        "restricted_segment_start_ratio": (
            "" if not segments else restricted_segment_start_count / len(segments)
        ),
        "min_available_cars_at_segment_start": min(start_widths) if start_widths else "",
        "mean_available_cars_at_segment_start": mean(start_widths) if start_widths else "",
        "segment_start_signature": "|".join(segment_start_parts),
        "segment_return_signature": "|".join(segment_return_parts),
    }


def _gap_percent(cost: float, reference: float) -> float:
    if reference == 0:
        return 0.0 if cost == 0 else float("inf")
    return ((cost - reference) / reference) * 100.0


def _as_float(value: object) -> float:
    return float(value)


def _has_value(value: object) -> bool:
    return value not in ("", None)


def _present_floats(group: list[dict[str, object]], field: str) -> list[float]:
    return [_as_float(row[field]) for row in group if _has_value(row[field])]


def _as_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes"}


def _over_budget(evaluations: object, max_evaluations: object) -> object:
    if not _has_value(evaluations) or not _has_value(max_evaluations):
        return ""
    return _as_float(evaluations) > _as_float(max_evaluations)


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
