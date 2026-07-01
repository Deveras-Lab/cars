#!/usr/bin/env python3
"""Validate the Phase 8 non-holdout report/freeze snapshot."""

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

from build_phase8_nonholdout_report import REQUIRED_REPORT_SECTIONS  # noqa: E402
from validate_phase8_benchmark_protocols import validate_protocol  # noqa: E402
from validate_phase8_nonholdout_results import validate_results  # noqa: E402


DEFAULT_REPORT = ROOT / "docs" / "PHASE8_NONHOLDOUT_REPORT.md"
DEFAULT_FREEZE = ROOT / "experiments" / "configs" / "phase8_nonholdout_freeze_v1.json"


@dataclass(frozen=True)
class Phase8FreezeValidationResult:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_freeze(
        Path(args.freeze),
        Path(args.report),
        check_code_snapshot=not args.skip_code_snapshot,
    )
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase8 non-holdout freeze validation {payload['status']}: {result.issue_count} issue(s)")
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
) -> Phase8FreezeValidationResult:
    issues: list[str] = []
    protocol_result = validate_protocol()
    nonholdout_result = validate_results()
    if protocol_result.issue_count:
        issues.append(f"phase8 protocol gate failed with {protocol_result.issue_count} issue(s)")
    if nonholdout_result.issue_count:
        issues.append(f"phase8 non-holdout result gate failed with {nonholdout_result.issue_count} issue(s)")

    freeze = _read_json(freeze_path, "freeze", issues)
    report = _read_text(report_path, "report", issues)
    if freeze is not None:
        _validate_freeze_data(
            freeze,
            freeze_path,
            nonholdout_result.summary,
            issues,
            check_code_snapshot=check_code_snapshot,
        )
    if report is not None:
        _validate_report_text(report, report_path, issues)

    summary = {
        "completion_status": "phase8_nonholdout_report_and_freeze_validated" if not issues else "not_ready",
        "phase8_gate_status": "nonholdout_report_freeze_validated_holdout_locked" if not issues else "blocked",
        "phase9_gate_status": "ready_for_train_validation_improvement_cycle" if not issues else "blocked",
        "final_holdout_unlocked": bool((freeze or {}).get("final_holdout_unlocked")),
        "freeze": _display(freeze_path),
        "report": _display(report_path),
        "code_snapshot_check": "current_source_sha256" if check_code_snapshot else "record_shape_only",
        "validation_summary": (freeze or {}).get("validation_summary", {}),
        "anti_claims": [
            "This validates the Phase 8 non-holdout report/freeze only.",
            "The final holdout remains locked.",
            "This is not final-holdout execution approval.",
        ],
    }
    return Phase8FreezeValidationResult(len(issues), issues, summary)


