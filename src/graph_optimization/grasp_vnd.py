"""GRASP + VND scaffold for CaRS research experiments."""

from __future__ import annotations

from dataclasses import dataclass
import random
from time import perf_counter

from .cars import CarsInstance, Solution, solution_cost, validate_solution
from .fixed_route import optimize_cars_for_tour
from .local_search import (
    FIXED_ROUTE_REOPT,
    RELOCATE,
    SWAP,
    TWO_OPT,
    LocalSearchConfig,
    repair_solution,
    run_local_search,
)


DEFAULT_VND_NEIGHBORHOODS = (SWAP, TWO_OPT, RELOCATE, FIXED_ROUTE_REOPT)
DEFAULT_CONSTRUCTION_PROFILE = "edge"
PICKUP_LOOKAHEAD_CONSTRUCTION_PROFILE = "pickup_lookahead"
SEGMENT_BOUNDARY_CONSTRUCTION_PROFILE = "segment_boundary"
CAR_AWARE_CONSTRUCTION_PROFILE = "car_aware"
CONSTRUCTION_PROFILES = (
    DEFAULT_CONSTRUCTION_PROFILE,
    PICKUP_LOOKAHEAD_CONSTRUCTION_PROFILE,
    SEGMENT_BOUNDARY_CONSTRUCTION_PROFILE,
    CAR_AWARE_CONSTRUCTION_PROFILE,
)


@dataclass(frozen=True)
class VNDResult:
    """Summary of deterministic Variable Neighborhood Descent."""

    solution: Solution
    cost: float
    initial_cost: float
    elapsed_s: float
    evaluations: int
    improvements: int
    restarts: int
    neighborhoods: tuple[str, ...]
    improving_neighborhoods: tuple[str, ...] = ()
    order_updates: int = 0
    neighborhood_scores: tuple[tuple[str, float], ...] = ()
    budget_exhausted: bool = False
    complete_evaluations: int = 0
    fixed_route_dp_calls: int = 0
    fixed_route_dp_states: int = 0
    fixed_route_dp_wall_s: float = 0.0
    fixed_route_dp_cpu_s: float = 0.0
    fixed_route_dp_objective_evaluations: int = 0


@dataclass(frozen=True)
class GRASPVNDConfig:
    """Configuration for the GRASP+VND smoke heuristic."""

    iterations: int = 10
    rcl_size: int = 3
    construction_profile: str = DEFAULT_CONSTRUCTION_PROFILE
    local_search_passes: int = 1
    neighborhoods: tuple[str, ...] = DEFAULT_VND_NEIGHBORHOODS
    max_evaluations: int | None = None
    max_wall_time_s: float | None = None
    randomize_vnd_order: bool = False
    adaptive_vnd_order: bool = False
    scored_vnd_order: bool = False
    vnd_score_decay: float = 0.75


@dataclass(frozen=True)
class GRASPVNDResult:
    """Summary of one GRASP+VND run."""

    solution: Solution
    cost: float
    elapsed_s: float
    best_elapsed_s: float
    seed: int
    iterations: int
    evaluations: int
    construction_evaluations: int
    local_search_evaluations: int
    local_improvements: int
    best_updates: int
    construction_best: float
    construction_mean: float
    iterations_completed: int
    budget_exhausted: bool = False
    vnd_order_updates: int = 0
    final_vnd_neighborhoods: tuple[str, ...] = DEFAULT_VND_NEIGHBORHOODS
    final_vnd_scores: tuple[tuple[str, float], ...] = ()
    complete_evaluations: int = 0
    fixed_route_dp_calls: int = 0
    fixed_route_dp_states: int = 0
    fixed_route_dp_wall_s: float = 0.0
    fixed_route_dp_cpu_s: float = 0.0
    fixed_route_dp_objective_evaluations: int = 0


def greedy_randomized_solution(
    instance: CarsInstance,
    rng: random.Random,
    *,
    rcl_size: int = 3,
    construction_profile: str = DEFAULT_CONSTRUCTION_PROFILE,
) -> Solution:
    """Build a randomized greedy route, then optimize cars for that route."""

    return _greedy_randomized_fixed_route_result(
        instance,
        rng,
        rcl_size=rcl_size,
        construction_profile=construction_profile,
    ).solution


