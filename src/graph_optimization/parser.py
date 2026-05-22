"""Parser for CaRSLIB `.car` instance files."""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from pathlib import Path

from .cars import CarsInstance


@dataclass(frozen=True)
class ParsedCarsFile:
    instance: CarsInstance
    headers: dict[str, str]
    city_ids: tuple[int, ...]


def read_car_file(path: str | Path, *, returnable_rule: str = "paper_odd") -> ParsedCarsFile:
    """Read a CaRSLIB instance.

    The file format is TSPLIB-like. City ids in the archive are zero-based; the
    returned `CarsInstance` uses 1-based ids. `paper_odd` follows the SBPO 2025
    paper convention after conversion, so returnable cities are 1, 3, 5, ...
    """

    path = Path(path)
    lines = [line.strip() for line in path.read_text(encoding="utf-8", errors="replace").splitlines()]
    headers: dict[str, str] = {}
    index = 0
    while index < len(lines):
        line = lines[index]
        if line in {"NODE_COORD_SECTION", "EDGE_WEIGHT_SECTION"}:
            break
        if ":" in line:
            key, value = line.split(":", 1)
            headers[key.strip()] = value.strip()
        index += 1

    n_cities = int(headers["DIMENSION"])
    n_cars = int(headers["CARS_NUMBER"])
    weight_type = headers["EDGE_WEIGHT_TYPE"].upper()
    weight_format = headers["EDGE_WEIGHT_FORMAT"].upper()

    coords: list[tuple[int, float, float]] = []
    if index < len(lines) and lines[index] == "NODE_COORD_SECTION":
        index += 1
        for _ in range(n_cities):
            city, x, y = lines[index].split()
            coords.append((int(city), float(x), float(y)))
            index += 1

    if lines[index] != "EDGE_WEIGHT_SECTION":
        raise ValueError(f"{path}: expected EDGE_WEIGHT_SECTION")
    index += 1

    edge_data: dict[int, list[list[int]] | list[int]] = {}
    for _ in range(n_cars):
        car_id = int(lines[index])
        index += 1
        if weight_format == "FULL_MATRIX":
            matrix = []
            for _row in range(n_cities):
                matrix.append([int(value) for value in lines[index].split()])
                index += 1
            edge_data[car_id] = matrix
        elif weight_format == "VECTOR":
            edge_data[car_id] = [int(value) for value in lines[index].split()]
            index += 1
        else:
            raise ValueError(f"{path}: unsupported EDGE_WEIGHT_FORMAT {weight_format}")

    if lines[index] != "RETURN_RATE_SECTION":
        raise ValueError(f"{path}: expected RETURN_RATE_SECTION")
    index += 1

    return_data: dict[int, list[list[int]] | list[int]] = {}
    for _ in range(n_cars):
        car_id = int(lines[index])
        index += 1
        if weight_format == "FULL_MATRIX":
            matrix = []
            for _row in range(n_cities):
                matrix.append([int(value) for value in lines[index].split()])
                index += 1
            return_data[car_id] = matrix
        else:
            return_data[car_id] = [int(value) for value in lines[index].split()]
            index += 1

    city_ids = tuple(city for city, _x, _y in coords) if coords else tuple(range(n_cities))
    travel_cost = _build_travel_matrices(edge_data, coords, n_cities, n_cars, weight_type, weight_format)
    return_fee = _build_return_matrices(return_data, n_cities, n_cars, weight_format)

    return ParsedCarsFile(
        instance=CarsInstance(
            name=headers.get("NAME", path.stem).replace(".car", ""),
            n_cities=n_cities,
            n_cars=n_cars,
            travel_cost=travel_cost,
            return_fee=return_fee,
            returnable_cities=_returnable_cities(n_cities, returnable_rule),
        ),
        headers=headers,
        city_ids=city_ids,
    )


def _build_travel_matrices(
    edge_data: dict[int, list[list[int]] | list[int]],
    coords: list[tuple[int, float, float]],
    n_cities: int,
    n_cars: int,
    weight_type: str,
    weight_format: str,
) -> dict[int, list[list[float]]]:
    if weight_format == "FULL_MATRIX":
        return {car + 1: edge_data[car] for car in range(n_cars)}  # type: ignore[return-value]

    if weight_type != "EUC_2D":
        raise ValueError(f"VECTOR format is only implemented for EUC_2D, got {weight_type}")
    if len(coords) != n_cities:
        raise ValueError("EUC_2D VECTOR instances need NODE_COORD_SECTION")

    distances = [[0 for _ in range(n_cities)] for _ in range(n_cities)]
    for i, (_city_i, xi, yi) in enumerate(coords):
        for j, (_city_j, xj, yj) in enumerate(coords):
            distances[i][j] = int(sqrt((xi - xj) ** 2 + (yi - yj) ** 2) + 0.5)

    matrices: dict[int, list[list[float]]] = {}
    for car in range(n_cars):
        vector = edge_data[car]
        if not isinstance(vector, list) or len(vector) != n_cities or isinstance(vector[0], list):
            raise ValueError("invalid VECTOR edge data")
        matrices[car + 1] = [
            [0 if i == j else ((2 * vector[i] + 3 * vector[j]) // 3) + distances[i][j] for j in range(n_cities)]
            for i in range(n_cities)
        ]
    return matrices


def _build_return_matrices(
    return_data: dict[int, list[list[int]] | list[int]],
    n_cities: int,
    n_cars: int,
    weight_format: str,
) -> dict[int, list[list[float]]]:
    if weight_format == "FULL_MATRIX":
        return {car + 1: return_data[car] for car in range(n_cars)}  # type: ignore[return-value]

    matrices: dict[int, list[list[float]]] = {}
    for car in range(n_cars):
        vector = return_data[car]
        if not isinstance(vector, list) or len(vector) != n_cities or isinstance(vector[0], list):
            raise ValueError("invalid VECTOR return-rate data")
        matrices[car + 1] = [
            [0 if i == j else (2 * vector[i] + 3 * vector[j]) // 3 for j in range(n_cities)]
            for i in range(n_cities)
        ]
    return matrices


def _returnable_cities(n_cities: int, rule: str) -> frozenset[int]:
    if rule == "paper_odd":
        return frozenset(range(1, n_cities + 1, 2))
    if rule == "source_odd":
        return frozenset(city + 1 for city in range(n_cities) if city % 2 == 1)
    if rule == "all":
        return frozenset(range(1, n_cities + 1))
    raise ValueError(f"unknown returnable rule: {rule}")
