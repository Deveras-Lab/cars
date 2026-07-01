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
CARS2018_CITY_ORDER_SWAP = "cars2018_city_order_swap"
CARS2018_CAR_COUNT_SHIFT = "cars2018_car_count_shift"
CARS2018_CAR_BLOCK_ORDER_SWAP = "cars2018_car_block_order_swap"

DEFAULT_NEIGHBORHOODS = (SEGMENT_REASSIGN, SWAP, TWO_OPT, RELOCATE)
ALL_NEIGHBORHOODS = DEFAULT_NEIGHBORHOODS + (
    TWO_OPT_SEGMENT_REOPT,
    SEGMENT_SPLIT_REASSIGN,
    EDGE_REASSIGN,
    FIXED_ROUTE_REOPT,
    CARS2018_CITY_ORDER_SWAP,
    CARS2018_CAR_COUNT_SHIFT,
    CARS2018_CAR_BLOCK_ORDER_SWAP,
)


@dataclass(frozen=True)
class MoveCandidate:
    """One candidate solution produced by a named neighborhood."""

    neighborhood: str
    solution: Solution
    objective_evaluations: int = 0
    budget_exhausted: bool = False
    fixed_route_dp_calls: int = 0
    fixed_route_dp_states: int = 0
    fixed_route_dp_wall_s: float = 0.0
    fixed_route_dp_cpu_s: float = 0.0
    fixed_route_dp_objective_evaluations: int = 0


@dataclass(frozen=True)
class LocalSearchConfig:
    """Configuration for deterministic first-improvement local search."""

    neighborhoods: tuple[str, ...] = DEFAULT_NEIGHBORHOODS
    passes: int = 1
    max_evaluations: int | None = None
    max_wall_time_s: float | None = None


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
    complete_evaluations: int = 0
    fixed_route_dp_calls: int = 0
    fixed_route_dp_states: int = 0
    fixed_route_dp_wall_s: float = 0.0
    fixed_route_dp_cpu_s: float = 0.0
    fixed_route_dp_objective_evaluations: int = 0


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
    fixed_route_max_wall_time_s: float | None = None,
) -> Iterable[MoveCandidate]:
    """Yield repaired move candidates for the selected neighborhoods."""

    def fixed_route_budget() -> int | None:
        return fixed_route_max_objective_evaluations

    def fixed_route_wall_time() -> float | None:
        return fixed_route_max_wall_time_s

    yield from _iter_neighbors(
        instance,
        solution,
        neighborhoods,
        fixed_route_budget=fixed_route_budget,
        fixed_route_wall_time=fixed_route_wall_time,
    )


def _iter_neighbors(
    instance: CarsInstance,
    solution: Solution,
    neighborhoods: Iterable[str],
    *,
    fixed_route_budget: Callable[[], int | None],
    fixed_route_wall_time: Callable[[], float | None],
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
                fixed_route_wall_time=fixed_route_wall_time,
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
                max_wall_time_s=fixed_route_wall_time(),
            )
            yield MoveCandidate(
                FIXED_ROUTE_REOPT,
                result.solution,
                result.objective_evaluations,
                result.budget_exhausted,
                fixed_route_dp_calls=1,
                fixed_route_dp_states=result.states,
                fixed_route_dp_wall_s=result.elapsed_s,
                fixed_route_dp_cpu_s=result.cpu_s,
                fixed_route_dp_objective_evaluations=result.objective_evaluations,
            )
        elif neighborhood == CARS2018_CITY_ORDER_SWAP:
            yield from _cars2018_city_order_swap_neighbors(instance, base)
        elif neighborhood == CARS2018_CAR_COUNT_SHIFT:
            yield from _cars2018_car_count_shift_neighbors(instance, base)
        elif neighborhood == CARS2018_CAR_BLOCK_ORDER_SWAP:
            yield from _cars2018_car_block_order_swap_neighbors(instance, base)


