"""Iterated Local Search scaffold for CaRS research experiments."""

from __future__ import annotations

from dataclasses import dataclass
from math import exp
import random
from time import perf_counter

from .cars import CarsInstance, RentalSegment, Solution, rental_segments, validate_solution
from .fixed_route import optimize_cars_for_tour
from .local_search import (
    CARS2018_CAR_BLOCK_ORDER_SWAP,
    CARS2018_CAR_COUNT_SHIFT,
    CARS2018_CITY_ORDER_SWAP,
    DEFAULT_NEIGHBORHOODS,
    FIXED_ROUTE_REOPT,
    RELOCATE,
    SEGMENT_REASSIGN,
    SWAP,
    TWO_OPT,
    TWO_OPT_SEGMENT_REOPT,
    LocalSearchConfig,
    iter_neighbors,
    repair_solution,
    run_local_search,
)


ILS_ROUTE_DP_NEIGHBORHOODS = (FIXED_ROUTE_REOPT, SEGMENT_REASSIGN, SWAP, TWO_OPT, RELOCATE)
ILS_GVNS_ROUTE_SEGMENT_NEIGHBORHOODS = (SWAP, TWO_OPT, RELOCATE, FIXED_ROUTE_REOPT, SEGMENT_REASSIGN)
ILS_PHASE6_ROUTE_SEGMENT_DP_NEIGHBORHOODS = (
    SWAP,
    RELOCATE,
    TWO_OPT,
    SEGMENT_REASSIGN,
    TWO_OPT_SEGMENT_REOPT,
    FIXED_ROUTE_REOPT,
)
ILS_PHASE7_RVND_VNS_ILS_2018_NEIGHBORHOODS = ILS_PHASE6_ROUTE_SEGMENT_DP_NEIGHBORHOODS
ILS_PHASE7_RVND_VNS_ILS_2018_SOURCE_MAPPED_NEIGHBORHOODS = (
    CARS2018_CITY_ORDER_SWAP,
    CARS2018_CAR_COUNT_SHIFT,
    CARS2018_CAR_BLOCK_ORDER_SWAP,
)
CARS2018_VNS_PERTURBATION_PROFILE = "cars2018_vns"
ALNS_LIGHT_POLICIES = {
    "alns_route_block_best": ("route_block", "block_best"),
    "alns_route_block_regret": ("route_block", "regret"),
    "alns_expensive_edge_best": ("expensive_edge", "block_best"),
    "alns_expensive_edge_regret": ("expensive_edge", "regret"),
    "alns_segment_cost_best": ("segment_cost", "block_best"),
    "alns_segment_cost_regret": ("segment_cost", "regret"),
    "alns_return_cost_best": ("return_cost", "block_best"),
    "alns_return_cost_regret": ("return_cost", "regret"),
}
ALNS_LIGHT_OPERATOR_LABELS = {
    profile: f"{removal_policy}+{repair_policy}"
    for profile, (removal_policy, repair_policy) in ALNS_LIGHT_POLICIES.items()
}
ALNS_ADAPTIVE_PROFILE = "alns_adaptive"
ALNS_ADAPTIVE_INITIAL_WEIGHTS = {
    "route_block+block_best": 1.0,
    "route_block+regret": 0.75,
    "expensive_edge+block_best": 0.75,
    "expensive_edge+regret": 0.25,
}
ALNS_PROFILE_BY_OPERATOR_LABEL = {
    operator_label: profile
    for profile, operator_label in ALNS_LIGHT_OPERATOR_LABELS.items()
}
ALNS_SEGMENT_REBUILD_DP_PROFILE = "alns_segment_rebuild_dp"
ALNS_SEGMENT_REBUILD_DP_OPERATOR = "segment_rebuild+fixed_route_dp"
ALNS_ROUTE_RETURN_MIX_PROFILE = "alns_route_return_mix"
ALNS_ROUTE_RETURN_MIX_SEQUENCE = (
    "alns_return_cost_regret",
    "alns_route_block_regret",
)


@dataclass(frozen=True)
class ILSConfig:
    """Configuration for a conservative ILS smoke heuristic."""

    iterations: int = 25
    perturbation_strength: int = 2
    local_search_passes: int = 2
    neighborhoods: tuple[str, ...] = DEFAULT_NEIGHBORHOODS
    max_evaluations: int | None = None
    initialization: str = "random"
    rcl_size: int = 2
    acceptance: str = "improvement"
    acceptance_threshold_percent: float = 0.0
    acceptance_decay: float = 0.95
    perturbation_profile: str = "default"
    max_wall_time_s: float | None = None
    randomize_neighborhood_order: bool = False
    adaptive_alns_reward: float = 1.0
    adaptive_alns_decay: float = 0.9
    adaptive_alns_min_weight: float = 0.1
    adaptive_alns_max_weight: float = 5.0
    adaptive_alns_reward_mode: str = "best_update"
    adaptive_alns_no_improvement_reward: float = 0.0
    adaptive_alns_penalty: float = 0.0
    adaptive_alns_penalty_threshold_percent: float = 0.0


@dataclass(frozen=True)
class ILSResult:
    """Summary of one ILS run."""

    solution: Solution
    cost: float
    initial_cost: float
    elapsed_s: float
    best_elapsed_s: float
    seed: int
    iterations: int
    evaluations: int
    construction_evaluations: int
    local_improvements: int
    accepted_moves: int
    worsening_acceptances: int
    best_updates: int
    perturbation_operator_counts: tuple[tuple[str, int], ...]
    perturbation_best_update_counts: tuple[tuple[str, int], ...]
    adaptive_alns_penalty_counts: tuple[tuple[str, int], ...]
    adaptive_alns_final_weights: tuple[tuple[str, float], ...]
    iterations_completed: int
    budget_exhausted: bool = False
    complete_evaluations: int = 0
    fixed_route_dp_calls: int = 0
    fixed_route_dp_states: int = 0
    fixed_route_dp_wall_s: float = 0.0
    fixed_route_dp_cpu_s: float = 0.0
    fixed_route_dp_objective_evaluations: int = 0


@dataclass(frozen=True)
class ILSStartResult:
    """Initial solution and accounted construction work for ILS."""

    solution: Solution
    cost: float | None = None
    evaluations: int = 0
    budget_exhausted: bool = False
    fixed_route_dp_calls: int = 0
    fixed_route_dp_states: int = 0
    fixed_route_dp_wall_s: float = 0.0
    fixed_route_dp_cpu_s: float = 0.0
    fixed_route_dp_objective_evaluations: int = 0


@dataclass(frozen=True)
class ILSPerturbationResult:
    """Perturbed solution plus any objective work consumed by the perturbation."""

    solution: Solution
    cost: float | None = None
    evaluations: int = 0
    budget_exhausted: bool = False
    fixed_route_dp_calls: int = 0
    fixed_route_dp_states: int = 0
    fixed_route_dp_wall_s: float = 0.0
    fixed_route_dp_cpu_s: float = 0.0
    fixed_route_dp_objective_evaluations: int = 0


