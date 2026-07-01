#!/usr/bin/env python3
"""Validate the Phase 11 final-holdout unlock gate artifact."""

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

from build_phase11_holdout_unlock_gate import (  # noqa: E402
    AUTHORIZATION_ARTIFACT,
    AUTHORIZATION_DRAFT_ARTIFACT,
    AUTHORIZATION_SCHEMA_VERSION,
    AUTHORIZATION_VALIDATOR,
    HOLDOUT_GATE_STATUS,
    PROTOCOL_LABEL,
)
from validate_phase11_container_certification import validate_phase11_container_certification  # noqa: E402
from validate_phase11_environment_snapshot import validate_phase11_environment_snapshot  # noqa: E402
from validate_phase11_final_report import validate_phase11_final_report  # noqa: E402
from validate_phase11_reproducibility_package import validate_phase11_package  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_holdout_unlock_gate_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE11_HOLDOUT_UNLOCK_GATE.md"


@dataclass(frozen=True)
class Phase11HoldoutUnlockGateValidation:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_phase11_holdout_unlock_gate(Path(args.protocol), Path(args.report))
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase11 holdout unlock gate validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
    return 0 if result.issue_count == 0 else 2


def validate_phase11_holdout_unlock_gate(
    protocol_path: Path = DEFAULT_PROTOCOL,
    report_path: Path = DEFAULT_REPORT,
    *,
    validate_prerequisites: bool = True,
) -> Phase11HoldoutUnlockGateValidation:
    issues: list[str] = []
    if validate_prerequisites:
        for label, result in (
            ("phase11 package", validate_phase11_package()),
            ("phase11 final report", validate_phase11_final_report(validate_package_prerequisite=False)),
            ("phase11 environment snapshot", validate_phase11_environment_snapshot()),
            ("phase11 container certification", validate_phase11_container_certification()),
        ):
            if result.issue_count:
                issues.append(f"{label} prerequisite has {result.issue_count} issue(s)")

    protocol = _read_json(protocol_path, "protocol", issues)
    report = _read_text(report_path, "report", issues)
    if protocol is not None:
        _validate_protocol(protocol, protocol_path, report_path, issues)
    if report is not None:
        _validate_report(report, report_path, issues)

    split = (protocol or {}).get("split_lock_summary", {}) if isinstance(protocol, dict) else {}
    summary = {
        "completion_status": "phase11_holdout_unlock_gate_validated" if not issues else "not_ready",
        "phase11_holdout_gate_status": HOLDOUT_GATE_STATUS if not issues else "blocked",
        "final_holdout_unlocked": False,
        "unlock_authorized": False,
        "protocol": _display(protocol_path),
        "report": _display(report_path),
        "prerequisites_checked": validate_prerequisites,
        "final_holdout_instance_count": (
            int(split.get("final_holdout_instance_count", 0)) if isinstance(split, dict) else 0
        ),
        "anti_claims": [
            "This validates the non-unlocking holdout gate only.",
            "The final holdout remains locked.",
            "This is not final-holdout execution approval.",
        ],
    }
    return Phase11HoldoutUnlockGateValidation(len(issues), issues, summary)


