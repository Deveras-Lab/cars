#!/usr/bin/env python3
"""Build exploratory profiles for the 58 historical CaRS instances."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    manifest_path = Path(args.manifest)
    output_path = Path(args.output)
    rows = _read_manifest(manifest_path)
    profiles = [_profile_row(row) for row in rows]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(profiles[0]))
        writer.writeheader()
        writer.writerows(profiles)
    print(f"wrote {len(profiles)} rows to {_relative(output_path)}")
    return 0


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default=str(ROOT / "data" / "manifests" / "historical_58_instances.csv"))
    parser.add_argument("--output", default=str(ROOT / "data" / "processed" / "instance_profile.csv"))
    return parser.parse_args(argv)


def _read_manifest(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _profile_row(manifest_row: dict[str, str]) -> dict[str, Any]:
    normalized_path = Path(manifest_row["normalized_path"])
    if not normalized_path.is_absolute():
        normalized_path = ROOT / normalized_path
    data = json.loads(normalized_path.read_text(encoding="utf-8"))
    n = int(data["n_cities"])
    m = int(data["n_cars"])
    travel = _tensor_layers(data["travel_cost"], m)
    returns = _tensor_layers(data["return_cost"], m)
    travel_values = _off_diagonal_values(travel, n, m)
    return_values = _off_diagonal_values(returns, n, m)
    win_counts = _best_car_win_counts(travel, n, m)
    max_wins = max(win_counts) if win_counts else 0
    directed_edges = n * (n - 1)
    returnable_count = sum(1 for allowed in data["return_allowed"] if allowed)
    return {
        "instance_id": data["instance_id"],
        "class": data["class"],
        "n_cities": n,
        "n_cars": m,
        "source_sha256": data["source_sha256"],
        "semantic_profile": data["semantic_profile"],
        "historical_return_profile": data["historical_return_profile"],
        "returnable_count": returnable_count,
        "returnable_ratio": _ratio(returnable_count, n),
        "travel_symmetric": _is_symmetric(travel, n, m),
        "return_symmetric": _is_symmetric(returns, n, m),
        "travel_min": min(travel_values),
        "travel_max": max(travel_values),
        "return_min": min(return_values),
        "return_max": max(return_values),
        "dominant_car_edge_count": max_wins,
        "dominant_car_edge_ratio": _ratio(max_wins, directed_edges),
        "car_edge_win_counts": json.dumps(win_counts, separators=(",", ":")),
        "competitive_car_count": sum(1 for count in win_counts if count > 0),
        "reuse_potential_proxy": _ratio(max_wins, max(1, n)),
    }


def _off_diagonal_values(tensor: list[list[list[float]]], n: int, m: int) -> list[float]:
    return [
        float(tensor[car][i][j])
        for car in range(m)
        for i in range(n)
        for j in range(n)
        if i != j
    ]


def _tensor_layers(raw: Any, m: int) -> list[list[list[float]]]:
    if isinstance(raw, dict):
        return [raw[str(car)] for car in range(1, m + 1)]
    return raw


def _is_symmetric(tensor: list[list[list[float]]], n: int, m: int) -> bool:
    return all(
        tensor[car][i][j] == tensor[car][j][i]
        for car in range(m)
        for i in range(n)
        for j in range(n)
    )


def _best_car_win_counts(travel: list[list[list[float]]], n: int, m: int) -> list[int]:
    counts = [0 for _ in range(m)]
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            costs = [travel[car][i][j] for car in range(m)]
            best = min(costs)
            winners = [car for car, cost in enumerate(costs) if cost == best]
            if len(winners) == 1:
                counts[winners[0]] += 1
    return counts


def _ratio(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 0.0
    return round(numerator / denominator, 6)


def _relative(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
