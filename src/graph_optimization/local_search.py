"""Reusable local-search moves for CaRS research experiments."""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
from typing import Callable, Iterable

from .cars import CarsInstance, Solution, rental_segments, solution_cost, validate_solution
from .fixed_route import optimize_cars_for_solution


SWAP = "swap"
TWO_OPT = "two_opt"
TWO_OPT_SEGMENT_REOPT = "two_opt_segment_reopt"
RELOCATE = "relocate"
SEGMENT_REASSIGN = "segment_reassign"
SEGMENT_SPLIT_REASSIGN = "segment_split_reassign"
EDGE_REASSIGN = "edge_reassign"
FIXED_ROUTE_REOPT = "fixed_route_reopt"

DEFAULT_NEIGHBORHOODS = (SEGMENT_REASSIGN, SWAP, TWO_OPT, RELOCATE)
ALL_NEIGHBORHOODS = DEFAULT_NEIGHBORHOODS + (
    TWO_OPT_SEGMENT_REOPT,
    SEGMENT_SPLIT_REASSIGN,
    EDGE_REASSIGN,
    FIXED_ROUTE_REOPT,
)


@dataclass(frozen=True)
class MoveCandidate:
    """One candidate solution produced by a named neighborhood."""

    neighborhood: str
    solution: Solution
    objective_evaluations: int = 0
    budget_exhausted: bool = False


@dataclass(frozen=True)
class LocalSearchConfig:
    """Configuration for deterministic first-improvement local search."""

    neighborhoods: tuple[str, ...] = DEFAULT_NEIGHBORHOODS
    passes: int = 1
    max_evaluations: int | None = None


@dataclass(frozen=True)
class LocalSearchResult:
    """Summary of one local-search run."""

    solution: Solution
    cost: float
    initial_cost: float
    elapsed_s: float
    evaluations: int
    improvements: int
    neighborhoods: tuple[str, ...]
    budget_exhausted: bool = False


def sequential_solution(instance: CarsInstance, *, car: int = 1) -> Solution:
    """Return a deterministic feasible baseline solution when possible."""

    start_city = 1
    selected_car = _first_available_car(instance, start_city, preferred=car) or car
    return repair_solution(
        instance,
        Solution(
            tour=tuple(range(1, instance.n_cities + 1)),
            cars=tuple(selected_car for _ in range(instance.n_cities)),
        ),
    )


def repair_solution(instance: CarsInstance, solution: Solution) -> Solution:
    """Repair common representation errors without changing instance semantics."""

    tour = list(solution.tour)
    cars = list(solution.cars)

    if len(tour) != instance.n_cities:
        tour = list(range(1, instance.n_cities + 1))
    if len(cars) != instance.n_cities:
        cars = [1 for _ in range(instance.n_cities)]

    expected = set(range(1, instance.n_cities + 1))
    seen = set()
    missing = [city for city in range(1, instance.n_cities + 1) if city not in set(tour)]
    fixed_tour = []
    for city in tour:
        if city in seen or city not in expected:
            fixed_tour.append(missing.pop(0))
        else:
            fixed_tour.append(city)
            seen.add(city)
    tour = fixed_tour

    for index, car in enumerate(cars):
        if car < 1 or car > instance.n_cars:
            cars[index] = _first_available_car(instance, tour[index]) or 1

    changed = True
    while changed:
        changed = False
        for index, city in enumerate(tour):
            previous = (index - 1) % len(cars)
            if cars[previous] != cars[index] and not instance.can_return(city):
                cars[index] = cars[previous]
                changed = True

    tour, cars = _repair_single_segment_start(instance, tour, cars)
    cars = _repair_segment_pickup_availability(instance, tour, cars)
    tour, cars = _repair_single_segment_start(instance, tour, cars)

    return Solution(tuple(tour), tuple(cars))


def iter_neighbors(
    instance: CarsInstance,
    solution: Solution,
    neighborhoods: Iterable[str] = DEFAULT_NEIGHBORHOODS,
    *,
    fixed_route_max_objective_evaluations: int | None = None,
) -> Iterable[MoveCandidate]:
    """Yield repaired move candidates for the selected neighborhoods."""

    def fixed_route_budget() -> int | None:
        return fixed_route_max_objective_evaluations

    yield from _iter_neighbors(
        instance,
        solution,
        neighborhoods,
        fixed_route_budget=fixed_route_budget,
    )


