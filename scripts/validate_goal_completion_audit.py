#!/usr/bin/env python3
"""Validate the whole-objective goal completion audit artifact."""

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

from build_goal_completion_audit import (  # noqa: E402
    ARTIFACT_PATHS,
    EXTRACTED_PAPER_TEXT,
    FALLBACK_PROJECT_SPEC,
    GOAL_COMPLETION_AUDIT_STATUS,
    HOLDOUT_AUTHORIZATION_ARTIFACT,
    HOLDOUT_AUTHORIZATION_DRAFT_ARTIFACT,
    LOCAL_PDF_MAIN_REVISED,
    LOCAL_PDF_TEMA11,
    NAMED_TASK_FALLBACK_PROJECT_SPEC,
    PREFERRED_PROJECT_SPEC,
    PROTOCOL_LABEL,
    REQUIRED_PHASE_IDS,
    REQUIRED_PRINCIPLE_IDS,
    REQUIRED_REPORT_SECTIONS,
    REQUESTED_PDF_MAIN_REVISED,
    REQUESTED_PDF_TEMA11,
    TARGET_MACHINE_CERTIFICATION_ARTIFACT,
)
from validate_phase11_closeout_audit import validate_phase11_closeout_audit  # noqa: E402
from validate_phase11_holdout_unlock_gate import validate_phase11_holdout_unlock_gate  # noqa: E402
from validate_phase11_reproduction_manifest import validate_phase11_reproduction_manifest  # noqa: E402
from validate_phase11_target_machine_handoff import validate_phase11_target_machine_handoff  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "goal_completion_audit_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "GOAL_COMPLETION_AUDIT.md"


@dataclass(frozen=True)
class GoalCompletionAuditValidation:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_goal_completion_audit(Path(args.protocol), Path(args.report))
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"goal completion audit validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
    return 0 if result.issue_count == 0 else 2


def validate_goal_completion_audit(
    protocol_path: Path = DEFAULT_PROTOCOL,
    report_path: Path = DEFAULT_REPORT,
) -> GoalCompletionAuditValidation:
    issues: list[str] = []
    _validate_phase11_prerequisites(issues)
    protocol = _read_json(protocol_path, "protocol", issues)
    report = _read_text(report_path, "report", issues)
    if protocol is not None:
        _validate_protocol(protocol, protocol_path, report_path, issues)
    if report is not None:
        _validate_report(report, report_path, issues)
    summary = {
        "completion_status": "goal_completion_audit_validated" if not issues else "not_ready",
        "goal_completion_audit_status": GOAL_COMPLETION_AUDIT_STATUS if not issues else "blocked",
        "overall_goal_complete": False,
        "final_holdout_unlocked": False,
        "external_target_machine_certified": False,
        "protocol": _display(protocol_path),
        "report": _display(report_path),
        "phase_count": len((protocol or {}).get("phase_audit", [])) if isinstance(protocol, dict) else 0,
        "blocker_count": len((protocol or {}).get("completion_blockers", [])) if isinstance(protocol, dict) else 0,
        "anti_claims": [
            "This validates the goal audit only.",
            "The final holdout remains locked.",
            "This is not a final-holdout performance claim.",
        ],
    }
    return GoalCompletionAuditValidation(len(issues), issues, summary)


def _validate_phase11_prerequisites(issues: list[str]) -> None:
    closeout = validate_phase11_closeout_audit()
    if closeout.issue_count:
        issues.append(f"phase11 closeout prerequisite has {closeout.issue_count} issue(s)")
    manifest = validate_phase11_reproduction_manifest()
    if manifest.issue_count:
        issues.append(f"phase11 reproduction manifest prerequisite has {manifest.issue_count} issue(s)")
    holdout = validate_phase11_holdout_unlock_gate(validate_prerequisites=False)
    if holdout.issue_count:
        issues.append(f"phase11 holdout gate prerequisite has {holdout.issue_count} issue(s)")
    target = validate_phase11_target_machine_handoff(validate_prerequisites=False)
    if target.issue_count:
        issues.append(f"phase11 target-machine handoff prerequisite has {target.issue_count} issue(s)")


