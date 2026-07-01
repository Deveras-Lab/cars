"""Exact car/segment reoptimization for a fixed CaRS tour."""

from __future__ import annotations

from dataclasses import dataclass
from math import inf
from time import perf_counter, process_time

from .cars import CarsInstance, Solution, rental_segments, solution_cost, validate_solution


@dataclass(frozen=True)
class FixedRouteCarDPResult:
    """Result of exact car assignment for one fixed cyclic tour."""

    solution: Solution
    cost: float
    elapsed_s: float
    states: int
    start_city: int
    segments: int
    objective_evaluations: int
    budget_exhausted: bool = False
    cpu_s: float = 0.0


def optimize_cars_for_solution(
    instance: CarsInstance,
    solution: Solution,
    *,
    max_objective_evaluations: int | None = None,
    max_wall_time_s: float | None = None,
) -> FixedRouteCarDPResult:
    """Optimize car and segment choices while preserving the cyclic tour."""

    return optimize_cars_for_tour(
        instance,
        solution.tour,
        max_objective_evaluations=max_objective_evaluations,
        max_wall_time_s=max_wall_time_s,
    )


def optimize_cars_for_tour(
    instance: CarsInstance,
    tour: tuple[int, ...],
    *,
    max_objective_evaluations: int | None = None,
    max_wall_time_s: float | None = None,
) -> FixedRouteCarDPResult:
    """Find the best car assignment for a fixed cyclic tour.

    The route is treated as cyclic, so the returned representation may rotate
    the tour to start at a returnable city without changing the cycle.
    """

    if max_objective_evaluations is not None and max_objective_evaluations < 1:
        raise ValueError("fixed-route optimization requires at least one objective evaluation")
    if max_wall_time_s is not None and max_wall_time_s < 0:
        raise ValueError("fixed-route optimization max_wall_time_s must be non-negative")
    _validate_tour(instance, tour)
    started = perf_counter()
    cpu_started = process_time()
    deadline = None if max_wall_time_s is None else started + max_wall_time_s
    returnable_starts = [index for index, city in enumerate(tour) if instance.can_return(city)]
    if not returnable_starts:
        raise ValueError("fixed-route optimization requires at least one returnable city")

    best_solution: Solution | None = None
    best_cost = inf
    best_states = 0
    best_start_city = tour[returnable_starts[0]]
    objective_evaluations = 0
    budget_exhausted = False

    for start_index in returnable_starts:
        if _deadline_exhausted(deadline) and best_solution is not None:
            budget_exhausted = True
            break
        linear_tour = _rotate(tour, start_index)
        for car in range(1, instance.n_cars + 1):
            if not instance.can_pickup(car, linear_tour[0]):
                continue
            if _budget_exhausted(objective_evaluations, max_objective_evaluations) or (
                _deadline_exhausted(deadline) and best_solution is not None
            ):
                budget_exhausted = True
                break
            solution = Solution(linear_tour, tuple(car for _ in range(instance.n_cities)))
            objective_evaluations += 1
            cost = solution_cost(instance, solution)
            if cost < best_cost:
                best_solution = solution
                best_cost = cost
                best_start_city = linear_tour[0]
        if budget_exhausted:
            break

        for first_car in range(1, instance.n_cars + 1):
            if not instance.can_pickup(first_car, linear_tour[0]):
                continue
            if _budget_exhausted(objective_evaluations, max_objective_evaluations) or (
                _deadline_exhausted(deadline) and best_solution is not None
            ):
                budget_exhausted = True
                break
            candidate, states, time_exhausted = _optimize_multisegment_from_start(
                instance,
                linear_tour,
                first_car,
                deadline=deadline,
            )
            best_states += states
            if time_exhausted:
                budget_exhausted = True
            if candidate is None:
                if time_exhausted:
                    break
                continue
            if _budget_exhausted(objective_evaluations, max_objective_evaluations) or (
                _deadline_exhausted(deadline) and best_solution is not None
            ):
                budget_exhausted = True
                break
            objective_evaluations += 1
            cost = solution_cost(instance, candidate)
            if cost < best_cost:
                best_solution = candidate
                best_cost = cost
                best_start_city = candidate.tour[0]
        if budget_exhausted:
            break

    if best_solution is None:
        raise ValueError("no feasible fixed-route car assignment found")

    errors = validate_solution(instance, best_solution)
    if errors:
        raise ValueError("; ".join(errors))

    return FixedRouteCarDPResult(
        solution=best_solution,
        cost=best_cost,
        elapsed_s=perf_counter() - started,
        states=best_states,
        start_city=best_start_city,
        segments=len(rental_segments(best_solution)),
        objective_evaluations=objective_evaluations,
        budget_exhausted=budget_exhausted,
        cpu_s=process_time() - cpu_started,
    )


