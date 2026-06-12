#!/usr/bin/env python3
"""Build paired comparisons for an equal-budget CaRS replication run."""

from __future__ import annotations

import argparse
import csv
from math import comb
from pathlib import Path
from statistics import mean, median
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        default="experiments/runs/equal_budget_replication_v1_runs.csv",
        help="Raw equal-budget run CSV path relative to the repository root.",
    )
    parser.add_argument("--baseline-algorithm", default="grasp_vnd")
    parser.add_argument("--baseline-config", default="grasp_rcl2_lsp1")
    parser.add_argument("--protocol-label", default="equal_budget_replication_v1_pairwise")
    parser.add_argument("--evidence-label", default="new_heuristic_result")
    parser.add_argument("--analysis-scope", default="equal_budget_pairwise_analysis")
    parser.add_argument(
        "--output",
        default="experiments/runs/equal_budget_replication_v1_pairwise_runs.csv",
        help="Paired run comparison CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--instance-output",
        default="experiments/runs/equal_budget_replication_v1_pairwise_by_instance.csv",
        help="Paired by-instance comparison CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--summary-output",
        default="experiments/runs/equal_budget_replication_v1_pairwise_summary.csv",
        help="Paired summary CSV path relative to the repository root.",
    )
    args = parser.parse_args()

    rows = _read_csv(_resolve(args.input))
    paired_rows = _paired_rows(
        rows,
        baseline_algorithm=args.baseline_algorithm,
        baseline_config=args.baseline_config,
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


def _paired_rows(
    rows: list[dict[str, str]],
    *,
    baseline_algorithm: str,
    baseline_config: str,
    protocol_label: str,
    evidence_label: str,
    analysis_scope: str,
) -> list[dict[str, Any]]:
    baseline: dict[tuple[str, str, str, str], dict[str, str]] = {}
    candidates: list[dict[str, str]] = []
    for row in rows:
        key = _run_key(row)
        if row["algorithm"] == baseline_algorithm and row["config_label"] == baseline_config:
            if key in baseline:
                raise ValueError(f"duplicate baseline row for key {key}")
            baseline[key] = row
        else:
            candidates.append(row)

    if not baseline:
        raise ValueError(f"baseline not found: {baseline_algorithm}/{baseline_config}")

    paired = []
    for candidate in candidates:
        key = _run_key(candidate)
        base = baseline.get(key)
        if base is None:
            raise ValueError(f"missing baseline row for candidate key {key}")
        base_cost = float(base["best_cost"])
        candidate_cost = float(candidate["best_cost"])
        base_gap = _float_or_none(base.get("gap_to_exact_percent"))
        candidate_gap = _float_or_none(candidate.get("gap_to_exact_percent"))
        exact_cost = _float_or_none(base.get("exact_cost"))
        delta_cost = base_cost - candidate_cost
        delta_gap = "" if base_gap is None or candidate_gap is None else base_gap - candidate_gap
        relation = _relation_for_baseline(delta_cost)
        paired.append(
            {
                "protocol_label": protocol_label,
                "source_protocol_label": base["protocol_label"],
                "max_evaluations": base["max_evaluations"],
                "baseline_algorithm": baseline_algorithm,
                "baseline_config_label": baseline_config,
                "candidate_algorithm": candidate["algorithm"],
                "candidate_config_label": candidate["config_label"],
                "name": base["name"],
                "class": base["class"],
                "path": base["path"],
                "cities": base["cities"],
                "cars": base["cars"],
                "run": base["run"],
                "seed": base["seed"],
                "exact_cost": "" if exact_cost is None else exact_cost,
                "baseline_cost": base_cost,
                "candidate_cost": candidate_cost,
                "delta_cost_baseline_minus_candidate": delta_cost,
                "baseline_gap_to_exact_percent": "" if base_gap is None else base_gap,
                "candidate_gap_to_exact_percent": "" if candidate_gap is None else candidate_gap,
                "delta_gap_baseline_minus_candidate": delta_gap,
                "relation_for_baseline": relation,
                "baseline_exact_match": _exact_match(base_cost, exact_cost),
                "candidate_exact_match": _exact_match(candidate_cost, exact_cost),
                "baseline_elapsed_s": base.get("elapsed_s", ""),
                "candidate_elapsed_s": candidate.get("elapsed_s", ""),
                "baseline_evaluations": base["evaluations"],
                "candidate_evaluations": candidate["evaluations"],
                "work_units_kind": base["work_units_kind"],
                "evidence_label": evidence_label,
                "analysis_scope": analysis_scope,
                "status": "ok",
            }
        )
    if not paired:
        raise ValueError("no candidate rows available for paired comparison")
    return sorted(
        paired,
        key=lambda row: (
            int(row["max_evaluations"]),
            row["candidate_algorithm"],
            row["candidate_config_label"],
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
    grouped: dict[tuple[str, str, str, str], list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(
            (
                int(row["max_evaluations"]),
                row["candidate_algorithm"],
                row["candidate_config_label"],
                row["name"],
            ),
            [],
        ).append(row)

    output = []
    for (_budget, _algorithm, _config, _name), group in sorted(grouped.items()):
        first = group[0]
        base_costs = [float(row["baseline_cost"]) for row in group]
        candidate_costs = [float(row["candidate_cost"]) for row in group]
        delta_costs = [float(row["delta_cost_baseline_minus_candidate"]) for row in group]
        delta_gaps = _present_floats(group, "delta_gap_baseline_minus_candidate")
        output.append(
            {
                "protocol_label": protocol_label,
                "source_protocol_label": first["source_protocol_label"],
                "max_evaluations": first["max_evaluations"],
                "baseline_algorithm": first["baseline_algorithm"],
                "baseline_config_label": first["baseline_config_label"],
                "candidate_algorithm": first["candidate_algorithm"],
                "candidate_config_label": first["candidate_config_label"],
                "name": first["name"],
                "class": first["class"],
                "path": first["path"],
                "cities": first["cities"],
                "cars": first["cars"],
                "runs": len(group),
                "baseline_better_runs": _count_relation(group, "better"),
                "candidate_better_runs": _count_relation(group, "worse"),
                "tie_runs": _count_relation(group, "tie"),
                "baseline_best_cost": min(base_costs),
                "candidate_best_cost": min(candidate_costs),
                "baseline_mean_cost": mean(base_costs),
                "candidate_mean_cost": mean(candidate_costs),
                "mean_delta_cost_baseline_minus_candidate": mean(delta_costs),
                "median_delta_cost_baseline_minus_candidate": median(delta_costs),
                "mean_delta_gap_baseline_minus_candidate": "" if not delta_gaps else mean(delta_gaps),
                "median_delta_gap_baseline_minus_candidate": "" if not delta_gaps else median(delta_gaps),
                "relation_by_best_cost_for_baseline": _relation_for_baseline(min(base_costs) - min(candidate_costs)),
                "relation_by_mean_cost_for_baseline": _relation_for_baseline(mean(base_costs) - mean(candidate_costs)),
                "baseline_exact_match_runs": _count_true(group, "baseline_exact_match"),
                "candidate_exact_match_runs": _count_true(group, "candidate_exact_match"),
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
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(
            (int(row["max_evaluations"]), row["candidate_algorithm"], row["candidate_config_label"]),
            [],
        ).append(row)

    output = []
    for (_budget, _algorithm, _config), group in sorted(grouped.items()):
        first = group[0]
        delta_costs = [float(row["delta_cost_baseline_minus_candidate"]) for row in group]
        delta_gaps = _present_floats(group, "delta_gap_baseline_minus_candidate")
        base_gaps = _present_floats(group, "baseline_gap_to_exact_percent")
        candidate_gaps = _present_floats(group, "candidate_gap_to_exact_percent")
        baseline_better = _count_relation(group, "better")
        candidate_better = _count_relation(group, "worse")
        ties = _count_relation(group, "tie")
        non_tie = baseline_better + candidate_better
        output.append(
            {
                "protocol_label": protocol_label,
                "source_protocol_label": first["source_protocol_label"],
                "max_evaluations": first["max_evaluations"],
                "baseline_algorithm": first["baseline_algorithm"],
                "baseline_config_label": first["baseline_config_label"],
                "candidate_algorithm": first["candidate_algorithm"],
                "candidate_config_label": first["candidate_config_label"],
                "instances": len({row["name"] for row in group}),
                "paired_runs": len(group),
                "baseline_better_runs": baseline_better,
                "candidate_better_runs": candidate_better,
                "tie_runs": ties,
                "baseline_better_rate_non_tie": "" if non_tie == 0 else baseline_better / non_tie,
                "two_sided_sign_test_p": "" if non_tie == 0 else _two_sided_sign_test_p(baseline_better, candidate_better),
                "mean_delta_cost_baseline_minus_candidate": mean(delta_costs),
                "median_delta_cost_baseline_minus_candidate": median(delta_costs),
                "mean_delta_gap_baseline_minus_candidate": "" if not delta_gaps else mean(delta_gaps),
                "median_delta_gap_baseline_minus_candidate": "" if not delta_gaps else median(delta_gaps),
                "mean_baseline_gap_to_exact_percent": "" if not base_gaps else mean(base_gaps),
                "mean_candidate_gap_to_exact_percent": "" if not candidate_gaps else mean(candidate_gaps),
                "baseline_exact_match_runs": _count_true(group, "baseline_exact_match"),
                "candidate_exact_match_runs": _count_true(group, "candidate_exact_match"),
                "work_units_kind": first["work_units_kind"],
                "statistical_note": "two_sided_exact_sign_test_excludes_ties",
                "evidence_label": evidence_label,
                "analysis_scope": analysis_scope,
            }
        )
    return output


def _run_key(row: dict[str, str]) -> tuple[str, str, str, str]:
    return (row["max_evaluations"], row["name"], row["run"], row["seed"])


def _relation_for_baseline(delta_cost: float) -> str:
    if delta_cost < 0:
        return "better"
    if delta_cost > 0:
        return "worse"
    return "tie"


def _exact_match(cost: float, exact_cost: float | None) -> bool:
    return exact_cost is not None and cost == exact_cost


def _present_floats(group: list[dict[str, Any]], key: str) -> list[float]:
    values = [_float_or_none(row[key]) for row in group]
    return [value for value in values if value is not None]


def _count_relation(group: list[dict[str, Any]], relation: str) -> int:
    return sum(1 for row in group if row["relation_for_baseline"] == relation)


def _count_true(group: list[dict[str, Any]], key: str) -> int:
    return sum(1 for row in group if row[key] is True)


def _two_sided_sign_test_p(left_wins: int, right_wins: int) -> float:
    trials = left_wins + right_wins
    tail = min(left_wins, right_wins)
    probability = sum(comb(trials, successes) for successes in range(tail + 1)) / (2**trials)
    return min(1.0, 2.0 * probability)


def _resolve(path: str | Path) -> Path:
    return ROOT / path


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(path)
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"no rows to write: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _float_or_none(value: object) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def _display_path(path: Path) -> Path:
    return path.relative_to(ROOT) if path.is_relative_to(ROOT) else path


if __name__ == "__main__":
    sys.exit(main())