def _validate_protocol(
    protocol: dict[str, Any],
    protocol_path: Path,
    report_path: Path,
    issues: list[str],
) -> None:
    expected = {
        "schema_version": "goal_completion_audit_v1",
        "protocol_label": PROTOCOL_LABEL,
        "status": "executed",
        "goal_completion_audit_status": GOAL_COMPLETION_AUDIT_STATUS,
    }
    for key, value in expected.items():
        if protocol.get(key) != value:
            issues.append(f"protocol.{key}: expected {value!r}, got {protocol.get(key)!r}")

    completion = protocol.get("completion_claim", {})
    if not isinstance(completion, dict):
        issues.append("protocol.completion_claim: must be an object")
    elif completion.get("overall_goal_complete") is not False:
        issues.append("protocol.completion_claim.overall_goal_complete: expected false")

    _validate_holdout_policy(protocol.get("final_holdout_policy", {}), issues)
    _validate_external_target_machine_policy(protocol.get("external_target_machine_policy", {}), issues)
    _validate_source_availability(protocol.get("source_availability_audit", {}), issues)
    _validate_blockers(protocol.get("completion_blockers", []), issues)
    _validate_future_evidence_readiness(protocol.get("future_evidence_readiness", {}), issues)
    _validate_principles(protocol.get("mandatory_principles_audit", []), issues)
    _validate_phases(protocol.get("phase_audit", []), protocol.get("phase_status_counts", {}), issues)
    _validate_source_gates(protocol.get("source_gates", {}), issues)
    _validate_checksums(protocol.get("artifact_checksums", {}), issues)

    outputs = protocol.get("outputs_after_execution", {})
    if outputs.get("protocol") != _display(protocol_path):
        issues.append("protocol.outputs_after_execution.protocol does not match protocol path")
    if outputs.get("report") != _display(report_path):
        issues.append("protocol.outputs_after_execution.report does not match report path")

    if report_path.exists() and protocol.get("report_sha256") != _sha256_file(report_path):
        issues.append("protocol.report_sha256: mismatch")

    if protocol.get("goal_completion_audit_sha256_without_self") != _sha256_json_payload(protocol):
        issues.append("protocol.goal_completion_audit_sha256_without_self mismatch")

    anti_claims = " ".join(str(value).lower() for value in protocol.get("anti_claims", []))
    for phrase in (
        "not a final-holdout performance claim",
        "does not authorize",
        "does not claim the full project goal is complete",
        "historical euclidean",
        "local reference-pdf substitutes are not claimed byte-identical",
        "external target-machine certification is not claimed",
    ):
        if phrase not in anti_claims:
            issues.append(f"protocol.anti_claims: missing {phrase!r}")


def _validate_holdout_policy(policy: Any, issues: list[str]) -> None:
    if not isinstance(policy, dict):
        issues.append("protocol.final_holdout_policy: must be an object")
        return
    if policy.get("locked") is not True:
        issues.append("protocol.final_holdout_policy.locked: expected true")
    for key in ("execution_allowed", "performance_inspection_allowed", "unlock_allowed_by_this_audit", "unlock_authorized"):
        if policy.get(key) is not False:
            issues.append(f"protocol.final_holdout_policy.{key}: expected false")
    if policy.get("gate_status") != "phase11_holdout_locked_no_unlock_authorization":
        issues.append("protocol.final_holdout_policy.gate_status: expected non-unlocking holdout gate")


def _validate_external_target_machine_policy(policy: Any, issues: list[str]) -> None:
    if not isinstance(policy, dict):
        issues.append("protocol.external_target_machine_policy: must be an object")
        return
    for key in ("external_target_machine_certified", "external_target_machine_rerun_performed"):
        if policy.get(key) is not False:
            issues.append(f"protocol.external_target_machine_policy.{key}: expected false")
    if policy.get("certificate_path") != TARGET_MACHINE_CERTIFICATION_ARTIFACT:
        issues.append("protocol.external_target_machine_policy.certificate_path: unexpected value")