def run_local_search(
    instance: CarsInstance,
    solution: Solution,
    config: LocalSearchConfig | None = None,
) -> LocalSearchResult:
    """Run deterministic first-improvement local search."""

    config = config or LocalSearchConfig()
    if config.max_evaluations is not None and config.max_evaluations < 1:
        raise ValueError("local search requires at least one objective evaluation")
    if config.max_wall_time_s is not None and config.max_wall_time_s < 0:
        raise ValueError("local search max_wall_time_s must be non-negative")
    started = perf_counter()
    best = repair_solution(instance, solution)
    errors = validate_solution(instance, best)
    if errors:
        raise ValueError("; ".join(errors))

    initial_cost = solution_cost(instance, best)
    best_cost = initial_cost
    evaluations = 1
    complete_evaluations = 1
    fixed_route_dp_calls = 0
    fixed_route_dp_states = 0
    fixed_route_dp_wall_s = 0.0
    fixed_route_dp_cpu_s = 0.0
    fixed_route_dp_objective_evaluations = 0
    improvements = 0
    budget_exhausted = _budget_exhausted(evaluations, config.max_evaluations) or _wall_time_exhausted(
        started,
        config.max_wall_time_s,
    )

    for _pass in range(config.passes):
        if budget_exhausted:
            break
        improved = False
        for candidate in _iter_neighbors(
            instance,
            best,
            config.neighborhoods,
            fixed_route_budget=lambda: _fixed_route_budget(evaluations, config.max_evaluations),
            fixed_route_wall_time=lambda: _remaining_wall_time(started, config.max_wall_time_s),
        ):
            evaluations += candidate.objective_evaluations
            fixed_route_dp_calls += candidate.fixed_route_dp_calls
            fixed_route_dp_states += candidate.fixed_route_dp_states
            fixed_route_dp_wall_s += candidate.fixed_route_dp_wall_s
            fixed_route_dp_cpu_s += candidate.fixed_route_dp_cpu_s
            fixed_route_dp_objective_evaluations += candidate.fixed_route_dp_objective_evaluations
            if candidate.budget_exhausted:
                budget_exhausted = True
            if _wall_time_exhausted(started, config.max_wall_time_s):
                budget_exhausted = True
                break
            repaired = repair_solution(instance, candidate.solution)
            if validate_solution(instance, repaired):
                continue
            if _budget_exhausted(evaluations, config.max_evaluations):
                budget_exhausted = True
                break
            evaluations += 1
            complete_evaluations += 1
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
        complete_evaluations=complete_evaluations,
        fixed_route_dp_calls=fixed_route_dp_calls,
        fixed_route_dp_states=fixed_route_dp_states,
        fixed_route_dp_wall_s=fixed_route_dp_wall_s,
        fixed_route_dp_cpu_s=fixed_route_dp_cpu_s,
        fixed_route_dp_objective_evaluations=fixed_route_dp_objective_evaluations,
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