def ils_neighborhoods_for_profile(profile: str) -> tuple[str, ...]:
    """Return a named ILS local-search neighborhood profile."""

    normalized = profile.strip().lower()
    if normalized in {"default", "basic", "local", "ls"}:
        return DEFAULT_NEIGHBORHOODS
    if normalized in {"route_dp", "fixed_route", "fixed_route_reopt", "with_reopt"}:
        return ILS_ROUTE_DP_NEIGHBORHOODS
    if normalized in {
        "gvns_route_segment_order",
        "gvns-route-segment-order",
        "route_segment_order",
        "route-segment-order",
        "mh_gvns_route_segment_order",
    }:
        return ILS_GVNS_ROUTE_SEGMENT_NEIGHBORHOODS
    if normalized in {
        "phase6_route_segment_dp",
        "phase6-route-segment-dp",
        "rvnd_route_segment_dp",
        "rvnd-route-segment-dp",
        "gvns_route_segment_dp",
        "gvns-route-segment-dp",
    }:
        return ILS_PHASE6_ROUTE_SEGMENT_DP_NEIGHBORHOODS
    if normalized in {
        "phase7_rvnd_vns_ils_2018",
        "phase7-rvnd-vns-ils-2018",
        "rvnd_vns_ils_2018",
        "rvnd-vns-ils-2018",
        "rvnd_vns_ils",
        "rvnd-vns-ils",
    }:
        return ILS_PHASE7_RVND_VNS_ILS_2018_NEIGHBORHOODS
    if normalized in {
        "phase7_rvnd_vns_ils_2018_source_mapped",
        "phase7-rvnd-vns-ils-2018-source-mapped",
        "rvnd_vns_ils_2018_source_mapped",
        "rvnd-vns-ils-2018-source-mapped",
        "cars2018_rvnd_vns_ils",
        "cars2018-rvnd-vns-ils",
    }:
        return ILS_PHASE7_RVND_VNS_ILS_2018_SOURCE_MAPPED_NEIGHBORHOODS
    raise ValueError(
        "ILS neighborhood profile must be 'default', 'route_dp', "
        "'gvns_route_segment_order', 'phase6_route_segment_dp', "
        "'phase7_rvnd_vns_ils_2018', or "
        "'phase7_rvnd_vns_ils_2018_source_mapped'"
    )


def ils_randomizes_neighborhood_order_for_profile(profile: str) -> bool:
    """Return whether a named ILS profile uses RVND-style shuffled local-search order."""

    normalized = profile.strip().lower()
    return normalized in {
        "phase7_rvnd_vns_ils_2018",
        "phase7-rvnd-vns-ils-2018",
        "rvnd_vns_ils_2018",
        "rvnd-vns-ils-2018",
        "rvnd_vns_ils",
        "rvnd-vns-ils",
        "phase7_rvnd_vns_ils_2018_source_mapped",
        "phase7-rvnd-vns-ils-2018-source-mapped",
        "rvnd_vns_ils_2018_source_mapped",
        "rvnd-vns-ils-2018-source-mapped",
        "cars2018_rvnd_vns_ils",
        "cars2018-rvnd-vns-ils",
    }


def ils_acceptance_for_mode(mode: str) -> str:
    """Normalize an ILS acceptance mode."""

    normalized = mode.strip().lower()
    if normalized in {"improvement", "improve", "best", "strict"}:
        return "improvement"
    if normalized in {"non_worsening", "non-worsening", "equal", "sideways"}:
        return "non_worsening"
    if normalized in {"threshold", "threshold_acceptance", "threshold-acceptance", "bounded"}:
        return "threshold"
    if normalized in {
        "annealed",
        "annealing",
        "simulated_annealing",
        "simulated-annealing",
        "sa",
    }:
        return "annealed"
    if normalized in {"always", "all", "random_walk", "random-walk"}:
        return "always"
    raise ValueError(
        "ILS acceptance must be 'improvement', 'non_worsening', 'threshold', 'annealed', or 'always'"
    )


def ils_perturbation_profile_for_mode(profile: str) -> str:
    """Normalize an ILS perturbation profile."""

    normalized = profile.strip().lower()
    if normalized in {"default", "basic", "random", "mixed"}:
        return "default"
    if normalized in {"block_reinsert", "block-reinsert", "destroy_repair", "destroy-repair", "route_block"}:
        return "block_reinsert"
    if normalized in {
        "alns_light",
        "alns-light",
        "alns",
        "adaptive_destroy_repair",
        "adaptive-destroy-repair",
        "mixed_destroy_repair",
        "mixed-destroy-repair",
    }:
        return "alns_light"
    if normalized in {
        "alns_adaptive",
        "alns-adaptive",
        "adaptive_alns",
        "adaptive-alns",
        "weighted_alns",
        "weighted-alns",
    }:
        return ALNS_ADAPTIVE_PROFILE
    if normalized in {
        "alns_route_block_best",
        "alns-route-block-best",
        "alns_block_best",
        "alns-block-best",
        "route_block_best",
        "route-block-best",
    }:
        return "alns_route_block_best"
    if normalized in {
        "alns_route_block_regret",
        "alns-route-block-regret",
        "alns_block_regret",
        "alns-block-regret",
        "route_block_regret",
        "route-block-regret",
    }:
        return "alns_route_block_regret"
    if normalized in {
        "alns_expensive_edge_best",
        "alns-expensive-edge-best",
        "alns_expensive_best",
        "alns-expensive-best",
        "expensive_edge_best",
        "expensive-edge-best",
    }:
        return "alns_expensive_edge_best"
    if normalized in {
        "alns_expensive_edge_regret",
        "alns-expensive-edge-regret",
        "alns_expensive_regret",
        "alns-expensive-regret",
        "expensive_edge_regret",
        "expensive-edge-regret",
    }:
        return "alns_expensive_edge_regret"
    if normalized in {
        "alns_segment_cost_best",
        "alns-segment-cost-best",
        "alns_segment_best",
        "alns-segment-best",
        "segment_cost_best",
        "segment-cost-best",
    }:
        return "alns_segment_cost_best"
    if normalized in {
        "alns_segment_cost_regret",
        "alns-segment-cost-regret",
        "alns_segment_regret",
        "alns-segment-regret",
        "segment_cost_regret",
        "segment-cost-regret",
    }:
        return "alns_segment_cost_regret"
    if normalized in {
        "alns_return_cost_best",
        "alns-return-cost-best",
        "alns_return_best",
        "alns-return-best",
        "return_cost_best",
        "return-cost-best",
    }:
        return "alns_return_cost_best"
    if normalized in {
        "alns_return_cost_regret",
        "alns-return-cost-regret",
        "alns_return_regret",
        "alns-return-regret",
        "return_cost_regret",
        "return-cost-regret",
    }:
        return "alns_return_cost_regret"
    if normalized in {
        "alns_route_return_mix",
        "alns-route-return-mix",
        "route_return_mix",
        "route-return-mix",
        "return_route_mix",
        "return-route-mix",
        "mixed_route_return",
        "mixed-route-return",
    }:
        return ALNS_ROUTE_RETURN_MIX_PROFILE
    if normalized in {
        "alns_segment_rebuild_dp",
        "alns-segment-rebuild-dp",
        "segment_rebuild_dp",
        "segment-rebuild-dp",
        "expensive_segment_rebuild_dp",
        "expensive-segment-rebuild-dp",
    }:
        return ALNS_SEGMENT_REBUILD_DP_PROFILE
    if normalized in {
        "cars2018_vns",
        "cars2018-vns",
        "source_2018_vns",
        "source-2018-vns",
        "rvnd_vns_ils_2018_vns",
        "rvnd-vns-ils-2018-vns",
    }:
        return CARS2018_VNS_PERTURBATION_PROFILE
    raise ValueError(
        "ILS perturbation profile must be 'default', 'block_reinsert', 'alns_light', "
        "'alns_adaptive', a fixed ALNS profile, 'alns_route_return_mix', "
        "'alns_segment_rebuild_dp', or 'cars2018_vns'"
    )


