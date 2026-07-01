#!/usr/bin/env python3
"""Validate the Phase 11 closeout audit artifact."""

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

from build_phase11_closeout_audit import (  # noqa: E402
    EXTRACTED_PAPER_TEXT,
    FALLBACK_PROJECT_SPEC,
    PHASE11_CLOSEOUT_STATUS,
    LOCAL_PDF_MAIN_REVISED,
    LOCAL_PDF_TEMA11,
    NAMED_TASK_FALLBACK_PROJECT_SPEC,
    PREFERRED_PROJECT_SPEC,
    PROTOCOL_LABEL,
    REQUIRED_REPORT_SECTIONS,
    REQUIRED_REQUIREMENT_IDS,
    REQUESTED_PDF_MAIN_REVISED,
    REQUESTED_PDF_TEMA11,
)
from validate_phase11_final_report import validate_phase11_final_report  # noqa: E402
from validate_phase11_holdout_unlock_gate import validate_phase11_holdout_unlock_gate  # noqa: E402
from validate_phase11_reproducibility_package import validate_phase11_package  # noqa: E402
from validate_phase11_target_machine_handoff import validate_phase11_target_machine_handoff  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_closeout_audit_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE11_CLOSEOUT_AUDIT.md"


@dataclass(frozen=True)
class Phase11CloseoutAuditValidation:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_phase11_closeout_audit(Path(args.protocol), Path(args.report))
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase11 closeout audit validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
    return 0 if result.issue_count == 0 else 2


def validate_phase11_closeout_audit(
    protocol_path: Path = DEFAULT_PROTOCOL,
    report_path: Path = DEFAULT_REPORT,
) -> Phase11CloseoutAuditValidation:
    issues: list[str] = []
    package_result = validate_phase11_package()
    if package_result.issue_count:
        issues.append(f"phase11 package prerequisite has {package_result.issue_count} issue(s)")
    final_result = validate_phase11_final_report(validate_package_prerequisite=False)
    if final_result.issue_count:
        issues.append(f"phase11 final report prerequisite has {final_result.issue_count} issue(s)")
    holdout_gate_result = validate_phase11_holdout_unlock_gate(validate_prerequisites=False)
    if holdout_gate_result.issue_count:
        issues.append(f"phase11 holdout unlock gate prerequisite has {holdout_gate_result.issue_count} issue(s)")
    target_handoff_result = validate_phase11_target_machine_handoff(validate_prerequisites=False)
    if target_handoff_result.issue_count:
        issues.append(f"phase11 target-machine handoff prerequisite has {target_handoff_result.issue_count} issue(s)")

    protocol = _read_json(protocol_path, "protocol", issues)
    report = _read_text(report_path, "report", issues)
    if protocol is not None:
        _validate_protocol(protocol, protocol_path, report_path, issues)
    if report is not None:
        _validate_report(report, report_path, issues)

    objective_audit = (protocol or {}).get("objective_requirement_audit", []) if isinstance(protocol, dict) else []
    summary = {
        "completion_status": "phase11_closeout_audit_validated" if not issues else "not_ready",
        "phase11_closeout_status": PHASE11_CLOSEOUT_STATUS if not issues else "blocked",
        "final_holdout_unlocked": False,
        "overall_goal_complete": False,
        "protocol": _display(protocol_path),
        "report": _display(report_path),
        "source_gate_count": len((protocol or {}).get("source_gates", {})) if isinstance(protocol, dict) else 0,
        "objective_requirement_count": len(objective_audit) if isinstance(objective_audit, list) else 0,
        "anti_claims": [
            "This validates the closeout audit only.",
            "The final holdout remains locked.",
            "This is not a goal-completion claim.",
        ],
    }
    return Phase11CloseoutAuditValidation(len(issues), issues, summary)


def _validate_protocol(
    protocol: dict[str, Any],
    protocol_path: Path,
    report_path: Path,
    issues: list[str],
) -> None:
    expected = {
        "schema_version": "phase11_closeout_audit_v1",
        "protocol_label": PROTOCOL_LABEL,
        "status": "executed",
        "phase": 11,
        "phase11_closeout_status": PHASE11_CLOSEOUT_STATUS,
    }
    for key, value in expected.items():
        if protocol.get(key) != value:
            issues.append(f"protocol.{key}: expected {value!r}, got {protocol.get(key)!r}")

    completion = protocol.get("completion_claim", {})
    if not isinstance(completion, dict):
        issues.append("protocol.completion_claim: must be an object")
    elif completion.get("overall_goal_complete") is not False:
        issues.append("protocol.completion_claim.overall_goal_complete: expected false")

    holdout = protocol.get("final_holdout_policy", {})
    if not isinstance(holdout, dict):
        issues.append("protocol.final_holdout_policy: must be an object")
    else:
        if holdout.get("locked") is not True:
            issues.append("protocol.final_holdout_policy.locked: expected true")
        for key in ("execution_allowed", "performance_inspection_allowed", "unlock_allowed_by_this_audit"):
            if holdout.get(key) is not False:
                issues.append(f"protocol.final_holdout_policy.{key}: expected false")

    _validate_source_availability(protocol.get("source_availability_audit", {}), issues)
    _validate_source_gates(protocol.get("source_gates", {}), issues)
    _validate_objective_audit(protocol.get("objective_requirement_audit", []), protocol.get("objective_status_counts", {}), issues)

    outputs = protocol.get("outputs_after_execution", {})
    if outputs.get("protocol") != _display(protocol_path):
        issues.append("protocol.outputs_after_execution.protocol does not match protocol path")
    if outputs.get("report") != _display(report_path):
        issues.append("protocol.outputs_after_execution.report does not match report path")

    report_checksum = protocol.get("report_sha256")
    if report_path.exists() and report_checksum != _sha256_file(report_path):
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
    for token in (
        "goal-completion",
        "final-holdout",
        "historical euclidean",
        "capped phase 10",
        "uniform stochastic dominator",
        "local reference-pdf substitutes are not claimed byte-identical",
    ):
        if token not in anti_claims:
            issues.append(f"protocol.anti_claims: missing {token!r}")

    commands = " ".join(str(command) for command in protocol.get("recommended_commands", []))
    for command in (
        "python scripts/reproduce_phase11_outputs.py --generated-on 2026-06-30",
        "python scripts/validate_phase11_reproduction_manifest.py --json",
        "python scripts/validate_phase11_environment_snapshot.py --json",
        "python scripts/validate_phase11_container_certification.py --json",
        "python scripts/validate_phase11_holdout_unlock_gate.py --json",
        "python scripts/validate_phase11_target_machine_handoff.py --json",
        "python scripts/validate_phase11_closeout_audit.py --json",
        "python scripts/validate_reproducibility_hygiene.py --include-csv --json",
    ):
        if command not in commands:
            issues.append(f"protocol.recommended_commands: missing {command!r}")

    if protocol.get("phase11_closeout_sha256_without_self") != _sha256_json_payload(protocol):
        issues.append("protocol.phase11_closeout_sha256_without_self mismatch")


