#!/usr/bin/env python3
"""Build a Phase 11 final-holdout unlock gate without unlocking the holdout."""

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

from validate_phase8_nonholdout_freeze import validate_freeze as validate_phase8_freeze  # noqa: E402
from validate_phase9_nonholdout_freeze import validate_freeze as validate_phase9_freeze  # noqa: E402
from validate_phase11_container_certification import validate_phase11_container_certification  # noqa: E402
from validate_phase11_environment_snapshot import validate_phase11_environment_snapshot  # noqa: E402
from validate_phase11_final_report import validate_phase11_final_report  # noqa: E402
from validate_phase11_reproducibility_package import validate_phase11_package  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_holdout_unlock_gate_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE11_HOLDOUT_UNLOCK_GATE.md"
PROTOCOL_LABEL = "phase11_holdout_unlock_gate_v1"
HOLDOUT_GATE_STATUS = "phase11_holdout_locked_no_unlock_authorization"

AUTHORIZATION_ARTIFACT = "experiments/configs/phase11_final_holdout_unlock_authorization.json"
AUTHORIZATION_DRAFT_ARTIFACT = "experiments/configs/phase11_final_holdout_unlock_authorization.DRAFT.json"
AUTHORIZATION_SCHEMA_VERSION = "phase11_final_holdout_unlock_authorization_v1"
AUTHORIZATION_VALIDATOR = "scripts/validate_phase11_holdout_authorization_artifact.py"
AUTHORIZATION_TEMPLATE = "docs/templates/phase11_final_holdout_unlock_authorization.template.json"
FUTURE_ARTIFACT_TEMPLATE_BUILDER = "scripts/build_phase11_future_artifact_templates.py"

SOURCE_PATHS = {
    "readme": "README.md",
    "phase8_instance_split_manifest": "experiments/configs/phase8_instance_split_manifest_v1.json",
    "phase8_config_manifest": "experiments/configs/phase8_config_manifest_v1.json",
    "phase8_nonholdout_freeze": "experiments/configs/phase8_nonholdout_freeze_v1.json",
    "phase9_nonholdout_freeze": "experiments/configs/phase9_nonholdout_freeze_v1.json",
    "phase11_package_protocol": "experiments/protocols/phase11_reproducibility_package_v1.json",
    "phase11_package_report": "docs/PHASE11_REPRODUCIBILITY_PACKAGE.md",
    "phase11_final_report_protocol": "experiments/protocols/phase11_final_technical_report_v1.json",
    "phase11_final_report": "docs/PHASE11_FINAL_TECHNICAL_REPORT.md",
    "phase11_environment_protocol": "experiments/protocols/phase11_environment_snapshot_v1.json",
    "phase11_environment_report": "docs/PHASE11_ENVIRONMENT_SNAPSHOT.md",
    "phase11_container_certification": "experiments/runs/phase11_container_build_certification.json",
    "phase11_container_certification_report": "docs/PHASE11_CONTAINER_BUILD_CERTIFICATION.md",
    "phase11_reproduction_runner": "scripts/reproduce_phase11_outputs.py",
    "holdout_gate_builder": "scripts/build_phase11_holdout_unlock_gate.py",
    "holdout_gate_validator": "scripts/validate_phase11_holdout_unlock_gate.py",
    "holdout_authorization_artifact_validator": AUTHORIZATION_VALIDATOR,
}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    model = build_holdout_gate_model(generated_on=args.generated_on)
    report = render_holdout_gate_report(model)
    model["report_sha256"] = _sha256_text(report)
    model["phase11_holdout_gate_sha256_without_self"] = _sha256_json_payload(model)
    if args.json:
        print(json.dumps(model, indent=2, sort_keys=True))
    if args.dry_run:
        return 0
    write_outputs(model, report, protocol_path=Path(args.protocol), report_path=Path(args.report))
    print(f"wrote {_display(Path(args.protocol))}")
    print(f"wrote {_display(Path(args.report))}")
    return 0


