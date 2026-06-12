#!/usr/bin/env python3
"""Build the next equal-budget CaRS experiment protocol from sweep evidence."""

from __future__ import annotations

import argparse
import csv
from datetime import date
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol-label", default="equal_budget_replication_v1")
    parser.add_argument("--runs-per-instance", type=int, default=10)
    parser.add_argument("--min-budget", type=int, default=600)
    parser.add_argument("--include-budget", action="append", type=int, default=[])
    parser.add_argument(
        "--summary",
        default="experiments/runs/hard_budget_sweep_summary.csv",
        help="Hard-budget sweep summary CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--by-instance",
        default="experiments/runs/hard_budget_sweep_by_instance.csv",
        help="Hard-budget sweep by-instance CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--decision-output",
        default="experiments/runs/hard_budget_sweep_decision_table.csv",
        help="Decision table CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--json-output",
        default="experiments/protocols/equal_budget_replication_v1.json",
        help="Protocol JSON path relative to the repository root.",
    )
    parser.add_argument(
        "--markdown-output",
        default="docs/reproducibility/equal-budget-replication-protocol.md",
        help="Protocol Markdown path relative to the repository root.",
    )
    args = parser.parse_args()

    if args.runs_per_instance < 1:
        raise ValueError("protocol generation requires --runs-per-instance >= 1")
    if args.min_budget < 1:
        raise ValueError("protocol generation requires --min-budget >= 1")

    summary_path = _resolve(args.summary)
    by_instance_path = _resolve(args.by_instance)
    summary_rows = _read_csv(summary_path)
    by_instance_rows = _read_csv(by_instance_path)
    available_budgets = sorted({int(row["max_evaluations"]) for row in summary_rows})
    selected_budgets = (
        sorted(set(args.include_budget))
        if args.include_budget
        else [budget for budget in available_budgets if budget >= args.min_budget]
    )
    if not selected_budgets:
        raise ValueError("no budgets selected from sweep evidence")
    missing = sorted(set(selected_budgets) - set(available_budgets))
    if missing:
        raise ValueError(f"selected budgets are missing from summary evidence: {missing}")

    instance_best_counts = _instance_best_counts(by_instance_rows)
    decision_rows = _decision_rows(summary_rows, selected_budgets, instance_best_counts)
    selected_rows = [row for row in decision_rows if row["selected_for_replication"]]
    included_configs = _included_configs(selected_rows)
    instance_paths = sorted({row["path"] for row in by_instance_rows if int(row["max_evaluations"]) in selected_budgets})
    protocol = _protocol(
        args.protocol_label,
        args.runs_per_instance,
        selected_budgets,
        summary_path,
        by_instance_path,
        decision_rows,
        selected_rows,
        included_configs,
        instance_paths,
    )

    decision_output = _resolve(args.decision_output)
    json_output = _resolve(args.json_output)
    markdown_output = _resolve(args.markdown_output)
    _write_csv(decision_output, decision_rows)
    _write_json(json_output, protocol)
    _write_text(markdown_output, _markdown(protocol))

    print(f"selected budgets: {','.join(str(value) for value in selected_budgets)}")
    print(f"included configs: {len(included_configs)}")
    print(f"selected budget-config cells: {len(selected_rows)}")
    print(f"wrote {len(decision_rows)} decision rows to {_display_path(decision_output)}")
    print(f"wrote protocol JSON to {_display_path(json_output)}")
    print(f"wrote protocol Markdown to {_display_path(markdown_output)}")
    return 0


def _resolve(path: str | Path) -> Path:
    return ROOT / path


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(path)
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _instance_best_counts(rows: list[dict[str, str]]) -> dict[tuple[int, str, str], int]:
    counts: dict[tuple[int, str, str], int] = {}
    for row in rows:
        if row["relation_to_budget_instance_best"] != "best":
            continue
        key = (int(row["max_evaluations"]), row["algorithm"], row["config_label"])
        counts[key] = counts.get(key, 0) + 1
    return counts


