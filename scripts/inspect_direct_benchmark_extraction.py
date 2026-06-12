#!/usr/bin/env python3
"""Inspect the direct CaRS/TCRP benchmark-extraction queue."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = "experiments/protocols/direct_benchmark_extraction_v1.json"
TEMPLATE_PATH = "docs/literature/direct-benchmark-extraction-template.csv"
METHOD_MATRIX_PATH = "docs/literature/literature-method-matrix.csv"

NOT_EXTRACTED_FIELDS = [
    "benchmark_instances",
    "carslib_overlap",
    "instance_generation",
    "baselines",
    "objective_metrics",
    "stopping_criteria",
    "seeds_or_runs",
    "time_limit",
    "hardware",
    "solver_or_algorithm_version",
    "code_availability",
    "data_availability",
    "statistical_testing",
    "exact_reference_type",
]

REQUIRED_TEMPLATE_COLUMNS = {
    "source_key",
    "ledger_number",
    "extraction_priority",
    "priority_reason",
    "title",
    "problem_scope",
    "method_family",
    "local_research_clusters",
    "extraction_status",
    "evidence_level",
    "full_text_status",
    "full_text_path",
    "evidence_location",
    "allowed_use",
    "forbidden_use",
    "next_action",
    *NOT_EXTRACTED_FIELDS,
}


def load_protocol(root: Path = ROOT, protocol_path: str = PROTOCOL_PATH) -> dict[str, Any]:
    path = root / protocol_path
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{protocol_path} must contain a JSON object")
    return data


def load_template(root: Path = ROOT, template_path: str = TEMPLATE_PATH) -> list[dict[str, str]]:
    path = root / template_path
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError(f"{template_path} must contain at least one row")
    missing = sorted(REQUIRED_TEMPLATE_COLUMNS - set(rows[0]))
    if missing:
        raise ValueError(f"{template_path} is missing required columns: {', '.join(missing)}")
    return rows


def load_method_matrix(root: Path = ROOT, matrix_path: str = METHOD_MATRIX_PATH) -> list[dict[str, str]]:
    path = root / matrix_path
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError(f"{matrix_path} must contain at least one row")
    return rows


def select_rows(
    rows: list[dict[str, str]],
    *,
    priority: str | None = None,
    source_key: str | None = None,
) -> list[dict[str, str]]:
    selected = rows
    if priority:
        normalized_priority = priority.strip().upper()
        selected = [
            row for row in selected
            if str(row.get("extraction_priority", "")).strip().upper() == normalized_priority
        ]
        if not selected:
            available = ", ".join(sorted({row["extraction_priority"] for row in rows}))
            raise ValueError(f"unknown extraction priority {priority!r}; available priorities: {available}")
    if source_key:
        selected = [row for row in selected if str(row.get("source_key", "")).strip() == source_key]
        if not selected:
            available = ", ".join(row["source_key"] for row in sorted_rows(rows))
            raise ValueError(f"unknown source key {source_key!r}; available sources: {available}")
    return sorted_rows(selected)


def build_payload(
    root: Path,
    protocol: dict[str, Any],
    rows: list[dict[str, str]],
    *,
    priority: str | None = None,
    source_key: str | None = None,
    method_matrix: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    method_matrix = method_matrix if method_matrix is not None else load_method_matrix(root)
    selected = select_rows(rows, priority=priority, source_key=source_key)
    matrix_lookup = {
        str(row.get("source_key", "")).strip(): row
        for row in method_matrix
        if str(row.get("source_key", "")).strip()
    }
    selected_payload = [_row_payload(row, matrix_lookup.get(row["source_key"], {})) for row in selected]
    path_status = _path_status(root, selected_payload)
    return {
        "protocol_label": protocol.get("protocol_label"),
        "review_type": protocol.get("review_type"),
        "evidence_label": protocol.get("evidence_label"),
        "work_units_kind": protocol.get("work_units_kind"),
        "selected_row_count": len(selected_payload),
        "selected_rows": selected_payload,
        "summary": _summary(rows, selected_payload, protocol),
        "required_extraction_fields": protocol.get("required_extraction_fields", []),
        "field_policy": protocol.get("field_policy", {}),
        "forbidden_claims": protocol.get("forbidden_claims", []),
        "path_status": path_status,
        "missing_paths": [path for path, exists in path_status.items() if not exists],
        "evidence_boundary": (
            "This is an extraction queue, not an extracted benchmark review. "
            "Rows remain ledger-summary evidence until full-text evidence locations "
            "support specific benchmark fields."
        ),
    }


def sorted_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    return sorted(rows, key=lambda row: (_priority_rank(row.get("extraction_priority", "")), _ledger_number(row)))


def _row_payload(row: dict[str, str], matrix_row: dict[str, str]) -> dict[str, Any]:
    not_extracted_fields = [
        field for field in NOT_EXTRACTED_FIELDS
        if str(row.get(field, "")).strip() == "not_extracted"
    ]
    return {
        "source_key": row["source_key"],
        "ledger_number": int(row["ledger_number"]),
        "extraction_priority": row["extraction_priority"],
        "priority_reason": row["priority_reason"],
        "title": row["title"],
        "source": row["source"],
        "problem_scope": row["problem_scope"],
        "method_family": row["method_family"],
        "local_research_clusters": row["local_research_clusters"],
        "extraction_status": row["extraction_status"],
        "evidence_level": row["evidence_level"],
        "full_text_status": row["full_text_status"],
        "full_text_path": row["full_text_path"],
        "evidence_location": row["evidence_location"],
        "not_extracted_field_count": len(not_extracted_fields),
        "not_extracted_fields": not_extracted_fields,
        "allowed_use": row["allowed_use"],
        "forbidden_use": row["forbidden_use"],
        "next_action": row["next_action"],
        "matrix_support_type": str(matrix_row.get("support_type", "")).strip(),
        "matrix_extraction_status": str(matrix_row.get("extraction_status", "")).strip(),
    }


def _summary(
    all_rows: list[dict[str, str]],
    selected_rows: list[dict[str, Any]],
    protocol: dict[str, Any],
) -> dict[str, Any]:
    direct_source_keys = set(protocol.get("source_scope", {}).get("included_source_keys", []))
    all_source_keys = {row["source_key"] for row in all_rows}
    priority_counts = _counts(row["extraction_priority"] for row in all_rows)
    selected_priority_counts = _counts(str(row["extraction_priority"]) for row in selected_rows)
    return {
        "total_template_rows": len(all_rows),
        "expected_direct_source_count": len(direct_source_keys),
        "missing_direct_sources": sorted(direct_source_keys - all_source_keys),
        "unexpected_sources": sorted(all_source_keys - direct_source_keys),
        "priority_counts": priority_counts,
        "selected_priority_counts": selected_priority_counts,
        "extraction_status_counts": _counts(row["extraction_status"] for row in all_rows),
        "full_text_status_counts": _counts(row["full_text_status"] for row in all_rows),
        "evidence_level_counts": _counts(row["evidence_level"] for row in all_rows),
        "selected_not_extracted_field_count": sum(
            int(row.get("not_extracted_field_count", 0)) for row in selected_rows
        ),
        "boundary": (
            "Every row is a direct-source extraction task. Adjacent sources are excluded, "
            "and benchmark fields must remain not_extracted until source locations exist."
        ),
    }


def _path_status(root: Path, selected_rows: list[dict[str, Any]]) -> dict[str, bool]:
    paths: dict[str, bool] = {
        PROTOCOL_PATH: (root / PROTOCOL_PATH).exists(),
        TEMPLATE_PATH: (root / TEMPLATE_PATH).exists(),
        METHOD_MATRIX_PATH: (root / METHOD_MATRIX_PATH).exists(),
    }
    for row in selected_rows:
        full_text_path = str(row.get("full_text_path", "")).strip()
        if full_text_path and full_text_path != "TBD":
            paths[full_text_path] = (root / full_text_path).exists()
    return paths


def _human_report(payload: dict[str, Any], *, list_only: bool = False) -> str:
    summary = payload["summary"]
    lines = [
        f"protocol: {payload.get('protocol_label')}",
        f"review_type: {payload.get('review_type')}",
        f"evidence_label: {payload.get('evidence_label')}",
        f"work_units_kind: {payload.get('work_units_kind')}",
        f"selected_row_count: {payload.get('selected_row_count')}",
        f"priority_counts: {json.dumps(summary.get('priority_counts', {}), sort_keys=True)}",
        f"extraction_status_counts: {json.dumps(summary.get('extraction_status_counts', {}), sort_keys=True)}",
        f"full_text_status_counts: {json.dumps(summary.get('full_text_status_counts', {}), sort_keys=True)}",
        f"boundary: {payload.get('evidence_boundary')}",
        "",
    ]
    for row in payload.get("selected_rows", []):
        if not isinstance(row, dict):
            continue
        lines.append(
            "- "
            f"{row.get('source_key')} | priority={row.get('extraction_priority')} | "
            f"status={row.get('extraction_status')} | full_text={row.get('full_text_status')} | "
            f"not_extracted_fields={row.get('not_extracted_field_count')}"
        )
        if not list_only:
            lines.extend(
                [
                    f"  title: {row.get('title')}",
                    f"  method_family: {row.get('method_family')}",
                    f"  clusters: {row.get('local_research_clusters')}",
                    f"  next_action: {row.get('next_action')}",
                    f"  forbidden_use: {row.get('forbidden_use')}",
                ]
            )
    missing = payload.get("missing_paths", [])
    if missing:
        lines.append("")
        lines.append("Missing paths:")
        lines.extend(f"- {path}" for path in missing)
    return "\n".join(lines).rstrip() + "\n"


def _json_report(payload: dict[str, Any]) -> str:
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def _counts(values: Any) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        key = str(value).strip() or "unknown"
        counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))


def _priority_rank(priority: str) -> tuple[int, str]:
    priority = priority.strip().upper()
    if priority.startswith("P") and priority[1:].isdigit():
        return (int(priority[1:]), priority)
    return (999, priority)


def _ledger_number(row: dict[str, str]) -> int:
    try:
        return int(row.get("ledger_number", "999999"))
    except ValueError:
        return 999999


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Inspect the direct CaRS/TCRP benchmark-extraction queue without "
            "treating literature rows as extracted benchmark evidence."
        )
    )
    parser.add_argument("--list", action="store_true", help="Emit a concise row inventory.")
    parser.add_argument("--priority", help="Filter by extraction priority, such as P1.")
    parser.add_argument("--source-key", help="Filter by direct source key.")
    parser.add_argument("--root", type=Path, default=ROOT, help="Workspace root.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        protocol = load_protocol(args.root)
        rows = load_template(args.root)
        payload = build_payload(
            args.root,
            protocol,
            rows,
            priority=args.priority,
            source_key=args.source_key,
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    if args.json:
        sys.stdout.write(_json_report(payload))
    else:
        sys.stdout.write(_human_report(payload, list_only=args.list))
    return 1 if payload["missing_paths"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