def build_holdout_gate_model(*, generated_on: str | None = None) -> dict[str, Any]:
    split_lock = _split_lock_summary(ROOT / SOURCE_PATHS["phase8_instance_split_manifest"])
    technical = _technical_prerequisites(split_lock)
    failed_technical = [name for name, record in technical.items() if record["passed"] is not True]
    authorization = _authorization_prerequisite()
    technical_passed = not failed_technical

    model: dict[str, Any] = {
        "schema_version": "phase11_holdout_unlock_gate_v1",
        "protocol_label": PROTOCOL_LABEL,
        "date": generated_on or date.today().isoformat(),
        "status": "executed",
        "phase": 11,
        "purpose": (
            "Record the final-holdout unlock gate state after Phase 11 packaging and environment certification "
            "without executing, inspecting, or authorizing the locked final holdout."
        ),
        "validation_track": {
            "primary_track": "phase11_final_holdout_unlock_gate",
            "instance_class": "locked_final_holdout_manifest_and_phase11_prerequisites",
            "euclidean_status": "not applicable; no benchmark instance execution occurs in this gate",
        },
        "work_units_kind": "research_hypothesis_rows",
        "evidence_label": "validated_compatibility",
        "phase11_holdout_gate_status": HOLDOUT_GATE_STATUS,
        "claim_scope": "unlock decision ledger only; no final-holdout execution, inspection, or performance claim",
        "technical_prerequisites": technical,
        "technical_prerequisites_passed": technical_passed,
        "failed_technical_prerequisites": failed_technical,
        "authorization_prerequisite": authorization,
        "future_authorization_contract": _future_authorization_contract(),
        "unlock_decision": {
            "authorized": False,
            "decision": "deny_unlock",
            "reason": (
                "No explicit final-holdout unlock authorization artifact is present. This gate therefore records "
                "the holdout as locked even when technical prerequisites validate."
            ),
        },
        "final_holdout_policy": {
            "locked": True,
            "unlock_authorized": False,
            "execution_allowed": False,
            "performance_inspection_allowed": False,
            "unlock_allowed_by_this_gate": False,
            "status": "locked_unexecuted_uninspected",
        },
        "split_lock_summary": split_lock,
        "completion_claim": {
            "overall_goal_complete": False,
            "reason": (
                "This artifact validates a non-unlocking holdout gate. It does not prove the full project goal "
                "complete because final-holdout execution remains unauthorized."
            ),
        },
        "anti_claims": [
            "This gate does not execute the final holdout.",
            "This gate does not inspect final-holdout performance.",
            "This gate does not authorize final-holdout execution.",
            "This gate does not make a final-holdout performance claim.",
            "This gate does not override the Phase 8 and Phase 9 non-holdout freezes.",
        ],
        "artifact_checksums": _artifact_checksums(SOURCE_PATHS),
        "recommended_commands": [
            "python scripts/build_phase11_holdout_unlock_gate.py --generated-on 2026-06-30",
            "python scripts/validate_phase11_holdout_unlock_gate.py --json",
            "python scripts/build_phase11_closeout_audit.py --generated-on 2026-06-30",
            "python scripts/validate_phase11_closeout_audit.py --json",
            "python scripts/validate_reproducibility_hygiene.py --include-csv --json",
        ],
        "outputs_after_execution": {
            "protocol": _display(DEFAULT_PROTOCOL),
            "report": _display(DEFAULT_REPORT),
        },
    }
    return model


