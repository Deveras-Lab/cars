"""Helpers for the benchmark tables extracted from the paper."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from typing import Iterable


@dataclass(frozen=True)
class BenchmarkRow:
    name: str
    n_cities: int
    n_cars: int
    glpk_min: float
    glpk_time_s: float
    glpk_gap_percent: float
    memetic_min: float
    memetic_mean: float
    memetic_frequency: int
    memetic_time_s: float

    @property
    def memetic_delta(self) -> float:
        return self.memetic_min - self.glpk_min


def read_results(path: str | Path) -> list[BenchmarkRow]:
    rows: list[BenchmarkRow] = []
    with Path(path).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows.append(
                BenchmarkRow(
                    name=row["name"],
                    n_cities=int(row["n_cities"]),
                    n_cars=int(row["n_cars"]),
                    glpk_min=float(row["glpk_min"]),
                    glpk_time_s=float(row["glpk_time_s"]),
                    glpk_gap_percent=float(row["glpk_gap_percent"]),
                    memetic_min=float(row["memetic_min"]),
                    memetic_mean=float(row["memetic_mean"]),
                    memetic_frequency=int(row["memetic_frequency"]),
                    memetic_time_s=float(row["memetic_time_s"]),
                )
            )
    return rows


def summarize_results(rows: Iterable[BenchmarkRow]) -> dict[str, float | int]:
    materialized = list(rows)
    if not materialized:
        return {
            "count": 0,
            "glpk_gap_zero": 0,
            "memetic_better": 0,
            "glpk_better": 0,
            "ties": 0,
            "avg_glpk_time_s": 0.0,
            "avg_memetic_time_s": 0.0,
        }

    return {
        "count": len(materialized),
        "glpk_gap_zero": sum(1 for row in materialized if row.glpk_gap_percent == 0),
        "memetic_better": sum(1 for row in materialized if row.memetic_delta < 0),
        "glpk_better": sum(1 for row in materialized if row.memetic_delta > 0),
        "ties": sum(1 for row in materialized if row.memetic_delta == 0),
        "avg_glpk_time_s": mean(row.glpk_time_s for row in materialized),
        "avg_memetic_time_s": mean(row.memetic_time_s for row in materialized),
    }
