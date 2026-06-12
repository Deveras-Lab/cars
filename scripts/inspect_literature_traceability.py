#!/usr/bin/env python3
"""Inspect literature-to-experiment traceability clusters for CaRS cycles."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import re
import shlex
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = "experiments/protocols/literature_to_experiment_traceability_v1.json"
QUEUE_PATH = "experiments/protocols/research_cycle_queue_v1.json"
TRACEABILITY_DOC_PATH = "docs/literature/literature-to-experiment-traceability.md"
METHOD_MATRIX_PATH = "docs/literature/literature-method-matrix.csv"


def load_protocol(root: Path = ROOT, protocol_path: str = PROTOCOL_PATH) -> dict[str, Any]:
    path = root / protocol_path
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{protocol_path} must contain a JSON object")
    clusters = data.get("traceability_clusters")
    if not isinstance(clusters, list):
        raise ValueError(f"{protocol_path} must contain a traceability_clusters list")
    return data


def load_queue(root: Path = ROOT, queue_path: str = QUEUE_PATH) -> dict[str, Any]:
    path = root / queue_path
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{queue_path} must contain a JSON object")
    return data


def load_method_matrix(root: Path = ROOT, matrix_path: str = METHOD_MATRIX_PATH) -> list[dict[str, str]]:
    path = root / matrix_path
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError(f"{matrix_path} must contain at least one row")
    required = {
        "source_key",
        "ledger_number",
        "support_type",
        "method_family",
        "benchmark_detail_status",
        "seed_reporting_status",
        "statistical_testing_status",
        "code_data_availability_status",
        "allowed_use",
        "forbidden_use",
        "extraction_status",
    }
    missing = sorted(required - set(rows[0]))
    if missing:
        raise ValueError(f"{matrix_path} is missing required columns: {', '.join(missing)}")
    return rows


def select_clusters(protocol: dict[str, Any], cluster_name: str | None = None) -> list[dict[str, Any]]:
    clusters = [cluster for cluster in protocol.get("traceability_clusters", []) if isinstance(cluster, dict)]
    if cluster_name is None:
        return clusters
    normalized = _normalize(cluster_name)
    selected = [cluster for cluster in clusters if _normalize(str(cluster.get("cluster", ""))) == normalized]
    if not selected:
        available = ", ".join(str(cluster.get("cluster", "")) for cluster in clusters)
        raise ValueError(f"unknown literature cluster {cluster_name!r}; available clusters: {available}")
    return selected


def build_payload(
    root: Path,
    protocol: dict[str, Any],
    clusters: list[dict[str, Any]],
    *,
    queue: dict[str, Any] | None = None,
) -> dict[str, Any]:
    queue = queue if queue is not None else load_queue(root)
    method_matrix = load_method_matrix(root)
    method_lookup = {
        str(row.get("source_key", "")).strip(): row
        for row in method_matrix
        if str(row.get("source_key", "")).strip()
    }
    selected = [_cluster_payload(root, protocol, queue, cluster, method_lookup) for cluster in clusters]
    path_status = _path_status(root, selected)
    return {
        "protocol_label": protocol.get("protocol_label"),
        "status": protocol.get("status"),
        "evidence_label": protocol.get("evidence_label"),
        "review_boundary": protocol.get("purpose"),
        "validation_track": protocol.get("validation_track", {}),
        "selected_cluster_count": len(selected),
        "selected_clusters": selected,
        "portfolio_summary": _portfolio_summary(selected),
        "method_matrix_summary": _method_matrix_summary(selected, method_matrix),
        "forbidden_claims": protocol.get("forbidden_claims", []),
        "path_status": path_status,
        "missing_paths": [path for path, exists in path_status.items() if not exists],
    }


def _cluster_payload(
    root: Path,
    protocol: dict[str, Any],
    queue: dict[str, Any],
    cluster: dict[str, Any],
    method_lookup: dict[str, dict[str, str]],
) -> dict[str, Any]:
    cluster_name = str(cluster.get("cluster", "")).strip()
    queued_cycle = _queued_cycle(queue, str(cluster.get("queued_cycle", "")).strip())
    axis = str(cluster.get("recommended_axis", "")).strip()
    cycle_label = str(cluster.get("queued_cycle", "")).strip() or f"literature-{_slug(cluster_name)}"
    queue_date = str(queue.get("date", "") or protocol.get("date", "")).strip()
    record_command = _record_command(cycle_label, axis, queue_date)
    gate = str(cluster.get("gate", "")).strip()
    start_commands = _start_commands(cluster_name, gate, record_command, queued_cycle)
    return {
        "cluster": cluster_name,
        "literature_basis": _string_values(cluster.get("literature_basis", [])),
        "literature_basis_details": _literature_basis_details(cluster.get("literature_basis", [])),
        "method_matrix_entries": _method_matrix_entries(cluster.get("literature_basis", []), method_lookup),
        "recommended_axis": axis,
        "gate": gate,
        "queued_cycle": str(cluster.get("queued_cycle", "")).strip(),
        "queue_binding": _queue_binding(cluster, queued_cycle),
        "queued_starter_record": str(queued_cycle.get("starter_record", "")).strip() if queued_cycle else "",
        "local_hypothesis": str(cluster.get("local_hypothesis", "")).strip(),
        "first_local_artifact": str(cluster.get("first_local_artifact", "")).strip(),
        "required_controls": _string_values(cluster.get("required_controls", [])),
        "control_requirements": _control_requirements(cluster.get("required_controls", [])),
        "minimum_evidence_before_interpretation": _string_values(
            cluster.get("minimum_evidence_before_interpretation", [])
        ),
        "claim_status_before_execution": str(cluster.get("claim_status_before_execution", "")).strip(),
        "promotion_boundary": str(cluster.get("promotion_boundary", "")).strip(),
        "promotion_requirements": _promotion_requirements(axis),
        "record_command": record_command,
        "start_commands": start_commands,
    }


def _literature_basis_details(value: Any) -> list[dict[str, str]]:
    details: list[dict[str, str]] = []
    for source in _string_values(value):
        match = re.match(r"^(direct|adjacent)_source_(\d+)$", source)
        if not match:
            details.append(
                {
                    "source_id": source,
                    "support_type": "unclassified",
                    "allowed_use": "planning context only",
                    "forbidden_use": "performance or reproduction claim without local evidence",
                }
            )
            continue
        support_prefix, source_number = match.groups()
        if support_prefix == "direct":
            details.append(
                {
                    "source_id": source,
                    "ledger_number": source_number,
                    "support_type": "direct_cars_tcrp_or_variant",
                    "allowed_use": "CaRS/TCRP-specific hypothesis motivation",
                    "forbidden_use": "performance claim on the SBPO 2025 variant without matching local evidence",
                }
            )
        else:
            details.append(
                {
                    "source_id": source,
                    "ledger_number": source_number,
                    "support_type": "adjacent_method_or_foundation",
                    "allowed_use": "method vocabulary or design pattern only",
                    "forbidden_use": "direct CaRS/TCRP performance evidence or SBPO reproduction evidence",
                }
            )
    return details


def _control_requirements(value: Any) -> list[dict[str, Any]]:
    requirements: list[dict[str, Any]] = []
    for control in _string_values(value):
        normalized = control.lower()
        label = control
        condition = ""
        required = True
        source_registry = "baseline_manifest.control_registry"
        if " where " in normalized:
            before, _separator, after = control.partition(" where ")
            label = before.strip()
            condition = "where " + after.strip()
            required = False
        elif "current" in normalized or "frozen" in normalized or "before" in normalized:
            label = ""
            condition = control
            source_registry = "cycle_record_required_justification"
        elif control == "local_search_no_new_move_control":
            source_registry = "local_search_move_ablation_gate"

        requirements.append(
            {
                "label": label,
                "source_registry": source_registry,
                "required": required,
                "condition": condition,
                "scope": "cluster-specific control; verify in the research-cycle record before execution",
            }
        )
    return requirements


def _queue_binding(cluster: dict[str, Any], queued_cycle: dict[str, Any] | None) -> dict[str, str]:
    queued_label = str(cluster.get("queued_cycle", "")).strip()
    if queued_cycle:
        return {
            "status": "queued",
            "queued_cycle": queued_label,
            "starter_record": str(queued_cycle.get("starter_record", "")).strip(),
            "not_queued_reason": "",
        }
    return {
        "status": "not_in_immediate_queue",
        "queued_cycle": "",
        "starter_record": "",
        "not_queued_reason": (
            "This literature cluster is not one of the immediate queued starter cycles; "
            "create a research-cycle record from its axis and gate before implementation."
        ),
    }


def _promotion_requirements(axis: str) -> dict[str, Any]:
    common = {
        "required_commands": [
            "create or update a research-cycle record",
            "run research-cycle execution-readiness preflight",
            "run focused tests",
            "run reproducibility hygiene validator",
        ],
        "exact_reference_policy": (
            "use non-Euclidean explicit-matrix instances first; keep exact references "
            "enabled where feasible; do not report exact gaps from heuristic-only evidence"
        ),
        "report_path_policy": "write a docs/reproducibility/ report before interpreting results",
    }
    if axis == "problem_variations":
        return {
            **common,
            "required_output_kinds": [
                "theory document",
                "parser/evaluator tests if syntax or semantics change",
                "exact-anchor raw and summary outputs when feasible",
                "heuristic outputs only after exact anchors",
            ],
            "allowed_result_labels": [
                "diagnostic_evidence",
                "new_variant_model_scaffold",
                "new_variant_exact_result",
                "new_variant_heuristic_result",
            ],
        }
    if axis == "local_search":
        return {
            **common,
            "required_output_kinds": [
                "toy-instance unit tests",
                "raw runs",
                "by-instance output",
                "summary output",
                "pairwise output when controlled",
            ],
            "allowed_result_labels": ["diagnostic_evidence", "new_heuristic_result"],
        }
    return {
        **common,
        "required_output_kinds": [
            "raw runs",
            "by-instance output",
            "summary output",
            "pairwise output when controlled",
        ],
        "allowed_result_labels": ["diagnostic_evidence", "new_heuristic_result"],
    }


def _start_commands(
    cluster_name: str,
    gate: str,
    record_command: str,
    queued_cycle: dict[str, Any] | None,
) -> list[str]:
    commands = [
        "git status --short",
        f"sed -n '1,220p' {TRACEABILITY_DOC_PATH}",
        f"python scripts/inspect_literature_traceability.py --cluster {shlex.quote(cluster_name)}",
    ]
    if record_command:
        commands.append(record_command)
    if gate:
        commands.append(f"sed -n '1,220p' {gate}")
    if queued_cycle:
        label = str(queued_cycle.get("cycle_label", "")).strip()
        if label:
            commands.append(f"python scripts/inspect_research_cycle_queue.py --cycle-label {label}")
        starter = str(queued_cycle.get("starter_record", "")).strip()
        if starter:
            commands.append(f"python scripts/check_research_cycle_readiness.py {starter}")
    commands.append("python scripts/validate_reproducibility_hygiene.py --include-csv --json")
    return commands


def _record_command(cycle_label: str, axis: str, date_text: str) -> str:
    if not cycle_label or not axis:
        return ""
    parts = [
        "python",
        "scripts/create_research_cycle_record.py",
        "--cycle-label",
        cycle_label,
        "--axis",
        axis,
    ]
    if date_text:
        parts.extend(["--date", date_text])
    parts.append("--dry-run")
    return " ".join(parts)


def _queued_cycle(queue: dict[str, Any], cycle_label: str) -> dict[str, Any] | None:
    if not cycle_label:
        return None
    for cycle in queue.get("queued_cycles", []):
        if isinstance(cycle, dict) and str(cycle.get("cycle_label", "")) == cycle_label:
            return cycle
    return None


def _path_status(root: Path, selected_clusters: list[dict[str, Any]]) -> dict[str, bool]:
    paths = [PROTOCOL_PATH, TRACEABILITY_DOC_PATH, METHOD_MATRIX_PATH, QUEUE_PATH]
    for cluster in selected_clusters:
        for key in ("gate", "queued_starter_record"):
            value = str(cluster.get(key, "")).strip()
            if value:
                paths.append(value)
    return {path: (root / path).exists() for path in dict.fromkeys(paths)}


def _method_matrix_entries(value: Any, method_lookup: dict[str, dict[str, str]]) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for source_key in _string_values(value):
        row = method_lookup.get(source_key)
        if not row:
            entries.append(
                {
                    "source_key": source_key,
                    "status": "missing_from_method_matrix",
                    "method_family": "",
                    "support_type": "",
                    "extraction_status": "",
                    "allowed_use": "",
                    "forbidden_use": "",
                }
            )
            continue
        entries.append(
            {
                "source_key": source_key,
                "status": "available",
                "method_family": str(row.get("method_family", "")).strip(),
                "support_type": str(row.get("support_type", "")).strip(),
                "extraction_status": str(row.get("extraction_status", "")).strip(),
                "benchmark_detail_status": str(row.get("benchmark_detail_status", "")).strip(),
                "allowed_use": str(row.get("allowed_use", "")).strip(),
                "forbidden_use": str(row.get("forbidden_use", "")).strip(),
            }
        )
    return entries


def _portfolio_summary(selected_clusters: list[dict[str, Any]]) -> dict[str, Any]:
    by_axis: dict[str, int] = {}
    binding_counts: dict[str, int] = {}
    clusters_by_queued_cycle: dict[str, list[str]] = {}
    nonqueued_clusters: list[str] = []
    for cluster in selected_clusters:
        cluster_name = str(cluster.get("cluster", "")).strip()
        axis = str(cluster.get("recommended_axis", "")).strip() or "unknown"
        by_axis[axis] = by_axis.get(axis, 0) + 1
        binding = cluster.get("queue_binding", {})
        binding_status = ""
        queued_cycle = ""
        if isinstance(binding, dict):
            binding_status = str(binding.get("status", "")).strip()
            queued_cycle = str(binding.get("queued_cycle", "")).strip()
        binding_status = binding_status or "unknown"
        binding_counts[binding_status] = binding_counts.get(binding_status, 0) + 1
        if queued_cycle:
            clusters_by_queued_cycle.setdefault(queued_cycle, []).append(cluster_name)
        elif cluster_name:
            nonqueued_clusters.append(cluster_name)

    contested_cycles = {
        cycle: clusters
        for cycle, clusters in clusters_by_queued_cycle.items()
        if len(clusters) > 1
    }
    return {
        "total_clusters": len(selected_clusters),
        "by_axis": dict(sorted(by_axis.items())),
        "queue_binding_counts": dict(sorted(binding_counts.items())),
        "clusters_by_queued_cycle": dict(sorted(clusters_by_queued_cycle.items())),
        "nonqueued_clusters": sorted(nonqueued_clusters),
        "contested_queued_cycles": contested_cycles,
        "cycle_selection_warning": (
            "Multiple literature clusters map to at least one queued cycle; choose one hypothesis "
            "and one research-cycle record before execution."
            if contested_cycles else ""
        ),
        "evidence_boundary": (
            "Portfolio counts are planning metadata only; every selected cluster remains a hypothesis "
            "until local commands, outputs, tests, and reports exist."
        ),
    }


def _method_matrix_summary(
    selected_clusters: list[dict[str, Any]],
    method_matrix: list[dict[str, str]],
) -> dict[str, Any]:
    selected_source_keys = sorted(
        {
            source_key
            for cluster in selected_clusters
            for source_key in _string_values(cluster.get("literature_basis", []))
        }
    )
    selected_rows = [
        row for row in method_matrix
        if str(row.get("source_key", "")).strip() in selected_source_keys
    ]
    support_counts: dict[str, int] = {}
    for row in method_matrix:
        support = str(row.get("support_type", "")).strip() or "unknown"
        support_counts[support] = support_counts.get(support, 0) + 1
    extraction_counts: dict[str, int] = {}
    for row in selected_rows:
        extraction = str(row.get("extraction_status", "")).strip() or "unknown"
        extraction_counts[extraction] = extraction_counts.get(extraction, 0) + 1
    method_families = sorted(
        {
            str(row.get("method_family", "")).strip()
            for row in selected_rows
            if str(row.get("method_family", "")).strip()
        }
    )
    not_extracted_columns = [
        "benchmark_detail_status",
        "seed_reporting_status",
        "statistical_testing_status",
        "code_data_availability_status",
    ]
    not_extracted_cells = sum(
        1
        for row in selected_rows
        for column in not_extracted_columns
        if "not_extracted" in str(row.get(column, "")).strip()
    )
    return {
        "path": METHOD_MATRIX_PATH,
        "row_count": len(method_matrix),
        "support_type_counts": dict(sorted(support_counts.items())),
        "selected_source_count": len(selected_source_keys),
        "selected_source_keys": selected_source_keys,
        "selected_method_families": method_families,
        "selected_extraction_status_counts": dict(sorted(extraction_counts.items())),
        "selected_not_extracted_field_count": not_extracted_cells,
        "evidence_boundary": (
            "The method matrix is a ledger-level extraction. Benchmark, seed, statistical, "
            "code, and data-availability details remain not_extracted unless paper-level "
            "extractions or explicit local artifacts support them."
        ),
    }


def _human_report(payload: dict[str, Any]) -> str:
    lines = [
        f"protocol: {payload.get('protocol_label')}",
        f"evidence_label: {payload.get('evidence_label')}",
        f"selected_cluster_count: {payload.get('selected_cluster_count')}",
        "",
    ]
    portfolio = payload.get("portfolio_summary", {})
    if isinstance(portfolio, dict):
        lines.extend(
            [
                "Portfolio summary:",
                f"  by axis: {json.dumps(portfolio.get('by_axis', {}), sort_keys=True)}",
                f"  queue bindings: {json.dumps(portfolio.get('queue_binding_counts', {}), sort_keys=True)}",
                f"  nonqueued clusters: {_join(portfolio.get('nonqueued_clusters', []))}",
            ]
        )
        warning = str(portfolio.get("cycle_selection_warning", "")).strip()
        if warning:
            lines.append(f"  warning: {warning}")
        lines.append("")
    method_matrix = payload.get("method_matrix_summary", {})
    if isinstance(method_matrix, dict):
        lines.extend(
            [
                "Method matrix summary:",
                f"  path: {method_matrix.get('path')}",
                f"  rows: {method_matrix.get('row_count')}",
                f"  selected sources: {method_matrix.get('selected_source_count')}",
                f"  selected methods: {_join(method_matrix.get('selected_method_families', []))}",
                f"  boundary: {method_matrix.get('evidence_boundary')}",
                "",
            ]
        )
    for cluster in payload.get("selected_clusters", []):
        if not isinstance(cluster, dict):
            continue
        lines.extend(
            [
                f"Cluster: {cluster.get('cluster')}",
                f"  axis: {cluster.get('recommended_axis')}",
                f"  claim status before execution: {cluster.get('claim_status_before_execution')}",
                f"  gate: {cluster.get('gate')}",
                f"  queued cycle: {cluster.get('queued_cycle') or 'none'}",
                f"  queue binding: {cluster.get('queue_binding', {}).get('status')}",
                f"  first artifact: {cluster.get('first_local_artifact')}",
                f"  hypothesis: {cluster.get('local_hypothesis')}",
                f"  required controls: {_join(cluster.get('required_controls', []))}",
                "  literature support:",
            ]
        )
        for item in cluster.get("literature_basis_details", []):
            if isinstance(item, dict):
                lines.append(
                    "    - "
                    f"{item.get('source_id')}: {item.get('support_type')}; "
                    f"allowed={item.get('allowed_use')}"
                )
        matrix_entries = [
            item for item in cluster.get("method_matrix_entries", [])
            if isinstance(item, dict)
        ]
        if matrix_entries:
            lines.append("  method matrix entries:")
            for item in matrix_entries:
                lines.append(
                    "    - "
                    f"{item.get('source_key')}: {item.get('method_family')}; "
                    f"extraction={item.get('extraction_status')}"
                )
        lines.extend(
            [
                "  control requirements:",
            ]
        )
        for item in cluster.get("control_requirements", []):
            if isinstance(item, dict):
                label = item.get("label") or item.get("condition")
                lines.append(
                    "    - "
                    f"{label}; source={item.get('source_registry')}; "
                    f"required={item.get('required')}"
                )
        lines.extend(
            [
                "  minimum evidence:",
            ]
        )
        for item in _string_values(cluster.get("minimum_evidence_before_interpretation", [])):
            lines.append(f"    - {item}")
        lines.extend(
            [
                f"  promotion boundary: {cluster.get('promotion_boundary')}",
                f"  allowed result labels: {_join(cluster.get('promotion_requirements', {}).get('allowed_result_labels', []))}",
                f"  record command: {cluster.get('record_command')}",
                "  start commands:",
            ]
        )
        for command in _string_values(cluster.get("start_commands", [])):
            lines.append(f"    - {command}")
        lines.append("")
    missing_paths = payload.get("missing_paths", [])
    if missing_paths:
        lines.append("Missing paths:")
        for path in _string_values(missing_paths):
            lines.append(f"  - {path}")
    return "\n".join(lines).rstrip() + "\n"


def _json_report(payload: dict[str, Any]) -> str:
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def _list_report(payload: dict[str, Any]) -> str:
    lines = ["Literature clusters:"]
    for cluster in payload.get("selected_clusters", []):
        if not isinstance(cluster, dict):
            continue
        queue_status = cluster.get("queue_binding", {}).get("status")
        lines.append(
            "- "
            f"{cluster.get('cluster')} | axis={cluster.get('recommended_axis')} | "
            f"queue={queue_status} | gate={cluster.get('gate')}"
        )
    portfolio = payload.get("portfolio_summary", {})
    if isinstance(portfolio, dict):
        lines.extend(
            [
                "",
                f"Summary by axis: {json.dumps(portfolio.get('by_axis', {}), sort_keys=True)}",
                f"Queue bindings: {json.dumps(portfolio.get('queue_binding_counts', {}), sort_keys=True)}",
            ]
        )
        warning = str(portfolio.get("cycle_selection_warning", "")).strip()
        if warning:
            lines.append(f"Warning: {warning}")
    method_matrix = payload.get("method_matrix_summary", {})
    if isinstance(method_matrix, dict):
        lines.extend(
            [
                f"Method matrix: {method_matrix.get('row_count')} rows | "
                f"selected_sources={method_matrix.get('selected_source_count')}",
                f"Method matrix boundary: {method_matrix.get('evidence_boundary')}",
            ]
        )
    return "\n".join(lines) + "\n"


def _join(values: Any) -> str:
    items = _string_values(values)
    return ", ".join(items) if items else "none"


def _string_values(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        output: list[str] = []
        for item in value:
            output.extend(_string_values(item))
        return output
    return []


def _normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "cluster"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Inspect the local literature-to-experiment traceability protocol "
            "without treating literature support as performance evidence."
        )
    )
    parser.add_argument("--list", action="store_true", help="List all literature clusters concisely.")
    parser.add_argument("--cluster", help="Exact literature cluster name to inspect.")
    parser.add_argument("--root", type=Path, default=ROOT, help="Workspace root.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.list and args.cluster:
        sys.stderr.write("error: --list cannot be combined with --cluster\n")
        return 2
    try:
        protocol = load_protocol(args.root)
        clusters = select_clusters(protocol, None if args.list else args.cluster)
        payload = build_payload(args.root, protocol, clusters)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    if args.json:
        sys.stdout.write(_json_report(payload))
    elif args.list:
        sys.stdout.write(_list_report(payload))
    else:
        sys.stdout.write(_human_report(payload))
    return 1 if payload["missing_paths"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
