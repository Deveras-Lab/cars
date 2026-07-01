#!/usr/bin/env python3
"""Validate the Phase 11 target-machine reproducibility handoff artifact."""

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

from build_phase11_target_machine_handoff import (  # noqa: E402
    HANDOFF_STATUS,
    PROTOCOL_LABEL,
    TARGET_MACHINE_CERTIFICATION_ARTIFACT,
    TARGET_MACHINE_CERTIFICATION_SCHEMA_VERSION,
    TARGET_MACHINE_CERTIFICATION_VALIDATOR,
)
from validate_phase11_container_certification import validate_phase11_container_certification  # noqa: E402
from validate_phase11_environment_snapshot import validate_phase11_environment_snapshot  # noqa: E402
from validate_phase11_holdout_unlock_gate import validate_phase11_holdout_unlock_gate  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_target_machine_handoff_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE11_TARGET_MACHINE_HANDOFF.md"


@dataclass(frozen=True)
class Phase11TargetMachineHandoffValidation:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_phase11_target_machine_handoff(Path(args.protocol), Path(args.report))
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase11 target-machine handoff validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
    return 0 if result.issue_count == 0 else 2


def validate_phase11_target_machine_handoff(
    protocol_path: Path = DEFAULT_PROTOCOL,
    report_path: Path = DEFAULT_REPORT,
    *,
    validate_prerequisites: bool = True,
) -> Phase11TargetMachineHandoffValidation:
    issues: list[str] = []
    if validate_prerequisites:
        for label, result in (
            ("phase11 environment snapshot", validate_phase11_environment_snapshot()),
            ("phase11 container certification", validate_phase11_container_certification()),
            ("phase11 holdout unlock gate", validate_phase11_holdout_unlock_gate()),
        ):
            if result.issue_count:
                issues.append(f"{label} prerequisite has {result.issue_count} issue(s)")

    protocol = _read_json(protocol_path, "protocol", issues)
    report = _read_text(report_path, "report", issues)
    if protocol is not None:
        _validate_protocol(protocol, protocol_path, report_path, issues)
    if report is not None:
        _validate_report(report, report_path, issues)

    runner_plan = (protocol or {}).get("reproduction_runner_plan", {}) if isinstance(protocol, dict) else {}
    target_execution = (protocol or {}).get("target_machine_execution", {}) if isinstance(protocol, dict) else {}
    summary = {
        "completion_status": "phase11_target_machine_handoff_validated" if not issues else "not_ready",
        "phase11_target_handoff_status": HANDOFF_STATUS if not issues else "blocked",
        "final_holdout_unlocked": False,
        "external_target_machine_certified": (
            bool(target_execution.get("external_target_machine_certified")) if isinstance(target_execution, dict) else False
        ),
        "runner_command_count": int(runner_plan.get("command_count", 0)) if isinstance(runner_plan, dict) else 0,
        "protocol": _display(protocol_path),
        "report": _display(report_path),
        "prerequisites_checked": validate_prerequisites,
        "anti_claims": [
            "This validates the target-machine handoff only.",
            "The final holdout remains locked.",
            "This is not external-machine certification.",
        ],
    }
    return Phase11TargetMachineHandoffValidation(len(issues), issues, summary)


