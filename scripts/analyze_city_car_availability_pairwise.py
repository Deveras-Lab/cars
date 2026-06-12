#!/usr/bin/env python3
"""Build paired algorithm comparisons for city-car availability runs."""

from __future__ import annotations

import argparse
import csv
from math import comb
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
    "evaluations",
    "budget_exhausted",
    "work_units_kind",
    "analysis_scope",
    "status",
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Raw availability run CSV.")
    parser.add_argument(
        "--pair",
        action="append",
        required=True,
        help="Pair spec as label:first_algorithm:second_algorithm. Lower cost is better.",
    )
    parser.add_argument("--protocol-label", required=True)
    parser.add_argument("--budget-label", default="")
    parser.add_argument("--evidence-label", default="new_variant_heuristic_result")
    parser.add_argument("--analysis-scope", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--instance-output", required=True)
    parser.add_argument("--summary-output", required=True)
    args = parser.parse_args()

    rows = _read_csv(_resolve(args.input))
    _validate_columns(rows)
    pair_specs = [_parse_pair_spec(text) for text in args.pair]
    budget_label = args.budget_label or Path(args.input).stem
    paired_rows = _paired_rows(
        rows,
        pair_specs,
        protocol_label=args.protocol_label,
        budget_label=budget_label,
        evidence_label=args.evidence_label,
        analysis_scope=args.analysis_scope,
    )
    instance_rows = _instance_rows(
        paired_rows,
        protocol_label=args.protocol_label,
        evidence_label=args.evidence_label,
        analysis_scope=args.analysis_scope,
    )
    summary_rows = _summary_rows(
        paired_rows,
        protocol_label=args.protocol_label,
        evidence_label=args.evidence_label,
        analysis_scope=args.analysis_scope,
    )

    output = _resolve(args.output)
    instance_output = _resolve(args.instance_output)
    summary_output = _resolve(args.summary_output)
    _write_csv(output, paired_rows)
    _write_csv(instance_output, instance_rows)
    _write_csv(summary_output, summary_rows)
    print(f"wrote {len(paired_rows)} paired run rows to {_display_path(output)}")
    print(f"wrote {len(instance_rows)} paired instance rows to {_display_path(instance_output)}")
    print(f"wrote {len(summary_rows)} paired summary rows to {_display_path(summary_output)}")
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
    protocol_label: str,
    budget_label: str,
    evidence_label: str,
    analysis_scope: str,
) -> list[dict[str, Any]]:
    indexed: dict[tuple[str, str, str, str, str], dict[str, str]] = {}
    for row in rows:
        if row["algorithm"] == "exact_dp":
            continue
        if row["status"] != "ok":
            continue
        key = _row_key(row)
        if key in indexed:
            raise ValueError(f"duplicate availability run row for key {key}")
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
            exact_cost = _consistent_exact_cost(first, second)
            first_cost = float(first["cost"])
            second_cost = float(second["cost"])
            first_gap = _float_or_none(first.get("gap_to_exact_percent"))
            second_gap = _float_or_none(second.get("gap_to_exact_percent"))
            delta_cost = first_cost - second_cost
            delta_gap = "" if first_gap is None or second_gap is None else first_gap - second_gap
            paired.append(
                {
                    "protocol_label": protocol_label,
                    "source_analysis_scope": first["analysis_scope"],
                    "pair_label": spec["pair_label"],
                    "budget_label": budget_label,
                    "scenario": scenario,
                    "scenario_source": first["scenario_source"],
                    "first_algorithm": spec["first_algorithm"],
                    "second_algorithm": spec["second_algorithm"],
                    "name": name,
                    "class": first["class"],
                    "path": first["path"],
                    "cities": first["cities"],
                    "cars": first["cars"],
                    "run": run,
                    "seed": seed,
                    "exact_cost": "" if exact_cost is None else exact_cost,
                    "first_cost": first_cost,
                    "second_cost": second_cost,
                    "delta_cost_first_minus_second": delta_cost,
                    "first_gap_to_exact_percent": "" if first_gap is None else first_gap,
                    "second_gap_to_exact_percent": "" if second_gap is None else second_gap,
                    "delta_gap_first_minus_second": delta_gap,
                    "relation_for_first": _relation_for_first(delta_cost),
                    "first_exact_match": _exact_match(first_cost, exact_cost),
                    "second_exact_match": _exact_match(second_cost, exact_cost),
                    "first_evaluations": first["evaluations"],
                    "second_evaluations": second["evaluations"],
                    "first_budget_exhausted": first["budget_exhausted"],
                    "second_budget_exhausted": second["budget_exhausted"],
                    "work_units_kind": first["work_units_kind"],
                    "evidence_label": evidence_label,
                    "analysis_scope": analysis_scope,
                    "status": "ok",
                }
            )
    if not paired:
        raise ValueError("no paired city-car availability rows available")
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


