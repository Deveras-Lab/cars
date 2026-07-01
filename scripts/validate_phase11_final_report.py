#!/usr/bin/env python3
"""Validate the Phase 11 final technical report."""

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

from build_phase11_final_report import (  # noqa: E402
    EXTRACTED_PAPER_TEXT,
    FALLBACK_PROJECT_SPEC,
    FINAL_REPORT_SECTIONS,
    LOCAL_PDF_MAIN_REVISED,
    LOCAL_PDF_TEMA11,
    PREFERRED_PROJECT_SPEC,
    PROTOCOL_LABEL,
    RESEARCH_QUESTION_IDS,
    REQUESTED_PDF_MAIN_REVISED,
    REQUESTED_PDF_TEMA11,
)
from validate_phase11_reproducibility_package import validate_phase11_package  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_final_technical_report_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE11_FINAL_TECHNICAL_REPORT.md"
DEFAULT_PACKAGE = ROOT / "experiments" / "protocols" / "phase11_reproducibility_package_v1.json"


@dataclass(frozen=True)
class Phase11FinalReportValidation:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_phase11_final_report(Path(args.protocol), Path(args.report), Path(args.package))
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase11 final report validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
    return 0 if result.issue_count == 0 else 2


def validate_phase11_final_report(
    protocol_path: Path = DEFAULT_PROTOCOL,
    report_path: Path = DEFAULT_REPORT,
    package_path: Path = DEFAULT_PACKAGE,
    *,
    validate_package_prerequisite: bool = True,
) -> Phase11FinalReportValidation:
    issues: list[str] = []
    if validate_package_prerequisite:
        package_result = validate_phase11_package(package_path, ROOT / "docs" / "PHASE11_REPRODUCIBILITY_PACKAGE.md")
        if package_result.issue_count:
            issues.append(f"phase11 package prerequisite has {package_result.issue_count} issue(s)")
    protocol = _read_json(protocol_path, "protocol", issues)
    report = _read_text(report_path, "report", issues)
    if protocol is not None:
        _validate_protocol(protocol, protocol_path, report_path, issues)
    if report is not None:
        _validate_report(report, report_path, issues)
    summary = {
        "completion_status": "phase11_final_technical_report_validated" if not issues else "not_ready",
        "phase11_final_report_status": "final_reviewed_holdout_locked" if not issues else "blocked",
        "final_holdout_unlocked": False,
        "protocol": _display(protocol_path),
        "report": _display(report_path),
        "source_package": _display(package_path),
        "package_prerequisite_checked": validate_package_prerequisite,
        "claim_count": len((protocol or {}).get("claim_inventory", [])) if isinstance(protocol, dict) else 0,
        "research_question_count": (
            len((protocol or {}).get("research_question_answers", [])) if isinstance(protocol, dict) else 0
        ),
        "section_count": len((protocol or {}).get("report_sections", [])) if isinstance(protocol, dict) else 0,
        "anti_claims": [
            "This validates a reviewed final technical report only.",
            "The final holdout remains locked.",
            "This is not final-holdout execution approval.",
        ],
    }
    return Phase11FinalReportValidation(len(issues), issues, summary)


def _validate_protocol(protocol: dict[str, Any], protocol_path: Path, report_path: Path, issues: list[str]) -> None:
    expected = {
        "schema_version": "phase11_final_technical_report_v1",
        "protocol_label": PROTOCOL_LABEL,
        "status": "executed",
        "phase": 11,
        "final_report_status": "final_reviewed_holdout_locked",
    }
    for key, value in expected.items():
        if protocol.get(key) != value:
            issues.append(f"protocol.{key}: expected {value!r}, got {protocol.get(key)!r}")
    if protocol.get("report_sections") != FINAL_REPORT_SECTIONS:
        issues.append("protocol.report_sections does not match required final report sections")
    _validate_research_question_answers(protocol.get("research_question_answers", []), issues)
    holdout = protocol.get("final_holdout_policy", {})
    if not isinstance(holdout, dict):
        issues.append("protocol.final_holdout_policy: must be an object")
    else:
        if holdout.get("locked") is not True:
            issues.append("protocol.final_holdout_policy.locked: expected true")
        for key in ("execution_allowed", "performance_inspection_allowed", "unlock_allowed_by_this_report"):
            if holdout.get(key) is not False:
                issues.append(f"protocol.final_holdout_policy.{key}: expected false")

    _validate_source_availability(protocol.get("source_availability_audit", {}), issues)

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
        "final-holdout",
        "historical euclidean",
        "capped phase 10",
        "uniform stochastic dominator",
        "local reference-pdf substitutes are not claimed byte-identical",
    ):
        if token not in anti_claims:
            issues.append(f"protocol.anti_claims: missing {token!r}")
    if protocol.get("phase11_final_report_sha256_without_self") != _sha256_json_payload(protocol):
        issues.append("protocol.phase11_final_report_sha256_without_self mismatch")