def run_ils(
    instance: CarsInstance,
    *,
    seed: int,
    config: ILSConfig | None = None,
    initial: Solution | None = None,
) -> ILSResult:
    """Run a simple Iterated Local Search with configurable acceptance."""

    config = config or ILSConfig()
    if config.max_evaluations is not None and config.max_evaluations < 1:
        raise ValueError("ILS requires at least one objective evaluation")
    if config.max_wall_time_s is not None and config.max_wall_time_s < 0:
        raise ValueError("ILS max_wall_time_s must be non-negative")
    initialization = _normal_initialization(config.initialization)
    acceptance = ils_acceptance_for_mode(config.acceptance)
    perturbation_profile = ils_perturbation_profile_for_mode(config.perturbation_profile)
    if config.rcl_size < 1:
        raise ValueError("ILS rcl_size must be >= 1")
    if config.acceptance_threshold_percent < 0:
        raise ValueError("ILS acceptance_threshold_percent must be >= 0")
    if not 0 <= config.acceptance_decay <= 1:
        raise ValueError("ILS acceptance_decay must be between 0 and 1")
    if perturbation_profile == ALNS_ADAPTIVE_PROFILE:
        _validate_adaptive_alns_parameters(config)
    adaptive_alns_reward_mode = _adaptive_alns_reward_mode_for_config(
        config.adaptive_alns_reward_mode
    )
    rng = random.Random(seed)
    started = perf_counter()

    start_result = _initial_solution(
        instance,
        rng,
        config,
        initialization=initialization,
        initial=initial,
    )
    evaluations = start_result.evaluations
    construction_evaluations = start_result.evaluations
    complete_evaluations = 0
    fixed_route_dp_calls = start_result.fixed_route_dp_calls
    fixed_route_dp_states = start_result.fixed_route_dp_states
    fixed_route_dp_wall_s = start_result.fixed_route_dp_wall_s
    fixed_route_dp_cpu_s = start_result.fixed_route_dp_cpu_s
    fixed_route_dp_objective_evaluations = start_result.fixed_route_dp_objective_evaluations
    remaining = _remaining_budget(evaluations, config.max_evaluations)

    if (
        start_result.budget_exhausted
        or (remaining is not None and remaining < 1)
        or _wall_time_exhausted(started, config.max_wall_time_s)
    ):
        if start_result.cost is None:
            raise ValueError("ILS construction exhausted the budget before producing a cost")
        current = start_result.solution
        current_cost = start_result.cost
        initial_cost = start_result.cost
        best = current
        best_cost = current_cost
        best_elapsed_s = perf_counter() - started
        local_improvements = 0
        budget_exhausted = True
    else:
        current_result = run_local_search(
            instance,
            start_result.solution,
            LocalSearchConfig(
                neighborhoods=_local_search_neighborhoods(config, rng),
                passes=config.local_search_passes,
                max_evaluations=remaining,
                max_wall_time_s=_remaining_wall_time(started, config.max_wall_time_s),
            ),
        )
        initial_cost = current_result.initial_cost
        current = current_result.solution
        current_cost = current_result.cost
        best = current
        best_cost = current_cost
        best_elapsed_s = perf_counter() - started
        evaluations += current_result.evaluations
        complete_evaluations += current_result.complete_evaluations
        fixed_route_dp_calls += current_result.fixed_route_dp_calls
        fixed_route_dp_states += current_result.fixed_route_dp_states
        fixed_route_dp_wall_s += current_result.fixed_route_dp_wall_s
        fixed_route_dp_cpu_s += current_result.fixed_route_dp_cpu_s
        fixed_route_dp_objective_evaluations += current_result.fixed_route_dp_objective_evaluations
        local_improvements = current_result.improvements
        budget_exhausted = current_result.budget_exhausted

    accepted_moves = 0
    worsening_acceptances = 0
    best_updates = 0
    perturbation_operator_counts: dict[str, int] = {}
    perturbation_best_update_counts: dict[str, int] = {}
    adaptive_alns_penalty_counts: dict[str, int] = {}
    adaptive_alns_weights = (
        dict(ALNS_ADAPTIVE_INITIAL_WEIGHTS)
        if perturbation_profile == ALNS_ADAPTIVE_PROFILE
        else None
    )
    iterations_completed = 0

    for _iteration in range(config.iterations):
        if budget_exhausted:
            break
        if _wall_time_exhausted(started, config.max_wall_time_s):
            budget_exhausted = True
            break
        remaining = _remaining_budget(evaluations, config.max_evaluations)
        if remaining is not None and remaining < 1:
            budget_exhausted = True
            break
        perturbation_trace: list[str] = []
        perturbation_result = _perturb_solution_result(
            instance,
            current,
            rng,
            config.perturbation_strength,
            profile=perturbation_profile,
            trace=perturbation_trace,
            adaptive_weights=adaptive_alns_weights,
            max_evaluations=remaining,
            max_wall_time_s=_remaining_wall_time(started, config.max_wall_time_s),
        )
        evaluations += perturbation_result.evaluations
        fixed_route_dp_calls += perturbation_result.fixed_route_dp_calls
        fixed_route_dp_states += perturbation_result.fixed_route_dp_states
        fixed_route_dp_wall_s += perturbation_result.fixed_route_dp_wall_s
        fixed_route_dp_cpu_s += perturbation_result.fixed_route_dp_cpu_s
        fixed_route_dp_objective_evaluations += perturbation_result.fixed_route_dp_objective_evaluations
        for operator in perturbation_trace:
            _increment_count(perturbation_operator_counts, operator)
        remaining = _remaining_budget(evaluations, config.max_evaluations)
        time_exhausted = _wall_time_exhausted(started, config.max_wall_time_s)
        if time_exhausted:
            budget_exhausted = True
        if time_exhausted or (remaining is not None and remaining < 1):
            if perturbation_result.cost is None:
                budget_exhausted = True
                break
            candidate_solution = perturbation_result.solution
            candidate_cost = perturbation_result.cost
            candidate_budget_exhausted = True
            candidate_improvements = 0
        else:
            candidate_result = run_local_search(
                instance,
                perturbation_result.solution,
                LocalSearchConfig(
                    neighborhoods=_local_search_neighborhoods(config, rng),
                    passes=config.local_search_passes,
                    max_evaluations=remaining,
                    max_wall_time_s=_remaining_wall_time(started, config.max_wall_time_s),
                ),
            )
            evaluations += candidate_result.evaluations
            complete_evaluations += candidate_result.complete_evaluations
            fixed_route_dp_calls += candidate_result.fixed_route_dp_calls
            fixed_route_dp_states += candidate_result.fixed_route_dp_states
            fixed_route_dp_wall_s += candidate_result.fixed_route_dp_wall_s
            fixed_route_dp_cpu_s += candidate_result.fixed_route_dp_cpu_s
            fixed_route_dp_objective_evaluations += candidate_result.fixed_route_dp_objective_evaluations
            candidate_solution = candidate_result.solution
            candidate_cost = candidate_result.cost
            candidate_budget_exhausted = candidate_result.budget_exhausted
            candidate_improvements = candidate_result.improvements
        local_improvements += candidate_improvements
        iteration_index = iterations_completed
        iterations_completed += 1
        if perturbation_result.budget_exhausted or candidate_budget_exhausted:
            budget_exhausted = True

        annealed_temperature_percent = _annealed_temperature_percent(
            config.acceptance_threshold_percent,
            config.acceptance_decay,
            iteration_index,
        )
        accept_candidate = _accept_candidate(
            candidate_cost,
            current_cost,
            acceptance,
            config.acceptance_threshold_percent,
            rng=rng,
            annealed_temperature_percent=annealed_temperature_percent,
        )
        if accept_candidate:
            if candidate_cost > current_cost:
                worsening_acceptances += 1
            current = candidate_solution
            current_cost = candidate_cost
            accepted_moves += 1

        best_update = candidate_cost < best_cost
        relative_improvement_percent = (
            _relative_improvement_percent(candidate_cost, best_cost)
            if best_update
            else 0.0
        )
        if adaptive_alns_weights is not None:
            penalty_triggered = _adaptive_alns_penalty_triggered(
                best_update=best_update,
                candidate_cost=candidate_cost,
                reference_cost=best_cost,
                penalty=config.adaptive_alns_penalty,
                threshold_percent=config.adaptive_alns_penalty_threshold_percent,
            )
            _update_adaptive_alns_weights(
                adaptive_alns_weights,
                perturbation_trace,
                best_update=best_update,
                reward=config.adaptive_alns_reward,
                no_improvement_reward=config.adaptive_alns_no_improvement_reward,
                reward_mode=adaptive_alns_reward_mode,
                relative_improvement_percent=relative_improvement_percent,
                penalty=config.adaptive_alns_penalty,
                penalty_triggered=penalty_triggered,
                decay=config.adaptive_alns_decay,
                min_weight=config.adaptive_alns_min_weight,
                max_weight=config.adaptive_alns_max_weight,
            )
            if penalty_triggered:
                for operator in perturbation_trace:
                    _increment_count(adaptive_alns_penalty_counts, operator)

        if best_update:
            best = candidate_solution
            best_cost = candidate_cost
            best_elapsed_s = perf_counter() - started
            best_updates += 1
            for operator in perturbation_trace:
                _increment_count(perturbation_best_update_counts, operator)

    errors = validate_solution(instance, best)
    if errors:
        raise ValueError("; ".join(errors))

    return ILSResult(
        solution=best,
        cost=best_cost,
        initial_cost=initial_cost,
        elapsed_s=perf_counter() - started,
        best_elapsed_s=best_elapsed_s,
        seed=seed,
        iterations=config.iterations,
        evaluations=evaluations,
        construction_evaluations=construction_evaluations,
        local_improvements=local_improvements,
        accepted_moves=accepted_moves,
        worsening_acceptances=worsening_acceptances,
        best_updates=best_updates,
        perturbation_operator_counts=_sorted_counts(perturbation_operator_counts),
        perturbation_best_update_counts=_sorted_counts(perturbation_best_update_counts),
        adaptive_alns_penalty_counts=_sorted_counts(adaptive_alns_penalty_counts),
        adaptive_alns_final_weights=_sorted_float_counts(adaptive_alns_weights or {}),
        iterations_completed=iterations_completed,
        budget_exhausted=budget_exhausted,
        complete_evaluations=complete_evaluations,
        fixed_route_dp_calls=fixed_route_dp_calls,
        fixed_route_dp_states=fixed_route_dp_states,
        fixed_route_dp_wall_s=fixed_route_dp_wall_s,
        fixed_route_dp_cpu_s=fixed_route_dp_cpu_s,
        fixed_route_dp_objective_evaluations=fixed_route_dp_objective_evaluations,
    )


