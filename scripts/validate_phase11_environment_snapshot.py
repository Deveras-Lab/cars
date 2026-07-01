#!/usr/bin/env python3
"""Validate the Phase 11 current-host environment snapshot."""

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

from build_phase11_environment_snapshot import (  # noqa: E402
    PHASE11_ENVIRONMENT_STATUS,
    PROTOCOL_LABEL,
)


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_environment_snapshot_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE11_ENVIRONMENT_SNAPSHOT.md"
DEFAULT_LOCK = ROOT / "requirements-phase11-lock.txt"


@dataclass(frozen=True)
class Phase11EnvironmentSnapshotValidation:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_phase11_environment_snapshot(Path(args.protocol), Path(args.report), Path(args.lockfile))
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase11 environment snapshot validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
    return 0 if result.issue_count == 0 else 2


def validate_phase11_environment_snapshot(
    protocol_path: Path = DEFAULT_PROTOCOL,
    report_path: Path = DEFAULT_REPORT,
    lock_path: Path = DEFAULT_LOCK,
) -> Phase11EnvironmentSnapshotValidation:
    issues: list[str] = []
    protocol = _read_json(protocol_path, "protocol", issues)
    report = _read_text(report_path, "report", issues)
    lock_text = _read_text(lock_path, "lockfile", issues)
    if protocol is not None:
        _validate_protocol(protocol, protocol_path, report_path, lock_path, lock_text, issues)
    if report is not None:
        _validate_report(report, report_path, issues)
    lock_record = (protocol or {}).get("python_lockfile", {}) if isinstance(protocol, dict) else {}
    summary = {
        "completion_status": "phase11_environment_snapshot_validated" if not issues else "not_ready",
        "phase11_environment_status": PHASE11_ENVIRONMENT_STATUS if not issues else "blocked",
        "final_holdout_unlocked": False,
        "protocol": _display(protocol_path),
        "report": _display(report_path),
        "lockfile": _display(lock_path),
        "lock_package_count": int(lock_record.get("package_count", 0)) if isinstance(lock_record, dict) else 0,
        "non_portable_lock_entry_count": (
            int(lock_record.get("non_portable_entry_count", 0)) if isinstance(lock_record, dict) else 0
        ),
        "anti_claims": [
            "This validates a current-host environment snapshot only.",
            "The final holdout remains locked.",
            "This is not final-holdout execution approval.",
        ],
    }
    return Phase11EnvironmentSnapshotValidation(len(issues), issues, summary)


def _validate_protocol(
    protocol: dict[str, Any],
    protocol_path: Path,
    report_path: Path,
    lock_path: Path,
    lock_text: str | None,
    issues: list[str],
) -> None:
    expected = {
        "schema_version": "phase11_environment_snapshot_v1",
        "protocol_label": PROTOCOL_LABEL,
        "status": "executed",
        "phase": 11,
        "phase11_environment_status": PHASE11_ENVIRONMENT_STATUS,
    }
    for key, value in expected.items():
        if protocol.get(key) != value:
            issues.append(f"protocol.{key}: expected {value!r}, got {protocol.get(key)!r}")

    holdout = protocol.get("final_holdout_policy", {})
    if not isinstance(holdout, dict):
        issues.append("protocol.final_holdout_policy: must be an object")
    else:
        if holdout.get("locked") is not True:
            issues.append("protocol.final_holdout_policy.locked: expected true")
        for key in ("execution_allowed", "performance_inspection_allowed", "unlock_allowed_by_this_snapshot"):
            if holdout.get(key) is not False:
                issues.append(f"protocol.final_holdout_policy.{key}: expected false")

    lock_record = protocol.get("python_lockfile", {})
    if not isinstance(lock_record, dict):
        issues.append("protocol.python_lockfile: must be an object")
    else:
        if lock_record.get("path") != _display(lock_path):
            issues.append("protocol.python_lockfile.path does not match lockfile path")
        if lock_record.get("status") != "complete_current_environment_freeze":
            issues.append("protocol.python_lockfile.status: expected complete_current_environment_freeze")
        if int(lock_record.get("package_count", 0)) < 1:
            issues.append("protocol.python_lockfile.package_count: expected at least one package")
        if lock_text is not None:
            lock_lines = [line for line in lock_text.splitlines() if line.strip() and not line.startswith("#")]
            if len(lock_lines) != int(lock_record.get("package_count", -1)):
                issues.append("protocol.python_lockfile.package_count: mismatch with lockfile line count")
            if _sha256_text(lock_text) != lock_record.get("sha256"):
                issues.append("protocol.python_lockfile.sha256: mismatch")

    cpu = protocol.get("cpu_fingerprint", {})
    if not isinstance(cpu, dict):
        issues.append("protocol.cpu_fingerprint: must be an object")
    else:
        for key in ("model_name", "os_cpu_count", "fingerprint_sha256"):
            if not cpu.get(key):
                issues.append(f"protocol.cpu_fingerprint.{key}: missing")

    container = protocol.get("container_artifacts", {})
    if not isinstance(container, dict):
        issues.append("protocol.container_artifacts: must be an object")
    else:
        if container.get("container_build_validated_by_this_snapshot") is not False:
            issues.append("protocol.container_artifacts.container_build_validated_by_this_snapshot: expected false")
        if container.get("historical_glpk_tarball_sha_verified_by_this_snapshot") is not False:
            issues.append("protocol.container_artifacts.historical_glpk_tarball_sha_verified_by_this_snapshot: expected false")

    outputs = protocol.get("outputs_after_execution", {})
    if outputs.get("protocol") != _display(protocol_path):
        issues.append("protocol.outputs_after_execution.protocol does not match protocol path")
    if outputs.get("report") != _display(report_path):
        issues.append("protocol.outputs_after_execution.report does not match report path")
    if outputs.get("lockfile") != _display(lock_path):
        issues.append("protocol.outputs_after_execution.lockfile does not match lockfile path")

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
    for token in ("final holdout", "final-holdout", "glpk 4.55", "python lock"):
        if token not in anti_claims:
            issues.append(f"protocol.anti_claims: missing {token!r}")

    if protocol.get("phase11_environment_sha256_without_self") != _sha256_json_payload(protocol):
        issues.append("protocol.phase11_environment_sha256_without_self mismatch")


def _validate_report(report: str, report_path: Path, issues: list[str]) -> None:
    lowered = report.lower()
    required_phrases = (
        "final holdout remains locked",
        "cpu fingerprint",
        "python lock snapshot",
        "container artifacts",
        PHASE11_ENVIRONMENT_STATUS,
    )
    for phrase in required_phrases:
        if phrase not in lowered:
            issues.append(f"{_display(report_path)}: missing phrase {phrase!r}")
    forbidden = ("todo", "tbd", "final-holdout performance claim")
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
    clone.pop("phase11_environment_sha256_without_self", None)
    serialized = json.dumps(clone, sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


def _sha256_text(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--lockfile", default=str(DEFAULT_LOCK))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