def _validate_protocol(
    protocol: dict[str, Any],
    protocol_path: Path,
    report_path: Path,
    issues: list[str],
) -> None:
    expected = {
        "schema_version": "phase11_target_machine_handoff_v1",
        "protocol_label": PROTOCOL_LABEL,
        "status": "executed",
        "phase": 11,
        "phase11_target_handoff_status": HANDOFF_STATUS,
    }
    for key, value in expected.items():
        if protocol.get(key) != value:
            issues.append(f"protocol.{key}: expected {value!r}, got {protocol.get(key)!r}")

    if protocol.get("current_host_prerequisites_passed") is not True:
        issues.append("protocol.current_host_prerequisites_passed: expected true")
    failed = protocol.get("failed_current_host_prerequisites")
    if failed not in ([], None):
        issues.append("protocol.failed_current_host_prerequisites: expected empty list")

    _validate_prerequisites(protocol.get("current_host_prerequisites", {}), issues)
    _validate_target_execution(protocol.get("target_machine_execution", {}), issues)
    _validate_certificate_contract(protocol.get("target_machine_certificate_contract", {}), issues)
    _validate_holdout_policy(protocol.get("final_holdout_policy", {}), issues)
    _validate_runner_plan(protocol.get("reproduction_runner_plan", {}), issues)

    completion = protocol.get("completion_claim", {})
    if not isinstance(completion, dict):
        issues.append("protocol.completion_claim: must be an object")
    elif completion.get("overall_goal_complete") is not False:
        issues.append("protocol.completion_claim.overall_goal_complete: expected false")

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
    for token in ("external target machine", "final holdout", "final-holdout", "python lock", "glpk 4.55"):
        if token not in anti_claims:
            issues.append(f"protocol.anti_claims: missing {token!r}")

    commands = " ".join(str(command) for command in protocol.get("target_machine_commands", []))
    for command in (
        "python scripts/build_phase11_environment_snapshot.py --generated-on 2026-06-30",
        "python scripts/build_phase11_container_certification.py --generated-on 2026-06-30 --tag graphopt-phase11-repro:phase11-20260630",
        "python scripts/build_phase11_target_machine_handoff.py --generated-on 2026-06-30",
        "python scripts/reproduce_phase11_outputs.py --generated-on 2026-06-30",
        "python scripts/validate_phase11_reproduction_manifest.py --json",
        "python scripts/validate_phase11_target_machine_handoff.py --json",
    ):
        if command not in commands:
            issues.append(f"protocol.target_machine_commands: missing {command!r}")

    if protocol.get("phase11_target_handoff_sha256_without_self") != _sha256_json_payload(protocol):
        issues.append("protocol.phase11_target_handoff_sha256_without_self mismatch")


def _validate_prerequisites(prerequisites: Any, issues: list[str]) -> None:
    required = {
        "phase11_reproducibility_package",
        "phase11_final_technical_report",
        "phase11_environment_snapshot",
        "phase11_container_build_certification",
        "phase11_holdout_unlock_gate",
    }
    if not isinstance(prerequisites, dict):
        issues.append("protocol.current_host_prerequisites: expected object")
        return
    missing = required - set(prerequisites)
    if missing:
        issues.append(f"protocol.current_host_prerequisites: missing {', '.join(sorted(missing))}")
    for name, record in prerequisites.items():
        if not isinstance(record, dict):
            issues.append(f"protocol.current_host_prerequisites.{name}: must be an object")
            continue
        if record.get("passed") is not True:
            issues.append(f"protocol.current_host_prerequisites.{name}.passed: expected true")
        if int(record.get("issue_count", 0)) != 0:
            issues.append(f"protocol.current_host_prerequisites.{name}.issue_count: expected 0")
        if not record.get("status"):
            issues.append(f"protocol.current_host_prerequisites.{name}.status: missing")
        if not record.get("evidence"):
            issues.append(f"protocol.current_host_prerequisites.{name}.evidence: missing")


def _validate_target_execution(target_execution: Any, issues: list[str]) -> None:
    if not isinstance(target_execution, dict):
        issues.append("protocol.target_machine_execution: expected object")
        return
    if target_execution.get("external_target_machine_rerun_performed") is not False:
        issues.append("protocol.target_machine_execution.external_target_machine_rerun_performed: expected false")
    if target_execution.get("external_target_machine_certified") is not False:
        issues.append("protocol.target_machine_execution.external_target_machine_certified: expected false")
    if not target_execution.get("target_machine_certificate_path"):
        issues.append("protocol.target_machine_execution.target_machine_certificate_path: missing")
    elif target_execution.get("target_machine_certificate_path") != TARGET_MACHINE_CERTIFICATION_ARTIFACT:
        issues.append("protocol.target_machine_execution.target_machine_certificate_path: unexpected path")


