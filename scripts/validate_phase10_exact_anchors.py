#!/usr/bin/env python3
"""Validate Phase 10 exact-anchor execution artifacts."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from graph_optimization.cars import Solution, solution_cost, validate_solution  # noqa: E402
from run_phase10_exact_anchors import (  # noqa: E402
    DEFAULT_PROTOCOL,
    DEFAULT_RAW,
    DEFAULT_REPORT,
    DEFAULT_SUMMARY,
    FIELDNAMES,
    PROTOCOL_LABEL,
    SCHEMA_VERSION,
    select_manifest_rows,
    variant_for_manifest_row,
)
from validate_phase10_variation_suite import DEFAULT_MANIFEST, validate_phase10_suite  # noqa: E402


@dataclass(frozen=True)
class Phase10ExactAnchorValidation:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_phase10_exact_anchors(
        manifest_path=Path(args.manifest),
        raw_path=Path(args.raw),
        summary_path=Path(args.summary),
        protocol_path=Path(args.protocol),
        report_path=Path(args.report),
    )
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase10 exact-anchor validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
    return 0 if result.issue_count == 0 else 2


def validate_phase10_exact_anchors(
    *,
    manifest_path: Path = DEFAULT_MANIFEST,
    raw_path: Path = DEFAULT_RAW,
    summary_path: Path = DEFAULT_SUMMARY,
    protocol_path: Path = DEFAULT_PROTOCOL,
    report_path: Path = DEFAULT_REPORT,
) -> Phase10ExactAnchorValidation:
    issues: list[str] = []
    suite_validation = validate_phase10_suite(manifest_path=manifest_path)
    if suite_validation.issue_count:
        issues.append(f"phase10 variation suite validation failed with {suite_validation.issue_count} issue(s)")

    manifest = _read_csv(manifest_path, "manifest", issues)
    raw_rows = _read_csv(raw_path, "raw", issues)
    summary = _read_json(summary_path, "summary", issues)
    protocol = _read_json(protocol_path, "protocol", issues)
    report = _read_text(report_path, "report", issues)

    execution_suites: tuple[str, ...] = tuple()
    if summary is not None:
        execution_suites = tuple(str(value) for value in summary.get("execution_suites", []))
        _validate_summary(summary, raw_rows or [], issues)
    if protocol is not None:
        _validate_protocol(protocol, raw_path, summary_path, report_path, issues)
        protocol_suites = tuple(str(value) for value in protocol.get("execution_suites", []))
        if execution_suites and protocol_suites != execution_suites:
            issues.append("protocol.execution_suites does not match summary.execution_suites")
    if report is not None:
        _validate_report(report, issues)
    if manifest is not None and raw_rows is not None and execution_suites:
        _validate_raw_rows(manifest, raw_rows, execution_suites, issues)

    payload = {
        "completion_status": "phase10_exact_anchor_ledger_validated" if not issues else "not_ready",
        "phase10_exact_anchor_status": (
            summary.get("phase10_exact_anchor_status") if isinstance(summary, dict) else "missing"
        ),
        "execution_suites": list(execution_suites),
        "raw_rows": len(raw_rows or []),
        "ok_rows": sum(1 for row in raw_rows or [] if row.get("status") == "ok"),
        "error_rows": sum(1 for row in raw_rows or [] if row.get("status") != "ok"),
        "final_holdout_unlocked": False,
        "raw": _display(raw_path),
        "summary": _display(summary_path),
        "protocol": _display(protocol_path),
        "report": _display(report_path),
    }
    return Phase10ExactAnchorValidation(len(issues), issues, payload)


def _validate_raw_rows(
    manifest: list[dict[str, str]],
    raw_rows: list[dict[str, str]],
    execution_suites: tuple[str, ...],
    issues: list[str],
) -> None:
    selected = select_manifest_rows(manifest, suites=execution_suites)
    expected = {_row_key(row): row for row in selected}
    actual = {_row_key(row): row for row in raw_rows}
    if len(actual) != len(raw_rows):
        issues.append("raw: duplicate suite/axis/scenario/instance rows found")
    missing = sorted(set(expected) - set(actual))
    unexpected = sorted(set(actual) - set(expected))
    if unexpected:
        issues.append(f"raw: contains {len(unexpected)} row(s) outside execution_suites")
    for index, row in enumerate(raw_rows, start=2):
        if row.get("schema_version") != SCHEMA_VERSION:
            issues.append(f"raw line {index}: unexpected schema_version")
        if row.get("protocol_label") != PROTOCOL_LABEL:
            issues.append(f"raw line {index}: unexpected protocol_label")
        if row.get("final_holdout_unlocked") != "false":
            issues.append(f"raw line {index}: final_holdout_unlocked must be false")
        if row.get("work_units_kind") != "dp_states":
            issues.append(f"raw line {index}: work_units_kind must be dp_states")
        if row.get("evidence_label") != "new_variant_exact_result":
            issues.append(f"raw line {index}: evidence_label must be new_variant_exact_result")
        if row.get("status") != "ok":
            if not row.get("error_type"):
                issues.append(f"raw line {index}: non-ok status must include error_type")
            if row.get("exact_cost") or row.get("solution_tour_json") or row.get("solution_cars_json"):
                issues.append(f"raw line {index}: non-ok status must not carry exact solution fields")
            continue
        _validate_solution_row(expected.get(_row_key(row), row), row, index, issues)


def _validate_solution_row(
    manifest_row: dict[str, str],
    raw_row: dict[str, str],
    line_index: int,
    issues: list[str],
) -> None:
    try:
        variant, _metadata = variant_for_manifest_row(manifest_row)
        tour = tuple(int(value) for value in json.loads(raw_row["solution_tour_json"]))
        cars = tuple(int(value) for value in json.loads(raw_row["solution_cars_json"]))
        solution = Solution(tour=tour, cars=cars)
        errors = validate_solution(variant, solution)
        if errors:
            issues.append(f"raw line {line_index}: infeasible solution: {'; '.join(errors)}")
            return
        cost = solution_cost(variant, solution)
        if abs(cost - float(raw_row["exact_cost"])) > 1e-9:
            issues.append(
                f"raw line {line_index}: solution cost {cost} does not match exact_cost {raw_row['exact_cost']}"
            )
        if int(raw_row["states"]) > int(raw_row["max_states"]):
            issues.append(f"raw line {line_index}: states exceeds max_states")
    except Exception as error:  # noqa: BLE001
        issues.append(f"raw line {line_index}: could not validate solution row: {type(error).__name__}: {error}")


def _validate_summary(summary: dict[str, Any], raw_rows: list[dict[str, str]], issues: list[str]) -> None:
    if summary.get("schema_version") != "phase10_exact_anchor_summary_v1":
        issues.append("summary.schema_version: expected phase10_exact_anchor_summary_v1")
    if summary.get("protocol_label") != PROTOCOL_LABEL:
        issues.append("summary.protocol_label: unexpected")
    if summary.get("raw_rows") != len(raw_rows):
        issues.append("summary.raw_rows does not match raw CSV")
    ok_rows = sum(1 for row in raw_rows if row.get("status") == "ok")
    error_rows = len(raw_rows) - ok_rows
    if summary.get("ok_rows") != ok_rows:
        issues.append("summary.ok_rows does not match raw CSV")
    if summary.get("error_rows") != error_rows:
        issues.append("summary.error_rows does not match raw CSV")
    expected_error_type_counts = _error_type_counts(raw_rows)
    if summary.get("error_type_counts", expected_error_type_counts) != expected_error_type_counts:
        issues.append("summary.error_type_counts does not match raw CSV")
    if summary.get("final_holdout_unlocked") is not False:
        issues.append("summary.final_holdout_unlocked must be false")
    if summary.get("covered_required_rows") is not None:
        covered = sum(1 for row in raw_rows if row.get("suite") in set(summary.get("execution_suites", [])))
        if summary.get("covered_required_rows") != covered:
            issues.append("summary.covered_required_rows does not match raw CSV")


def _validate_protocol(
    protocol: dict[str, Any],
    raw_path: Path,
    summary_path: Path,
    report_path: Path,
    issues: list[str],
) -> None:
    if protocol.get("protocol_label") != PROTOCOL_LABEL:
        issues.append("protocol.protocol_label: unexpected")
    if protocol.get("status") != "executed":
        issues.append("protocol.status: expected executed")
    if protocol.get("work_units_kind") != "dp_states":
        issues.append("protocol.work_units_kind: expected dp_states")
    if protocol.get("evidence_label") != "new_variant_exact_result":
        issues.append("protocol.evidence_label: expected new_variant_exact_result")
    holdout = protocol.get("final_holdout_policy", {})
    if holdout.get("locked") is not True:
        issues.append("protocol.final_holdout_policy.locked must be true")
    for key in ("execution_allowed", "performance_inspection_allowed", "unlock_allowed_by_this_protocol"):
        if holdout.get(key) is not False:
            issues.append(f"protocol.final_holdout_policy.{key} must be false")
    outputs = protocol.get("outputs_after_execution", {})
    expected_outputs = {
        "raw_results": _display(raw_path),
        "summary": _display(summary_path),
        "report": _display(report_path),
    }
    for key, expected in expected_outputs.items():
        if outputs.get(key) != expected:
            issues.append(f"protocol.outputs_after_execution.{key}: expected {expected}")
    checksums = protocol.get("artifact_checksums", {})
    for name, record in checksums.items():
        path = ROOT / str(record.get("path", ""))
        if not path.exists():
            issues.append(f"protocol.artifact_checksums.{name}: missing path")
            continue
        if _sha256_file(path) != record.get("sha256"):
            issues.append(f"protocol.artifact_checksums.{name}: sha256 mismatch")
    if protocol.get("phase10_exact_anchor_sha256_without_self") != _sha256_json_payload(
        protocol,
        self_key="phase10_exact_anchor_sha256_without_self",
    ):
        issues.append("protocol.phase10_exact_anchor_sha256_without_self: mismatch")


def _validate_report(report: str, issues: list[str]) -> None:
    for section in (
        "Scope and Anti-Claims",
        "Execution Scope",
        "Result Counts",
        "Exact Anchor Outputs",
        "Validation Evidence",
        "Remaining Work",
    ):
        if f"## {section}" not in report:
            issues.append(f"report: missing section {section!r}")
    lowered = report.lower()
    for token in ("final holdout remains locked", "not sbpo reproduction", "small-certified status"):
        if token not in lowered:
            issues.append(f"report: missing phrase {token!r}")


def _error_type_counts(rows: list[dict[str, str]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        if row.get("status") == "ok":
            continue
        error_type = row.get("error_type", "")
        if not error_type:
            continue
        counts[error_type] = counts.get(error_type, 0) + 1
    return counts


def _read_csv(path: Path, label: str, issues: list[str]) -> list[dict[str, str]] | None:
    if not path.exists():
        issues.append(f"{label}: missing {_display(path)}")
        return None
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = sorted(set(FIELDNAMES) - set(reader.fieldnames or []))
        if label == "raw" and missing:
            issues.append(f"raw: missing columns {missing}")
            return None
        return list(reader)


def _read_json(path: Path, label: str, issues: list[str]) -> dict[str, Any] | None:
    if not path.exists():
        issues.append(f"{label}: missing {_display(path)}")
        return None
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as error:
        issues.append(f"{label}: invalid JSON line {error.lineno}: {error.msg}")
        return None
    if not isinstance(data, dict):
        issues.append(f"{label}: expected JSON object")
        return None
    return data


def _read_text(path: Path, label: str, issues: list[str]) -> str | None:
    if not path.exists():
        issues.append(f"{label}: missing {_display(path)}")
        return None
    return path.read_text(encoding="utf-8")


def _row_key(row: dict[str, str]) -> tuple[str, str, str, str]:
    return (row["suite"], row["axis"], row["scenario"], row["instance_path"])


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_json_payload(payload: dict[str, Any], *, self_key: str) -> str:
    clone = dict(payload)
    clone.pop(self_key, None)
    serialized = json.dumps(clone, sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    parser.add_argument("--raw", default=str(DEFAULT_RAW))
    parser.add_argument("--summary", default=str(DEFAULT_SUMMARY))
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
