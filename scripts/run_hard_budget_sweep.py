#!/usr/bin/env python3
"""Run a hard solution_cost-call budget sweep for CaRS heuristics."""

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

from graph_optimization.cars import PAPER_ODD_RETURNS, SEMANTIC_PROFILES  # noqa: E402
from graph_optimization.grasp_vnd import (  # noqa: E402
    CONSTRUCTION_PROFILES,
    DEFAULT_CONSTRUCTION_PROFILE,
    GRASPVNDConfig,
    run_grasp_vnd,
)
from graph_optimization.ils import (  # noqa: E402
    ILSConfig,
    ils_acceptance_for_mode,
    ils_neighborhoods_for_profile,
    ils_perturbation_profile_for_mode,
    ils_randomizes_neighborhood_order_for_profile,
    run_ils,
)
from graph_optimization.memetic import MemeticConfig, run_memetic  # noqa: E402
from graph_optimization.parser import read_car_file  # noqa: E402


@dataclass(frozen=True)
class GraspConfigSpec:
    label: str
    iterations: int
    rcl_size: int
    local_search_passes: int
    construction_profile: str = DEFAULT_CONSTRUCTION_PROFILE
    randomize_vnd_order: bool = False
    adaptive_vnd_order: bool = False
    scored_vnd_order: bool = False
    vnd_score_decay: float = 0.75


@dataclass(frozen=True)
class MemeticConfigSpec:
    label: str
    population_size: int
    iterations: int
    local_passes: int


@dataclass(frozen=True)
class ILSConfigSpec:
    label: str
    iterations: int
    perturbation_strength: int
    local_search_passes: int
    initialization: str = "random"
    rcl_size: int = 2
    neighborhood_profile: str = "default"
    acceptance: str = "improvement"
    acceptance_threshold_percent: float = 0.0
    acceptance_decay: float = 0.95
    perturbation_profile: str = "default"
    adaptive_alns_reward: float = 1.0
    adaptive_alns_decay: float = 0.9
    adaptive_alns_min_weight: float = 0.1
    adaptive_alns_max_weight: float = 5.0
    adaptive_alns_reward_mode: str = "best_update"
    adaptive_alns_no_improvement_reward: float = 0.0
    adaptive_alns_penalty: float = 0.0
    adaptive_alns_penalty_threshold_percent: float = 0.0


@dataclass(frozen=True)
class RunMetadata:
    protocol_label: str
    evidence_label: str
    analysis_scope: str
    budget_note: str
    semantic_profile: str
    returnable_rule: str
    exact_semantic_profile: str


