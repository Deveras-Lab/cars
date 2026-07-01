#!/usr/bin/env python3
"""Build a Phase 11 target-machine reproducibility handoff without unlocking holdout data."""

from __future__ import annotations

import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from reproduce_phase11_outputs import build_command_plan  # noqa: E402
from validate_phase11_container_certification import validate_phase11_container_certification  # noqa: E402
from validate_phase11_environment_snapshot import validate_phase11_environment_snapshot  # noqa: E402
from validate_phase11_final_report import validate_phase11_final_report  # noqa: E402
from validate_phase11_holdout_unlock_gate import validate_phase11_holdout_unlock_gate  # noqa: E402
from validate_phase11_reproducibility_package import validate_phase11_package  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_target_machine_handoff_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE11_TARGET_MACHINE_HANDOFF.md"
PROTOCOL_LABEL = "phase11_target_machine_handoff_v1"
HANDOFF_STATUS = "phase11_target_machine_handoff_ready_holdout_locked"
TARGET_MACHINE_CERTIFICATION_SCHEMA_VERSION = "phase11_target_machine_certification_v1"
TARGET_MACHINE_CERTIFICATION_ARTIFACT = "experiments/runs/phase11_target_machine_certification.json"
TARGET_MACHINE_CERTIFICATION_VALIDATOR = "scripts/validate_phase11_target_machine_certification_artifact.py"
TARGET_MACHINE_CERTIFICATION_TEMPLATE = "docs/templates/phase11_target_machine_certification.template.json"
FUTURE_ARTIFACT_TEMPLATE_BUILDER = "scripts/build_phase11_future_artifact_templates.py"

ARTIFACT_PATHS = {
    "readme": "README.md",
    "phase11_reproduction_runner": "scripts/reproduce_phase11_outputs.py",
    "phase11_reproduction_manifest_validator": "scripts/validate_phase11_reproduction_manifest.py",
    "phase11_package_protocol": "experiments/protocols/phase11_reproducibility_package_v1.json",
    "phase11_package_report": "docs/PHASE11_REPRODUCIBILITY_PACKAGE.md",
    "phase11_final_report_protocol": "experiments/protocols/phase11_final_technical_report_v1.json",
    "phase11_final_report": "docs/PHASE11_FINAL_TECHNICAL_REPORT.md",
    "phase11_environment_protocol": "experiments/protocols/phase11_environment_snapshot_v1.json",
    "phase11_environment_report": "docs/PHASE11_ENVIRONMENT_SNAPSHOT.md",
    "phase11_python_lock": "requirements-phase11-lock.txt",
    "phase11_container_certification": "experiments/runs/phase11_container_build_certification.json",
    "phase11_container_certification_report": "docs/PHASE11_CONTAINER_BUILD_CERTIFICATION.md",
    "phase11_container_dockerfile": "containers/phase11-reproducibility/Dockerfile",
    "phase11_container_readme": "containers/phase11-reproducibility/README.md",
    "phase11_holdout_gate_protocol": "experiments/protocols/phase11_holdout_unlock_gate_v1.json",
    "phase11_holdout_gate_report": "docs/PHASE11_HOLDOUT_UNLOCK_GATE.md",
    "target_handoff_builder": "scripts/build_phase11_target_machine_handoff.py",
    "target_handoff_validator": "scripts/validate_phase11_target_machine_handoff.py",
    "target_machine_certification_artifact_validator": TARGET_MACHINE_CERTIFICATION_VALIDATOR,
}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    model = build_target_handoff_model(generated_on=args.generated_on)
    report = render_target_handoff_report(model)
    model["report_sha256"] = _sha256_text(report)
    model["phase11_target_handoff_sha256_without_self"] = _sha256_json_payload(model)
    if args.json:
        print(json.dumps(model, indent=2, sort_keys=True))
    if args.dry_run:
        return 0
    write_outputs(model, report, protocol_path=Path(args.protocol), report_path=Path(args.report))
    print(f"wrote {_display(Path(args.protocol))}")
    print(f"wrote {_display(Path(args.report))}")
    return 0