def _greedy_randomized_fixed_route_result(
    instance: CarsInstance,
    rng: random.Random,
    *,
    rcl_size: int = 3,
    construction_profile: str = DEFAULT_CONSTRUCTION_PROFILE,
    max_objective_evaluations: int | None = None,
    max_wall_time_s: float | None = None,
):
    """Build a randomized greedy route and return its fixed-route DP result."""

    _validate_construction_profile(construction_profile)
    returnable = [city for city in range(1, instance.n_cities + 1) if instance.can_return(city)]
    start = rng.choice(returnable)
    tour = [start]
    remaining = set(range(1, instance.n_cities + 1))
    remaining.remove(start)

    while remaining:
        current = tour[-1]
        scored = []
        for city in remaining:
            score = _construction_score(
                instance,
                current,
                city,
                tuple(sorted(remaining - {city})) or (tour[0],),
                construction_profile,
            )
            scored.append((score, city))
        scored.sort(key=lambda item: (item[0], item[1]))
        candidate_pool = scored[: max(1, min(rcl_size, len(scored)))]
        _score, next_city = rng.choice(candidate_pool)
        tour.append(next_city)
        remaining.remove(next_city)

    return optimize_cars_for_tour(
        instance,
        tuple(tour),
        max_objective_evaluations=max_objective_evaluations,
        max_wall_time_s=max_wall_time_s,
    )


def run_vnd(
    instance: CarsInstance,
    solution: Solution,
    *,
    neighborhoods: tuple[str, ...] = DEFAULT_VND_NEIGHBORHOODS,
    local_search_passes: int = 1,
    max_evaluations: int | None = None,
    max_wall_time_s: float | None = None,
    adaptive_order: bool = False,
    scored_order: bool = False,
    score_decay: float = 0.75,
    initial_scores: tuple[tuple[str, float], ...] = (),
) -> VNDResult:
    """Run first-improvement VND over named local-search neighborhoods."""

    if max_evaluations is not None and max_evaluations < 1:
        raise ValueError("VND requires at least one objective evaluation")
    if max_wall_time_s is not None and max_wall_time_s < 0:
        raise ValueError("VND max_wall_time_s must be non-negative")
    if adaptive_order and scored_order:
        raise ValueError("VND order cannot be both adaptive and scored")
    if scored_order and not 0 <= score_decay <= 1:
        raise ValueError("VND score decay must be between 0 and 1")
    started = perf_counter()
    best = repair_solution(instance, solution)
    errors = validate_solution(instance, best)
    if errors:
        raise ValueError("; ".join(errors))
    best_cost = solution_cost(instance, best)
    initial_cost = best_cost
    evaluations = 1
    complete_evaluations = 1
    fixed_route_dp_calls = 0
    fixed_route_dp_states = 0
    fixed_route_dp_wall_s = 0.0
    fixed_route_dp_cpu_s = 0.0
    fixed_route_dp_objective_evaluations = 0
    improvements = 0
    restarts = 0
    improving_neighborhoods: list[str] = []
    neighborhood_order = neighborhoods
    neighborhood_scores = _score_map(neighborhoods, initial_scores)
    order_updates = 0
    index = 0
    budget_exhausted = _budget_exhausted(evaluations, max_evaluations) or _wall_time_exhausted(
        started,
        max_wall_time_s,
    )

    while index < len(neighborhood_order):
        if budget_exhausted:
            break
        if _wall_time_exhausted(started, max_wall_time_s):
            budget_exhausted = True
            break
        neighborhood = neighborhood_order[index]
        remaining = _remaining_budget(evaluations, max_evaluations)
        if remaining is not None and remaining < 1:
            budget_exhausted = True
            break
        result = run_local_search(
            instance,
            best,
            LocalSearchConfig(
                neighborhoods=(neighborhood,),
                passes=local_search_passes,
                max_evaluations=remaining,
                max_wall_time_s=_remaining_wall_time(started, max_wall_time_s),
            ),
        )
        evaluations += result.evaluations
        complete_evaluations += result.complete_evaluations
        fixed_route_dp_calls += result.fixed_route_dp_calls
        fixed_route_dp_states += result.fixed_route_dp_states
        fixed_route_dp_wall_s += result.fixed_route_dp_wall_s
        fixed_route_dp_cpu_s += result.fixed_route_dp_cpu_s
        fixed_route_dp_objective_evaluations += result.fixed_route_dp_objective_evaluations
        if result.budget_exhausted:
            budget_exhausted = True
        improvements += result.improvements
        previous_cost = best_cost
        if scored_order:
            _decay_scores(neighborhood_scores, score_decay)
        if result.cost < best_cost:
            best = result.solution
            best_cost = result.cost
            improving_neighborhoods.append(neighborhood)
            restarts += 1
            if adaptive_order:
                next_neighborhood_order = _adaptive_vnd_neighborhoods(neighborhood_order, (neighborhood,))
                if next_neighborhood_order != neighborhood_order:
                    order_updates += 1
                neighborhood_order = next_neighborhood_order
            if scored_order:
                reward = (previous_cost - result.cost) / max(1, result.evaluations)
                neighborhood_scores[neighborhood] += reward
                next_neighborhood_order = _scored_vnd_neighborhoods(neighborhood_order, neighborhood_scores)
                if next_neighborhood_order != neighborhood_order:
                    order_updates += 1
                neighborhood_order = next_neighborhood_order
            index = 0
        else:
            index += 1

    return VNDResult(
        solution=best,
        cost=best_cost,
        initial_cost=initial_cost,
        elapsed_s=perf_counter() - started,
        evaluations=evaluations,
        improvements=improvements,
        restarts=restarts,
        neighborhoods=neighborhood_order,
        improving_neighborhoods=tuple(improving_neighborhoods),
        order_updates=order_updates,
        neighborhood_scores=(
            _score_tuple(neighborhood_order, neighborhood_scores) if scored_order else ()
        ),
        budget_exhausted=budget_exhausted,
        complete_evaluations=complete_evaluations,
        fixed_route_dp_calls=fixed_route_dp_calls,
        fixed_route_dp_states=fixed_route_dp_states,
        fixed_route_dp_wall_s=fixed_route_dp_wall_s,
        fixed_route_dp_cpu_s=fixed_route_dp_cpu_s,
        fixed_route_dp_objective_evaluations=fixed_route_dp_objective_evaluations,
    )