DEFAULT_BUDGETS = (300, 600, 1200)
DEFAULT_GRASP_CONFIGS = ("grasp_rcl2_lsp1:100:2:1",)
DEFAULT_MEMETIC_CONFIGS = (
    "memetic_p20_lp1:20:100:1",
    "memetic_p50_lp1:50:100:1",
)
ANALYSIS_SCOPE = "hard_budget_sweep"
EVIDENCE_LABEL = "diagnostic_evidence"
BUDGET_NOTE = "hard_solution_cost_call_budget_sweep"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument(
        "--run-offset",
        type=int,
        default=0,
        help="Starting run index. Runs cover [run_offset, run_offset+runs). "
        "Seeds use the run value, so disjoint offset windows parallelize "
        "identically to a single sequential run.",
    )
    parser.add_argument("--budget", action="append", type=int, default=[])
    parser.add_argument("--seed-base", type=int, default=20260612)
    parser.add_argument("--max-cities", type=int, default=14)
    parser.add_argument(
        "--instance-class",
        choices=("noneuclidean", "euclidean", "synthetic_euclidean"),
        default="noneuclidean",
        help="Instance class to infer from --exact-source when --instances is omitted.",
    )
    parser.add_argument("--grasp-config", action="append", default=[])
    parser.add_argument("--ils-config", action="append", default=[])
    parser.add_argument("--memetic-config", action="append", default=[])
    parser.add_argument("--protocol-label", default="hard_budget_sweep")
    parser.add_argument("--evidence-label", default=EVIDENCE_LABEL)
    parser.add_argument("--analysis-scope", default=ANALYSIS_SCOPE)
    parser.add_argument("--budget-note", default=BUDGET_NOTE)
    parser.add_argument(
        "--semantic-profile",
        choices=sorted(SEMANTIC_PROFILES),
        default=PAPER_ODD_RETURNS,
        help="Semantic profile written to all output rows.",
    )
    parser.add_argument(
        "--returnable-rule",
        choices=("paper_odd", "source_odd", "all"),
        default="paper_odd",
        help="Return-set rule used when parsing .car instances.",
    )
    parser.add_argument(
        "--exact-source",
        default="experiments/runs/rust_exact_noneuclidean_upto14.csv",
        help="Exact-reference CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--exact-semantic-profile",
        default=PAPER_ODD_RETURNS,
        help="Semantic profile of --exact-source; mismatches leave exact gaps blank.",
    )
    parser.add_argument(
        "--output",
        default="experiments/runs/hard_budget_sweep_runs.csv",
        help="Raw run CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--instance-output",
        default="experiments/runs/hard_budget_sweep_by_instance.csv",
        help="Per-budget, per-instance, per-config CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--summary-output",
        default="experiments/runs/hard_budget_sweep_summary.csv",
        help="Per-budget, per-config summary CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--instances",
        nargs="*",
        help="Optional instance paths relative to the repository root.",
    )
    args = parser.parse_args()

    if args.runs < 1:
        raise ValueError("hard-budget sweep requires --runs >= 1")
    metadata = RunMetadata(
        args.protocol_label,
        args.evidence_label,
        args.analysis_scope,
        args.budget_note,
        args.semantic_profile,
        args.returnable_rule,
        args.exact_semantic_profile,
    )
    budgets = tuple(args.budget) if args.budget else DEFAULT_BUDGETS
    for budget in budgets:
        if budget < 1:
            raise ValueError("hard-budget sweep requires all --budget values to be >= 1")

    grasp_specs = [
        _parse_grasp_config(text)
        for text in (args.grasp_config if args.grasp_config else DEFAULT_GRASP_CONFIGS)
    ]
    memetic_specs = [
        _parse_memetic_config(text)
        for text in (args.memetic_config if args.memetic_config else DEFAULT_MEMETIC_CONFIGS)
    ]
    ils_specs = [_parse_ils_config(text) for text in args.ils_config]
    _validate_unique_labels([spec.label for spec in grasp_specs + ils_specs + memetic_specs])

    instance_paths = args.instances or _exact_instance_paths(
        ROOT,
        exact_source=args.exact_source,
        max_cities=args.max_cities,
        instance_class=args.instance_class,
    )
    exact_costs = (
        _read_exact_costs(ROOT / args.exact_source, semantic_profile=args.semantic_profile)
        if args.exact_semantic_profile == args.semantic_profile
        else {}
    )

    rows: list[dict[str, Any]] = []
    for budget_index, budget in enumerate(budgets):
        for instance_index, relative_path in enumerate(instance_paths):
            instance = read_car_file(ROOT / relative_path, returnable_rule=args.returnable_rule).instance
            exact_cost = exact_costs.get(instance.name)
            for spec in grasp_specs:
                algorithm_config = GRASPVNDConfig(
                    iterations=spec.iterations,
                    rcl_size=spec.rcl_size,
                    construction_profile=spec.construction_profile,
                    local_search_passes=spec.local_search_passes,
                    randomize_vnd_order=spec.randomize_vnd_order,
                    adaptive_vnd_order=spec.adaptive_vnd_order,
                    scored_vnd_order=spec.scored_vnd_order,
                    vnd_score_decay=spec.vnd_score_decay,
                    max_evaluations=budget,
                )
                for run in range(args.run_offset, args.run_offset + args.runs):
                    seed = _seed(args.seed_base, budget_index, instance_index, run)
                    result = run_grasp_vnd(instance, seed=seed, config=algorithm_config)
                    rows.append(
                        _row(
                            instance,
                            relative_path,
                            run,
                            seed,
                            "grasp_vnd",
                            spec.label,
                            result.cost,
                            result.elapsed_s,
                            result.evaluations,
                            exact_cost,
                            budget,
                            (
                                f"max_evaluations={budget};iterations={spec.iterations};"
                                f"rcl_size={spec.rcl_size};local_search_passes={spec.local_search_passes};"
                                f"construction_profile={spec.construction_profile};"
                                f"randomize_vnd_order={spec.randomize_vnd_order};"
                                f"adaptive_vnd_order={spec.adaptive_vnd_order};"
                                f"scored_vnd_order={spec.scored_vnd_order};"
                                f"vnd_score_decay={algorithm_config.vnd_score_decay}"
                            ),
                            metadata=metadata,
                            best_elapsed_s=result.best_elapsed_s,
                            construction_evaluations=result.construction_evaluations,
                            local_search_evaluations=result.local_search_evaluations,
                            iterations_completed=result.iterations_completed,
                            budget_exhausted=result.budget_exhausted,
                            complete_evaluations=result.complete_evaluations,
                            fixed_route_dp_calls=result.fixed_route_dp_calls,
                            fixed_route_dp_states=result.fixed_route_dp_states,
                            fixed_route_dp_wall_s=result.fixed_route_dp_wall_s,
                            fixed_route_dp_cpu_s=result.fixed_route_dp_cpu_s,
                            fixed_route_dp_objective_evaluations=(
                                result.fixed_route_dp_objective_evaluations
                            ),
                            vnd_order_updates=result.vnd_order_updates,
                            final_vnd_neighborhoods=">".join(result.final_vnd_neighborhoods),
                            final_vnd_scores=_format_vnd_scores(result.final_vnd_scores),
                        )
                    )

            for spec in ils_specs:
                local_search_order_policy = _ils_local_search_order_policy(spec)
                algorithm_config = ILSConfig(
                    iterations=spec.iterations,
                    perturbation_strength=spec.perturbation_strength,
                    local_search_passes=spec.local_search_passes,
                    neighborhoods=ils_neighborhoods_for_profile(spec.neighborhood_profile),
                    initialization=spec.initialization,
                    rcl_size=spec.rcl_size,
                    acceptance=spec.acceptance,
                    acceptance_threshold_percent=spec.acceptance_threshold_percent,
                    acceptance_decay=spec.acceptance_decay,
                    perturbation_profile=spec.perturbation_profile,
                    adaptive_alns_reward=spec.adaptive_alns_reward,
                    adaptive_alns_decay=spec.adaptive_alns_decay,
                    adaptive_alns_min_weight=spec.adaptive_alns_min_weight,
                    adaptive_alns_max_weight=spec.adaptive_alns_max_weight,
                    adaptive_alns_reward_mode=spec.adaptive_alns_reward_mode,
                    adaptive_alns_no_improvement_reward=spec.adaptive_alns_no_improvement_reward,
                    adaptive_alns_penalty=spec.adaptive_alns_penalty,
                    adaptive_alns_penalty_threshold_percent=(
                        spec.adaptive_alns_penalty_threshold_percent
                    ),
                    randomize_neighborhood_order=(
                        local_search_order_policy == "rvnd_seeded_shuffle"
                    ),
                    max_evaluations=budget,
                )
                for run in range(args.run_offset, args.run_offset + args.runs):
                    seed = _seed(args.seed_base, budget_index, instance_index, run)
                    result = run_ils(instance, seed=seed, config=algorithm_config)
                    rows.append(
                        _row(
                            instance,
                            relative_path,
                            run,
                            seed,
                            _algorithm_family_for_ils_spec(spec),
                            spec.label,
                            result.cost,
                            result.elapsed_s,
                            result.evaluations,
                            exact_cost,
                            budget,
                            (
                                f"max_evaluations={budget};iterations={spec.iterations};"
                                f"perturbation_strength={spec.perturbation_strength};"
                                f"local_search_passes={spec.local_search_passes};"
                                f"initialization={spec.initialization};rcl_size={spec.rcl_size};"
                                f"neighborhood_profile={spec.neighborhood_profile};"
                                f"acceptance={spec.acceptance}"
                                f"{_ils_acceptance_parameter_signature(spec)}"
                                f";perturbation_profile={spec.perturbation_profile}"
                                f";local_search_order_policy={local_search_order_policy}"
                                f"{_ils_adaptive_alns_parameter_signature(spec)}"
                            ),
                            metadata=metadata,
                            local_search_order_policy=local_search_order_policy,
                            best_elapsed_s=result.best_elapsed_s,
                            construction_evaluations=result.construction_evaluations,
                            local_search_evaluations=result.evaluations - result.construction_evaluations,
                            iterations_completed=result.iterations_completed,
                            budget_exhausted=result.budget_exhausted,
                            complete_evaluations=result.complete_evaluations,
                            fixed_route_dp_calls=result.fixed_route_dp_calls,
                            fixed_route_dp_states=result.fixed_route_dp_states,
                            fixed_route_dp_wall_s=result.fixed_route_dp_wall_s,
                            fixed_route_dp_cpu_s=result.fixed_route_dp_cpu_s,
                            fixed_route_dp_objective_evaluations=(
                                result.fixed_route_dp_objective_evaluations
                            ),
                            accepted_moves=result.accepted_moves,
                            worsening_acceptances=result.worsening_acceptances,
                            best_updates=result.best_updates,
                            perturbation_operator_counts=_format_counts(result.perturbation_operator_counts),
                            perturbation_best_update_counts=_format_counts(
                                result.perturbation_best_update_counts
                            ),
                            adaptive_alns_penalty_counts=_format_counts(
                                result.adaptive_alns_penalty_counts
                            ),
                            adaptive_alns_final_weights=_format_float_counts(
                                result.adaptive_alns_final_weights
                            ),
                            adaptive_alns_reward_mode=spec.adaptive_alns_reward_mode
                            if spec.perturbation_profile == "alns_adaptive"
                            else "",
                        )
                    )

            for spec in memetic_specs:
                algorithm_config = MemeticConfig(
                    population_size=spec.population_size,
                    iterations=spec.iterations,
                    local_passes=spec.local_passes,
                    max_evaluations=budget,
                )
                for run in range(args.run_offset, args.run_offset + args.runs):
                    seed = _seed(args.seed_base, budget_index, instance_index, run)
                    result = run_memetic(instance, seed=seed, config=algorithm_config)
                    rows.append(
                        _row(
                            instance,
                            relative_path,
                            run,
                            seed,
                            "memetic",
                            spec.label,
                            result.cost,
                            result.elapsed_s,
                            result.evaluations,
                            exact_cost,
                            budget,
                            (
                                f"max_evaluations={budget};population={spec.population_size};"
                                f"iterations={spec.iterations};local_passes={spec.local_passes}"
                            ),
                            metadata=metadata,
                            iterations_completed=result.iterations_completed,
                            budget_exhausted=result.budget_exhausted,
                            complete_evaluations=result.evaluations,
                            fixed_route_dp_calls=0,
                            fixed_route_dp_states=0,
                            fixed_route_dp_wall_s=0.0,
                            fixed_route_dp_cpu_s=0.0,
                            fixed_route_dp_objective_evaluations=0,
                        )
                    )

    instance_rows = _instance_rows(rows, metadata)
    summary_rows = _summary_rows(rows, metadata)
    output = ROOT / args.output
    instance_output = ROOT / args.instance_output
    summary_output = ROOT / args.summary_output
    _write_csv(output, rows)
    _write_csv(instance_output, instance_rows)
    _write_csv(summary_output, summary_rows)
    print(f"instances: {len(instance_paths)}")
    print(f"budgets: {','.join(str(value) for value in budgets)}")
    print(f"configs: {len(grasp_specs) + len(ils_specs) + len(memetic_specs)}")
    print(f"runs per config per instance per budget: {args.runs}")
    print(f"wrote {len(rows)} rows to {_display_path(output)}")
    print(f"wrote {len(instance_rows)} instance rows to {_display_path(instance_output)}")
    print(f"wrote {len(summary_rows)} summary rows to {_display_path(summary_output)}")
    return 0


