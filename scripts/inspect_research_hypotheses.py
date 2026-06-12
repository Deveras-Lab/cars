#!/usr/bin/env python3
"""Inspect the CaRS research-hypothesis registry."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = "experiments/protocols/research_hypothesis_registry_v1.json"

REQUIRED_HYPOTHESIS_FIELDS = {
    "candidate_id",
    "short_name",
    "axis",
    "required_gate",
    "literature_cluster",
    "literature_basis",
    "direct_benchmark_priority",
    "claim_status_before_execution",
    "planned_result_evidence_label",
    "local_hypothesis",
    "representation_or_move",
    "first_local_artifact",
    "required_controls",
    "minimum_local_evidence",
    "failure_mode",
    "next_command",
    "forbidden_claims",
}


def load_protocol(root: Path = ROOT, protocol_path: str = PROTOCOL_PATH) -> dict[str, Any]:
    path = root / protocol_path
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{protocol_path} must contain a JSON object")
    hypotheses = data.get("hypotheses")
    if not isinstance(hypotheses, list) or not hypotheses:
        raise ValueError(f"{protocol_path} must contain a nonempty hypotheses list")
    for index, hypothesis in enumerate(hypotheses, start=1):
        if not isinstance(hypothesis, dict):
            raise ValueError(f"{protocol_path} hypothesis #{index} must be an object")
        missing = sorted(REQUIRED_HYPOTHESIS_FIELDS - set(hypothesis))
        if missing:
            identifier = hypothesis.get("candidate_id", f"#{index}")
            raise ValueError(f"{protocol_path} hypothesis {identifier!r} is missing: {', '.join(missing)}")
    return data


def select_hypotheses(
    protocol: dict[str, Any],
    *,
    axis: str | None = None,
    candidate_id: str | None = None,
    queued_cycle: str | None = None,
    cluster: str | None = None,
) -> list[dict[str, Any]]:
    hypotheses = [
        hypothesis for hypothesis in protocol.get("hypotheses", [])
        if isinstance(hypothesis, dict)
    ]
    selected = hypotheses
    if axis:
        selected = [row for row in selected if str(row.get("axis", "")) == axis]
    if candidate_id:
        selected = [row for row in selected if str(row.get("candidate_id", "")) == candidate_id]
    if queued_cycle:
        selected = [row for row in selected if str(row.get("queued_cycle", "")) == queued_cycle]
    if cluster:
        selected = [row for row in selected if str(row.get("literature_cluster", "")) == cluster]
    if not selected:
        available = _available_filter_values(hypotheses)
        raise ValueError(
            "no hypotheses match the requested filters; "
            f"available axes={available['axes']}, "
            f"candidate_ids={available['candidate_ids']}, "
            f"queued_cycles={available['queued_cycles']}, "
            f"clusters={available['clusters']}"
        )
    return selected


def build_payload(
    root: Path,
    protocol: dict[str, Any],
    *,
    axis: str | None = None,
    candidate_id: str | None = None,
    queued_cycle: str | None = None,
    cluster: str | None = None,
) -> dict[str, Any]:
    selected = select_hypotheses(
        protocol,
        axis=axis,
        candidate_id=candidate_id,
        queued_cycle=queued_cycle,
        cluster=cluster,
    )
    all_hypotheses = [
        hypothesis for hypothesis in protocol.get("hypotheses", [])
        if isinstance(hypothesis, dict)
    ]
    selected_payload = [_hypothesis_payload(row) for row in selected]
    path_status = _path_status(root, protocol, selected_payload)
    return {
        "protocol_label": protocol.get("protocol_label"),
        "status": protocol.get("status"),
        "evidence_label": protocol.get("evidence_label"),
        "work_units_kind": protocol.get("work_units_kind"),
        "purpose": protocol.get("purpose"),
        "validation_track": protocol.get("validation_track", {}),
        "selected_hypothesis_count": len(selected_payload),
        "selected_hypotheses": selected_payload,
        "summary": _summary(all_hypotheses, selected_payload),
        "selection_policy": protocol.get("selection_policy", {}),
        "required_phases": protocol.get("required_phases", []),
        "forbidden_claims": protocol.get("forbidden_claims", []),
        "path_status": path_status,
        "missing_paths": [path for path, exists in path_status.items() if not exists],
        "evidence_boundary": (
            "This registry names hypotheses only. A row remains hypothesis until "
            "the corresponding local protocol, outputs, analysis, tests, and report exist."
        ),
    }


def _hypothesis_payload(row: dict[str, Any]) -> dict[str, Any]:
    queued_cycle = str(row.get("queued_cycle", "")).strip()
    return {
        "candidate_id": row.get("candidate_id"),
        "short_name": row.get("short_name"),
        "axis": row.get("axis"),
        "queued_cycle": queued_cycle,
        "queue_binding": "queued" if queued_cycle else "not_in_immediate_queue",
        "required_gate": row.get("required_gate"),
        "literature_cluster": row.get("literature_cluster"),
        "literature_basis": _string_list(row.get("literature_basis", [])),
        "direct_benchmark_priority": row.get("direct_benchmark_priority"),
        "claim_status_before_execution": row.get("claim_status_before_execution"),
        "planned_result_evidence_label": row.get("planned_result_evidence_label"),
        "local_hypothesis": row.get("local_hypothesis"),
        "representation_or_move": row.get("representation_or_move"),
        "first_local_artifact": row.get("first_local_artifact"),
        "required_controls": _string_list(row.get("required_controls", [])),
        "minimum_local_evidence": _string_list(row.get("minimum_local_evidence", [])),
        "failure_mode": row.get("failure_mode"),
        "next_command": row.get("next_command"),
        "forbidden_claims": _string_list(row.get("forbidden_claims", [])),
    }


def _summary(all_hypotheses: list[dict[str, Any]], selected: list[dict[str, Any]]) -> dict[str, Any]:
    queued_cycle_counts = _counts(_queue_label(row.get("queued_cycle")) for row in all_hypotheses)
    selected_queued_cycle_counts = _counts(_queue_label(row.get("queued_cycle")) for row in selected)
    candidate_ids_by_queued_cycle: dict[str, list[str]] = {}
    for row in all_hypotheses:
        label = _queue_label(row.get("queued_cycle"))
        candidate_ids_by_queued_cycle.setdefault(label, []).append(str(row.get("candidate_id", "")))
    contested_queued_cycles = {
        cycle: sorted(candidate_ids)
        for cycle, candidate_ids in candidate_ids_by_queued_cycle.items()
        if cycle != "not_in_immediate_queue" and len(candidate_ids) > 1
    }
    return {
        "total_hypotheses": len(all_hypotheses),
        "selected_hypotheses": len(selected),
        "by_axis": _counts(str(row.get("axis", "")) for row in all_hypotheses),
        "selected_by_axis": _counts(str(row.get("axis", "")) for row in selected),
        "by_status": _counts(str(row.get("claim_status_before_execution", "")) for row in all_hypotheses),
        "queued_cycle_counts": queued_cycle_counts,
        "selected_queued_cycle_counts": selected_queued_cycle_counts,
        "contested_queued_cycles": contested_queued_cycles,
        "direct_benchmark_priority_counts": _counts(
            str(row.get("direct_benchmark_priority", "")) for row in all_hypotheses
        ),
        "evidence_boundary": "Portfolio counts are planning metadata only; they are not algorithm rankings.",
    }


def _path_status(root: Path, protocol: dict[str, Any], selected: list[dict[str, Any]]) -> dict[str, bool]:
    paths: dict[str, bool] = {
        PROTOCOL_PATH: (root / PROTOCOL_PATH).exists(),
    }
    report = str(protocol.get("report", "")).strip()
    if report:
        paths[report] = (root / report).exists()
    for artifact in protocol.get("evidence_base", []):
        text = str(artifact).strip()
        if text:
            paths[text] = (root / text).exists()
    for row in selected:
        gate = str(row.get("required_gate", "")).strip()
        if gate:
            paths[gate] = (root / gate).exists()
    return paths


def _available_filter_values(hypotheses: list[dict[str, Any]]) -> dict[str, list[str]]:
    return {
        "axes": sorted({str(row.get("axis", "")) for row in hypotheses if row.get("axis")}),
        "candidate_ids": sorted(
            {str(row.get("candidate_id", "")) for row in hypotheses if row.get("candidate_id")}
        ),
        "queued_cycles": sorted(
            {str(row.get("queued_cycle", "")) for row in hypotheses if row.get("queued_cycle")}
        ),
        "clusters": sorted(
            {str(row.get("literature_cluster", "")) for row in hypotheses if row.get("literature_cluster")}
        ),
    }


def _counts(values: Iterable[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        text = value.strip()
        if not text:
            continue
        counts[text] = counts.get(text, 0) + 1
    return dict(sorted(counts.items()))


def _queue_label(value: Any) -> str:
    text = str(value or "").strip()
    return text if text else "not_in_immediate_queue"


def _string_list(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(item) for item in value if isinstance(item, str)]
    return []


def format_human(payload: dict[str, Any], *, list_only: bool = False) -> str:
    validation = payload.get("validation_track", {})
    summary = payload.get("summary", {})
    lines = [
        f"Research hypothesis registry: {payload.get('protocol_label')}",
        f"Status: {payload.get('status')} | evidence: {payload.get('evidence_label')}",
        f"work_units_kind: {payload.get('work_units_kind')}",
        f"Primary validation: {validation.get('primary_track', 'unknown')}",
        f"Euclidean status: {validation.get('euclidean_status', 'unknown')}",
        f"selected_hypothesis_count: {payload.get('selected_hypothesis_count')}",
        f"by_axis: {json.dumps(summary.get('selected_by_axis', {}), sort_keys=True)}",
        f"queued_cycles: {json.dumps(summary.get('selected_queued_cycle_counts', {}), sort_keys=True)}",
        f"boundary: {payload.get('evidence_boundary')}",
        "",
    ]
    contested = summary.get("contested_queued_cycles", {})
    if contested:
        lines.append(f"contested_queued_cycles: {json.dumps(contested, sort_keys=True)}")
        lines.append("")
    if payload.get("missing_paths"):
        lines.append("Missing paths:")
        lines.extend(f"- {path}" for path in payload["missing_paths"])
        lines.append("")
    for row in payload.get("selected_hypotheses", []):
        lines.extend(
            [
                f"{row.get('candidate_id')} | axis={row.get('axis')} | "
                f"queue={row.get('queued_cycle') or 'not_in_immediate_queue'} | "
                f"status={row.get('claim_status_before_execution')}",
                f"  cluster: {row.get('literature_cluster')}",
                f"  gate: {row.get('required_gate')}",
                f"  planned evidence: {row.get('planned_result_evidence_label')}",
                f"  hypothesis: {row.get('local_hypothesis')}",
                f"  next command: {row.get('next_command')}",
            ]
        )
        if not list_only:
            lines.extend(
                [
                    f"  representation or move: {row.get('representation_or_move')}",
                    "  controls: " + ", ".join(row.get("required_controls", [])),
                    "  minimum evidence:",
                ]
            )
            lines.extend(f"    - {item}" for item in row.get("minimum_local_evidence", []))
            lines.append(f"  failure mode: {row.get('failure_mode')}")
            lines.append("  forbidden claims:")
            lines.extend(f"    - {item}" for item in row.get("forbidden_claims", []))
        lines.append("")
    lines.append("Recommended commands:")
    for row in payload.get("selected_hypotheses", []):
        command = str(row.get("next_command", "")).strip()
        if command:
            lines.append(f"- {command}")
    lines.append("- python scripts/inspect_next_session_preflight.py")
    lines.append("- python scripts/validate_reproducibility_hygiene.py --include-csv --json")
    return "\n".join(lines).rstrip() + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Inspect named CaRS research hypotheses before opening a research cycle."
    )
    parser.add_argument("--axis", help="Filter hypotheses by research axis.")
    parser.add_argument("--candidate-id", help="Select one candidate_id.")
    parser.add_argument("--queued-cycle", help="Filter hypotheses by queued cycle label.")
    parser.add_argument("--cluster", help="Filter hypotheses by literature cluster.")
    parser.add_argument("--list", action="store_true", help="Emit a compact human-readable list.")
    parser.add_argument("--root", type=Path, default=ROOT, help="Workspace root.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        protocol = load_protocol(args.root)
        payload = build_payload(
            args.root,
            protocol,
            axis=args.axis,
            candidate_id=args.candidate_id,
            queued_cycle=args.queued_cycle,
            cluster=args.cluster,
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    if args.json:
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    else:
        sys.stdout.write(format_human(payload, list_only=args.list))
    return 1 if payload["missing_paths"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
