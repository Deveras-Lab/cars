#!/usr/bin/env python3
"""Validate the Phase 11 reproducibility package and final-report preparation artifact."""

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

from build_phase11_reproducibility_package import (  # noqa: E402
    EXTRACTED_PAPER_TEXT,
    FALLBACK_PROJECT_SPEC,
    LOCAL_PDF_MAIN_REVISED,
    LOCAL_PDF_TEMA11,
    NAMED_TASK_FALLBACK_PROJECT_SPEC,
    PREFERRED_PROJECT_SPEC,
    PROTOCOL_LABEL,
    REPORT_OUTLINE_SECTIONS,
    REQUIRED_REPORT_SECTIONS,
    REQUESTED_PDF_MAIN_REVISED,
    REQUESTED_PDF_TEMA11,
)
from validate_phase4_completion import validate_completion as validate_phase4_completion  # noqa: E402
from validate_phase8_nonholdout_freeze import validate_freeze as validate_phase8_freeze  # noqa: E402
from validate_phase9_nonholdout_freeze import validate_freeze as validate_phase9_freeze  # noqa: E402
from validate_phase10_exact_anchors import validate_phase10_exact_anchors  # noqa: E402
from validate_phase10_variation_suite import validate_phase10_suite  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_reproducibility_package_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE11_REPRODUCIBILITY_PACKAGE.md"


@dataclass(frozen=True)
class Phase11PackageValidation:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_phase11_package(Path(args.protocol), Path(args.report))
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase11 reproducibility package validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
    return 0 if result.issue_count == 0 else 2


def validate_phase11_package(
    protocol_path: Path = DEFAULT_PROTOCOL,
    report_path: Path = DEFAULT_REPORT,
) -> Phase11PackageValidation:
    issues: list[str] = []
    gate_issues = _validate_prior_gates()
    issues.extend(gate_issues)
    protocol = _read_json(protocol_path, "protocol", issues)
    report = _read_text(report_path, "report", issues)
    if protocol is not None:
        _validate_protocol(protocol, protocol_path, report_path, issues)
    if report is not None:
        _validate_report(report, report_path, issues)
    summary = {
        "completion_status": "phase11_reproducibility_package_validated" if not issues else "not_ready",
        "phase11_gate_status": "reproducibility_package_ready_holdout_locked" if not issues else "blocked",
        "final_report_status": (
            protocol.get("final_report_status") if isinstance(protocol, dict) else "missing"
        ),
        "final_holdout_unlocked": False,
        "protocol": _display(protocol_path),
        "report": _display(report_path),
        "source_gate_count": len((protocol or {}).get("source_gates", {})) if isinstance(protocol, dict) else 0,
        "claim_count": len((protocol or {}).get("claim_inventory", [])) if isinstance(protocol, dict) else 0,
        "anti_claims": [
            "This validates reproducibility packaging and report preparation only.",
            "The final holdout remains locked.",
            "This is not final-holdout execution approval.",
        ],
    }
    return Phase11PackageValidation(len(issues), issues, summary)


def _validate_prior_gates() -> list[str]:
    issues: list[str] = []
    gate_results = {
        "phase4": validate_phase4_completion(skip_environment=True, strict_ledger=False),
        "phase8": validate_phase8_freeze(check_code_snapshot=False),
        "phase9": validate_phase9_freeze(check_code_snapshot=False),
        "phase10_suite": validate_phase10_suite(),
        "phase10_exact": validate_phase10_exact_anchors(),
    }
    for label, result in gate_results.items():
        if result.issue_count:
            issues.append(f"{label} prerequisite gate has {result.issue_count} issue(s)")
    return issues


