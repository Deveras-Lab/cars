"""Memetic heuristic for the CaRS variant."""

from __future__ import annotations

from dataclasses import dataclass
import random
from time import perf_counter
from typing import Callable

from .cars import (
    INTENDED_CORRECTED,
    PAPER_ODD_RETURNS,
    CarsInstance,
    Solution,
    rental_segments,
    solution_cost,
    validate_solution,
)

MEMETIC_PAPER_FAITHFUL = "memetic_paper_faithful"
MEMETIC_CORRECTED = "memetic_corrected"
MEMETIC_PROFILES = frozenset({MEMETIC_PAPER_FAITHFUL, MEMETIC_CORRECTED})


@dataclass(frozen=True)
class MemeticConfig:
    population_size: int = 150
    recombination_rate: float = 0.4
    elite_rate: float = 0.3
    iterations: int = 100
    local_passes: int = 2
    max_evaluations: int | None = None
    max_wall_time_s: float | None = None


@dataclass(frozen=True)
class MemeticProfile:
    label: str
    semantic_profile: str
    returnable_rule: str
    default_config: MemeticConfig
    claim_scope: str


@dataclass(frozen=True)
class MemeticResult:
    solution: Solution
    cost: float
    elapsed_s: float
    seed: int
    evaluations: int
    iterations_completed: int = 0
    budget_exhausted: bool = False


def memetic_profile(label: str) -> MemeticProfile:
    """Return the semantic profile contract for a Phase 5 memetic run."""

    normalized = label.strip().lower()
    if normalized in {"paper", "paper_faithful", MEMETIC_PAPER_FAITHFUL}:
        return MemeticProfile(
            label=MEMETIC_PAPER_FAITHFUL,
            semantic_profile=PAPER_ODD_RETURNS,
            returnable_rule="paper_odd",
            default_config=MemeticConfig(),
            claim_scope="published_parameter_local_reimplementation_not_authors_code",
        )
    if normalized in {"corrected", MEMETIC_CORRECTED}:
        return MemeticProfile(
            label=MEMETIC_CORRECTED,
            semantic_profile=INTENDED_CORRECTED,
            returnable_rule="all",
            default_config=MemeticConfig(),
            claim_scope="corrected_semantics_local_memetic",
        )
    raise ValueError(
        "memetic profile must be one of: "
        + ", ".join(sorted(MEMETIC_PROFILES))
    )


def run_memetic(instance: CarsInstance, *, seed: int, config: MemeticConfig | None = None) -> MemeticResult:
    config = config or MemeticConfig()
    _validate_memetic_config(config)
    rng = random.Random(seed)
    started = perf_counter()
    evaluations = 0
    best_solution: Solution | None = None
    best_cost = float("inf")
    budget_exhausted = False
    iterations_completed = 0

    def evaluate(solution: Solution) -> float:
        nonlocal best_cost, best_solution, budget_exhausted, evaluations
        if (
            config.max_wall_time_s is not None
            and best_solution is not None
            and perf_counter() - started >= config.max_wall_time_s
        ):
            budget_exhausted = True
            raise _EvaluationBudgetExhausted
        if config.max_evaluations is not None and evaluations >= config.max_evaluations:
            budget_exhausted = True
            raise _EvaluationBudgetExhausted
        evaluations += 1
        cost = solution_cost(instance, solution)
        if cost < best_cost:
            best_solution = solution
            best_cost = cost
        return cost

    population: list[Solution] = []
    try:
        for index in range(config.population_size):
            solution = _greedy_solution(instance, rng) if index < config.population_size // 2 else _random_solution(instance, rng)
            population.append(_local_search(instance, solution, config.local_passes, evaluate))
        population = _deduplicate_solutions(population)
        population.sort(key=evaluate)

        elite_size = max(1, int(config.population_size * config.elite_rate))
        offspring_count = max(1, int(config.population_size * config.recombination_rate))

        for _iteration in range(config.iterations):
            elite = population[:elite_size]
            offspring: list[Solution] = []
            for _ in range(offspring_count):
                parent_a = rng.choice(population)
                parent_b = rng.choice(elite)
                child = _crossover(instance, parent_a, parent_b, rng)
                child = _local_search(instance, child, config.local_passes, evaluate)
                offspring.append(child)
            population = _binary_tournament_next(
                _deduplicate_solutions(population + offspring),
                config.population_size,
                rng,
                evaluate,
            )
            population.sort(key=evaluate)
            iterations_completed += 1
    except _EvaluationBudgetExhausted:
        budget_exhausted = True

    if best_solution is None:
        raise ValueError("memetic search requires enough budget to evaluate at least one solution")
    best_cost = _audit_result_solution(instance, best_solution, best_cost)
    return MemeticResult(
        best_solution,
        best_cost,
        perf_counter() - started,
        seed,
        evaluations,
        iterations_completed,
        budget_exhausted,
    )