def _validate_research_question_answers(items: Any, issues: list[str]) -> None:
    if not isinstance(items, list):
        issues.append("protocol.research_question_answers: expected list")
        return
    ids = [item.get("rq_id") for item in items if isinstance(item, dict)]
    if ids != RESEARCH_QUESTION_IDS:
        issues.append(f"protocol.research_question_answers: expected ids {RESEARCH_QUESTION_IDS!r}, got {ids!r}")
    for item in items:
        if not isinstance(item, dict):
            issues.append("protocol.research_question_answers: entries must be objects")
            continue
        rq_id = item.get("rq_id", "<missing>")
        for key in ("answer", "limitation"):
            if not isinstance(item.get(key), str) or not item.get(key, "").strip():
                issues.append(f"protocol.research_question_answers.{rq_id}.{key}: missing")
        evidence = item.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            issues.append(f"protocol.research_question_answers.{rq_id}.evidence: missing")
            continue
        for relative in evidence:
            if not isinstance(relative, str) or not relative:
                issues.append(f"protocol.research_question_answers.{rq_id}.evidence: invalid path {relative!r}")
                continue
            path = ROOT / relative
            if not path.exists():
                issues.append(f"protocol.research_question_answers.{rq_id}.evidence: missing {_display(path)}")


def _validate_report(report: str, report_path: Path, issues: list[str]) -> None:
    for section in FINAL_REPORT_SECTIONS:
        if f"## {section}" not in report:
            issues.append(f"{_display(report_path)}: missing section {section!r}")
    lowered = report.lower()
    required_phrases = (
        "final holdout remains locked",
        "historical euclidean reproduction is not claimed",
        "source availability and provenance",
        "sd-13",
        REQUESTED_PDF_TEMA11.lower(),
        REQUESTED_PDF_MAIN_REVISED.lower(),
        "sd-12 path c",
        "not a uniform stochastic dominator",
        "capped phase 10",
        "rq0-rq7 answer map",
        "rq0",
        "rq7",
        "final_reviewed_holdout_locked",
    )
    for phrase in required_phrases:
        if phrase not in lowered:
            issues.append(f"{_display(report_path)}: missing phrase {phrase!r}")
    forbidden = ("todo", "tbd", "final-holdout performance claim")
    for phrase in forbidden:
        if phrase in lowered:
            issues.append(f"{_display(report_path)}: contains forbidden placeholder/claim phrase {phrase!r}")


def _validate_source_availability(source_audit: Any, issues: list[str]) -> None:
    if not isinstance(source_audit, dict):
        issues.append("protocol.source_availability_audit: expected object")
        return
    expected_keys = {
        "preferred_project_spec",
        "fallback_project_spec",
        "requested_pdf_tema11_3",
        "requested_pdf_main_revised_1",
        "extracted_paper_text",
    }
    missing = expected_keys - set(source_audit)
    if missing:
        issues.append(f"protocol.source_availability_audit: missing {', '.join(sorted(missing))}")
    _validate_preferred_spec_source(source_audit.get("preferred_project_spec", {}), issues)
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
        issues.append(f"protocol.source_availability_audit.{key}: preferred spec exists; rebuild final report")
    if record.get("fallback_path") != FALLBACK_PROJECT_SPEC:
        issues.append(f"protocol.source_availability_audit.{key}.fallback_path: unexpected value")
    if record.get("fallback_exists") is not True:
        issues.append(f"protocol.source_availability_audit.{key}.fallback_exists: expected true")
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
        issues.append(f"protocol.source_availability_audit.{key}: exact filename exists; rebuild final report")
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
    clone.pop("phase11_final_report_sha256_without_self", None)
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
    parser.add_argument("--package", default=str(DEFAULT_PACKAGE))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