def build_target_handoff_model(*, generated_on: str | None = None) -> dict[str, Any]:
    prerequisites = _prerequisite_results()
    failed = [name for name, record in prerequisites.items() if record["passed"] is not True]
    command_plan = build_command_plan(generated_on=generated_on or "2026-06-30", include_hygiene=True)
    target_commands = _target_machine_commands(generated_on=generated_on or "2026-06-30")
    model: dict[str, Any] = {
        "schema_version": "phase11_target_machine_handoff_v1",
        "protocol_label": PROTOCOL_LABEL,
        "date": generated_on or date.today().isoformat(),
        "status": "executed",
        "phase": 11,
        "purpose": (
            "Provide a target-machine reproducibility handoff for Phase 11 non-holdout closeout artifacts "
            "while keeping final-holdout execution locked and unauthorized."
        ),
        "validation_track": {
            "primary_track": "phase11_target_machine_reproducibility_handoff",
            "instance_class": "phase11_non_holdout_closeout_environment_and_command_bundle",
            "euclidean_status": "historical euclidean remains SD-12 Path C; synthetic euclidean is variant evidence only",
        },
        "work_units_kind": "research_hypothesis_rows",
        "evidence_label": "validated_compatibility",
        "phase11_target_handoff_status": HANDOFF_STATUS,
        "claim_scope": "target-machine handoff and current-host evidence only; no external-machine certification claim",
        "current_host_prerequisites": prerequisites,
        "current_host_prerequisites_passed": not failed,
        "failed_current_host_prerequisites": failed,
        "target_machine_execution": {
            "external_target_machine_rerun_performed": False,
            "external_target_machine_certified": False,
            "target_machine_certificate_path": TARGET_MACHINE_CERTIFICATION_ARTIFACT,
            "reason": "This artifact is a handoff bundle, not evidence that a separate target machine has executed it.",
        },
        "target_machine_certificate_contract": _target_machine_certificate_contract(),
        "reproduction_runner_plan": {
            "command_count": len(command_plan),
            "labels": [command["label"] for command in command_plan],
        },
        "target_machine_commands": target_commands,
        "final_holdout_policy": {
            "locked": True,
            "execution_allowed": False,
            "performance_inspection_allowed": False,
            "unlock_allowed_by_this_handoff": False,
            "status": "locked_unexecuted_uninspected",
        },
        "completion_claim": {
            "overall_goal_complete": False,
            "reason": (
                "This artifact validates the target-machine handoff only. It does not prove an external target "
                "machine has rerun the package, and it does not authorize final-holdout execution."
            ),
        },
        "anti_claims": [
            "This handoff does not certify an external target machine.",
            "This handoff does not execute or inspect the final holdout.",
            "This handoff does not authorize final-holdout execution.",
            "This handoff does not prove the host-specific Python lock installs on every machine.",
            "This handoff does not verify historical GLPK 4.55 source tarball provenance.",
        ],
        "artifact_checksums": _artifact_checksums(ARTIFACT_PATHS),
        "recommended_commands": [
            "python scripts/build_phase11_target_machine_handoff.py --generated-on 2026-06-30",
            "python scripts/validate_phase11_target_machine_handoff.py --json",
            "python scripts/reproduce_phase11_outputs.py --generated-on 2026-06-30",
            "python scripts/validate_phase11_reproduction_manifest.py --json",
            "python scripts/validate_reproducibility_hygiene.py --include-csv --json",
        ],
        "outputs_after_execution": {
            "protocol": _display(DEFAULT_PROTOCOL),
            "report": _display(DEFAULT_REPORT),
        },
    }
    return model