def _local_search_neighborhoods(config: ILSConfig, rng: random.Random) -> tuple[str, ...]:
    """Return the local-search neighborhood order for one VND/RVND call."""

    if not config.randomize_neighborhood_order:
        return config.neighborhoods
    neighborhoods = list(config.neighborhoods)
    rng.shuffle(neighborhoods)
    return tuple(neighborhoods)


def _validate_adaptive_alns_parameters(config: ILSConfig) -> None:
    if config.adaptive_alns_reward < 0:
        raise ValueError("ILS adaptive_alns_reward must be >= 0")
    if config.adaptive_alns_no_improvement_reward < 0:
        raise ValueError("ILS adaptive_alns_no_improvement_reward must be >= 0")
    if config.adaptive_alns_penalty < 0:
        raise ValueError("ILS adaptive_alns_penalty must be >= 0")
    if config.adaptive_alns_penalty_threshold_percent < 0:
        raise ValueError("ILS adaptive_alns_penalty_threshold_percent must be >= 0")
    if not 0 <= config.adaptive_alns_decay <= 1:
        raise ValueError("ILS adaptive_alns_decay must be between 0 and 1")
    if config.adaptive_alns_min_weight <= 0:
        raise ValueError("ILS adaptive_alns_min_weight must be > 0")
    if config.adaptive_alns_max_weight < config.adaptive_alns_min_weight:
        raise ValueError("ILS adaptive_alns_max_weight must be >= adaptive_alns_min_weight")
    _adaptive_alns_reward_mode_for_config(config.adaptive_alns_reward_mode)


def _adaptive_alns_reward_mode_for_config(mode: str) -> str:
    normalized = mode.strip().lower()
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
    raise ValueError("ILS adaptive_alns_reward_mode must be 'best_update' or 'relative_improvement'")


def _initial_solution(
    instance: CarsInstance,
    rng: random.Random,
    config: ILSConfig,
    *,
    initialization: str,
    initial: Solution | None,
) -> ILSStartResult:
    if initial is not None:
        return ILSStartResult(repair_solution(instance, initial))
    if initialization == "random":
        return ILSStartResult(random_solution(instance, rng))
    return greedy_randomized_start(
        instance,
        rng,
        rcl_size=config.rcl_size,
        max_objective_evaluations=config.max_evaluations,
        max_wall_time_s=config.max_wall_time_s,
    )


def _normal_initialization(value: str) -> str:
    normalized = value.strip().lower()
    if normalized in {"random", "rand"}:
        return "random"
    if normalized in {"greedy", "grasp", "greedy_randomized", "grasp_fixed_route"}:
        return "greedy"
    raise ValueError("ILS initialization must be 'random' or 'greedy'")


def _accept_candidate(
    candidate_cost: float,
    current_cost: float,
    acceptance: str,
    threshold_percent: float = 0.0,
    *,
    rng: random.Random | None = None,
    annealed_temperature_percent: float = 0.0,
) -> bool:
    if acceptance == "improvement":
        return candidate_cost < current_cost
    if acceptance == "non_worsening":
        return candidate_cost <= current_cost
    if acceptance == "threshold":
        return candidate_cost <= current_cost * (1.0 + threshold_percent / 100.0)
    if acceptance == "annealed":
        return _accept_annealed(
            candidate_cost,
            current_cost,
            rng=rng,
            temperature_percent=annealed_temperature_percent,
        )
    if acceptance == "always":
        return True
    raise ValueError("unknown ILS acceptance mode")


