#!/usr/bin/env python3
"""Normalize the 58 historical CaRS instances to versioned JSON."""

from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import INTENDED_CORRECTED  # noqa: E402
from graph_optimization.parser import read_car_file  # noqa: E402


EXPECTED_BASE_NAMES = (
    "Mauritania10",
    "Colombia11",
    "Angola12",
    "Peru13",
    "Libia14",
    "BrasilRJ14",
    "Congo15",
    "Argentina16",
    "EUA17",
    "Bolivia10",
    "AfricaSul11",
    "Niger12",
    "Mongolia13",
    "Indonesia14",
    "Argelia15",
    "India16",
    "China17",
    "Etiopia10",
    "Mali11",
    "Chade12",
    "Ira13",
    "Mexico14",
    "Sudao15",
    "Australia16",
    "Canada17",
    "Arabia14",
    "Cazaquistao15",
    "Brasil16",
    "Russia17",
)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    instances_dir = Path(args.instances_dir)
    output_dir = Path(args.output_dir)
    manifest_path = Path(args.manifest)
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    for class_name, suffix in (("euclidean", "e"), ("noneuclidean", "n")):
        for base_name in EXPECTED_BASE_NAMES:
            instance_id = f"{base_name}{suffix}"
            path = instances_dir / class_name / f"{instance_id}.car"
            if not path.exists():
                raise FileNotFoundError(f"missing historical instance: {path}")
            parsed = read_car_file(path, returnable_rule="paper_odd")
            instance = parsed.instance
            original_city_ids = _original_1_based_ids(parsed.city_ids)
            return_allowed = [city_id % 2 == 1 for city_id in original_city_ids]
            source_sha = _sha256(path)
            normalized = {
                "schema_version": 1,
                "instance_id": instance_id,
                "class": class_name,
                "n_cities": instance.n_cities,
                "n_cars": instance.n_cars,
                "original_city_ids": original_city_ids,
                "travel_cost": instance.travel_cost,
                "return_cost": instance.return_fee,
                "return_allowed": return_allowed,
                "available": [
                    [instance.can_pickup(car, city) for car in range(1, instance.n_cars + 1)]
                    for city in range(1, instance.n_cities + 1)
                ],
                "coordinates": None,
                "source_path": str(path.relative_to(ROOT)),
                "source_sha256": source_sha,
                "parser_version": "carslib_parser_v1",
                "semantic_profile": INTENDED_CORRECTED,
                "historical_return_profile": "original_1_based_odd_city_ids",
                "headers": parsed.headers,
            }
            out_path = output_dir / class_name / f"{instance_id}.json"
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(normalized, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            rows.append(
                {
                    "instance_id": instance_id,
                    "base_name": base_name,
                    "class": class_name,
                    "suffix": suffix,
                    "source_path": str(path.relative_to(ROOT)),
                    "normalized_path": _relative(out_path),
                    "n_cities": instance.n_cities,
                    "n_cars": instance.n_cars,
                    "source_sha256": source_sha,
                    "normalized_sha256": _sha256(out_path),
                    "semantic_profile": INTENDED_CORRECTED,
                    "historical_return_profile": "original_1_based_odd_city_ids",
                    "returnable_count": sum(return_allowed),
                }
            )

    _write_csv(manifest_path, rows)
    print(f"wrote {len(rows)} rows to {_relative(manifest_path)}")
    return 0


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instances-dir", default=str(ROOT / "data" / "instances"))
    parser.add_argument("--output-dir", default=str(ROOT / "data" / "normalized"))
    parser.add_argument("--manifest", default=str(ROOT / "data" / "manifests" / "historical_58_instances.csv"))
    return parser.parse_args(argv)


def _original_1_based_ids(city_ids: tuple[int, ...]) -> list[int]:
    if not city_ids:
        return []
    if min(city_ids) == 0:
        return [city + 1 for city in city_ids]
    return [int(city) for city in city_ids]


def _sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _relative(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError("no rows to write")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    raise SystemExit(main())