def _iter_neighbors(
    instance: CarsInstance,
    solution: Solution,
    neighborhoods: Iterable[str],
    *,
    fixed_route_budget: Callable[[], int | None],
) -> Iterable[MoveCandidate]:
    """Yield candidates, asking for expensive-neighborhood budget lazily."""

    requested = tuple(neighborhoods)
    unknown = sorted(set(requested) - set(ALL_NEIGHBORHOODS))
    if unknown:
        raise ValueError(f"unknown neighborhoods: {', '.join(unknown)}")

    base = repair_solution(instance, solution)
    for neighborhood in requested:
        if neighborhood == SEGMENT_REASSIGN:
            yield from _segment_reassign_neighbors(instance, base)
        elif neighborhood == SEGMENT_SPLIT_REASSIGN:
            yield from _segment_split_reassign_neighbors(instance, base)
        elif neighborhood == SWAP:
            yield from _swap_neighbors(instance, base)
        elif neighborhood == TWO_OPT:
            yield from _two_opt_neighbors(instance, base)
        elif neighborhood == TWO_OPT_SEGMENT_REOPT:
            budget = fixed_route_budget()
            if budget is not None and budget < 1:
                continue
            yield from _two_opt_segment_reopt_neighbors(
                instance,
                base,
                fixed_route_budget=fixed_route_budget,
            )
        elif neighborhood == RELOCATE:
            yield from _relocate_neighbors(instance, base)
        elif neighborhood == EDGE_REASSIGN:
            yield from _edge_reassign_neighbors(instance, base)
        elif neighborhood == FIXED_ROUTE_REOPT:
            budget = fixed_route_budget()
            if budget is not None and budget < 1:
                continue
            result = optimize_cars_for_solution(
                instance,
                base,
                max_objective_evaluations=budget,
            )
            yield MoveCandidate(
                FIXED_ROUTE_REOPT,
                result.solution,
                result.objective_evaluations,
                result.budget_exhausted,
            )


def run_local_search(
    instance: CarsInstance,
    solution: Solution,
    config: LocalSearchConfig | None = None,
) -> LocalSearchResult:
    """Run deterministic first-improvement local search."""

    config = config or LocalSearchConfig()
    if config.max_evaluations is not None and config.max_evaluations < 1:
        raise ValueError("local search requires at least one objective evaluation")
    started = perf_counter()
    best = repair_solution(instance, solution)
    errors = validate_solution(instance, best)
    if errors:
        raise ValueError("; ".join(errors))

    initial_cost = solution_cost(instance, best)
    best_cost = initial_cost
    evaluations = 1
    improvements = 0
    budget_exhausted = _budget_exhausted(evaluations, config.max_evaluations)

    for _pass in range(config.passes):
        if budget_exhausted:
            break
        improved = False
        for candidate in _iter_neighbors(
            instance,
            best,
            config.neighborhoods,
            fixed_route_budget=lambda: _fixed_route_budget(evaluations, config.max_evaluations),
        ):
            evaluations += candidate.objective_evaluations
            if candidate.budget_exhausted:
                budget_exhausted = True
            repaired = repair_solution(instance, candidate.solution)
            if validate_solution(instance, repaired):
                continue
            if _budget_exhausted(evaluations, config.max_evaluations):
                budget_exhausted = True
                break
            evaluations += 1
            cost = solution_cost(instance, repaired)
            if cost < best_cost:
                best = repaired
                best_cost = cost
                improvements += 1
                improved = True
                break
        if budget_exhausted:
            break
        if not improved:
            break

    return LocalSearchResult(
        solution=best,
        cost=best_cost,
        initial_cost=initial_cost,
        elapsed_s=perf_counter() - started,
        evaluations=evaluations,
        improvements=improvements,
        neighborhoods=tuple(config.neighborhoods),
        budget_exhausted=budget_exhausted,
    )


def _segment_reassign_neighbors(instance: CarsInstance, solution: Solution) -> Iterable[MoveCandidate]:
    tour = list(solution.tour)
    cars = list(solution.cars)
    for segment in rental_segments(solution):
        start_index = tour.index(segment.pickup_city)
        indices = [(start_index + offset) % len(cars) for offset in range(segment.edge_count)]
        for new_car in range(1, instance.n_cars + 1):
            if new_car == segment.car:
                continue
            if not instance.can_pickup(new_car, segment.pickup_city):
                continue
            changed = cars[:]
            for index in indices:
                changed[index] = new_car
            yield MoveCandidate(SEGMENT_REASSIGN, Solution(tuple(tour), tuple(changed)))


def _segment_split_reassign_neighbors(instance: CarsInstance, solution: Solution) -> Iterable[MoveCandidate]:
    tour = list(solution.tour)
    cars = list(solution.cars)
    for segment in rental_segments(solution):
        if segment.edge_count < 2:
            continue
        start_index = tour.index(segment.pickup_city)
        for split_offset in range(1, segment.edge_count):
            split_index = (start_index + split_offset) % len(cars)
            split_city = tour[split_index]
            if not instance.can_return(split_city):
                continue
            for new_car in range(1, instance.n_cars + 1):
                if new_car == segment.car:
                    continue
                if not instance.can_pickup(new_car, split_city):
                    continue
                changed = cars[:]
                for offset in range(split_offset, segment.edge_count):
                    changed[(start_index + offset) % len(cars)] = new_car
                yield MoveCandidate(SEGMENT_SPLIT_REASSIGN, Solution(tuple(tour), tuple(changed)))