def _accept_annealed(
    candidate_cost: float,
    current_cost: float,
    *,
    rng: random.Random | None,
    temperature_percent: float,
) -> bool:
    if candidate_cost <= current_cost:
        return True
    if rng is None:
        raise ValueError("annealed ILS acceptance requires an RNG")
    if temperature_percent <= 0:
        return False
    delta_percent = _relative_worsening_percent(candidate_cost, current_cost)
    if delta_percent <= 0:
        return True
    return rng.random() < exp(-delta_percent / temperature_percent)


def _annealed_temperature_percent(
    initial_temperature_percent: float,
    decay: float,
    iteration_index: int,
) -> float:
    return initial_temperature_percent * (decay ** max(0, iteration_index))


def _relative_worsening_percent(candidate_cost: float, reference_cost: float) -> float:
    if reference_cost <= 0:
        return 0.0
    return 100.0 * max(0.0, candidate_cost - reference_cost) / reference_cost


def _remaining_budget(evaluations: int, max_evaluations: int | None) -> int | None:
    if max_evaluations is None:
        return None
    return max(0, max_evaluations - evaluations)


def _wall_time_exhausted(started: float, max_wall_time_s: float | None) -> bool:
    return max_wall_time_s is not None and perf_counter() - started >= max_wall_time_s


def _remaining_wall_time(started: float, max_wall_time_s: float | None) -> float | None:
    if max_wall_time_s is None:
        return None
    return max(0.0, max_wall_time_s - (perf_counter() - started))


def random_solution(instance: CarsInstance, rng: random.Random) -> Solution:
    """Create a repaired random tour and random edge-car assignment."""

    tour = list(range(1, instance.n_cities + 1))
    rng.shuffle(tour)
    cars = [
        rng.choice(_candidate_pickup_cars(instance, city))
        for city in tour
    ]
    return repair_solution(instance, Solution(tuple(tour), tuple(cars)))


def greedy_randomized_start(
    instance: CarsInstance,
    rng: random.Random,
    *,
    rcl_size: int = 2,
    max_objective_evaluations: int | None = None,
    max_wall_time_s: float | None = None,
) -> ILSStartResult:
    """Build a car-aware greedy-randomized tour and optimize its cars by DP."""

    if rcl_size < 1:
        raise ValueError("ILS greedy start rcl_size must be >= 1")
    tour = _greedy_randomized_tour(instance, rng, rcl_size=rcl_size)
    result = optimize_cars_for_tour(
        instance,
        tour,
        max_objective_evaluations=max_objective_evaluations,
        max_wall_time_s=max_wall_time_s,
    )
    return ILSStartResult(
        result.solution,
        cost=result.cost,
        evaluations=result.objective_evaluations,
        budget_exhausted=result.budget_exhausted,
        fixed_route_dp_calls=1,
        fixed_route_dp_states=result.states,
        fixed_route_dp_wall_s=result.elapsed_s,
        fixed_route_dp_cpu_s=result.cpu_s,
        fixed_route_dp_objective_evaluations=result.objective_evaluations,
    )


def _greedy_randomized_tour(
    instance: CarsInstance,
    rng: random.Random,
    *,
    rcl_size: int,
) -> tuple[int, ...]:
    returnable = [city for city in range(1, instance.n_cities + 1) if instance.can_return(city)]
    start = rng.choice(returnable)
    tour = [start]
    remaining = set(range(1, instance.n_cities + 1))
    remaining.remove(start)

    while remaining:
        current = tour[-1]
        scored = []
        for city in remaining:
            best_edge = min(
                instance.travel(car, current, city)
                for car in _candidate_pickup_cars(instance, current)
            )
            scored.append((best_edge, city))
        scored.sort(key=lambda item: (item[0], item[1]))
        candidate_pool = scored[: max(1, min(rcl_size, len(scored)))]
        _score, next_city = rng.choice(candidate_pool)
        tour.append(next_city)
        remaining.remove(next_city)
    return tuple(tour)


def perturb_solution(
    instance: CarsInstance,
    solution: Solution,
    rng: random.Random,
    strength: int,
    *,
    profile: str = "default",
    trace: list[str] | None = None,
    adaptive_weights: dict[str, float] | None = None,
) -> Solution:
    """Apply random route, edge-car, or segment-car perturbations."""

    return _perturb_solution_result(
        instance,
        solution,
        rng,
        strength,
        profile=profile,
        trace=trace,
        adaptive_weights=adaptive_weights,
    ).solution


def _perturb_solution_result(
    instance: CarsInstance,
    solution: Solution,
    rng: random.Random,
    strength: int,
    *,
    profile: str = "default",
    trace: list[str] | None = None,
    adaptive_weights: dict[str, float] | None = None,
    max_evaluations: int | None = None,
    max_wall_time_s: float | None = None,
) -> ILSPerturbationResult:
    """Apply perturbations and account for profiles that evaluate objectives."""

    perturbation_profile = ils_perturbation_profile_for_mode(profile)
    started = perf_counter()
    perturbed = repair_solution(instance, solution)
    cost: float | None = None
    evaluations = 0
    fixed_route_dp_calls = 0
    fixed_route_dp_states = 0
    fixed_route_dp_wall_s = 0.0
    fixed_route_dp_cpu_s = 0.0
    fixed_route_dp_objective_evaluations = 0
    budget_exhausted = False
    for step in range(max(1, strength)):
        if _wall_time_exhausted(started, max_wall_time_s):
            budget_exhausted = True
            break
        if perturbation_profile == "block_reinsert":
            move = "block_reinsert"
        elif (
            perturbation_profile == "alns_light"
            or perturbation_profile == ALNS_ADAPTIVE_PROFILE
            or perturbation_profile in ALNS_LIGHT_POLICIES
            or perturbation_profile == ALNS_ROUTE_RETURN_MIX_PROFILE
        ):
            move = "alns_light"
        elif perturbation_profile == ALNS_SEGMENT_REBUILD_DP_PROFILE:
            move = ALNS_SEGMENT_REBUILD_DP_PROFILE
        elif perturbation_profile == CARS2018_VNS_PERTURBATION_PROFILE:
            move = (
                CARS2018_CITY_ORDER_SWAP,
                CARS2018_CAR_BLOCK_ORDER_SWAP,
                CARS2018_CAR_COUNT_SHIFT,
            )[step % 3]
        else:
            move = rng.choice(("swap", "relocate", "two_opt", "edge_car", "segment_car"))
        operator_label = move
        if move == "swap":
            perturbed = _perturb_swap(instance, perturbed, rng)
            cost = None
        elif move == "relocate":
            perturbed = _perturb_relocate(instance, perturbed, rng)
            cost = None
        elif move == "two_opt":
            perturbed = _perturb_two_opt(instance, perturbed, rng)
            cost = None
        elif move == "edge_car":
            perturbed = _perturb_edge_car(instance, perturbed, rng)
            cost = None
        elif move == "segment_car":
            perturbed = _perturb_segment_car(instance, perturbed, rng)
            cost = None
        elif move == "block_reinsert":
            perturbed = _perturb_block_reinsert(instance, perturbed, rng)
            cost = None
        elif move in ILS_PHASE7_RVND_VNS_ILS_2018_SOURCE_MAPPED_NEIGHBORHOODS:
            perturbed = _perturb_from_source_mapped_neighborhood(
                instance,
                perturbed,
                rng,
                move,
            )
            cost = None
        elif move == "alns_light":
            selected_profile = perturbation_profile
            if perturbation_profile == ALNS_ADAPTIVE_PROFILE:
                selected_profile = _select_adaptive_alns_profile(
                    adaptive_weights or dict(ALNS_ADAPTIVE_INITIAL_WEIGHTS),
                    rng,
                )
            elif perturbation_profile == ALNS_ROUTE_RETURN_MIX_PROFILE:
                selected_profile = ALNS_ROUTE_RETURN_MIX_SEQUENCE[
                    step % len(ALNS_ROUTE_RETURN_MIX_SEQUENCE)
                ]
            perturbed, operator_label = _perturb_alns_profile(
                instance,
                perturbed,
                rng,
                selected_profile,
            )
            cost = None
        elif move == ALNS_SEGMENT_REBUILD_DP_PROFILE:
            remaining = _remaining_budget(evaluations, max_evaluations)
            if remaining is not None and remaining < 1:
                budget_exhausted = True
                break
            result = _perturb_segment_rebuild_dp(
                instance,
                perturbed,
                rng,
                max_objective_evaluations=remaining,
                max_wall_time_s=_remaining_wall_time(started, max_wall_time_s),
            )
            perturbed = result.solution
            cost = result.cost
            evaluations += result.evaluations
            fixed_route_dp_calls += result.fixed_route_dp_calls
            fixed_route_dp_states += result.fixed_route_dp_states
            fixed_route_dp_wall_s += result.fixed_route_dp_wall_s
            fixed_route_dp_cpu_s += result.fixed_route_dp_cpu_s
            fixed_route_dp_objective_evaluations += result.fixed_route_dp_objective_evaluations
            budget_exhausted = budget_exhausted or result.budget_exhausted
            operator_label = ALNS_SEGMENT_REBUILD_DP_OPERATOR
        if trace is not None:
            trace.append(operator_label)
        repaired = repair_solution(instance, perturbed)
        if repaired != perturbed:
            cost = None
        perturbed = repaired
        if budget_exhausted:
            break
    return ILSPerturbationResult(
        perturbed,
        cost=cost,
        evaluations=evaluations,
        budget_exhausted=budget_exhausted,
        fixed_route_dp_calls=fixed_route_dp_calls,
        fixed_route_dp_states=fixed_route_dp_states,
        fixed_route_dp_wall_s=fixed_route_dp_wall_s,
        fixed_route_dp_cpu_s=fixed_route_dp_cpu_s,
        fixed_route_dp_objective_evaluations=fixed_route_dp_objective_evaluations,
    )