def _validate_memetic_config(config: MemeticConfig) -> None:
    if config.population_size < 1:
        raise ValueError("memetic population_size must be at least 1")
    if not 0.0 < config.recombination_rate <= 1.0:
        raise ValueError("memetic recombination_rate must be in the interval (0, 1]")
    if not 0.0 < config.elite_rate <= 1.0:
        raise ValueError("memetic elite_rate must be in the interval (0, 1]")
    if config.iterations < 0:
        raise ValueError("memetic iterations must be non-negative")
    if config.local_passes < 0:
        raise ValueError("memetic local_passes must be non-negative")
    if config.max_evaluations is not None and config.max_evaluations < 1:
        raise ValueError("memetic max_evaluations must be at least 1 when set")
    if config.max_wall_time_s is not None and config.max_wall_time_s < 0:
        raise ValueError("memetic max_wall_time_s must be non-negative when set")


def _audit_result_solution(instance: CarsInstance, solution: Solution, recorded_cost: float) -> float:
    """Validate and recalculate the final solution outside the search budget."""

    errors = validate_solution(instance, solution)
    if errors:
        raise RuntimeError("invalid memetic solution returned: " + "; ".join(errors))
    recalculated_cost = solution_cost(instance, solution)
    if recalculated_cost != recorded_cost:
        raise RuntimeError(
            "memetic recorded cost differs from independent evaluator: "
            f"recorded={recorded_cost}, recalculated={recalculated_cost}"
        )
    return recalculated_cost


def _random_solution(instance: CarsInstance, rng: random.Random) -> Solution:
    cities = list(range(1, instance.n_cities + 1))
    rng.shuffle(cities)

    # Build contiguous car runs and repair invalid drop-off cities.
    cars: list[int] = []
    current_car = _random_available_car(instance, cities[0], rng) or rng.randint(1, instance.n_cars)
    for index, city in enumerate(cities):
        if index > 0 and city in instance.returnable_cities and rng.random() < 0.35:
            current_car = _random_available_car(instance, city, rng) or current_car
        cars.append(current_car)

    solution = Solution(tuple(cities), tuple(cars))
    return _repair(instance, solution)


def _greedy_solution(instance: CarsInstance, rng: random.Random) -> Solution:
    start = rng.choice(_candidate_start_cities(instance))
    tour = [start]
    unvisited = set(range(1, instance.n_cities + 1))
    unvisited.remove(start)

    current_car = _random_available_car(instance, start, rng) or rng.randint(1, instance.n_cars)
    pickup_city = start
    cars: list[int] = []

    while unvisited:
        current = tour[-1]
        sample = list(unvisited)
        scored = []
        for city in sample:
            best_edge = min(instance.travel(car, current, city) for car in range(1, instance.n_cars + 1))
            scored.append((best_edge, city))
        scored.sort()
        candidate_pool = scored[: min(3, len(scored))]
        _base_score, next_city = rng.choice(candidate_pool)

        best_car = current_car
        best_cost = instance.travel(current_car, current, next_city)
        if current in instance.returnable_cities:
            close_cost = instance.return_cost(current_car, pickup_city, current)
            for car in _available_cars_or_all(instance, current):
                switch_cost = instance.travel(car, current, next_city)
                if car != current_car:
                    switch_cost += close_cost
                if switch_cost < best_cost:
                    best_cost = switch_cost
                    best_car = car
            if best_car != current_car:
                pickup_city = current
                current_car = best_car

        cars.append(current_car)
        tour.append(next_city)
        unvisited.remove(next_city)

    current = tour[-1]
    best_car = current_car
    best_cost = instance.travel(current_car, current, start) + instance.return_cost(current_car, pickup_city, start)
    if current in instance.returnable_cities:
        close_cost = instance.return_cost(current_car, pickup_city, current)
        for car in _available_cars_or_all(instance, current):
            switch_cost = instance.travel(car, current, start) + instance.return_cost(car, current, start)
            if car != current_car:
                switch_cost += close_cost
            if switch_cost < best_cost:
                best_cost = switch_cost
                best_car = car
    cars.append(best_car)

    return _repair(instance, Solution(tuple(tour), tuple(cars)))


