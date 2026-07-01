#!/usr/bin/env python3
"""Validate the Phase 11 reproduction manifest."""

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

from reproduce_phase11_outputs import (  # noqa: E402
    CHECKSUM_ARTIFACTS,
    DEFAULT_MANIFEST,
    FIGURE_OUTPUTS,
    MARKDOWN_TABLE_OUTPUTS,
    REGENERATED_ARTIFACTS,
    build_command_plan,
)


VALIDATED_CERTIFICATION_ARTIFACTS = [
    "docs/PHASE11_CONTAINER_BUILD_CERTIFICATION.md",
    "experiments/runs/phase11_container_build_certification.json",
]
VALIDATED_HOLDOUT_GATE_ARTIFACTS = [
    "docs/PHASE11_HOLDOUT_UNLOCK_GATE.md",
    "experiments/protocols/phase11_holdout_unlock_gate_v1.json",
]
VALIDATED_TARGET_HANDOFF_ARTIFACTS = [
    "docs/PHASE11_TARGET_MACHINE_HANDOFF.md",
    "experiments/protocols/phase11_target_machine_handoff_v1.json",
]
VALIDATED_FUTURE_TEMPLATE_NEGATIVE_CONTROLS = [
    "docs/templates/phase11_final_holdout_unlock_authorization.template.json",
    "docs/templates/phase11_target_machine_certification.template.json",
]
PHASE11_REPRODUCTION_MANIFEST_STATUS = "phase11_reproduction_manifest_validated_holdout_locked"


@dataclass(frozen=True)
class Phase11ReproductionManifestValidation:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_phase11_reproduction_manifest(Path(args.manifest))
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase11 reproduction manifest validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
    return 0 if result.issue_count == 0 else 2


def validate_phase11_reproduction_manifest(
    manifest_path: Path = DEFAULT_MANIFEST,
) -> Phase11ReproductionManifestValidation:
    issues: list[str] = []
    manifest = _read_json(manifest_path, "manifest", issues)
    if manifest is not None:
        _validate_manifest(manifest, manifest_path, issues)

    command_plan = manifest.get("command_plan", []) if isinstance(manifest, dict) else []
    command_results = manifest.get("command_results", []) if isinstance(manifest, dict) else []
    artifact_checksums = manifest.get("artifact_checksums", {}) if isinstance(manifest, dict) else {}
    summary = {
        "completion_status": "phase11_reproduction_manifest_validated" if not issues else "not_ready",
        "phase11_reproduction_manifest_status": PHASE11_REPRODUCTION_MANIFEST_STATUS if not issues else "blocked",
        "final_holdout_unlocked": False,
        "manifest": _display(manifest_path),
        "command_plan_count": len(command_plan) if isinstance(command_plan, list) else 0,
        "command_result_count": len(command_results) if isinstance(command_results, list) else 0,
        "artifact_checksum_count": len(artifact_checksums) if isinstance(artifact_checksums, dict) else 0,
        "anti_claims": [
            "This validates the reproduction manifest only.",
            "The final holdout remains locked.",
            "This is not final-holdout execution approval.",
        ],
    }
    return Phase11ReproductionManifestValidation(len(issues), issues, summary)


def _validate_manifest(manifest: dict[str, Any], manifest_path: Path, issues: list[str]) -> None:
    expected = {
        "schema_version": "phase11_reproduction_manifest_v1",
        "phase": 11,
        "status": "ok",
        "manifest": _display(manifest_path),
    }
    for key, value in expected.items():
        if manifest.get(key) != value:
            issues.append(f"manifest.{key}: expected {value!r}, got {manifest.get(key)!r}")

    generated_on = manifest.get("generated_on")
    if not isinstance(generated_on, str) or not generated_on:
        issues.append("manifest.generated_on: expected non-empty string")
        generated_on = "1970-01-01"

    _validate_holdout_policy(manifest.get("final_holdout_policy", {}), issues)
    _validate_command_plan_and_results(manifest, generated_on, issues)
    _validate_declared_artifacts(manifest, issues)
    _validate_artifact_checksums(manifest.get("artifact_checksums", {}), issues)
    _validate_anti_claims(manifest.get("anti_claims", []), issues)


def _validate_holdout_policy(policy: Any, issues: list[str]) -> None:
    if not isinstance(policy, dict):
        issues.append("manifest.final_holdout_policy: expected object")
        return
    if policy.get("locked") is not True:
        issues.append("manifest.final_holdout_policy.locked: expected true")
    if policy.get("status") != "locked_unexecuted_uninspected":
        issues.append("manifest.final_holdout_policy.status: expected 'locked_unexecuted_uninspected'")
    for key in ("execution_allowed", "performance_inspection_allowed", "unlock_allowed_by_this_runner"):
        if policy.get(key) is not False:
            issues.append(f"manifest.final_holdout_policy.{key}: expected false")