def render_holdout_gate_report(model: dict[str, Any]) -> str:
    lines = [
        "# Phase 11 Holdout Unlock Gate",
        "",
        f"Generated: {model['date']}",
        "",
        "## Scope and Anti-Claims",
        "",
        "This gate records the final-holdout unlock decision state. The final holdout remains locked, "
        "unexecuted, and uninspected.",
        "",
    ]
    lines.extend(f"- {claim}" for claim in model["anti_claims"])
    lines.extend(
        [
            "",
            "## Technical Prerequisites",
            "",
            f"- Technical prerequisites passed: `{str(model['technical_prerequisites_passed']).lower()}`.",
            "",
            "| prerequisite | passed | status | evidence |",
            "|---|---:|---|---|",
        ]
    )
    for name, record in model["technical_prerequisites"].items():
        evidence = "<br>".join(f"`{item}`" for item in record.get("evidence", []))
        lines.append(f"| `{name}` | `{str(record['passed']).lower()}` | `{record['status']}` | {evidence} |")
    lines.extend(
        [
            "",
            "## Authorization",
            "",
            f"- Authorization artifact: `{model['authorization_prerequisite']['path']}`.",
            f"- Authorization artifact present: `{str(model['authorization_prerequisite']['exists']).lower()}`.",
            f"- Draft authorization artifacts ignored: `{model['authorization_prerequisite']['draft_artifact_count']}`.",
            f"- Unlock authorization: `{str(model['unlock_decision']['authorized']).lower()}`.",
            f"- Unlock decision: `{model['unlock_decision']['decision']}`.",
            f"- Reason: {model['unlock_decision']['reason']}",
        ]
    )
    for draft in model["authorization_prerequisite"]["draft_artifacts_ignored"]:
        lines.append(
            f"- Ignored draft: `{draft['path']}`; valid for unlock: "
            f"`{str(draft['valid_for_unlock']).lower()}`; reason: {draft['reason']}"
        )
    lines.extend(
        [
            "",
            "## Future Authorization Contract",
            "",
            f"- Contract schema: `{model['future_authorization_contract']['schema_version']}`.",
            f"- Contract artifact path: `{model['future_authorization_contract']['artifact_path']}`.",
            f"- Safe template path: `{model['future_authorization_contract']['template_path']}`.",
            f"- Safe template builder: `{model['future_authorization_contract']['template_builder']}`.",
            f"- Future artifact validator: `{model['future_authorization_contract']['validator']}`.",
            f"- Future validation command: `{model['future_authorization_contract']['validation_command']}`.",
            "- Template validation expected status: `not_ready` until placeholders are replaced and `template_only` is removed.",
            "- This non-unlocking gate records the contract only; it does not consume or approve the artifact.",
            "- Required fields: "
            + ", ".join(f"`{field}`" for field in model["future_authorization_contract"]["required_fields"])
            + ".",
            "- Required true fields: "
            + ", ".join(f"`{field}`" for field in model["future_authorization_contract"]["required_true_fields"])
            + ".",
            "- Required false fields: "
            + ", ".join(f"`{field}`" for field in model["future_authorization_contract"]["required_false_fields"])
            + ".",
            "",
            "## Holdout Lock",
            "",
            "- Final holdout remains locked.",
            "- Final-holdout execution allowed: `false`.",
            "- Final-holdout performance inspection allowed: `false`.",
            "- This gate cannot unlock the final holdout without explicit authorization.",
            "",
            "## Split Lock Summary",
            "",
            f"- Locked final-holdout instances: `{model['split_lock_summary']['final_holdout_instance_count']}`.",
            f"- Split manifest lock status: `{model['split_lock_summary']['status']}`.",
            f"- Split manifest path: `{model['split_lock_summary']['path']}`.",
            "",
            "## Validation Commands",
            "",
        ]
    )
    lines.extend(f"- `{command}`" for command in model["recommended_commands"])
    lines.extend(
        [
            "",
            "## Gate Status",
            "",
            f"Gate status: `{model['phase11_holdout_gate_status']}`.",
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


def _technical_prerequisites(split_lock: dict[str, Any]) -> dict[str, dict[str, Any]]:
    phase8 = validate_phase8_freeze(check_code_snapshot=False)
    phase9 = validate_phase9_freeze(check_code_snapshot=False)
    phase11_package = validate_phase11_package()
    phase11_final = validate_phase11_final_report(validate_package_prerequisite=False)
    phase11_environment = validate_phase11_environment_snapshot()
    phase11_container = validate_phase11_container_certification()
    return {
        "phase8_split_lock_manifest": {
            "passed": split_lock["passed"],
            "status": split_lock["status"],
            "issue_count": 0 if split_lock["passed"] else 1,
            "evidence": [split_lock["path"], f"{split_lock['final_holdout_instance_count']} locked holdout instances"],
        },
        "phase8_nonholdout_freeze": _gate_record(
            phase8,
            "phase8_gate_status",
            ["docs/PHASE8_NONHOLDOUT_REPORT.md", "experiments/configs/phase8_nonholdout_freeze_v1.json"],
        ),
        "phase9_selected_candidate_freeze": _gate_record(
            phase9,
            "phase9_gate_status",
            ["docs/PHASE9_NONHOLDOUT_FREEZE.md", "experiments/configs/phase9_nonholdout_freeze_v1.json"],
        ),
        "phase11_reproducibility_package": _gate_record(
            phase11_package,
            "phase11_gate_status",
            ["docs/PHASE11_REPRODUCIBILITY_PACKAGE.md", "experiments/protocols/phase11_reproducibility_package_v1.json"],
        ),
        "phase11_final_technical_report": _gate_record(
            phase11_final,
            "phase11_final_report_status",
            ["docs/PHASE11_FINAL_TECHNICAL_REPORT.md", "experiments/protocols/phase11_final_technical_report_v1.json"],
        ),
        "phase11_environment_snapshot": _gate_record(
            phase11_environment,
            "phase11_environment_status",
            ["docs/PHASE11_ENVIRONMENT_SNAPSHOT.md", "experiments/protocols/phase11_environment_snapshot_v1.json"],
        ),
        "phase11_container_build_certification": _gate_record(
            phase11_container,
            "phase11_container_certification_status",
            ["docs/PHASE11_CONTAINER_BUILD_CERTIFICATION.md", "experiments/runs/phase11_container_build_certification.json"],
        ),
    }


def _gate_record(result: Any, gate_status_key: str, evidence: list[str]) -> dict[str, Any]:
    status = result.summary.get(gate_status_key) or result.summary.get("completion_status") or "unknown"
    return {
        "passed": result.issue_count == 0,
        "status": status,
        "issue_count": result.issue_count,
        "evidence": evidence,
    }


def _authorization_prerequisite() -> dict[str, Any]:
    path = ROOT / AUTHORIZATION_ARTIFACT
    draft_artifacts = _draft_authorization_artifacts()
    return {
        "passed": False,
        "status": "missing_required_authorization",
        "path": AUTHORIZATION_ARTIFACT,
        "exists": path.exists(),
        "draft_artifact_count": len(draft_artifacts),
        "draft_artifacts_ignored": draft_artifacts,
        "absence_required_for_non_unlocking_gate": True,
        "recognized_by_this_gate": False,
        "required_before_unlock": True,
        "if_present_behavior": (
            "The non-unlocking Phase 11 gate must remain denied; a present authorization artifact requires "
            "a separate approved unlock workflow and validator before any holdout execution."
        ),
        "reason": "No canonical final-holdout unlock authorization is present for this gate.",
    }


def _future_authorization_contract() -> dict[str, Any]:
    return {
        "schema_version": AUTHORIZATION_SCHEMA_VERSION,
        "artifact_path": AUTHORIZATION_ARTIFACT,
        "template_path": AUTHORIZATION_TEMPLATE,
        "template_builder": FUTURE_ARTIFACT_TEMPLATE_BUILDER,
        "template_validation_expected_status": "not_ready_until_real_authorization_replaces_placeholders",
        "placeholder_values_rejected": True,
        "validator": AUTHORIZATION_VALIDATOR,
        "validation_command": (
            f"python {AUTHORIZATION_VALIDATOR} --artifact {AUTHORIZATION_ARTIFACT} --json"
        ),
        "consumed_by_this_gate": False,
        "required_fields": [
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
            "authorize_final_holdout_execution",
            "authorize_performance_inspection_after_execution",
            "code_config_metric_seed_split_freeze_attested",
            "technical_prerequisites_attested",
            "non_tuning_acknowledgement",
            "changes_allowed_after_authorization",
            "one_time_use",
        ],
        "required_true_fields": [
            "authorize_final_holdout_execution",
            "authorize_performance_inspection_after_execution",
            "code_config_metric_seed_split_freeze_attested",
            "technical_prerequisites_attested",
            "non_tuning_acknowledgement",
            "one_time_use",
        ],
        "required_false_fields": [
            "changes_allowed_after_authorization",
        ],
        "required_scope": "phase11_final_holdout_evaluation_only",
        "minimum_reviewer_count": 1,
        "non_unlocking_gate_behavior": (
            "This gate remains locked even if the future artifact path appears; a separate approved unlock "
            "workflow must validate the artifact and write a new protocol before final-holdout execution."
        ),
    }


def _draft_authorization_artifacts() -> list[dict[str, Any]]:
    path = ROOT / AUTHORIZATION_DRAFT_ARTIFACT
    if not path.exists():
        return []
    return [
        {
            "path": AUTHORIZATION_DRAFT_ARTIFACT,
            "exists": True,
            "sha256": _sha256_file(path),
            "recognized_by_this_gate": False,
            "valid_for_unlock": False,
            "reason": "draft filename is not the canonical authorization artifact path",
        }
    ]


def _split_lock_summary(path: Path) -> dict[str, Any]:
    payload = _read_json(path)
    instances = payload.get("instances", [])
    if not isinstance(instances, list):
        raise ValueError(f"{_display(path)} instances must be a list")
    holdout_instances = [
        item
        for item in instances
        if isinstance(item, dict) and item.get("split") == "final_holdout_locked"
    ]
    final_holdout = payload.get("final_holdout", {})
    if not isinstance(final_holdout, dict):
        final_holdout = {}
    all_rows_locked = all(item.get("holdout_locked") is True for item in holdout_instances)
    passed = (
        bool(holdout_instances)
        and final_holdout.get("locked") is True
        and final_holdout.get("execution_allowed_before_unlock") is False
        and final_holdout.get("performance_inspection_allowed_before_unlock") is False
        and all_rows_locked
    )
    return {
        "path": _display(path),
        "passed": passed,
        "status": "final_holdout_manifest_locked" if passed else "final_holdout_manifest_not_ready",
        "final_holdout_instance_count": len(holdout_instances),
        "manifest_locked": final_holdout.get("locked"),
        "execution_allowed_before_unlock": final_holdout.get("execution_allowed_before_unlock"),
        "performance_inspection_allowed_before_unlock": final_holdout.get("performance_inspection_allowed_before_unlock"),
        "all_final_holdout_rows_locked": all_rows_locked,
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


def _read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{_display(path)} must contain a JSON object")
    return data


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