def _perturb_swap(instance: CarsInstance, solution: Solution, rng: random.Random) -> Solution:
    if instance.n_cities < 2:
        return solution
    i, j = rng.sample(range(instance.n_cities), 2)
    tour = list(solution.tour)
    tour[i], tour[j] = tour[j], tour[i]
    return Solution(tuple(tour), solution.cars)


def _perturb_relocate(instance: CarsInstance, solution: Solution, rng: random.Random) -> Solution:
    if instance.n_cities < 2:
        return solution
    source, target = rng.sample(range(instance.n_cities), 2)
    tour = list(solution.tour)
    city = tour.pop(source)
    tour.insert(target, city)
    return Solution(tuple(tour), solution.cars)


def _perturb_two_opt(instance: CarsInstance, solution: Solution, rng: random.Random) -> Solution:
    if instance.n_cities < 4:
        return solution
    i = rng.randrange(0, instance.n_cities - 2)
    j = rng.randrange(i + 2, instance.n_cities)
    tour = list(solution.tour)
    changed = tour[: i + 1] + list(reversed(tour[i + 1 : j + 1])) + tour[j + 1 :]
    return Solution(tuple(changed), solution.cars)


def _perturb_edge_car(instance: CarsInstance, solution: Solution, rng: random.Random) -> Solution:
    if instance.n_cars < 2:
        return solution
    cars = list(solution.cars)
    index = rng.randrange(instance.n_cities)
    source = solution.tour[index]
    choices = [
        car
        for car in _candidate_pickup_cars(instance, source)
        if car != cars[index]
    ]
    if not choices:
        return solution
    cars[index] = rng.choice(choices)
    return Solution(solution.tour, tuple(cars))


def _perturb_segment_car(instance: CarsInstance, solution: Solution, rng: random.Random) -> Solution:
    if instance.n_cars < 2:
        return solution
    segments = rental_segments(solution)
    if not segments:
        return solution
    segment = rng.choice(segments)
    tour = list(solution.tour)
    cars = list(solution.cars)
    start = tour.index(segment.pickup_city)
    choices = [
        car
        for car in _candidate_pickup_cars(instance, segment.pickup_city)
        if car != segment.car
    ]
    if not choices:
        return solution
    new_car = rng.choice(choices)
    for offset in range(segment.edge_count):
        cars[(start + offset) % len(cars)] = new_car
    return Solution(tuple(tour), tuple(cars))


def _perturb_block_reinsert(instance: CarsInstance, solution: Solution, rng: random.Random) -> Solution:
    """Remove a contiguous route block and greedily reinsert it elsewhere."""

    if instance.n_cities < 3:
        return solution
    tour = list(solution.tour)
    remaining, block, original_position = _destroy_random_route_block(instance, tour, rng)
    if not remaining:
        return solution

    changed_tour = _insert_block_best(
        instance,
        remaining,
        block,
        rng,
        original_position=original_position,
    )
    return Solution(tuple(changed_tour), _cheapest_edge_cars(instance, changed_tour))


def _perturb_from_source_mapped_neighborhood(
    instance: CarsInstance,
    solution: Solution,
    rng: random.Random,
    neighborhood: str,
) -> Solution:
    candidates = [
        candidate.solution
        for candidate in iter_neighbors(instance, solution, neighborhoods=(neighborhood,))
    ]
    if not candidates:
        return solution
    return rng.choice(candidates)


def _perturb_alns_light(instance: CarsInstance, solution: Solution, rng: random.Random) -> Solution:
    """Apply a small destroy/repair perturbation family for ILS experiments."""

    changed, _operator_label = _perturb_alns_profile(instance, solution, rng, "alns_light")
    return changed


def _perturb_alns_profile(
    instance: CarsInstance,
    solution: Solution,
    rng: random.Random,
    profile: str,
) -> tuple[Solution, str]:
    """Apply one ALNS-style destroy/repair perturbation and return its operator label."""

    if instance.n_cities < 3:
        return solution, "alns_noop"
    tour = list(solution.tour)
    fixed_policy = ALNS_LIGHT_POLICIES.get(profile)
    if fixed_policy is None:
        removal_policy = rng.choice(("route_block", "expensive_edge"))
        repair_policy = rng.choice(("block_best", "regret"))
    else:
        removal_policy, repair_policy = fixed_policy
    if removal_policy == "route_block":
        remaining, removed, original_position = _destroy_random_route_block(instance, tour, rng)
    elif removal_policy == "expensive_edge":
        remaining, removed, original_position = _destroy_expensive_edge_block(instance, solution, rng)
    elif removal_policy == "return_cost":
        remaining, removed, original_position = _destroy_return_cost_block(instance, solution, rng)
    else:
        remaining, removed, original_position = _destroy_expensive_segment_block(
            instance,
            solution,
            rng,
        )
    if not remaining:
        return solution, f"{removal_policy}+noop"

    if repair_policy == "block_best":
        changed_tour = _insert_block_best(
            instance,
            remaining,
            removed,
            rng,
            original_position=original_position,
        )
    else:
        changed_tour = _insert_cities_regret(instance, remaining, removed, rng)
    return (
        Solution(tuple(changed_tour), _cheapest_edge_cars(instance, changed_tour)),
        f"{removal_policy}+{repair_policy}",
    )