def run_grasp_vnd(
    instance: CarsInstance,
    *,
    seed: int,
    config: GRASPVNDConfig | None = None,
) -> GRASPVNDResult:
    """Run a compact GRASP+VND heuristic."""

    config = config or GRASPVNDConfig()
    if config.max_evaluations is not None and config.max_evaluations < 1:
        raise ValueError("GRASP+VND requires at least one objective evaluation")
    if config.max_wall_time_s is not None and config.max_wall_time_s < 0:
        raise ValueError("GRASP+VND max_wall_time_s must be non-negative")
    order_modes = (config.randomize_vnd_order, config.adaptive_vnd_order, config.scored_vnd_order)
    if sum(1 for enabled in order_modes if enabled) > 1:
        raise ValueError("GRASP+VND VND order modes are mutually exclusive")
    if config.scored_vnd_order and not 0 <= config.vnd_score_decay <= 1:
        raise ValueError("GRASP+VND VND score decay must be between 0 and 1")
    _validate_construction_profile(config.construction_profile)
    rng = random.Random(seed)
    started = perf_counter()
    best_solution: Solution | None = None
    best_cost = float("inf")
    best_elapsed_s = 0.0
    evaluations = 0
    construction_evaluations = 0
    local_search_evaluations = 0
    complete_evaluations = 0
    fixed_route_dp_calls = 0
    fixed_route_dp_states = 0
    fixed_route_dp_wall_s = 0.0
    fixed_route_dp_cpu_s = 0.0
    fixed_route_dp_objective_evaluations = 0
    local_improvements = 0
    best_updates = 0
    construction_costs: list[float] = []
    iterations_completed = 0
    budget_exhausted = False
    adaptive_neighborhoods = config.neighborhoods
    vnd_order_updates = 0
    vnd_scores = _score_tuple(config.neighborhoods, _score_map(config.neighborhoods, ()))

    for _iteration in range(config.iterations):
        if _budget_exhausted(evaluations, config.max_evaluations) or (
            best_solution is not None and _wall_time_exhausted(started, config.max_wall_time_s)
        ):
            budget_exhausted = True
            break
        construction = _greedy_randomized_fixed_route_result(
            instance,
            rng,
            rcl_size=config.rcl_size,
            construction_profile=config.construction_profile,
            max_objective_evaluations=_remaining_budget(evaluations, config.max_evaluations),
            max_wall_time_s=_remaining_wall_time(started, config.max_wall_time_s),
        )
        constructed = construction.solution
        construction_costs.append(construction.cost)
        construction_evaluations += construction.objective_evaluations
        evaluations += construction.objective_evaluations
        fixed_route_dp_calls += 1
        fixed_route_dp_states += construction.states
        fixed_route_dp_wall_s += construction.elapsed_s
        fixed_route_dp_cpu_s += construction.cpu_s
        fixed_route_dp_objective_evaluations += construction.objective_evaluations
        if construction.cost < best_cost:
            best_solution = construction.solution
            best_cost = construction.cost
            best_elapsed_s = perf_counter() - started
            best_updates += 1
        if construction.budget_exhausted:
            budget_exhausted = True
            iterations_completed += 1
            break
        if _wall_time_exhausted(started, config.max_wall_time_s):
            budget_exhausted = True
            iterations_completed += 1
            break
        remaining = _remaining_budget(evaluations, config.max_evaluations)
        if remaining is not None and remaining < 1:
            budget_exhausted = True
            iterations_completed += 1
            break
        candidate = run_vnd(
            instance,
            constructed,
            neighborhoods=_vnd_neighborhoods(config, rng, adaptive_neighborhoods),
            local_search_passes=config.local_search_passes,
            max_evaluations=remaining,
            max_wall_time_s=_remaining_wall_time(started, config.max_wall_time_s),
            adaptive_order=config.adaptive_vnd_order,
            scored_order=config.scored_vnd_order,
            score_decay=config.vnd_score_decay,
            initial_scores=vnd_scores,
        )
        if config.adaptive_vnd_order:
            vnd_order_updates += candidate.order_updates
            adaptive_neighborhoods = candidate.neighborhoods
        if config.scored_vnd_order:
            vnd_order_updates += candidate.order_updates
            adaptive_neighborhoods = candidate.neighborhoods
            vnd_scores = candidate.neighborhood_scores
        evaluations += candidate.evaluations
        local_search_evaluations += candidate.evaluations
        complete_evaluations += candidate.complete_evaluations
        fixed_route_dp_calls += candidate.fixed_route_dp_calls
        fixed_route_dp_states += candidate.fixed_route_dp_states
        fixed_route_dp_wall_s += candidate.fixed_route_dp_wall_s
        fixed_route_dp_cpu_s += candidate.fixed_route_dp_cpu_s
        fixed_route_dp_objective_evaluations += candidate.fixed_route_dp_objective_evaluations
        if candidate.budget_exhausted:
            budget_exhausted = True
        local_improvements += candidate.improvements
        if candidate.cost < best_cost:
            best_solution = candidate.solution
            best_cost = candidate.cost
            best_elapsed_s = perf_counter() - started
            best_updates += 1
        iterations_completed += 1
        if budget_exhausted:
            break

    if best_solution is None:
        raise ValueError("GRASP+VND requires at least one iteration")
    errors = validate_solution(instance, best_solution)
    if errors:
        raise ValueError("; ".join(errors))

    return GRASPVNDResult(
        solution=best_solution,
        cost=best_cost,
        elapsed_s=perf_counter() - started,
        best_elapsed_s=best_elapsed_s,
        seed=seed,
        iterations=config.iterations,
        evaluations=evaluations,
        construction_evaluations=construction_evaluations,
        local_search_evaluations=local_search_evaluations,
        local_improvements=local_improvements,
        best_updates=best_updates,
        construction_best=min(construction_costs),
        construction_mean=sum(construction_costs) / len(construction_costs),
        iterations_completed=iterations_completed,
        budget_exhausted=budget_exhausted,
        vnd_order_updates=vnd_order_updates,
        final_vnd_neighborhoods=adaptive_neighborhoods,
        final_vnd_scores=vnd_scores if config.scored_vnd_order else (),
        complete_evaluations=complete_evaluations,
        fixed_route_dp_calls=fixed_route_dp_calls,
        fixed_route_dp_states=fixed_route_dp_states,
        fixed_route_dp_wall_s=fixed_route_dp_wall_s,
        fixed_route_dp_cpu_s=fixed_route_dp_cpu_s,
        fixed_route_dp_objective_evaluations=fixed_route_dp_objective_evaluations,
    )