def _validate_blockers(blockers: Any, issues: list[str]) -> None:
    if not isinstance(blockers, list):
        issues.append("protocol.completion_blockers: expected list")
        return
    by_path = {item.get("path"): item for item in blockers if isinstance(item, dict)}
    expected = {
        HOLDOUT_AUTHORIZATION_ARTIFACT: "missing",
        TARGET_MACHINE_CERTIFICATION_ARTIFACT: "missing",
        REQUESTED_PDF_TEMA11: "missing_exact_filename",
        REQUESTED_PDF_MAIN_REVISED: "missing_exact_filename",
    }
    for required, expected_status in expected.items():
        item = by_path.get(required)
        if item is None:
            issues.append(f"protocol.completion_blockers: missing {required}")
            continue
        if item.get("status") != expected_status:
            issues.append(f"protocol.completion_blockers.{required}.status: expected {expected_status}")
        if required in {HOLDOUT_AUTHORIZATION_ARTIFACT, TARGET_MACHINE_CERTIFICATION_ARTIFACT}:
            if (ROOT / required).exists():
                issues.append(f"protocol.completion_blockers.{required}: path exists; rebuild the audit")
            if required == HOLDOUT_AUTHORIZATION_ARTIFACT:
                _validate_holdout_authorization_blocker_drafts(item, issues)
        elif _find_paths_named(required):
            issues.append(f"protocol.completion_blockers.{required}: exact filename exists; rebuild the audit")
        if not item.get("reason"):
            issues.append(f"protocol.completion_blockers.{required}.reason: missing")


def _validate_source_availability(source_audit: Any, issues: list[str]) -> None:
    if not isinstance(source_audit, dict):
        issues.append("protocol.source_availability_audit: expected object")
        return
    expected_keys = {
        "preferred_project_spec",
        "named_task_fallback_project_spec",
        "fallback_project_spec",
        "requested_pdf_tema11_3",
        "requested_pdf_main_revised_1",
        "extracted_paper_text",
    }
    missing = expected_keys - set(source_audit)
    if missing:
        issues.append(f"protocol.source_availability_audit: missing {', '.join(sorted(missing))}")
    _validate_preferred_spec_source(source_audit.get("preferred_project_spec", {}), issues)
    _validate_named_task_fallback_spec_source(
        source_audit.get("named_task_fallback_project_spec", {}),
        issues,
    )
    _validate_present_source(
        source_audit.get("fallback_project_spec", {}),
        key="fallback_project_spec",
        expected_path=FALLBACK_PROJECT_SPEC,
        issues=issues,
    )
    _validate_reference_pdf_source(
        source_audit.get("requested_pdf_tema11_3", {}),
        key="requested_pdf_tema11_3",
        requested_filename=REQUESTED_PDF_TEMA11,
        local_substitute=LOCAL_PDF_TEMA11,
        issues=issues,
    )
    _validate_reference_pdf_source(
        source_audit.get("requested_pdf_main_revised_1", {}),
        key="requested_pdf_main_revised_1",
        requested_filename=REQUESTED_PDF_MAIN_REVISED,
        local_substitute=LOCAL_PDF_MAIN_REVISED,
        issues=issues,
    )
    _validate_present_source(
        source_audit.get("extracted_paper_text", {}),
        key="extracted_paper_text",
        expected_path=EXTRACTED_PAPER_TEXT,
        issues=issues,
    )


def _validate_preferred_spec_source(record: Any, issues: list[str]) -> None:
    key = "preferred_project_spec"
    if not isinstance(record, dict):
        issues.append(f"protocol.source_availability_audit.{key}: expected object")
        return
    if record.get("requested_path") != PREFERRED_PROJECT_SPEC:
        issues.append(f"protocol.source_availability_audit.{key}.requested_path: unexpected value")
    if record.get("status") != "missing_allowed_by_fallback":
        issues.append(f"protocol.source_availability_audit.{key}.status: expected missing_allowed_by_fallback")
    if record.get("exists") is not False:
        issues.append(f"protocol.source_availability_audit.{key}.exists: expected false")
    if (ROOT / PREFERRED_PROJECT_SPEC).exists():
        issues.append(f"protocol.source_availability_audit.{key}: preferred spec exists; rebuild audit")
    if record.get("fallback_path") != FALLBACK_PROJECT_SPEC:
        issues.append(f"protocol.source_availability_audit.{key}.fallback_path: unexpected value")
    if record.get("fallback_exists") is not True:
        issues.append(f"protocol.source_availability_audit.{key}.fallback_exists: expected true")
    if record.get("named_task_fallback_path") != NAMED_TASK_FALLBACK_PROJECT_SPEC:
        issues.append(f"protocol.source_availability_audit.{key}.named_task_fallback_path: unexpected value")
    if record.get("named_task_fallback_exists") is not False:
        issues.append(f"protocol.source_availability_audit.{key}.named_task_fallback_exists: expected false")
    if record.get("blocks_full_goal_completion") is not False:
        issues.append(f"protocol.source_availability_audit.{key}.blocks_full_goal_completion: expected false")