def _validate_source_gates(source_gates: Any, issues: list[str]) -> None:
    if not isinstance(source_gates, dict) or len(source_gates) < 11:
        issues.append("protocol.source_gates: expected at least eleven validated gates")
        return
    if "phase11_holdout_unlock_gate" not in source_gates:
        issues.append("protocol.source_gates: missing phase11_holdout_unlock_gate")
    if "phase11_target_machine_handoff" not in source_gates:
        issues.append("protocol.source_gates: missing phase11_target_machine_handoff")
    for name, gate in source_gates.items():
        if not isinstance(gate, dict):
            issues.append(f"protocol.source_gates.{name}: must be an object")
            continue
        if gate.get("issue_count") != 0:
            issues.append(f"protocol.source_gates.{name}.issue_count: expected 0")
        if not gate.get("completion_status"):
            issues.append(f"protocol.source_gates.{name}.completion_status: missing")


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
    if record.get("exact_name_matches") != []:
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


def _validate_objective_audit(items: Any, counts: Any, issues: list[str]) -> None:
    if not isinstance(items, list):
        issues.append("protocol.objective_requirement_audit: expected list")
        return
    ids = {item.get("requirement_id") for item in items if isinstance(item, dict)}
    missing = REQUIRED_REQUIREMENT_IDS - ids
    if missing:
        issues.append(f"protocol.objective_requirement_audit: missing {', '.join(sorted(missing))}")
    allowed_statuses = {"verified", "partial", "verified_locked", "verified_residual"}
    for item in items:
        if not isinstance(item, dict):
            issues.append("protocol.objective_requirement_audit: entries must be objects")
            continue
        status = item.get("status")
        if status not in allowed_statuses:
            issues.append(f"protocol.objective_requirement_audit.{item.get('requirement_id')}.status: unsupported {status!r}")
        if not item.get("evidence"):
            issues.append(f"protocol.objective_requirement_audit.{item.get('requirement_id')}.evidence: missing")
        if not item.get("remaining_gap"):
            issues.append(f"protocol.objective_requirement_audit.{item.get('requirement_id')}.remaining_gap: missing")
    if not isinstance(counts, dict):
        issues.append("protocol.objective_status_counts: expected object")
    elif int(counts.get("partial", 0)) + int(counts.get("verified_locked", 0)) + int(counts.get("verified_residual", 0)) < 1:
        issues.append("protocol.objective_status_counts: expected at least one partial, locked, or residual item to avoid overclaiming")
    by_id = {item.get("requirement_id"): item for item in items if isinstance(item, dict)}
    source_item = by_id.get("source_provenance_inputs", {})
    if source_item.get("status") != "verified_residual":
        issues.append("protocol.objective_requirement_audit.source_provenance_inputs.status: expected verified_residual")
    source_text = " ".join(str(value) for value in source_item.get("evidence", [])) + " " + str(source_item.get("remaining_gap", ""))
    for token in (
        "SD-13",
        NAMED_TASK_FALLBACK_PROJECT_SPEC,
        "project_local_canonical_copy_used",
        REQUESTED_PDF_TEMA11,
        REQUESTED_PDF_MAIN_REVISED,
        LOCAL_PDF_TEMA11,
        LOCAL_PDF_MAIN_REVISED,
    ):
        if token not in source_text:
            issues.append(f"protocol.objective_requirement_audit.source_provenance_inputs: missing {token!r}")


def _validate_report(report: str, report_path: Path, issues: list[str]) -> None:
    for section in REQUIRED_REPORT_SECTIONS:
        if f"## {section}" not in report:
            issues.append(f"{_display(report_path)}: missing section {section!r}")
    lowered = report.lower()
    required_phrases = (
        "final holdout remains locked",
        "source availability",
        "sd-13",
        NAMED_TASK_FALLBACK_PROJECT_SPEC.lower(),
        "project_local_canonical_copy_used",
        REQUESTED_PDF_TEMA11.lower(),
        REQUESTED_PDF_MAIN_REVISED.lower(),
        "not a goal-completion claim",
        "capped phase 10 rows",
        "phase 11 environment status",
        "phase 11 container certification status",
        "phase 11 holdout gate status",
        "phase 11 target-machine handoff status",
        "environment lock package count",
        "explicit rq0-rq7 answer map",
        PHASE11_CLOSEOUT_STATUS,
        "overall goal complete: `false`",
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
    clone.pop("phase11_closeout_sha256_without_self", None)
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