def _cars2018_city_order_swap_neighbors(instance: CarsInstance, solution: Solution) -> Iterable[MoveCandidate]:
    """C++ 2018 `funcBucaLocalTrocaOrdemDePercurso`: swap two route cities."""

    tour = list(solution.tour)
    cars = tuple(solution.cars)
    for i in range(instance.n_cities - 1):
        for j in range(i + 1, instance.n_cities):
            changed = tour[:]
            changed[i], changed[j] = changed[j], changed[i]
            yield MoveCandidate(CARS2018_CITY_ORDER_SWAP, Solution(tuple(changed), cars))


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
    fixed_route_wall_time: Callable[[], float | None],
) -> Iterable[MoveCandidate]:
    for candidate in _two_opt_neighbors(instance, solution):
        budget = fixed_route_budget()
        if budget is not None and budget < 1:
            break
        result = optimize_cars_for_solution(
            instance,
            candidate.solution,
            max_objective_evaluations=budget,
            max_wall_time_s=fixed_route_wall_time(),
        )
        yield MoveCandidate(
            TWO_OPT_SEGMENT_REOPT,
            result.solution,
            result.objective_evaluations,
            result.budget_exhausted,
            fixed_route_dp_calls=1,
            fixed_route_dp_states=result.states,
            fixed_route_dp_wall_s=result.elapsed_s,
            fixed_route_dp_cpu_s=result.cpu_s,
            fixed_route_dp_objective_evaluations=result.objective_evaluations,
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


def _cars2018_car_count_shift_neighbors(instance: CarsInstance, solution: Solution) -> Iterable[MoveCandidate]:
    """C++ 2018 `funcBuscaTrocaCarros`: shift one edge between car blocks."""

    tour, linear_indices, car_order, counts = _cars2018_segment_layout(solution)
    if len(counts) < 2:
        return
    for source in range(len(counts) - 1):
        if counts[source] <= 1:
            continue
        for target in range(source + 1, len(counts)):
            changed_counts = counts[:]
            changed_counts[source] -= 1
            changed_counts[target] += 1
            yield MoveCandidate(
                CARS2018_CAR_COUNT_SHIFT,
                _cars2018_solution_from_layout(
                    tour,
                    linear_indices,
                    car_order,
                    changed_counts,
                ),
            )


def _cars2018_car_block_order_swap_neighbors(instance: CarsInstance, solution: Solution) -> Iterable[MoveCandidate]:
    """C++ 2018 `funcBuscaTrocaOrdemDosCarros`: swap car ids between blocks."""

    tour, linear_indices, car_order, counts = _cars2018_segment_layout(solution)
    if len(car_order) < 2:
        return
    for i in range(len(car_order) - 1):
        for j in range(i + 1, len(car_order)):
            changed_order = car_order[:]
            changed_order[i], changed_order[j] = changed_order[j], changed_order[i]
            yield MoveCandidate(
                CARS2018_CAR_BLOCK_ORDER_SWAP,
                _cars2018_solution_from_layout(
                    tour,
                    linear_indices,
                    changed_order,
                    counts,
                ),
            )


def _cars2018_segment_layout(solution: Solution) -> tuple[list[int], list[int], list[int], list[int]]:
    tour = list(solution.tour)
    segments = rental_segments(solution)
    if not segments:
        return tour, [], [], []
    start_index = tour.index(segments[0].pickup_city)
    linear_indices = [(start_index + offset) % len(tour) for offset in range(len(tour))]
    return (
        tour,
        linear_indices,
        [segment.car for segment in segments],
        [segment.edge_count for segment in segments],
    )


def _cars2018_solution_from_layout(
    tour: list[int],
    linear_indices: list[int],
    car_order: list[int],
    counts: list[int],
) -> Solution:
    cars: list[int | None] = [None for _city in tour]
    cursor = 0
    for car, count in zip(car_order, counts):
        for _offset in range(count):
            cars[linear_indices[cursor]] = car
            cursor += 1
    if cursor != len(linear_indices) or any(car is None for car in cars):
        raise ValueError("invalid CARS2018 segment layout")
    return Solution(tuple(tour), tuple(int(car) for car in cars))


def _budget_exhausted(evaluations: int, max_evaluations: int | None) -> bool:
    return max_evaluations is not None and evaluations >= max_evaluations


def _fixed_route_budget(evaluations: int, max_evaluations: int | None) -> int | None:
    if max_evaluations is None:
        return None
    # Keep one evaluation available for the local-search candidate comparison.
    return max(0, max_evaluations - evaluations - 1)


def _wall_time_exhausted(started: float, max_wall_time_s: float | None) -> bool:
    return max_wall_time_s is not None and perf_counter() - started >= max_wall_time_s


def _remaining_wall_time(started: float, max_wall_time_s: float | None) -> float | None:
    if max_wall_time_s is None:
        return None
    return max(0.0, max_wall_time_s - (perf_counter() - started))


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