def _validate_protocol(
    protocol: dict[str, Any],
    protocol_path: Path,
    report_path: Path,
    issues: list[str],
) -> None:
    expected_scalars = {
        "schema_version": "phase11_reproducibility_package_v1",
        "protocol_label": PROTOCOL_LABEL,
        "status": "executed",
        "phase": 11,
        "phase11_status": "reproducibility_package_ready_holdout_locked",
    }
    for key, expected in expected_scalars.items():
        if protocol.get(key) != expected:
            issues.append(f"protocol.{key}: expected {expected!r}, got {protocol.get(key)!r}")
    holdout = protocol.get("final_holdout_policy", {})
    if not isinstance(holdout, dict):
        issues.append("protocol.final_holdout_policy: must be an object")
    else:
        if holdout.get("locked") is not True:
            issues.append("protocol.final_holdout_policy.locked: expected true")
        for key in ("execution_allowed", "performance_inspection_allowed", "unlock_allowed_by_this_package"):
            if holdout.get(key) is not False:
                issues.append(f"protocol.final_holdout_policy.{key}: expected false")

    _validate_source_availability(protocol.get("source_availability_audit", {}), issues)

    source_gates = protocol.get("source_gates", {})
    if not isinstance(source_gates, dict) or len(source_gates) < 5:
        issues.append("protocol.source_gates: expected at least five validated gates")
    else:
        for name, gate in source_gates.items():
            if not isinstance(gate, dict):
                issues.append(f"protocol.source_gates.{name}: must be an object")
                continue
            if gate.get("issue_count") != 0:
                issues.append(f"protocol.source_gates.{name}.issue_count: expected 0")
            if not gate.get("completion_status"):
                issues.append(f"protocol.source_gates.{name}.completion_status: missing")

    claims = protocol.get("claim_inventory", [])
    required_claims = {
        "historical_noneuclidean_reproduction",
        "historical_euclidean_path_c",
        "phase8_nonholdout_benchmark",
        "phase9_selected_candidate",
        "phase10_generated_variation_exact_anchors",
        "source_provenance_inputs",
    }
    claim_ids = {claim.get("claim_id") for claim in claims if isinstance(claim, dict)}
    missing_claims = required_claims - claim_ids
    if missing_claims:
        issues.append(f"protocol.claim_inventory: missing {', '.join(sorted(missing_claims))}")

    outline = protocol.get("final_report_outline", [])
    if outline != REPORT_OUTLINE_SECTIONS:
        issues.append("protocol.final_report_outline does not match required Phase 11 outline")

    anti_claims = " ".join(str(value).lower() for value in protocol.get("anti_claims", []))
    for token in (
        "final-holdout",
        "historical euclidean",
        "exact gaps",
        "uniform stochastic dominator",
        "local reference-pdf substitutes are not claimed byte-identical",
    ):
        if token not in anti_claims:
            issues.append(f"protocol.anti_claims: missing {token!r}")

    outputs = protocol.get("outputs_after_execution", {})
    if outputs.get("protocol") != _display(protocol_path):
        issues.append("protocol.outputs_after_execution.protocol does not match protocol path")
    if outputs.get("report") != _display(report_path):
        issues.append("protocol.outputs_after_execution.report does not match report path")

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

    self_hash = protocol.get("phase11_package_sha256_without_self")
    if self_hash != _sha256_json_payload(protocol):
        issues.append("protocol.phase11_package_sha256_without_self mismatch")


def _validate_report(report: str, report_path: Path, issues: list[str]) -> None:
    for section in REQUIRED_REPORT_SECTIONS:
        if f"## {section}" not in report:
            issues.append(f"{_display(report_path)}: missing section {section!r}")
    lowered = report.lower()
    for token in (
        "final holdout remains locked",
        "source availability",
        "sd-13",
        NAMED_TASK_FALLBACK_PROJECT_SPEC.lower(),
        "project_local_canonical_copy_used",
        REQUESTED_PDF_TEMA11.lower(),
        REQUESTED_PDF_MAIN_REVISED.lower(),
        "not final-holdout execution approval",
        "historical_euclidean_path_c",
        "phase10_generated_variation_exact_anchors",
        "phase 11 status",
        "maintain or regenerate the reviewed final technical report",
    ):
        if token not in lowered:
            issues.append(f"{_display(report_path)}: missing phrase {token!r}")
    if "draft the final technical report" in lowered:
        issues.append(f"{_display(report_path)}: contains stale final-report drafting wording")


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
        issues.append(f"protocol.source_availability_audit.{key}: preferred spec exists; rebuild package")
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
        issues.append(f"protocol.source_availability_audit.{key}: named task fallback exists; rebuild package")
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
        issues.append(f"protocol.source_availability_audit.{key}: exact filename exists; rebuild package")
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
    clone.pop("phase11_package_sha256_without_self", None)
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
