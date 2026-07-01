#!/usr/bin/env python3
"""Rebuild and validate the Phase 11 non-holdout report artifacts."""

from __future__ import annotations

import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "experiments" / "runs" / "phase11_reproduction_manifest.json"

REGENERATED_ARTIFACTS = [
    "docs/PHASE11_REPRODUCIBILITY_PACKAGE.md",
    "experiments/protocols/phase11_reproducibility_package_v1.json",
    "docs/PHASE11_FINAL_TECHNICAL_REPORT.md",
    "experiments/protocols/phase11_final_technical_report_v1.json",
    "docs/PHASE11_ENVIRONMENT_SNAPSHOT.md",
    "experiments/protocols/phase11_environment_snapshot_v1.json",
    "requirements-phase11-lock.txt",
    "docs/PHASE11_HOLDOUT_UNLOCK_GATE.md",
    "experiments/protocols/phase11_holdout_unlock_gate_v1.json",
    "docs/PHASE11_TARGET_MACHINE_HANDOFF.md",
    "experiments/protocols/phase11_target_machine_handoff_v1.json",
    "docs/templates/phase11_final_holdout_unlock_authorization.template.json",
    "docs/templates/phase11_target_machine_certification.template.json",
    "docs/PHASE11_CLOSEOUT_AUDIT.md",
    "experiments/protocols/phase11_closeout_audit_v1.json",
]

MARKDOWN_TABLE_OUTPUTS = [
    "docs/PHASE11_REPRODUCIBILITY_PACKAGE.md",
    "docs/PHASE11_FINAL_TECHNICAL_REPORT.md",
    "docs/PHASE11_ENVIRONMENT_SNAPSHOT.md",
    "docs/PHASE11_HOLDOUT_UNLOCK_GATE.md",
    "docs/PHASE11_TARGET_MACHINE_HANDOFF.md",
    "docs/PHASE11_CLOSEOUT_AUDIT.md",
]

FIGURE_OUTPUTS: list[str] = []

CHECKSUM_ARTIFACTS = {
    "phase11_reproduction_runner": "scripts/reproduce_phase11_outputs.py",
    "phase11_reproduction_manifest_validator": "scripts/validate_phase11_reproduction_manifest.py",
    "phase11_future_artifact_template_builder": "scripts/build_phase11_future_artifact_templates.py",
    "phase11_package_report": "docs/PHASE11_REPRODUCIBILITY_PACKAGE.md",
    "phase11_package_protocol": "experiments/protocols/phase11_reproducibility_package_v1.json",
    "phase11_final_report": "docs/PHASE11_FINAL_TECHNICAL_REPORT.md",
    "phase11_final_report_protocol": "experiments/protocols/phase11_final_technical_report_v1.json",
    "phase11_environment_report": "docs/PHASE11_ENVIRONMENT_SNAPSHOT.md",
    "phase11_environment_protocol": "experiments/protocols/phase11_environment_snapshot_v1.json",
    "phase11_python_lock": "requirements-phase11-lock.txt",
    "phase11_container_certification_report": "docs/PHASE11_CONTAINER_BUILD_CERTIFICATION.md",
    "phase11_container_certification": "experiments/runs/phase11_container_build_certification.json",
    "phase11_holdout_gate_report": "docs/PHASE11_HOLDOUT_UNLOCK_GATE.md",
    "phase11_holdout_gate_protocol": "experiments/protocols/phase11_holdout_unlock_gate_v1.json",
    "phase11_holdout_authorization_artifact_validator": "scripts/validate_phase11_holdout_authorization_artifact.py",
    "phase11_holdout_authorization_template": "docs/templates/phase11_final_holdout_unlock_authorization.template.json",
    "phase11_target_handoff_report": "docs/PHASE11_TARGET_MACHINE_HANDOFF.md",
    "phase11_target_handoff_protocol": "experiments/protocols/phase11_target_machine_handoff_v1.json",
    "phase11_target_machine_certification_artifact_validator": "scripts/validate_phase11_target_machine_certification_artifact.py",
    "phase11_target_machine_certification_template": "docs/templates/phase11_target_machine_certification.template.json",
    "phase11_closeout_report": "docs/PHASE11_CLOSEOUT_AUDIT.md",
    "phase11_closeout_protocol": "experiments/protocols/phase11_closeout_audit_v1.json",
    "readme": "README.md",
}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    generated_on = args.generated_on or date.today().isoformat()
    manifest_path = Path(args.manifest)
    command_plan = build_command_plan(generated_on=generated_on, include_hygiene=not args.skip_hygiene)

    if args.dry_run:
        manifest = build_manifest_payload(
            generated_on=generated_on,
            manifest_path=manifest_path,
            command_plan=command_plan,
            command_results=[],
            status="dry_run",
        )
        if args.json:
            print(json.dumps(manifest, indent=2, sort_keys=True))
        else:
            for command in command_plan:
                print(command["display"])
        return 0

    results = run_command_plan(command_plan, echo=not args.json)
    status = (
        "ok"
        if len(results) == len(command_plan)
        and all(result["return_code"] == result["expected_return_code"] for result in results)
        else "failed"
    )
    manifest = build_manifest_payload(
        generated_on=generated_on,
        manifest_path=manifest_path,
        command_plan=command_plan,
        command_results=results,
        status=status,
    )
    write_manifest(manifest, manifest_path)
    if args.json:
        print(json.dumps(manifest, indent=2, sort_keys=True))
    else:
        print(f"wrote {_display(manifest_path)}")
        print(f"phase11 reproduction status: {status}")
    return 0 if status == "ok" else 2