def _validate_command_plan_and_results(
    manifest: dict[str, Any],
    generated_on: str,
    issues: list[str],
) -> None:
    plan = manifest.get("command_plan", [])
    if not isinstance(plan, list):
        issues.append("manifest.command_plan: expected list")
        plan = []

    include_hygiene = any(isinstance(command, dict) and command.get("label") == "validate_hygiene" for command in plan)
    expected_commands = build_command_plan(generated_on=generated_on, include_hygiene=include_hygiene)
    expected_plan = [
        {
            "label": command["label"],
            "display": command["display"],
            "expected_return_code": command["expected_return_code"],
        }
        for command in expected_commands
    ]
    if plan != expected_plan:
        issues.append("manifest.command_plan: does not match reproduce_phase11_outputs.build_command_plan")

    results = manifest.get("command_results", [])
    if not isinstance(results, list):
        issues.append("manifest.command_results: expected list")
        return
    if len(results) != len(expected_commands):
        issues.append(f"manifest.command_results: expected {len(expected_commands)} result(s), got {len(results)}")
    for index, expected in enumerate(expected_commands[: len(results)]):
        result = results[index]
        if not isinstance(result, dict):
            issues.append(f"manifest.command_results[{index}]: expected object")
            continue
        for key in ("label", "display", "expected_return_code"):
            if result.get(key) != expected[key]:
                issues.append(
                    f"manifest.command_results[{index}].{key}: expected {expected[key]!r}, got {result.get(key)!r}"
                )
        if result.get("return_code") != expected["expected_return_code"]:
            issues.append(
                f"manifest.command_results[{index}].return_code: expected {expected['expected_return_code']}, "
                f"got {result.get('return_code')!r}"
            )
        if result.get("return_code_matched") is not True:
            issues.append(f"manifest.command_results[{index}].return_code_matched: expected true")


def _validate_declared_artifacts(manifest: dict[str, Any], issues: list[str]) -> None:
    expected_lists = {
        "regenerated_artifacts": REGENERATED_ARTIFACTS,
        "validated_certification_artifacts": VALIDATED_CERTIFICATION_ARTIFACTS,
        "validated_holdout_gate_artifacts": VALIDATED_HOLDOUT_GATE_ARTIFACTS,
        "validated_target_handoff_artifacts": VALIDATED_TARGET_HANDOFF_ARTIFACTS,
        "validated_future_template_negative_controls": VALIDATED_FUTURE_TEMPLATE_NEGATIVE_CONTROLS,
        "markdown_table_outputs": MARKDOWN_TABLE_OUTPUTS,
        "figure_outputs": FIGURE_OUTPUTS,
    }
    for key, expected in expected_lists.items():
        value = manifest.get(key)
        if value != expected:
            issues.append(f"manifest.{key}: does not match declared Phase 11 artifact list")
            continue
        for relative in value:
            path = ROOT / relative
            if not path.exists():
                issues.append(f"manifest.{key}: missing artifact {_display(path)}")
    if FIGURE_OUTPUTS == [] and "No Phase 11 figure artifacts are declared" not in str(manifest.get("figure_output_note", "")):
        issues.append("manifest.figure_output_note: missing no-figure declaration")


def _validate_artifact_checksums(checksums: Any, issues: list[str]) -> None:
    if not isinstance(checksums, dict):
        issues.append("manifest.artifact_checksums: expected object")
        return
    expected_names = set(CHECKSUM_ARTIFACTS)
    actual_names = set(checksums)
    missing = expected_names - actual_names
    unexpected = actual_names - expected_names
    if missing:
        issues.append(f"manifest.artifact_checksums: missing {', '.join(sorted(missing))}")
    if unexpected:
        issues.append(f"manifest.artifact_checksums: unexpected {', '.join(sorted(unexpected))}")
    for name in sorted(expected_names & actual_names):
        record = checksums[name]
        if not isinstance(record, dict):
            issues.append(f"manifest.artifact_checksums.{name}: expected object")
            continue
        expected_relative = CHECKSUM_ARTIFACTS[name]
        if record.get("path") != expected_relative:
            issues.append(
                f"manifest.artifact_checksums.{name}.path: expected {expected_relative!r}, got {record.get('path')!r}"
            )
        path = ROOT / expected_relative
        if record.get("exists") is not True:
            issues.append(f"manifest.artifact_checksums.{name}.exists: expected true")
            continue
        if not path.exists():
            issues.append(f"manifest.artifact_checksums.{name}: missing path {_display(path)}")
            continue
        if record.get("sha256") != _sha256_file(path):
            issues.append(f"manifest.artifact_checksums.{name}: sha256 mismatch")


def _validate_anti_claims(anti_claims: Any, issues: list[str]) -> None:
    if not isinstance(anti_claims, list):
        issues.append("manifest.anti_claims: expected list")
        return
    lowered = " ".join(str(value).lower() for value in anti_claims)
    for token in ("does not execute", "final holdout", "does not authorize", "performance claim"):
        if token not in lowered:
            issues.append(f"manifest.anti_claims: missing {token!r}")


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
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