def _parse_grasp_config(text: str) -> GraspConfigSpec:
    parts = text.split(":")
    if len(parts) < 4 or len(parts) > 7:
        raise ValueError(
            "GRASP config format must be "
            "label:iterations:rcl_size:local_search_passes"
            "[:profile=<construction_profile>|construction_profile]"
            "[:randomize_vnd_order|adaptive|scored][:adaptive_vnd_order|vnd_score_decay]"
        )
    randomize_vnd_order = False
    adaptive_vnd_order = False
    scored_vnd_order = False
    vnd_score_decay = 0.75
    construction_profile, order_fields = _parse_grasp_trailing_fields(parts[4:])
    if order_fields:
        randomize_vnd_order, adaptive_vnd_order, scored_vnd_order, vnd_score_decay = (
            _parse_grasp_vnd_order_fields(order_fields)
        )
    if sum(1 for value in (randomize_vnd_order, adaptive_vnd_order, scored_vnd_order) if value) > 1:
        raise ValueError("GRASP config VND order modes are mutually exclusive")
    if not 0 <= vnd_score_decay <= 1:
        raise ValueError("GRASP config vnd_score_decay must be between 0 and 1")
    return GraspConfigSpec(
        parts[0],
        int(parts[1]),
        int(parts[2]),
        int(parts[3]),
        construction_profile,
        randomize_vnd_order,
        adaptive_vnd_order,
        scored_vnd_order,
        vnd_score_decay,
    )


def _parse_memetic_config(text: str) -> MemeticConfigSpec:
    parts = text.split(":")
    if len(parts) != 4:
        raise ValueError("memetic config format must be label:population:iterations:local_passes")
    return MemeticConfigSpec(parts[0], int(parts[1]), int(parts[2]), int(parts[3]))


