#!/usr/bin/env python3
"""Check whether a CaRS research-cycle record is ready for execution."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys
from typing import Any

import validate_reproducibility_hygiene as hygiene


ROOT = Path(__file__).resolve().parents[1]

READY_REQUIRED_FIELDS = (
    "cycle_label",
    "research_axis",
    "gate_followed",
    "cycle_owned_files",
    "out_of_scope_dirty_entries",
    "hypothesis",
    "expected_mechanism",
    "failure_mode",
    "falsification_signal",
    "broader_followup_threshold",
    "baseline_manifest",
    "global_control_registry",
    "selected_controls",
    "control_relevance",
    "exact_reference_artifact",
    "omitted_control_justification",
    "instance_class",
    "instance_paths",
    "exact_reference_policy",
    "scenario_or_config_path",
    "skip_exact_policy",
    "metrics_contract_report",
    "metrics_contract_protocol",
    "required_metric_families",
    "time_to_best_policy",
    "exact_gap_metric_policy",
    "statistical_comparison_policy",
    "representation",
    "operators",
    "parser_evaluator_exact_changes",
    "repair_or_infeasibility_handling",
    "seed_policy",
    "budget_and_stopping",
    "expected_outputs",
    "unit_tests",
    "regression_tests",
    "readiness_preflight_command",
    "focused_smoke_command",
    "full_python_command",
    "hygiene_validator_command",
    "raw_csv",
    "summary_csv",
    "report_path",
    "roadmap_update",
    "artifact_index_update",
    "allowed_claims_if_successful",
    "exact_gap_policy",
    "euclidean_policy",
    "remaining_hypotheses",
)

ANGLE_PLACEHOLDER_PATTERN = re.compile(r"<[^>]+>")
TBD_PREFIX_PATTERN = re.compile(r"^`?TBD`?(?:$|[\s;:,.])", re.IGNORECASE)

FIELD_FORBIDDEN_PHRASES = {
    "focused_smoke_command": (
        "define one move label",
        "generate the exact",
        "create docs/theory/<variation>.md",
    ),
    "seeds_budget_scenarios_outputs_recorded": (
        "execution commands still must be recorded",
        "future execution must record",
    ),
}

COMMAND_FIELDS = (
    "readiness_preflight_command",
    "focused_smoke_command",
    "full_python_command",
    "hygiene_validator_command",
)


@dataclass(frozen=True)
class ReadinessIssue:
    field: str
    message: str
    value: str = ""


def _has_placeholder(value: str) -> bool:
    if ANGLE_PLACEHOLDER_PATTERN.search(value):
        return True
    return bool(TBD_PREFIX_PATTERN.search(value.strip()))


def check_record(record_path: Path, *, root: Path = ROOT) -> list[ReadinessIssue]:
    """Return readiness issues for a single research-cycle record."""

    record_path = record_path.resolve()
    root = root.resolve()
    issues = [
        ReadinessIssue("structural", issue.message)
        for issue in hygiene.validate_research_cycle_record_file(record_path, root=root)
    ]
    if issues:
        return issues

    field_values = hygiene._markdown_field_values(record_path)  # type: ignore[attr-defined]
    for field in READY_REQUIRED_FIELDS:
        value = field_values.get(field, "").strip()
        if not value:
            issues.append(ReadinessIssue(field, "required execution-readiness field is blank"))
            continue
        if _has_placeholder(value):
            issues.append(ReadinessIssue(field, "field still contains a placeholder", value))

    for field, forbidden_phrases in FIELD_FORBIDDEN_PHRASES.items():
        value = field_values.get(field, "").strip()
        normalized = value.lower()
        for phrase in forbidden_phrases:
            if phrase in normalized:
                issues.append(ReadinessIssue(field, f"field still contains starter guidance phrase: {phrase}", value))

    for field in COMMAND_FIELDS:
        value = field_values.get(field, "")
        if "python " not in value and "PYTHONPATH=" not in value and "cargo " not in value:
            issues.append(ReadinessIssue(field, "field must include an executable command", value))

    return issues


def _human_report(record_path: Path, issues: list[ReadinessIssue]) -> str:
    if not issues:
        return f"ready: {record_path}\n"
    lines = [f"not_ready: {record_path}", ""]
    for issue in issues:
        lines.append(f"- {issue.field}: {issue.message}")
        if issue.value:
            lines.append(f"  value: {issue.value}")
    return "\n".join(lines).rstrip() + "\n"


def _json_report(record_path: Path, issues: list[ReadinessIssue]) -> str:
    payload: dict[str, Any] = {
        "record": str(record_path),
        "status": "ready" if not issues else "not_ready",
        "issue_count": len(issues),
        "issues": [
            {"field": issue.field, "message": issue.message, "value": issue.value}
            for issue in issues
        ],
    }
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Fail if a CaRS research-cycle record is still a starter/planning "
            "record rather than an execution-ready handoff."
        )
    )
    parser.add_argument("record", type=Path, help="Research-cycle Markdown record to check.")
    parser.add_argument("--root", type=Path, default=ROOT, help="Workspace root for protocol validation.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    issues = check_record(args.record, root=args.root)
    if args.json:
        sys.stdout.write(_json_report(args.record, issues))
    else:
        sys.stdout.write(_human_report(args.record, issues))
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