def _validate_named_task_fallback_spec_source(record: Any, issues: list[str]) -> None:
    key = "named_task_fallback_project_spec"
    if not isinstance(record, dict):
        issues.append(f"protocol.source_availability_audit.{key}: expected object")
        return
    if record.get("requested_path") != NAMED_TASK_FALLBACK_PROJECT_SPEC:
        issues.append(f"protocol.source_availability_audit.{key}.requested_path: unexpected value")
    if record.get("status") != "missing_project_local_copy_used":
        issues.append(f"protocol.source_availability_audit.{key}.status: expected missing_project_local_copy_used")
    if record.get("exists") is not False:
        issues.append(f"protocol.source_availability_audit.{key}.exists: expected false")
    if (ROOT / NAMED_TASK_FALLBACK_PROJECT_SPEC).exists():
        issues.append(f"protocol.source_availability_audit.{key}: named task fallback exists; rebuild audit")
    if record.get("project_local_path") != FALLBACK_PROJECT_SPEC:
        issues.append(f"protocol.source_availability_audit.{key}.project_local_path: unexpected value")
    if record.get("project_local_exists") is not True:
        issues.append(f"protocol.source_availability_audit.{key}.project_local_exists: expected true")
    if record.get("provenance_risk") is not True:
        issues.append(f"protocol.source_availability_audit.{key}.provenance_risk: expected true")
    if record.get("blocks_full_goal_completion") is not False:
        issues.append(f"protocol.source_availability_audit.{key}.blocks_full_goal_completion: expected false")


def _validate_present_source(record: Any, *, key: str, expected_path: str, issues: list[str]) -> None:
    if not isinstance(record, dict):
        issues.append(f"protocol.source_availability_audit.{key}: expected object")
        return
    path = ROOT / expected_path
    if record.get("requested_path") != expected_path:
        issues.append(f"protocol.source_availability_audit.{key}.requested_path: unexpected value")
    if record.get("status") != "present_used":
        issues.append(f"protocol.source_availability_audit.{key}.status: expected present_used")
    if record.get("exists") is not True:
        issues.append(f"protocol.source_availability_audit.{key}.exists: expected true")
    if record.get("used_for_current_audit") is not True:
        issues.append(f"protocol.source_availability_audit.{key}.used_for_current_audit: expected true")
    if not path.exists():
        issues.append(f"protocol.source_availability_audit.{key}: missing path {expected_path}")
    elif record.get("sha256") != _sha256_file(path):
        issues.append(f"protocol.source_availability_audit.{key}.sha256: mismatch")
    if key == "fallback_project_spec":
        if record.get("source_mode") != "project_local_canonical_copy_used":
            issues.append(f"protocol.source_availability_audit.{key}.source_mode: unexpected value")
        residuals = record.get("provenance_residuals")
        if not isinstance(residuals, list) or len(residuals) < 2:
            issues.append(f"protocol.source_availability_audit.{key}.provenance_residuals: expected residual list")
        else:
            residual_text = " ".join(str(item) for item in residuals)
            for token in (PREFERRED_PROJECT_SPEC, NAMED_TASK_FALLBACK_PROJECT_SPEC, FALLBACK_PROJECT_SPEC):
                if token not in residual_text:
                    issues.append(
                        f"protocol.source_availability_audit.{key}.provenance_residuals: missing {token}"
                    )
    if record.get("blocks_full_goal_completion") is not False:
        issues.append(f"protocol.source_availability_audit.{key}.blocks_full_goal_completion: expected false")