def _repair(instance: CarsInstance, solution: Solution) -> Solution:
    tour = list(solution.tour)
    cars = list(solution.cars)

    if set(tour) != set(range(1, instance.n_cities + 1)) or len(set(tour)) != instance.n_cities:
        seen = set()
        missing = [city for city in range(1, instance.n_cities + 1) if city not in set(tour)]
        fixed = []
        for city in tour:
            if city in seen or city < 1 or city > instance.n_cities:
                fixed.append(missing.pop(0))
            else:
                fixed.append(city)
                seen.add(city)
        tour = fixed

    for index, car in enumerate(cars):
        if car < 1 or car > instance.n_cars:
            cars[index] = _first_available_car(instance, tour[index], preferred=1) or 1

    # If the car changes at a non-returnable city, delay the change by one edge.
    # Repeat because delaying one change can expose the next boundary.
    changed = True
    while changed:
        changed = False
        for index, city in enumerate(tour):
            previous = (index - 1) % len(cars)
            if cars[previous] != cars[index] and city not in instance.returnable_cities:
                cars[index] = cars[previous]
                changed = True

    tour, cars = _repair_single_segment_start(instance, tour, cars)
    cars = _repair_segment_pickup_availability(instance, tour, cars)
    tour, cars = _repair_single_segment_start(instance, tour, cars)

    return Solution(tuple(tour), tuple(cars))


def _local_search(
    instance: CarsInstance,
    solution: Solution,
    passes: int,
    evaluate: Callable[[Solution], float],
) -> Solution:
    best = _repair(instance, solution)
    best_cost = evaluate(best)

    for _ in range(passes):
        improved = False
        for candidate in _neighbors(instance, best):
            candidate = _repair(instance, candidate)
            errors = validate_solution(instance, candidate)
            if errors:
                continue
            cost = evaluate(candidate)
            if cost < best_cost:
                best, best_cost = candidate, cost
                improved = True
                break
        if not improved:
            break
    return best


def _neighbors(instance: CarsInstance, solution: Solution):
    n = instance.n_cities
    tour = list(solution.tour)
    cars = list(solution.cars)

    yield _invert_solution(solution)

    for i in range(n - 1):
        for j in range(i + 1, n):
            swapped = tour[:]
            swapped[i], swapped[j] = swapped[j], swapped[i]
            yield Solution(tuple(swapped), tuple(cars))

    for i in range(n - 2):
        for j in range(i + 2, n):
            two_opt = tour[: i + 1] + list(reversed(tour[i + 1 : j + 1])) + tour[j + 1 :]
            yield Solution(tuple(two_opt), tuple(cars))

    yield from _replace_saving_car_neighbors(instance, solution)


def _replace_saving_car_neighbors(instance: CarsInstance, solution: Solution):
    """Yield car-replacement neighbors accepted by local search only when saving cost.

    The paper names this operator `replaceSavingCar`. This implementation keeps
    the operator semantic explicit: it proposes segment-level and edge-level car
    replacements that preserve pickup availability; `_local_search` evaluates
    them with the common objective and accepts only strict improvements.
    """

    n = instance.n_cities
    tour = list(solution.tour)
    cars = list(solution.cars)

    for segment in rental_segments(solution):
        start_index = tour.index(segment.pickup_city)
        indices = [(start_index + offset) % n for offset in range(segment.edge_count)]
        for new_car in range(1, instance.n_cars + 1):
            if new_car == segment.car:
                continue
            if not instance.can_pickup(new_car, segment.pickup_city):
                continue
            changed_cars = cars[:]
            for index in indices:
                changed_cars[index] = new_car
            yield Solution(tuple(tour), tuple(changed_cars))

    for index in range(n):
        for new_car in range(1, instance.n_cars + 1):
            if new_car == cars[index]:
                continue
            if not instance.can_pickup(new_car, tour[index]):
                continue
            changed_cars = cars[:]
            changed_cars[index] = new_car
            yield Solution(tuple(tour), tuple(changed_cars))