def _budget_exhausted(evaluations: int, max_evaluations: int | None) -> bool:
    return max_evaluations is not None and evaluations >= max_evaluations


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


def _candidate_pickup_cars(instance: CarsInstance, city: int) -> tuple[int, ...]:
    available = tuple(sorted(instance.available_cars(city)))
    if available:
        return available
    return tuple(range(1, instance.n_cars + 1))


def _validate_construction_profile(profile: str) -> None:
    if profile not in CONSTRUCTION_PROFILES:
        raise ValueError(
            "unsupported GRASP construction profile "
            f"{profile!r}; expected one of {CONSTRUCTION_PROFILES}"
        )


def _construction_score(
    instance: CarsInstance,
    current: int,
    candidate: int,
    lookahead_targets: tuple[int, ...],
    profile: str,
) -> float:
    edge_score = _best_pickup_edge_cost(instance, current, (candidate,))
    if profile == DEFAULT_CONSTRUCTION_PROFILE:
        return edge_score
    if profile == PICKUP_LOOKAHEAD_CONSTRUCTION_PROFILE:
        return edge_score + _best_pickup_edge_cost(instance, candidate, lookahead_targets)
    if profile == SEGMENT_BOUNDARY_CONSTRUCTION_PROFILE:
        return _best_segment_boundary_transition_cost(
            instance,
            current,
            candidate,
            lookahead_targets,
        )
    if profile == CAR_AWARE_CONSTRUCTION_PROFILE:
        return _best_car_aware_transition_cost(
            instance,
            current,
            candidate,
            lookahead_targets,
        )
    _validate_construction_profile(profile)
    raise AssertionError("unreachable construction profile branch")