def _validate_reference_pdf_source(
    record: Any,
    *,
    key: str,
    requested_filename: str,
    local_substitute: str,
    issues: list[str],
) -> None:
    if not isinstance(record, dict):
        issues.append(f"protocol.source_availability_audit.{key}: expected object")
        return
    local_path = ROOT / local_substitute
    if record.get("requested_path") != requested_filename:
        issues.append(f"protocol.source_availability_audit.{key}.requested_path: unexpected value")
    if record.get("status") != "exact_filename_missing_local_substitute_present":
        issues.append(f"protocol.source_availability_audit.{key}.status: expected exact filename missing state")
    exact_matches = record.get("exact_name_matches")
    if exact_matches != []:
        issues.append(f"protocol.source_availability_audit.{key}.exact_name_matches: expected empty list")
    if _find_paths_named(requested_filename):
        issues.append(f"protocol.source_availability_audit.{key}: exact filename exists; rebuild audit")
    if record.get("local_substitute_path") != local_substitute:
        issues.append(f"protocol.source_availability_audit.{key}.local_substitute_path: unexpected value")
    if record.get("local_substitute_exists") is not True:
        issues.append(f"protocol.source_availability_audit.{key}.local_substitute_exists: expected true")
    if not local_path.exists():
        issues.append(f"protocol.source_availability_audit.{key}: missing local substitute {local_substitute}")
    elif record.get("local_substitute_sha256") != _sha256_file(local_path):
        issues.append(f"protocol.source_availability_audit.{key}.local_substitute_sha256: mismatch")
    if record.get("provenance_risk") is not True:
        issues.append(f"protocol.source_availability_audit.{key}.provenance_risk: expected true")
    if record.get("blocks_full_goal_completion") is not True:
        issues.append(f"protocol.source_availability_audit.{key}.blocks_full_goal_completion: expected true")
    if record.get("semantic_decision") != "SD-13":
        issues.append(f"protocol.source_availability_audit.{key}.semantic_decision: expected SD-13")


def _validate_future_evidence_readiness(readiness: Any, issues: list[str]) -> None:
    expected = {
        "live_holdout_authorization": {
            "path": HOLDOUT_AUTHORIZATION_ARTIFACT,
            "role": "live_missing_artifact",
            "must_exist": False,
            "tokens": ("missing artifact",),
            "false_flags": (
                "authorization_artifact_valid",
                "final_holdout_unlocked",
                "unlock_decision_written",
            ),
        },
        "draft_holdout_authorization": {
            "path": HOLDOUT_AUTHORIZATION_DRAFT_ARTIFACT,
            "role": "draft_artifact_negative_control",
            "must_exist": True,
            "tokens": ("draft artifacts are not valid",),
            "false_flags": (
                "authorization_artifact_valid",
                "final_holdout_unlocked",
                "unlock_decision_written",
            ),
        },
        "live_target_machine_certificate": {
            "path": TARGET_MACHINE_CERTIFICATION_ARTIFACT,
            "role": "live_missing_artifact",
            "must_exist": False,
            "tokens": ("missing artifact",),
            "false_flags": (
                "target_machine_certification_artifact_valid",
                "external_target_machine_certified",
                "final_holdout_unlocked",
            ),
        },
        "holdout_authorization_template": {
            "path": ARTIFACT_PATHS["holdout_authorization_template"],
            "role": "safe_template_negative_control",
            "must_exist": True,
            "tokens": ("template_only", "placeholder"),
            "false_flags": (
                "authorization_artifact_valid",
                "final_holdout_unlocked",
                "unlock_decision_written",
            ),
        },
        "target_machine_certificate_template": {
            "path": ARTIFACT_PATHS["target_machine_certificate_template"],
            "role": "safe_template_negative_control",
            "must_exist": True,
            "tokens": ("template_only", "placeholder"),
            "false_flags": (
                "target_machine_certification_artifact_valid",
                "external_target_machine_certified",
                "final_holdout_unlocked",
            ),
        },
        "live_reference_pdf_tema11_3": {
            "path": REQUESTED_PDF_TEMA11,
            "role": "live_missing_artifact",
            "must_exist": False,
            "validator": "scripts/validate_reference_pdf_provenance.py",
            "tokens": ("exact requested pdf filename missing",),
            "false_flags": (
                "reference_pdf_provenance_valid",
                "requested_pdf_exact_filename_present",
                "requested_pdf_exact_name_found_in_workspace",
                "requested_pdf_header_valid",
            ),
            "true_flags": (
                "local_substitute_present",
                "local_substitute_pdf_header_valid",
            ),
            "zero_counts": ("exact_name_match_count",),
        },
        "live_reference_pdf_main_revised_1": {
            "path": REQUESTED_PDF_MAIN_REVISED,
            "role": "live_missing_artifact",
            "must_exist": False,
            "validator": "scripts/validate_reference_pdf_provenance.py",
            "tokens": ("exact requested pdf filename missing",),
            "false_flags": (
                "reference_pdf_provenance_valid",
                "requested_pdf_exact_filename_present",
                "requested_pdf_exact_name_found_in_workspace",
                "requested_pdf_header_valid",
            ),
            "true_flags": (
                "local_substitute_present",
                "local_substitute_pdf_header_valid",
            ),
            "zero_counts": ("exact_name_match_count",),
        },
    }
    if not isinstance(readiness, dict):
        issues.append("protocol.future_evidence_readiness: expected object")
        return
    for key, spec in expected.items():
        record = readiness.get(key)
        if not isinstance(record, dict):
            issues.append(f"protocol.future_evidence_readiness.{key}: missing object")
            continue
        _validate_future_evidence_record(key, record, spec, issues)


