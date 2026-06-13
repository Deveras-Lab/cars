#!/usr/bin/env python3
"""Aggregate raw run CSVs into instance-class behavior tables."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from statistics import mean, median
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

FIELDNAMES = [
    "protocol_label",
    "instance_class",
    "city_count_band",
    "car_count_band",
    "scenario_label",
    "algorithm",
    "config_label",
    "instances",
    "runs",
    "mean_cost",
    "median_cost",
    "mean_gap_to_exact_percent",
    "mean_elapsed_s",
    "mean_evaluations",
    "exact_match_frequency",
    "best_solution_frequency",
    "work_units_kind",
    "evidence_label",
    "analysis_scope",
]

REQUIRED_COLUMNS = {
    "protocol_label",
    "algorithm",
    "config_label",
    "name",
    "cities",
    "cars",
    "elapsed_s",
    "evaluations",
    "work_units_kind",
    "evidence_label",
    "analysis_scope",
}

MIX_GUARD_COLUMNS = [
    "max_evaluations",
    "parameter_signature",
    "budget_note",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Raw run CSV path relative to the repository root.")
    parser.add_argument("--output", required=True, help="Output CSV path relative to the repository root.")
    parser.add_argument("--protocol-label", required=True)
    parser.add_argument(
        "--scenario-label",
        default=None,
        help="Override scenario label for rows without scenario/scenario_label columns.",
    )
    parser.add_argument(
        "--city-band-size",
        type=int,
        default=0,
        help="Positive band width for city counts; 0 keeps exact city counts.",
    )
    parser.add_argument(
        "--car-band-size",
        type=int,
        default=0,
        help="Positive band width for car counts; 0 keeps exact car counts.",
    )
    parser.add_argument(
        "--max-evaluations",
        type=int,
        default=None,
        help="Optional filter for one hard-budget value before aggregation.",
    )
    args = parser.parse_args()

    try:
        rows = _read_csv(_resolve(args.input))
        rows = _filter_rows(rows, max_evaluations=args.max_evaluations)
        output_rows = build_instance_class_behavior_rows(
            rows,
            protocol_label=args.protocol_label,
            scenario_label=args.scenario_label,
            city_band_size=args.city_band_size,
            car_band_size=args.car_band_size,
        )
        output = _resolve(args.output)
        _write_csv(output, output_rows)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(f"wrote {len(output_rows)} instance-class behavior rows to {_display_path(output)}")
    return 0


def _filter_rows(
    rows: list[dict[str, str]],
    *,
    max_evaluations: int | None,
) -> list[dict[str, str]]:
    if max_evaluations is None:
        return rows
    filtered = [row for row in rows if row.get("max_evaluations", "") == str(max_evaluations)]
    if not filtered:
        raise ValueError(f"no rows matched --max-evaluations {max_evaluations}")
    return filtered


def build_instance_class_behavior_rows(
    rows: list[dict[str, str]],
    *,
    protocol_label: str,
    scenario_label: str | None = None,
    city_band_size: int = 0,
    car_band_size: int = 0,
) -> list[dict[str, Any]]:
    if city_band_size < 0 or car_band_size < 0:
        raise ValueError("band sizes must be nonnegative")
    _validate_input(rows)

    grouped: dict[tuple[str, str, str, str, str, str], list[dict[str, Any]]] = {}
    for row in rows:
        if row.get("status", "ok") != "ok":
            raise ValueError(f"non-ok row cannot be aggregated: {row.get('name', '<unknown>')}")
        normalized = _normalize_row(
            row,
            scenario_label=scenario_label,
            city_band_size=city_band_size,
            car_band_size=car_band_size,
        )
        key = (
            normalized["source_protocol_label"],
            normalized["instance_class"],
            normalized["city_count_band"],
            normalized["car_count_band"],
            normalized["scenario_label"],
            normalized["algorithm"],
            normalized["config_label"],
        )
        grouped.setdefault(key, []).append(normalized)

    output = []
    for key in sorted(grouped):
        group = grouped[key]
        _guard_unmixed(group, "work_units_kind")
        _guard_unmixed(group, "evidence_label")
        _guard_unmixed(group, "analysis_scope")
        for column in MIX_GUARD_COLUMNS:
            _guard_unmixed(group, column)

        costs = [float(row["best_cost"]) for row in group]
        gaps = [gap for row in group if (gap := row["gap_to_exact_percent"]) is not None]
        exact_eligible = [row for row in group if row["exact_reference_available"]]
        first = group[0]
        output.append(
            {
                "protocol_label": protocol_label,
                "instance_class": first["instance_class"],
                "city_count_band": first["city_count_band"],
                "car_count_band": first["car_count_band"],
                "scenario_label": first["scenario_label"],
                "algorithm": first["algorithm"],
                "config_label": first["config_label"],
                "instances": len({row["name"] for row in group}),
                "runs": len(group),
                "mean_cost": _format_float(mean(costs)),
                "median_cost": _format_float(median(costs)),
                "mean_gap_to_exact_percent": "" if not gaps else _format_float(mean(gaps)),
                "mean_elapsed_s": _format_float(mean(float(row["elapsed_s"]) for row in group)),
                "mean_evaluations": _format_float(mean(float(row["evaluations"]) for row in group)),
                "exact_match_frequency": ""
                if not exact_eligible
                else _format_float(_exact_match_frequency(exact_eligible)),
                "best_solution_frequency": _format_float(_best_solution_frequency(group)),
                "work_units_kind": first["work_units_kind"],
                "evidence_label": first["evidence_label"],
                "analysis_scope": first["analysis_scope"],
            }
        )
    if not output:
        raise ValueError("no rows available after aggregation")
    return output


def _validate_input(rows: list[dict[str, str]]) -> None:
    if not rows:
        raise ValueError("input CSV has no data rows")
    headers = set(rows[0])
    missing = sorted(REQUIRED_COLUMNS - headers)
    if "class" not in headers and "instance_class" not in headers:
        missing.append("class or instance_class")
    if "best_cost" not in headers and "cost" not in headers:
        missing.append("best_cost or cost")
    if missing:
        raise ValueError(f"input CSV missing required columns: {', '.join(missing)}")


def _normalize_row(
    row: dict[str, str],
    *,
    scenario_label: str | None,
    city_band_size: int,
    car_band_size: int,
) -> dict[str, Any]:
    cost = _required_float(row, "best_cost" if row.get("best_cost", "") != "" else "cost")
    gap = _optional_float(row.get("gap_to_exact_percent"))
    exact_cost = _optional_float(row.get("exact_cost"))
    exact_reference_available = gap is not None or exact_cost is not None
    return {
        "source_protocol_label": _required_text(row, "protocol_label"),
        "instance_class": _first_text(row, "class", "instance_class"),
        "city_count_band": _count_band(_required_int(row, "cities"), city_band_size),
        "car_count_band": _count_band(_required_int(row, "cars"), car_band_size),
        "scenario_label": _scenario_label(row, scenario_label),
        "algorithm": _required_text(row, "algorithm"),
        "config_label": _required_text(row, "config_label"),
        "name": _required_text(row, "name"),
        "best_cost": cost,
        "gap_to_exact_percent": gap,
        "exact_cost": exact_cost,
        "exact_reference_available": exact_reference_available,
        "exact_match": _is_exact_match(cost, gap, exact_cost),
        "elapsed_s": _required_float(row, "elapsed_s"),
        "evaluations": _required_float(row, "evaluations"),
        "work_units_kind": _required_text(row, "work_units_kind"),
        "evidence_label": _required_text(row, "evidence_label"),
        "analysis_scope": _required_text(row, "analysis_scope"),
        "max_evaluations": row.get("max_evaluations", ""),
        "parameter_signature": row.get("parameter_signature", ""),
        "budget_note": row.get("budget_note", ""),
    }


def _scenario_label(row: dict[str, str], override: str | None) -> str:
    if override:
        return override
    value = row.get("scenario_label") or row.get("scenario") or "base"
    value = value.strip()
    if not value:
        return "base"
    return value


def _count_band(count: int, band_size: int) -> str:
    if band_size <= 0:
        return str(count)
    start = ((count - 1) // band_size) * band_size + 1
    end = start + band_size - 1
    return f"{start}-{end}"


def _guard_unmixed(rows: list[dict[str, Any]], column: str) -> None:
    values = {str(row.get(column, "")) for row in rows if str(row.get(column, "")) != ""}
    if len(values) > 1:
        raise ValueError(f"mixed {column} values in one instance-class behavior group: {sorted(values)}")


def _exact_match_frequency(rows: list[dict[str, Any]]) -> float:
    return sum(1 for row in rows if row["exact_match"]) / len(rows)


def _best_solution_frequency(rows: list[dict[str, Any]]) -> float:
    best_by_instance: dict[str, float] = {}
    for row in rows:
        name = row["name"]
        cost = float(row["best_cost"])
        best_by_instance[name] = min(best_by_instance.get(name, cost), cost)
    best_rows = sum(
        1 for row in rows if abs(float(row["best_cost"]) - best_by_instance[row["name"]]) <= 1e-9
    )
    return best_rows / len(rows)


def _is_exact_match(cost: float, gap: float | None, exact_cost: float | None) -> bool:
    if gap is not None:
        return abs(gap) <= 1e-9
    if exact_cost is not None:
        return abs(cost - exact_cost) <= 1e-9
    return False


def _first_text(row: dict[str, str], *columns: str) -> str:
    for column in columns:
        value = row.get(column, "").strip()
        if value:
            return value
    raise ValueError(f"missing required text column value: {' or '.join(columns)}")


def _required_text(row: dict[str, str], column: str) -> str:
    value = row.get(column, "").strip()
    if not value:
        raise ValueError(f"missing required text value: {column}")
    return value


def _required_int(row: dict[str, str], column: str) -> int:
    value = _required_float(row, column)
    if int(value) != value:
        raise ValueError(f"{column} must be an integer count: {value}")
    return int(value)


def _required_float(row: dict[str, str], column: str) -> float:
    value = row.get(column, "")
    if value == "":
        raise ValueError(f"missing required numeric value: {column}")
    return float(value)


def _optional_float(value: str | None) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def _format_float(value: float) -> str:
    return f"{value:.6f}"


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"no rows to write: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _resolve(path: str) -> Path:
    value = Path(path)
    if value.is_absolute():
        return value
    return ROOT / value


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
