"""Exact dynamic-programming solver for small CaRS-variant instances.

This is not the GLPK model from the paper. It is a direct solver for the same
interpreted variant and is intended for smoke checks on small instances.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import inf
from time import perf_counter

from .cars import CarsInstance


@dataclass(frozen=True)
class ExactResult:
    cost: float
    elapsed_s: float
    states: int


def solve_exact_dp(instance: CarsInstance, *, max_states: int = 2_000_000) -> ExactResult:
    started = perf_counter()
    best = inf
    total_states = 0
    all_mask = (1 << instance.n_cities) - 1

    for start in sorted(instance.returnable_cities or frozenset()):
        start_bit = 1 << (start - 1)
        states: dict[tuple[int, int, int, int], float] = {}
        for car in range(1, instance.n_cars + 1):
            states[(start_bit, start, car, start)] = 0.0

        for _depth in range(1, instance.n_cities):
            next_states: dict[tuple[int, int, int, int], float] = {}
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

                    if last in instance.returnable_cities:
                        close_cost = cost + instance.return_cost(car, pickup, last)
                        for new_car in range(1, instance.n_cars + 1):
                            if new_car == car:
                                continue
                            switch_key = (new_mask, city, new_car, last)
                            switch_cost = close_cost + instance.travel(new_car, last, city)
                            if switch_cost < next_states.get(switch_key, inf):
                                next_states[switch_key] = switch_cost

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

    return ExactResult(best, perf_counter() - started, total_states)