def _validate_future_evidence_record(
    key: str,
    record: dict[str, Any],
    spec: dict[str, Any],
    issues: list[str],
) -> None:
    expected_path = spec["path"]
    artifact_path = ROOT / expected_path
    if record.get("artifact") != expected_path:
        issues.append(f"protocol.future_evidence_readiness.{key}.artifact: expected {expected_path!r}")
    if record.get("evidence_role") != spec["role"]:
        issues.append(f"protocol.future_evidence_readiness.{key}.evidence_role: expected {spec['role']!r}")
    if record.get("completion_status") != "not_ready":
        issues.append(f"protocol.future_evidence_readiness.{key}.completion_status: expected 'not_ready'")
    if record.get("expected_status") != "not_ready":
        issues.append(f"protocol.future_evidence_readiness.{key}.expected_status: expected 'not_ready'")
    if record.get("valid_for_completion") is not False:
        issues.append(f"protocol.future_evidence_readiness.{key}.valid_for_completion: expected false")
    expected_validator = spec.get("validator")
    if expected_validator is not None:
        if record.get("validator") != expected_validator:
            issues.append(f"protocol.future_evidence_readiness.{key}.validator: expected {expected_validator!r}")
    elif not isinstance(record.get("validator"), str) or not record["validator"].startswith("scripts/validate_phase11_"):
        issues.append(f"protocol.future_evidence_readiness.{key}.validator: unexpected value")
    issue_count = record.get("issue_count")
    if not isinstance(issue_count, int) or issue_count <= 0:
        issues.append(f"protocol.future_evidence_readiness.{key}.issue_count: expected positive integer")
    record_issues = record.get("issues")
    if not isinstance(record_issues, list) or not all(isinstance(item, str) for item in record_issues):
        issues.append(f"protocol.future_evidence_readiness.{key}.issues: expected list of strings")
        issue_text = ""
    else:
        issue_text = " ".join(record_issues).lower()
    for token in spec["tokens"]:
        if token not in issue_text:
            issues.append(f"protocol.future_evidence_readiness.{key}.issues: missing {token!r}")
    for flag in spec["false_flags"]:
        if record.get(flag) is not False:
            issues.append(f"protocol.future_evidence_readiness.{key}.{flag}: expected false")
    for flag in spec.get("true_flags", ()):
        if record.get(flag) is not True:
            issues.append(f"protocol.future_evidence_readiness.{key}.{flag}: expected true")
    for field in spec.get("zero_counts", ()):
        if record.get(field) != 0:
            issues.append(f"protocol.future_evidence_readiness.{key}.{field}: expected 0")
    if bool(spec["must_exist"]) and not artifact_path.exists():
        issues.append(f"protocol.future_evidence_readiness.{key}: expected template path to exist")
    if not bool(spec["must_exist"]) and artifact_path.exists():
        issues.append(f"protocol.future_evidence_readiness.{key}: live future artifact exists; rebuild audit")