def _optimize_multisegment_from_start(
    instance: CarsInstance,
    linear_tour: tuple[int, ...],
    first_car: int,
    *,
    deadline: float | None = None,
) -> tuple[Solution | None, int, bool]:
    n = instance.n_cities
    cities = linear_tour + (linear_tour[0],)
    if not instance.can_pickup(first_car, cities[0]):
        return None, 0, False
    valid_ends = [position for position in range(1, n + 1) if position == n or instance.can_return(cities[position])]
    intermediate_ends = [position for position in valid_ends if position < n]
    if not intermediate_ends:
        return None, 0, False

    prefixes = _travel_prefixes(instance, cities)
    dp: dict[tuple[int, int], float] = {}
    pred: dict[tuple[int, int], tuple[int, int | None]] = {}
    states = 0

    for end in intermediate_ends:
        if _deadline_exhausted(deadline):
            return None, states, True
        state = (end, first_car)
        segment_cost = _segment_cost(instance, prefixes, cities, 0, end, first_car)
        if segment_cost >= inf:
            continue
        dp[state] = segment_cost
        pred[state] = (0, None)
        states += 1

    for start in range(1, n):
        if _deadline_exhausted(deadline):
            return None, states, True
        current_states = [(last_car, cost) for (position, last_car), cost in dp.items() if position == start]
        if not current_states:
            continue
        for last_car, cost in current_states:
            if _deadline_exhausted(deadline):
                return None, states, True
            for end in valid_ends:
                if end <= start:
                    continue
                for car in range(1, instance.n_cars + 1):
                    if _deadline_exhausted(deadline):
                        return None, states, True
                    if car == last_car:
                        continue
                    if end == n and car == first_car:
                        continue
                    if not instance.can_pickup(car, cities[start]):
                        continue
                    new_cost = cost + _segment_cost(instance, prefixes, cities, start, end, car)
                    state = (end, car)
                    states += 1
                    if new_cost < dp.get(state, inf):
                        dp[state] = new_cost
                        pred[state] = (start, last_car)

    terminal_states = [(state, cost) for state, cost in dp.items() if state[0] == n]
    if not terminal_states:
        return None, states, False

    (end, last_car), _cost = min(terminal_states, key=lambda item: item[1])
    segments: list[tuple[int, int, int]] = []
    state = (end, last_car)
    while True:
        start, previous_car = pred[state]
        position, car = state
        segments.append((start, position, car))
        if previous_car is None:
            break
        state = (start, previous_car)
    segments.reverse()

    cars = [0 for _ in range(n)]
    for start, end, car in segments:
        for index in range(start, end):
            cars[index] = car

    solution = Solution(linear_tour, tuple(cars))
    return solution, states, False


def _travel_prefixes(instance: CarsInstance, cities: tuple[int, ...]) -> dict[int, list[float]]:
    prefixes: dict[int, list[float]] = {}
    for car in range(1, instance.n_cars + 1):
        values = [0.0]
        for index in range(instance.n_cities):
            values.append(values[-1] + instance.travel(car, cities[index], cities[index + 1]))
        prefixes[car] = values
    return prefixes


def _segment_cost(
    instance: CarsInstance,
    prefixes: dict[int, list[float]],
    cities: tuple[int, ...],
    start: int,
    end: int,
    car: int,
) -> float:
    travel = prefixes[car][end] - prefixes[car][start]
    pickup = cities[start]
    dropoff = cities[end]
    if not instance.can_pickup(car, pickup):
        return inf
    if pickup == dropoff:
        return travel
    return travel + instance.return_cost(car, pickup, dropoff)


def _rotate(tour: tuple[int, ...], start_index: int) -> tuple[int, ...]:
    return tour[start_index:] + tour[:start_index]


def _validate_tour(instance: CarsInstance, tour: tuple[int, ...]) -> None:
    if len(tour) != instance.n_cities:
        raise ValueError(f"tour must contain {instance.n_cities} cities")
    expected = set(range(1, instance.n_cities + 1))
    if set(tour) != expected or len(set(tour)) != instance.n_cities:
        raise ValueError("tour must be a permutation of all 1-based city ids")


def _budget_exhausted(evaluations: int, max_objective_evaluations: int | None) -> bool:
    return max_objective_evaluations is not None and evaluations >= max_objective_evaluations


def _deadline_exhausted(deadline: float | None) -> bool:
    return deadline is not None and perf_counter() >= deadline
