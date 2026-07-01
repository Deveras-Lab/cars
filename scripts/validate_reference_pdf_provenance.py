#!/usr/bin/env python3
"""Validate exact requested reference-PDF provenance for the CaRS goal.

This validator checks source-evidence shape only. It does not create aliases,
copy substitute PDFs into requested names, or claim byte-equivalence unless the
bytes actually match.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
REQUESTED_PDF_TEMA11 = "Tema11-3.pdf"
REQUESTED_PDF_MAIN_REVISED = "main_revised-1.pdf"
LOCAL_PDF_TEMA11 = "paper/source/Tema11-1---87f1b3c3-7173-4d5b-9bf2-8fdfe3ec5a74.pdf"
LOCAL_PDF_MAIN_REVISED = "paper/sbc_cars_report/main_revised.pdf"
DEFAULT_REFERENCES = {
    "requested_pdf_tema11_3": {
        "requested_path": REQUESTED_PDF_TEMA11,
        "local_substitute_path": LOCAL_PDF_TEMA11,
    },
    "requested_pdf_main_revised_1": {
        "requested_path": REQUESTED_PDF_MAIN_REVISED,
        "local_substitute_path": LOCAL_PDF_MAIN_REVISED,
    },
}


@dataclass(frozen=True)
class ReferencePdfProvenanceValidation:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if args.requested_path or args.local_substitute_path:
        if not args.requested_path or not args.local_substitute_path:
            raise SystemExit("--requested-path and --local-substitute-path must be provided together")
        result = validate_reference_pdf_provenance(
            requested_path=args.requested_path,
            local_substitute_path=args.local_substitute_path,
            label=args.label,
        )
        payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    else:
        result = validate_all_reference_pdf_provenance()
        payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}

    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"reference PDF provenance validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
    return 0 if result.issue_count == 0 else 2


def validate_all_reference_pdf_provenance() -> ReferencePdfProvenanceValidation:
    records: dict[str, dict[str, Any]] = {}
    all_issues: list[str] = []
    for label, spec in DEFAULT_REFERENCES.items():
        result = validate_reference_pdf_provenance(
            requested_path=spec["requested_path"],
            local_substitute_path=spec["local_substitute_path"],
            label=label,
        )
        records[label] = result.summary
        all_issues.extend(result.issues)

    summary = {
        "completion_status": "reference_pdf_provenance_validated" if not all_issues else "not_ready",
        "reference_pdf_provenance_valid": not all_issues,
        "valid_for_completion": not all_issues,
        "record_count": len(records),
        "records": records,
        "anti_claims": [
            "This validates exact requested reference-PDF filenames only.",
            "This command does not create, rename, or copy reference PDFs.",
            "Local substitute PDFs are not claimed byte-identical unless the checksums match.",
        ],
    }
    return ReferencePdfProvenanceValidation(len(all_issues), all_issues, summary)


def validate_reference_pdf_provenance(
    *,
    requested_path: str | Path,
    local_substitute_path: str | Path,
    label: str = "reference_pdf",
) -> ReferencePdfProvenanceValidation:
    requested_relative = Path(requested_path).as_posix()
    local_relative = Path(local_substitute_path).as_posix()
    requested = ROOT / requested_relative
    local_substitute = ROOT / local_relative
    issues: list[str] = []

    exact_name_matches = _find_paths_named(Path(requested_path).name)
    requested_exists = requested.is_file()
    local_exists = local_substitute.is_file()
    requested_sha = _sha256_file(requested) if requested_exists else None
    local_sha = _sha256_file(local_substitute) if local_exists else None
    requested_pdf_header_valid = _has_pdf_header(requested) if requested_exists else False
    local_pdf_header_valid = _has_pdf_header(local_substitute) if local_exists else False

    if not requested_exists:
        issues.append(f"{label}: exact requested PDF filename missing: {requested_relative}")
    elif not requested_pdf_header_valid:
        issues.append(f"{label}: exact requested PDF does not start with %PDF-: {requested_relative}")

    if not local_exists:
        issues.append(f"{label}: documented local substitute missing: {local_relative}")
    elif not local_pdf_header_valid:
        issues.append(f"{label}: documented local substitute does not start with %PDF-: {local_relative}")

    byte_equivalent = bool(requested_sha and local_sha and requested_sha == local_sha)
    exact_ready = requested_exists and requested_pdf_header_valid
    valid = not issues and exact_ready
    summary = {
        "completion_status": "reference_pdf_provenance_validated" if valid else "not_ready",
        "reference_pdf_provenance_valid": valid,
        "valid_for_completion": valid,
        "label": label,
        "artifact": requested_relative,
        "requested_path": requested_relative,
        "requested_pdf_exact_filename_present": requested_exists,
        "requested_pdf_exact_name_found_in_workspace": bool(exact_name_matches),
        "exact_name_matches": [_display(path) for path in exact_name_matches],
        "exact_name_match_count": len(exact_name_matches),
        "requested_pdf_header_valid": requested_pdf_header_valid,
        "requested_sha256": requested_sha,
        "local_substitute_path": local_relative,
        "local_substitute_present": local_exists,
        "local_substitute_pdf_header_valid": local_pdf_header_valid,
        "local_substitute_sha256": local_sha,
        "byte_equivalent_to_local_substitute": byte_equivalent,
        "semantic_decision": "SD-13",
        "provenance_mode": "exact_requested_filename_present" if requested_exists else "exact_filename_missing_local_substitute_present",
        "anti_claims": [
            "A local substitute is evidence for current analysis, not proof of the exact requested filename.",
            "Byte-equivalence is true only when requested and substitute SHA-256 values match.",
        ],
    }
    return ReferencePdfProvenanceValidation(len(issues), issues, summary)


def _find_paths_named(filename: str) -> list[Path]:
    ignored_parts = {".git", ".venv", "__pycache__"}
    matches = []
    for path in ROOT.rglob(filename):
        if any(part in ignored_parts for part in path.parts):
            continue
        matches.append(path)
    return sorted(matches)


def _has_pdf_header(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            return handle.read(5) == b"%PDF-"
    except OSError:
        return False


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
    parser.add_argument("--requested-path", default=None)
    parser.add_argument("--local-substitute-path", default=None)
    parser.add_argument("--label", default="reference_pdf")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
