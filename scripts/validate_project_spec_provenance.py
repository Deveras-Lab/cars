#!/usr/bin/env python3
"""Validate project-spec source provenance for the CaRS goal.

This validator checks source-evidence shape only. It does not create aliases,
move the project specification, or claim that the project-local copy is
byte-identical to an absent requested source path.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PREFERRED_PROJECT_SPEC = "docs/PROJECT_SPEC_CARS.md"
NAMED_TASK_FALLBACK_PROJECT_SPEC = "ESPECIFICACAO_PROJETO_CARS.md"
PROJECT_LOCAL_SPEC = "PROJECT_SPEC_CARS.md"


@dataclass(frozen=True)
class ProjectSpecProvenanceValidation:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_project_spec_provenance(
        preferred_path=args.preferred_path,
        named_fallback_path=args.named_fallback_path,
        project_local_path=args.project_local_path,
    )
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"project spec provenance validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
    return 0 if result.issue_count == 0 else 2


def validate_project_spec_provenance(
    *,
    preferred_path: str | Path = PREFERRED_PROJECT_SPEC,
    named_fallback_path: str | Path = NAMED_TASK_FALLBACK_PROJECT_SPEC,
    project_local_path: str | Path = PROJECT_LOCAL_SPEC,
) -> ProjectSpecProvenanceValidation:
    preferred_relative = Path(preferred_path).as_posix()
    named_fallback_relative = Path(named_fallback_path).as_posix()
    project_local_relative = Path(project_local_path).as_posix()
    preferred = ROOT / preferred_relative
    named_fallback = ROOT / named_fallback_relative
    project_local = ROOT / project_local_relative
    issues: list[str] = []

    project_local_exists = project_local.is_file()
    project_local_nonempty = project_local.stat().st_size > 0 if project_local_exists else False
    if not project_local_exists:
        issues.append(f"project_local_spec: missing project-local specification: {project_local_relative}")
    elif not project_local_nonempty:
        issues.append(f"project_local_spec: empty project-local specification: {project_local_relative}")

    preferred_matches = _find_paths_named(Path(preferred_path).name)
    named_fallback_matches = _find_paths_named(Path(named_fallback_path).name)
    summary = {
        "completion_status": "project_spec_provenance_validated" if not issues else "not_ready",
        "project_spec_source_available": not issues,
        "valid_for_current_audit": not issues,
        "project_spec_provenance_complete": preferred.is_file() or named_fallback.is_file(),
        "preferred_project_spec_path": preferred_relative,
        "preferred_project_spec_present": preferred.is_file(),
        "preferred_project_spec_exact_name_found_in_workspace": bool(preferred_matches),
        "preferred_project_spec_exact_name_matches": [_display(path) for path in preferred_matches],
        "named_task_fallback_project_spec_path": named_fallback_relative,
        "named_task_fallback_project_spec_present": named_fallback.is_file(),
        "named_task_fallback_exact_name_found_in_workspace": bool(named_fallback_matches),
        "named_task_fallback_exact_name_matches": [_display(path) for path in named_fallback_matches],
        "project_local_spec_path": project_local_relative,
        "project_local_spec_present": project_local_exists,
        "project_local_spec_nonempty": project_local_nonempty,
        "project_local_spec_sha256": _sha256_file(project_local) if project_local_exists else None,
        "source_mode": "project_local_canonical_copy_used" if project_local_exists else "missing_project_spec",
        "provenance_residuals": _provenance_residuals(
            preferred_present=preferred.is_file(),
            named_fallback_present=named_fallback.is_file(),
            project_local_present=project_local_exists,
        ),
        "anti_claims": [
            "This validates project-spec source availability only.",
            "This command does not create, rename, or copy project specification files.",
            "The project-local spec is not claimed byte-identical to absent requested source paths.",
        ],
    }
    return ProjectSpecProvenanceValidation(len(issues), issues, summary)


def _provenance_residuals(
    *,
    preferred_present: bool,
    named_fallback_present: bool,
    project_local_present: bool,
) -> list[str]:
    residuals: list[str] = []
    if not preferred_present:
        residuals.append(f"exact preferred path missing: {PREFERRED_PROJECT_SPEC}")
    if not named_fallback_present:
        residuals.append(f"exact named task fallback missing: {NAMED_TASK_FALLBACK_PROJECT_SPEC}")
    if project_local_present and (not preferred_present or not named_fallback_present):
        residuals.append(f"project-local spec copy used: {PROJECT_LOCAL_SPEC}")
    return residuals


def _find_paths_named(filename: str) -> list[Path]:
    ignored_parts = {".git", ".venv", "__pycache__"}
    matches = []
    for path in ROOT.rglob(filename):
        if any(part in ignored_parts for part in path.parts):
            continue
        matches.append(path)
    return sorted(matches)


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
    parser.add_argument("--preferred-path", default=PREFERRED_PROJECT_SPEC)
    parser.add_argument("--named-fallback-path", default=NAMED_TASK_FALLBACK_PROJECT_SPEC)
    parser.add_argument("--project-local-path", default=PROJECT_LOCAL_SPEC)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