def _best_pickup_edge_cost(
    instance: CarsInstance,
    source: int,
    targets: tuple[int, ...],
) -> float:
    return min(
        instance.travel(car, source, target)
        for car in _candidate_pickup_cars(instance, source)
        for target in targets
    )


def _best_segment_boundary_transition_cost(
    instance: CarsInstance,
    current: int,
    candidate: int,
    targets: tuple[int, ...],
) -> float:
    current_cars = _candidate_pickup_cars(instance, current)
    candidate_cars = _candidate_pickup_cars(instance, candidate)
    best = min(
        instance.travel(car, current, candidate) + instance.travel(car, candidate, target)
        for car in current_cars
        for target in targets
    )
    if instance.can_return(candidate):
        best = min(
            best,
            min(
                instance.travel(car, current, candidate)
                + instance.return_cost(car, current, candidate)
                + instance.travel(next_car, candidate, target)
                for car in current_cars
                for next_car in candidate_cars
                for target in targets
            ),
        )
    return best


def _best_car_aware_transition_cost(
    instance: CarsInstance,
    current: int,
    candidate: int,
    targets: tuple[int, ...],
) -> float:
    current_cars = _candidate_pickup_cars(instance, current)
    candidate_cars = _candidate_pickup_cars(instance, candidate)
    best = float("inf")
    for target in targets:
        target_returnable = instance.can_return(target)
        for car in current_cars:
            edge_cost = instance.travel(car, current, candidate)
            continuation = edge_cost + instance.travel(car, candidate, target)
            if target_returnable:
                continuation += instance.return_cost(car, current, target)
            best = min(best, continuation)
            if instance.can_return(candidate):
                returned_at_candidate = edge_cost + instance.return_cost(car, current, candidate)
                for next_car in candidate_cars:
                    switched = returned_at_candidate + instance.travel(next_car, candidate, target)
                    if target_returnable:
                        switched += instance.return_cost(next_car, candidate, target)
                    best = min(best, switched)
    return best


def _vnd_neighborhoods(
    config: GRASPVNDConfig,
    rng: random.Random,
    adaptive_neighborhoods: tuple[str, ...],
) -> tuple[str, ...]:
    if config.adaptive_vnd_order or config.scored_vnd_order:
        return adaptive_neighborhoods
    if not config.randomize_vnd_order:
        return config.neighborhoods
    neighborhoods = list(config.neighborhoods)
    rng.shuffle(neighborhoods)
    return tuple(neighborhoods)


def _adaptive_vnd_neighborhoods(
    current: tuple[str, ...],
    improving_neighborhoods: tuple[str, ...],
) -> tuple[str, ...]:
    """Move recently improving neighborhoods to the front, preserving uniqueness."""

    if not improving_neighborhoods:
        return current
    promoted: list[str] = []
    for neighborhood in reversed(improving_neighborhoods):
        if neighborhood in current and neighborhood not in promoted:
            promoted.append(neighborhood)
    return tuple(promoted + [neighborhood for neighborhood in current if neighborhood not in promoted])


def _scored_vnd_neighborhoods(
    current: tuple[str, ...],
    scores: dict[str, float],
) -> tuple[str, ...]:
    positions = {neighborhood: index for index, neighborhood in enumerate(current)}
    return tuple(sorted(current, key=lambda neighborhood: (-scores.get(neighborhood, 0.0), positions[neighborhood])))


def _score_map(
    neighborhoods: tuple[str, ...],
    scores: tuple[tuple[str, float], ...],
) -> dict[str, float]:
    score_map = {neighborhood: 0.0 for neighborhood in neighborhoods}
    for neighborhood, score in scores:
        if neighborhood in score_map:
            score_map[neighborhood] = score
    return score_map


def _score_tuple(
    neighborhoods: tuple[str, ...],
    scores: dict[str, float],
) -> tuple[tuple[str, float], ...]:
    return tuple((neighborhood, scores.get(neighborhood, 0.0)) for neighborhood in neighborhoods)


def _decay_scores(scores: dict[str, float], decay: float) -> None:
    for neighborhood in scores:
        scores[neighborhood] *= decay
