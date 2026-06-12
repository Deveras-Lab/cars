#!/usr/bin/env python3
"""Build paired comparisons between arbitrary run configurations."""

from __future__ import annotations

import argparse
import csv
from math import comb
from pathlib import Path
from statistics import mean, median
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        required=True,
        help="Raw run CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--pair",
        action="append",
        required=True,
        help=(
            "Pair spec as label:first_algorithm:first_config:second_algorithm:second_config. "
            "Lower objective cost is better."
        ),
    )
    parser.add_argument("--protocol-label", required=True)
    parser.add_argument("--evidence-label", default="new_heuristic_result")
    parser.add_argument("--analysis-scope", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--instance-output", required=True)
    parser.add_argument("--summary-output", required=True)
    args = parser.parse_args()

    rows = _read_csv(_resolve(args.input))
    pair_specs = [_parse_pair_spec(text) for text in args.pair]
    paired_rows = _paired_rows(
        rows,
        pair_specs,
        protocol_label=args.protocol_label,
        evidence_label=args.evidence_label,
        analysis_scope=args.analysis_scope,
    )
    instance_rows = _instance_rows(paired_rows, args.protocol_label, args.evidence_label, args.analysis_scope)
    summary_rows = _summary_rows(paired_rows, args.protocol_label, args.evidence_label, args.analysis_scope)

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
    if len(parts) != 5:
        raise ValueError(
            "pair format must be label:first_algorithm:first_config:second_algorithm:second_config"
        )
    return {
        "pair_label": parts[0],
        "first_algorithm": parts[1],
        "first_config_label": parts[2],
        "second_algorithm": parts[3],
        "second_config_label": parts[4],
    }


def _paired_rows(
    rows: list[dict[str, str]],
    pair_specs: list[dict[str, str]],
    *,
    protocol_label: str,
    evidence_label: str,
    analysis_scope: str,
) -> list[dict[str, Any]]:
    indexed: dict[tuple[str, str, str, str, str, str], dict[str, str]] = {}
    for row in rows:
        key = _row_key(row)
        if key in indexed:
            raise ValueError(f"duplicate run row for key {key}")
        indexed[key] = row

    paired = []
    for spec in pair_specs:
        for key, first in indexed.items():
            budget, name, run, seed, algorithm, config = key
            if algorithm != spec["first_algorithm"] or config != spec["first_config_label"]:
                continue
            second_key = (
                budget,
                name,
                run,
                seed,
                spec["second_algorithm"],
                spec["second_config_label"],
            )
            second = indexed.get(second_key)
            if second is None:
                raise ValueError(f"missing second row for key {second_key}")
            first_cost = float(first["best_cost"])
            second_cost = float(second["best_cost"])
            first_gap = _float_or_none(first.get("gap_to_exact_percent"))
            second_gap = _float_or_none(second.get("gap_to_exact_percent"))
            exact_cost = _float_or_none(first.get("exact_cost"))
            delta_cost = first_cost - second_cost
            delta_gap = "" if first_gap is None or second_gap is None else first_gap - second_gap
            paired.append(
                {
                    "protocol_label": protocol_label,
                    "source_protocol_label": first["protocol_label"],
                    "pair_label": spec["pair_label"],
                    "max_evaluations": budget,
                    "first_algorithm": spec["first_algorithm"],
                    "first_config_label": spec["first_config_label"],
                    "second_algorithm": spec["second_algorithm"],
                    "second_config_label": spec["second_config_label"],
                    "name": first["name"],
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
                    "work_units_kind": first["work_units_kind"],
                    "evidence_label": evidence_label,
                    "analysis_scope": analysis_scope,
                    "status": "ok",
                }
            )

    if not paired:
        raise ValueError("no paired rows available")
    return sorted(
        paired,
        key=lambda row: (
            int(row["max_evaluations"]),
            row["pair_label"],
            row["name"],
            int(row["run"]),
        ),
    )


def _instance_rows(
    rows: list[dict[str, Any]],
    protocol_label: str,
    evidence_label: str,
    analysis_scope: str,
) -> list[dict[str, Any]]:
    grouped: dict[tuple[int, str, str], list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault((int(row["max_evaluations"]), row["pair_label"], row["name"]), []).append(row)

    output = []
    for (_budget, _pair, _name), group in sorted(grouped.items()):
        first = group[0]
        first_costs = [float(row["first_cost"]) for row in group]
        second_costs = [float(row["second_cost"]) for row in group]
        delta_costs = [float(row["delta_cost_first_minus_second"]) for row in group]
        delta_gaps = _present_floats(group, "delta_gap_first_minus_second")
        output.append(
            {
                "protocol_label": protocol_label,
                "source_protocol_label": first["source_protocol_label"],
                "pair_label": first["pair_label"],
                "max_evaluations": first["max_evaluations"],
                "first_algorithm": first["first_algorithm"],
                "first_config_label": first["first_config_label"],
                "second_algorithm": first["second_algorithm"],
                "second_config_label": first["second_config_label"],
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
                "mean_delta_cost_first_minus_second": mean(delta_costs),
                "median_delta_cost_first_minus_second": median(delta_costs),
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
    protocol_label: str,
    evidence_label: str,
    analysis_scope: str,
) -> list[dict[str, Any]]:
    grouped: dict[tuple[int, str], list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault((int(row["max_evaluations"]), row["pair_label"]), []).append(row)

    output = []
    for (_budget, _pair), group in sorted(grouped.items()):
        first = group[0]
        first_better = _count_relation(group, "better")
        second_better = _count_relation(group, "worse")
        ties = _count_relation(group, "tie")
        non_tie = first_better + second_better
        delta_costs = [float(row["delta_cost_first_minus_second"]) for row in group]
        delta_gaps = _present_floats(group, "delta_gap_first_minus_second")
        first_gaps = _present_floats(group, "first_gap_to_exact_percent")
        second_gaps = _present_floats(group, "second_gap_to_exact_percent")
        output.append(
            {
                "protocol_label": protocol_label,
                "source_protocol_label": first["source_protocol_label"],
                "pair_label": first["pair_label"],
                "max_evaluations": first["max_evaluations"],
                "first_algorithm": first["first_algorithm"],
                "first_config_label": first["first_config_label"],
                "second_algorithm": first["second_algorithm"],
                "second_config_label": first["second_config_label"],
                "instances": len({row["name"] for row in group}),
                "paired_runs": len(group),
                "first_better_runs": first_better,
                "second_better_runs": second_better,
                "tie_runs": ties,
                "first_better_rate_non_tie": "" if non_tie == 0 else first_better / non_tie,
                "two_sided_sign_test_p": "" if non_tie == 0 else _two_sided_sign_test_p(first_better, second_better),
                "mean_delta_cost_first_minus_second": mean(delta_costs),
                "median_delta_cost_first_minus_second": median(delta_costs),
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


def _row_key(row: dict[str, str]) -> tuple[str, str, str, str, str, str]:
    return (
        row["max_evaluations"],
        row["name"],
        row["run"],
        row["seed"],
        row["algorithm"],
        row["config_label"],
    )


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
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()), lineterminator="\n")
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
