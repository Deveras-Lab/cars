"""Memetic heuristic for the CaRS variant."""

from __future__ import annotations

from dataclasses import dataclass
import random
from time import perf_counter

from .cars import CarsInstance, Solution, rental_segments, solution_cost, validate_solution


@dataclass(frozen=True)
class MemeticConfig:
    population_size: int = 150
    recombination_rate: float = 0.4
    elite_rate: float = 0.3
    iterations: int = 100
    local_passes: int = 2


@dataclass(frozen=True)
class MemeticResult:
    solution: Solution
    cost: float
    elapsed_s: float
    seed: int


def run_memetic(instance: CarsInstance, *, seed: int, config: MemeticConfig | None = None) -> MemeticResult:
    config = config or MemeticConfig()
    rng = random.Random(seed)
    started = perf_counter()

    population = [
        _local_search(
            instance,
            _greedy_solution(instance, rng) if index < config.population_size // 2 else _random_solution(instance, rng),
            config.local_passes,
        )
        for index in range(config.population_size)
    ]
    population.sort(key=lambda solution: solution_cost(instance, solution))

    elite_size = max(1, int(config.population_size * config.elite_rate))
    offspring_count = max(1, int(config.population_size * config.recombination_rate))

    for _iteration in range(config.iterations):
        elite = population[:elite_size]
        offspring: list[Solution] = []
        for _ in range(offspring_count):
            parent_a = rng.choice(population)
            parent_b = rng.choice(elite)
            child = _crossover(instance, parent_a, parent_b, rng)
            child = _local_search(instance, child, config.local_passes)
            offspring.append(child)
        population = _binary_tournament_next(instance, population + offspring, config.population_size, rng)
        population.sort(key=lambda solution: solution_cost(instance, solution))

    best = population[0]
    return MemeticResult(best, solution_cost(instance, best), perf_counter() - started, seed)


def _random_solution(instance: CarsInstance, rng: random.Random) -> Solution:
    cities = list(range(1, instance.n_cities + 1))
    rng.shuffle(cities)

    # Build contiguous car runs and repair invalid drop-off cities.
    cars: list[int] = []
    current_car = rng.randint(1, instance.n_cars)
    for index, city in enumerate(cities):
        if index > 0 and city in instance.returnable_cities and rng.random() < 0.35:
            current_car = rng.randint(1, instance.n_cars)
        cars.append(current_car)

    solution = Solution(tuple(cities), tuple(cars))
    return _repair(instance, solution)


def _greedy_solution(instance: CarsInstance, rng: random.Random) -> Solution:
    start = rng.choice(list(instance.returnable_cities or range(1, instance.n_cities + 1)))
    tour = [start]
    unvisited = set(range(1, instance.n_cities + 1))
    unvisited.remove(start)

    current_car = rng.randint(1, instance.n_cars)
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
            for car in range(1, instance.n_cars + 1):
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
        for car in range(1, instance.n_cars + 1):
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
            cars[index] = 1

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

    if all(car == cars[0] for car in cars) and tour[0] not in instance.returnable_cities:
        for index, city in enumerate(tour):
            if city in instance.returnable_cities:
                tour = tour[index:] + tour[:index]
                cars = cars[index:] + cars[:index]
                break

    return Solution(tuple(tour), tuple(cars))


def _local_search(instance: CarsInstance, solution: Solution, passes: int) -> Solution:
    best = _repair(instance, solution)
    best_cost = solution_cost(instance, best)

    for _ in range(passes):
        improved = False
        for candidate in _neighbors(instance, best):
            candidate = _repair(instance, candidate)
            errors = validate_solution(instance, candidate)
            if errors:
                continue
            cost = solution_cost(instance, candidate)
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

    for segment in rental_segments(solution):
        start_index = tour.index(segment.pickup_city)
        indices = [(start_index + offset) % n for offset in range(segment.edge_count)]
        for new_car in range(1, instance.n_cars + 1):
            if new_car == segment.car:
                continue
            changed_cars = cars[:]
            for index in indices:
                changed_cars[index] = new_car
            yield Solution(tuple(tour), tuple(changed_cars))

    for index in range(n):
        for new_car in range(1, instance.n_cars + 1):
            if new_car == cars[index]:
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


def _binary_tournament_next(
    instance: CarsInstance,
    candidates: list[Solution],
    population_size: int,
    rng: random.Random,
) -> list[Solution]:
    next_population: list[Solution] = []
    best = min(candidates, key=lambda solution: solution_cost(instance, solution))
    next_population.append(best)
    while len(next_population) < population_size:
        a = rng.choice(candidates)
        b = rng.choice(candidates)
        next_population.append(a if solution_cost(instance, a) <= solution_cost(instance, b) else b)
    return next_population