def _validate_certificate_contract(contract: Any, issues: list[str]) -> None:
    if not isinstance(contract, dict):
        issues.append("protocol.target_machine_certificate_contract: expected object")
        return
    if contract.get("schema_version") != TARGET_MACHINE_CERTIFICATION_SCHEMA_VERSION:
        issues.append(
            "protocol.target_machine_certificate_contract.schema_version: "
            f"expected {TARGET_MACHINE_CERTIFICATION_SCHEMA_VERSION!r}"
        )
    if contract.get("artifact_path") != TARGET_MACHINE_CERTIFICATION_ARTIFACT:
        issues.append("protocol.target_machine_certificate_contract.artifact_path: unexpected path")
    if contract.get("validator") != TARGET_MACHINE_CERTIFICATION_VALIDATOR:
        issues.append("protocol.target_machine_certificate_contract.validator: unexpected validator path")
    expected_command = (
        f"python {TARGET_MACHINE_CERTIFICATION_VALIDATOR} --artifact "
        f"{TARGET_MACHINE_CERTIFICATION_ARTIFACT} --json"
    )
    if contract.get("validation_command") != expected_command:
        issues.append("protocol.target_machine_certificate_contract.validation_command: unexpected command")
    if contract.get("consumed_by_this_handoff") is not False:
        issues.append("protocol.target_machine_certificate_contract.consumed_by_this_handoff: expected false")
    if int(contract.get("minimum_command_count", 0)) < 15:
        issues.append("protocol.target_machine_certificate_contract.minimum_command_count: expected at least 15")

    required_fields = contract.get("required_fields", [])
    required_true_fields = contract.get("required_true_fields", [])
    required_false_fields = contract.get("required_false_fields", [])
    if not isinstance(required_fields, list) or not all(isinstance(field, str) for field in required_fields):
        issues.append("protocol.target_machine_certificate_contract.required_fields: expected string list")
        required_fields = []
    if not isinstance(required_true_fields, list) or not all(isinstance(field, str) for field in required_true_fields):
        issues.append("protocol.target_machine_certificate_contract.required_true_fields: expected string list")
        required_true_fields = []
    if not isinstance(required_false_fields, list) or not all(isinstance(field, str) for field in required_false_fields):
        issues.append("protocol.target_machine_certificate_contract.required_false_fields: expected string list")
        required_false_fields = []

    required_field_set = set(required_fields)
    minimum_required = {
        "schema_version",
        "certificate_id",
        "certified_by",
        "certified_on_utc",
        "target_machine_label",
        "target_machine_os",
        "target_machine_cpu",
        "repository_commit",
        "phase11_handoff_protocol_sha256",
        "phase11_reproduction_manifest_sha256",
        "all_phase11_commands_reran",
        "all_phase11_validators_passed",
        "final_holdout_unlocked",
        "external_target_machine_certified",
        "notes",
    }
    missing = minimum_required - required_field_set
    if missing:
        issues.append(
            "protocol.target_machine_certificate_contract.required_fields: "
            f"missing {', '.join(sorted(missing))}"
        )
    for field in required_true_fields + required_false_fields:
        if field not in required_field_set:
            issues.append(f"protocol.target_machine_certificate_contract: {field!r} not listed in required_fields")
    if set(required_true_fields) & set(required_false_fields):
        issues.append("protocol.target_machine_certificate_contract: true/false field requirements overlap")


def _validate_holdout_policy(policy: Any, issues: list[str]) -> None:
    if not isinstance(policy, dict):
        issues.append("protocol.final_holdout_policy: expected object")
        return
    if policy.get("locked") is not True:
        issues.append("protocol.final_holdout_policy.locked: expected true")
    for key in ("execution_allowed", "performance_inspection_allowed", "unlock_allowed_by_this_handoff"):
        if policy.get(key) is not False:
            issues.append(f"protocol.final_holdout_policy.{key}: expected false")


def _validate_runner_plan(plan: Any, issues: list[str]) -> None:
    if not isinstance(plan, dict):
        issues.append("protocol.reproduction_runner_plan: expected object")
        return
    if int(plan.get("command_count", 0)) < 15:
        issues.append("protocol.reproduction_runner_plan.command_count: expected at least 15")
    labels = plan.get("labels", [])
    if not isinstance(labels, list):
        issues.append("protocol.reproduction_runner_plan.labels: expected list")
        return
    for label in ("build_target_machine_handoff", "validate_target_machine_handoff", "validate_hygiene"):
        if label not in labels:
            issues.append(f"protocol.reproduction_runner_plan.labels: missing {label!r}")


def _validate_report(report: str, report_path: Path, issues: list[str]) -> None:
    lowered = report.lower()
    required_phrases = (
        "target-machine reproducibility handoff",
        "not an external-machine certification",
        "current-host prerequisites passed: `true`",
        "external target-machine certified: `false`",
        "external certification contract",
        "future artifact validator",
        TARGET_MACHINE_CERTIFICATION_SCHEMA_VERSION,
        "final holdout remains locked",
        "final-holdout execution allowed: `false`",
        HANDOFF_STATUS,
        "overall goal complete: `false`",
    )
    for phrase in required_phrases:
        if phrase not in lowered:
            issues.append(f"{_display(report_path)}: missing phrase {phrase!r}")
    forbidden = ("todo", "tbd", "external target-machine certified: `true`", "final-holdout execution allowed: `true`")
    for phrase in forbidden:
        if phrase in lowered:
            issues.append(f"{_display(report_path)}: contains forbidden placeholder/claim phrase {phrase!r}")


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
    clone.pop("phase11_target_handoff_sha256_without_self", None)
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
