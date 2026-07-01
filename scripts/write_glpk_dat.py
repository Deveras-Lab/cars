#!/usr/bin/env python3
"""Write GLPK/MathProg data files from normalized CaRS JSON instances."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any, Mapping


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import (  # noqa: E402
    INTENDED_CORRECTED,
    PAPER_GAMMA_REVERSED,
    PAPER_LITERAL,
    PAPER_ODD_RETURNS,
    PAPER_SINGLE_CAR_ALLOWED,
    CarsInstance,
)


CORRECTED = "corrected"
PAPER_LITERAL_FAMILY = "paper_literal"
MODEL_FAMILIES = (CORRECTED, PAPER_LITERAL_FAMILY)
PAPER_DIAGNOSTIC_PROFILES = {
    PAPER_LITERAL: {
        "enforce_odd_returns": 0,
        "gamma_reversed": 0,
        "allow_single_car": 0,
    },
    PAPER_ODD_RETURNS: {
        "enforce_odd_returns": 1,
        "gamma_reversed": 0,
        "allow_single_car": 0,
    },
    PAPER_GAMMA_REVERSED: {
        "enforce_odd_returns": 0,
        "gamma_reversed": 1,
        "allow_single_car": 0,
    },
    PAPER_SINGLE_CAR_ALLOWED: {
        "enforce_odd_returns": 0,
        "gamma_reversed": 0,
        "allow_single_car": 1,
    },
}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    instance_path = Path(args.instance)
    output_path = Path(args.output)
    instance, payload = load_normalized_instance(instance_path)
    root = args.root if args.root is not None else _default_root(instance)
    data = mathprog_data(
        instance,
        root=root,
        model_family=args.model_family,
        diagnostic_profile=args.diagnostic_profile,
        source_path=instance_path,
        normalized_payload=payload,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(data, encoding="utf-8")
    print(f"wrote {_display(output_path)}")
    return 0


def load_normalized_instance(path: str | Path) -> tuple[CarsInstance, dict[str, Any]]:
    """Load a Phase-1 normalized JSON instance as a validated CarsInstance."""

    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"normalized instance does not exist: {path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid normalized JSON in {path}: {error}") from error

    _require(payload, "schema_version", path)
    if payload["schema_version"] != 1:
        raise ValueError(f"{path}: unsupported schema_version {payload['schema_version']!r}")
    for key in (
        "instance_id",
        "n_cities",
        "n_cars",
        "travel_cost",
        "return_cost",
        "return_allowed",
        "available",
        "semantic_profile",
    ):
        _require(payload, key, path)

    n_cities = _positive_int(payload["n_cities"], f"{path}: n_cities")
    n_cars = _positive_int(payload["n_cars"], f"{path}: n_cars")
    if n_cities < 2:
        raise ValueError(f"{path}: n_cities must be at least 2")
    if len(payload["return_allowed"]) != n_cities:
        raise ValueError(f"{path}: return_allowed must contain {n_cities} entries")
    returnable = frozenset(
        city for city, allowed in enumerate(payload["return_allowed"], start=1) if bool(allowed)
    )
    travel = _matrix_tensor(payload["travel_cost"], n_cars, n_cities, f"{path}: travel_cost")
    returns = _matrix_tensor(payload["return_cost"], n_cars, n_cities, f"{path}: return_cost")
    available = _available_by_city(payload["available"], n_cities, n_cars, str(path))

    instance = CarsInstance(
        name=str(payload["instance_id"]),
        n_cities=n_cities,
        n_cars=n_cars,
        travel_cost=travel,
        return_fee=returns,
        returnable_cities=returnable,
        available_cars_by_city=available,
        semantic_profile=str(payload["semantic_profile"]),
    )
    return instance, payload


def mathprog_data(
    instance: CarsInstance,
    *,
    root: int,
    model_family: str,
    diagnostic_profile: str | None = None,
    source_path: str | Path | None = None,
    normalized_payload: Mapping[str, Any] | None = None,
) -> str:
    """Serialize an instance to a GMPL data file for the selected model family."""

    if model_family not in MODEL_FAMILIES:
        raise ValueError(f"model_family must be one of: {', '.join(MODEL_FAMILIES)}")
    if root < 1 or root > instance.n_cities:
        raise ValueError(f"root city {root} outside 1..{instance.n_cities}")
    if model_family == CORRECTED and not instance.can_return(root):
        raise ValueError(f"corrected model root must be returnable: {root}")

    semantic_profile = (
        INTENDED_CORRECTED
        if model_family == CORRECTED
        else (diagnostic_profile or PAPER_LITERAL)
    )
    lines = _provenance_comments(
        instance,
        model_family=model_family,
        semantic_profile=semantic_profile,
        root=root,
        source_path=source_path,
        normalized_payload=normalized_payload,
    )
    lines.extend(
        [
            "data;",
            f"param n := {instance.n_cities};",
            f"param m := {instance.n_cars};",
            f"param root := {root};",
        ]
    )

    if model_family == PAPER_LITERAL_FAMILY:
        if semantic_profile not in PAPER_DIAGNOSTIC_PROFILES:
            raise ValueError(
                "diagnostic_profile for paper_literal data must be one of: "
                + ", ".join(sorted(PAPER_DIAGNOSTIC_PROFILES))
            )
        for name, value in PAPER_DIAGNOSTIC_PROFILES[semantic_profile].items():
            lines.append(f"param {name} := {value};")

    lines.extend(_vector_param("returnable", _returnable_values(instance)))
    if model_family == CORRECTED:
        lines.extend(_availability_param(instance))
    lines.extend(_tensor_param("d", instance.travel_cost, instance.n_cars, instance.n_cities))
    if instance.return_fee is None:
        raise ValueError("MathProg data requires return_fee matrices")
    lines.extend(_tensor_param("gamma", instance.return_fee, instance.n_cars, instance.n_cities))
    lines.append("end;")
    return "\n".join(lines) + "\n"


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instance", required=True, help="Normalized JSON instance path")
    parser.add_argument("--output", required=True, help="Output .dat path")
    parser.add_argument("--root", type=int, help="Fixed root city for this solve")
    parser.add_argument(
        "--model-family",
        choices=MODEL_FAMILIES,
        default=CORRECTED,
        help="Target MathProg model family",
    )
    parser.add_argument(
        "--diagnostic-profile",
        choices=tuple(sorted(PAPER_DIAGNOSTIC_PROFILES)),
        default=PAPER_LITERAL,
        help="Diagnostic semantic profile for paper_literal data",
    )
    return parser.parse_args(argv)


def _provenance_comments(
    instance: CarsInstance,
    *,
    model_family: str,
    semantic_profile: str,
    root: int,
    source_path: str | Path | None,
    normalized_payload: Mapping[str, Any] | None,
) -> list[str]:
    comments = [
        "# generated_by: scripts/write_glpk_dat.py",
        f"# instance_id: {instance.name}",
        f"# semantic_profile: {semantic_profile}",
        f"# source_semantic_profile: {instance.semantic_profile}",
        f"# model_family: {model_family}",
        f"# root: {root}",
    ]
    if source_path is not None:
        comments.append(f"# source_json: {_display(Path(source_path))}")
        comments.append(f"# source_json_sha256: {_sha256(Path(source_path))}")
    if normalized_payload is not None:
        for key in ("source_path", "source_sha256", "parser_version", "historical_return_profile"):
            value = normalized_payload.get(key)
            if value is not None:
                comments.append(f"# {key}: {value}")
    return comments


def _vector_param(name: str, values: Mapping[int, int]) -> list[str]:
    lines = [f"param {name} :="]
    for key in sorted(values):
        lines.append(f"  {key} {values[key]}")
    lines.append(";")
    return lines


def _returnable_values(instance: CarsInstance) -> dict[int, int]:
    return {
        city: 1 if instance.can_return(city) else 0
        for city in range(1, instance.n_cities + 1)
    }


def _availability_param(instance: CarsInstance) -> list[str]:
    lines = ["param avail : " + " ".join(str(car) for car in range(1, instance.n_cars + 1)) + " :="]
    for city in range(1, instance.n_cities + 1):
        values = " ".join(
            "1" if instance.can_pickup(car, city) else "0"
            for car in range(1, instance.n_cars + 1)
        )
        lines.append(f"{city} {values}")
    lines.append(";")
    return lines


def _tensor_param(
    name: str,
    tensor: Mapping[int, list[list[float]]],
    n_cars: int,
    n_cities: int,
) -> list[str]:
    lines = [f"param {name} :="]
    for car in range(1, n_cars + 1):
        lines.append(
            f"[{car},*,*] : "
            + " ".join(str(city) for city in range(1, n_cities + 1))
            + " :="
        )
        for row_id, row in enumerate(tensor[car], start=1):
            values = " ".join(_number(value) for value in row)
            lines.append(f"{row_id} {values}")
    lines.append(";")
    return lines


def _matrix_tensor(
    raw: Any,
    n_cars: int,
    n_cities: int,
    label: str,
) -> dict[int, list[list[float]]]:
    if not isinstance(raw, dict):
        raise ValueError(f"{label} must be an object keyed by 1-based car id")
    expected = {str(car) for car in range(1, n_cars + 1)}
    if set(raw) != expected:
        raise ValueError(f"{label} must contain car keys {sorted(expected)}")
    tensor: dict[int, list[list[float]]] = {}
    for car in range(1, n_cars + 1):
        matrix = raw[str(car)]
        if len(matrix) != n_cities:
            raise ValueError(f"{label}[{car}] must have {n_cities} rows")
        normalized_rows: list[list[float]] = []
        for row_index, row in enumerate(matrix, start=1):
            if len(row) != n_cities:
                raise ValueError(f"{label}[{car}][{row_index}] must have {n_cities} columns")
            normalized_rows.append([float(value) for value in row])
        tensor[car] = normalized_rows
    return tensor


def _available_by_city(raw: Any, n_cities: int, n_cars: int, path: str) -> dict[int, frozenset[int]]:
    if len(raw) != n_cities:
        raise ValueError(f"{path}: available must contain {n_cities} city rows")
    available: dict[int, frozenset[int]] = {}
    for city, row in enumerate(raw, start=1):
        if len(row) != n_cars:
            raise ValueError(f"{path}: available row {city} must contain {n_cars} car flags")
        available[city] = frozenset(
            car for car, allowed in enumerate(row, start=1) if bool(allowed)
        )
    return available


def _default_root(instance: CarsInstance) -> int:
    returnables = sorted(instance.returnable_cities or frozenset())
    if not returnables:
        raise ValueError(f"{instance.name}: no returnable city available for default root")
    return returnables[0]


def _require(payload: Mapping[str, Any], key: str, path: Path) -> None:
    if key not in payload:
        raise ValueError(f"{path}: missing required normalized field {key!r}")


def _positive_int(value: Any, label: str) -> int:
    if not isinstance(value, int) or value < 1:
        raise ValueError(f"{label} must be a positive integer")
    return value


def _number(value: float) -> str:
    if float(value).is_integer():
        return str(int(value))
    return f"{value:.12g}"


def _sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