def render_target_handoff_report(model: dict[str, Any]) -> str:
    lines = [
        "# Phase 11 Target-Machine Handoff",
        "",
        f"Generated: {model['date']}",
        "",
        "## Scope and Anti-Claims",
        "",
        "This report is a target-machine reproducibility handoff for the Phase 11 non-holdout closeout. "
        "It is not an external-machine certification, and the final holdout remains locked.",
        "",
    ]
    lines.extend(f"- {claim}" for claim in model["anti_claims"])
    lines.extend(
        [
            "",
            "## Current-Host Prerequisites",
            "",
            f"- Current-host prerequisites passed: `{str(model['current_host_prerequisites_passed']).lower()}`.",
            "",
            "| prerequisite | passed | status | evidence |",
            "|---|---:|---|---|",
        ]
    )
    for name, record in model["current_host_prerequisites"].items():
        evidence = "<br>".join(f"`{item}`" for item in record["evidence"])
        lines.append(f"| `{name}` | `{str(record['passed']).lower()}` | `{record['status']}` | {evidence} |")
    lines.extend(
        [
            "",
            "## Target-Machine Execution",
            "",
            "- External target-machine rerun performed: `false`.",
            "- External target-machine certified: `false`.",
            f"- Target-machine certificate path: `{model['target_machine_execution']['target_machine_certificate_path']}`.",
            f"- Reason: {model['target_machine_execution']['reason']}",
            "",
            "## External Certification Contract",
            "",
            f"- Contract schema: `{model['target_machine_certificate_contract']['schema_version']}`.",
            f"- Contract artifact path: `{model['target_machine_certificate_contract']['artifact_path']}`.",
            f"- Safe template path: `{model['target_machine_certificate_contract']['template_path']}`.",
            f"- Safe template builder: `{model['target_machine_certificate_contract']['template_builder']}`.",
            f"- Future artifact validator: `{model['target_machine_certificate_contract']['validator']}`.",
            f"- Future validation command: `{model['target_machine_certificate_contract']['validation_command']}`.",
            "- Template validation expected status: `not_ready` until placeholders are replaced and `template_only` is removed.",
            "- This handoff records the contract only; it does not create or validate an external certificate.",
            "- Required fields: "
            + ", ".join(f"`{field}`" for field in model["target_machine_certificate_contract"]["required_fields"])
            + ".",
            "- Required true fields: "
            + ", ".join(f"`{field}`" for field in model["target_machine_certificate_contract"]["required_true_fields"])
            + ".",
            "- Required false fields: "
            + ", ".join(f"`{field}`" for field in model["target_machine_certificate_contract"]["required_false_fields"])
            + ".",
            "",
            "## Target-Machine Commands",
            "",
        ]
    )
    lines.extend(f"- `{command}`" for command in model["target_machine_commands"])
    lines.extend(
        [
            "",
            "## Reproduction Runner Plan",
            "",
            f"- Runner command count: `{model['reproduction_runner_plan']['command_count']}`.",
            f"- Runner labels: `{', '.join(model['reproduction_runner_plan']['labels'])}`.",
            "",
            "## Holdout Lock",
            "",
            "- Final holdout remains locked.",
            "- Final-holdout execution allowed: `false`.",
            "- Final-holdout performance inspection allowed: `false`.",
            "- This handoff cannot unlock the final holdout.",
            "",
            "## Handoff Status",
            "",
            f"Handoff status: `{model['phase11_target_handoff_status']}`.",
            f"Overall goal complete: `{str(model['completion_claim']['overall_goal_complete']).lower()}`.",
            f"Reason: {model['completion_claim']['reason']}",
            "",
        ]
    )
    return "\n".join(lines)


def write_outputs(model: dict[str, Any], report: str, *, protocol_path: Path, report_path: Path) -> None:
    protocol_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")
    with protocol_path.open("w", encoding="utf-8") as handle:
        json.dump(model, handle, indent=2, sort_keys=True)
        handle.write("\n")


