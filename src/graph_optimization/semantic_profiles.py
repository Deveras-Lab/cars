"""Diagnostic semantic profiles for the CaRS variant.

The canonical evaluator in :mod:`graph_optimization.cars` implements the
corrected segment semantics. This module deliberately keeps paper-literal
diagnostics separate so that reproduction artifacts cannot silently mix the
printed model with the corrected interpretation.
"""

from __future__ import annotations

from collections import defaultdict

from .cars import (
    PAPER_GAMMA_REVERSED,
    PAPER_LITERAL,
    PAPER_ODD_RETURNS,
    PAPER_SINGLE_CAR_ALLOWED,
    SEMANTIC_PROFILES,
    CarsInstance,
    Solution,
    rental_segments,
)


def normalize_semantic_profile(profile: str) -> str:
    """Return a supported semantic profile or raise a clear error."""

    normalized = profile.strip()
    if normalized not in SEMANTIC_PROFILES:
        raise ValueError(
            "semantic_profile must be one of: "
            + ", ".join(sorted(SEMANTIC_PROFILES))
        )
    return normalized


def paper_literal_rental_start_count(solution: Solution) -> int:
    """Count starts induced by car changes in the printed model logic."""

    if len(solution.tour) != len(solution.cars):
        raise ValueError("tour and cars must have the same length")
    if not solution.cars:
        return 0
    return sum(
        1
        for index, car in enumerate(solution.cars)
        if solution.cars[index - 1] != car
    )


def paper_literal_cartesian_return_pairs(solution: Solution) -> tuple[tuple[int, int, int], ...]:
    """Return ``(car, pickup, dropoff)`` pairs activated by ``w = a * e``.

    In the printed model, starts and ends of the same car type are paired
    cartesianly. This is diagnostic only; these pairs are not the corrected
    segment pairs.
    """

    if paper_literal_rental_start_count(solution) == 0:
        return ()

    pickups_by_car: dict[int, list[int]] = defaultdict(list)
    dropoffs_by_car: dict[int, list[int]] = defaultdict(list)
    for segment in rental_segments(solution):
        pickups_by_car[segment.car].append(segment.pickup_city)
        dropoffs_by_car[segment.car].append(segment.dropoff_city)

    pairs: list[tuple[int, int, int]] = []
    for car in sorted(pickups_by_car):
        for pickup in _unique(pickups_by_car[car]):
            for dropoff in _unique(dropoffs_by_car[car]):
                pairs.append((car, pickup, dropoff))
    return tuple(pairs)


def paper_literal_feasibility_errors(
    instance: CarsInstance,
    solution: Solution,
    *,
    profile: str = PAPER_LITERAL,
) -> list[str]:
    """Check only the feasibility clauses represented by a diagnostic profile."""

    profile = normalize_semantic_profile(profile)
    errors = _representation_errors(instance, solution)
    if errors:
        return errors

    if profile != PAPER_SINGLE_CAR_ALLOWED and paper_literal_rental_start_count(solution) < 1:
        errors.append("paper_literal excludes single-car cycles by sum(a)>=1")

    if profile == PAPER_ODD_RETURNS:
        for segment in rental_segments(solution):
            if not instance.can_return(segment.dropoff_city):
                errors.append(
                    f"car {segment.car} is dropped at non-returnable city {segment.dropoff_city}"
                )

    return errors


def paper_literal_objective(
    instance: CarsInstance,
    solution: Solution,
    *,
    profile: str = PAPER_LITERAL,
) -> float:
    """Evaluate the printed-model diagnostic objective for a fixed solution."""

    profile = normalize_semantic_profile(profile)
    errors = _representation_errors(instance, solution)
    if errors:
        raise ValueError("; ".join(errors))

    total = 0.0
    n_edges = len(solution.tour)
    for index, source in enumerate(solution.tour):
        target = solution.tour[(index + 1) % n_edges]
        total += instance.travel(solution.cars[index], source, target)

    reverse_gamma = profile == PAPER_GAMMA_REVERSED
    for car, pickup, dropoff in paper_literal_cartesian_return_pairs(solution):
        if reverse_gamma:
            total += instance.return_cost(car, dropoff, pickup)
        else:
            total += instance.return_cost(car, pickup, dropoff)
    return total


def _representation_errors(instance: CarsInstance, solution: Solution) -> list[str]:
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
    if actual_cities != expected_cities or len(actual_cities) != len(solution.tour):
        errors.append("tour must be a permutation of all 1-based city ids")

    for car in solution.cars:
        if car < 1 or car > instance.n_cars:
            errors.append(f"invalid car id {car}")
    return errors


def _unique(values: list[int]) -> tuple[int, ...]:
    seen = set()
    ordered = []
    for value in values:
        if value not in seen:
            ordered.append(value)
            seen.add(value)
    return tuple(ordered)
