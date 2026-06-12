"""Exact dynamic-programming solver for small CaRS-variant instances.

This is not the GLPK model from the paper. It is a direct solver for the same
interpreted variant and is intended for smoke checks on small instances.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import inf
from time import perf_counter

from .cars import CarsInstance, Solution


StateKey = tuple[int, int, int, int]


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
class _Parent:
    previous: StateKey
    edge_car: int


def solve_exact_dp(instance: CarsInstance, *, max_states: int = 2_000_000) -> ExactResult:
    result = _solve_exact_dp(instance, max_states=max_states, capture_solution=False)
    return ExactResult(result.cost, result.elapsed_s, result.states)


def solve_exact_dp_with_solution(
    instance: CarsInstance,
    *,
    max_states: int = 2_000_000,
) -> ExactSolutionResult:
    return _solve_exact_dp(instance, max_states=max_states, capture_solution=True)


def _solve_exact_dp(
    instance: CarsInstance,
    *,
    max_states: int,
    capture_solution: bool,
) -> ExactSolutionResult:
    started = perf_counter()
    best = inf
    best_solution: Solution | None = None
    total_states = 0
    all_mask = (1 << instance.n_cities) - 1

    for start in sorted(instance.returnable_cities or frozenset()):
        start_bit = 1 << (start - 1)
        states: dict[StateKey, float] = {}
        parents: dict[StateKey, _Parent] = {}
        for car in sorted(instance.available_cars(start)):
            states[(start_bit, start, car, start)] = 0.0

        for _depth in range(1, instance.n_cities):
            next_states: dict[StateKey, float] = {}
            for (mask, last, car, pickup), cost in states.items():
                if cost >= best:
                    continue
                remaining = [city for city in range(1, instance.n_cities + 1) if not mask & (1 << (city - 1))]
                for city in remaining:
                    new_mask = mask | (1 << (city - 1))
                    same_key = (new_mask, city, car, pickup)
                    same_cost = cost + instance.travel(car, last, city)
                    if same_cost < next_states.get(same_key, inf):
                        next_states[same_key] = same_cost
                        if capture_solution:
                            parents[same_key] = _Parent(
                                previous=(mask, last, car, pickup),
                                edge_car=car,
                            )

                    if instance.can_return(last):
                        close_cost = cost + instance.return_cost(car, pickup, last)
                        for new_car in sorted(instance.available_cars(last)):
                            if new_car == car:
                                continue
                            switch_key = (new_mask, city, new_car, last)
                            switch_cost = close_cost + instance.travel(new_car, last, city)
                            if switch_cost < next_states.get(switch_key, inf):
                                next_states[switch_key] = switch_cost
                                if capture_solution:
                                    parents[switch_key] = _Parent(
                                        previous=(mask, last, car, pickup),
                                        edge_car=new_car,
                                    )

            total_states += len(next_states)
            if total_states > max_states:
                raise RuntimeError(f"exact DP exceeded max_states={max_states}")
            states = next_states

        for (mask, last, car, pickup), cost in states.items():
            if mask != all_mask:
                continue
            total = cost + instance.travel(car, last, start) + instance.return_cost(car, pickup, start)
            if total < best:
                best = total
                if capture_solution:
                    best_solution = _reconstruct_solution(
                        final_state=(mask, last, car, pickup),
                        parents=parents,
                    )

    return ExactSolutionResult(best, perf_counter() - started, total_states, best_solution)


def _reconstruct_solution(
    *,
    final_state: StateKey,
    parents: dict[StateKey, _Parent],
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
    final_edge_car = final_state[2]
    return Solution(tour=tour, cars=path_cars + (final_edge_car,))