def _decision_rows(
    summary_rows: list[dict[str, str]],
    selected_budgets: list[int],
    instance_best_counts: dict[tuple[int, str, str], int],
) -> list[dict[str, Any]]:
    candidates = []
    for row in summary_rows:
        budget = int(row["max_evaluations"])
        if budget not in selected_budgets:
            continue
        key = (budget, row["algorithm"], row["config_label"])
        candidates.append(
            {
                "protocol_label": "next_equal_budget_protocol_decision",
                "max_evaluations": budget,
                "algorithm": row["algorithm"],
                "config_label": row["config_label"],
                "instances": int(row["instances"]),
                "source_runs_per_instance": row["runs_per_instance"],
                "source_total_runs": int(row["total_runs"]),
                "exact_best_instances": int(row["exact_best_instances"]),
                "run_level_exact_matches": int(row["run_level_exact_matches"]),
                "instance_best_count": instance_best_counts.get(key, 0),
                "mean_run_gap_to_exact_percent": float(row["mean_run_gap_to_exact_percent"]),
                "median_run_gap_to_exact_percent": float(row["median_run_gap_to_exact_percent"]),
                "worst_run_gap_to_exact_percent": float(row["worst_run_gap_to_exact_percent"]),
                "mean_time_s": float(row["mean_time_s"]),
                "mean_evaluations": float(row["mean_evaluations"]),
                "max_observed_evaluations": float(row["max_observed_evaluations"]),
                "over_budget_runs": int(row["over_budget_runs"]),
                "parameter_signature": row["parameter_signature"],
                "source_evidence_label": row["evidence_label"],
                "source_analysis_scope": row["analysis_scope"],
                "budget_note": row["budget_note"],
            }
        )

    for budget in selected_budgets:
        group = [row for row in candidates if row["max_evaluations"] == budget]
        _assign_rank(group, "mean_run_gap_to_exact_percent", "rank_mean_gap", reverse=False)
        _assign_rank(group, "exact_best_instances", "rank_exact_best", reverse=True)
        _assign_rank(group, "run_level_exact_matches", "rank_run_exact_matches", reverse=True)
        _assign_rank(group, "instance_best_count", "rank_instance_best", reverse=True)
        selected_keys: set[tuple[int, str, str]] = set()
        for row in group:
            reasons = []
            if row["rank_mean_gap"] == 1:
                reasons.append("lowest_mean_gap_at_budget")
            if row["rank_exact_best"] == 1:
                reasons.append("highest_exact_best_count_at_budget")
            if row["rank_instance_best"] == 1:
                reasons.append("highest_instance_best_count_at_budget")
            if reasons:
                selected_keys.add(_key(row))
                row["selection_reasons"] = ";".join(reasons)
        for algorithm in sorted({row["algorithm"] for row in group}):
            algorithm_rows = [row for row in group if row["algorithm"] == algorithm]
            best = sorted(
                algorithm_rows,
                key=lambda row: (
                    row["mean_run_gap_to_exact_percent"],
                    -row["exact_best_instances"],
                    -row["instance_best_count"],
                    row["config_label"],
                ),
            )[0]
            selected_keys.add(_key(best))
            reason = "best_within_algorithm_by_mean_gap"
            if best.get("selection_reasons"):
                if reason not in best["selection_reasons"].split(";"):
                    best["selection_reasons"] += f";{reason}"
            else:
                best["selection_reasons"] = reason
        for row in group:
            row["selected_for_replication"] = _key(row) in selected_keys
            row.setdefault("selection_reasons", "")

    return sorted(candidates, key=lambda row: (row["max_evaluations"], row["algorithm"], row["config_label"]))


def _assign_rank(rows: list[dict[str, Any]], metric: str, output_key: str, *, reverse: bool) -> None:
    values = sorted({row[metric] for row in rows}, reverse=reverse)
    for row in rows:
        row[output_key] = values.index(row[metric]) + 1


def _key(row: dict[str, Any]) -> tuple[int, str, str]:
    return (int(row["max_evaluations"]), row["algorithm"], row["config_label"])


def _included_configs(rows: list[dict[str, Any]]) -> list[dict[str, str]]:
    configs: dict[tuple[str, str], dict[str, str]] = {}
    for row in rows:
        key = (row["algorithm"], row["config_label"])
        configs.setdefault(
            key,
            {
                "algorithm": row["algorithm"],
                "config_label": row["config_label"],
                "base_parameter_signature": _base_parameter_signature(row["parameter_signature"]),
                "cli_argument": _cli_config_argument(
                    row["algorithm"],
                    row["config_label"],
                    row["parameter_signature"],
                ),
            },
        )
    return [configs[key] for key in sorted(configs)]