def _perturb_segment_rebuild_dp(
    instance: CarsInstance,
    solution: Solution,
    rng: random.Random,
    *,
    max_objective_evaluations: int | None = None,
    max_wall_time_s: float | None = None,
) -> ILSPerturbationResult:
    """Remove an expensive rental segment region and repair cars by fixed-route DP."""

    if instance.n_cities < 3:
        return ILSPerturbationResult(solution)
    if max_objective_evaluations is not None and max_objective_evaluations < 1:
        return ILSPerturbationResult(solution, budget_exhausted=True)

    remaining, removed, _original_position = _destroy_expensive_segment_region(
        instance,
        solution,
        rng,
    )
    if not remaining or not removed:
        return ILSPerturbationResult(solution)

    changed_tour = _insert_cities_regret(instance, remaining, removed, rng)
    result = optimize_cars_for_tour(
        instance,
        tuple(changed_tour),
        max_objective_evaluations=max_objective_evaluations,
        max_wall_time_s=max_wall_time_s,
    )
    return ILSPerturbationResult(
        result.solution,
        cost=result.cost,
        evaluations=result.objective_evaluations,
        budget_exhausted=result.budget_exhausted,
        fixed_route_dp_calls=1,
        fixed_route_dp_states=result.states,
        fixed_route_dp_wall_s=result.elapsed_s,
        fixed_route_dp_cpu_s=result.cpu_s,
        fixed_route_dp_objective_evaluations=result.objective_evaluations,
    )


def _select_adaptive_alns_profile(weights: dict[str, float], rng: random.Random) -> str:
    positive_weights = [
        (operator_label, max(0.0, weights.get(operator_label, 0.0)))
        for operator_label in ALNS_ADAPTIVE_INITIAL_WEIGHTS
    ]
    total = sum(weight for _operator_label, weight in positive_weights)
    if total <= 0:
        return ALNS_PROFILE_BY_OPERATOR_LABEL[rng.choice(tuple(ALNS_ADAPTIVE_INITIAL_WEIGHTS))]

    threshold = rng.random() * total
    cumulative = 0.0
    for operator_label, weight in positive_weights:
        cumulative += weight
        if threshold <= cumulative:
            return ALNS_PROFILE_BY_OPERATOR_LABEL[operator_label]
    return ALNS_PROFILE_BY_OPERATOR_LABEL[positive_weights[-1][0]]


def _update_adaptive_alns_weights(
    weights: dict[str, float],
    selected_operator_labels: list[str],
    *,
    best_update: bool,
    reward: float,
    no_improvement_reward: float,
    reward_mode: str,
    relative_improvement_percent: float,
    penalty: float,
    penalty_triggered: bool,
    decay: float,
    min_weight: float,
    max_weight: float,
) -> None:
    for operator_label in tuple(ALNS_ADAPTIVE_INITIAL_WEIGHTS):
        weights[operator_label] = _clamp_weight(
            weights.get(operator_label, ALNS_ADAPTIVE_INITIAL_WEIGHTS[operator_label]) * decay,
            min_weight,
            max_weight,
        )
    reward_amount = _adaptive_alns_reward_amount(
        best_update=best_update,
        reward=reward,
        no_improvement_reward=no_improvement_reward,
        reward_mode=reward_mode,
        relative_improvement_percent=relative_improvement_percent,
    )
    penalty_amount = penalty if penalty_triggered else 0.0
    if reward_amount <= 0 and penalty_amount <= 0:
        return
    for operator_label in selected_operator_labels:
        if operator_label not in weights:
            continue
        weights[operator_label] = _clamp_weight(
            weights[operator_label] + reward_amount - penalty_amount,
            min_weight,
            max_weight,
        )


def _adaptive_alns_reward_amount(
    *,
    best_update: bool,
    reward: float,
    no_improvement_reward: float,
    reward_mode: str,
    relative_improvement_percent: float,
) -> float:
    if not best_update:
        return no_improvement_reward
    if reward_mode == "best_update":
        return reward
    if reward_mode == "relative_improvement":
        return reward * max(0.0, relative_improvement_percent)
    raise ValueError("unknown adaptive ALNS reward mode")


def _adaptive_alns_penalty_triggered(
    *,
    best_update: bool,
    candidate_cost: float,
    reference_cost: float,
    penalty: float,
    threshold_percent: float,
) -> bool:
    if best_update or penalty <= 0 or reference_cost <= 0:
        return False
    return candidate_cost > reference_cost * (1.0 + threshold_percent / 100.0)


def _relative_improvement_percent(candidate_cost: float, reference_cost: float) -> float:
    if reference_cost <= 0:
        return 0.0
    return 100.0 * max(0.0, reference_cost - candidate_cost) / reference_cost


def _clamp_weight(value: float, min_weight: float, max_weight: float) -> float:
    return min(max_weight, max(min_weight, value))


def _destroy_random_route_block(
    instance: CarsInstance,
    tour: list[int],
    rng: random.Random,
) -> tuple[list[int], list[int], int]:
    block_size = rng.randint(1, min(3, instance.n_cities - 1))
    start = rng.randrange(0, instance.n_cities - block_size + 1)
    block = tour[start : start + block_size]
    remaining = tour[:start] + tour[start + block_size :]
    return remaining, block, min(start, len(remaining))


def _destroy_expensive_edge_block(
    instance: CarsInstance,
    solution: Solution,
    rng: random.Random,
) -> tuple[list[int], list[int], int]:
    tour = list(solution.tour)
    edge_scores = []
    for index, origin in enumerate(tour):
        destination = tour[(index + 1) % len(tour)]
        car = solution.cars[index]
        edge_scores.append((instance.travel(car, origin, destination), index))
    edge_scores.sort(key=lambda item: (-item[0], item[1]))
    _score, edge_index = rng.choice(edge_scores[: min(3, len(edge_scores))])
    start = (edge_index + 1) % len(tour)
    block_size = rng.randint(1, min(3, instance.n_cities - 1))
    removal_indices = {(start + offset) % len(tour) for offset in range(block_size)}
    removed = [tour[(start + offset) % len(tour)] for offset in range(block_size)]
    remaining = [city for index, city in enumerate(tour) if index not in removal_indices]
    return remaining, removed, min(start, len(remaining))


def _destroy_expensive_segment_block(
    instance: CarsInstance,
    solution: Solution,
    rng: random.Random,
) -> tuple[list[int], list[int], int]:
    tour = list(solution.tour)
    segment_scores = []
    for segment in rental_segments(solution):
        score = _rental_segment_cost(instance, solution, segment)
        dropoff_index = tour.index(segment.dropoff_city)
        segment_scores.append((score, dropoff_index))
    if not segment_scores:
        return _destroy_random_route_block(instance, tour, rng)
    segment_scores.sort(key=lambda item: (-item[0], item[1]))
    _score, start = rng.choice(segment_scores[: min(3, len(segment_scores))])
    block_size = rng.randint(1, min(3, instance.n_cities - 1))
    removal_indices = {(start + offset) % len(tour) for offset in range(block_size)}
    removed = [tour[(start + offset) % len(tour)] for offset in range(block_size)]
    remaining = [city for index, city in enumerate(tour) if index not in removal_indices]
    return remaining, removed, min(start, len(remaining))