def _validate_protocol(
    protocol: dict[str, Any],
    protocol_path: Path,
    report_path: Path,
    issues: list[str],
) -> None:
    expected = {
        "schema_version": "phase11_holdout_unlock_gate_v1",
        "protocol_label": PROTOCOL_LABEL,
        "status": "executed",
        "phase": 11,
        "phase11_holdout_gate_status": HOLDOUT_GATE_STATUS,
    }
    for key, value in expected.items():
        if protocol.get(key) != value:
            issues.append(f"protocol.{key}: expected {value!r}, got {protocol.get(key)!r}")

    completion = protocol.get("completion_claim", {})
    if not isinstance(completion, dict):
        issues.append("protocol.completion_claim: must be an object")
    elif completion.get("overall_goal_complete") is not False:
        issues.append("protocol.completion_claim.overall_goal_complete: expected false")

    if protocol.get("technical_prerequisites_passed") is not True:
        issues.append("protocol.technical_prerequisites_passed: expected true for current Phase 11 gate")
    failed = protocol.get("failed_technical_prerequisites")
    if failed not in ([], None):
        issues.append("protocol.failed_technical_prerequisites: expected empty list")

    _validate_technical_prerequisites(protocol.get("technical_prerequisites", {}), issues)
    _validate_authorization(protocol.get("authorization_prerequisite", {}), protocol.get("unlock_decision", {}), issues)
    _validate_future_authorization_contract(protocol.get("future_authorization_contract", {}), issues)
    _validate_holdout_policy(protocol.get("final_holdout_policy", {}), issues)
    _validate_split_lock(protocol.get("split_lock_summary", {}), issues)

    outputs = protocol.get("outputs_after_execution", {})
    if outputs.get("protocol") != _display(protocol_path):
        issues.append("protocol.outputs_after_execution.protocol does not match protocol path")
    if outputs.get("report") != _display(report_path):
        issues.append("protocol.outputs_after_execution.report does not match report path")

    if report_path.exists() and protocol.get("report_sha256") != _sha256_file(report_path):
        issues.append("protocol.report_sha256: mismatch")

    checksums = protocol.get("artifact_checksums", {})
    if not isinstance(checksums, dict) or not checksums:
        issues.append("protocol.artifact_checksums: missing or empty")
    else:
        for name, record in checksums.items():
            if not isinstance(record, dict):
                issues.append(f"protocol.artifact_checksums.{name}: must be an object")
                continue
            path = ROOT / str(record.get("path", ""))
            if record.get("exists") is not True:
                issues.append(f"protocol.artifact_checksums.{name}.exists: expected true")
                continue
            if not path.exists():
                issues.append(f"protocol.artifact_checksums.{name}: missing path {_display(path)}")
                continue
            if _sha256_file(path) != record.get("sha256"):
                issues.append(f"protocol.artifact_checksums.{name}: sha256 mismatch")

    anti_claims = " ".join(str(value).lower() for value in protocol.get("anti_claims", []))
    for token in ("final holdout", "final-holdout", "authorize", "performance claim"):
        if token not in anti_claims:
            issues.append(f"protocol.anti_claims: missing {token!r}")

    commands = " ".join(str(command) for command in protocol.get("recommended_commands", []))
    for command in (
        "python scripts/build_phase11_holdout_unlock_gate.py --generated-on 2026-06-30",
        "python scripts/validate_phase11_holdout_unlock_gate.py --json",
        "python scripts/validate_phase11_closeout_audit.py --json",
    ):
        if command not in commands:
            issues.append(f"protocol.recommended_commands: missing {command!r}")

    if protocol.get("phase11_holdout_gate_sha256_without_self") != _sha256_json_payload(protocol):
        issues.append("protocol.phase11_holdout_gate_sha256_without_self mismatch")


def _validate_technical_prerequisites(prerequisites: Any, issues: list[str]) -> None:
    required = {
        "phase8_split_lock_manifest",
        "phase8_nonholdout_freeze",
        "phase9_selected_candidate_freeze",
        "phase11_reproducibility_package",
        "phase11_final_technical_report",
        "phase11_environment_snapshot",
        "phase11_container_build_certification",
    }
    if not isinstance(prerequisites, dict):
        issues.append("protocol.technical_prerequisites: expected object")
        return
    missing = required - set(prerequisites)
    if missing:
        issues.append(f"protocol.technical_prerequisites: missing {', '.join(sorted(missing))}")
    for name, record in prerequisites.items():
        if not isinstance(record, dict):
            issues.append(f"protocol.technical_prerequisites.{name}: must be an object")
            continue
        if record.get("passed") is not True:
            issues.append(f"protocol.technical_prerequisites.{name}.passed: expected true")
        if int(record.get("issue_count", 0)) != 0:
            issues.append(f"protocol.technical_prerequisites.{name}.issue_count: expected 0")
        if not record.get("status"):
            issues.append(f"protocol.technical_prerequisites.{name}.status: missing")
        if not record.get("evidence"):
            issues.append(f"protocol.technical_prerequisites.{name}.evidence: missing")


