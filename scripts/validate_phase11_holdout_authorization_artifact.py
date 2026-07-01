#!/usr/bin/env python3
"""Validate a future Phase 11 final-holdout authorization artifact.

This validator checks the evidence artifact shape only. It does not unlock the
final holdout, execute holdout instances, or write an unlock decision.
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

from build_phase11_holdout_unlock_gate import (  # noqa: E402
    AUTHORIZATION_ARTIFACT,
    AUTHORIZATION_SCHEMA_VERSION,
)


DEFAULT_ARTIFACT = ROOT / AUTHORIZATION_ARTIFACT
HOLDOUT_MANIFEST = "experiments/configs/phase8_instance_split_manifest_v1.json"
HOLDOUT_GATE_PROTOCOL = "experiments/protocols/phase11_holdout_unlock_gate_v1.json"
REQUIRED_SCOPE = "phase11_final_holdout_evaluation_only"

REQUIRED_STRING_FIELDS = (
    "schema_version",
    "authorization_id",
    "authorized_by",
    "authorized_on_utc",
    "scope",
    "purpose",
    "holdout_manifest_path",
    "holdout_manifest_sha256",
    "phase11_gate_protocol_path",
    "phase11_gate_protocol_sha256",
)
REQUIRED_TRUE_FIELDS = (
    "authorize_final_holdout_execution",
    "authorize_performance_inspection_after_execution",
    "code_config_metric_seed_split_freeze_attested",
    "technical_prerequisites_attested",
    "non_tuning_acknowledgement",
    "one_time_use",
)
REQUIRED_FALSE_FIELDS = (
    "changes_allowed_after_authorization",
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
class Phase11HoldoutAuthorizationArtifactValidation:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_phase11_holdout_authorization_artifact(Path(args.artifact))
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase11 holdout authorization artifact validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
    return 0 if result.issue_count == 0 else 2


def validate_phase11_holdout_authorization_artifact(
    artifact_path: Path = DEFAULT_ARTIFACT,
) -> Phase11HoldoutAuthorizationArtifactValidation:
    issues: list[str] = []
    is_draft_artifact = _looks_like_draft_path(artifact_path)
    if is_draft_artifact:
        issues.append(
            "authorization artifact path: draft artifacts are not valid final-holdout authorization artifacts"
        )
    artifact = _read_json(artifact_path, "authorization artifact", issues)
    if artifact is not None:
        _validate_artifact(artifact, issues, validate_checksums=not is_draft_artifact)

    summary = {
        "completion_status": "phase11_holdout_authorization_artifact_validated" if not issues else "not_ready",
        "authorization_artifact_valid": not issues,
        "artifact": _display(artifact_path),
        "final_holdout_unlocked": False,
        "unlock_decision_written": False,
        "anti_claims": [
            "This validates a future authorization artifact only.",
            "This command does not unlock or execute the final holdout.",
            "A separate approved unlock workflow is still required before holdout execution.",
        ],
    }
    return Phase11HoldoutAuthorizationArtifactValidation(len(issues), issues, summary)


def _validate_artifact(
    artifact: dict[str, Any],
    issues: list[str],
    *,
    validate_checksums: bool = True,
) -> None:
    if artifact.get("template_only") is True:
        issues.append("artifact.template_only: templates are not valid authorization artifacts")
    for field in REQUIRED_STRING_FIELDS:
        value = artifact.get(field)
        if not isinstance(value, str) or not value.strip():
            issues.append(f"artifact.{field}: expected non-empty string")
        elif _looks_like_placeholder(value):
            issues.append(f"artifact.{field}: replace placeholder value before validation")

    if artifact.get("schema_version") != AUTHORIZATION_SCHEMA_VERSION:
        issues.append(f"artifact.schema_version: expected {AUTHORIZATION_SCHEMA_VERSION!r}")
    if artifact.get("scope") != REQUIRED_SCOPE:
        issues.append(f"artifact.scope: expected {REQUIRED_SCOPE!r}")
    _validate_utc_timestamp(artifact.get("authorized_on_utc"), "artifact.authorized_on_utc", issues)

    for field in REQUIRED_TRUE_FIELDS:
        if artifact.get(field) is not True:
            issues.append(f"artifact.{field}: expected true")
    for field in REQUIRED_FALSE_FIELDS:
        if artifact.get(field) is not False:
            issues.append(f"artifact.{field}: expected false")

    if validate_checksums:
        _validate_path_and_checksum(
            artifact,
            path_field="holdout_manifest_path",
            checksum_field="holdout_manifest_sha256",
            expected_path=HOLDOUT_MANIFEST,
            issues=issues,
        )
        _validate_path_and_checksum(
            artifact,
            path_field="phase11_gate_protocol_path",
            checksum_field="phase11_gate_protocol_sha256",
            expected_path=HOLDOUT_GATE_PROTOCOL,
            issues=issues,
        )


def _looks_like_placeholder(value: str) -> bool:
    stripped = value.strip()
    upper = stripped.upper()
    return any(token in upper for token in PLACEHOLDER_TOKENS)


def _looks_like_draft_path(path: Path) -> bool:
    return ".draft" in path.name.lower()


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