def _destroy_expensive_segment_region(
    instance: CarsInstance,
    solution: Solution,
    rng: random.Random,
) -> tuple[list[int], list[int], int]:
    tour = list(solution.tour)
    segment_scores = []
    for segment in rental_segments(solution):
        removable_count = min(segment.edge_count, instance.n_cities - 1)
        if removable_count < 1:
            continue
        score = _rental_segment_cost(instance, solution, segment)
        pickup_index = tour.index(segment.pickup_city)
        segment_scores.append((score, pickup_index, removable_count))
    if not segment_scores:
        return _destroy_random_route_block(instance, tour, rng)

    segment_scores.sort(key=lambda item: (-item[0], item[1], item[2]))
    _score, pickup_index, removable_count = rng.choice(segment_scores[: min(3, len(segment_scores))])
    removal_order = [
        (pickup_index + 1 + offset) % len(tour)
        for offset in range(removable_count)
    ]
    removal_indices = set(removal_order)
    removed = [tour[index] for index in removal_order]
    remaining = [city for index, city in enumerate(tour) if index not in removal_indices]
    if not remaining:
        return [], removed, 0
    pickup_city = tour[pickup_index]
    original_position = remaining.index(pickup_city) + 1 if pickup_city in remaining else len(remaining)
    return remaining, removed, min(original_position, len(remaining))


def _destroy_return_cost_block(
    instance: CarsInstance,
    solution: Solution,
    rng: random.Random,
) -> tuple[list[int], list[int], int]:
    tour = list(solution.tour)
    segment_scores = []
    for segment in rental_segments(solution):
        removable_count = min(segment.edge_count, instance.n_cities - 1)
        if removable_count < 1 or segment.pickup_city == segment.dropoff_city:
            continue
        score = instance.return_cost(segment.car, segment.pickup_city, segment.dropoff_city)
        if score <= 0:
            continue
        pickup_index = tour.index(segment.pickup_city)
        segment_scores.append((score, pickup_index, removable_count))
    if not segment_scores:
        return _destroy_random_route_block(instance, tour, rng)

    segment_scores.sort(key=lambda item: (-item[0], item[1], item[2]))
    _score, pickup_index, removable_count = rng.choice(segment_scores[: min(3, len(segment_scores))])
    removal_order = [
        (pickup_index + 1 + offset) % len(tour)
        for offset in range(removable_count)
    ]
    removal_indices = set(removal_order)
    removed = [tour[index] for index in removal_order]
    remaining = [city for index, city in enumerate(tour) if index not in removal_indices]
    if not remaining:
        return [], removed, 0
    pickup_city = tour[pickup_index]
    original_position = remaining.index(pickup_city) + 1 if pickup_city in remaining else len(remaining)
    return remaining, removed, min(original_position, len(remaining))


def _rental_segment_cost(instance: CarsInstance, solution: Solution, segment: RentalSegment) -> float:
    tour = list(solution.tour)
    start = tour.index(segment.pickup_city)
    total = 0.0
    for offset in range(segment.edge_count):
        index = (start + offset) % len(tour)
        origin = tour[index]
        destination = tour[(index + 1) % len(tour)]
        total += instance.travel(solution.cars[index], origin, destination)
    if segment.pickup_city != segment.dropoff_city:
        total += instance.return_cost(segment.car, segment.pickup_city, segment.dropoff_city)
    return total


def _insert_block_best(
    instance: CarsInstance,
    remaining: list[int],
    block: list[int],
    rng: random.Random,
    *,
    original_position: int | None = None,
) -> list[int]:
    scored_positions = []
    for position in range(len(remaining) + 1):
        if original_position is not None and len(remaining) > 1 and position == original_position:
            continue
        previous_city = remaining[position - 1] if position > 0 else remaining[-1]
        next_city = remaining[position] if position < len(remaining) else remaining[0]
        delta = (
            _best_edge_travel(instance, previous_city, block[0])
            + _best_edge_travel(instance, block[-1], next_city)
            - _best_edge_travel(instance, previous_city, next_city)
        )
        scored_positions.append((delta, position))
    if not scored_positions:
        return remaining[:original_position] + block + remaining[original_position:]
    scored_positions.sort(key=lambda item: (item[0], item[1]))
    candidate_pool = scored_positions[: min(2, len(scored_positions))]
    _delta, position = rng.choice(candidate_pool)
    return remaining[:position] + block + remaining[position:]


def _insert_cities_regret(
    instance: CarsInstance,
    remaining: list[int],
    removed: list[int],
    rng: random.Random,
) -> list[int]:
    tour = list(remaining)
    unplaced = list(removed)
    while unplaced:
        scored_cities = []
        for city in unplaced:
            insertion_scores = _city_insertion_scores(instance, tour, city)
            best_delta, best_position = insertion_scores[0]
            second_delta = insertion_scores[1][0] if len(insertion_scores) > 1 else best_delta
            regret = second_delta - best_delta
            scored_cities.append((regret, best_delta, city, best_position))
        scored_cities.sort(key=lambda item: (-item[0], item[1], item[2], item[3]))
        candidate_pool = scored_cities[: min(2, len(scored_cities))]
        _regret, _best_delta, city, position = rng.choice(candidate_pool)
        tour.insert(position, city)
        unplaced.remove(city)
    return tour


def _city_insertion_scores(
    instance: CarsInstance,
    route: list[int],
    city: int,
) -> list[tuple[float, int]]:
    scores = []
    for position in range(len(route) + 1):
        previous_city = route[position - 1] if position > 0 else route[-1]
        next_city = route[position] if position < len(route) else route[0]
        delta = (
            _best_edge_travel(instance, previous_city, city)
            + _best_edge_travel(instance, city, next_city)
            - _best_edge_travel(instance, previous_city, next_city)
        )
        scores.append((delta, position))
    scores.sort(key=lambda item: (item[0], item[1]))
    return scores


def _best_edge_travel(instance: CarsInstance, origin: int, destination: int) -> float:
    return min(
        instance.travel(car, origin, destination)
        for car in _candidate_pickup_cars(instance, origin)
    )


def _cheapest_edge_cars(instance: CarsInstance, tour: list[int]) -> tuple[int, ...]:
    cars = []
    for index, origin in enumerate(tour):
        destination = tour[(index + 1) % len(tour)]
        best_car = min(
            _candidate_pickup_cars(instance, origin),
            key=lambda car: (instance.travel(car, origin, destination), car),
        )
        cars.append(best_car)
    return tuple(cars)


def _candidate_pickup_cars(instance: CarsInstance, city: int) -> tuple[int, ...]:
    available = tuple(sorted(instance.available_cars(city)))
    if available:
        return available
    return tuple(range(1, instance.n_cars + 1))


def _increment_count(counts: dict[str, int], key: str) -> None:
    counts[key] = counts.get(key, 0) + 1


def _sorted_counts(counts: dict[str, int]) -> tuple[tuple[str, int], ...]:
    return tuple(sorted(counts.items()))


def _sorted_float_counts(counts: dict[str, float]) -> tuple[tuple[str, float], ...]:
    return tuple(sorted(counts.items()))