def _prerequisite_results() -> dict[str, dict[str, Any]]:
    return {
        "phase11_reproducibility_package": _gate_record(
            validate_phase11_package(),
            "phase11_gate_status",
            ["docs/PHASE11_REPRODUCIBILITY_PACKAGE.md", "experiments/protocols/phase11_reproducibility_package_v1.json"],
        ),
        "phase11_final_technical_report": _gate_record(
            validate_phase11_final_report(validate_package_prerequisite=False),
            "phase11_final_report_status",
            ["docs/PHASE11_FINAL_TECHNICAL_REPORT.md", "experiments/protocols/phase11_final_technical_report_v1.json"],
        ),
        "phase11_environment_snapshot": _gate_record(
            validate_phase11_environment_snapshot(),
            "phase11_environment_status",
            ["docs/PHASE11_ENVIRONMENT_SNAPSHOT.md", "experiments/protocols/phase11_environment_snapshot_v1.json"],
        ),
        "phase11_container_build_certification": _gate_record(
            validate_phase11_container_certification(),
            "phase11_container_certification_status",
            ["docs/PHASE11_CONTAINER_BUILD_CERTIFICATION.md", "experiments/runs/phase11_container_build_certification.json"],
        ),
        "phase11_holdout_unlock_gate": _gate_record(
            validate_phase11_holdout_unlock_gate(validate_prerequisites=False),
            "phase11_holdout_gate_status",
            ["docs/PHASE11_HOLDOUT_UNLOCK_GATE.md", "experiments/protocols/phase11_holdout_unlock_gate_v1.json"],
        ),
    }


def _gate_record(result: Any, gate_status_key: str, evidence: list[str]) -> dict[str, Any]:
    return {
        "passed": result.issue_count == 0,
        "status": result.summary.get(gate_status_key) or result.summary.get("completion_status") or "unknown",
        "issue_count": result.issue_count,
        "evidence": evidence,
    }


def _target_machine_commands(*, generated_on: str) -> list[str]:
    return [
        f"python scripts/build_phase11_environment_snapshot.py --generated-on {generated_on}",
        (
            "python scripts/build_phase11_container_certification.py "
            f"--generated-on {generated_on} --tag graphopt-phase11-repro:phase11-20260630"
        ),
        f"python scripts/build_phase11_holdout_unlock_gate.py --generated-on {generated_on}",
        f"python scripts/build_phase11_target_machine_handoff.py --generated-on {generated_on}",
        f"python scripts/reproduce_phase11_outputs.py --generated-on {generated_on}",
        "python scripts/validate_phase11_reproduction_manifest.py --json",
        "python scripts/validate_phase11_target_machine_handoff.py --json",
        "python scripts/validate_phase11_closeout_audit.py --json",
        "python scripts/validate_reproducibility_hygiene.py --include-csv --json",
    ]


def _target_machine_certificate_contract() -> dict[str, Any]:
    return {
        "schema_version": TARGET_MACHINE_CERTIFICATION_SCHEMA_VERSION,
        "artifact_path": TARGET_MACHINE_CERTIFICATION_ARTIFACT,
        "template_path": TARGET_MACHINE_CERTIFICATION_TEMPLATE,
        "template_builder": FUTURE_ARTIFACT_TEMPLATE_BUILDER,
        "template_validation_expected_status": "not_ready_until_real_external_certificate_replaces_placeholders",
        "placeholder_values_rejected": True,
        "validator": TARGET_MACHINE_CERTIFICATION_VALIDATOR,
        "validation_command": (
            f"python {TARGET_MACHINE_CERTIFICATION_VALIDATOR} --artifact "
            f"{TARGET_MACHINE_CERTIFICATION_ARTIFACT} --json"
        ),
        "consumed_by_this_handoff": False,
        "required_fields": [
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
            "all_phase11_commands_reran",
            "all_phase11_validators_passed",
            "final_holdout_unlocked",
            "external_target_machine_certified",
            "notes",
        ],
        "required_true_fields": [
            "all_phase11_commands_reran",
            "all_phase11_validators_passed",
            "external_target_machine_certified",
        ],
        "required_false_fields": [
            "final_holdout_unlocked",
        ],
        "minimum_command_count": 15,
        "non_certifying_handoff_behavior": (
            "This handoff remains a current-host package until a separate target machine writes and validates "
            "the certificate artifact."
        ),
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


def _sha256_json_payload(payload: dict[str, Any]) -> str:
    clone = dict(payload)
    clone.pop("phase11_target_handoff_sha256_without_self", None)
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
    parser.add_argument("--generated-on", default=None)
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