def _invert_solution(solution: Solution) -> Solution:
    n = len(solution.tour)
    reversed_tour = tuple(reversed(solution.tour))
    reversed_cars = tuple(solution.cars[(n - 2 - index) % n] for index in range(n))
    return Solution(reversed_tour, reversed_cars)


def _crossover(instance: CarsInstance, parent_a: Solution, parent_b: Solution, rng: random.Random) -> Solution:
    n = instance.n_cities
    cut = rng.randrange(1, n)
    prefix = list(parent_a.tour[:cut])
    rest = [city for city in parent_b.tour if city not in prefix]
    tour = tuple(prefix + rest)
    cars = tuple(parent_a.cars[:cut] + parent_b.cars[cut:])
    return _repair(instance, Solution(tour, cars))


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


def _random_available_car(instance: CarsInstance, city: int, rng: random.Random) -> int | None:
    available = sorted(instance.available_cars(city))
    return rng.choice(available) if available else None


def _available_cars_or_all(instance: CarsInstance, city: int) -> tuple[int, ...]:
    available = tuple(sorted(instance.available_cars(city)))
    if available:
        return available
    return tuple(range(1, instance.n_cars + 1))


def _candidate_start_cities(instance: CarsInstance) -> list[int]:
    returnable_with_available = [
        city
        for city in sorted(instance.returnable_cities or frozenset())
        if instance.available_cars(city)
    ]
    if returnable_with_available:
        return returnable_with_available
    available = [
        city
        for city in range(1, instance.n_cities + 1)
        if instance.available_cars(city)
    ]
    return available or list(range(1, instance.n_cities + 1))


def _valid_car(instance: CarsInstance, car: int) -> bool:
    return 1 <= car <= instance.n_cars


def _rotate(values: list[int], start_index: int) -> list[int]:
    return values[start_index:] + values[:start_index]


def _binary_tournament_next(
    candidates: list[Solution],
    population_size: int,
    rng: random.Random,
    evaluate: Callable[[Solution], float],
) -> list[Solution]:
    candidates = _deduplicate_solutions(candidates)
    next_population: list[Solution] = []
    best = min(candidates, key=evaluate)
    next_population.append(best)
    selected_keys = {_solution_key(best)}
    max_attempts = max(1, population_size * max(1, len(candidates)) * 4)
    attempts = 0
    while len(next_population) < population_size and len(selected_keys) < len(candidates):
        a = rng.choice(candidates)
        b = rng.choice(candidates)
        winner = a if evaluate(a) <= evaluate(b) else b
        winner_key = _solution_key(winner)
        if winner_key not in selected_keys:
            next_population.append(winner)
            selected_keys.add(winner_key)
        attempts += 1
        if attempts >= max_attempts:
            for candidate in sorted(candidates, key=evaluate):
                candidate_key = _solution_key(candidate)
                if candidate_key not in selected_keys:
                    next_population.append(candidate)
                    selected_keys.add(candidate_key)
                if len(next_population) >= population_size:
                    break
            break
    while len(next_population) < population_size:
        next_population.append(rng.choice(candidates))
    return next_population


def _deduplicate_solutions(solutions: list[Solution]) -> list[Solution]:
    unique: list[Solution] = []
    seen: set[tuple[tuple[int, ...], tuple[int, ...]]] = set()
    for solution in solutions:
        key = _solution_key(solution)
        if key in seen:
            continue
        unique.append(solution)
        seen.add(key)
    return unique


def _solution_key(solution: Solution) -> tuple[tuple[int, ...], tuple[int, ...]]:
    return solution.tour, solution.cars


class _EvaluationBudgetExhausted(Exception):
    pass