def _validate_principles(principles: Any, issues: list[str]) -> None:
    if not isinstance(principles, list):
        issues.append("protocol.mandatory_principles_audit: expected list")
        return
    ids = {item.get("principle_id") for item in principles if isinstance(item, dict)}
    missing = REQUIRED_PRINCIPLE_IDS - ids
    if missing:
        issues.append(f"protocol.mandatory_principles_audit: missing {', '.join(sorted(missing))}")
    for item in principles:
        if not isinstance(item, dict):
            issues.append("protocol.mandatory_principles_audit: entries must be objects")
            continue
        if item.get("status") not in {"verified", "verified_locked"}:
            issues.append(f"protocol.mandatory_principles_audit.{item.get('principle_id')}.status: unsupported")
        if not item.get("evidence"):
            issues.append(f"protocol.mandatory_principles_audit.{item.get('principle_id')}.evidence: missing")


def _validate_phases(phases: Any, counts: Any, issues: list[str]) -> None:
    if not isinstance(phases, list):
        issues.append("protocol.phase_audit: expected list")
        return
    ids = {item.get("phase_id") for item in phases if isinstance(item, dict)}
    missing = REQUIRED_PHASE_IDS - ids
    if missing:
        issues.append(f"protocol.phase_audit: missing {', '.join(sorted(missing))}")
    allowed_statuses = {"verified", "verified_with_limitation", "verified_locked", "verified_residual", "future_gated"}
    by_id = {item.get("phase_id"): item for item in phases if isinstance(item, dict)}
    for item in phases:
        if not isinstance(item, dict):
            issues.append("protocol.phase_audit: entries must be objects")
            continue
        if item.get("status") not in allowed_statuses:
            issues.append(f"protocol.phase_audit.{item.get('phase_id')}.status: unsupported")
        if not item.get("evidence"):
            issues.append(f"protocol.phase_audit.{item.get('phase_id')}.evidence: missing")
        if not item.get("remaining_gap"):
            issues.append(f"protocol.phase_audit.{item.get('phase_id')}.remaining_gap: missing")
    phase11 = by_id.get("phase11_reproducibility_report", {})
    if phase11.get("status") != "future_gated":
        issues.append("protocol.phase_audit.phase11_reproducibility_report.status: expected future_gated")
    if not isinstance(counts, dict) or int(counts.get("future_gated", 0)) < 1:
        issues.append("protocol.phase_status_counts: expected at least one future_gated item")


def _validate_source_gates(gates: Any, issues: list[str]) -> None:
    if not isinstance(gates, dict) or len(gates) < 14:
        issues.append("protocol.source_gates: expected at least fourteen source gates")
        return
    for required in (
        "phase5_memetic",
        "phase6_grasp_ils",
        "phase7_additional_algorithms",
        "phase11_closeout_audit",
        "phase11_holdout_unlock_gate",
        "phase11_target_machine_handoff",
    ):
        if required not in gates:
            issues.append(f"protocol.source_gates: missing {required}")
    for name, gate in gates.items():
        if not isinstance(gate, dict):
            issues.append(f"protocol.source_gates.{name}: must be an object")
            continue
        if gate.get("issue_count") != 0:
            issues.append(f"protocol.source_gates.{name}.issue_count: expected 0")
        if not gate.get("completion_status"):
            issues.append(f"protocol.source_gates.{name}.completion_status: missing")


def _validate_checksums(checksums: Any, issues: list[str]) -> None:
    if not isinstance(checksums, dict) or not checksums:
        issues.append("protocol.artifact_checksums: missing or empty")
        return
    for name, record in checksums.items():
        if not isinstance(record, dict):
            issues.append(f"protocol.artifact_checksums.{name}: must be an object")
            continue
        relative = str(record.get("path", ""))
        path = ROOT / relative
        if record.get("exists") is not True:
            issues.append(f"protocol.artifact_checksums.{name}.exists: expected true")
            continue
        if not path.exists():
            issues.append(f"protocol.artifact_checksums.{name}: missing path {relative}")
            continue
        if _sha256_file(path) != record.get("sha256"):
            issues.append(f"protocol.artifact_checksums.{name}: sha256 mismatch")


