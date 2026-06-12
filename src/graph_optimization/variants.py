"""Variant helpers for CaRS research experiments."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from .cars import CarsInstance


@dataclass(frozen=True)
class ReturnSetScenario:
    """Named scenario for arbitrary returnable-city experiments."""

    name: str
    returnable_cities: frozenset[int]
    description: str
    source: str = "named"


@dataclass(frozen=True)
class CityCarAvailabilityScenario:
    """Named scenario for pickup availability experiments."""

    name: str
    available_cars_by_city: Mapping[int, frozenset[int]]
    description: str
    source: str = "named"


@dataclass(frozen=True)
class AsymmetricTravelScenario:
    """Named scenario for directed travel-cost experiments."""

    name: str
    travel_cost: Mapping[int, tuple[tuple[float, ...], ...]]
    description: str
    source: str = "config"
    override_count: int = 0
    overridden_arcs: frozenset[tuple[int, int, int]] = frozenset()


@dataclass(frozen=True)
class TopologyReturnCostScenario:
    """Named scenario for topology-dependent return-cost experiments."""

    name: str
    return_fee: Mapping[int, tuple[tuple[float, ...], ...]]
    description: str
    source: str = "config"
    override_count: int = 0
    overridden_returns: frozenset[tuple[int, int, int]] = frozenset()


def with_returnable_cities(
    instance: CarsInstance,
    returnable_cities: Iterable[int],
    *,
    name_suffix: str | None = None,
) -> CarsInstance:
    """Clone an instance with an explicit returnable-city set."""

    normalized = frozenset(int(city) for city in returnable_cities)
    _validate_returnable_cities(instance, normalized)
    return CarsInstance(
        name=instance.name if name_suffix is None else f"{instance.name}_{name_suffix}",
        n_cities=instance.n_cities,
        n_cars=instance.n_cars,
        travel_cost=instance.travel_cost,
        return_fee=instance.return_fee,
        returnable_cities=normalized,
        available_cars_by_city=instance.available_cars_by_city,
    )


def with_travel_costs(
    instance: CarsInstance,
    travel_cost: Mapping[int, Iterable[Iterable[float]]],
    *,
    name_suffix: str | None = None,
) -> CarsInstance:
    """Clone an instance with explicit directed travel-cost matrices."""

    normalized = _normalize_travel_costs(instance, travel_cost)
    return CarsInstance(
        name=instance.name if name_suffix is None else f"{instance.name}_{name_suffix}",
        n_cities=instance.n_cities,
        n_cars=instance.n_cars,
        travel_cost=normalized,
        return_fee=instance.return_fee,
        returnable_cities=instance.returnable_cities,
        available_cars_by_city=instance.available_cars_by_city,
    )


def with_return_costs(
    instance: CarsInstance,
    return_fee: Mapping[int, Iterable[Iterable[float]]],
    *,
    name_suffix: str | None = None,
) -> CarsInstance:
    """Clone an instance with explicit per-car return-fee matrices."""

    normalized = _normalize_return_fees(instance, return_fee)
    return CarsInstance(
        name=instance.name if name_suffix is None else f"{instance.name}_{name_suffix}",
        n_cities=instance.n_cities,
        n_cars=instance.n_cars,
        travel_cost=instance.travel_cost,
        return_fee=normalized,
        returnable_cities=instance.returnable_cities,
        available_cars_by_city=instance.available_cars_by_city,
    )


def with_city_car_availability(
    instance: CarsInstance,
    available_cars_by_city: dict[int, Iterable[int]],
    *,
    name_suffix: str | None = None,
) -> CarsInstance:
    """Clone an instance with an explicit pickup-availability map."""

    normalized = {
        int(city): frozenset(int(car) for car in cars)
        for city, cars in available_cars_by_city.items()
    }
    return CarsInstance(
        name=instance.name if name_suffix is None else f"{instance.name}_{name_suffix}",
        n_cities=instance.n_cities,
        n_cars=instance.n_cars,
        travel_cost=instance.travel_cost,
        return_fee=instance.return_fee,
        returnable_cities=instance.returnable_cities,
        available_cars_by_city=normalized,
    )


def asymmetric_travel_scenario_from_mapping(
    instance: CarsInstance,
    data: dict[str, Any],
    *,
    source: str = "config",
) -> AsymmetricTravelScenario:
    """Build a directed travel-cost scenario from JSON-like arc overrides."""

    name = str(data.get("name", "")).strip()
    if not name:
        raise ValueError("asymmetric travel scenario requires a nonempty name")
    raw_overrides = data.get("arc_overrides")
    if raw_overrides is None:
        raise ValueError(f"asymmetric travel scenario {name!r} requires arc_overrides")
    if isinstance(raw_overrides, (str, bytes)) or not isinstance(raw_overrides, list):
        raise ValueError(f"asymmetric travel scenario {name!r} arc_overrides must be a list")

    travel = _mutable_travel_costs(instance)
    seen_arcs: set[tuple[int, int, int]] = set()
    for index, raw_override in enumerate(raw_overrides):
        if not isinstance(raw_override, dict):
            raise ValueError(
                f"asymmetric travel scenario {name!r} arc override at index {index} must be an object"
            )
        car = int(raw_override.get("car", 0))
        source_city = int(raw_override.get("source", 0))
        target_city = int(raw_override.get("target", 0))
        arc = (car, source_city, target_city)
        if arc in seen_arcs:
            raise ValueError(f"asymmetric travel scenario {name!r} contains duplicate arc {arc}")
        seen_arcs.add(arc)
        _validate_arc(instance, car, source_city, target_city, scenario_name=name)
        if "travel_cost" not in raw_override:
            raise ValueError(
                f"asymmetric travel scenario {name!r} arc override {arc} missing travel_cost"
            )
        cost = float(raw_override["travel_cost"])
        if cost < 0:
            raise ValueError(f"asymmetric travel scenario {name!r} arc {arc} has negative travel_cost")
        travel[car][source_city - 1][target_city - 1] = cost

    normalized = _freeze_travel_costs(travel)
    description = str(data.get("description", "Directed travel-cost arc override scenario."))
    return AsymmetricTravelScenario(
        name=name,
        travel_cost=normalized,
        description=description,
        source=source,
        override_count=len(raw_overrides),
        overridden_arcs=frozenset(seen_arcs),
    )


def load_asymmetric_travel_scenarios(
    instance: CarsInstance,
    path: str | Path,
) -> tuple[AsymmetricTravelScenario, ...]:
    """Load directed travel-cost scenarios from a JSON config file."""

    config_path = Path(path)
    with config_path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("asymmetric travel config must be a JSON object")
    scenarios = data.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError("asymmetric travel config requires a nonempty scenarios list")

    loaded: list[AsymmetricTravelScenario] = []
    seen: set[str] = set()
    for index, scenario_data in enumerate(scenarios):
        if not isinstance(scenario_data, dict):
            raise ValueError(f"asymmetric travel config scenario at index {index} must be an object")
        scenario = asymmetric_travel_scenario_from_mapping(
            instance,
            scenario_data,
            source=str(config_path),
        )
        if scenario.name in seen:
            raise ValueError(f"duplicate asymmetric travel scenario name: {scenario.name}")
        seen.add(scenario.name)
        loaded.append(scenario)
    return tuple(loaded)


def apply_asymmetric_travel_definition(
    instance: CarsInstance,
    scenario: AsymmetricTravelScenario,
) -> CarsInstance:
    """Clone an instance using an already built directed travel-cost scenario."""

    return with_travel_costs(instance, scenario.travel_cost, name_suffix=scenario.name)


def topology_return_cost_scenario_from_mapping(
    instance: CarsInstance,
    data: dict[str, Any],
    *,
    source: str = "config",
) -> TopologyReturnCostScenario:
    """Build a return-fee scenario from JSON-like return-cost overrides."""

    name = str(data.get("name", "")).strip()
    if not name:
        raise ValueError("topology return-cost scenario requires a nonempty name")
    raw_overrides = data.get("return_cost_overrides")
    if raw_overrides is None:
        raise ValueError(f"topology return-cost scenario {name!r} requires return_cost_overrides")
    if isinstance(raw_overrides, (str, bytes)) or not isinstance(raw_overrides, list):
        raise ValueError(
            f"topology return-cost scenario {name!r} return_cost_overrides must be a list"
        )

    return_fees = _mutable_return_fees(instance)
    seen_returns: set[tuple[int, int, int]] = set()
    for index, raw_override in enumerate(raw_overrides):
        if not isinstance(raw_override, dict):
            raise ValueError(
                f"topology return-cost scenario {name!r} return override at index {index} must be an object"
            )
        car = int(raw_override.get("car", 0))
        pickup = int(raw_override.get("pickup", 0))
        dropoff = int(raw_override.get("dropoff", 0))
        return_key = (car, pickup, dropoff)
        if return_key in seen_returns:
            raise ValueError(
                f"topology return-cost scenario {name!r} contains duplicate return {return_key}"
            )
        seen_returns.add(return_key)
        _validate_return_cost_key(instance, car, pickup, dropoff, scenario_name=name)
        if "return_cost" not in raw_override:
            raise ValueError(
                f"topology return-cost scenario {name!r} return override {return_key} missing return_cost"
            )
        cost = float(raw_override["return_cost"])
        if cost < 0:
            raise ValueError(
                f"topology return-cost scenario {name!r} return {return_key} has negative return_cost"
            )
        return_fees[car][pickup - 1][dropoff - 1] = cost

    normalized = _freeze_return_fees(return_fees)
    description = str(data.get("description", "Topology-dependent return-cost override scenario."))
    return TopologyReturnCostScenario(
        name=name,
        return_fee=normalized,
        description=description,
        source=source,
        override_count=len(raw_overrides),
        overridden_returns=frozenset(seen_returns),
    )


def load_topology_return_cost_scenarios(
    instance: CarsInstance,
    path: str | Path,
) -> tuple[TopologyReturnCostScenario, ...]:
    """Load topology-dependent return-cost scenarios from a JSON config file."""

    config_path = Path(path)
    with config_path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("topology return-cost config must be a JSON object")
    scenarios = data.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError("topology return-cost config requires a nonempty scenarios list")

    loaded: list[TopologyReturnCostScenario] = []
    seen: set[str] = set()
    for index, scenario_data in enumerate(scenarios):
        if not isinstance(scenario_data, dict):
            raise ValueError(f"topology return-cost config scenario at index {index} must be an object")
        scenario = topology_return_cost_scenario_from_mapping(
            instance,
            scenario_data,
            source=str(config_path),
        )
        if scenario.name in seen:
            raise ValueError(f"duplicate topology return-cost scenario name: {scenario.name}")
        seen.add(scenario.name)
        loaded.append(scenario)
    return tuple(loaded)


def apply_topology_return_cost_definition(
    instance: CarsInstance,
    scenario: TopologyReturnCostScenario,
) -> CarsInstance:
    """Clone an instance using an already built topology return-cost scenario."""

    return with_return_costs(instance, scenario.return_fee, name_suffix=scenario.name)


def city_car_availability_scenario(
    instance: CarsInstance,
    scenario: str,
) -> CityCarAvailabilityScenario:
    """Build a named pickup-availability scenario for an instance."""

    rule = scenario.strip().lower()
    available = _availability_from_rule(instance, rule)
    if rule == "all":
        description = "SBPO-compatible default: every car is available in every city."
    elif rule == "city_1_primary_only":
        description = "Controlled restriction: only car 1 is available at city 1."
    elif rule == "paper_odd_primary_only":
        description = "Controlled restriction: only car 1 is available at odd 1-based city ids."
    elif rule == "even_primary_only":
        description = "Controlled restriction: only car 1 is available at even 1-based city ids."
    elif rule == "last_city_primary_only":
        description = "Controlled restriction: only car 1 is available at the largest city id."
    else:
        raise ValueError(f"unknown city-car availability scenario: {scenario}")
    return CityCarAvailabilityScenario(
        name=rule,
        available_cars_by_city=available,
        description=description,
    )


def city_car_availability_scenario_from_mapping(
    instance: CarsInstance,
    data: dict[str, Any],
    *,
    source: str = "config",
) -> CityCarAvailabilityScenario:
    """Build a pickup-availability scenario from JSON-like data."""

    name = str(data.get("name", "")).strip()
    if not name:
        raise ValueError("city-car availability scenario requires a nonempty name")
    has_explicit_availability = "available_cars_by_city" in data
    has_rule = "availability_rule" in data
    if has_explicit_availability == has_rule:
        raise ValueError(
            f"city-car availability scenario {name!r} requires exactly one of "
            "available_cars_by_city or availability_rule"
        )

    if has_explicit_availability:
        raw_map = data["available_cars_by_city"]
        if not isinstance(raw_map, dict):
            raise ValueError(
                f"city-car availability scenario {name!r} available_cars_by_city must be an object"
            )
        available: dict[int, frozenset[int]] = {}
        for raw_city, raw_cars in raw_map.items():
            if isinstance(raw_cars, (str, bytes)) or not isinstance(raw_cars, list):
                raise ValueError(
                    f"city-car availability scenario {name!r} city {raw_city!r} cars must be a list"
                )
            cars = [int(car) for car in raw_cars]
            if len(set(cars)) != len(cars):
                raise ValueError(
                    f"city-car availability scenario {name!r} city {raw_city!r} contains duplicate car ids"
                )
            available[int(raw_city)] = frozenset(cars)
    else:
        available = _availability_from_rule(instance, str(data["availability_rule"]))

    _validate_available_cars_by_city(instance, available)
    description = str(data.get("description", "Configured city-car pickup availability."))
    return CityCarAvailabilityScenario(
        name=name,
        available_cars_by_city=available,
        description=description,
        source=source,
    )


def load_city_car_availability_scenarios(
    instance: CarsInstance,
    path: str | Path,
) -> tuple[CityCarAvailabilityScenario, ...]:
    """Load pickup-availability scenarios from a JSON config file."""

    config_path = Path(path)
    with config_path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("city-car availability config must be a JSON object")
    scenarios = data.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError("city-car availability config requires a nonempty scenarios list")

    loaded: list[CityCarAvailabilityScenario] = []
    seen: set[str] = set()
    for index, scenario_data in enumerate(scenarios):
        if not isinstance(scenario_data, dict):
            raise ValueError(
                f"city-car availability config scenario at index {index} must be an object"
            )
        scenario = city_car_availability_scenario_from_mapping(
            instance,
            scenario_data,
            source=str(config_path),
        )
        if scenario.name in seen:
            raise ValueError(f"duplicate city-car availability scenario name: {scenario.name}")
        seen.add(scenario.name)
        loaded.append(scenario)
    return tuple(loaded)


def apply_city_car_availability_definition(
    instance: CarsInstance,
    scenario: CityCarAvailabilityScenario,
) -> CarsInstance:
    """Clone an instance using an already built pickup-availability scenario."""

    return with_city_car_availability(
        instance,
        scenario.available_cars_by_city,
        name_suffix=scenario.name,
    )


def return_set_scenario(instance: CarsInstance, scenario: str) -> ReturnSetScenario:
    """Build a named return-city scenario for an instance."""

    if scenario == "paper_odd":
        return ReturnSetScenario(
            name=scenario,
            returnable_cities=frozenset(range(1, instance.n_cities + 1, 2)),
            description="SBPO 2025 default: odd 1-based city ids.",
        )
    if scenario == "all":
        return ReturnSetScenario(
            name=scenario,
            returnable_cities=frozenset(range(1, instance.n_cities + 1)),
            description="Relaxed variant: every city can receive returns.",
        )
    if scenario == "start_only":
        return ReturnSetScenario(
            name=scenario,
            returnable_cities=frozenset({1}),
            description="Constrained variant: only city 1 can receive returns.",
        )
    if scenario == "paper_even":
        return ReturnSetScenario(
            name=scenario,
            returnable_cities=frozenset(range(2, instance.n_cities + 1, 2)),
            description="Diagnostic variant: even 1-based city ids can receive returns.",
        )
    raise ValueError(f"unknown return-set scenario: {scenario}")


def return_set_scenario_from_mapping(
    instance: CarsInstance,
    data: dict[str, Any],
    *,
    source: str = "config",
) -> ReturnSetScenario:
    """Build a configured return-city scenario from JSON-like data."""

    name = str(data.get("name", "")).strip()
    if not name:
        raise ValueError("return-set config scenario requires a nonempty name")
    has_explicit_cities = "returnable_cities" in data
    has_rule = "returnable_rule" in data
    if has_explicit_cities == has_rule:
        raise ValueError(
            f"return-set scenario {name!r} requires exactly one of "
            "returnable_cities or returnable_rule"
        )
    if has_explicit_cities:
        raw_cities = data["returnable_cities"]
        if isinstance(raw_cities, (str, bytes)) or not isinstance(raw_cities, list):
            raise ValueError(f"return-set scenario {name!r} returnable_cities must be a list")
        cities = [int(city) for city in raw_cities]
        if len(set(cities)) != len(cities):
            raise ValueError(f"return-set scenario {name!r} contains duplicate city ids")
        normalized = frozenset(cities)
    else:
        normalized = _returnable_cities_from_rule(instance, str(data["returnable_rule"]))
    _validate_returnable_cities(instance, normalized)
    description = str(data.get("description", "Explicit configured return-city set."))
    return ReturnSetScenario(
        name=name,
        returnable_cities=normalized,
        description=description,
        source=source,
    )


def load_return_set_scenarios(instance: CarsInstance, path: str | Path) -> tuple[ReturnSetScenario, ...]:
    """Load explicit return-city scenarios from a JSON config file."""

    config_path = Path(path)
    with config_path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("return-set config must be a JSON object")
    scenarios = data.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError("return-set config requires a nonempty scenarios list")

    loaded: list[ReturnSetScenario] = []
    seen: set[str] = set()
    for index, scenario_data in enumerate(scenarios):
        if not isinstance(scenario_data, dict):
            raise ValueError(f"return-set config scenario at index {index} must be an object")
        scenario = return_set_scenario_from_mapping(
            instance,
            scenario_data,
            source=str(config_path),
        )
        if scenario.name in seen:
            raise ValueError(f"duplicate return-set scenario name: {scenario.name}")
        seen.add(scenario.name)
        loaded.append(scenario)
    return tuple(loaded)


def apply_return_set_scenario(instance: CarsInstance, scenario: str) -> tuple[CarsInstance, ReturnSetScenario]:
    """Clone an instance using a named return-set scenario."""

    definition = return_set_scenario(instance, scenario)
    return (
        with_returnable_cities(instance, definition.returnable_cities, name_suffix=scenario),
        definition,
    )


def apply_return_set_definition(
    instance: CarsInstance,
    scenario: ReturnSetScenario,
) -> CarsInstance:
    """Clone an instance using an already built return-set scenario."""

    return with_returnable_cities(instance, scenario.returnable_cities, name_suffix=scenario.name)


def _validate_returnable_cities(instance: CarsInstance, returnable_cities: frozenset[int]) -> None:
    if not returnable_cities:
        raise ValueError("returnable_cities must not be empty")
    invalid = sorted(city for city in returnable_cities if city < 1 or city > instance.n_cities)
    if invalid:
        raise ValueError(f"returnable city ids outside 1..{instance.n_cities}: {invalid}")


def _validate_available_cars_by_city(
    instance: CarsInstance,
    available_cars_by_city: Mapping[int, frozenset[int]],
) -> None:
    expected_cities = set(range(1, instance.n_cities + 1))
    keys = {int(city) for city in available_cars_by_city}
    if keys != expected_cities:
        raise ValueError("available_cars_by_city must contain one entry per 1-based city id")
    expected_cars = set(range(1, instance.n_cars + 1))
    for city, cars in available_cars_by_city.items():
        invalid_cars = sorted(car for car in cars if car not in expected_cars)
        if invalid_cars:
            raise ValueError(
                "available_cars_by_city "
                f"for city {city} contains car ids outside 1..{instance.n_cars}: {invalid_cars}"
            )


def _normalize_travel_costs(
    instance: CarsInstance,
    travel_cost: Mapping[int, Iterable[Iterable[float]]],
) -> dict[int, tuple[tuple[float, ...], ...]]:
    expected_cars = set(range(1, instance.n_cars + 1))
    actual_cars = {int(car) for car in travel_cost}
    if actual_cars != expected_cars:
        raise ValueError("travel_cost must contain one matrix per 1-based car id")
    normalized: dict[int, tuple[tuple[float, ...], ...]] = {}
    for car, matrix in travel_cost.items():
        normalized_rows = tuple(tuple(float(value) for value in row) for row in matrix)
        if len(normalized_rows) != instance.n_cities:
            raise ValueError(f"car {car} travel matrix must have {instance.n_cities} rows")
        for row in normalized_rows:
            if len(row) != instance.n_cities:
                raise ValueError(f"car {car} travel matrix must be {instance.n_cities}x{instance.n_cities}")
            if any(value < 0 for value in row):
                raise ValueError(f"car {car} travel matrix must not contain negative costs")
        normalized[int(car)] = normalized_rows
    return normalized


def _normalize_return_fees(
    instance: CarsInstance,
    return_fee: Mapping[int, Iterable[Iterable[float]]],
) -> dict[int, tuple[tuple[float, ...], ...]]:
    expected_cars = set(range(1, instance.n_cars + 1))
    actual_cars = {int(car) for car in return_fee}
    if actual_cars != expected_cars:
        raise ValueError("return_fee must contain one matrix per 1-based car id")
    normalized: dict[int, tuple[tuple[float, ...], ...]] = {}
    for car, matrix in return_fee.items():
        normalized_rows = tuple(tuple(float(value) for value in row) for row in matrix)
        if len(normalized_rows) != instance.n_cities:
            raise ValueError(f"car {car} return-fee matrix must have {instance.n_cities} rows")
        for row in normalized_rows:
            if len(row) != instance.n_cities:
                raise ValueError(
                    f"car {car} return-fee matrix must be {instance.n_cities}x{instance.n_cities}"
                )
            if any(value < 0 for value in row):
                raise ValueError(f"car {car} return-fee matrix must not contain negative costs")
        normalized[int(car)] = normalized_rows
    return normalized


def _mutable_travel_costs(instance: CarsInstance) -> dict[int, list[list[float]]]:
    return {
        car: [
            [float(value) for value in row]
            for row in matrix
        ]
        for car, matrix in instance.travel_cost.items()
    }


def _mutable_return_fees(instance: CarsInstance) -> dict[int, list[list[float]]]:
    if instance.return_fee is None:
        return {
            car: [
                [0.0 for _target in range(instance.n_cities)]
                for _source in range(instance.n_cities)
            ]
            for car in range(1, instance.n_cars + 1)
        }
    return {
        car: [
            [float(value) for value in row]
            for row in matrix
        ]
        for car, matrix in instance.return_fee.items()
    }


def _freeze_travel_costs(
    travel_cost: Mapping[int, list[list[float]]],
) -> dict[int, tuple[tuple[float, ...], ...]]:
    return {
        int(car): tuple(tuple(float(value) for value in row) for row in matrix)
        for car, matrix in travel_cost.items()
    }


def _freeze_return_fees(
    return_fee: Mapping[int, list[list[float]]],
) -> dict[int, tuple[tuple[float, ...], ...]]:
    return {
        int(car): tuple(tuple(float(value) for value in row) for row in matrix)
        for car, matrix in return_fee.items()
    }


def _validate_arc(
    instance: CarsInstance,
    car: int,
    source_city: int,
    target_city: int,
    *,
    scenario_name: str,
) -> None:
    if car < 1 or car > instance.n_cars:
        raise ValueError(
            f"asymmetric travel scenario {scenario_name!r} car id {car} outside 1..{instance.n_cars}"
        )
    if source_city < 1 or source_city > instance.n_cities:
        raise ValueError(
            f"asymmetric travel scenario {scenario_name!r} source city {source_city} outside 1..{instance.n_cities}"
        )
    if target_city < 1 or target_city > instance.n_cities:
        raise ValueError(
            f"asymmetric travel scenario {scenario_name!r} target city {target_city} outside 1..{instance.n_cities}"
        )
    if source_city == target_city:
        raise ValueError(
            f"asymmetric travel scenario {scenario_name!r} arc source and target must differ"
        )


def _validate_return_cost_key(
    instance: CarsInstance,
    car: int,
    pickup: int,
    dropoff: int,
    *,
    scenario_name: str,
) -> None:
    if car < 1 or car > instance.n_cars:
        raise ValueError(
            f"topology return-cost scenario {scenario_name!r} car id {car} outside 1..{instance.n_cars}"
        )
    if pickup < 1 or pickup > instance.n_cities:
        raise ValueError(
            f"topology return-cost scenario {scenario_name!r} pickup city {pickup} outside 1..{instance.n_cities}"
        )
    if dropoff < 1 or dropoff > instance.n_cities:
        raise ValueError(
            f"topology return-cost scenario {scenario_name!r} dropoff city {dropoff} outside 1..{instance.n_cities}"
        )
    if pickup == dropoff:
        raise ValueError(
            f"topology return-cost scenario {scenario_name!r} pickup and dropoff must differ"
        )


def _returnable_cities_from_rule(instance: CarsInstance, rule: str) -> frozenset[int]:
    normalized_rule = rule.strip().lower()
    if not normalized_rule:
        raise ValueError("returnable_rule must be nonempty")
    if normalized_rule in {"paper_odd", "all", "start_only", "paper_even"}:
        return return_set_scenario(instance, normalized_rule).returnable_cities
    if normalized_rule in {"paper_odd_plus_city_2", "odd_plus_city_2"}:
        cities = set(range(1, instance.n_cities + 1, 2))
        if instance.n_cities >= 2:
            cities.add(2)
        return frozenset(cities)
    if normalized_rule in {"paper_odd_without_last", "odd_without_last"}:
        cities = set(range(1, instance.n_cities + 1, 2))
        if len(cities) > 1:
            cities.remove(max(cities))
        return frozenset(cities)
    raise ValueError(f"unknown returnable_rule: {rule}")


def _availability_from_rule(instance: CarsInstance, rule: str) -> dict[int, frozenset[int]]:
    normalized_rule = rule.strip().lower()
    if not normalized_rule:
        raise ValueError("availability_rule must be nonempty")
    if normalized_rule == "all":
        return _all_cars_by_city(instance)
    if normalized_rule == "city_1_primary_only":
        return _primary_only_at_cities(instance, {1})
    if normalized_rule == "paper_odd_primary_only":
        return _primary_only_at_cities(instance, set(range(1, instance.n_cities + 1, 2)))
    if normalized_rule == "even_primary_only":
        return _primary_only_at_cities(instance, set(range(2, instance.n_cities + 1, 2)))
    if normalized_rule == "last_city_primary_only":
        return _primary_only_at_cities(instance, {instance.n_cities})
    raise ValueError(f"unknown availability_rule: {rule}")


def _all_cars_by_city(instance: CarsInstance) -> dict[int, frozenset[int]]:
    all_cars = frozenset(range(1, instance.n_cars + 1))
    return {
        city: all_cars
        for city in range(1, instance.n_cities + 1)
    }


def _primary_only_at_cities(
    instance: CarsInstance,
    restricted_cities: set[int],
) -> dict[int, frozenset[int]]:
    all_cars = frozenset(range(1, instance.n_cars + 1))
    primary = frozenset({1})
    return {
        city: primary if city in restricted_cities else all_cars
        for city in range(1, instance.n_cities + 1)
    }
