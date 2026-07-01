#!/usr/bin/env python3
"""Validate the Phase 7 additional-algorithms smoke gate."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import INTENDED_CORRECTED  # noqa: E402
from graph_optimization.ils import (  # noqa: E402
    ILSConfig,
    ils_neighborhoods_for_profile,
    ils_randomizes_neighborhood_order_for_profile,
)
from graph_optimization.local_search import FIXED_ROUTE_REOPT, TWO_OPT_SEGMENT_REOPT  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase7_additional_algorithms_smoke_v1.json"
DEFAULT_SOURCE_REVIEW = ROOT / "docs" / "PHASE7_SOURCE_REVIEW.md"
DEFAULT_SOURCE_AUDIT = ROOT / "docs" / "PHASE7_RVND_VNS_ILS_2018_SOURCE_AUDIT.md"
DEFAULT_RUNS = ROOT / "experiments" / "runs" / "phase7_additional_algorithms_smoke_v1_runs.csv"
DEFAULT_BY_INSTANCE = ROOT / "experiments" / "runs" / "phase7_additional_algorithms_smoke_v1_by_instance.csv"
DEFAULT_SUMMARY = ROOT / "experiments" / "runs" / "phase7_additional_algorithms_smoke_v1_summary.csv"
DEFAULT_PAIRWISE_RUNS = ROOT / "experiments" / "runs" / "phase7_additional_algorithms_smoke_v1_pairwise_runs.csv"
DEFAULT_PAIRWISE_BY_INSTANCE = (
    ROOT / "experiments" / "runs" / "phase7_additional_algorithms_smoke_v1_pairwise_by_instance.csv"
)
DEFAULT_PAIRWISE_SUMMARY = (
    ROOT / "experiments" / "runs" / "phase7_additional_algorithms_smoke_v1_pairwise_summary.csv"
)
DEFAULT_SOURCE_MAPPED_PROTOCOL = (
    ROOT / "experiments" / "protocols" / "phase7_rvnd_vns_ils_2018_source_mapped_smoke_v1.json"
)
DEFAULT_SOURCE_MAPPED_RUNS = (
    ROOT / "experiments" / "runs" / "phase7_rvnd_vns_ils_2018_source_mapped_smoke_v1_runs.csv"
)
DEFAULT_SOURCE_MAPPED_BY_INSTANCE = (
    ROOT / "experiments" / "runs" / "phase7_rvnd_vns_ils_2018_source_mapped_smoke_v1_by_instance.csv"
)
DEFAULT_SOURCE_MAPPED_SUMMARY = (
    ROOT / "experiments" / "runs" / "phase7_rvnd_vns_ils_2018_source_mapped_smoke_v1_summary.csv"
)
DEFAULT_SOURCE_MAPPED_PAIRWISE_RUNS = (
    ROOT / "experiments" / "runs" / "phase7_rvnd_vns_ils_2018_source_mapped_smoke_v1_pairwise_runs.csv"
)
DEFAULT_SOURCE_MAPPED_PAIRWISE_BY_INSTANCE = (
    ROOT / "experiments" / "runs" / "phase7_rvnd_vns_ils_2018_source_mapped_smoke_v1_pairwise_by_instance.csv"
)
DEFAULT_SOURCE_MAPPED_PAIRWISE_SUMMARY = (
    ROOT / "experiments" / "runs" / "phase7_rvnd_vns_ils_2018_source_mapped_smoke_v1_pairwise_summary.csv"
)

REQUIRED_PROFILES = {
    ("grasp_vnd", "phase7_grasp_vnd_control"),
    ("ils", "phase7_ils_block_control"),
    ("rvnd_vns_ils", "phase7_rvnd_vns_ils_2018"),
    ("alns_lns", "phase7_alns_lns_segment_dp"),
    ("memetic", "phase7_memetic_control"),
}
PHASE7_METHOD_PROFILES = {
    ("rvnd_vns_ils", "phase7_rvnd_vns_ils_2018"),
    ("alns_lns", "phase7_alns_lns_segment_dp"),
}
SOURCE_MAPPED_REQUIRED_PROFILES = {
    ("grasp_vnd", "phase7_grasp_vnd_control"),
    ("ils", "phase7_ils_block_control"),
    ("rvnd_vns_ils", "phase7_rvnd_vns_ils_2018_source_mapped"),
    ("alns_lns", "phase7_alns_lns_segment_dp"),
    ("memetic", "phase7_memetic_control"),
}
SOURCE_MAPPED_METHOD_PROFILES = {
    ("rvnd_vns_ils", "phase7_rvnd_vns_ils_2018_source_mapped"),
    ("alns_lns", "phase7_alns_lns_segment_dp"),
}
REQUIRED_RUN_COLUMNS = {
    "protocol_label",
    "algorithm",
    "config_label",
    "semantic_profile",
    "returnable_rule",
    "exact_semantic_profile",
    "max_evaluations",
    "evaluations",
    "complete_evaluations",
    "fixed_route_dp_calls",
    "fixed_route_dp_states",
    "fixed_route_dp_wall_s",
    "fixed_route_dp_cpu_s",
    "fixed_route_dp_objective_evaluations",
    "local_search_order_policy",
    "over_budget",
    "work_units_kind",
    "budget_note",
    "evidence_label",
    "analysis_scope",
    "status",
}


@dataclass(frozen=True)
class Phase7CompletionResult:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_completion(
        protocol=Path(args.protocol),
        source_review=Path(args.source_review),
        source_audit=Path(args.source_audit),
        runs=Path(args.runs),
        by_instance=Path(args.by_instance),
        summary=Path(args.summary),
        pairwise_runs=Path(args.pairwise_runs),
        pairwise_by_instance=Path(args.pairwise_by_instance),
        pairwise_summary=Path(args.pairwise_summary),
        source_mapped_protocol=Path(args.source_mapped_protocol),
        source_mapped_runs=Path(args.source_mapped_runs),
        source_mapped_by_instance=Path(args.source_mapped_by_instance),
        source_mapped_summary=Path(args.source_mapped_summary),
        source_mapped_pairwise_runs=Path(args.source_mapped_pairwise_runs),
        source_mapped_pairwise_by_instance=Path(args.source_mapped_pairwise_by_instance),
        source_mapped_pairwise_summary=Path(args.source_mapped_pairwise_summary),
    )
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase7 smoke validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
        if result.issue_count > args.max_printed_issues:
            print(f"- ... {result.issue_count - args.max_printed_issues} additional issue(s) omitted")
    return 0 if result.issue_count == 0 else 2


def validate_completion(
    *,
    protocol: Path = DEFAULT_PROTOCOL,
    source_review: Path = DEFAULT_SOURCE_REVIEW,
    source_audit: Path = DEFAULT_SOURCE_AUDIT,
    runs: Path = DEFAULT_RUNS,
    by_instance: Path = DEFAULT_BY_INSTANCE,
    summary: Path = DEFAULT_SUMMARY,
    pairwise_runs: Path = DEFAULT_PAIRWISE_RUNS,
    pairwise_by_instance: Path = DEFAULT_PAIRWISE_BY_INSTANCE,
    pairwise_summary: Path = DEFAULT_PAIRWISE_SUMMARY,
    source_mapped_protocol: Path = DEFAULT_SOURCE_MAPPED_PROTOCOL,
    source_mapped_runs: Path = DEFAULT_SOURCE_MAPPED_RUNS,
    source_mapped_by_instance: Path = DEFAULT_SOURCE_MAPPED_BY_INSTANCE,
    source_mapped_summary: Path = DEFAULT_SOURCE_MAPPED_SUMMARY,
    source_mapped_pairwise_runs: Path = DEFAULT_SOURCE_MAPPED_PAIRWISE_RUNS,
    source_mapped_pairwise_by_instance: Path = DEFAULT_SOURCE_MAPPED_PAIRWISE_BY_INSTANCE,
    source_mapped_pairwise_summary: Path = DEFAULT_SOURCE_MAPPED_PAIRWISE_SUMMARY,
) -> Phase7CompletionResult:
    issues: list[str] = []
    implementation = _validate_implementation_contracts(issues)
    source_summary = _validate_source_review(source_review, issues)
    source_audit_summary = _validate_source_audit(source_audit, issues)
    protocol_summary = _validate_protocol(protocol, issues)
    run_summary = _validate_run_rows(runs, protocol_summary, issues)
    by_instance_summary = _validate_aggregate_rows(by_instance, "by_instance", issues)
    summary_summary = _validate_aggregate_rows(summary, "summary", issues)
    pairwise_summary_payload = _validate_pairwise_rows(pairwise_runs, pairwise_by_instance, pairwise_summary, issues)
    source_mapped_summary_payload = _validate_source_mapped_smoke(
        source_mapped_protocol,
        source_mapped_runs,
        source_mapped_by_instance,
        source_mapped_summary,
        source_mapped_pairwise_runs,
        source_mapped_pairwise_by_instance,
        source_mapped_pairwise_summary,
        issues,
    )
    passed = not issues
    payload = {
        "completion_status": (
            "phase7_additional_algorithms_complete" if passed else "not_complete"
        ),
        "phase7_smoke_gate_status": "passed" if passed else "not_passed",
        "phase7_completion_status": "complete" if passed else "not_complete",
        "phase8_gate_status": "unblocked" if passed else "blocked_until_phase7_source_mapped_smoke_closes",
        "implementation_contracts": implementation,
        "source_review": source_summary,
        "source_audit": source_audit_summary,
        "protocol": protocol_summary,
        "runs": run_summary,
        "by_instance": by_instance_summary,
        "summary": summary_summary,
        "pairwise": pairwise_summary_payload,
        "source_mapped_smoke": source_mapped_summary_payload,
        "anti_claims": [
            "This validates Phase 7 implementation/source-mapping gates, not a final benchmark.",
            "It does not promote the identified 2018 public-code RVND-VNS-ILS method as a performance baseline.",
            "It does not promote either method as a baseline.",
            "It does not reopen historical euclidean reproduction; SD-12 Path C remains in force.",
        ],
    }
    return Phase7CompletionResult(len(issues), issues, payload)


def _validate_implementation_contracts(issues: list[str]) -> dict[str, Any]:
    rvnd_profile = tuple(ils_neighborhoods_for_profile("phase7_rvnd_vns_ils_2018"))
    for neighborhood in (TWO_OPT_SEGMENT_REOPT, FIXED_ROUTE_REOPT):
        if neighborhood not in rvnd_profile:
            issues.append(f"implementation: phase7 RVND profile missing {neighborhood}")
    if not ils_randomizes_neighborhood_order_for_profile("phase7_rvnd_vns_ils_2018"):
        issues.append("implementation: phase7 RVND profile must use seeded randomized neighborhood order")
    if "randomize_neighborhood_order" not in getattr(ILSConfig, "__dataclass_fields__", {}):
        issues.append("implementation: ILSConfig missing randomize_neighborhood_order")
    return {
        "phase7_rvnd_vns_ils_2018": list(rvnd_profile),
        "randomizes_neighborhood_order": ils_randomizes_neighborhood_order_for_profile(
            "phase7_rvnd_vns_ils_2018"
        ),
        "ils_config_has_randomize_flag": "randomize_neighborhood_order"
        in getattr(ILSConfig, "__dataclass_fields__", {}),
    }


def _validate_source_review(path: Path, issues: list[str]) -> dict[str, Any]:
    if not path.exists():
        issues.append(f"source_review: missing {path}")
        return {"exists": False, "path": _display(path)}
    text = path.read_text(encoding="utf-8")
    required_phrases = [
        "Mandatory 2018 RVND-VNS-ILS Source Status",
        "source-mapped",
        "10.1109/CEC.2018.8477777",
        "rio-group/RVND-VNS-ILS-heuristic",
        "phase7_rvnd_vns_ils_2018_source_mapped",
        "phase7_rvnd_vns_ils_2018",
        "phase7_alns_lns_segment_dp",
    ]
    for phrase in required_phrases:
        if phrase not in text:
            issues.append(f"source_review: missing phrase {phrase!r}")
    return {"exists": True, "path": _display(path), "mandatory_2018_source_status": "identified"}


def _validate_source_audit(path: Path, issues: list[str]) -> dict[str, Any]:
    if not path.exists():
        issues.append(f"source_audit: missing {path}")
        return {"exists": False, "path": _display(path)}
    text = path.read_text(encoding="utf-8")
    required_phrases = [
        "The mandatory Phase 7 RVND-VNS-ILS 2018 source is identified",
        "source-mapped profile is implemented",
        "10.1109/CEC.2018.8477777",
        "https://github.com/rio-group/RVND-VNS-ILS-heuristic",
        "0d370c8f63e411434543ea8c07e2f7589a5c9ad8",
        "funcRVND",
        "funcVNS",
        "funcILS",
        "funcMedia",
        "98-second",
        "30",
    ]
    for phrase in required_phrases:
        if phrase not in text:
            issues.append(f"source_audit: missing phrase {phrase!r}")
    return {"exists": True, "path": _display(path), "mandatory_2018_source_status": "identified"}


def _validate_source_mapped_smoke(
    protocol: Path,
    runs: Path,
    by_instance: Path,
    summary: Path,
    pairwise_runs: Path,
    pairwise_by_instance: Path,
    pairwise_summary: Path,
    issues: list[str],
) -> dict[str, Any]:
    protocol_summary = _validate_source_mapped_protocol(protocol, issues)
    run_summary = _validate_source_mapped_run_rows(runs, protocol_summary, issues)
    by_instance_summary = _validate_aggregate_rows(
        by_instance,
        "source_mapped_by_instance",
        issues,
        expected_profiles=SOURCE_MAPPED_REQUIRED_PROFILES,
    )
    summary_summary = _validate_aggregate_rows(
        summary,
        "source_mapped_summary",
        issues,
        expected_profiles=SOURCE_MAPPED_REQUIRED_PROFILES,
    )
    pairwise_payload = _validate_pairwise_rows(
        pairwise_runs,
        pairwise_by_instance,
        pairwise_summary,
        issues,
        expected_candidates=SOURCE_MAPPED_METHOD_PROFILES,
    )
    return {
        "protocol": protocol_summary,
        "runs": run_summary,
        "by_instance": by_instance_summary,
        "summary": summary_summary,
        "pairwise": pairwise_payload,
    }


def _validate_source_mapped_protocol(path: Path, issues: list[str]) -> dict[str, Any]:
    if not path.exists():
        issues.append(f"source_mapped_protocol: missing {path}")
        return {"exists": False, "path": _display(path)}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("protocol_label") != "phase7_rvnd_vns_ils_2018_source_mapped_smoke_v1":
        issues.append(f"source_mapped_protocol: unexpected label {data.get('protocol_label')!r}")
    if data.get("status") != "executed":
        issues.append(f"source_mapped_protocol: status={data.get('status')!r}; expected 'executed'")
    if data.get("mandatory_2018_rvnd_vns_ils_source_status") != (
        "identified_and_source_mapped_profile_implemented"
    ):
        issues.append("source_mapped_protocol: mandatory 2018 source status must be source-mapped")
    source_profile = data.get("source_mapped_profile", {})
    expected_neighborhoods = [
        "cars2018_city_order_swap",
        "cars2018_car_count_shift",
        "cars2018_car_block_order_swap",
    ]
    if source_profile.get("mapped_neighborhoods") != expected_neighborhoods:
        issues.append("source_mapped_protocol: mapped_neighborhoods do not match the extracted 2018 hooks")
    if source_profile.get("perturbation_profile") != "cars2018_vns":
        issues.append("source_mapped_protocol: perturbation_profile must be cars2018_vns")
    if source_profile.get("local_search_order_policy") != "rvnd_seeded_shuffle":
        issues.append("source_mapped_protocol: local_search_order_policy must be rvnd_seeded_shuffle")
    if "hard solution_cost-call budget replaces the C++ 98-second machine-dependent stop rule" not in (
        source_profile.get("documented_modernizations") or []
    ):
        issues.append("source_mapped_protocol: missing documented 98-second stop-rule modernization")
    profiles = {
        (profile.get("algorithm"), profile.get("config_label"))
        for profile in data.get("required_algorithm_profiles", [])
    }
    missing_profiles = sorted(SOURCE_MAPPED_REQUIRED_PROFILES - profiles)
    if missing_profiles:
        issues.append(f"source_mapped_protocol: missing required_algorithm_profiles {missing_profiles}")
    return {
        "exists": True,
        "path": _display(path),
        "protocol_label": data.get("protocol_label"),
        "status": data.get("status"),
        "profile_count": len(profiles),
        "instance_count": len(data.get("instances", [])),
        "budgets": data.get("budgets", []),
        "runs_per_instance": data.get("runs_per_instance"),
    }


def _validate_source_mapped_run_rows(
    path: Path,
    protocol_summary: dict[str, Any],
    issues: list[str],
) -> dict[str, Any]:
    rows = _read_rows(path, "source_mapped_runs", issues)
    if not rows:
        return {"exists": path.exists(), "path": _display(path), "row_count": 0}
    missing_columns = sorted(REQUIRED_RUN_COLUMNS - set(rows[0]))
    if missing_columns:
        issues.append(f"source_mapped_runs: missing columns {missing_columns}")
    expected_min_rows = (
        int(protocol_summary.get("instance_count") or 0)
        * int(protocol_summary.get("runs_per_instance") or 0)
        * max(1, len(protocol_summary.get("budgets") or []))
        * len(SOURCE_MAPPED_REQUIRED_PROFILES)
    )
    if expected_min_rows and len(rows) < expected_min_rows:
        issues.append(f"source_mapped_runs: row_count={len(rows)}; expected at least {expected_min_rows}")
    observed_profiles = {(row["algorithm"], row["config_label"]) for row in rows}
    missing_profiles = sorted(SOURCE_MAPPED_REQUIRED_PROFILES - observed_profiles)
    if missing_profiles:
        issues.append(f"source_mapped_runs: missing profiles {missing_profiles}")
    source_mapped_rows = 0
    source_mapped_best_updates = 0
    for index, row in enumerate(rows, start=2):
        _validate_common_row(row, f"source_mapped_runs line {index}", issues)
        if (row["algorithm"], row["config_label"]) == (
            "rvnd_vns_ils",
            "phase7_rvnd_vns_ils_2018_source_mapped",
        ):
            source_mapped_rows += 1
            if row.get("local_search_order_policy") != "rvnd_seeded_shuffle":
                issues.append(f"source_mapped_runs line {index}: source-mapped RVND row missing shuffle policy")
            signature = row.get("parameter_signature", "")
            for fragment in (
                "neighborhood_profile=phase7_rvnd_vns_ils_2018_source_mapped",
                "acceptance=non_worsening",
                "perturbation_profile=cars2018_vns",
            ):
                if fragment not in signature:
                    issues.append(f"source_mapped_runs line {index}: signature missing {fragment}")
            if row.get("fixed_route_dp_objective_evaluations") != "0":
                issues.append(f"source_mapped_runs line {index}: source-mapped 2018 row should not use fixed-route DP")
            counts = row.get("perturbation_operator_counts", "")
            for operator in (
                "cars2018_city_order_swap",
                "cars2018_car_count_shift",
                "cars2018_car_block_order_swap",
            ):
                if operator not in counts:
                    issues.append(f"source_mapped_runs line {index}: perturbation counts missing {operator}")
            source_mapped_best_updates += _as_int(row, "best_updates", f"source_mapped_runs line {index}", issues) or 0
        if (row["algorithm"], row["config_label"]) == ("alns_lns", "phase7_alns_lns_segment_dp"):
            if "segment_rebuild+fixed_route_dp" not in row.get("perturbation_operator_counts", ""):
                issues.append(f"source_mapped_runs line {index}: ALNS/LNS row missing segment_rebuild+fixed_route_dp count")
    if source_mapped_rows == 0:
        issues.append("source_mapped_runs: missing source-mapped RVND-VNS-ILS rows")
    return {
        "exists": True,
        "path": _display(path),
        "row_count": len(rows),
        "source_mapped_rows": source_mapped_rows,
        "source_mapped_best_updates": source_mapped_best_updates,
        "profiles": sorted(f"{algorithm}/{label}" for algorithm, label in observed_profiles),
    }


def _validate_protocol(path: Path, issues: list[str]) -> dict[str, Any]:
    if not path.exists():
        issues.append(f"protocol: missing {path}")
        return {"exists": False, "path": _display(path)}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("protocol_label") != "phase7_additional_algorithms_smoke_v1":
        issues.append(f"protocol: unexpected label {data.get('protocol_label')!r}")
    if data.get("status") != "executed":
        issues.append(f"protocol: status={data.get('status')!r}; expected 'executed'")
    if data.get("mandatory_2018_rvnd_vns_ils_source_status") != (
        "identified_primary_source_and_public_code_extraction_pending"
    ):
        issues.append("protocol: mandatory 2018 RVND-VNS-ILS source status must remain identified/extraction-pending")
    source = data.get("mandatory_2018_rvnd_vns_ils_source", {})
    expected_source = {
        "doi": "10.1109/CEC.2018.8477777",
        "doi_url": "https://doi.org/10.1109/CEC.2018.8477777",
        "public_code_url": "https://github.com/rio-group/RVND-VNS-ILS-heuristic",
        "checked_commit": "0d370c8f63e411434543ea8c07e2f7589a5c9ad8",
        "source_equivalence_status": "pending_source_mapped_port_or_compatibility_runner",
    }
    for key, expected in expected_source.items():
        if source.get(key) != expected:
            issues.append(f"protocol: mandatory_2018_rvnd_vns_ils_source.{key}={source.get(key)!r}; expected {expected!r}")
    validation = data.get("validation_track", {})
    expected_validation = {
        "semantic_profile": INTENDED_CORRECTED,
        "returnable_rule": "all",
        "exact_semantic_profile": INTENDED_CORRECTED,
    }
    for key, expected in expected_validation.items():
        if validation.get(key) != expected:
            issues.append(f"protocol: validation_track.{key}={validation.get(key)!r}; expected {expected!r}")
    profiles = {
        (profile.get("algorithm"), profile.get("config_label"))
        for profile in data.get("required_algorithm_profiles", [])
    }
    missing_profiles = sorted(REQUIRED_PROFILES - profiles)
    if missing_profiles:
        issues.append(f"protocol: missing required_algorithm_profiles {missing_profiles}")
    required_columns = set(data.get("required_columns", []))
    missing_columns = sorted(REQUIRED_RUN_COLUMNS - required_columns)
    if missing_columns:
        issues.append(f"protocol: missing required_columns {missing_columns}")
    outputs = data.get("outputs", {})
    for key in (
        "raw_runs",
        "by_instance",
        "summary",
        "pairwise_runs",
        "pairwise_by_instance",
        "pairwise_summary",
    ):
        if not outputs.get(key):
            issues.append(f"protocol: outputs.{key} missing")
    return {
        "exists": True,
        "path": _display(path),
        "protocol_label": data.get("protocol_label"),
        "status": data.get("status"),
        "profile_count": len(profiles),
        "instance_count": len(data.get("instances", [])),
        "budgets": data.get("budgets", []),
        "runs_per_instance": data.get("runs_per_instance"),
    }


def _validate_run_rows(
    path: Path,
    protocol_summary: dict[str, Any],
    issues: list[str],
) -> dict[str, Any]:
    rows = _read_rows(path, "runs", issues)
    if not rows:
        return {"exists": path.exists(), "path": _display(path), "row_count": 0}
    missing_columns = sorted(REQUIRED_RUN_COLUMNS - set(rows[0]))
    if missing_columns:
        issues.append(f"runs: missing columns {missing_columns}")

    expected_min_rows = (
        int(protocol_summary.get("instance_count") or 0)
        * int(protocol_summary.get("runs_per_instance") or 0)
        * max(1, len(protocol_summary.get("budgets") or []))
        * len(REQUIRED_PROFILES)
    )
    if expected_min_rows and len(rows) < expected_min_rows:
        issues.append(f"runs: row_count={len(rows)}; expected at least {expected_min_rows}")

    observed_profiles = {(row["algorithm"], row["config_label"]) for row in rows}
    missing_profiles = sorted(REQUIRED_PROFILES - observed_profiles)
    if missing_profiles:
        issues.append(f"runs: missing profiles {missing_profiles}")

    rvnd_exact_matches = 0
    for index, row in enumerate(rows, start=2):
        _validate_common_row(row, f"runs line {index}", issues)
        if (row["algorithm"], row["config_label"]) == ("rvnd_vns_ils", "phase7_rvnd_vns_ils_2018"):
            if row.get("local_search_order_policy") != "rvnd_seeded_shuffle":
                issues.append(f"runs line {index}: RVND profile missing rvnd_seeded_shuffle policy")
            if "neighborhood_profile=phase7_rvnd_vns_ils_2018" not in row.get("parameter_signature", ""):
                issues.append(f"runs line {index}: RVND signature missing phase7 profile")
            if row.get("gap_to_exact_percent") == "0.000000":
                rvnd_exact_matches += 1
        if (row["algorithm"], row["config_label"]) == ("alns_lns", "phase7_alns_lns_segment_dp"):
            if "perturbation_profile=alns_segment_rebuild_dp" not in row.get("parameter_signature", ""):
                issues.append(f"runs line {index}: ALNS/LNS signature missing segment DP profile")
            if "segment_rebuild+fixed_route_dp" not in row.get("perturbation_operator_counts", ""):
                issues.append(f"runs line {index}: ALNS/LNS row missing segment_rebuild+fixed_route_dp count")
            if _as_int(row, "fixed_route_dp_calls", f"runs line {index}", issues) == 0:
                issues.append(f"runs line {index}: ALNS/LNS row expected fixed_route_dp_calls > 0")

    return {
        "exists": True,
        "path": _display(path),
        "row_count": len(rows),
        "profiles": sorted(f"{algorithm}/{label}" for algorithm, label in observed_profiles),
        "phase7_method_profiles": sorted(
            f"{algorithm}/{label}"
            for algorithm, label in observed_profiles
            if (algorithm, label) in PHASE7_METHOD_PROFILES
        ),
        "rvnd_exact_match_runs": rvnd_exact_matches,
    }


def _validate_aggregate_rows(
    path: Path,
    label: str,
    issues: list[str],
    *,
    expected_profiles: set[tuple[str, str]] = REQUIRED_PROFILES,
) -> dict[str, Any]:
    rows = _read_rows(path, label, issues)
    if not rows:
        return {"exists": path.exists(), "path": _display(path), "row_count": 0}
    observed_profiles = {(row["algorithm"], row["config_label"]) for row in rows}
    missing_profiles = sorted(expected_profiles - observed_profiles)
    if missing_profiles:
        issues.append(f"{label}: missing profiles {missing_profiles}")
    for index, row in enumerate(rows, start=2):
        _validate_common_row(row, f"{label} line {index}", issues, require_status=False)
    return {"exists": True, "path": _display(path), "row_count": len(rows)}


def _validate_pairwise_rows(
    pairwise_runs: Path,
    pairwise_by_instance: Path,
    pairwise_summary: Path,
    issues: list[str],
    *,
    expected_candidates: set[tuple[str, str]] = PHASE7_METHOD_PROFILES,
) -> dict[str, Any]:
    run_rows = _read_rows(pairwise_runs, "pairwise_runs", issues)
    by_instance_rows = _read_rows(pairwise_by_instance, "pairwise_by_instance", issues)
    summary_rows = _read_rows(pairwise_summary, "pairwise_summary", issues)
    if not run_rows or not summary_rows:
        return {
            "pairwise_runs": {"exists": pairwise_runs.exists(), "row_count": len(run_rows)},
            "pairwise_summary": {"exists": pairwise_summary.exists(), "row_count": len(summary_rows)},
        }
    observed_candidates = {
        (row["candidate_algorithm"], row["candidate_config_label"])
        for row in summary_rows
    }
    missing = sorted(expected_candidates - observed_candidates)
    if missing:
        issues.append(f"pairwise_summary: missing candidate rows {missing}")
    for index, row in enumerate(summary_rows, start=2):
        if row.get("baseline_algorithm") != "ils" or row.get("baseline_config_label") != "phase7_ils_block_control":
            issues.append(f"pairwise_summary line {index}: unexpected baseline")
        if row.get("evidence_label") != "diagnostic_evidence":
            issues.append(f"pairwise_summary line {index}: evidence_label must be diagnostic_evidence")
        if row.get("work_units_kind") != "solution_cost_calls":
            issues.append(f"pairwise_summary line {index}: work_units_kind must be solution_cost_calls")
    return {
        "pairwise_runs": {"exists": True, "path": _display(pairwise_runs), "row_count": len(run_rows)},
        "pairwise_by_instance": {
            "exists": True,
            "path": _display(pairwise_by_instance),
            "row_count": len(by_instance_rows),
        },
        "pairwise_summary": {
            "exists": True,
            "path": _display(pairwise_summary),
            "row_count": len(summary_rows),
            "candidates": sorted(f"{algorithm}/{label}" for algorithm, label in observed_candidates),
        },
    }


def _validate_common_row(
    row: dict[str, str],
    label: str,
    issues: list[str],
    *,
    require_status: bool = True,
) -> None:
    if row.get("protocol_label") not in {
        "phase7_additional_algorithms_smoke_v1",
        "phase7_additional_algorithms_smoke_v1_pairwise",
        "phase7_rvnd_vns_ils_2018_source_mapped_smoke_v1",
        "phase7_rvnd_vns_ils_2018_source_mapped_smoke_v1_pairwise",
    }:
        issues.append(f"{label}: unexpected protocol_label={row.get('protocol_label')!r}")
    if row.get("semantic_profile", INTENDED_CORRECTED) != INTENDED_CORRECTED:
        issues.append(f"{label}: semantic_profile={row.get('semantic_profile')!r}; expected intended_corrected")
    if row.get("returnable_rule", "all") != "all":
        issues.append(f"{label}: returnable_rule={row.get('returnable_rule')!r}; expected all")
    if row.get("exact_semantic_profile", INTENDED_CORRECTED) != INTENDED_CORRECTED:
        issues.append(f"{label}: exact_semantic_profile={row.get('exact_semantic_profile')!r}; expected intended_corrected")
    if row.get("work_units_kind") != "solution_cost_calls":
        issues.append(f"{label}: work_units_kind={row.get('work_units_kind')!r}; expected solution_cost_calls")
    if require_status and row.get("status") != "ok":
        issues.append(f"{label}: status={row.get('status')!r}; expected ok")
    if row.get("evidence_label") != "diagnostic_evidence":
        issues.append(f"{label}: evidence_label={row.get('evidence_label')!r}; expected diagnostic_evidence")
    if row.get("analysis_scope") not in {
        "phase7_additional_algorithms_smoke",
        "phase7_additional_algorithms_pairwise_smoke",
        "phase7_source_mapped_rvnd_vns_ils_smoke",
        "phase7_source_mapped_rvnd_vns_ils_pairwise_smoke",
    }:
        issues.append(f"{label}: unexpected analysis_scope={row.get('analysis_scope')!r}")
    if row.get("over_budget") == "True":
        issues.append(f"{label}: over_budget=True")
    evaluations = _as_int(row, "evaluations", label, issues)
    max_evaluations = _as_int(row, "max_evaluations", label, issues)
    if evaluations is not None and max_evaluations is not None and evaluations > max_evaluations:
        issues.append(f"{label}: evaluations={evaluations} exceeds max_evaluations={max_evaluations}")


def _read_rows(path: Path, label: str, issues: list[str]) -> list[dict[str, str]]:
    if not path.exists():
        issues.append(f"{label}: missing {path}")
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        issues.append(f"{label}: no rows in {path}")
    return rows


def _as_int(row: dict[str, str], key: str, label: str, issues: list[str]) -> int | None:
    value = row.get(key)
    if value in (None, ""):
        return None
    try:
        return int(float(value))
    except ValueError:
        issues.append(f"{label}: {key}={value!r} is not numeric")
        return None


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--source-review", default=str(DEFAULT_SOURCE_REVIEW))
    parser.add_argument("--source-audit", default=str(DEFAULT_SOURCE_AUDIT))
    parser.add_argument("--runs", default=str(DEFAULT_RUNS))
    parser.add_argument("--by-instance", default=str(DEFAULT_BY_INSTANCE))
    parser.add_argument("--summary", default=str(DEFAULT_SUMMARY))
    parser.add_argument("--pairwise-runs", default=str(DEFAULT_PAIRWISE_RUNS))
    parser.add_argument("--pairwise-by-instance", default=str(DEFAULT_PAIRWISE_BY_INSTANCE))
    parser.add_argument("--pairwise-summary", default=str(DEFAULT_PAIRWISE_SUMMARY))
    parser.add_argument("--source-mapped-protocol", default=str(DEFAULT_SOURCE_MAPPED_PROTOCOL))
    parser.add_argument("--source-mapped-runs", default=str(DEFAULT_SOURCE_MAPPED_RUNS))
    parser.add_argument("--source-mapped-by-instance", default=str(DEFAULT_SOURCE_MAPPED_BY_INSTANCE))
    parser.add_argument("--source-mapped-summary", default=str(DEFAULT_SOURCE_MAPPED_SUMMARY))
    parser.add_argument("--source-mapped-pairwise-runs", default=str(DEFAULT_SOURCE_MAPPED_PAIRWISE_RUNS))
    parser.add_argument(
        "--source-mapped-pairwise-by-instance",
        default=str(DEFAULT_SOURCE_MAPPED_PAIRWISE_BY_INSTANCE),
    )
    parser.add_argument("--source-mapped-pairwise-summary", default=str(DEFAULT_SOURCE_MAPPED_PAIRWISE_SUMMARY))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


def _display(path: Path) -> str:
    return str(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path)


if __name__ == "__main__":
    raise SystemExit(main())