def _parse_ils_config(text: str) -> ILSConfigSpec:
    parts = text.split(":")
    if len(parts) < 4 or len(parts) > 19:
        raise ValueError(
            "ILS config format must be "
            "label:iterations:perturbation_strength:local_search_passes"
            "[:initialization][:rcl_size][:neighborhood_profile][:acceptance]"
            "[:acceptance_threshold_percent|annealed_temperature_percent|perturbation_profile]"
            "[:annealed_decay|perturbation_profile][:perturbation_profile]"
            "[:adaptive_reward:adaptive_decay:adaptive_min_weight:adaptive_max_weight"
            "[:adaptive_reward_mode][:adaptive_no_improvement_reward]"
            "[:adaptive_penalty][:adaptive_penalty_threshold_percent]]"
        )
    initialization = "random"
    rcl_size = 2
    neighborhood_profile = "default"
    acceptance = "improvement"
    acceptance_threshold_percent = 0.0
    acceptance_decay = 0.95
    perturbation_profile = "default"
    adaptive_alns_reward = 1.0
    adaptive_alns_decay = 0.9
    adaptive_alns_min_weight = 0.1
    adaptive_alns_max_weight = 5.0
    adaptive_alns_reward_mode = "best_update"
    adaptive_alns_no_improvement_reward = 0.0
    adaptive_alns_penalty = 0.0
    adaptive_alns_penalty_threshold_percent = 0.0
    if len(parts) >= 5:
        initialization = _parse_ils_initialization(parts[4])
    if len(parts) >= 6:
        rcl_size = int(parts[5])
    if len(parts) >= 7:
        neighborhood_profile = _parse_ils_neighborhood_profile(parts[6])
    if len(parts) >= 8:
        acceptance = ils_acceptance_for_mode(parts[7])

    trailing = parts[8:]
    if acceptance == "threshold":
        if not trailing:
            raise ValueError("ILS threshold acceptance requires acceptance_threshold_percent")
        acceptance_threshold_percent = float(trailing[0])
        trailing = trailing[1:]
    elif acceptance == "annealed":
        if len(trailing) < 2:
            raise ValueError(
                "ILS annealed acceptance requires initial_temperature_percent and acceptance_decay"
            )
        acceptance_threshold_percent = float(trailing[0])
        acceptance_decay = float(trailing[1])
        trailing = trailing[2:]
    elif trailing:
        if _looks_like_float(trailing[0]):
            raise ValueError(
                "ILS acceptance numeric parameters are only valid for threshold or annealed acceptance"
            )

    if trailing:
        perturbation_profile = ils_perturbation_profile_for_mode(trailing[0])
        trailing = trailing[1:]
    if trailing:
        if perturbation_profile != "alns_adaptive":
            raise ValueError("ILS adaptive ALNS parameters are only valid for alns_adaptive")
        (
            adaptive_alns_reward,
            adaptive_alns_decay,
            adaptive_alns_min_weight,
            adaptive_alns_max_weight,
            adaptive_alns_reward_mode,
            adaptive_alns_no_improvement_reward,
            adaptive_alns_penalty,
            adaptive_alns_penalty_threshold_percent,
        ) = _parse_adaptive_alns_fields(trailing)

    if acceptance_threshold_percent < 0:
        raise ValueError("ILS acceptance_threshold_percent must be >= 0")
    if not 0 <= acceptance_decay <= 1:
        raise ValueError("ILS acceptance_decay must be between 0 and 1")
    if rcl_size < 1:
        raise ValueError("ILS config rcl_size must be >= 1")
    _validate_adaptive_alns_config_fields(
        adaptive_alns_reward,
        adaptive_alns_decay,
        adaptive_alns_min_weight,
        adaptive_alns_max_weight,
        adaptive_alns_reward_mode,
        adaptive_alns_no_improvement_reward,
        adaptive_alns_penalty,
        adaptive_alns_penalty_threshold_percent,
    )
    return ILSConfigSpec(
        parts[0],
        int(parts[1]),
        int(parts[2]),
        int(parts[3]),
        initialization,
        rcl_size,
        neighborhood_profile,
        acceptance,
        acceptance_threshold_percent,
        acceptance_decay,
        perturbation_profile,
        adaptive_alns_reward,
        adaptive_alns_decay,
        adaptive_alns_min_weight,
        adaptive_alns_max_weight,
        adaptive_alns_reward_mode,
        adaptive_alns_no_improvement_reward,
        adaptive_alns_penalty,
        adaptive_alns_penalty_threshold_percent,
    )


def _ils_acceptance_parameter_signature(spec: ILSConfigSpec) -> str:
    if spec.acceptance == "threshold":
        return f";acceptance_threshold_percent={spec.acceptance_threshold_percent}"
    if spec.acceptance == "annealed":
        return (
            f";acceptance_initial_temperature_percent={spec.acceptance_threshold_percent}"
            f";acceptance_decay={spec.acceptance_decay}"
        )
    return ""


def _ils_adaptive_alns_parameter_signature(spec: ILSConfigSpec) -> str:
    if spec.perturbation_profile != "alns_adaptive":
        return ""
    return (
        f";adaptive_alns_reward={spec.adaptive_alns_reward}"
        f";adaptive_alns_decay={spec.adaptive_alns_decay}"
        f";adaptive_alns_min_weight={spec.adaptive_alns_min_weight}"
        f";adaptive_alns_max_weight={spec.adaptive_alns_max_weight}"
        f";adaptive_alns_reward_mode={spec.adaptive_alns_reward_mode}"
        f";adaptive_alns_no_improvement_reward={spec.adaptive_alns_no_improvement_reward}"
        f";adaptive_alns_penalty={spec.adaptive_alns_penalty}"
        f";adaptive_alns_penalty_threshold_percent={spec.adaptive_alns_penalty_threshold_percent}"
    )


def _parse_adaptive_alns_fields(
    fields: list[str],
) -> tuple[float, float, float, float, str, float, float, float]:
    if len(fields) not in (4, 5, 6, 7, 8):
        raise ValueError(
            "ILS adaptive ALNS parameters require reward, decay, min_weight, max_weight, "
            "and optional reward_mode, no_improvement_reward, penalty, and penalty_threshold_percent"
        )
    reward, decay, min_weight, max_weight = (float(value) for value in fields[:4])
    reward_mode = _parse_adaptive_alns_reward_mode(fields[4]) if len(fields) >= 5 else "best_update"
    no_improvement_reward = float(fields[5]) if len(fields) >= 6 else 0.0
    penalty = float(fields[6]) if len(fields) >= 7 else 0.0
    penalty_threshold_percent = float(fields[7]) if len(fields) == 8 else 0.0
    return (
        reward,
        decay,
        min_weight,
        max_weight,
        reward_mode,
        no_improvement_reward,
        penalty,
        penalty_threshold_percent,
    )


