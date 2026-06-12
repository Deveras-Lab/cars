#!/usr/bin/env python3
"""Run exact-DP smoke checks for topology-dependent return-cost CaRS variants."""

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
    "cost",
    "best_cost",
    "exact_cost",
    "gap_to_exact_percent",
    "base_exact_cost",
    "delta_vs_base_exact",
    "gap_vs_base_exact_percent",
    "states",
    "elapsed_s",
    "work_units_kind",
    "parameter_signature",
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
    parser.add_argument(
        "--scenario-config",
        action="append",
        default=[],
        help="JSON file with topology return-cost scenarios.",
    )
    parser.add_argument("--protocol-label", default="topology_return_cost_smoke_v1")
    parser.add_argument("--analysis-scope", default="topology_return_cost_smoke")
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

    scenario_configs = args.scenario_config or [DEFAULT_SCENARIO_CONFIG]
    rows: list[dict[str, object]] = []
    for relative_path in args.instances:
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
        for variant, scenario in variants:
            result = (
                base_result
                if scenario.override_count == 0
                else solve_exact_dp_with_solution(variant, max_states=args.max_states)
            )
            rows.append(
                _row(
                    base,
                    relative_path,
                    scenario,
                    result=result,
                    base_exact_cost=base_result.cost,
                    max_states=args.max_states,
                    protocol_label=args.protocol_label,
                    analysis_scope=args.analysis_scope,
                )
            )

        print(
            f"{base.name}: solved {len(scenarios)} topology return-cost scenarios",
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


def _row(
    base,
    relative_path: str,
    scenario: TopologyReturnCostScenario,
    *,
    result: ExactSolutionResult,
    base_exact_cost: float,
    max_states: int,
    protocol_label: str,
    analysis_scope: str,
) -> dict[str, object]:
    witness = _solution_fields(result.solution, scenario)
    return {
        "protocol_label": protocol_label,
        "algorithm": "exact_dp",
        "config_label": scenario.name,
        "name": base.name,
        "class": "noneuclidean" if "/noneuclidean/" in f"/{relative_path}" else "euclidean",
        "path": relative_path,
        "max_evaluations": "",
        "scenario": scenario.name,
        "scenario_source": scenario.source,
        "description": scenario.description,
        "cities": base.n_cities,
        "cars": base.n_cars,
        "override_count": scenario.override_count,
        **witness,
        "run": "",
        "seed": "",
        "cost": result.cost,
        "best_cost": result.cost,
        "exact_cost": result.cost,
        "gap_to_exact_percent": 0.0,
        "base_exact_cost": base_exact_cost,
        "delta_vs_base_exact": result.cost - base_exact_cost,
        "gap_vs_base_exact_percent": _gap_percent(result.cost, base_exact_cost),
        "states": result.states,
        "elapsed_s": f"{result.elapsed_s:.6f}",
        "work_units_kind": "dp_states",
        "parameter_signature": f"max_states={max_states}",
        "evidence_label": "new_variant_exact_result",
        "analysis_scope": analysis_scope,
        "status": "ok",
    }


def _summary_rows(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    grouped: dict[str, list[dict[str, object]]] = {}
    for row in rows:
        grouped.setdefault(str(row["scenario"]), []).append(row)

    summary = []
    for scenario, group in sorted(grouped.items()):
        costs = [float(row["cost"]) for row in group]
        deltas = [float(row["delta_vs_base_exact"]) for row in group]
        base_gaps = [float(row["gap_vs_base_exact_percent"]) for row in group]
        exact_gaps = [float(row["gap_to_exact_percent"]) for row in group]
        times = [float(row["elapsed_s"]) for row in group if row["elapsed_s"] != ""]
        states = [int(row["states"]) for row in group if row["states"] != ""]
        summary.append(
            {
                "protocol_label": group[0]["protocol_label"],
                "analysis_scope": group[0]["analysis_scope"],
                "algorithm": "exact_dp",
                "scenario": scenario,
                "scenario_source": group[0]["scenario_source"],
                "instances": len({row["name"] for row in group}),
                "total_runs": len(group),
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
                "total_states": "" if not states else sum(states),
                "mean_time_s": "" if not times else mean(times),
                "work_units_kind": group[0]["work_units_kind"],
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
