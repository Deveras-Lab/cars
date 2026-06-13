#!/usr/bin/env python3
"""Run exact-DP and optional heuristic smoke checks for topology return costs."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from statistics import mean, median
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import RentalSegment, Solution, rental_segments  # noqa: E402
from graph_optimization.exact import ExactSolutionResult, solve_exact_dp_with_solution  # noqa: E402
from graph_optimization.grasp_vnd import GRASPVNDConfig, run_grasp_vnd  # noqa: E402
from graph_optimization.ils import ILSConfig, run_ils  # noqa: E402
from graph_optimization.local_search import LocalSearchConfig, run_local_search, sequential_solution  # noqa: E402
from graph_optimization.parser import read_car_file  # noqa: E402
from graph_optimization.variants import (  # noqa: E402
    TopologyReturnCostScenario,
    apply_topology_return_cost_definition,
    load_topology_return_cost_scenarios,
)


DEFAULT_INSTANCES = (
    "data/instances/noneuclidean/Mauritania10n.car",
    "data/instances/noneuclidean/Colombia11n.car",
    "data/instances/noneuclidean/Angola12n.car",
)

DEFAULT_SCENARIO_CONFIG = "experiments/configs/topology_return_cost_smoke_scenarios_v1.json"

_FIELDNAMES = [
    "protocol_label",
    "algorithm",
    "config_label",
    "name",
    "class",
    "path",
    "max_evaluations",
    "scenario",
    "scenario_source",
    "description",
    "cities",
    "cars",
    "override_count",
    "override_return_hit_count",
    "override_return_hit_signature",
    "solution_tour",
    "solution_cars",
    "solution_segment_signature",
    "run",
    "seed",
    "initial_cost",
    "cost",
    "best_cost",
    "improvement",
    "exact_cost",
    "gap_to_exact_percent",
    "base_exact_cost",
    "delta_vs_base_exact",
    "gap_vs_base_exact_percent",
    "states",
    "evaluations",
    "elapsed_s",
    "budget_exhausted",
    "over_budget",
    "work_units_kind",
    "parameter_signature",
    "perturbation_operator_counts",
    "evidence_label",
    "analysis_scope",
    "status",
]

_SUMMARY_FIELDNAMES = [
    "protocol_label",
    "analysis_scope",
    "algorithm",
    "scenario",
    "scenario_source",
    "instances",
    "total_runs",
    "max_evaluations",
    "override_count",
    "mean_override_return_hit_count",
    "witness_rows",
    "best_cost",
    "mean_cost",
    "median_cost",
    "mean_gap_to_exact_percent",
    "exact_match_runs",
    "mean_delta_vs_base_exact",
    "max_delta_vs_base_exact",
    "mean_gap_vs_base_exact_percent",
    "budget_exhausted_runs",
    "over_budget_runs",
    "mean_evaluations",
    "total_states",
    "mean_time_s",
    "work_units_kind",
    "perturbation_operator_counts",
    "evidence_label",
    "status",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-cities", type=int, default=12)
    parser.add_argument("--max-states", type=int, default=2_000_000)
    parser.add_argument(
        "--scenario-config",
        action="append",
        default=[],
        help="JSON file with topology return-cost scenarios.",
    )
    parser.add_argument("--protocol-label", default="topology_return_cost_smoke_v1")
    parser.add_argument("--analysis-scope", default="topology_return_cost_smoke")
    parser.add_argument(
        "--heuristic",
        action="append",
        choices=(
            "none",
            "grasp_vnd",
            "ils",
            "ils_return_cost",
            "ils_route_return_mix",
            "local_search",
            "all",
        ),
        default=[],
        help=(
            "Optional heuristic to run against exact references. "
            "Use 'all' for the historical GRASP+VND, generic ILS, and local-search set."
        ),
    )
    parser.add_argument("--heuristic-runs", type=int, default=3)
    parser.add_argument("--heuristic-budget", type=int, default=300)
    parser.add_argument("--seed-base", type=int, default=20260612)
    parser.add_argument("--grasp-iterations", type=int, default=20)
    parser.add_argument("--grasp-rcl-size", type=int, default=2)
    parser.add_argument("--grasp-local-search-passes", type=int, default=1)
    parser.add_argument("--ils-iterations", type=int, default=50)
    parser.add_argument("--ils-perturbation-strength", type=int, default=2)
    parser.add_argument("--ils-local-search-passes", type=int, default=1)
    parser.add_argument("--ils-initialization", default="greedy")
    parser.add_argument("--ils-rcl-size", type=int, default=2)
    parser.add_argument("--local-search-passes", type=int, default=1)
    parser.add_argument(
        "--output",
        default="experiments/runs/topology_return_cost_smoke.csv",
        help="CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--summary-output",
        default="experiments/runs/topology_return_cost_smoke_summary.csv",
        help="Scenario summary CSV path relative to the repository root. Use '' to skip.",
    )
    parser.add_argument(
        "--instances",
        nargs="*",
        default=list(DEFAULT_INSTANCES),
        help="Instance paths relative to the repository root.",
    )
    args = parser.parse_args()

    if args.max_cities < 2:
        raise ValueError("topology return-cost smoke requires --max-cities >= 2")
    if args.max_states < 1:
        raise ValueError("topology return-cost smoke requires --max-states >= 1")
    if args.heuristic_runs < 1:
        raise ValueError("topology return-cost smoke requires --heuristic-runs >= 1")
    if args.heuristic_budget < 1:
        raise ValueError("topology return-cost smoke requires --heuristic-budget >= 1")
    if args.grasp_iterations < 1:
        raise ValueError("topology return-cost smoke requires --grasp-iterations >= 1")
    if args.grasp_rcl_size < 1:
        raise ValueError("topology return-cost smoke requires --grasp-rcl-size >= 1")
    if args.grasp_local_search_passes < 1:
        raise ValueError("topology return-cost smoke requires --grasp-local-search-passes >= 1")
    if args.ils_iterations < 1:
        raise ValueError("topology return-cost smoke requires --ils-iterations >= 1")
    if args.ils_perturbation_strength < 1:
        raise ValueError("topology return-cost smoke requires --ils-perturbation-strength >= 1")
    if args.ils_local_search_passes < 1:
        raise ValueError("topology return-cost smoke requires --ils-local-search-passes >= 1")
    if args.ils_rcl_size < 1:
        raise ValueError("topology return-cost smoke requires --ils-rcl-size >= 1")
    if args.local_search_passes < 1:
        raise ValueError("topology return-cost smoke requires --local-search-passes >= 1")

    scenario_configs = args.scenario_config or [DEFAULT_SCENARIO_CONFIG]
    heuristics = _selected_heuristics(args.heuristic)
    rows: list[dict[str, object]] = []
    for instance_index, relative_path in enumerate(args.instances):
        path = _resolve_path(relative_path)
        base = read_car_file(path).instance
        if base.n_cities > args.max_cities:
            continue

        scenarios = _scenario_definitions(base, scenario_configs)
        variants = [
            (apply_topology_return_cost_definition(base, scenario), scenario)
            for scenario in scenarios
        ]
        base_result = solve_exact_dp_with_solution(base, max_states=args.max_states)
        exact_costs: dict[str, float] = {}
        for variant, scenario in variants:
            result = (
                base_result
                if scenario.override_count == 0
                else solve_exact_dp_with_solution(variant, max_states=args.max_states)
            )
            exact_costs[scenario.name] = result.cost
            rows.append(
                _row(
                    base,
                    relative_path,
                    scenario,
                    algorithm="exact_dp",
                    config_label=scenario.name,
                    max_evaluations="",
                    run="",
                    seed="",
                    initial_cost="",
                    cost=result.cost,
                    exact_cost=result.cost,
                    result=result,
                    base_exact_cost=base_result.cost,
                    evaluations="",
                    elapsed_s=result.elapsed_s,
                    budget_exhausted="",
                    parameter_signature=f"max_states={args.max_states}",
                    evidence_label="new_variant_exact_result",
                    protocol_label=args.protocol_label,
                    analysis_scope=args.analysis_scope,
                )
            )

        if heuristics:
            rows.extend(
                _heuristic_rows(
                    base,
                    relative_path,
                    variants,
                    exact_costs,
                    base_exact_cost=base_result.cost,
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
                    local_search_passes=args.local_search_passes,
                    protocol_label=args.protocol_label,
                    analysis_scope=args.analysis_scope,
                )
            )

        print(
            f"{base.name}: solved {len(scenarios)} topology return-cost scenarios"
            f" with heuristics={','.join(heuristics) if heuristics else 'none'}",
            flush=True,
        )

    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=_FIELDNAMES, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {_display_path(output)}")

    if args.summary_output:
        summary_rows = _summary_rows(rows)
        summary_output = ROOT / args.summary_output
        summary_output.parent.mkdir(parents=True, exist_ok=True)
        with summary_output.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=_SUMMARY_FIELDNAMES, lineterminator="\n")
            writer.writeheader()
            writer.writerows(summary_rows)
        print(f"wrote {len(summary_rows)} summary rows to {_display_path(summary_output)}")
    return 0


def _scenario_definitions(base, scenario_configs: list[str]) -> tuple[TopologyReturnCostScenario, ...]:
    definitions: list[TopologyReturnCostScenario] = []
    for config in scenario_configs:
        definitions.extend(load_topology_return_cost_scenarios(base, _resolve_path(config)))
    seen: set[str] = set()
    duplicates = []
    for scenario in definitions:
        if scenario.name in seen:
            duplicates.append(scenario.name)
        seen.add(scenario.name)
    if duplicates:
        raise ValueError(f"duplicate topology return-cost scenario names: {sorted(set(duplicates))}")
    if "base_return_table" not in seen:
        raise ValueError("topology return-cost smoke requires a base_return_table control scenario")
    return tuple(definitions)


def _selected_heuristics(values: list[str]) -> tuple[str, ...]:
    if not values or values == ["none"]:
        return ()
    if "none" in values and len(values) > 1:
        raise ValueError("topology return-cost smoke cannot combine heuristic 'none' with other values")
    if "all" in values:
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
    exact_costs: dict[str, float],
    *,
    base_exact_cost: float,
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
    local_search_passes: int,
    protocol_label: str,
    analysis_scope: str,
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    grasp_config = GRASPVNDConfig(
        iterations=grasp_iterations,
        rcl_size=grasp_rcl_size,
        local_search_passes=grasp_local_search_passes,
        max_evaluations=budget,
    )
    ils_config = ILSConfig(
        iterations=ils_iterations,
        perturbation_strength=ils_perturbation_strength,
        local_search_passes=ils_local_search_passes,
        max_evaluations=budget,
        initialization=ils_initialization,
        rcl_size=ils_rcl_size,
    )
    ils_return_cost_config = ILSConfig(
        iterations=ils_iterations,
        perturbation_strength=ils_perturbation_strength,
        local_search_passes=ils_local_search_passes,
        max_evaluations=budget,
        initialization=ils_initialization,
        rcl_size=ils_rcl_size,
        perturbation_profile="alns_return_cost_regret",
    )
    ils_route_return_mix_config = ILSConfig(
        iterations=ils_iterations,
        perturbation_strength=ils_perturbation_strength,
        local_search_passes=ils_local_search_passes,
        max_evaluations=budget,
        initialization=ils_initialization,
        rcl_size=ils_rcl_size,
        perturbation_profile="alns_route_return_mix",
    )
    local_config = LocalSearchConfig(passes=local_search_passes, max_evaluations=budget)

    for run in range(runs):
        seed = seed_base + instance_index * 10_000 + run
        for heuristic in heuristics:
            for variant, scenario in variants:
                perturbation_operator_counts = ""
                if heuristic == "grasp_vnd":
                    result = run_grasp_vnd(variant, seed=seed, config=grasp_config)
                    solution = result.solution
                    initial_cost = ""
                    cost = result.cost
                    evaluations = result.evaluations
                    elapsed_s = result.elapsed_s
                    budget_exhausted = result.budget_exhausted
                    parameter_signature = (
                        f"max_evaluations={budget};iterations={grasp_iterations};"
                        f"rcl_size={grasp_rcl_size};local_search_passes={grasp_local_search_passes}"
                    )
                elif heuristic == "ils":
                    result = run_ils(variant, seed=seed, config=ils_config)
                    solution = result.solution
                    initial_cost = result.initial_cost
                    cost = result.cost
                    evaluations = result.evaluations
                    elapsed_s = result.elapsed_s
                    budget_exhausted = result.budget_exhausted
                    parameter_signature = (
                        f"max_evaluations={budget};iterations={ils_iterations};"
                        f"perturbation_strength={ils_perturbation_strength};"
                        f"local_search_passes={ils_local_search_passes};"
                        f"initialization={ils_initialization};rcl_size={ils_rcl_size}"
                    )
                    perturbation_operator_counts = _format_counts(result.perturbation_operator_counts)
                elif heuristic == "ils_return_cost":
                    result = run_ils(variant, seed=seed, config=ils_return_cost_config)
                    solution = result.solution
                    initial_cost = result.initial_cost
                    cost = result.cost
                    evaluations = result.evaluations
                    elapsed_s = result.elapsed_s
                    budget_exhausted = result.budget_exhausted
                    parameter_signature = (
                        f"max_evaluations={budget};iterations={ils_iterations};"
                        f"perturbation_strength={ils_perturbation_strength};"
                        f"local_search_passes={ils_local_search_passes};"
                        f"initialization={ils_initialization};rcl_size={ils_rcl_size};"
                        "perturbation_profile=alns_return_cost_regret"
                    )
                    perturbation_operator_counts = _format_counts(result.perturbation_operator_counts)
                elif heuristic == "ils_route_return_mix":
                    result = run_ils(variant, seed=seed, config=ils_route_return_mix_config)
                    solution = result.solution
                    initial_cost = result.initial_cost
                    cost = result.cost
                    evaluations = result.evaluations
                    elapsed_s = result.elapsed_s
                    budget_exhausted = result.budget_exhausted
                    parameter_signature = (
                        f"max_evaluations={budget};iterations={ils_iterations};"
                        f"perturbation_strength={ils_perturbation_strength};"
                        f"local_search_passes={ils_local_search_passes};"
                        f"initialization={ils_initialization};rcl_size={ils_rcl_size};"
                        "perturbation_profile=alns_route_return_mix"
                    )
                    perturbation_operator_counts = _format_counts(result.perturbation_operator_counts)
                elif heuristic == "local_search":
                    initial = sequential_solution(variant)
                    result = run_local_search(variant, initial, local_config)
                    solution = result.solution
                    initial_cost = result.initial_cost
                    cost = result.cost
                    evaluations = result.evaluations
                    elapsed_s = result.elapsed_s
                    budget_exhausted = result.budget_exhausted
                    parameter_signature = f"max_evaluations={budget};passes={local_search_passes}"
                else:
                    raise ValueError(f"unsupported topology return-cost heuristic: {heuristic}")

                rows.append(
                    _row(
                        base,
                        relative_path,
                        scenario,
                        algorithm=heuristic,
                        config_label=scenario.name,
                        max_evaluations=budget,
                        run=run,
                        seed=seed,
                        initial_cost=initial_cost,
                        cost=cost,
                        exact_cost=exact_costs[scenario.name],
                        result=None,
                        solution=solution,
                        base_exact_cost=base_exact_cost,
                        evaluations=evaluations,
                        elapsed_s=elapsed_s,
                        budget_exhausted=budget_exhausted,
                        parameter_signature=parameter_signature,
                        perturbation_operator_counts=perturbation_operator_counts,
                        evidence_label="new_variant_heuristic_result",
                        protocol_label=protocol_label,
                        analysis_scope=analysis_scope,
                    )
                )
    return rows


def _row(
    base,
    relative_path: str,
    scenario: TopologyReturnCostScenario,
    *,
    algorithm: str,
    config_label: str,
    max_evaluations,
    run,
    seed,
    initial_cost,
    cost: float,
    exact_cost: float,
    result: ExactSolutionResult | None,
    solution: Solution | None = None,
    base_exact_cost: float,
    evaluations,
    elapsed_s: float,
    budget_exhausted,
    parameter_signature: str,
    evidence_label: str,
    protocol_label: str,
    analysis_scope: str,
    perturbation_operator_counts: str = "",
) -> dict[str, object]:
    solution = result.solution if result is not None else solution
    states = result.states if result is not None else ""
    witness = _solution_fields(solution, scenario)
    improvement = "" if initial_cost == "" else float(initial_cost) - float(cost)
    return {
        "protocol_label": protocol_label,
        "algorithm": algorithm,
        "config_label": config_label,
        "name": base.name,
        "class": "noneuclidean" if "/noneuclidean/" in f"/{relative_path}" else "euclidean",
        "path": relative_path,
        "max_evaluations": max_evaluations,
        "scenario": scenario.name,
        "scenario_source": scenario.source,
        "description": scenario.description,
        "cities": base.n_cities,
        "cars": base.n_cars,
        "override_count": scenario.override_count,
        **witness,
        "run": run,
        "seed": seed,
        "initial_cost": initial_cost,
        "cost": cost,
        "best_cost": cost,
        "improvement": improvement,
        "exact_cost": exact_cost,
        "gap_to_exact_percent": _gap_percent(cost, exact_cost),
        "base_exact_cost": base_exact_cost,
        "delta_vs_base_exact": cost - base_exact_cost,
        "gap_vs_base_exact_percent": _gap_percent(cost, base_exact_cost),
        "states": states,
        "evaluations": evaluations,
        "elapsed_s": f"{elapsed_s:.6f}",
        "budget_exhausted": budget_exhausted,
        "over_budget": _over_budget(evaluations, max_evaluations),
        "work_units_kind": "dp_states" if algorithm == "exact_dp" else "solution_cost_calls",
        "parameter_signature": parameter_signature,
        "perturbation_operator_counts": perturbation_operator_counts,
        "evidence_label": evidence_label,
        "analysis_scope": analysis_scope,
        "status": "ok",
    }


def _summary_rows(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    grouped: dict[tuple[str, str], list[dict[str, object]]] = {}
    for row in rows:
        grouped.setdefault((str(row["algorithm"]), str(row["scenario"])), []).append(row)

    summary = []
    for (algorithm, scenario), group in sorted(grouped.items()):
        costs = [float(row["cost"]) for row in group]
        deltas = [float(row["delta_vs_base_exact"]) for row in group]
        base_gaps = [float(row["gap_vs_base_exact_percent"]) for row in group]
        exact_gaps = [float(row["gap_to_exact_percent"]) for row in group]
        times = [float(row["elapsed_s"]) for row in group if row["elapsed_s"] != ""]
        states = [int(row["states"]) for row in group if row["states"] != ""]
        evaluations = [int(row["evaluations"]) for row in group if row["evaluations"] != ""]
        summary.append(
            {
                "protocol_label": group[0]["protocol_label"],
                "analysis_scope": group[0]["analysis_scope"],
                "algorithm": algorithm,
                "scenario": scenario,
                "scenario_source": group[0]["scenario_source"],
                "instances": len({row["name"] for row in group}),
                "total_runs": len(group),
                "max_evaluations": group[0]["max_evaluations"],
                "override_count": group[0]["override_count"],
                "mean_override_return_hit_count": mean(
                    float(row["override_return_hit_count"]) for row in group
                ),
                "witness_rows": sum(1 for row in group if row["solution_tour"]),
                "best_cost": min(costs),
                "mean_cost": mean(costs),
                "median_cost": median(costs),
                "mean_gap_to_exact_percent": mean(exact_gaps),
                "exact_match_runs": sum(
                    1 for row in group
                    if abs(float(row["cost"]) - float(row["exact_cost"])) <= 1e-9
                ),
                "mean_delta_vs_base_exact": mean(deltas),
                "max_delta_vs_base_exact": max(deltas),
                "mean_gap_vs_base_exact_percent": mean(base_gaps),
                "budget_exhausted_runs": sum(
                    1 for row in group if str(row["budget_exhausted"]).lower() == "true"
                ),
                "over_budget_runs": sum(
                    1 for row in group if str(row["over_budget"]).lower() == "true"
                ),
                "mean_evaluations": "" if not evaluations else mean(evaluations),
                "total_states": "" if not states else sum(states),
                "mean_time_s": "" if not times else mean(times),
                "work_units_kind": group[0]["work_units_kind"],
                "perturbation_operator_counts": _aggregate_count_field(
                    group,
                    "perturbation_operator_counts",
                ),
                "evidence_label": group[0]["evidence_label"],
                "status": "ok",
            }
        )
    return summary


def _solution_fields(
    solution: Solution | None,
    scenario: TopologyReturnCostScenario,
) -> dict[str, object]:
    if solution is None:
        return {
            "override_return_hit_count": "",
            "override_return_hit_signature": "",
            "solution_tour": "",
            "solution_cars": "",
            "solution_segment_signature": "",
        }
    segments = rental_segments(solution)
    override_hits = [
        segment for segment in segments
        if _segment_key(segment) in scenario.overridden_returns
    ]
    return {
        "override_return_hit_count": len(override_hits),
        "override_return_hit_signature": _format_segments(override_hits),
        "solution_tour": "-".join(str(city) for city in solution.tour),
        "solution_cars": "-".join(str(car) for car in solution.cars),
        "solution_segment_signature": _format_segments(segments),
    }


def _segment_key(segment: RentalSegment) -> tuple[int, int, int]:
    return (segment.car, segment.pickup_city, segment.dropoff_city)


def _format_segments(segments: list[RentalSegment]) -> str:
    return ";".join(
        f"car{segment.car}:{segment.pickup_city}->{segment.dropoff_city}"
        for segment in segments
    )


def _gap_percent(value: float, reference: float) -> float:
    if reference == 0:
        return 0.0 if value == 0 else float("inf")
    return 100.0 * (value - reference) / reference


def _over_budget(evaluations: object, max_evaluations: object) -> object:
    if evaluations in ("", None) or max_evaluations in ("", None):
        return ""
    return float(evaluations) > float(max_evaluations)


def _format_counts(counts: tuple[tuple[str, int], ...]) -> str:
    return ">".join(f"{name}:{count}" for name, count in counts)


def _aggregate_count_field(group: list[dict[str, object]], field: str) -> str:
    totals: dict[str, int] = {}
    for row in group:
        value = str(row.get(field, ""))
        if not value:
            continue
        for item in value.split(">"):
            if not item:
                continue
            name, count_text = item.rsplit(":", 1)
            totals[name] = totals.get(name, 0) + int(count_text)
    return _format_counts(tuple(sorted(totals.items())))


def _resolve_path(path: str | Path) -> Path:
    resolved = Path(path)
    if resolved.is_absolute():
        return resolved
    return ROOT / resolved


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