def _parse_adaptive_alns_reward_mode(text: str) -> str:
    normalized = text.strip().lower()
    if normalized in {"best_update", "best-update", "binary", "constant"}:
        return "best_update"
    if normalized in {
        "relative_improvement",
        "relative-improvement",
        "improvement_magnitude",
        "improvement-magnitude",
        "magnitude",
    }:
        return "relative_improvement"
    raise ValueError("ILS adaptive_alns_reward_mode must be best_update or relative_improvement")


def _validate_adaptive_alns_config_fields(
    reward: float,
    decay: float,
    min_weight: float,
    max_weight: float,
    reward_mode: str,
    no_improvement_reward: float,
    penalty: float,
    penalty_threshold_percent: float,
) -> None:
    if reward < 0:
        raise ValueError("ILS adaptive_alns_reward must be >= 0")
    if no_improvement_reward < 0:
        raise ValueError("ILS adaptive_alns_no_improvement_reward must be >= 0")
    if penalty < 0:
        raise ValueError("ILS adaptive_alns_penalty must be >= 0")
    if penalty_threshold_percent < 0:
        raise ValueError("ILS adaptive_alns_penalty_threshold_percent must be >= 0")
    if not 0 <= decay <= 1:
        raise ValueError("ILS adaptive_alns_decay must be between 0 and 1")
    if min_weight <= 0:
        raise ValueError("ILS adaptive_alns_min_weight must be > 0")
    if max_weight < min_weight:
        raise ValueError("ILS adaptive_alns_max_weight must be >= adaptive_alns_min_weight")
    _parse_adaptive_alns_reward_mode(reward_mode)


def _looks_like_float(text: str) -> bool:
    try:
        float(text)
    except ValueError:
        return False
    return True


def _parse_ils_initialization(text: str) -> str:
    normalized = text.strip().lower()
    if normalized in {"random", "rand"}:
        return "random"
    if normalized in {"greedy", "grasp", "greedy_randomized", "grasp_fixed_route"}:
        return "greedy"
    raise ValueError("ILS initialization must be random or greedy")


def _parse_ils_neighborhood_profile(text: str) -> str:
    normalized = text.strip().lower()
    if normalized in {"default", "basic", "local", "ls"}:
        return "default"
    if normalized in {"route_dp", "fixed_route", "fixed_route_reopt", "with_reopt"}:
        return "route_dp"
    if normalized in {
        "gvns_route_segment_order",
        "gvns-route-segment-order",
        "route_segment_order",
        "route-segment-order",
        "mh_gvns_route_segment_order",
    }:
        return "gvns_route_segment_order"
    if normalized in {
        "phase6_route_segment_dp",
        "phase6-route-segment-dp",
        "rvnd_route_segment_dp",
        "rvnd-route-segment-dp",
        "gvns_route_segment_dp",
        "gvns-route-segment-dp",
    }:
        return "phase6_route_segment_dp"
    if normalized in {
        "phase7_rvnd_vns_ils_2018",
        "phase7-rvnd-vns-ils-2018",
        "rvnd_vns_ils_2018",
        "rvnd-vns-ils-2018",
        "rvnd_vns_ils",
        "rvnd-vns-ils",
    }:
        return "phase7_rvnd_vns_ils_2018"
    if normalized in {
        "phase7_rvnd_vns_ils_2018_source_mapped",
        "phase7-rvnd-vns-ils-2018-source-mapped",
        "rvnd_vns_ils_2018_source_mapped",
        "rvnd-vns-ils-2018-source-mapped",
        "cars2018_rvnd_vns_ils",
        "cars2018-rvnd-vns-ils",
    }:
        return "phase7_rvnd_vns_ils_2018_source_mapped"
    raise ValueError(
        "ILS neighborhood profile must be default, route_dp, "
        "gvns_route_segment_order, phase6_route_segment_dp, "
        "phase7_rvnd_vns_ils_2018, or "
        "phase7_rvnd_vns_ils_2018_source_mapped"
    )


def _algorithm_family_for_ils_spec(spec: ILSConfigSpec) -> str:
    if spec.neighborhood_profile in {
        "phase7_rvnd_vns_ils_2018",
        "phase7_rvnd_vns_ils_2018_source_mapped",
    }:
        return "rvnd_vns_ils"
    if spec.perturbation_profile == "alns_segment_rebuild_dp":
        return "alns_lns"
    return "ils"


def _ils_local_search_order_policy(spec: ILSConfigSpec) -> str:
    if ils_randomizes_neighborhood_order_for_profile(spec.neighborhood_profile):
        return "rvnd_seeded_shuffle"
    return "fixed_vnd_order"


def _parse_bool(text: str) -> bool:
    normalized = text.strip().lower()
    if normalized in {"1", "true", "yes", "y"}:
        return True
    if normalized in {"0", "false", "no", "n"}:
        return False
    raise ValueError(f"invalid boolean value: {text}")


def _parse_grasp_trailing_fields(fields: list[str]) -> tuple[str, list[str]]:
    construction_profile = DEFAULT_CONSTRUCTION_PROFILE
    profile_set = False
    order_fields: list[str] = []
    profile_aliases = {
        "default",
        "edge_only",
        "edge-only",
        "pickup-lookahead",
        "segment-boundary",
        "car-aware",
    }
    for field in fields:
        normalized = field.strip().lower()
        if normalized.startswith(("profile=", "construction_profile=")):
            _key, value = normalized.split("=", 1)
            if profile_set:
                raise ValueError("GRASP config construction profile specified more than once")
            construction_profile = _parse_grasp_construction_profile(value)
            profile_set = True
        elif normalized in CONSTRUCTION_PROFILES or normalized in profile_aliases:
            if profile_set:
                raise ValueError("GRASP config construction profile specified more than once")
            construction_profile = _parse_grasp_construction_profile(normalized)
            profile_set = True
        else:
            order_fields.append(field)
    if len(order_fields) > 2:
        raise ValueError("GRASP config accepts at most two VND order fields")
    return construction_profile, order_fields