def _base_parameter_signature(signature: str) -> str:
    parts = [part for part in signature.split(";") if not part.startswith("max_evaluations=")]
    return ";".join(parts)


def _cli_config_argument(algorithm: str, label: str, signature: str) -> str:
    params = _parse_signature(signature)
    if algorithm == "grasp_vnd":
        return f"{label}:{params['iterations']}:{params['rcl_size']}:{params['local_search_passes']}"
    if algorithm == "memetic":
        return f"{label}:{params['population']}:{params['iterations']}:{params['local_passes']}"
    raise ValueError(f"unsupported algorithm for CLI protocol: {algorithm}")


def _parse_signature(signature: str) -> dict[str, str]:
    params = {}
    for part in signature.split(";"):
        key, value = part.split("=", 1)
        params[key] = value
    return params


def _protocol(
    protocol_label: str,
    runs_per_instance: int,
    selected_budgets: list[int],
    summary_path: Path,
    by_instance_path: Path,
    decision_rows: list[dict[str, Any]],
    selected_rows: list[dict[str, Any]],
    included_configs: list[dict[str, str]],
    instance_paths: list[str],
) -> dict[str, Any]:
    planned_evidence_label = "new_heuristic_result"
    planned_analysis_scope = "equal_budget_replication"
    planned_budget_note = "hard_solution_cost_call_equal_budget_replication"
    command = _recommended_command(
        protocol_label,
        planned_evidence_label,
        planned_analysis_scope,
        planned_budget_note,
        runs_per_instance,
        selected_budgets,
        included_configs,
    )
    return {
        "protocol_label": protocol_label,
        "date": date.today().isoformat(),
        "status": "proposed_not_executed",
        "current_artifact_evidence_label": "hypothesis",
        "source_evidence_label": "diagnostic_evidence",
        "planned_result_evidence_label_after_execution": planned_evidence_label,
        "analysis_scope_after_execution": planned_analysis_scope,
        "budget_note_after_execution": planned_budget_note,
        "validation_track": {
            "instance_class": "noneuclidean",
            "reference": "rust_exact_noneuclidean_upto14",
            "instances": len(instance_paths),
            "instance_paths": instance_paths,
            "euclidean_status": "excluded_until_euc2d_vector_semantics_are_resolved",
        },
        "source_artifacts": {
            "summary_csv": str(_display_path(summary_path)),
            "by_instance_csv": str(_display_path(by_instance_path)),
        },
        "selection_rules": [
            "use budgets selected by --include-budget, or all budgets >= --min-budget",
            "select configurations ranked first by mean gap, exact-best count, or instance-best count at each budget",
            "also keep the best configuration within each algorithm family by mean gap at each budget",
            "collapse selected cells into a single command that reruns all included configs at all selected budgets",
        ],
        "selected_budgets": selected_budgets,
        "runs_per_instance": runs_per_instance,
        "work_units_kind": "solution_cost_calls",
        "included_configs": included_configs,
        "selected_budget_config_cells": [
            {
                "max_evaluations": row["max_evaluations"],
                "algorithm": row["algorithm"],
                "config_label": row["config_label"],
                "selection_reasons": row["selection_reasons"].split(";"),
                "mean_run_gap_to_exact_percent": row["mean_run_gap_to_exact_percent"],
                "exact_best_instances": row["exact_best_instances"],
                "run_level_exact_matches": row["run_level_exact_matches"],
                "instance_best_count": row["instance_best_count"],
            }
            for row in selected_rows
        ],
        "decision_rows": len(decision_rows),
        "recommended_command": command,
        "outputs_after_execution": {
            "raw_runs": f"experiments/runs/{protocol_label}_runs.csv",
            "by_instance": f"experiments/runs/{protocol_label}_by_instance.csv",
            "summary": f"experiments/runs/{protocol_label}_summary.csv",
        },
        "limitations": [
            "this file is a proposed protocol, not a completed experiment",
            "source sweep has only 3 runs per instance/configuration/budget",
            "budget counts complete solution_cost calls only",
            "included configurations are selected from existing sweep evidence and are not fully tuned",
        ],
    }