def _validate_freeze_data(
    freeze: dict[str, Any],
    freeze_path: Path,
    nonholdout_summary: dict[str, Any],
    issues: list[str],
    *,
    check_code_snapshot: bool,
) -> None:
    if freeze.get("schema_version") != "phase8_nonholdout_freeze_v1":
        issues.append("freeze.schema_version: expected phase8_nonholdout_freeze_v1")
    if freeze.get("status") != "nonholdout_analysis_frozen_holdout_locked":
        issues.append("freeze.status: expected nonholdout_analysis_frozen_holdout_locked")
    for key in (
        "final_holdout_unlocked",
        "final_holdout_execution_allowed",
        "final_holdout_performance_inspection_allowed",
    ):
        if freeze.get(key) is not False:
            issues.append(f"freeze.{key}: expected false")
    if freeze.get("phase9_gate_status") != "ready_for_train_validation_improvement_cycle":
        issues.append("freeze.phase9_gate_status: expected ready_for_train_validation_improvement_cycle")

    validation = freeze.get("validation_summary", {})
    if not isinstance(validation, dict):
        issues.append("freeze.validation_summary: must be an object")
    else:
        expected_coverage = nonholdout_summary.get("nonholdout_coverage", {})
        expected_values = {
            "phase8_execution_status": "complete_nonholdout_execution",
            "total_planned_rows": expected_coverage.get("total_planned_row_count"),
            "total_covered_rows": expected_coverage.get("total_covered_raw_row_count"),
            "total_ok_rows": expected_coverage.get("total_ok_row_count"),
            "total_pending_rows": 0,
            "final_holdout_rows": 0,
        }
        for key, expected in expected_values.items():
            if validation.get(key) != expected:
                issues.append(f"freeze.validation_summary.{key}: expected {expected!r}, got {validation.get(key)!r}")

    checksums = freeze.get("artifact_checksums", {})
    if not isinstance(checksums, dict) or not checksums:
        issues.append("freeze.artifact_checksums: missing or empty")
    else:
        for name, record in checksums.items():
            if not isinstance(record, dict):
                issues.append(f"freeze.artifact_checksums.{name}: must be an object")
                continue
            path = ROOT / str(record.get("path", ""))
            expected = record.get("sha256")
            if not path.exists():
                issues.append(f"freeze.artifact_checksums.{name}: path does not exist: {_display(path)}")
                continue
            actual = _sha256_file(path)
            if actual != expected:
                issues.append(f"freeze.artifact_checksums.{name}: sha256 mismatch")

    code_snapshot = freeze.get("code_snapshot", {})
    if not isinstance(code_snapshot, dict):
        issues.append("freeze.code_snapshot: must be an object")
    else:
        source_files = code_snapshot.get("source_files", {})
        if not isinstance(source_files, dict) or not source_files:
            issues.append("freeze.code_snapshot.source_files: missing or empty")
        else:
            for relative, record in source_files.items():
                path = ROOT / relative
                if not isinstance(record, dict):
                    issues.append(f"freeze.code_snapshot.source_files[{relative}]: must be an object")
                    continue
                if record.get("exists") is not True:
                    issues.append(f"freeze.code_snapshot.source_files[{relative}].exists: expected true")
                    continue
                if not path.exists():
                    issues.append(f"freeze.code_snapshot.source_files[{relative}]: file is missing")
                    continue
                if check_code_snapshot and _sha256_file(path) != record.get("sha256"):
                    issues.append(f"freeze.code_snapshot.source_files[{relative}]: sha256 mismatch")

    config_freeze = freeze.get("config_freeze", {})
    if not isinstance(config_freeze, dict) or config_freeze.get("final_holdout_configs_frozen") is not False:
        issues.append("freeze.config_freeze.final_holdout_configs_frozen: expected false")
    metric_freeze = freeze.get("metric_freeze", {})
    if not isinstance(metric_freeze, dict) or not metric_freeze.get("primary_metric"):
        issues.append("freeze.metric_freeze.primary_metric: missing")
    seed_freeze = freeze.get("seed_freeze", {})
    if not isinstance(seed_freeze, dict) or seed_freeze.get("runs_per_instance_final") != 30:
        issues.append("freeze.seed_freeze.runs_per_instance_final: expected 30")

    claim_boundaries = " ".join(str(value).lower() for value in freeze.get("claim_boundaries", []))
    for token in ("non-holdout", "final holdout remains locked", "synthetic euclidean", "exact gaps"):
        if token not in claim_boundaries:
            issues.append(f"freeze.claim_boundaries: missing {token!r}")

    self_hash = freeze.get("freeze_sha256_without_self")
    if self_hash != _sha256_json_payload(freeze):
        issues.append(f"{_display(freeze_path)}: freeze_sha256_without_self mismatch")


def _validate_report_text(report: str, report_path: Path, issues: list[str]) -> None:
    for section in REQUIRED_REPORT_SECTIONS:
        if f"## {section}" not in report:
            issues.append(f"{_display(report_path)}: missing section {section!r}")
    lowered = report.lower()
    for token in (
        "final holdout remains locked",
        "non-holdout",
        "synthetic euclidean",
        "not evidence for the lost historical euclidean cost matrices",
    ):
        if token not in lowered:
            issues.append(f"{_display(report_path)}: missing phrase {token!r}")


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
        help=(
            "Validate frozen artifacts and code-snapshot record shape without requiring "
            "the current working tree to match the Phase 8 source hashes."
        ),
    )
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
