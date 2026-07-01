#!/usr/bin/env python3
"""Validate the Phase 9 selected-candidate non-holdout freeze."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase9_nonholdout_freeze import REQUIRED_REPORT_SECTIONS  # noqa: E402
from validate_phase9_readiness import validate_phase9_readiness  # noqa: E402


DEFAULT_FREEZE = ROOT / "experiments" / "configs" / "phase9_nonholdout_freeze_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE9_NONHOLDOUT_FREEZE.md"
SELECTED_CONFIG = "phase9_ils_regret_i60_nonworsening"
EXPECTED_BUDGETS = [600, 1200, 2400]


@dataclass(frozen=True)
class Phase9FreezeValidationResult:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_freeze(
        freeze_path=Path(args.freeze),
        report_path=Path(args.report),
        check_code_snapshot=not args.skip_code_snapshot,
    )
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase9 non-holdout freeze validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
        if result.issue_count > args.max_printed_issues:
            print(f"- ... {result.issue_count - args.max_printed_issues} additional issue(s) omitted")
    return 0 if result.issue_count == 0 else 2


def validate_freeze(
    freeze_path: Path = DEFAULT_FREEZE,
    report_path: Path = DEFAULT_REPORT,
    *,
    check_code_snapshot: bool = True,
) -> Phase9FreezeValidationResult:
    issues: list[str] = []
    readiness = validate_phase9_readiness()
    if readiness.issue_count:
        issues.append(f"phase9 readiness gate failed with {readiness.issue_count} issue(s)")

    freeze = _read_json(freeze_path, "freeze", issues)
    report = _read_text(report_path, "report", issues)
    if freeze is not None:
        _validate_freeze_data(freeze, freeze_path, issues, check_code_snapshot=check_code_snapshot)
    if report is not None:
        _validate_report_text(report, report_path, issues)

    summary = {
        "completion_status": "phase9_selected_candidate_freeze_validated" if not issues else "not_ready",
        "phase9_gate_status": "selected_nonholdout_candidate_frozen_holdout_locked" if not issues else "blocked",
        "phase10_gate_status": "ready_for_generated_instances_and_variations" if not issues else "blocked",
        "phase11_gate_status": "ready_for_reproducibility_and_final_report_preparation" if not issues else "blocked",
        "final_holdout_unlocked": bool((freeze or {}).get("final_holdout_unlocked")),
        "freeze": _display(freeze_path),
        "report": _display(report_path),
        "selected_candidate": ((freeze or {}).get("selected_candidate") or {}).get("label"),
        "code_snapshot_check": "current_source_sha256" if check_code_snapshot else "record_shape_only",
        "anti_claims": [
            "This validates the Phase 9 non-holdout selected-candidate freeze only.",
            "The final holdout remains locked.",
            "This is not final-holdout execution approval.",
        ],
    }
    return Phase9FreezeValidationResult(len(issues), issues, summary)


def _validate_freeze_data(
    freeze: dict[str, Any],
    freeze_path: Path,
    issues: list[str],
    *,
    check_code_snapshot: bool,
) -> None:
    if freeze.get("schema_version") != "phase9_nonholdout_freeze_v1":
        issues.append("freeze.schema_version: expected phase9_nonholdout_freeze_v1")
    if freeze.get("status") != "phase9_selected_candidate_frozen_holdout_locked":
        issues.append("freeze.status: expected phase9_selected_candidate_frozen_holdout_locked")
    for key in (
        "final_holdout_unlocked",
        "final_holdout_execution_allowed",
        "final_holdout_performance_inspection_allowed",
        "final_holdout_unlock_allowed_by_this_freeze",
    ):
        if freeze.get(key) is not False:
            issues.append(f"freeze.{key}: expected false")
    if freeze.get("phase10_gate_status") != "ready_for_generated_instances_and_variations":
        issues.append("freeze.phase10_gate_status: expected ready_for_generated_instances_and_variations")

    selected = freeze.get("selected_candidate", {})
    if not isinstance(selected, dict):
        issues.append("freeze.selected_candidate: must be an object")
    else:
        if selected.get("label") != SELECTED_CONFIG:
            issues.append(f"freeze.selected_candidate.label: expected {SELECTED_CONFIG}")
        if selected.get("algorithm") != "ils":
            issues.append("freeze.selected_candidate.algorithm: expected ils")
        if "non_worsening:alns_route_block_regret" not in str(selected.get("config", "")):
            issues.append("freeze.selected_candidate.config: missing expected non-worsening regret config")
        if selected.get("selection_metric") != "validation mean run cost":
            issues.append("freeze.selected_candidate.selection_metric: expected validation mean run cost")

    validation = freeze.get("validation_freeze", {})
    if not isinstance(validation, dict):
        issues.append("freeze.validation_freeze: must be an object")
    else:
        if validation.get("budgets") != EXPECTED_BUDGETS:
            issues.append(f"freeze.validation_freeze.budgets: expected {EXPECTED_BUDGETS}")
        expected_values = {
            "validation_instances": 27,
            "runs_per_config_instance_budget": 30,
            "frozen_control_count": 8,
            "config_count": 9,
            "work_units_kind": "solution_cost_calls",
            "semantic_profile": "intended_corrected",
            "returnable_rule": "all",
        }
        for key, expected in expected_values.items():
            if validation.get(key) != expected:
                issues.append(f"freeze.validation_freeze.{key}: expected {expected!r}, got {validation.get(key)!r}")
        row_counts = validation.get("row_counts", {})
        expected_rows = {
            "validation_raw_rows": 21870,
            "validation_by_instance_rows": 729,
            "validation_summary_rows": 27,
            "pairwise_run_rows": 19440,
            "pairwise_by_instance_rows": 648,
            "pairwise_summary_rows": 24,
        }
        for key, expected in expected_rows.items():
            if row_counts.get(key) != expected:
                issues.append(f"freeze.validation_freeze.row_counts.{key}: expected {expected!r}")
        _validate_rankings(validation.get("rankings_by_budget"), issues)
        _validate_pairwise(validation.get("pairwise_by_budget"), issues)

    caveats = freeze.get("statistical_caveats", [])
    caveat_text = " ".join(str(value).lower() for value in caveats)
    for token in ("alns", "grasp", "exact-match", "budget 2400"):
        if token not in caveat_text:
            issues.append(f"freeze.statistical_caveats: missing {token!r}")

    _validate_artifact_checksums(freeze, issues)
    _validate_code_snapshot(freeze, issues, check_code_snapshot=check_code_snapshot)

    claim_boundaries = " ".join(str(value).lower() for value in freeze.get("claim_boundaries", []))
    for token in (
        "non-holdout",
        "final holdout remains locked",
        "not a uniform stochastic dominator",
        "synthetic euclidean",
        "no final top-2",
    ):
        if token not in claim_boundaries:
            issues.append(f"freeze.claim_boundaries: missing {token!r}")

    if freeze.get("freeze_sha256_without_self") != _sha256_json_payload(freeze):
        issues.append(f"{_display(freeze_path)}: freeze_sha256_without_self mismatch")


def _validate_rankings(rankings: Any, issues: list[str]) -> None:
    if not isinstance(rankings, list) or len(rankings) != len(EXPECTED_BUDGETS):
        issues.append("freeze.validation_freeze.rankings_by_budget: expected one entry per budget")
        return
    for row in rankings:
        if row.get("budget") not in EXPECTED_BUDGETS:
            issues.append(f"freeze.validation_freeze.rankings_by_budget: unexpected budget {row.get('budget')!r}")
        selected = row.get("selected", {})
        if selected.get("config_label") != SELECTED_CONFIG:
            issues.append("freeze.validation_freeze.rankings_by_budget.selected.config_label: unexpected")
        if selected.get("rank") != 1:
            issues.append("freeze.validation_freeze.rankings_by_budget.selected.rank: expected 1")
        ranking = row.get("ranking", [])
        if not isinstance(ranking, list) or len(ranking) != 9:
            issues.append("freeze.validation_freeze.rankings_by_budget.ranking: expected 9 configs")


def _validate_pairwise(pairwise: Any, issues: list[str]) -> None:
    if not isinstance(pairwise, list) or len(pairwise) != len(EXPECTED_BUDGETS):
        issues.append("freeze.validation_freeze.pairwise_by_budget: expected one entry per budget")
        return
    for row in pairwise:
        if row.get("budget") not in EXPECTED_BUDGETS:
            issues.append(f"freeze.validation_freeze.pairwise_by_budget: unexpected budget {row.get('budget')!r}")
        pairs = row.get("pairs", [])
        if not isinstance(pairs, list) or len(pairs) != 8:
            issues.append("freeze.validation_freeze.pairwise_by_budget.pairs: expected 8 controls")
            continue
        for pair in pairs:
            if pair.get("mean_delta_cost_first_minus_second", 1.0) >= 0:
                issues.append(
                    "freeze.validation_freeze.pairwise_by_budget.pairs: expected candidate mean delta < 0"
                )


def _validate_artifact_checksums(freeze: dict[str, Any], issues: list[str]) -> None:
    checksums = freeze.get("artifact_checksums", {})
    if not isinstance(checksums, dict) or not checksums:
        issues.append("freeze.artifact_checksums: missing or empty")
        return
    required = {
        "phase9_selection_closeout_protocol",
        "phase9_selection_closeout_report",
        "phase9_selection_closeout_runs",
        "phase9_selection_closeout_pairwise_summary",
    }
    missing = required - set(checksums)
    if missing:
        issues.append(f"freeze.artifact_checksums: missing {sorted(missing)!r}")
    for name, record in checksums.items():
        if not isinstance(record, dict):
            issues.append(f"freeze.artifact_checksums.{name}: must be an object")
            continue
        path = ROOT / str(record.get("path", ""))
        if not path.exists():
            issues.append(f"freeze.artifact_checksums.{name}: path does not exist: {_display(path)}")
            continue
        if _sha256_file(path) != record.get("sha256"):
            issues.append(f"freeze.artifact_checksums.{name}: sha256 mismatch")


def _validate_code_snapshot(
    freeze: dict[str, Any],
    issues: list[str],
    *,
    check_code_snapshot: bool,
) -> None:
    snapshot = freeze.get("code_snapshot", {})
    if not isinstance(snapshot, dict):
        issues.append("freeze.code_snapshot: must be an object")
        return
    source_files = snapshot.get("source_files", {})
    if not isinstance(source_files, dict) or not source_files:
        issues.append("freeze.code_snapshot.source_files: missing or empty")
        return
    for relative, record in source_files.items():
        if not isinstance(record, dict):
            issues.append(f"freeze.code_snapshot.source_files[{relative}]: must be an object")
            continue
        path = ROOT / relative
        if record.get("exists") is not True:
            issues.append(f"freeze.code_snapshot.source_files[{relative}].exists: expected true")
            continue
        if not path.exists():
            issues.append(f"freeze.code_snapshot.source_files[{relative}]: file is missing")
            continue
        if check_code_snapshot and _sha256_file(path) != record.get("sha256"):
            issues.append(f"freeze.code_snapshot.source_files[{relative}]: sha256 mismatch")


def _validate_report_text(report: str, path: Path, issues: list[str]) -> None:
    for section in REQUIRED_REPORT_SECTIONS:
        if f"## {section}" not in report:
            issues.append(f"{_display(path)}: missing section {section!r}")
    lowered = report.lower()
    for token in (
        "final holdout remains locked",
        "phase9_ils_regret_i60_nonworsening",
        "not describe it as a uniform stochastic dominator",
        "synthetic euclidean",
        "separate explicit unlock artifact",
    ):
        if token not in lowered:
            issues.append(f"{_display(path)}: missing phrase {token!r}")


def _read_json(path: Path, label: str, issues: list[str]) -> dict[str, Any] | None:
    if not path.exists():
        issues.append(f"{label}: missing artifact {_display(path)}")
        return None
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        issues.append(f"{label}: invalid JSON at line {exc.lineno}: {exc.msg}")
        return None
    if not isinstance(data, dict):
        issues.append(f"{label}: root must be a JSON object")
        return None
    return data


def _read_text(path: Path, label: str, issues: list[str]) -> str | None:
    if not path.exists():
        issues.append(f"{label}: missing artifact {_display(path)}")
        return None
    return path.read_text(encoding="utf-8")


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_json_payload(payload: dict[str, Any]) -> str:
    clone = dict(payload)
    clone.pop("freeze_sha256_without_self", None)
    serialized = json.dumps(clone, sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", default=str(DEFAULT_FREEZE))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument(
        "--skip-code-snapshot",
        action="store_true",
        help="Validate frozen artifact checksums and source record shape without current source hash matching.",
    )
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