def build_command_plan(*, generated_on: str, include_hygiene: bool = True) -> list[dict[str, Any]]:
    commands = [
        _python_command(
            "build_reproducibility_package",
            "scripts/build_phase11_reproducibility_package.py",
            "--generated-on",
            generated_on,
        ),
        _python_command("build_final_report", "scripts/build_phase11_final_report.py", "--generated-on", generated_on),
        _python_command(
            "build_environment_snapshot",
            "scripts/build_phase11_environment_snapshot.py",
            "--generated-on",
            generated_on,
        ),
        _python_command("prevalidate_container_certification", "scripts/validate_phase11_container_certification.py", "--json"),
        _python_command(
            "build_holdout_unlock_gate",
            "scripts/build_phase11_holdout_unlock_gate.py",
            "--generated-on",
            generated_on,
        ),
        _python_command(
            "build_target_machine_handoff",
            "scripts/build_phase11_target_machine_handoff.py",
            "--generated-on",
            generated_on,
        ),
        _python_command("build_future_artifact_templates", "scripts/build_phase11_future_artifact_templates.py"),
        _python_command(
            "validate_holdout_authorization_template_negative_control",
            "scripts/validate_phase11_holdout_authorization_artifact.py",
            "--artifact",
            "docs/templates/phase11_final_holdout_unlock_authorization.template.json",
            "--json",
            expected_return_code=2,
        ),
        _python_command(
            "validate_target_machine_certification_template_negative_control",
            "scripts/validate_phase11_target_machine_certification_artifact.py",
            "--artifact",
            "docs/templates/phase11_target_machine_certification.template.json",
            "--json",
            expected_return_code=2,
        ),
        _python_command("build_closeout_audit", "scripts/build_phase11_closeout_audit.py", "--generated-on", generated_on),
        _python_command("validate_reproducibility_package", "scripts/validate_phase11_reproducibility_package.py", "--json"),
        _python_command("validate_final_report", "scripts/validate_phase11_final_report.py", "--json"),
        _python_command("validate_environment_snapshot", "scripts/validate_phase11_environment_snapshot.py", "--json"),
        _python_command("validate_container_certification", "scripts/validate_phase11_container_certification.py", "--json"),
        _python_command("validate_holdout_unlock_gate", "scripts/validate_phase11_holdout_unlock_gate.py", "--json"),
        _python_command("validate_target_machine_handoff", "scripts/validate_phase11_target_machine_handoff.py", "--json"),
        _python_command("validate_closeout_audit", "scripts/validate_phase11_closeout_audit.py", "--json"),
    ]
    if include_hygiene:
        commands.append(
            _python_command(
                "validate_hygiene",
                "scripts/validate_reproducibility_hygiene.py",
                "--include-csv",
                "--json",
            )
        )
    return commands