def _validate_authorization(authorization: Any, decision: Any, issues: list[str]) -> None:
    if not isinstance(authorization, dict):
        issues.append("protocol.authorization_prerequisite: expected object")
    else:
        if authorization.get("passed") is not False:
            issues.append("protocol.authorization_prerequisite.passed: expected false")
        if authorization.get("exists") is not False:
            issues.append("protocol.authorization_prerequisite.exists: expected false")
        _validate_draft_authorization_records(authorization, issues)
        if authorization.get("absence_required_for_non_unlocking_gate") is not True:
            issues.append("protocol.authorization_prerequisite.absence_required_for_non_unlocking_gate: expected true")
        if authorization.get("recognized_by_this_gate") is not False:
            issues.append("protocol.authorization_prerequisite.recognized_by_this_gate: expected false")
        if authorization.get("status") != "missing_required_authorization":
            issues.append("protocol.authorization_prerequisite.status: expected missing_required_authorization")
        if authorization.get("required_before_unlock") is not True:
            issues.append("protocol.authorization_prerequisite.required_before_unlock: expected true")
    if not isinstance(decision, dict):
        issues.append("protocol.unlock_decision: expected object")
    else:
        if decision.get("authorized") is not False:
            issues.append("protocol.unlock_decision.authorized: expected false")
        if decision.get("decision") != "deny_unlock":
            issues.append("protocol.unlock_decision.decision: expected deny_unlock")


def _validate_future_authorization_contract(contract: Any, issues: list[str]) -> None:
    if not isinstance(contract, dict):
        issues.append("protocol.future_authorization_contract: expected object")
        return
    if contract.get("schema_version") != AUTHORIZATION_SCHEMA_VERSION:
        issues.append(
            "protocol.future_authorization_contract.schema_version: "
            f"expected {AUTHORIZATION_SCHEMA_VERSION!r}"
        )
    if contract.get("artifact_path") != AUTHORIZATION_ARTIFACT:
        issues.append("protocol.future_authorization_contract.artifact_path: unexpected path")
    if contract.get("validator") != AUTHORIZATION_VALIDATOR:
        issues.append("protocol.future_authorization_contract.validator: unexpected validator path")
    expected_command = f"python {AUTHORIZATION_VALIDATOR} --artifact {AUTHORIZATION_ARTIFACT} --json"
    if contract.get("validation_command") != expected_command:
        issues.append("protocol.future_authorization_contract.validation_command: unexpected command")
    if contract.get("consumed_by_this_gate") is not False:
        issues.append("protocol.future_authorization_contract.consumed_by_this_gate: expected false")
    if contract.get("required_scope") != "phase11_final_holdout_evaluation_only":
        issues.append("protocol.future_authorization_contract.required_scope: expected phase11_final_holdout_evaluation_only")
    if int(contract.get("minimum_reviewer_count", 0)) < 1:
        issues.append("protocol.future_authorization_contract.minimum_reviewer_count: expected at least 1")

    required_fields = contract.get("required_fields", [])
    required_true_fields = contract.get("required_true_fields", [])
    required_false_fields = contract.get("required_false_fields", [])
    if not isinstance(required_fields, list) or not all(isinstance(field, str) for field in required_fields):
        issues.append("protocol.future_authorization_contract.required_fields: expected string list")
        required_fields = []
    if not isinstance(required_true_fields, list) or not all(isinstance(field, str) for field in required_true_fields):
        issues.append("protocol.future_authorization_contract.required_true_fields: expected string list")
        required_true_fields = []
    if not isinstance(required_false_fields, list) or not all(isinstance(field, str) for field in required_false_fields):
        issues.append("protocol.future_authorization_contract.required_false_fields: expected string list")
        required_false_fields = []

    required_field_set = set(required_fields)
    minimum_required = {
        "schema_version",
        "authorization_id",
        "authorized_by",
        "authorized_on_utc",
        "scope",
        "purpose",
        "holdout_manifest_sha256",
        "phase11_gate_protocol_sha256",
        "authorize_final_holdout_execution",
        "authorize_performance_inspection_after_execution",
        "code_config_metric_seed_split_freeze_attested",
        "technical_prerequisites_attested",
        "non_tuning_acknowledgement",
        "changes_allowed_after_authorization",
        "one_time_use",
    }
    missing = minimum_required - required_field_set
    if missing:
        issues.append(f"protocol.future_authorization_contract.required_fields: missing {', '.join(sorted(missing))}")
    for field in required_true_fields + required_false_fields:
        if field not in required_field_set:
            issues.append(f"protocol.future_authorization_contract: {field!r} not listed in required_fields")
    if set(required_true_fields) & set(required_false_fields):
        issues.append("protocol.future_authorization_contract: true/false field requirements overlap")


def _validate_holdout_policy(policy: Any, issues: list[str]) -> None:
    if not isinstance(policy, dict):
        issues.append("protocol.final_holdout_policy: expected object")
        return
    if policy.get("locked") is not True:
        issues.append("protocol.final_holdout_policy.locked: expected true")
    for key in (
        "unlock_authorized",
        "execution_allowed",
        "performance_inspection_allowed",
        "unlock_allowed_by_this_gate",
    ):
        if policy.get(key) is not False:
            issues.append(f"protocol.final_holdout_policy.{key}: expected false")
    if policy.get("status") != "locked_unexecuted_uninspected":
        issues.append("protocol.final_holdout_policy.status: expected locked_unexecuted_uninspected")


