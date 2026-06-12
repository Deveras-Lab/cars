#!/usr/bin/env python3
"""Aggregate the CaRS next-session planning state into one preflight report."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shlex
import sys
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import check_research_cycle_readiness as record_readiness
import inspect_direct_benchmark_extraction as direct_benchmark_extraction
import inspect_literature_traceability as literature_traceability
import inspect_research_hypotheses as research_hypotheses
import inspect_research_cycle_queue as queue_inspector


ROOT = Path(__file__).resolve().parents[1]
READINESS_MANIFEST_PATH = "experiments/protocols/research_platform_readiness_v1.json"


def load_readiness_manifest(root: Path = ROOT) -> dict[str, Any]:
    path = root / READINESS_MANIFEST_PATH
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{READINESS_MANIFEST_PATH} must contain a JSON object")
    return data


def build_payload(
    root: Path,
    *,
    axis: str | None = None,
    cycle_label: str | None = None,
    literature_cluster: str | None = None,
    candidate_id: str | None = None,
    candidate_algorithm: str | None = None,
    candidate_config: str | None = None,
) -> dict[str, Any]:
    if bool(candidate_algorithm) != bool(candidate_config):
        raise ValueError("candidate_algorithm and candidate_config must be provided together")
    root = root.resolve()
    readiness = load_readiness_manifest(root)
    queue = queue_inspector.load_queue(root)
    hypothesis_protocol = research_hypotheses.load_protocol(root)
    candidate_row = None
    if candidate_id:
        candidate_row = _candidate_row(
            hypothesis_protocol,
            candidate_id=candidate_id,
            axis=axis,
            cycle_label=cycle_label,
            literature_cluster=literature_cluster,
        )
    if candidate_row:
        axis = axis or str(candidate_row.get("axis", "")).strip() or None
        cycle_label = cycle_label or str(candidate_row.get("queued_cycle", "")).strip() or None
        literature_cluster = (
            literature_cluster
            or str(candidate_row.get("literature_cluster", "")).strip()
            or None
        )
    literature_protocol = literature_traceability.load_protocol(root)
    literature_clusters = literature_traceability.select_clusters(literature_protocol, literature_cluster)
    if literature_cluster and not candidate_row and not axis and not cycle_label and len(literature_clusters) == 1:
        cluster = literature_clusters[0]
        inferred_cycle = str(cluster.get("queued_cycle", "")).strip()
        if inferred_cycle:
            cycle_label = inferred_cycle
        else:
            axis = str(cluster.get("recommended_axis", "")).strip() or None
    cycles = queue_inspector.select_cycles(
        queue,
        axis=axis,
        cycle_label=cycle_label,
        next_only=not axis and not cycle_label,
    )
    if not candidate_id:
        candidate_id = _selected_record_candidate_id(root, cycles)
        if candidate_id:
            candidate_row = _candidate_row(
                hypothesis_protocol,
                candidate_id=candidate_id,
                axis=axis,
                cycle_label=cycle_label,
                literature_cluster=literature_cluster,
            )
            axis = axis or str(candidate_row.get("axis", "")).strip() or None
            cycle_label = cycle_label or str(candidate_row.get("queued_cycle", "")).strip() or None
            literature_cluster = (
                literature_cluster
                or str(candidate_row.get("literature_cluster", "")).strip()
                or None
            )
            literature_clusters = literature_traceability.select_clusters(literature_protocol, literature_cluster)
    queue_payload = queue_inspector.build_payload(
        root,
        queue,
        cycles,
        candidate_algorithm=candidate_algorithm,
        candidate_config=candidate_config,
    )

    literature_payload = literature_traceability.build_payload(
        root,
        literature_protocol,
        literature_clusters,
        queue=queue,
    )
    direct_benchmark_protocol = direct_benchmark_extraction.load_protocol(root)
    direct_benchmark_rows = direct_benchmark_extraction.load_template(root)
    direct_benchmark_payload = direct_benchmark_extraction.build_payload(
        root,
        direct_benchmark_protocol,
        direct_benchmark_rows,
    )
    hypothesis_queued_cycle = cycle_label
    if not hypothesis_queued_cycle and not axis and not literature_cluster and cycles:
        hypothesis_queued_cycle = str(cycles[0].get("cycle_label", "")).strip() or None
    hypothesis_payload = research_hypotheses.build_payload(
        root,
        hypothesis_protocol,
        axis=axis,
        candidate_id=candidate_id,
        queued_cycle=hypothesis_queued_cycle,
        cluster=literature_cluster,
    )

    cycle_readiness = [_cycle_readiness(root, cycle) for cycle in cycles]
    path_status = _merged_path_status(
        root,
        readiness,
        queue_payload,
        literature_payload,
        direct_benchmark_payload,
        hypothesis_payload,
        cycle_readiness,
    )
    next_commands = _next_commands(
        queue_payload,
        cycle_readiness,
        literature_cluster,
        axis=axis,
        cycle_label=cycle_label,
        candidate_id=candidate_id,
        candidate_algorithm=candidate_algorithm,
        candidate_config=candidate_config,
    )
    status = _overall_status(path_status, cycle_readiness)
    command_catalog = _command_catalog(
        queue_payload,
        cycle_readiness,
        literature_cluster,
        axis=axis,
        cycle_label=cycle_label,
        candidate_id=candidate_id,
        candidate_algorithm=candidate_algorithm,
        candidate_config=candidate_config,
    )
    return {
        "preflight_version": "research_start_preflight_v1",
        "protocol_label": "next_session_preflight_v1",
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "status": status,
        "evidence_label": "diagnostic_evidence",
        "purpose": (
            "Start-of-session orientation only; this report does not execute experiments "
            "or promote any heuristic, variation, or reproduction claim."
        ),
        "evidence_scope": _evidence_scope(
            readiness,
            queue_payload,
            literature_payload,
            direct_benchmark_payload,
            hypothesis_payload,
            cycle_readiness,
        ),
        "scientific_boundary": _scientific_boundary(readiness),
        "readiness_summary": _readiness_summary(readiness),
        "selected_candidate": _selected_candidate(candidate_row),
        "queue_summary": _queue_summary(queue_payload, candidate_id=candidate_id),
        "record_readiness": _record_readiness_block(cycle_readiness),
        "cycle_readiness": cycle_readiness,
        "literature_summary": _literature_summary(literature_payload),
        "direct_benchmark_summary": _direct_benchmark_summary(direct_benchmark_payload),
        "hypothesis_summary": _hypothesis_summary(hypothesis_payload),
        "commands": command_catalog,
        "next_commands": next_commands,
        "path_status": path_status,
        "missing_paths": [path for path, exists in path_status.items() if not exists],
        "uncertainty": _uncertainty(status, cycle_readiness),
        "anti_claims": readiness.get("anti_claims", []),
    }


def _candidate_row(
    protocol: dict[str, Any],
    *,
    candidate_id: str | None,
    axis: str | None,
    cycle_label: str | None,
    literature_cluster: str | None,
) -> dict[str, Any] | None:
    if not candidate_id:
        return None
    rows = research_hypotheses.select_hypotheses(protocol, candidate_id=candidate_id)
    if len(rows) != 1:
        raise ValueError(f"candidate_id must select exactly one hypothesis: {candidate_id}")
    row = rows[0]
    row_axis = str(row.get("axis", "")).strip()
    row_cycle = str(row.get("queued_cycle", "")).strip()
    row_cluster = str(row.get("literature_cluster", "")).strip()
    if axis and row_axis and axis != row_axis:
        raise ValueError(f"candidate_id {candidate_id!r} belongs to axis {row_axis!r}, not {axis!r}")
    if cycle_label and row_cycle and cycle_label != row_cycle:
        raise ValueError(
            f"candidate_id {candidate_id!r} is queued for {row_cycle!r}, not {cycle_label!r}"
        )
    if literature_cluster and row_cluster and literature_cluster != row_cluster:
        raise ValueError(
            f"candidate_id {candidate_id!r} belongs to literature cluster {row_cluster!r}, "
            f"not {literature_cluster!r}"
        )
    return row


def _selected_candidate(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if not row:
        return None
    return {
        "candidate_id": row.get("candidate_id"),
        "short_name": row.get("short_name"),
        "axis": row.get("axis"),
        "queued_cycle": row.get("queued_cycle"),
        "literature_cluster": row.get("literature_cluster"),
        "required_gate": row.get("required_gate"),
        "planned_result_evidence_label": row.get("planned_result_evidence_label"),
        "claim_status_before_execution": row.get("claim_status_before_execution"),
        "next_command": row.get("next_command"),
    }


def _record_command_with_candidate(command: str, candidate_id: str | None) -> str:
    command = str(command or "").strip()
    if not command or not candidate_id:
        return command
    if " --candidate-id " in f" {command} ":
        return command
    return f"{command} --candidate-id {shlex.quote(candidate_id)}"


def _selected_record_candidate_id(root: Path, cycles: list[dict[str, Any]]) -> str | None:
    if len(cycles) != 1:
        return None
    starter = str(cycles[0].get("starter_record", "")).strip()
    if not starter:
        return None
    try:
        lines = (root / starter).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        if not line.startswith("- `candidate_id`"):
            continue
        candidate_id = line.partition(":")[2].strip()
        if (
            not candidate_id
            or candidate_id.lower().startswith("tbd")
            or candidate_id == "not_applicable_infrastructure_cycle"
        ):
            return None
        return candidate_id
    return None


def _cycle_readiness(root: Path, cycle: dict[str, Any]) -> dict[str, Any]:
    starter = str(cycle.get("starter_record", "")).strip()
    if not starter:
        return {
            "cycle_label": cycle.get("cycle_label"),
            "axis": cycle.get("axis"),
            "starter_record": "",
            "status": "missing_starter_record_field",
            "issue_count": 1,
            "top_issues": [{"field": "starter_record", "message": "queued cycle has no starter record"}],
        }
    record_path = root / starter
    issues = record_readiness.check_record(record_path, root=root)
    return {
        "cycle_label": cycle.get("cycle_label"),
        "axis": cycle.get("axis"),
        "starter_record": starter,
        "record": starter,
        "status": "ready" if not issues else "not_ready",
        "issue_count": len(issues),
        "issues": [
            {"field": issue.field, "message": issue.message, "value": issue.value}
            for issue in issues
        ],
        "top_issues": [
            {"field": issue.field, "message": issue.message}
            for issue in issues[:5]
        ],
    }


def _scientific_boundary(readiness: dict[str, Any]) -> dict[str, Any]:
    benchmark_framing = readiness.get("benchmark_framing", {})
    if not isinstance(benchmark_framing, dict):
        benchmark_framing = {}
    tracks = {
        str(track.get("track", "")): track
        for track in readiness.get("scientific_tracks", [])
        if isinstance(track, dict)
    }
    non_euclidean = tracks.get("sbpo_noneuclidean_explicit_matrix", {})
    euclidean = tracks.get("sbpo_euclidean_euc2d_vector", {})
    return {
        "benchmark_framing": {
            "status": benchmark_framing.get("status"),
            "framing_report": benchmark_framing.get("framing_report"),
            "decision": benchmark_framing.get("decision"),
            "allowed_global_claim": benchmark_framing.get("allowed_global_claim"),
            "forbidden_global_claims": benchmark_framing.get("forbidden_global_claims", []),
            "non_equivalence_reasons": benchmark_framing.get("non_equivalence_reasons", []),
        },
        "primary_validation": {
            "track": non_euclidean.get("track"),
            "status": non_euclidean.get("status"),
            "allowed_claim": non_euclidean.get("allowed_claim"),
            "limits": non_euclidean.get("limits", []),
        },
        "euclidean_boundary": {
            "track": euclidean.get("track"),
            "status": euclidean.get("status"),
            "allowed_claim": euclidean.get("allowed_claim"),
            "paper_equivalence_requires": [
                "original EUC_2D/VECTOR generator or conversion formula",
                "original GLPK files",
                "author confirmation or primary-source evidence",
            ],
            "anti_claims": [
                "Do not claim Euclidean reproduction is complete.",
                "Do not interpret local Euclidean costs below paper values as paper-instance improvements.",
            ],
            "limits": euclidean.get("limits", []),
        },
    }


def _readiness_summary(readiness: dict[str, Any]) -> dict[str, Any]:
    benchmark_framing = readiness.get("benchmark_framing", {})
    if not isinstance(benchmark_framing, dict):
        benchmark_framing = {}
    tracks = {
        str(track.get("track", "")): track
        for track in readiness.get("scientific_tracks", [])
        if isinstance(track, dict)
    }
    axes = {
        str(axis.get("axis", "")): axis.get("readiness")
        for axis in readiness.get("research_axes", [])
        if isinstance(axis, dict)
    }
    return {
        "overall_assessment": readiness.get("overall_assessment"),
        "evidence_label": readiness.get("evidence_label"),
        "benchmark_framing_status": benchmark_framing.get("status"),
        "benchmark_framing_report": benchmark_framing.get("framing_report"),
        "noneuclidean_track_status": tracks.get("sbpo_noneuclidean_explicit_matrix", {}).get("status"),
        "euclidean_track_status": tracks.get("sbpo_euclidean_euc2d_vector", {}).get("status"),
        "euclidean_limits": tracks.get("sbpo_euclidean_euc2d_vector", {}).get("limits", []),
        "research_axes": axes,
        "minimum_next_session_gates": readiness.get("minimum_next_session_gates", []),
    }


def _record_readiness_block(cycle_readiness: list[dict[str, Any]]) -> dict[str, Any]:
    if len(cycle_readiness) == 1:
        return cycle_readiness[0]
    return {
        "status": "multiple_records",
        "record_count": len(cycle_readiness),
        "records": cycle_readiness,
    }


def _queue_summary(queue_payload: dict[str, Any], *, candidate_id: str | None = None) -> dict[str, Any]:
    cycles = queue_payload.get("selected_cycles", [])
    selected = []
    for cycle in cycles:
        if not isinstance(cycle, dict):
            continue
        record_command = _record_command_with_candidate(
            str(cycle.get("record_command", "")),
            candidate_id,
        )
        selected.append(
            {
                "priority": cycle.get("priority"),
                "cycle_label": cycle.get("cycle_label"),
                "axis": cycle.get("axis"),
                "required_gate": cycle.get("required_gate"),
                "planned_evidence_label": cycle.get("planned_evidence_label"),
                "record_command": record_command,
                "candidate_command_hint": cycle.get("candidate_command_hint"),
            }
        )
    control_summary = queue_payload.get("baseline_control_summary", {})
    return {
        "queue_protocol": queue_payload.get("protocol_label"),
        "selection_rule": queue_payload.get("selection_rule"),
        "baseline_manifest": queue_payload.get("baseline_manifest"),
        "baseline_controls_status": control_summary.get("status") if isinstance(control_summary, dict) else None,
        "selected_cycle_count": queue_payload.get("selected_cycle_count"),
        "selected_cycles": selected,
        "do_not_skip": queue_payload.get("do_not_skip", []),
        "forbidden_claims": queue_payload.get("queue_forbidden_claims", []),
    }


def _evidence_scope(
    readiness: dict[str, Any],
    queue_payload: dict[str, Any],
    literature_payload: dict[str, Any],
    direct_benchmark_payload: dict[str, Any],
    hypothesis_payload: dict[str, Any],
    cycle_readiness: list[dict[str, Any]],
) -> dict[str, Any]:
    files = [
        READINESS_MANIFEST_PATH,
        str(readiness.get("report", "")),
        str(queue_payload.get("baseline_manifest", "")),
    ]
    benchmark_framing = readiness.get("benchmark_framing", {})
    if isinstance(benchmark_framing, dict):
        files.append(str(benchmark_framing.get("framing_report", "")))
    files.extend(str(path) for path in readiness.get("core_protocols", []))
    files.extend(str(path) for path in queue_payload.get("path_status", {}))
    files.extend(str(path) for path in literature_payload.get("path_status", {}))
    files.extend(str(path) for path in direct_benchmark_payload.get("path_status", {}))
    files.extend(str(path) for path in hypothesis_payload.get("path_status", {}))
    files.extend(str(cycle.get("starter_record", "")) for cycle in cycle_readiness)
    scripts = [
        "scripts/inspect_next_session_preflight.py",
        "scripts/inspect_research_cycle_queue.py",
        "scripts/check_research_cycle_readiness.py",
        "scripts/inspect_literature_traceability.py",
        "scripts/inspect_direct_benchmark_extraction.py",
        "scripts/inspect_research_hypotheses.py",
    ]
    return {
        "files_read": [path for path in dict.fromkeys(files) if path],
        "scripts_used": scripts,
        "scripts_executed_by_preflight": ["scripts/inspect_next_session_preflight.py"],
    }


def _literature_summary(literature_payload: dict[str, Any]) -> dict[str, Any]:
    clusters = []
    for cluster in literature_payload.get("selected_clusters", []):
        if not isinstance(cluster, dict):
            continue
        clusters.append(
            {
                "cluster": cluster.get("cluster"),
                "recommended_axis": cluster.get("recommended_axis"),
                "claim_status_before_execution": cluster.get("claim_status_before_execution"),
                "gate": cluster.get("gate"),
                "queue_binding": cluster.get("queue_binding", {}),
                "promotion_boundary": cluster.get("promotion_boundary"),
                "method_matrix_entries": cluster.get("method_matrix_entries", []),
                "allowed_result_labels": cluster.get("promotion_requirements", {}).get("allowed_result_labels", []),
            }
        )
    return {
        "protocol_label": literature_payload.get("protocol_label"),
        "evidence_label": literature_payload.get("evidence_label"),
        "selected_cluster_count": literature_payload.get("selected_cluster_count"),
        "selected_clusters": clusters,
        "portfolio_summary": literature_payload.get("portfolio_summary", {}),
        "method_matrix_summary": literature_payload.get("method_matrix_summary", {}),
        "forbidden_claims": literature_payload.get("forbidden_claims", []),
    }


def _direct_benchmark_summary(direct_benchmark_payload: dict[str, Any]) -> dict[str, Any]:
    summary = direct_benchmark_payload.get("summary", {})
    return {
        "protocol_label": direct_benchmark_payload.get("protocol_label"),
        "review_type": direct_benchmark_payload.get("review_type"),
        "evidence_label": direct_benchmark_payload.get("evidence_label"),
        "work_units_kind": direct_benchmark_payload.get("work_units_kind"),
        "selected_row_count": direct_benchmark_payload.get("selected_row_count"),
        "total_template_rows": summary.get("total_template_rows") if isinstance(summary, dict) else None,
        "priority_counts": summary.get("priority_counts", {}) if isinstance(summary, dict) else {},
        "extraction_status_counts": summary.get("extraction_status_counts", {}) if isinstance(summary, dict) else {},
        "full_text_status_counts": summary.get("full_text_status_counts", {}) if isinstance(summary, dict) else {},
        "selected_not_extracted_field_count": (
            summary.get("selected_not_extracted_field_count") if isinstance(summary, dict) else None
        ),
        "evidence_boundary": direct_benchmark_payload.get("evidence_boundary"),
        "recommended_command": "python scripts/inspect_direct_benchmark_extraction.py --list",
    }


def _hypothesis_summary(hypothesis_payload: dict[str, Any]) -> dict[str, Any]:
    summary = hypothesis_payload.get("summary", {})
    selected = []
    for row in hypothesis_payload.get("selected_hypotheses", []):
        if not isinstance(row, dict):
            continue
        selected.append(
            {
                "candidate_id": row.get("candidate_id"),
                "axis": row.get("axis"),
                "queued_cycle": row.get("queued_cycle"),
                "queue_binding": row.get("queue_binding"),
                "claim_status_before_execution": row.get("claim_status_before_execution"),
                "planned_result_evidence_label": row.get("planned_result_evidence_label"),
                "literature_cluster": row.get("literature_cluster"),
                "required_gate": row.get("required_gate"),
                "next_command": row.get("next_command"),
            }
        )
    return {
        "protocol_label": hypothesis_payload.get("protocol_label"),
        "evidence_label": hypothesis_payload.get("evidence_label"),
        "work_units_kind": hypothesis_payload.get("work_units_kind"),
        "selected_hypothesis_count": hypothesis_payload.get("selected_hypothesis_count"),
        "selected_hypotheses": selected,
        "total_hypotheses": summary.get("total_hypotheses") if isinstance(summary, dict) else None,
        "by_axis": summary.get("by_axis", {}) if isinstance(summary, dict) else {},
        "by_status": summary.get("by_status", {}) if isinstance(summary, dict) else {},
        "queued_cycle_counts": summary.get("queued_cycle_counts", {}) if isinstance(summary, dict) else {},
        "selected_queued_cycle_counts": (
            summary.get("selected_queued_cycle_counts", {}) if isinstance(summary, dict) else {}
        ),
        "contested_queued_cycles": (
            summary.get("contested_queued_cycles", {}) if isinstance(summary, dict) else {}
        ),
        "evidence_boundary": hypothesis_payload.get("evidence_boundary"),
        "recommended_command": "python scripts/inspect_research_hypotheses.py --list",
    }


def _hypothesis_command(
    *,
    axis: str | None = None,
    cycle_label: str | None = None,
    literature_cluster: str | None = None,
    candidate_id: str | None = None,
) -> str:
    if candidate_id:
        return f"python scripts/inspect_research_hypotheses.py --candidate-id {shlex.quote(candidate_id)}"
    if literature_cluster:
        return f"python scripts/inspect_research_hypotheses.py --cluster {json.dumps(literature_cluster)}"
    if cycle_label:
        return f"python scripts/inspect_research_hypotheses.py --queued-cycle {cycle_label}"
    if axis:
        return f"python scripts/inspect_research_hypotheses.py --axis {axis}"
    return "python scripts/inspect_research_hypotheses.py --list"


def _command_catalog(
    queue_payload: dict[str, Any],
    cycle_readiness: list[dict[str, Any]],
    literature_cluster: str | None,
    *,
    axis: str | None = None,
    cycle_label: str | None = None,
    candidate_id: str | None = None,
    candidate_algorithm: str | None = None,
    candidate_config: str | None = None,
) -> dict[str, Any]:
    selected_cycles = [
        cycle for cycle in queue_payload.get("selected_cycles", [])
        if isinstance(cycle, dict)
    ]
    selected_cycle = selected_cycles[0] if selected_cycles else {}
    selected_cycle_label = str(selected_cycle.get("cycle_label", "")).strip()
    cycle_label = cycle_label or selected_cycle_label
    starter = str(cycle_readiness[0].get("starter_record", "")).strip() if cycle_readiness else ""
    focused_tests: list[str] = []
    for cycle in selected_cycles:
        focused_tests.extend(str(command) for command in cycle.get("focused_test_commands", []))
    inspect_queue_command = (
        f"python scripts/inspect_research_cycle_queue.py --cycle-label {cycle_label}"
        if cycle_label else "python scripts/inspect_research_cycle_queue.py --next"
    )
    if candidate_algorithm and candidate_config:
        inspect_queue_command = " ".join(
            [
                inspect_queue_command,
                "--candidate-algorithm",
                shlex.quote(candidate_algorithm),
                "--candidate-config",
                shlex.quote(candidate_config),
            ]
        )
    candidate_commands = selected_cycle.get("candidate_commands", {})
    if not isinstance(candidate_commands, dict):
        candidate_commands = {}
    command_catalog: dict[str, Any] = {
        "git_status": {
            "command": "git status --short",
            "source": "next-session preflight",
        },
        "inspect_queue": {
            "command": inspect_queue_command,
            "source": "scripts/inspect_research_cycle_queue.py",
        },
        "inspect_literature_cluster": {
            "command": (
                f"python scripts/inspect_literature_traceability.py --cluster {json.dumps(literature_cluster)}"
                if literature_cluster else "python scripts/inspect_literature_traceability.py --list"
            ),
            "source": "scripts/inspect_literature_traceability.py",
        },
        "inspect_direct_benchmark_extraction": {
            "command": "python scripts/inspect_direct_benchmark_extraction.py --list",
            "source": "scripts/inspect_direct_benchmark_extraction.py",
        },
        "inspect_research_hypotheses": {
            "command": _hypothesis_command(
                axis=axis,
                cycle_label=cycle_label,
                literature_cluster=literature_cluster,
                candidate_id=candidate_id,
            ),
            "source": "scripts/inspect_research_hypotheses.py",
        },
        "create_record_dry_run": {
            "command": _record_command_with_candidate(
                str(selected_cycle.get("record_command", "")),
                candidate_id,
            ),
            "source": "research_cycle_queue_v1",
        },
        "check_record_readiness": {
            "command": f"python scripts/check_research_cycle_readiness.py {starter}" if starter else "",
            "source": "scripts/check_research_cycle_readiness.py",
        },
        "focused_tests": [
            {"command": command, "source": "research_cycle_queue_v1"}
            for command in dict.fromkeys(focused_tests)
        ],
        "hygiene_validator": {
            "command": "python scripts/validate_reproducibility_hygiene.py --include-csv --json",
            "source": "scripts/validate_reproducibility_hygiene.py",
        },
        "full_python_tests": {
            "command": "PYTHONPATH=src python -m unittest discover -s tests",
            "source": "next-session readiness gate",
        },
        "candidate_smoke": (
            {
                "command": str(candidate_commands.get("smoke_command", "")),
                "source": "scripts/inspect_research_cycle_queue.py",
                "template_only": True,
                "description": "Exact-anchored smoke command template; not executed by this preflight.",
            }
            if candidate_commands.get("smoke_command") else None
        ),
        "candidate_pairwise": (
            {
                "command": str(candidate_commands.get("pairwise_command", "")),
                "source": "scripts/inspect_research_cycle_queue.py",
                "template_only": True,
                "description": "Pairwise analysis command template; not executed by this preflight.",
            }
            if candidate_commands.get("pairwise_command") else None
        ),
    }
    return command_catalog


def _merged_path_status(
    root: Path,
    readiness: dict[str, Any],
    queue_payload: dict[str, Any],
    literature_payload: dict[str, Any],
    direct_benchmark_payload: dict[str, Any],
    hypothesis_payload: dict[str, Any],
    cycle_readiness: list[dict[str, Any]],
) -> dict[str, bool]:
    paths: dict[str, bool] = {
        READINESS_MANIFEST_PATH: True,
        str(readiness.get("report", "")): True,
    }
    for path, exists in queue_payload.get("path_status", {}).items():
        paths[str(path)] = bool(exists)
    for path, exists in literature_payload.get("path_status", {}).items():
        paths[str(path)] = bool(exists)
    for path, exists in direct_benchmark_payload.get("path_status", {}).items():
        paths[str(path)] = bool(exists)
    for path, exists in hypothesis_payload.get("path_status", {}).items():
        paths[str(path)] = bool(exists)
    for cycle in cycle_readiness:
        starter = str(cycle.get("starter_record", "")).strip()
        if starter:
            paths[starter] = bool((root / starter).exists())
    return {path: exists for path, exists in paths.items() if path}


def _next_commands(
    queue_payload: dict[str, Any],
    cycle_readiness: list[dict[str, Any]],
    literature_cluster: str | None,
    *,
    axis: str | None = None,
    cycle_label: str | None = None,
    candidate_id: str | None = None,
    candidate_algorithm: str | None = None,
    candidate_config: str | None = None,
) -> list[str]:
    commands = [
        "git status --short",
        "python scripts/inspect_next_session_preflight.py",
        "python scripts/inspect_literature_traceability.py --list",
        "python scripts/inspect_direct_benchmark_extraction.py --list",
        "python scripts/inspect_research_hypotheses.py --list",
    ]
    if literature_cluster:
        commands.append(f"python scripts/inspect_literature_traceability.py --cluster {json.dumps(literature_cluster)}")
    if candidate_id:
        commands.append(f"python scripts/inspect_research_hypotheses.py --candidate-id {shlex.quote(candidate_id)}")
    elif literature_cluster:
        commands.append(f"python scripts/inspect_research_hypotheses.py --cluster {json.dumps(literature_cluster)}")
    elif cycle_label:
        commands.append(f"python scripts/inspect_research_hypotheses.py --queued-cycle {cycle_label}")
    elif axis:
        commands.append(f"python scripts/inspect_research_hypotheses.py --axis {axis}")
    selected_cycles = queue_payload.get("selected_cycles", [])
    if selected_cycles and isinstance(selected_cycles[0], dict):
        cycle = selected_cycles[0]
        label = str(cycle.get("cycle_label", "")).strip()
        if label:
            inspect_command = f"python scripts/inspect_research_cycle_queue.py --cycle-label {label}"
            if candidate_algorithm and candidate_config:
                inspect_command = " ".join(
                    [
                        inspect_command,
                        "--candidate-algorithm",
                        shlex.quote(candidate_algorithm),
                        "--candidate-config",
                        shlex.quote(candidate_config),
                    ]
                )
            commands.append(inspect_command)
            commands.append(f"python scripts/inspect_research_hypotheses.py --queued-cycle {label}")
        record_command = _record_command_with_candidate(
            str(cycle.get("record_command", "")).strip(),
            candidate_id,
        )
        if record_command:
            commands.append(record_command)
        for focused_command in cycle.get("focused_test_commands", []):
            command = str(focused_command).strip()
            if command:
                commands.append(command)
    if cycle_readiness:
        starter = str(cycle_readiness[0].get("starter_record", "")).strip()
        if starter:
            commands.append(f"python scripts/check_research_cycle_readiness.py {starter}")
    commands.extend(
        [
            "python scripts/validate_reproducibility_hygiene.py --include-csv --json",
            "PYTHONPATH=src python -m unittest discover -s tests",
        ]
    )
    return list(dict.fromkeys(commands))


def _uncertainty(status: str, cycle_readiness: list[dict[str, Any]]) -> dict[str, Any]:
    not_run = [
        "focused tests",
        "full Python suite",
        "Rust tests",
        "candidate smoke experiments",
        "pairwise analysis commands",
    ]
    missing_evidence: list[str] = []
    for cycle in cycle_readiness:
        if cycle.get("status") != "ready":
            missing_evidence.append(
                f"{cycle.get('cycle_label')} starter record is not execution-ready"
            )
    return {
        "not_run": not_run,
        "out_of_scope_files": [
            "unrelated dirty worktree entries",
            "existing historical experiment outputs",
        ],
        "missing_evidence": missing_evidence,
        "status_interpretation": (
            "planning preflight only" if status == "ready_for_planning_not_execution"
            else "selected record is execution-ready"
        ),
    }


def _overall_status(path_status: dict[str, bool], cycle_readiness: list[dict[str, Any]]) -> str:
    if any(not exists for exists in path_status.values()):
        return "blocked_missing_paths"
    if cycle_readiness and all(cycle.get("status") == "ready" for cycle in cycle_readiness):
        return "execution_ready_for_selected_cycles"
    return "ready_for_planning_not_execution"


def format_human(payload: dict[str, Any]) -> str:
    readiness = payload["readiness_summary"]
    boundary = payload["scientific_boundary"]
    framing = boundary.get("benchmark_framing", {})
    primary = boundary["primary_validation"]
    euclidean = boundary["euclidean_boundary"]
    lines = [
        "CaRS next-session preflight",
        f"Status: {payload['status']} | evidence: {payload['evidence_label']}",
        f"Assessment: {readiness.get('overall_assessment')}",
        f"Benchmark framing: {framing.get('status')} | report: {framing.get('framing_report')}",
        f"Primary validation: {primary.get('track')} ({primary.get('status')})",
        f"Euclidean boundary: {euclidean.get('track')} ({euclidean.get('status')})",
        "",
    ]
    candidate = payload.get("selected_candidate")
    if isinstance(candidate, dict):
        lines.extend(
            [
                "Selected candidate:",
                f"- {candidate.get('candidate_id')} ({candidate.get('short_name')})",
                f"  axis: {candidate.get('axis')}",
                f"  queued cycle: {candidate.get('queued_cycle') or 'not_in_immediate_queue'}",
                f"  literature cluster: {candidate.get('literature_cluster')}",
                f"  status: {candidate.get('claim_status_before_execution')}",
                "",
            ]
        )
    lines.append("Selected queue cycles:")
    for cycle in payload["queue_summary"].get("selected_cycles", []):
        lines.extend(
            [
                f"- {cycle.get('cycle_label')} ({cycle.get('axis')})",
                f"  gate: {cycle.get('required_gate')}",
                f"  evidence: {cycle.get('planned_evidence_label')}",
                f"  record command: {cycle.get('record_command')}",
            ]
        )
    lines.append("")
    lines.append("Research-cycle record readiness:")
    for cycle in payload["cycle_readiness"]:
        lines.append(
            f"- {cycle.get('cycle_label')}: {cycle.get('status')} "
            f"({cycle.get('issue_count')} issue(s))"
        )
        for issue in cycle.get("top_issues", []):
            lines.append(f"  - {issue.get('field')}: {issue.get('message')}")
    lines.append("")
    lines.append("Literature planning clusters:")
    portfolio = payload["literature_summary"].get("portfolio_summary", {})
    if isinstance(portfolio, dict):
        lines.append(f"- portfolio by axis: {json.dumps(portfolio.get('by_axis', {}), sort_keys=True)}")
        lines.append(
            f"- portfolio queue bindings: "
            f"{json.dumps(portfolio.get('queue_binding_counts', {}), sort_keys=True)}"
        )
        warning = str(portfolio.get("cycle_selection_warning", "")).strip()
        if warning:
            lines.append(f"- portfolio warning: {warning}")
    method_matrix = payload["literature_summary"].get("method_matrix_summary", {})
    if isinstance(method_matrix, dict):
        lines.append(
            f"- method matrix: {method_matrix.get('row_count')} rows; "
            f"selected sources: {method_matrix.get('selected_source_count')}"
        )
        lines.append(f"- method matrix boundary: {method_matrix.get('evidence_boundary')}")
    for cluster in payload["literature_summary"].get("selected_clusters", []):
        binding = cluster.get("queue_binding", {})
        lines.extend(
            [
                f"- {cluster.get('cluster')} -> {cluster.get('recommended_axis')} "
                f"({cluster.get('claim_status_before_execution')})",
                f"  queue binding: {binding.get('status')}",
                f"  allowed labels: {', '.join(cluster.get('allowed_result_labels', []))}",
            ]
        )
    direct_benchmark = payload.get("direct_benchmark_summary", {})
    if isinstance(direct_benchmark, dict):
        lines.extend(
            [
                "",
                "Direct benchmark extraction:",
                f"- protocol: {direct_benchmark.get('protocol_label')}",
                f"- rows: {direct_benchmark.get('total_template_rows')}",
                f"- priorities: {json.dumps(direct_benchmark.get('priority_counts', {}), sort_keys=True)}",
                f"- extraction status: {json.dumps(direct_benchmark.get('extraction_status_counts', {}), sort_keys=True)}",
                f"- boundary: {direct_benchmark.get('evidence_boundary')}",
            ]
        )
    hypotheses = payload.get("hypothesis_summary", {})
    if isinstance(hypotheses, dict):
        lines.extend(
            [
                "",
                "Research hypothesis registry:",
                f"- protocol: {hypotheses.get('protocol_label')}",
                f"- total hypotheses: {hypotheses.get('total_hypotheses')}",
                f"- selected hypotheses: {hypotheses.get('selected_hypothesis_count')}",
                f"- by axis: {json.dumps(hypotheses.get('by_axis', {}), sort_keys=True)}",
                f"- selected queues: {json.dumps(hypotheses.get('selected_queued_cycle_counts', {}), sort_keys=True)}",
                f"- status counts: {json.dumps(hypotheses.get('by_status', {}), sort_keys=True)}",
                f"- boundary: {hypotheses.get('evidence_boundary')}",
            ]
        )
        contested = hypotheses.get("contested_queued_cycles", {})
        if contested:
            lines.append(f"- contested queued cycles: {json.dumps(contested, sort_keys=True)}")
        for row in hypotheses.get("selected_hypotheses", []):
            lines.append(
                f"  - {row.get('candidate_id')} -> {row.get('axis')} "
                f"({row.get('claim_status_before_execution')})"
            )
    lines.append("")
    missing_paths = payload["missing_paths"]
    if missing_paths:
        lines.append("Missing paths:")
        lines.extend(f"- {path}" for path in missing_paths)
        lines.append("")
    commands = payload["commands"]
    lines.append("Command catalog:")
    for key in (
        "git_status",
        "inspect_queue",
        "inspect_literature_cluster",
        "inspect_direct_benchmark_extraction",
        "inspect_research_hypotheses",
        "create_record_dry_run",
        "check_record_readiness",
        "hygiene_validator",
        "full_python_tests",
    ):
        entry = commands.get(key, {})
        lines.append(f"- {key}: {entry.get('command')}")
    focused_tests = commands.get("focused_tests", [])
    if focused_tests:
        lines.append("- focused_tests:")
        for entry in focused_tests:
            lines.append(f"  - {entry.get('command')}")
    candidate_smoke = commands.get("candidate_smoke")
    candidate_templates: list[tuple[str, dict[str, Any]]] = []
    if isinstance(candidate_smoke, dict):
        candidate_templates.append(("candidate_smoke", candidate_smoke))
    candidate_pairwise = commands.get("candidate_pairwise")
    if isinstance(candidate_pairwise, dict):
        candidate_templates.append(("candidate_pairwise", candidate_pairwise))
    if candidate_templates:
        lines.append("- candidate command templates (not run by preflight):")
        for name, entry in candidate_templates:
            lines.append(f"  - {name}: {entry.get('command')}")
    lines.append("")
    lines.append("Next commands:")
    lines.extend(f"- {command}" for command in payload["next_commands"])
    lines.append("")
    lines.append("Anti-claims:")
    lines.extend(f"- {claim}" for claim in payload["anti_claims"])
    return "\n".join(lines).rstrip() + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Aggregate CaRS platform readiness, queue, literature handoff, and "
            "research-cycle record readiness for a new session."
        )
    )
    parser.add_argument("--axis", help="Filter queued cycles by research axis.")
    parser.add_argument("--cycle-label", help="Select a specific queued cycle label.")
    parser.add_argument("--literature-cluster", help="Select a specific literature cluster.")
    parser.add_argument("--candidate-id", help="Select one research-hypothesis registry candidate_id.")
    parser.add_argument(
        "--candidate-algorithm",
        choices=sorted(queue_inspector.RUNNER_CONFIG_FLAG_BY_ALGORITHM),
        help="Candidate algorithm for metaheuristic smoke/pairwise command generation.",
    )
    parser.add_argument(
        "--candidate-config",
        help="Candidate config string for metaheuristic smoke/pairwise command generation.",
    )
    parser.add_argument("--root", type=Path, default=ROOT, help="Workspace root.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        payload = build_payload(
            args.root,
            axis=args.axis,
            cycle_label=args.cycle_label,
            literature_cluster=args.literature_cluster,
            candidate_id=args.candidate_id,
            candidate_algorithm=args.candidate_algorithm,
            candidate_config=args.candidate_config,
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    if args.json:
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    else:
        sys.stdout.write(format_human(payload))
    return 1 if payload["missing_paths"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