def run_command_plan(command_plan: list[dict[str, Any]], *, echo: bool = False) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for command in command_plan:
        if echo:
            print(f"running {command['display']}")
        completed = subprocess.run(
            command["argv"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        result = {
            "label": command["label"],
            "display": command["display"],
            "expected_return_code": command["expected_return_code"],
            "return_code": completed.returncode,
            "return_code_matched": completed.returncode == command["expected_return_code"],
            "stdout_tail": _tail(completed.stdout),
            "stderr_tail": _tail(completed.stderr),
        }
        results.append(result)
        if echo:
            print(f"completed {command['label']} return_code={completed.returncode}")
        if completed.returncode != command["expected_return_code"]:
            break
    return results


def build_manifest_payload(
    *,
    generated_on: str,
    manifest_path: Path = DEFAULT_MANIFEST,
    command_plan: list[dict[str, Any]],
    command_results: list[dict[str, Any]],
    status: str,
) -> dict[str, Any]:
    return {
        "schema_version": "phase11_reproduction_manifest_v1",
        "generated_on": generated_on,
        "phase": 11,
        "status": status,
        "purpose": "Rebuild and validate Phase 11 non-holdout report artifacts from existing result artifacts.",
        "manifest": _display(manifest_path),
        "final_holdout_policy": {
            "locked": True,
            "execution_allowed": False,
            "performance_inspection_allowed": False,
            "unlock_allowed_by_this_runner": False,
            "status": "locked_unexecuted_uninspected",
        },
        "command_plan": [
            {
                "label": command["label"],
                "display": command["display"],
                "expected_return_code": command["expected_return_code"],
            }
            for command in command_plan
        ],
        "command_results": command_results,
        "regenerated_artifacts": list(REGENERATED_ARTIFACTS),
        "validated_certification_artifacts": [
            "docs/PHASE11_CONTAINER_BUILD_CERTIFICATION.md",
            "experiments/runs/phase11_container_build_certification.json",
        ],
        "validated_holdout_gate_artifacts": [
            "docs/PHASE11_HOLDOUT_UNLOCK_GATE.md",
            "experiments/protocols/phase11_holdout_unlock_gate_v1.json",
        ],
        "validated_target_handoff_artifacts": [
            "docs/PHASE11_TARGET_MACHINE_HANDOFF.md",
            "experiments/protocols/phase11_target_machine_handoff_v1.json",
        ],
        "validated_future_template_negative_controls": [
            "docs/templates/phase11_final_holdout_unlock_authorization.template.json",
            "docs/templates/phase11_target_machine_certification.template.json",
        ],
        "markdown_table_outputs": list(MARKDOWN_TABLE_OUTPUTS),
        "figure_outputs": list(FIGURE_OUTPUTS),
        "figure_output_note": "No Phase 11 figure artifacts are declared; current Phase 11 tables are regenerated in Markdown.",
        "artifact_checksums": _artifact_checksums(CHECKSUM_ARTIFACTS),
        "anti_claims": [
            "This runner does not execute or inspect the final holdout.",
            "This runner does not authorize final-holdout execution.",
            "This runner does not create a final-holdout performance claim.",
        ],
    }


def write_manifest(manifest: dict[str, Any], manifest_path: Path) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with manifest_path.open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, sort_keys=True)
        handle.write("\n")


def _python_command(label: str, *args: str, expected_return_code: int = 0) -> dict[str, Any]:
    return {
        "label": label,
        "argv": [sys.executable, *args],
        "display": "python " + " ".join(args),
        "expected_return_code": expected_return_code,
    }


def _artifact_checksums(paths: dict[str, str]) -> dict[str, dict[str, Any]]:
    checksums: dict[str, dict[str, Any]] = {}
    for name, relative in paths.items():
        path = ROOT / relative
        checksums[name] = {
            "path": relative,
            "exists": path.exists(),
            "sha256": _sha256_file(path) if path.exists() else None,
        }
    return checksums


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _tail(text: str, *, limit: int = 4000) -> str:
    if len(text) <= limit:
        return text
    return text[-limit:]


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generated-on", default=None)
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    parser.add_argument("--skip-hygiene", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