def _swap_neighbors(instance: CarsInstance, solution: Solution) -> Iterable[MoveCandidate]:
    tour = list(solution.tour)
    cars = tuple(solution.cars)
    for i in range(instance.n_cities - 1):
        for j in range(i + 1, instance.n_cities):
            changed = tour[:]
            changed[i], changed[j] = changed[j], changed[i]
            yield MoveCandidate(SWAP, Solution(tuple(changed), cars))


def _two_opt_neighbors(instance: CarsInstance, solution: Solution) -> Iterable[MoveCandidate]:
    tour = list(solution.tour)
    cars = tuple(solution.cars)
    for i in range(instance.n_cities - 2):
        for j in range(i + 2, instance.n_cities):
            changed = tour[: i + 1] + list(reversed(tour[i + 1 : j + 1])) + tour[j + 1 :]
            yield MoveCandidate(TWO_OPT, Solution(tuple(changed), cars))


def _two_opt_segment_reopt_neighbors(
    instance: CarsInstance,
    solution: Solution,
    *,
    fixed_route_budget: Callable[[], int | None],
) -> Iterable[MoveCandidate]:
    for candidate in _two_opt_neighbors(instance, solution):
        budget = fixed_route_budget()
        if budget is not None and budget < 1:
            break
        result = optimize_cars_for_solution(
            instance,
            candidate.solution,
            max_objective_evaluations=budget,
        )
        yield MoveCandidate(
            TWO_OPT_SEGMENT_REOPT,
            result.solution,
            result.objective_evaluations,
            result.budget_exhausted,
        )


def _relocate_neighbors(instance: CarsInstance, solution: Solution) -> Iterable[MoveCandidate]:
    tour = list(solution.tour)
    cars = tuple(solution.cars)
    for source in range(instance.n_cities):
        for target in range(instance.n_cities):
            if source == target:
                continue
            changed = tour[:]
            city = changed.pop(source)
            changed.insert(target, city)
            yield MoveCandidate(RELOCATE, Solution(tuple(changed), cars))


def _edge_reassign_neighbors(instance: CarsInstance, solution: Solution) -> Iterable[MoveCandidate]:
    tour = tuple(solution.tour)
    cars = list(solution.cars)
    for index, current_car in enumerate(cars):
        source = tour[index]
        for new_car in range(1, instance.n_cars + 1):
            if new_car == current_car:
                continue
            if not instance.can_pickup(new_car, source):
                continue
            changed = cars[:]
            changed[index] = new_car
            yield MoveCandidate(EDGE_REASSIGN, Solution(tour, tuple(changed)))


def _budget_exhausted(evaluations: int, max_evaluations: int | None) -> bool:
    return max_evaluations is not None and evaluations >= max_evaluations


def _fixed_route_budget(evaluations: int, max_evaluations: int | None) -> int | None:
    if max_evaluations is None:
        return None
    # Keep one evaluation available for the local-search candidate comparison.
    return max(0, max_evaluations - evaluations - 1)


def _repair_single_segment_start(
    instance: CarsInstance,
    tour: list[int],
    cars: list[int],
) -> tuple[list[int], list[int]]:
    if not cars or not all(car == cars[0] for car in cars):
        return tour, cars

    car = cars[0]
    if _valid_car(instance, car) and instance.can_return(tour[0]) and instance.can_pickup(car, tour[0]):
        return tour, cars

    if _valid_car(instance, car):
        for index, city in enumerate(tour):
            if instance.can_return(city) and instance.can_pickup(car, city):
                return _rotate(tour, index), _rotate(cars, index)

    for index, city in enumerate(tour):
        if not instance.can_return(city):
            continue
        replacement = _first_available_car(instance, city)
        if replacement is not None:
            return _rotate(tour, index), [replacement for _ in cars]

    return tour, cars


def _repair_segment_pickup_availability(
    instance: CarsInstance,
    tour: list[int],
    cars: list[int],
) -> list[int]:
    max_passes = max(1, instance.n_cities * max(1, instance.n_cars))
    for _pass in range(max_passes):
        changed = False
        solution = Solution(tuple(tour), tuple(cars))
        for segment in rental_segments(solution):
            if instance.can_pickup(segment.car, segment.pickup_city):
                continue
            replacement = _first_available_car(instance, segment.pickup_city)
            if replacement is None:
                continue
            start_index = tour.index(segment.pickup_city)
            for offset in range(segment.edge_count):
                cars[(start_index + offset) % len(cars)] = replacement
            changed = True
            break
        if not changed:
            break
    return cars


def _first_available_car(
    instance: CarsInstance,
    city: int,
    *,
    preferred: int | None = None,
) -> int | None:
    if preferred is not None and _valid_car(instance, preferred) and instance.can_pickup(preferred, city):
        return preferred
    available = sorted(instance.available_cars(city))
    return available[0] if available else None


def _valid_car(instance: CarsInstance, car: int) -> bool:
    return 1 <= car <= instance.n_cars


def _rotate(values: list[int], start_index: int) -> list[int]:
    return values[start_index:] + values[:start_index]