def _validate_report(report: str, report_path: Path, issues: list[str]) -> None:
    for section in REQUIRED_REPORT_SECTIONS:
        if f"## {section}" not in report:
            issues.append(f"{_display(report_path)}: missing section {section!r}")
    lowered = report.lower()
    required_phrases = (
        "overall goal complete: `false`",
        "final holdout remains locked",
        "not a final-holdout performance claim",
        "source availability",
        "sd-13",
        "external target-machine certification remains absent",
        "future evidence readiness",
        REQUESTED_PDF_TEMA11,
        REQUESTED_PDF_MAIN_REVISED,
        LOCAL_PDF_TEMA11,
        LOCAL_PDF_MAIN_REVISED,
        HOLDOUT_AUTHORIZATION_ARTIFACT,
        HOLDOUT_AUTHORIZATION_DRAFT_ARTIFACT,
        TARGET_MACHINE_CERTIFICATION_ARTIFACT,
        NAMED_TASK_FALLBACK_PROJECT_SPEC,
        ARTIFACT_PATHS["holdout_authorization_template"],
        ARTIFACT_PATHS["target_machine_certificate_template"],
        "scripts/validate_project_spec_provenance.py",
        "scripts/validate_reference_pdf_provenance.py",
        GOAL_COMPLETION_AUDIT_STATUS,
    )
    for phrase in required_phrases:
        if phrase.lower() not in lowered:
            issues.append(f"{_display(report_path)}: missing phrase {phrase!r}")
    forbidden = ("todo", "tbd", "final-holdout performance claim: true")
    for phrase in forbidden:
        if phrase in lowered:
            issues.append(f"{_display(report_path)}: contains forbidden placeholder/claim phrase {phrase!r}")


def _validate_holdout_authorization_blocker_drafts(item: dict[str, Any], issues: list[str]) -> None:
    records = item.get("draft_artifacts_ignored")
    draft_exists = (ROOT / HOLDOUT_AUTHORIZATION_DRAFT_ARTIFACT).exists()
    if not isinstance(records, list):
        issues.append("protocol.completion_blockers.final_holdout_authorization_missing.draft_artifacts_ignored: expected list")
        return
    if item.get("canonical_path_required") is not True:
        issues.append("protocol.completion_blockers.final_holdout_authorization_missing.canonical_path_required: expected true")
    if item.get("draft_artifact_count") != len(records):
        issues.append("protocol.completion_blockers.final_holdout_authorization_missing.draft_artifact_count: mismatch")
    if draft_exists and not records:
        issues.append("protocol.completion_blockers.final_holdout_authorization_missing: draft artifact exists; rebuild audit")
    if not draft_exists and records:
        issues.append("protocol.completion_blockers.final_holdout_authorization_missing: stale draft records; rebuild audit")
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            issues.append(
                "protocol.completion_blockers.final_holdout_authorization_missing."
                f"draft_artifacts_ignored[{index}]: expected object"
            )
            continue
        if record.get("path") != HOLDOUT_AUTHORIZATION_DRAFT_ARTIFACT:
            issues.append(
                "protocol.completion_blockers.final_holdout_authorization_missing."
                f"draft_artifacts_ignored[{index}].path: unexpected value"
            )
        if record.get("valid_for_completion") is not False:
            issues.append(
                "protocol.completion_blockers.final_holdout_authorization_missing."
                f"draft_artifacts_ignored[{index}].valid_for_completion: expected false"
            )
        path = ROOT / str(record.get("path", ""))
        if record.get("exists") is not True:
            issues.append(
                "protocol.completion_blockers.final_holdout_authorization_missing."
                f"draft_artifacts_ignored[{index}].exists: expected true"
            )
        elif not path.exists():
            issues.append(
                "protocol.completion_blockers.final_holdout_authorization_missing."
                f"draft_artifacts_ignored[{index}]: missing path"
            )
        elif record.get("sha256") != _sha256_file(path):
            issues.append(
                "protocol.completion_blockers.final_holdout_authorization_missing."
                f"draft_artifacts_ignored[{index}].sha256: mismatch"
            )
        if "draft" not in str(record.get("reason", "")).lower():
            issues.append(
                "protocol.completion_blockers.final_holdout_authorization_missing."
                f"draft_artifacts_ignored[{index}].reason: missing draft"
            )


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
    clone.pop("goal_completion_audit_sha256_without_self", None)
    serialized = json.dumps(clone, sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


def _find_paths_named(filename: str) -> list[Path]:
    ignored_parts = {".git", ".venv", "__pycache__"}
    matches = []
    for path in ROOT.rglob(filename):
        if any(part in ignored_parts for part in path.parts):
            continue
        matches.append(path)
    return sorted(matches)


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