def _parse_grasp_construction_profile(text: str) -> str:
    normalized = text.strip().lower()
    aliases = {
        "default": DEFAULT_CONSTRUCTION_PROFILE,
        "edge_only": DEFAULT_CONSTRUCTION_PROFILE,
        "edge-only": DEFAULT_CONSTRUCTION_PROFILE,
        "pickup-lookahead": "pickup_lookahead",
        "segment-boundary": "segment_boundary",
        "car-aware": "car_aware",
    }
    normalized = aliases.get(normalized, normalized)
    if normalized not in CONSTRUCTION_PROFILES:
        raise ValueError(
            "GRASP construction profile must be one of "
            + ", ".join(CONSTRUCTION_PROFILES)
        )
    return normalized


def _parse_grasp_vnd_order_fields(fields: list[str]) -> tuple[bool, bool, bool, float]:
    first = fields[0].strip().lower()
    vnd_score_decay = 0.75
    if first in {"adaptive", "adapt", "adaptive_vnd", "move_to_front"}:
        randomize_vnd_order = False
        adaptive_vnd_order = True
        scored_vnd_order = False
    elif first in {"scored", "score", "score_decay", "decay"}:
        randomize_vnd_order = False
        adaptive_vnd_order = False
        scored_vnd_order = True
    else:
        randomize_vnd_order = _parse_bool(fields[0])
        adaptive_vnd_order = False
        scored_vnd_order = False
    if len(fields) == 2:
        if scored_vnd_order:
            vnd_score_decay = float(fields[1])
        else:
            adaptive_vnd_order = _parse_bool(fields[1])
    return randomize_vnd_order, adaptive_vnd_order, scored_vnd_order, vnd_score_decay


def _format_vnd_scores(scores: tuple[tuple[str, float], ...]) -> str:
    return ">".join(f"{neighborhood}:{score:.6f}" for neighborhood, score in scores)


def _format_counts(counts: tuple[tuple[str, int], ...]) -> str:
    return ">".join(f"{name}:{count}" for name, count in counts)


def _format_float_counts(counts: tuple[tuple[str, float], ...]) -> str:
    return ">".join(f"{name}:{value:.6f}" for name, value in counts)


def _validate_unique_labels(labels: list[str]) -> None:
    if len(set(labels)) != len(labels):
        raise ValueError("algorithm config labels must be unique")


def _exact_instance_paths(
    root: Path,
    *,
    exact_source: str,
    max_cities: int,
    instance_class: str,
) -> list[str]:
    paths: list[str] = []
    with (root / exact_source).open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row.get("class") != instance_class:
                continue
            n_cities = int(row.get("cities") or row.get("n_cities") or "0")
            if n_cities > max_cities:
                continue
            relative_path = row.get("path") or f"data/instances/{instance_class}/{row['name']}.car"
            if not (root / relative_path).exists():
                raise FileNotFoundError(relative_path)
            paths.append(relative_path)
    return paths


def _seed(seed_base: int, budget_index: int, instance_index: int, run: int) -> int:
    return seed_base + budget_index * 100_000 + instance_index * 1_000 + run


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
    budget: int,
    parameter_signature: str,
    *,
    metadata: RunMetadata,
    best_elapsed_s: float | str = "",
    construction_evaluations: int | str = "",
    local_search_evaluations: int | str = "",
    iterations_completed: int,
    budget_exhausted: bool,
    complete_evaluations: int | str = "",
    fixed_route_dp_calls: int | str = "",
    fixed_route_dp_states: int | str = "",
    fixed_route_dp_wall_s: float | str = "",
    fixed_route_dp_cpu_s: float | str = "",
    fixed_route_dp_objective_evaluations: int | str = "",
    vnd_order_updates: int | str = "",
    final_vnd_neighborhoods: str = "",
    final_vnd_scores: str = "",
    accepted_moves: int | str = "",
    worsening_acceptances: int | str = "",
    best_updates: int | str = "",
    perturbation_operator_counts: str = "",
    perturbation_best_update_counts: str = "",
    adaptive_alns_penalty_counts: str = "",
    adaptive_alns_final_weights: str = "",
    adaptive_alns_reward_mode: str = "",
    local_search_order_policy: str = "",
) -> dict[str, Any]:
    gap = "" if exact_cost is None else _gap(cost, exact_cost)
    return {
        "protocol_label": metadata.protocol_label,
        "algorithm": algorithm,
        "config_label": config_label,
        "semantic_profile": metadata.semantic_profile,
        "returnable_rule": metadata.returnable_rule,
        "name": instance.name,
        "class": _instance_class_label(instance.name),
        "path": relative_path,
        "cities": instance.n_cities,
        "cars": instance.n_cars,
        "run": run,
        "seed": seed,
        "best_cost": cost,
        "exact_cost": "" if exact_cost is None else exact_cost,
        "gap_to_exact_percent": "" if gap == "" else f"{gap:.6f}",
        "exact_semantic_profile": metadata.exact_semantic_profile,
        "max_evaluations": budget,
        "evaluations": evaluations,
        "complete_evaluations": complete_evaluations,
        "fixed_route_dp_calls": fixed_route_dp_calls,
        "fixed_route_dp_states": fixed_route_dp_states,
        "fixed_route_dp_wall_s": (
            "" if fixed_route_dp_wall_s == "" else f"{float(fixed_route_dp_wall_s):.6f}"
        ),
        "fixed_route_dp_cpu_s": (
            "" if fixed_route_dp_cpu_s == "" else f"{float(fixed_route_dp_cpu_s):.6f}"
        ),
        "fixed_route_dp_objective_evaluations": fixed_route_dp_objective_evaluations,
        "over_budget": evaluations > budget,
        "construction_evaluations": construction_evaluations,
        "local_search_evaluations": local_search_evaluations,
        "iterations_completed": iterations_completed,
        "vnd_order_updates": vnd_order_updates,
        "final_vnd_neighborhoods": final_vnd_neighborhoods,
        "final_vnd_scores": final_vnd_scores,
        "accepted_moves": accepted_moves,
        "worsening_acceptances": worsening_acceptances,
        "best_updates": best_updates,
        "perturbation_operator_counts": perturbation_operator_counts,
        "perturbation_best_update_counts": perturbation_best_update_counts,
        "adaptive_alns_penalty_counts": adaptive_alns_penalty_counts,
        "adaptive_alns_final_weights": adaptive_alns_final_weights,
        "adaptive_alns_reward_mode": adaptive_alns_reward_mode,
        "local_search_order_policy": local_search_order_policy,
        "budget_exhausted": budget_exhausted,
        "best_elapsed_s": "" if best_elapsed_s == "" else f"{float(best_elapsed_s):.6f}",
        "work_units_kind": "solution_cost_calls",
        "elapsed_s": f"{elapsed_s:.6f}",
        "parameter_signature": parameter_signature,
        "budget_note": metadata.budget_note,
        "evidence_label": metadata.evidence_label,
        "analysis_scope": metadata.analysis_scope,
        "status": "ok",
    }


