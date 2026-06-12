#!/usr/bin/env python3
"""Compare paired route/segment diagnostics for availability heuristic runs."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from statistics import mean, median
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

REQUIRED_COLUMNS = {
    "name",
    "class",
    "path",
    "scenario",
    "scenario_source",
    "cities",
    "cars",
    "algorithm",
    "run",
    "seed",
    "cost",
    "exact_cost",
    "gap_to_exact_percent",
    "solution_segment_count",
    "restricted_city_positions",
    "segment_start_positions",
    "restricted_segment_start_count",
    "restricted_segment_start_ratio",
    "min_available_cars_at_segment_start",
    "mean_available_cars_at_segment_start",
    "segment_start_signature",
    "segment_return_signature",
    "work_units_kind",
    "analysis_scope",
    "status",
}

PAIRED_FIELDNAMES = [
    "analysis_scope",
    "protocol_label",
    "source_analysis_scope",
    "pair_label",
    "budget_label",
    "scenario",
    "scenario_source",
    "first_algorithm",
    "second_algorithm",
    "name",
    "class",
    "path",
    "cities",
    "cars",
    "run",
    "seed",
    "exact_cost",
    "first_cost",
    "second_cost",
    "delta_cost_first_minus_second",
    "first_gap_to_exact_percent",
    "second_gap_to_exact_percent",
    "delta_gap_first_minus_second",
    "relation_for_first",
    "first_solution_segment_count",
    "second_solution_segment_count",
    "delta_solution_segment_count_first_minus_second",
    "first_restricted_segment_start_count",
    "second_restricted_segment_start_count",
    "delta_restricted_segment_start_count_first_minus_second",
    "first_restricted_segment_start_ratio",
    "second_restricted_segment_start_ratio",
    "delta_restricted_segment_start_ratio_first_minus_second",
    "first_min_available_cars_at_segment_start",
    "second_min_available_cars_at_segment_start",
    "delta_min_available_cars_at_segment_start_first_minus_second",
    "first_mean_available_cars_at_segment_start",
    "second_mean_available_cars_at_segment_start",
    "delta_mean_available_cars_at_segment_start_first_minus_second",
    "first_restricted_city_positions",
    "second_restricted_city_positions",
    "first_segment_start_positions",
    "second_segment_start_positions",
    "first_segment_start_signature",
    "second_segment_start_signature",
    "first_segment_return_signature",
    "second_segment_return_signature",
    "work_units_kind",
    "evidence_label",
    "status",
]

SUMMARY_FIELDNAMES = [
    "analysis_scope",
    "protocol_label",
    "pair_label",
    "budget_label",
    "scenario",
    "scenario_source",
    "name",
    "class",
    "path",
    "cities",
    "cars",
    "runs",
    "first_better_runs",
    "second_better_runs",
    "tie_runs",
    "mean_delta_cost_first_minus_second",
    "median_delta_cost_first_minus_second",
    "mean_delta_gap_first_minus_second",
    "median_delta_gap_first_minus_second",
    "first_mean_solution_segment_count",
    "second_mean_solution_segment_count",
    "mean_delta_solution_segment_count_first_minus_second",
    "first_mean_restricted_segment_start_count",
    "second_mean_restricted_segment_start_count",
    "mean_delta_restricted_segment_start_count_first_minus_second",
    "first_mean_restricted_segment_start_ratio",
    "second_mean_restricted_segment_start_ratio",
    "mean_delta_restricted_segment_start_ratio_first_minus_second",
    "first_mean_available_cars_at_segment_start",
    "second_mean_available_cars_at_segment_start",
    "mean_delta_available_cars_at_segment_start_first_minus_second",
    "restricted_city_positions_differ_runs",
    "segment_start_positions_differ_runs",
    "segment_start_signature_differ_runs",
    "segment_return_signature_differ_runs",
    "work_units_kind",
    "evidence_label",
    "status",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Raw city-car availability run CSV.")
    parser.add_argument(
        "--pair",
        action="append",
        required=True,
        help="Pair spec as label:first_algorithm:second_algorithm. Lower cost is better.",
    )
    parser.add_argument(
        "--instance",
        action="append",
        default=[],
        help="Optional instance name to keep. Repeat for multiple names.",
    )
    parser.add_argument("--protocol-label", required=True)
    parser.add_argument("--budget-label", default="")
    parser.add_argument("--evidence-label", default="diagnostic_evidence")
    parser.add_argument("--analysis-scope", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--summary-output", required=True)
    args = parser.parse_args()

    rows = _read_csv(_resolve(args.input))
    _validate_columns(rows)
    pair_specs = [_parse_pair_spec(text) for text in args.pair]
    paired_rows = _paired_rows(
        rows,
        pair_specs,
        keep_instances=set(args.instance),
        protocol_label=args.protocol_label,
        budget_label=args.budget_label or Path(args.input).stem,
        evidence_label=args.evidence_label,
        analysis_scope=args.analysis_scope,
    )
    summary_rows = _summary_rows(
        paired_rows,
        protocol_label=args.protocol_label,
        evidence_label=args.evidence_label,
        analysis_scope=args.analysis_scope,
    )

    _write_csv(_resolve(args.output), paired_rows, PAIRED_FIELDNAMES)
    _write_csv(_resolve(args.summary_output), summary_rows, SUMMARY_FIELDNAMES)
    print(f"wrote {len(paired_rows)} segment diagnostic paired rows to {_display_path(_resolve(args.output))}")
    print(
        f"wrote {len(summary_rows)} segment diagnostic summary rows to "
        f"{_display_path(_resolve(args.summary_output))}"
    )
    return 0


def _parse_pair_spec(text: str) -> dict[str, str]:
    parts = text.split(":")
    if len(parts) != 3:
        raise ValueError("pair format must be label:first_algorithm:second_algorithm")
    return {
        "pair_label": parts[0],
        "first_algorithm": parts[1],
        "second_algorithm": parts[2],
    }


def _paired_rows(
    rows: list[dict[str, str]],
    pair_specs: list[dict[str, str]],
    *,
    keep_instances: set[str],
    protocol_label: str,
    budget_label: str,
    evidence_label: str,
    analysis_scope: str,
) -> list[dict[str, Any]]:
    indexed: dict[tuple[str, str, str, str, str], dict[str, str]] = {}
    for row in rows:
        if row["algorithm"] == "exact_dp" or row["status"] != "ok":
            continue
        if keep_instances and row["name"] not in keep_instances:
            continue
        key = _row_key(row)
        if key in indexed:
            raise ValueError(f"duplicate availability row for key {key}")
        indexed[key] = row

    paired = []
    for spec in pair_specs:
        for key, first in indexed.items():
            name, scenario, run, seed, algorithm = key
            if algorithm != spec["first_algorithm"]:
                continue
            second_key = (name, scenario, run, seed, spec["second_algorithm"])
            second = indexed.get(second_key)
            if second is None:
                raise ValueError(f"missing second row for key {second_key}")
            paired.append(
                _paired_row(
                    first,
                    second,
                    pair_label=spec["pair_label"],
                    first_algorithm=spec["first_algorithm"],
                    second_algorithm=spec["second_algorithm"],
                    protocol_label=protocol_label,
                    budget_label=budget_label,
                    evidence_label=evidence_label,
                    analysis_scope=analysis_scope,
                )
            )
    if not paired:
        raise ValueError("no segment diagnostic paired rows available")
    return sorted(
        paired,
        key=lambda row: (
            row["budget_label"],
            row["pair_label"],
            row["scenario"],
            row["name"],
            int(row["run"]),
        ),
    )


def _paired_row(
    first: dict[str, str],
    second: dict[str, str],
    *,
    pair_label: str,
    first_algorithm: str,
    second_algorithm: str,
    protocol_label: str,
    budget_label: str,
    evidence_label: str,
    analysis_scope: str,
) -> dict[str, Any]:
    _assert_same_pair_context(first, second)
    first_cost = float(first["cost"])
    second_cost = float(second["cost"])
    first_gap = _float_or_none(first.get("gap_to_exact_percent"))
    second_gap = _float_or_none(second.get("gap_to_exact_percent"))
    delta_cost = first_cost - second_cost
    return {
        "analysis_scope": analysis_scope,
        "protocol_label": protocol_label,
        "source_analysis_scope": first["analysis_scope"],
        "pair_label": pair_label,
        "budget_label": budget_label,
        "scenario": first["scenario"],
        "scenario_source": first["scenario_source"],
        "first_algorithm": first_algorithm,
        "second_algorithm": second_algorithm,
        "name": first["name"],
        "class": first["class"],
        "path": first["path"],
        "cities": first["cities"],
        "cars": first["cars"],
        "run": first["run"],
        "seed": first["seed"],
        "exact_cost": _consistent_exact_cost(first, second),
        "first_cost": first_cost,
        "second_cost": second_cost,
        "delta_cost_first_minus_second": delta_cost,
        "first_gap_to_exact_percent": "" if first_gap is None else first_gap,
        "second_gap_to_exact_percent": "" if second_gap is None else second_gap,
        "delta_gap_first_minus_second": (
            "" if first_gap is None or second_gap is None else first_gap - second_gap
        ),
        "relation_for_first": _relation_for_first(delta_cost),
        **_diagnostic_pair_fields(first, second),
        "first_restricted_city_positions": first["restricted_city_positions"],
        "second_restricted_city_positions": second["restricted_city_positions"],
        "first_segment_start_positions": first["segment_start_positions"],
        "second_segment_start_positions": second["segment_start_positions"],
        "first_segment_start_signature": first["segment_start_signature"],
        "second_segment_start_signature": second["segment_start_signature"],
        "first_segment_return_signature": first["segment_return_signature"],
        "second_segment_return_signature": second["segment_return_signature"],
        "work_units_kind": first["work_units_kind"],
        "evidence_label": evidence_label,
        "status": "ok",
    }


def _diagnostic_pair_fields(first: dict[str, str], second: dict[str, str]) -> dict[str, Any]:
    specs = (
        ("solution_segment_count", "solution_segment_count"),
        ("restricted_segment_start_count", "restricted_segment_start_count"),
        ("restricted_segment_start_ratio", "restricted_segment_start_ratio"),
        ("min_available_cars_at_segment_start", "min_available_cars_at_segment_start"),
        ("mean_available_cars_at_segment_start", "mean_available_cars_at_segment_start"),
    )
    output: dict[str, Any] = {}
    for source_name, output_name in specs:
        first_value = _float_or_none(first.get(source_name))
        second_value = _float_or_none(second.get(source_name))
        output[f"first_{output_name}"] = "" if first_value is None else first_value
        output[f"second_{output_name}"] = "" if second_value is None else second_value
        output[f"delta_{output_name}_first_minus_second"] = (
            "" if first_value is None or second_value is None else first_value - second_value
        )
    return output


def _summary_rows(
    rows: list[dict[str, Any]],
    *,
    protocol_label: str,
    evidence_label: str,
    analysis_scope: str,
) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str, str], list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(
            (row["budget_label"], row["pair_label"], row["scenario"], row["name"]),
            [],
        ).append(row)

    summaries = []
    for _key, group in sorted(grouped.items()):
        first = group[0]
        delta_costs = [float(row["delta_cost_first_minus_second"]) for row in group]
        delta_gaps = _present_floats(group, "delta_gap_first_minus_second")
        summaries.append(
            {
                "analysis_scope": analysis_scope,
                "protocol_label": protocol_label,
                "pair_label": first["pair_label"],
                "budget_label": first["budget_label"],
                "scenario": first["scenario"],
                "scenario_source": first["scenario_source"],
                "name": first["name"],
                "class": first["class"],
                "path": first["path"],
                "cities": first["cities"],
                "cars": first["cars"],
                "runs": len(group),
                "first_better_runs": _count_relation(group, "better"),
                "second_better_runs": _count_relation(group, "worse"),
                "tie_runs": _count_relation(group, "tie"),
                "mean_delta_cost_first_minus_second": mean(delta_costs),
                "median_delta_cost_first_minus_second": median(delta_costs),
                "mean_delta_gap_first_minus_second": "" if not delta_gaps else mean(delta_gaps),
                "median_delta_gap_first_minus_second": "" if not delta_gaps else median(delta_gaps),
                **_summary_metric_fields(group),
                "restricted_city_positions_differ_runs": _count_different(
                    group,
                    "first_restricted_city_positions",
                    "second_restricted_city_positions",
                ),
                "segment_start_positions_differ_runs": _count_different(
                    group,
                    "first_segment_start_positions",
                    "second_segment_start_positions",
                ),
                "segment_start_signature_differ_runs": _count_different(
                    group,
                    "first_segment_start_signature",
                    "second_segment_start_signature",
                ),
                "segment_return_signature_differ_runs": _count_different(
                    group,
                    "first_segment_return_signature",
                    "second_segment_return_signature",
                ),
                "work_units_kind": first["work_units_kind"],
                "evidence_label": evidence_label,
                "status": "ok" if all(row["status"] == "ok" for row in group) else "mixed",
            }
        )
    return summaries


def _summary_metric_fields(group: list[dict[str, Any]]) -> dict[str, Any]:
    specs = (
        ("solution_segment_count", "solution_segment_count"),
        ("restricted_segment_start_count", "restricted_segment_start_count"),
        ("restricted_segment_start_ratio", "restricted_segment_start_ratio"),
        ("available_cars_at_segment_start", "mean_available_cars_at_segment_start"),
    )
    output: dict[str, Any] = {}
    for label, row_suffix in specs:
        first_values = _present_floats(group, f"first_{row_suffix}")
        second_values = _present_floats(group, f"second_{row_suffix}")
        delta_values = _present_floats(group, f"delta_{row_suffix}_first_minus_second")
        output[f"first_mean_{label}"] = "" if not first_values else mean(first_values)
        output[f"second_mean_{label}"] = "" if not second_values else mean(second_values)
        output[f"mean_delta_{label}_first_minus_second"] = (
            "" if not delta_values else mean(delta_values)
        )
    return output


def _validate_columns(rows: list[dict[str, str]]) -> None:
    if not rows:
        raise ValueError("input CSV has no rows")
    missing = sorted(REQUIRED_COLUMNS - set(rows[0]))
    if missing:
        raise ValueError(f"input CSV is missing required columns: {missing}")


def _row_key(row: dict[str, str]) -> tuple[str, str, str, str, str]:
    return (
        row["name"],
        row["scenario"],
        row["run"],
        row["seed"],
        row["algorithm"],
    )


def _assert_same_pair_context(first: dict[str, str], second: dict[str, str]) -> None:
    fields = ("name", "scenario", "run", "seed", "work_units_kind")
    for field in fields:
        if first[field] != second[field]:
            raise ValueError(f"paired rows disagree on {field}: {first[field]} != {second[field]}")


def _consistent_exact_cost(first: dict[str, str], second: dict[str, str]) -> float | str:
    first_value = _float_or_none(first.get("exact_cost"))
    second_value = _float_or_none(second.get("exact_cost"))
    if first_value is None and second_value is None:
        return ""
    if first_value is None:
        return second_value if second_value is not None else ""
    if second_value is None:
        return first_value
    if abs(first_value - second_value) > 1e-9:
        raise ValueError(
            "paired rows disagree on exact_cost for "
            f"{first['name']} {first['scenario']} run={first['run']} seed={first['seed']}"
        )
    return first_value


def _relation_for_first(delta_cost_first_minus_second: float) -> str:
    if delta_cost_first_minus_second < 0:
        return "better"
    if delta_cost_first_minus_second > 0:
        return "worse"
    return "tie"


def _count_relation(rows: list[dict[str, Any]], relation: str) -> int:
    return sum(1 for row in rows if row["relation_for_first"] == relation)


def _count_different(rows: list[dict[str, Any]], first_field: str, second_field: str) -> int:
    return sum(1 for row in rows if row[first_field] != row[second_field])


def _present_floats(rows: list[dict[str, Any]], field: str) -> list[float]:
    values = []
    for row in rows:
        value = row.get(field, "")
        if value != "":
            values.append(float(value))
    return values


def _float_or_none(value: object) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    if not rows:
        raise ValueError(f"no rows to write: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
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