def _validate_split_lock(split: Any, issues: list[str]) -> None:
    if not isinstance(split, dict):
        issues.append("protocol.split_lock_summary: expected object")
        return
    if split.get("passed") is not True:
        issues.append("protocol.split_lock_summary.passed: expected true")
    if split.get("manifest_locked") is not True:
        issues.append("protocol.split_lock_summary.manifest_locked: expected true")
    for key in ("execution_allowed_before_unlock", "performance_inspection_allowed_before_unlock"):
        if split.get(key) is not False:
            issues.append(f"protocol.split_lock_summary.{key}: expected false")
    if int(split.get("final_holdout_instance_count", 0)) < 1:
        issues.append("protocol.split_lock_summary.final_holdout_instance_count: expected at least one")


def _validate_report(report: str, report_path: Path, issues: list[str]) -> None:
    lowered = report.lower()
    required_phrases = (
        "final holdout remains locked",
        "technical prerequisites passed: `true`",
        "unlock authorization: `false`",
        "draft authorization artifacts ignored",
        "future authorization contract",
        "future artifact validator",
        AUTHORIZATION_SCHEMA_VERSION,
        "final-holdout execution allowed: `false`",
        "final-holdout performance inspection allowed: `false`",
        HOLDOUT_GATE_STATUS,
        "overall goal complete: `false`",
    )
    for phrase in required_phrases:
        if phrase not in lowered:
            issues.append(f"{_display(report_path)}: missing phrase {phrase!r}")
    forbidden = ("todo", "tbd", "unlock authorization: `true`", "final-holdout execution allowed: `true`")
    for phrase in forbidden:
        if phrase in lowered:
            issues.append(f"{_display(report_path)}: contains forbidden placeholder/claim phrase {phrase!r}")


def _validate_draft_authorization_records(authorization: dict[str, Any], issues: list[str]) -> None:
    records = authorization.get("draft_artifacts_ignored")
    expected_exists = (ROOT / AUTHORIZATION_DRAFT_ARTIFACT).exists()
    if not isinstance(records, list):
        issues.append("protocol.authorization_prerequisite.draft_artifacts_ignored: expected list")
        return
    if authorization.get("draft_artifact_count") != len(records):
        issues.append("protocol.authorization_prerequisite.draft_artifact_count: mismatch")
    if expected_exists and not records:
        issues.append("protocol.authorization_prerequisite.draft_artifacts_ignored: draft artifact exists; rebuild gate")
    if not expected_exists and records:
        issues.append("protocol.authorization_prerequisite.draft_artifacts_ignored: stale draft records; rebuild gate")
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            issues.append(f"protocol.authorization_prerequisite.draft_artifacts_ignored[{index}]: expected object")
            continue
        if record.get("path") != AUTHORIZATION_DRAFT_ARTIFACT:
            issues.append(f"protocol.authorization_prerequisite.draft_artifacts_ignored[{index}].path: unexpected value")
        if record.get("recognized_by_this_gate") is not False:
            issues.append(
                "protocol.authorization_prerequisite."
                f"draft_artifacts_ignored[{index}].recognized_by_this_gate: expected false"
            )
        if record.get("valid_for_unlock") is not False:
            issues.append(
                "protocol.authorization_prerequisite."
                f"draft_artifacts_ignored[{index}].valid_for_unlock: expected false"
            )
        path = ROOT / str(record.get("path", ""))
        if record.get("exists") is not True:
            issues.append(f"protocol.authorization_prerequisite.draft_artifacts_ignored[{index}].exists: expected true")
        elif not path.exists():
            issues.append(f"protocol.authorization_prerequisite.draft_artifacts_ignored[{index}]: missing path")
        elif record.get("sha256") != _sha256_file(path):
            issues.append(f"protocol.authorization_prerequisite.draft_artifacts_ignored[{index}].sha256: mismatch")
        if "draft" not in str(record.get("reason", "")).lower():
            issues.append(f"protocol.authorization_prerequisite.draft_artifacts_ignored[{index}].reason: missing draft")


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
    clone.pop("phase11_holdout_gate_sha256_without_self", None)
    serialized = json.dumps(clone, sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