def _instance_rows(rows: list[dict[str, Any]], metadata: RunMetadata) -> list[dict[str, Any]]:
    grouped: dict[tuple[int, str, str, str, str, str], list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(
            (
                int(row["max_evaluations"]),
                row["algorithm"],
                row["config_label"],
                row["semantic_profile"],
                row["returnable_rule"],
                row["name"],
            ),
            [],
        ).append(row)

    per_instance: list[dict[str, Any]] = []
    for (budget, algorithm, config_label, semantic_profile, returnable_rule, name), group in sorted(grouped.items()):
        first = group[0]
        costs = [float(row["best_cost"]) for row in group]
        gaps = _present_gaps(group)
        exact_cost = _float_or_none(first["exact_cost"])
        best_cost = min(costs)
        best_gap = "" if exact_cost is None else _gap(best_cost, exact_cost)
        evaluations = [float(row["evaluations"]) for row in group]
        complete_evaluations = [_numeric(row, "complete_evaluations") for row in group]
        fixed_route_dp_calls = [_numeric(row, "fixed_route_dp_calls") for row in group]
        fixed_route_dp_states = [_numeric(row, "fixed_route_dp_states") for row in group]
        fixed_route_dp_wall_s = [_numeric(row, "fixed_route_dp_wall_s") for row in group]
        fixed_route_dp_cpu_s = [_numeric(row, "fixed_route_dp_cpu_s") for row in group]
        fixed_route_dp_objective_evaluations = [
            _numeric(row, "fixed_route_dp_objective_evaluations") for row in group
        ]
        per_instance.append(
            {
                "protocol_label": metadata.protocol_label,
                "max_evaluations": budget,
                "algorithm": algorithm,
                "config_label": config_label,
                "semantic_profile": semantic_profile,
                "returnable_rule": returnable_rule,
                "name": name,
                "class": first["class"],
                "path": first["path"],
                "cities": first["cities"],
                "cars": first["cars"],
                "runs": len(group),
                "exact_cost": "" if exact_cost is None else exact_cost,
                "exact_semantic_profile": first["exact_semantic_profile"],
                "best_cost": best_cost,
                "mean_cost": mean(costs),
                "median_cost": median(costs),
                "best_gap_to_exact_percent": "" if best_gap == "" else best_gap,
                "mean_gap_to_exact_percent": "" if not gaps else mean(gaps),
                "median_gap_to_exact_percent": "" if not gaps else median(gaps),
                "exact_match_runs": _exact_match_runs(group),
                "mean_evaluations": mean(evaluations),
                "mean_complete_evaluations": mean(complete_evaluations),
                "mean_fixed_route_dp_calls": mean(fixed_route_dp_calls),
                "mean_fixed_route_dp_states": mean(fixed_route_dp_states),
                "mean_fixed_route_dp_wall_s": mean(fixed_route_dp_wall_s),
                "mean_fixed_route_dp_cpu_s": mean(fixed_route_dp_cpu_s),
                "mean_fixed_route_dp_objective_evaluations": mean(
                    fixed_route_dp_objective_evaluations
                ),
                "max_observed_evaluations": max(evaluations),
                "over_budget_runs": _count_true(group, "over_budget"),
                "budget_exhausted_runs": _count_true(group, "budget_exhausted"),
                "mean_time_s": mean(float(row["elapsed_s"]) for row in group),
                "work_units_kind": "solution_cost_calls",
                "parameter_signature": first["parameter_signature"],
                "perturbation_operator_counts": _aggregate_count_field(group, "perturbation_operator_counts"),
                "perturbation_best_update_counts": _aggregate_count_field(
                    group,
                    "perturbation_best_update_counts",
                ),
                "adaptive_alns_penalty_counts": _aggregate_count_field(
                    group,
                    "adaptive_alns_penalty_counts",
                ),
                "adaptive_alns_final_weights": _aggregate_weight_field(group, "adaptive_alns_final_weights"),
                "adaptive_alns_reward_mode": first["adaptive_alns_reward_mode"],
                "local_search_order_policy": first["local_search_order_policy"],
                "evidence_label": metadata.evidence_label,
                "analysis_scope": metadata.analysis_scope,
                "budget_note": metadata.budget_note,
            }
        )

    _add_instance_ranks(per_instance)
    return per_instance


def _add_instance_ranks(rows: list[dict[str, Any]]) -> None:
    by_budget_instance: dict[tuple[int, str, str, str], list[dict[str, Any]]] = {}
    for row in rows:
        by_budget_instance.setdefault(
            (
                int(row["max_evaluations"]),
                row["semantic_profile"],
                row["returnable_rule"],
                row["name"],
            ),
            [],
        ).append(row)
    for group in by_budget_instance.values():
        best = min(float(row["best_cost"]) for row in group)
        sorted_costs = sorted({float(row["best_cost"]) for row in group})
        for row in group:
            cost = float(row["best_cost"])
            row["rank_by_best_cost"] = sorted_costs.index(cost) + 1
            row["relation_to_budget_instance_best"] = "best" if cost == best else "worse"


def _summary_rows(rows: list[dict[str, Any]], metadata: RunMetadata) -> list[dict[str, Any]]:
    grouped: dict[tuple[int, str, str, str, str], list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(
            (
                int(row["max_evaluations"]),
                row["algorithm"],
                row["config_label"],
                row["semantic_profile"],
                row["returnable_rule"],
            ),
            [],
        ).append(row)

    summaries = []
    for (budget, algorithm, config_label, semantic_profile, returnable_rule), group in sorted(grouped.items()):
        costs = [float(row["best_cost"]) for row in group]
        gaps = _present_gaps(group)
        times = [float(row["elapsed_s"]) for row in group]
        evaluations = [float(row["evaluations"]) for row in group]
        complete_evaluations = [_numeric(row, "complete_evaluations") for row in group]
        fixed_route_dp_calls = [_numeric(row, "fixed_route_dp_calls") for row in group]
        fixed_route_dp_states = [_numeric(row, "fixed_route_dp_states") for row in group]
        fixed_route_dp_wall_s = [_numeric(row, "fixed_route_dp_wall_s") for row in group]
        fixed_route_dp_cpu_s = [_numeric(row, "fixed_route_dp_cpu_s") for row in group]
        fixed_route_dp_objective_evaluations = [
            _numeric(row, "fixed_route_dp_objective_evaluations") for row in group
        ]
        summaries.append(
            {
                "protocol_label": metadata.protocol_label,
                "max_evaluations": budget,
                "algorithm": algorithm,
                "config_label": config_label,
                "semantic_profile": semantic_profile,
                "returnable_rule": returnable_rule,
                "instances": len({row["name"] for row in group}),
                "runs_per_instance": _runs_per_instance(group),
                "total_runs": len(group),
                "exact_best_instances": _exact_best_instances(group),
                "exact_semantic_profile": group[0]["exact_semantic_profile"],
                "run_level_exact_matches": _exact_match_runs(group),
                "budget_exhausted_runs": _count_true(group, "budget_exhausted"),
                "over_budget_runs": _count_true(group, "over_budget"),
                "mean_run_cost": mean(costs),
                "mean_run_gap_to_exact_percent": "" if not gaps else mean(gaps),
                "median_run_gap_to_exact_percent": "" if not gaps else median(gaps),
                "worst_run_gap_to_exact_percent": "" if not gaps else max(gaps),
                "mean_time_s": mean(times),
                "mean_evaluations": mean(evaluations),
                "mean_complete_evaluations": mean(complete_evaluations),
                "mean_fixed_route_dp_calls": mean(fixed_route_dp_calls),
                "mean_fixed_route_dp_states": mean(fixed_route_dp_states),
                "mean_fixed_route_dp_wall_s": mean(fixed_route_dp_wall_s),
                "mean_fixed_route_dp_cpu_s": mean(fixed_route_dp_cpu_s),
                "mean_fixed_route_dp_objective_evaluations": mean(
                    fixed_route_dp_objective_evaluations
                ),
                "median_evaluations": median(evaluations),
                "stdev_evaluations": stdev(evaluations) if len(evaluations) > 1 else 0.0,
                "max_observed_evaluations": max(evaluations),
                "work_units_kind": "solution_cost_calls",
                "parameter_signature": group[0]["parameter_signature"],
                "perturbation_operator_counts": _aggregate_count_field(group, "perturbation_operator_counts"),
                "perturbation_best_update_counts": _aggregate_count_field(
                    group,
                    "perturbation_best_update_counts",
                ),
                "adaptive_alns_penalty_counts": _aggregate_count_field(
                    group,
                    "adaptive_alns_penalty_counts",
                ),
                "adaptive_alns_final_weights": _aggregate_weight_field(group, "adaptive_alns_final_weights"),
                "adaptive_alns_reward_mode": group[0]["adaptive_alns_reward_mode"],
                "local_search_order_policy": group[0]["local_search_order_policy"],
                "evidence_label": metadata.evidence_label,
                "analysis_scope": metadata.analysis_scope,
                "budget_note": metadata.budget_note,
            }
        )
    return summaries


def _present_gaps(group: list[dict[str, Any]]) -> list[float]:
    gaps = [_float_or_none(row["gap_to_exact_percent"]) for row in group]
    return [gap for gap in gaps if gap is not None]


def _aggregate_count_field(group: list[dict[str, Any]], field: str) -> str:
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


def _aggregate_weight_field(group: list[dict[str, Any]], field: str) -> str:
    totals: dict[str, float] = {}
    counts: dict[str, int] = {}
    for row in group:
        value = str(row.get(field, ""))
        if not value:
            continue
        for item in value.split(">"):
            if not item:
                continue
            name, weight_text = item.rsplit(":", 1)
            totals[name] = totals.get(name, 0.0) + float(weight_text)
            counts[name] = counts.get(name, 0) + 1
    averages = tuple(
        sorted((name, totals[name] / counts[name]) for name in totals)
    )
    return _format_float_counts(averages)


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


def _count_true(group: list[dict[str, Any]], key: str) -> int:
    return sum(1 for row in group if row[key] is True)


def _numeric(row: dict[str, Any], key: str) -> float:
    value = row.get(key, "")
    if value == "" or value is None:
        return 0.0
    return float(value)


def _instance_class_label(name: str) -> str:
    if name.endswith("e_synth"):
        return "synthetic_euclidean"
    if name.endswith("n_synth"):
        return "synthetic_noneuclidean"
    if name.endswith("n"):
        return "noneuclidean"
    return "euclidean"


def _read_exact_costs(path: Path, *, semantic_profile: str) -> dict[str, float]:
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as handle:
        return {
            row["name"]: float(row["cost"])
            for row in csv.DictReader(handle)
            if row.get("status") == "ok"
            and (not row.get("semantic_profile") or row.get("semantic_profile") == semantic_profile)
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
