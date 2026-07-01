#!/usr/bin/env python3
"""Validate a future Phase 11 external target-machine certification artifact.

This validator checks the evidence artifact shape only. It does not create an
external certification, execute commands, or unlock the final holdout.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase11_target_machine_handoff import (  # noqa: E402
    TARGET_MACHINE_CERTIFICATION_ARTIFACT,
    TARGET_MACHINE_CERTIFICATION_SCHEMA_VERSION,
)


DEFAULT_ARTIFACT = ROOT / TARGET_MACHINE_CERTIFICATION_ARTIFACT
TARGET_HANDOFF_PROTOCOL = "experiments/protocols/phase11_target_machine_handoff_v1.json"
REPRODUCTION_MANIFEST = "experiments/runs/phase11_reproduction_manifest.json"

REQUIRED_STRING_FIELDS = (
    "schema_version",
    "certificate_id",
    "certified_by",
    "certified_on_utc",
    "target_machine_label",
    "target_machine_os",
    "target_machine_cpu",
    "repository_commit",
    "phase11_handoff_protocol_path",
    "phase11_handoff_protocol_sha256",
    "phase11_reproduction_manifest_path",
    "phase11_reproduction_manifest_sha256",
    "notes",
)
REQUIRED_TRUE_FIELDS = (
    "all_phase11_commands_reran",
    "all_phase11_validators_passed",
    "external_target_machine_certified",
)
REQUIRED_FALSE_FIELDS = (
    "final_holdout_unlocked",
)
PLACEHOLDER_TOKENS = (
    "REPLACE_WITH",
    "PLACEHOLDER",
    "TBD",
    "TODO",
    "<",
    ">",
)


@dataclass(frozen=True)
class Phase11TargetMachineCertificationArtifactValidation:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_phase11_target_machine_certification_artifact(Path(args.artifact))
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase11 target-machine certification artifact validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
    return 0 if result.issue_count == 0 else 2


def validate_phase11_target_machine_certification_artifact(
    artifact_path: Path = DEFAULT_ARTIFACT,
) -> Phase11TargetMachineCertificationArtifactValidation:
    issues: list[str] = []
    artifact = _read_json(artifact_path, "target-machine certification artifact", issues)
    if artifact is not None:
        _validate_artifact(artifact, issues)

    summary = {
        "completion_status": "phase11_target_machine_certification_artifact_validated" if not issues else "not_ready",
        "target_machine_certification_artifact_valid": not issues,
        "artifact": _display(artifact_path),
        "external_target_machine_certified": not issues,
        "final_holdout_unlocked": False,
        "anti_claims": [
            "This validates a future target-machine certificate artifact only.",
            "This command does not execute the reproduction workflow.",
            "This command does not unlock or inspect the final holdout.",
        ],
    }
    return Phase11TargetMachineCertificationArtifactValidation(len(issues), issues, summary)


def _validate_artifact(artifact: dict[str, Any], issues: list[str]) -> None:
    if artifact.get("template_only") is True:
        issues.append("artifact.template_only: templates are not valid target-machine certificates")
    for field in REQUIRED_STRING_FIELDS:
        value = artifact.get(field)
        if not isinstance(value, str) or not value.strip():
            issues.append(f"artifact.{field}: expected non-empty string")
        elif _looks_like_placeholder(value):
            issues.append(f"artifact.{field}: replace placeholder value before validation")

    if artifact.get("schema_version") != TARGET_MACHINE_CERTIFICATION_SCHEMA_VERSION:
        issues.append(f"artifact.schema_version: expected {TARGET_MACHINE_CERTIFICATION_SCHEMA_VERSION!r}")
    _validate_utc_timestamp(artifact.get("certified_on_utc"), "artifact.certified_on_utc", issues)

    for field in REQUIRED_TRUE_FIELDS:
        if artifact.get(field) is not True:
            issues.append(f"artifact.{field}: expected true")
    for field in REQUIRED_FALSE_FIELDS:
        if artifact.get(field) is not False:
            issues.append(f"artifact.{field}: expected false")

    _validate_path_and_checksum(
        artifact,
        path_field="phase11_handoff_protocol_path",
        checksum_field="phase11_handoff_protocol_sha256",
        expected_path=TARGET_HANDOFF_PROTOCOL,
        issues=issues,
    )
    _validate_path_and_checksum(
        artifact,
        path_field="phase11_reproduction_manifest_path",
        checksum_field="phase11_reproduction_manifest_sha256",
        expected_path=REPRODUCTION_MANIFEST,
        issues=issues,
    )


def _looks_like_placeholder(value: str) -> bool:
    stripped = value.strip()
    upper = stripped.upper()
    return any(token in upper for token in PLACEHOLDER_TOKENS)


def _validate_path_and_checksum(
    artifact: dict[str, Any],
    *,
    path_field: str,
    checksum_field: str,
    expected_path: str,
    issues: list[str],
) -> None:
    if artifact.get(path_field) != expected_path:
        issues.append(f"artifact.{path_field}: expected {expected_path!r}")
        return
    path = ROOT / expected_path
    if not path.exists():
        issues.append(f"artifact.{path_field}: expected source path missing: {expected_path}")
        return
    checksum_value = artifact.get(checksum_field)
    if isinstance(checksum_value, str) and _looks_like_placeholder(checksum_value):
        return
    if checksum_value != _sha256_file(path):
        issues.append(f"artifact.{checksum_field}: sha256 mismatch for {expected_path}")


def _validate_utc_timestamp(value: Any, label: str, issues: list[str]) -> None:
    if not isinstance(value, str) or not value.strip():
        return
    if _looks_like_placeholder(value):
        return
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        issues.append(f"{label}: expected ISO-8601 timestamp")
        return
    if parsed.tzinfo is None:
        issues.append(f"{label}: expected timezone-aware UTC timestamp")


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


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", default=str(DEFAULT_ARTIFACT))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
