"""Core data structures for the CaRS variant studied in the workspace paper."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping, Sequence

NumberMatrix = Sequence[Sequence[float]]

INTENDED_CORRECTED = "intended_corrected"
PAPER_LITERAL = "paper_literal"
PAPER_ODD_RETURNS = "paper_odd_returns"
PAPER_GAMMA_REVERSED = "paper_gamma_reversed"
PAPER_SINGLE_CAR_ALLOWED = "paper_single_car_allowed"
SEMANTIC_PROFILES = frozenset(
    {
        INTENDED_CORRECTED,
        PAPER_LITERAL,
        PAPER_ODD_RETURNS,
        PAPER_GAMMA_REVERSED,
        PAPER_SINGLE_CAR_ALLOWED,
    }
)


@dataclass(frozen=True)
class RentalSegment:
    """One maximal cyclic run where the same car is used."""

    car: int
    pickup_city: int
    dropoff_city: int
    edge_count: int


@dataclass(frozen=True)
class Solution:
    """A cyclic tour and the car used on each edge.

    City and car ids are 1-based to match the paper and instance notation.
    For edge k, cars[k] travels from tour[k] to tour[(k + 1) % n].
    """

    tour: tuple[int, ...]
    cars: tuple[int, ...]


@dataclass(frozen=True)
class CarsInstance:
    """A CaRS-variant instance with complete cost matrices per car."""

    name: str
    n_cities: int
    n_cars: int
    travel_cost: Mapping[int, NumberMatrix]
    return_fee: Mapping[int, NumberMatrix] | None = None
    returnable_cities: frozenset[int] | None = None
    available_cars_by_city: Mapping[int, Iterable[int]] | None = None
    semantic_profile: str = INTENDED_CORRECTED

    def __post_init__(self) -> None:
        if self.n_cities < 2:
            raise ValueError("n_cities must be at least 2")
        if self.n_cars < 1:
            raise ValueError("n_cars must be at least 1")
        if self.semantic_profile not in SEMANTIC_PROFILES:
            raise ValueError(
                "semantic_profile must be one of: "
                + ", ".join(sorted(SEMANTIC_PROFILES))
            )

        if self.returnable_cities is None:
            object.__setattr__(self, "returnable_cities", frozenset(range(1, self.n_cities + 1, 2)))
        else:
            normalized_returnable = frozenset(int(city) for city in self.returnable_cities)
            invalid_returnable = sorted(
                city for city in normalized_returnable if city < 1 or city > self.n_cities
            )
            if invalid_returnable:
                raise ValueError(
                    f"returnable city ids outside 1..{self.n_cities}: {invalid_returnable}"
                )
            object.__setattr__(self, "returnable_cities", normalized_returnable)

        expected_cars = set(range(1, self.n_cars + 1))
        expected_cities = set(range(1, self.n_cities + 1))
        if set(self.travel_cost) != expected_cars:
            raise ValueError("travel_cost must contain one matrix per 1-based car id")
        if self.return_fee is not None and set(self.return_fee) != expected_cars:
            raise ValueError("return_fee must contain one matrix per 1-based car id")
        if self.available_cars_by_city is None:
            object.__setattr__(
                self,
                "available_cars_by_city",
                {
                    city: frozenset(expected_cars)
                    for city in range(1, self.n_cities + 1)
                },
            )
        else:
            available_keys = {int(city) for city in self.available_cars_by_city}
            if available_keys != expected_cities:
                raise ValueError("available_cars_by_city must contain one entry per 1-based city id")
            normalized_available: dict[int, frozenset[int]] = {}
            for city, cars in self.available_cars_by_city.items():
                normalized_city = int(city)
                normalized_cars = frozenset(int(car) for car in cars)
                invalid_cars = sorted(car for car in normalized_cars if car not in expected_cars)
                if invalid_cars:
                    raise ValueError(
                        "available_cars_by_city "
                        f"for city {normalized_city} contains car ids outside "
                        f"1..{self.n_cars}: {invalid_cars}"
                    )
                normalized_available[normalized_city] = normalized_cars
            object.__setattr__(self, "available_cars_by_city", normalized_available)

        for matrices in (self.travel_cost, self.return_fee or {}):
            for car, matrix in matrices.items():
                _validate_square_matrix(matrix, self.n_cities, f"car {car}")

    def can_return(self, city: int) -> bool:
        self._validate_city(city)
        return city in (self.returnable_cities or frozenset())

    def available_cars(self, city: int) -> frozenset[int]:
        self._validate_city(city)
        return frozenset((self.available_cars_by_city or {})[city])

    def can_pickup(self, car: int, city: int) -> bool:
        self._validate_car(car)
        self._validate_city(city)
        return car in (self.available_cars_by_city or {})[city]

    def travel(self, car: int, source: int, target: int) -> float:
        self._validate_car(car)
        self._validate_city(source)
        self._validate_city(target)
        return float(self.travel_cost[car][source - 1][target - 1])

    def return_cost(self, car: int, pickup_city: int, dropoff_city: int) -> float:
        self._validate_car(car)
        self._validate_city(pickup_city)
        self._validate_city(dropoff_city)
        if self.return_fee is None:
            return 0.0
        return float(self.return_fee[car][pickup_city - 1][dropoff_city - 1])

    def _validate_city(self, city: int) -> None:
        if city < 1 or city > self.n_cities:
            raise ValueError(f"city id {city} outside 1..{self.n_cities}")

    def _validate_car(self, car: int) -> None:
        if car < 1 or car > self.n_cars:
            raise ValueError(f"car id {car} outside 1..{self.n_cars}")


def rental_segments(solution: Solution) -> list[RentalSegment]:
    """Return maximal same-car segments in cyclic order.

    The cycle can start anywhere. If the first and last edges use the same car,
    they belong to the same rental segment across the representation boundary.
    """

    n_edges = len(solution.cars)
    if n_edges == 0:
        return []
    if len(solution.tour) != n_edges:
        raise ValueError("tour and cars must have the same length")

    if all(car == solution.cars[0] for car in solution.cars):
        return [
            RentalSegment(
                car=solution.cars[0],
                pickup_city=solution.tour[0],
                dropoff_city=solution.tour[0],
                edge_count=n_edges,
            )
        ]

    start_edge = next(index for index in range(n_edges) if solution.cars[index - 1] != solution.cars[index])
    segments: list[RentalSegment] = []
    index = start_edge
    processed = 0

    while processed < n_edges:
        car = solution.cars[index % n_edges]
        pickup_city = solution.tour[index % n_edges]
        edge_count = 0

        while processed + edge_count < n_edges and solution.cars[(index + edge_count) % n_edges] == car:
            edge_count += 1

        dropoff_city = solution.tour[(index + edge_count) % n_edges]
        segments.append(RentalSegment(car, pickup_city, dropoff_city, edge_count))
        index += edge_count
        processed += edge_count

    return segments


def validate_solution(instance: CarsInstance, solution: Solution) -> list[str]:
    """Return validation errors. An empty list means the solution is feasible."""

    errors: list[str] = []

    if len(solution.tour) != instance.n_cities:
        errors.append(f"tour must contain {instance.n_cities} cities")
    if len(solution.cars) != instance.n_cities:
        errors.append(f"cars must contain {instance.n_cities} edge assignments")
    if len(solution.tour) != len(solution.cars):
        errors.append("tour and cars must have the same length")
        return errors

    expected_cities = set(range(1, instance.n_cities + 1))
    actual_cities = set(solution.tour)
    if actual_cities != expected_cities or len(solution.tour) != len(actual_cities):
        errors.append("tour must be a permutation of all 1-based city ids")

    for car in solution.cars:
        if car < 1 or car > instance.n_cars:
            errors.append(f"invalid car id {car}")

    if errors:
        return errors

    if solution.cars and all(car == solution.cars[0] for car in solution.cars):
        car = solution.cars[0]
        if any(instance.can_return(city) and instance.can_pickup(car, city) for city in solution.tour):
            return errors
        errors.append(
            f"car {car} cannot start a single-car cycle at any returnable city"
        )
        return errors

    for segment in rental_segments(solution):
        if not instance.can_pickup(segment.car, segment.pickup_city):
            errors.append(
                f"car {segment.car} is not available at pickup city {segment.pickup_city}"
            )
        if not instance.can_return(segment.dropoff_city):
            errors.append(
                f"car {segment.car} is dropped at non-returnable city {segment.dropoff_city}"
            )

    return errors


def solution_cost(instance: CarsInstance, solution: Solution) -> float:
    """Compute objective value for a feasible solution."""

    errors = validate_solution(instance, solution)
    if errors:
        raise ValueError("; ".join(errors))

    total = 0.0
    n_edges = len(solution.tour)
    for index, source in enumerate(solution.tour):
        target = solution.tour[(index + 1) % n_edges]
        total += instance.travel(solution.cars[index], source, target)

    for segment in rental_segments(solution):
        if segment.pickup_city != segment.dropoff_city:
            total += instance.return_cost(segment.car, segment.pickup_city, segment.dropoff_city)

    return total


def rotate_solution(solution: Solution, start_index: int) -> Solution:
    """Rotate a cyclic solution representation without changing its edges."""

    if len(solution.tour) != len(solution.cars):
        raise ValueError("tour and cars must have the same length")
    if not solution.tour:
        return solution
    start_index %= len(solution.tour)
    return Solution(
        tour=solution.tour[start_index:] + solution.tour[:start_index],
        cars=solution.cars[start_index:] + solution.cars[:start_index],
    )


def canonicalize_solution(solution: Solution) -> Solution:
    """Return the lexicographically smallest cyclic rotation of a solution."""

    if len(solution.tour) != len(solution.cars):
        raise ValueError("tour and cars must have the same length")
    if not solution.tour:
        return solution
    return min(
        (rotate_solution(solution, index) for index in range(len(solution.tour))),
        key=lambda candidate: (candidate.tour, candidate.cars),
    )


def _validate_square_matrix(matrix: NumberMatrix, size: int, label: str) -> None:
    if len(matrix) != size:
        raise ValueError(f"{label} matrix must have {size} rows")
    for row in matrix:
        if len(row) != size:
            raise ValueError(f"{label} matrix must be {size}x{size}")