def _recommended_command(
    protocol_label: str,
    evidence_label: str,
    analysis_scope: str,
    budget_note: str,
    runs_per_instance: int,
    selected_budgets: list[int],
    included_configs: list[dict[str, str]],
) -> str:
    parts = [
        "python scripts/run_hard_budget_sweep.py",
        f"--runs {runs_per_instance}",
        f"--protocol-label {protocol_label}",
        f"--evidence-label {evidence_label}",
        f"--analysis-scope {analysis_scope}",
        f"--budget-note {budget_note}",
    ]
    for budget in selected_budgets:
        parts.append(f"--budget {budget}")
    for config in included_configs:
        option = "--grasp-config" if config["algorithm"] == "grasp_vnd" else "--memetic-config"
        parts.append(f"{option} {config['cli_argument']}")
    parts.extend(
        [
            f"--output experiments/runs/{protocol_label}_runs.csv",
            f"--instance-output experiments/runs/{protocol_label}_by_instance.csv",
            f"--summary-output experiments/runs/{protocol_label}_summary.csv",
        ]
    )
    return " \\\n  ".join(parts)


def _markdown(protocol: dict[str, Any]) -> str:
    selected_rows = protocol["selected_budget_config_cells"]
    included_configs = protocol["included_configs"]
    lines = [
        "# Equal-Budget Replication Protocol",
        "",
        f"Date: {protocol['date']}",
        "",
        "## Status",
        "",
        "This is a proposed next experiment, not an executed result.",
        "",
        f"- Current artifact evidence label: `{protocol['current_artifact_evidence_label']}`",
        f"- Source evidence label: `{protocol['source_evidence_label']}`",
        f"- Planned result evidence label after execution: `{protocol['planned_result_evidence_label_after_execution']}`",
        f"- Planned analysis scope after execution: `{protocol['analysis_scope_after_execution']}`",
        f"- Planned budget note after execution: `{protocol['budget_note_after_execution']}`",
        f"- Work unit: `{protocol['work_units_kind']}`",
        "",
        "## Source Artifacts",
        "",
        f"- `{protocol['source_artifacts']['summary_csv']}`",
        f"- `{protocol['source_artifacts']['by_instance_csv']}`",
        "",
        "## Proposed Scope",
        "",
        f"- Validation track: {protocol['validation_track']['instance_class']} exact-known instances",
        f"- Instances: {protocol['validation_track']['instances']}",
        f"- Budgets: {', '.join(str(value) for value in protocol['selected_budgets'])}",
        f"- Runs per instance/configuration/budget: {protocol['runs_per_instance']}",
        "",
        "## Included Configurations",
        "",
        "| Algorithm | Config | Base parameters |",
        "| --- | --- | --- |",
    ]
    for config in included_configs:
        lines.append(
            f"| `{config['algorithm']}` | `{config['config_label']}` | "
            f"`{config['base_parameter_signature']}` |"
        )
    lines.extend(
        [
            "",
            "## Selected Evidence Cells",
            "",
            "| Budget | Algorithm | Config | Reasons | Mean gap | Exact-best instances | Instance-best count |",
            "| ---: | --- | --- | --- | ---: | ---: | ---: |",
        ]
    )
    for row in selected_rows:
        lines.append(
            f"| {row['max_evaluations']} | `{row['algorithm']}` | `{row['config_label']}` | "
            f"{'; '.join(row['selection_reasons'])} | "
            f"{row['mean_run_gap_to_exact_percent']:.6f}% | "
            f"{row['exact_best_instances']} | {row['instance_best_count']} |"
        )
    lines.extend(
        [
            "",
            "## Recommended Command",
            "",
            "```bash",
            protocol["recommended_command"],
            "```",
            "",
            "## Limits",
            "",
        ]
    )
    for limit in protocol["limitations"]:
        lines.append(f"- {limit}.")
    lines.append("")
    return "\n".join(lines)


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError(f"no rows to write: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
        handle.write("\n")


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _display_path(path: Path) -> Path:
    return path.relative_to(ROOT) if path.is_relative_to(ROOT) else path


if __name__ == "__main__":
    sys.exit(main())
