#!/usr/bin/env python3
"""Validate the Phase 11 container build certification artifact."""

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

from build_phase11_container_certification import CERTIFICATION_STATUS  # noqa: E402


DEFAULT_CERTIFICATION = ROOT / "experiments" / "runs" / "phase11_container_build_certification.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE11_CONTAINER_BUILD_CERTIFICATION.md"


@dataclass(frozen=True)
class Phase11ContainerCertificationValidation:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_phase11_container_certification(Path(args.certification), Path(args.report))
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase11 container certification validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
    return 0 if result.issue_count == 0 else 2


def validate_phase11_container_certification(
    certification_path: Path = DEFAULT_CERTIFICATION,
    report_path: Path = DEFAULT_REPORT,
) -> Phase11ContainerCertificationValidation:
    issues: list[str] = []
    certification = _read_json(certification_path, "certification", issues)
    report = _read_text(report_path, "report", issues)
    if certification is not None:
        _validate_certification(certification, certification_path, report_path, issues)
    if report is not None:
        _validate_report(report, report_path, issues)
    summary = {
        "completion_status": "phase11_container_certification_validated" if not issues else "not_ready",
        "phase11_container_certification_status": CERTIFICATION_STATUS if not issues else "blocked",
        "final_holdout_unlocked": False,
        "certification": _display(certification_path),
        "report": _display(report_path),
        "tag": certification.get("tag") if isinstance(certification, dict) else None,
        "anti_claims": [
            "This validates a current-host Phase 11 container build only.",
            "The final holdout remains locked.",
            "This is not final-holdout execution approval.",
        ],
    }
    return Phase11ContainerCertificationValidation(len(issues), issues, summary)


def _validate_certification(
    certification: dict[str, Any],
    certification_path: Path,
    report_path: Path,
    issues: list[str],
) -> None:
    expected = {
        "schema_version": "phase11_container_build_certification_v1",
        "phase": 11,
        "status": CERTIFICATION_STATUS,
    }
    for key, value in expected.items():
        if certification.get(key) != value:
            issues.append(f"certification.{key}: expected {value!r}, got {certification.get(key)!r}")

    holdout = certification.get("final_holdout_policy", {})
    if not isinstance(holdout, dict):
        issues.append("certification.final_holdout_policy: must be an object")
    else:
        if holdout.get("locked") is not True:
            issues.append("certification.final_holdout_policy.locked: expected true")
        for key in ("execution_allowed", "performance_inspection_allowed", "unlock_allowed_by_this_certification"):
            if holdout.get(key) is not False:
                issues.append(f"certification.final_holdout_policy.{key}: expected false")

    commands = certification.get("commands", {})
    if not isinstance(commands, dict):
        issues.append("certification.commands: must be an object")
    else:
        for name in ("build", "run_validator", "inspect_image"):
            record = commands.get(name, {})
            if not isinstance(record, dict):
                issues.append(f"certification.commands.{name}: must be an object")
                continue
            if record.get("return_code") != 0:
                issues.append(f"certification.commands.{name}.return_code: expected 0")

    payload = certification.get("run_validator_payload")
    if not isinstance(payload, dict):
        issues.append("certification.run_validator_payload: must be validator JSON object")
    elif payload.get("status") != "ok":
        issues.append("certification.run_validator_payload.status: expected ok")

    image = certification.get("docker_image", {})
    if not isinstance(image, dict):
        issues.append("certification.docker_image: must be an object")
    else:
        if not image.get("id"):
            issues.append("certification.docker_image.id: missing")
        if not image.get("repo_tags"):
            issues.append("certification.docker_image.repo_tags: missing")

    build_policy = certification.get("build_policy", {})
    if not isinstance(build_policy, dict):
        issues.append("certification.build_policy: must be an object")
    else:
        if build_policy.get("offline_default_path") is not True:
            issues.append("certification.build_policy.offline_default_path: expected true")
        if build_policy.get("install_phase11_lock") is not False:
            issues.append("certification.build_policy.install_phase11_lock: expected false")

    if report_path.exists() and certification.get("report_sha256") != _sha256_file(report_path):
        issues.append("certification.report_sha256: mismatch")

    checksums = certification.get("artifact_checksums", {})
    if not isinstance(checksums, dict) or not checksums:
        issues.append("certification.artifact_checksums: missing or empty")
    else:
        for name, record in checksums.items():
            if not isinstance(record, dict):
                issues.append(f"certification.artifact_checksums.{name}: must be an object")
                continue
            path = ROOT / str(record.get("path", ""))
            if record.get("exists") is not True:
                issues.append(f"certification.artifact_checksums.{name}.exists: expected true")
                continue
            if not path.exists():
                issues.append(f"certification.artifact_checksums.{name}: missing path {_display(path)}")
                continue
            if _sha256_file(path) != record.get("sha256"):
                issues.append(f"certification.artifact_checksums.{name}: sha256 mismatch")

    anti_claims = " ".join(str(value).lower() for value in certification.get("anti_claims", []))
    for token in ("final holdout", "final-holdout", "lock installs", "glpk 4.55"):
        if token not in anti_claims:
            issues.append(f"certification.anti_claims: missing {token!r}")

    outputs = certification.get("outputs_after_execution", {})
    if outputs.get("certification") != _display(certification_path):
        issues.append("certification.outputs_after_execution.certification does not match path")
    if outputs.get("report") != _display(report_path):
        issues.append("certification.outputs_after_execution.report does not match path")

    if certification.get("phase11_container_certification_sha256_without_self") != _sha256_json_payload(certification):
        issues.append("certification.phase11_container_certification_sha256_without_self mismatch")


def _validate_report(report: str, report_path: Path, issues: list[str]) -> None:
    lowered = report.lower()
    required_phrases = (
        "phase 11 container build certification",
        "final holdout remains locked",
        "certification status",
        CERTIFICATION_STATUS,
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
    clone.pop("phase11_container_certification_sha256_without_self", None)
    serialized = json.dumps(clone, sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--certification", default=str(DEFAULT_CERTIFICATION))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