def _instance_rows(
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

    output = []
    for _key, group in sorted(grouped.items()):
        first = group[0]
        first_costs = [float(row["first_cost"]) for row in group]
        second_costs = [float(row["second_cost"]) for row in group]
        deltas = [float(row["delta_cost_first_minus_second"]) for row in group]
        delta_gaps = _present_floats(group, "delta_gap_first_minus_second")
        output.append(
            {
                "protocol_label": protocol_label,
                "source_analysis_scope": first["source_analysis_scope"],
                "pair_label": first["pair_label"],
                "budget_label": first["budget_label"],
                "scenario": first["scenario"],
                "scenario_source": first["scenario_source"],
                "first_algorithm": first["first_algorithm"],
                "second_algorithm": first["second_algorithm"],
                "name": first["name"],
                "class": first["class"],
                "path": first["path"],
                "cities": first["cities"],
                "cars": first["cars"],
                "runs": len(group),
                "first_better_runs": _count_relation(group, "better"),
                "second_better_runs": _count_relation(group, "worse"),
                "tie_runs": _count_relation(group, "tie"),
                "first_best_cost": min(first_costs),
                "second_best_cost": min(second_costs),
                "first_mean_cost": mean(first_costs),
                "second_mean_cost": mean(second_costs),
                "mean_delta_cost_first_minus_second": mean(deltas),
                "median_delta_cost_first_minus_second": median(deltas),
                "mean_delta_gap_first_minus_second": "" if not delta_gaps else mean(delta_gaps),
                "median_delta_gap_first_minus_second": "" if not delta_gaps else median(delta_gaps),
                "relation_by_best_cost_for_first": _relation_for_first(min(first_costs) - min(second_costs)),
                "relation_by_mean_cost_for_first": _relation_for_first(mean(first_costs) - mean(second_costs)),
                "first_exact_match_runs": _count_true(group, "first_exact_match"),
                "second_exact_match_runs": _count_true(group, "second_exact_match"),
                "work_units_kind": first["work_units_kind"],
                "evidence_label": evidence_label,
                "analysis_scope": analysis_scope,
            }
        )
    return output


def _summary_rows(
    rows: list[dict[str, Any]],
    *,
    protocol_label: str,
    evidence_label: str,
    analysis_scope: str,
) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault((row["budget_label"], row["pair_label"], row["scenario"]), []).append(row)

    output = []
    for _key, group in sorted(grouped.items()):
        first = group[0]
        first_better = _count_relation(group, "better")
        second_better = _count_relation(group, "worse")
        ties = _count_relation(group, "tie")
        non_tie = first_better + second_better
        deltas = [float(row["delta_cost_first_minus_second"]) for row in group]
        delta_gaps = _present_floats(group, "delta_gap_first_minus_second")
        first_gaps = _present_floats(group, "first_gap_to_exact_percent")
        second_gaps = _present_floats(group, "second_gap_to_exact_percent")
        output.append(
            {
                "protocol_label": protocol_label,
                "source_analysis_scope": first["source_analysis_scope"],
                "pair_label": first["pair_label"],
                "budget_label": first["budget_label"],
                "scenario": first["scenario"],
                "scenario_source": first["scenario_source"],
                "first_algorithm": first["first_algorithm"],
                "second_algorithm": first["second_algorithm"],
                "instances": len({row["name"] for row in group}),
                "paired_runs": len(group),
                "first_better_runs": first_better,
                "second_better_runs": second_better,
                "tie_runs": ties,
                "first_better_rate_non_tie": "" if non_tie == 0 else first_better / non_tie,
                "two_sided_sign_test_p": "" if non_tie == 0 else _two_sided_sign_test_p(first_better, second_better),
                "mean_delta_cost_first_minus_second": mean(deltas),
                "median_delta_cost_first_minus_second": median(deltas),
                "mean_delta_gap_first_minus_second": "" if not delta_gaps else mean(delta_gaps),
                "median_delta_gap_first_minus_second": "" if not delta_gaps else median(delta_gaps),
                "mean_first_gap_to_exact_percent": "" if not first_gaps else mean(first_gaps),
                "mean_second_gap_to_exact_percent": "" if not second_gaps else mean(second_gaps),
                "first_exact_match_runs": _count_true(group, "first_exact_match"),
                "second_exact_match_runs": _count_true(group, "second_exact_match"),
                "work_units_kind": first["work_units_kind"],
                "statistical_note": "two_sided_exact_sign_test_excludes_ties",
                "evidence_label": evidence_label,
                "analysis_scope": analysis_scope,
            }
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


def _consistent_exact_cost(first: dict[str, str], second: dict[str, str]) -> float | None:
    first_value = _float_or_none(first.get("exact_cost"))
    second_value = _float_or_none(second.get("exact_cost"))
    if first_value is None:
        return second_value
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


def _exact_match(cost: float, exact_cost: float | None) -> bool | str:
    if exact_cost is None:
        return ""
    return abs(cost - exact_cost) <= 1e-9


def _count_relation(rows: list[dict[str, Any]], relation: str) -> int:
    return sum(1 for row in rows if row["relation_for_first"] == relation)


def _count_true(rows: list[dict[str, Any]], field: str) -> int:
    return sum(1 for row in rows if row[field] is True or row[field] == "True")


def _present_floats(rows: list[dict[str, Any]], field: str) -> list[float]:
    values = []
    for row in rows:
        value = row.get(field, "")
        if value != "":
            values.append(float(value))
    return values


def _two_sided_sign_test_p(first_better: int, second_better: int) -> float:
    trials = first_better + second_better
    observed = min(first_better, second_better)
    tail = sum(comb(trials, k) for k in range(observed + 1)) / (2**trials)
    return min(1.0, 2 * tail)


def _float_or_none(value: str | None) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"no rows to write: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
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
