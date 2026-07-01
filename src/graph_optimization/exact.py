"""Exact dynamic-programming solver for small CaRS-variant instances.

This is not the GLPK model from the paper. It is a direct solver for the same
interpreted variant and is intended for smoke checks on small instances.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import permutations, product
from math import inf
from time import perf_counter
from typing import Sequence

from .cars import CarsInstance, Solution, canonicalize_solution, solution_cost, validate_solution


StateKey = tuple[int, int, int, int, int, bool]


@dataclass(frozen=True)
class ExactResult:
    cost: float
    elapsed_s: float
    states: int


@dataclass(frozen=True)
class ExactSolutionResult:
    cost: float
    elapsed_s: float
    states: int
    solution: Solution | None


@dataclass(frozen=True)
class BruteForceResult:
    cost: float
    elapsed_s: float
    enumerated_solutions: int
    solution: Solution


@dataclass(frozen=True)
class _Parent:
    previous: StateKey
    edge_car: int


def solve_exact_dp(instance: CarsInstance, *, max_states: int = 2_000_000) -> ExactResult:
    result = _solve_exact_dp(
        instance,
        max_states=max_states,
        capture_solution=False,
        initial_solution=None,
    )
    return ExactResult(result.cost, result.elapsed_s, result.states)


def solve_exact_dp_with_solution(
    instance: CarsInstance,
    *,
    max_states: int = 2_000_000,
    initial_solution: Solution | None = None,
) -> ExactSolutionResult:
    return _solve_exact_dp(
        instance,
        max_states=max_states,
        capture_solution=True,
        initial_solution=initial_solution,
    )


def solve_exact_bruteforce(
    instance: CarsInstance,
    *,
    max_enumerated_solutions: int = 10_000_000,
) -> BruteForceResult:
    """Enumerate tours and car assignments for small instances.

    Rotations are removed by fixing city 1 as the first represented city. The
    evaluator remains the common corrected evaluator; this function does not
    duplicate objective logic.
    """

    if instance.n_cities > 9:
        raise ValueError("brute force supports at most 9 cities")
    if max_enumerated_solutions < 1:
        raise ValueError("max_enumerated_solutions must be at least 1")

    started = perf_counter()
    best_cost = inf
    best_solution: Solution | None = None
    enumerated = 0
    cities = tuple(range(1, instance.n_cities + 1))
    car_ids = tuple(range(1, instance.n_cars + 1))

    for tail in permutations(cities[1:]):
        tour = (1,) + tail
        for cars in product(car_ids, repeat=instance.n_cities):
            enumerated += 1
            if enumerated > max_enumerated_solutions:
                raise RuntimeError(
                    f"brute force exceeded max_enumerated_solutions={max_enumerated_solutions}"
                )
            candidate = Solution(tour=tour, cars=tuple(cars))
            if validate_solution(instance, candidate):
                continue
            cost = solution_cost(instance, candidate)
            if cost < best_cost:
                best_cost = cost
                best_solution = canonicalize_solution(candidate)

    if best_solution is None:
        raise RuntimeError("no feasible brute-force solution found")

    return BruteForceResult(
        cost=best_cost,
        elapsed_s=perf_counter() - started,
        enumerated_solutions=enumerated,
        solution=best_solution,
    )


def _solve_exact_dp(
    instance: CarsInstance,
    *,
    max_states: int,
    capture_solution: bool,
    initial_solution: Solution | None,
) -> ExactSolutionResult:
    started = perf_counter()
    incumbent = _best_initial_solution(instance, initial_solution=initial_solution)
    if incumbent is None:
        best = inf
        best_solution: Solution | None = None
    else:
        best = solution_cost(instance, incumbent)
        best_solution = incumbent if capture_solution else None
    pruning_enabled = _has_nonnegative_costs(instance)
    min_return_by_car_pickup_mask: list[list[list[float]]] | None = None
    if pruning_enabled:
        min_return_by_car_pickup_mask = _minimum_return_cost_by_car_pickup_and_mask(instance)
    total_states = 0
    all_mask = (1 << instance.n_cities) - 1

    for start in sorted(instance.returnable_cities or frozenset()):
        start_bit = 1 << (start - 1)
        completion_travel_lower_bound = (
            _minimum_completion_travel_by_last_and_mask(instance, start=start)
            if pruning_enabled
            else None
        )
        states: dict[StateKey, float] = {}
        parents: dict[StateKey, _Parent] = {}
        for car in sorted(instance.available_cars(start)):
            states[(start_bit, start, car, start, car, False)] = 0.0

        for _depth in range(1, instance.n_cities):
            next_states: dict[StateKey, float] = {}
            for (mask, last, car, pickup, start_car, switched), cost in states.items():
                if pruning_enabled and cost >= best:
                    continue
                if completion_travel_lower_bound is not None:
                    future_lower_bound = completion_travel_lower_bound[last][mask]
                    if min_return_by_car_pickup_mask is not None:
                        future_lower_bound += _current_rental_return_lower_bound(
                            instance,
                            min_return_by_car_pickup_mask,
                            mask=mask,
                            last=last,
                            car=car,
                            pickup=pickup,
                            start_bit=start_bit,
                            all_mask=all_mask,
                        )
                    if cost + future_lower_bound >= best:
                        continue
                remaining = [city for city in range(1, instance.n_cities + 1) if not mask & (1 << (city - 1))]
                for city in remaining:
                    new_mask = mask | (1 << (city - 1))
                    same_key = (new_mask, city, car, pickup, start_car, switched)
                    same_cost = cost + instance.travel(car, last, city)
                    if (
                        _can_still_improve(same_cost, best, pruning_enabled=pruning_enabled)
                        and same_cost < next_states.get(same_key, inf)
                    ):
                        next_states[same_key] = same_cost
                        if capture_solution:
                            parents[same_key] = _Parent(
                                previous=(mask, last, car, pickup, start_car, switched),
                                edge_car=car,
                            )

                    if instance.can_return(last) and mask != start_bit:
                        close_cost = cost + instance.return_cost(car, pickup, last)
                        for new_car in sorted(instance.available_cars(last)):
                            if new_car == car:
                                continue
                            switch_key = (new_mask, city, new_car, last, start_car, True)
                            switch_cost = close_cost + instance.travel(new_car, last, city)
                            if (
                                _can_still_improve(switch_cost, best, pruning_enabled=pruning_enabled)
                                and switch_cost < next_states.get(switch_key, inf)
                            ):
                                next_states[switch_key] = switch_cost
                                if capture_solution:
                                    parents[switch_key] = _Parent(
                                        previous=(mask, last, car, pickup, start_car, switched),
                                        edge_car=new_car,
                                    )

            total_states += len(next_states)
            next_states = _prune_pickup_dominated_states(instance, next_states)
            if total_states > max_states:
                raise RuntimeError(f"exact DP exceeded max_states={max_states}")
            states = next_states

        for (mask, last, car, pickup, start_car, switched), cost in states.items():
            if mask != all_mask:
                continue
            # If switches happened and the current car equals the first edge's
            # car, closing with the same car would create an unrepresentable
            # boundary at the root. Maximal cyclic same-car segments would
            # merge those two runs across the representation boundary.
            if not (switched and car == start_car):
                total = cost + instance.travel(car, last, start) + instance.return_cost(car, pickup, start)
                if total < best:
                    best = total
                    if capture_solution:
                        best_solution = _reconstruct_solution(
                            final_state=(mask, last, car, pickup, start_car, switched),
                            parents=parents,
                            final_edge_car=car,
                        )

            if instance.can_return(last):
                closed_current = cost + instance.return_cost(car, pickup, last)
                for final_edge_car in sorted(instance.available_cars(last)):
                    if final_edge_car == car:
                        continue
                    if switched and final_edge_car == start_car:
                        continue
                    switched_total = (
                        closed_current
                        + instance.travel(final_edge_car, last, start)
                        + instance.return_cost(final_edge_car, last, start)
                    )
                    if switched_total < best:
                        best = switched_total
                        if capture_solution:
                            best_solution = _reconstruct_solution(
                                final_state=(mask, last, car, pickup, start_car, switched),
                                parents=parents,
                                final_edge_car=final_edge_car,
                            )

    if best == inf:
        raise RuntimeError("no feasible exact solution found")

    if best_solution is not None:
        best_solution = canonicalize_solution(best_solution)

    return ExactSolutionResult(best, perf_counter() - started, total_states, best_solution)


def _best_initial_solution(
    instance: CarsInstance,
    *,
    initial_solution: Solution | None,
) -> Solution | None:
    generated = _initial_feasible_solution(instance)
    if initial_solution is None:
        return generated
    errors = validate_solution(instance, initial_solution)
    if errors:
        raise ValueError("initial_solution is infeasible: " + "; ".join(errors))
    checked = canonicalize_solution(initial_solution)
    if generated is None:
        return checked
    if solution_cost(instance, checked) < solution_cost(instance, generated):
        return checked
    return generated


def _initial_feasible_solution(instance: CarsInstance) -> Solution | None:
    best_cost = inf
    best_solution: Solution | None = None
    for start in sorted(instance.returnable_cities or frozenset()):
        for car in sorted(instance.available_cars(start)):
            candidates = [
                _nearest_neighbor_single_car_solution(instance, start=start, car=car),
                _nearest_neighbor_switching_solution(instance, start=start, car=car),
            ]
            for solution in candidates:
                if solution is None or validate_solution(instance, solution):
                    continue
                cost = solution_cost(instance, solution)
                if cost < best_cost:
                    best_cost = cost
                    best_solution = canonicalize_solution(solution)
    return best_solution


def _nearest_neighbor_single_car_solution(instance: CarsInstance, *, start: int, car: int) -> Solution:
    unvisited = set(range(1, instance.n_cities + 1))
    unvisited.remove(start)
    tour = [start]
    last = start
    while unvisited:
        city = min(unvisited, key=lambda candidate: (instance.travel(car, last, candidate), candidate))
        tour.append(city)
        unvisited.remove(city)
        last = city
    return Solution(tour=tuple(tour), cars=(car,) * instance.n_cities)


def _nearest_neighbor_switching_solution(
    instance: CarsInstance,
    *,
    start: int,
    car: int,
) -> Solution | None:
    unvisited = set(range(1, instance.n_cities + 1))
    unvisited.remove(start)
    tour = [start]
    cars: list[int] = []
    last = start
    current_car = car
    pickup = start

    while unvisited:
        candidates: list[tuple[float, int, int, int]] = []
        for city in sorted(unvisited):
            candidates.append((
                instance.travel(current_car, last, city),
                city,
                current_car,
                pickup,
            ))
            if len(tour) > 1 and instance.can_return(last):
                close_cost = instance.return_cost(current_car, pickup, last)
                for new_car in sorted(instance.available_cars(last)):
                    if new_car == current_car:
                        continue
                    candidates.append((
                        close_cost + instance.travel(new_car, last, city),
                        city,
                        new_car,
                        last,
                    ))
        if not candidates:
            return None
        _, city, current_car, pickup = min(candidates)
        cars.append(current_car)
        tour.append(city)
        unvisited.remove(city)
        last = city

    return _best_valid_closure(instance, tour=tour, cars=cars, current_car=current_car)


def _best_valid_closure(
    instance: CarsInstance,
    *,
    tour: list[int],
    cars: list[int],
    current_car: int,
) -> Solution | None:
    candidates = [Solution(tour=tuple(tour), cars=tuple(cars + [current_car]))]
    last = tour[-1]
    if instance.can_return(last):
        for final_car in sorted(instance.available_cars(last)):
            if final_car != current_car:
                candidates.append(Solution(tour=tuple(tour), cars=tuple(cars + [final_car])))

    best_cost = inf
    best_solution: Solution | None = None
    for solution in candidates:
        if validate_solution(instance, solution):
            continue
        cost = solution_cost(instance, solution)
        if cost < best_cost:
            best_cost = cost
            best_solution = canonicalize_solution(solution)
    return best_solution


def _prune_pickup_dominated_states(
    instance: CarsInstance,
    states: dict[StateKey, float],
) -> dict[StateKey, float]:
    if len(states) < 2:
        return states

    grouped: dict[tuple[int, int, int, int, bool], list[tuple[StateKey, float]]] = {}
    for key, cost in states.items():
        mask, last, car, _pickup, start_car, switched = key
        grouped.setdefault((mask, last, car, start_car, switched), []).append((key, cost))

    returnable_cities = tuple(sorted(instance.returnable_cities or frozenset()))
    if not returnable_cities:
        return states

    kept = dict(states)
    for entries in grouped.values():
        if len(entries) < 2:
            continue
        signatures: list[tuple[StateKey, tuple[float, ...]]] = []
        for key, cost in entries:
            _mask, _last, car, pickup, _start_car, _switched = key
            signatures.append((
                key,
                tuple(cost + instance.return_cost(car, pickup, city) for city in returnable_cities),
            ))

        for key, signature in signatures:
            dominated = False
            for other_key, other_signature in signatures:
                if other_key == key:
                    continue
                if all(other <= current for other, current in zip(other_signature, signature)):
                    if any(other < current for other, current in zip(other_signature, signature)) or other_key < key:
                        dominated = True
                        break
            if dominated:
                kept.pop(key, None)
    return kept


def _has_nonnegative_costs(instance: CarsInstance) -> bool:
    for matrices in (instance.travel_cost, instance.return_fee or {}):
        for matrix in matrices.values():
            for row in matrix:
                if any(value < 0 for value in row):
                    return False
    return True


def _can_still_improve(cost: float, best: float, *, pruning_enabled: bool) -> bool:
    return not pruning_enabled or cost < best


def _minimum_outgoing_travel_by_city_and_mask(instance: CarsInstance) -> list[list[float]]:
    mask_count = 1 << instance.n_cities
    result: list[list[float]] = [[inf] * mask_count for _ in range(instance.n_cities + 1)]
    for city in range(1, instance.n_cities + 1):
        target_cost = [inf] * mask_count
        for target in range(1, instance.n_cities + 1):
            if target == city:
                continue
            target_cost[1 << (target - 1)] = min(
                instance.travel(car, city, target)
                for car in range(1, instance.n_cars + 1)
            )
        for mask in range(1, mask_count):
            low_bit = mask & -mask
            previous = mask ^ low_bit
            result[city][mask] = min(result[city][previous], target_cost[low_bit])
    return result


def _minimum_incoming_travel_by_city_and_mask(instance: CarsInstance) -> list[list[float]]:
    mask_count = 1 << instance.n_cities
    result: list[list[float]] = [[inf] * mask_count for _ in range(instance.n_cities + 1)]
    for city in range(1, instance.n_cities + 1):
        source_cost = [inf] * mask_count
        for source in range(1, instance.n_cities + 1):
            if source == city:
                continue
            source_cost[1 << (source - 1)] = min(
                instance.travel(car, source, city)
                for car in range(1, instance.n_cars + 1)
            )
        for mask in range(1, mask_count):
            low_bit = mask & -mask
            previous = mask ^ low_bit
            result[city][mask] = min(result[city][previous], source_cost[low_bit])
    return result


def _minimum_completion_travel_by_last_and_mask(
    instance: CarsInstance,
    *,
    start: int,
) -> list[list[float]]:
    """Relaxed Held-Karp completion cost using the cheapest car per travel edge.

    For a partial DP state represented by `(mask, last)`, this gives the
    minimum travel-only cost to visit every unvisited city once and return to
    `start`. It ignores car-continuity, availability, and return fees, so it is
    admissible as a lower bound for nonnegative CaRS instances.
    """

    mask_count = 1 << instance.n_cities
    all_mask = mask_count - 1
    min_travel = [[inf] * (instance.n_cities + 1) for _ in range(instance.n_cities + 1)]
    for source in range(1, instance.n_cities + 1):
        for target in range(1, instance.n_cities + 1):
            if source == target:
                continue
            min_travel[source][target] = min(
                instance.travel(car, source, target)
                for car in range(1, instance.n_cars + 1)
            )

    result: list[list[float]] = [[inf] * mask_count for _ in range(instance.n_cities + 1)]
    for last in range(1, instance.n_cities + 1):
        result[last][all_mask] = min_travel[last][start]

    for mask in range(all_mask - 1, -1, -1):
        remaining_mask = all_mask ^ mask
        if not remaining_mask:
            continue
        for last in range(1, instance.n_cities + 1):
            if not mask & (1 << (last - 1)):
                continue
            best_completion = inf
            pending = remaining_mask
            while pending:
                bit = pending & -pending
                city = bit.bit_length()
                candidate = min_travel[last][city] + result[city][mask | bit]
                if candidate < best_completion:
                    best_completion = candidate
                pending ^= bit
            result[last][mask] = best_completion
    return result


def _minimum_return_cost_by_car_pickup_and_mask(instance: CarsInstance) -> list[list[list[float]]]:
    mask_count = 1 << instance.n_cities
    result = [
        [[inf] * mask_count for _pickup in range(instance.n_cities + 1)]
        for _car in range(instance.n_cars + 1)
    ]
    returnable = instance.returnable_cities or frozenset()
    for car in range(1, instance.n_cars + 1):
        for pickup in range(1, instance.n_cities + 1):
            target_cost = [inf] * mask_count
            for dropoff in returnable:
                target_cost[1 << (dropoff - 1)] = instance.return_cost(car, pickup, dropoff)
            for mask in range(1, mask_count):
                low_bit = mask & -mask
                previous = mask ^ low_bit
                result[car][pickup][mask] = min(result[car][pickup][previous], target_cost[low_bit])
    return result


def _future_travel_lower_bound(
    min_outgoing_by_city_mask: Sequence[Sequence[float]],
    min_incoming_by_city_mask: Sequence[Sequence[float]] | None = None,
    *,
    mask: int,
    last: int,
    start_bit: int,
    all_mask: int,
) -> float:
    remaining_mask = all_mask ^ mask
    target_mask = remaining_mask | start_bit
    departure_mask = remaining_mask | (1 << (last - 1))
    outgoing_lower_bound = 0.0
    pending_departures = departure_mask
    while pending_departures:
        bit = pending_departures & -pending_departures
        city = bit.bit_length()
        outgoing_lower_bound += min_outgoing_by_city_mask[city][target_mask]
        pending_departures ^= bit
    if min_incoming_by_city_mask is None:
        return outgoing_lower_bound

    incoming_lower_bound = 0.0
    pending_targets = target_mask
    while pending_targets:
        bit = pending_targets & -pending_targets
        city = bit.bit_length()
        incoming_lower_bound += min_incoming_by_city_mask[city][departure_mask]
        pending_targets ^= bit
    return max(outgoing_lower_bound, incoming_lower_bound)


def _current_rental_return_lower_bound(
    instance: CarsInstance,
    min_return_by_car_pickup_mask: Sequence[Sequence[Sequence[float]]],
    *,
    mask: int,
    last: int,
    car: int,
    pickup: int,
    start_bit: int,
    all_mask: int,
) -> float:
    possible_dropoff_mask = (all_mask ^ mask) | start_bit
    if instance.can_return(last):
        possible_dropoff_mask |= 1 << (last - 1)
    return min_return_by_car_pickup_mask[car][pickup][possible_dropoff_mask]


def _reconstruct_solution(
    *,
    final_state: StateKey,
    parents: dict[StateKey, _Parent],
    final_edge_car: int,
) -> Solution:
    cities_reversed = [final_state[1]]
    path_cars_reversed: list[int] = []
    state = final_state
    while state in parents:
        parent = parents[state]
        path_cars_reversed.append(parent.edge_car)
        state = parent.previous
        cities_reversed.append(state[1])

    tour = tuple(reversed(cities_reversed))
    path_cars = tuple(reversed(path_cars_reversed))
    return Solution(tour=tour, cars=path_cars + (final_edge_car,))
