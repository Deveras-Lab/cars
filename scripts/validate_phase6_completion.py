#!/usr/bin/env python3
"""Validate the Phase 6 GRASP/ILS implementation smoke gate."""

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
from graph_optimization.fixed_route import FixedRouteCarDPResult  # noqa: E402
from graph_optimization.grasp_vnd import GRASPVNDConfig, GRASPVNDResult, VNDResult  # noqa: E402
from graph_optimization.ils import ILSConfig, ILSResult, ils_neighborhoods_for_profile  # noqa: E402
from graph_optimization.local_search import (  # noqa: E402
    ALL_NEIGHBORHOODS,
    LocalSearchConfig,
    LocalSearchResult,
    RELOCATE,
    SEGMENT_REASSIGN,
    SWAP,
    TWO_OPT,
    TWO_OPT_SEGMENT_REOPT,
)


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase6_grasp_ils_telemetry_smoke_v1.json"
DEFAULT_RUNS = ROOT / "experiments" / "runs" / "phase6_grasp_ils_telemetry_smoke_v1_runs.csv"
DEFAULT_BY_INSTANCE = ROOT / "experiments" / "runs" / "phase6_grasp_ils_telemetry_smoke_v1_by_instance.csv"
DEFAULT_SUMMARY = ROOT / "experiments" / "runs" / "phase6_grasp_ils_telemetry_smoke_v1_summary.csv"

PHASE6_REQUIRED_NEIGHBORHOODS = {
    SWAP,
    RELOCATE,
    TWO_OPT,
    SEGMENT_REASSIGN,
    TWO_OPT_SEGMENT_REOPT,
}
REQUIRED_PROFILES = {
    ("grasp_vnd", "phase6_grasp_vnd"),
    ("ils", "phase6_ils_block"),
    ("ils", "phase6_ils_regret"),
    ("ils", "phase6_ils_route_segment_dp"),
    ("memetic", "phase6_memetic_control"),
}
PHASE6_IMPLEMENTATION_PROFILES = {
    ("grasp_vnd", "phase6_grasp_vnd"),
    ("ils", "phase6_ils_block"),
    ("ils", "phase6_ils_regret"),
    ("ils", "phase6_ils_route_segment_dp"),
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
    "over_budget",
    "work_units_kind",
    "budget_note",
    "evidence_label",
    "analysis_scope",
    "status",
}
REQUIRED_AGGREGATE_COLUMNS = {
    "mean_complete_evaluations",
    "mean_fixed_route_dp_calls",
    "mean_fixed_route_dp_states",
    "mean_fixed_route_dp_wall_s",
    "mean_fixed_route_dp_cpu_s",
    "mean_fixed_route_dp_objective_evaluations",
}


@dataclass(frozen=True)
class Phase6CompletionResult:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_completion(
        protocol=Path(args.protocol),
        runs=Path(args.runs),
        by_instance=Path(args.by_instance),
        summary=Path(args.summary),
    )
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase6 completion {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
        if result.issue_count > args.max_printed_issues:
            print(f"- ... {result.issue_count - args.max_printed_issues} additional issue(s) omitted")
    return 0 if result.issue_count == 0 else 2


def validate_completion(
    *,
    protocol: Path = DEFAULT_PROTOCOL,
    runs: Path = DEFAULT_RUNS,
    by_instance: Path = DEFAULT_BY_INSTANCE,
    summary: Path = DEFAULT_SUMMARY,
) -> Phase6CompletionResult:
    issues: list[str] = []
    implementation = _validate_implementation_contracts(issues)
    protocol_summary = _validate_protocol(protocol, issues)
    run_summary = _validate_run_rows(runs, protocol_summary, issues)
    by_instance_summary = _validate_aggregate_rows(by_instance, "by_instance", issues)
    summary_summary = _validate_aggregate_rows(summary, "summary", issues)
    passed = not issues
    payload = {
        "completion_status": "phase6_grasp_ils_smoke_complete" if passed else "not_complete",
        "phase6_gate_status": "passed" if passed else "not_passed",
        "phase7_gate_status": "unblocked" if passed else "blocked",
        "implementation_contracts": implementation,
        "protocol": protocol_summary,
        "runs": run_summary,
        "by_instance": by_instance_summary,
        "summary": summary_summary,
        "anti_claims": [
            "This validates the Phase 6 implementation and telemetry smoke, not a final benchmark.",
            "It does not claim top-2 validation or final holdout performance.",
            "It does not reopen historical euclidean reproduction; Path C remains in force.",
        ],
    }
    return Phase6CompletionResult(len(issues), issues, payload)


def _validate_implementation_contracts(issues: list[str]) -> dict[str, Any]:
    missing = sorted(PHASE6_REQUIRED_NEIGHBORHOODS - set(ALL_NEIGHBORHOODS))
    if missing:
        issues.append(f"implementation: local-search ALL_NEIGHBORHOODS missing {missing}")

    phase6_profile = set(ils_neighborhoods_for_profile("phase6_route_segment_dp"))
    profile_missing = sorted(PHASE6_REQUIRED_NEIGHBORHOODS - phase6_profile)
    if profile_missing:
        issues.append(f"implementation: phase6_route_segment_dp missing {profile_missing}")

    dataclass_expectations = {
        "FixedRouteCarDPResult": (FixedRouteCarDPResult, {"cpu_s"}),
        "LocalSearchConfig": (LocalSearchConfig, {"max_wall_time_s"}),
        "LocalSearchResult": (LocalSearchResult, _telemetry_fields()),
        "GRASPVNDConfig": (GRASPVNDConfig, {"max_wall_time_s"}),
        "VNDResult": (VNDResult, _telemetry_fields()),
        "GRASPVNDResult": (GRASPVNDResult, _telemetry_fields()),
        "ILSConfig": (ILSConfig, {"max_wall_time_s"}),
        "ILSResult": (ILSResult, _telemetry_fields()),
    }
    for label, (klass, expected_fields) in dataclass_expectations.items():
        fields = set(getattr(klass, "__dataclass_fields__", {}))
        missing_fields = sorted(expected_fields - fields)
        if missing_fields:
            issues.append(f"implementation: {label} missing fields {missing_fields}")

    return {
        "required_neighborhoods": sorted(PHASE6_REQUIRED_NEIGHBORHOODS),
        "phase6_route_segment_dp": list(ils_neighborhoods_for_profile("phase6_route_segment_dp")),
        "telemetry_fields": sorted(_telemetry_fields()),
    }


def _validate_protocol(path: Path, issues: list[str]) -> dict[str, Any]:
    if not path.exists():
        issues.append(f"protocol: missing {path}")
        return {"exists": False, "path": _display(path)}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("protocol_label") != "phase6_grasp_ils_telemetry_smoke_v1":
        issues.append(f"protocol: unexpected label {data.get('protocol_label')!r}")
    if data.get("status") != "executed":
        issues.append(f"protocol: status={data.get('status')!r}; expected 'executed'")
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
    headers = set(rows[0])
    missing_columns = sorted(REQUIRED_RUN_COLUMNS - headers)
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

    for index, row in enumerate(rows, start=2):
        _validate_common_row(row, f"runs line {index}", issues)
        evaluations = _as_int(row, "evaluations", f"runs line {index}", issues)
        complete = _as_int(row, "complete_evaluations", f"runs line {index}", issues)
        dp_objective = _as_int(row, "fixed_route_dp_objective_evaluations", f"runs line {index}", issues)
        if evaluations is not None and complete is not None and dp_objective is not None:
            if evaluations != complete + dp_objective:
                issues.append(
                    f"runs line {index}: evaluations={evaluations}; expected "
                    f"complete_evaluations + fixed_route_dp_objective_evaluations = {complete + dp_objective}"
                )
        for field in (
            "fixed_route_dp_calls",
            "fixed_route_dp_states",
            "fixed_route_dp_wall_s",
            "fixed_route_dp_cpu_s",
            "fixed_route_dp_objective_evaluations",
        ):
            value = _as_float(row, field, f"runs line {index}", issues)
            if value is not None and value < 0:
                issues.append(f"runs line {index}: {field}={value}; expected non-negative")

    for algorithm, config_label in PHASE6_IMPLEMENTATION_PROFILES:
        profile_rows = [
            row for row in rows
            if row["algorithm"] == algorithm and row["config_label"] == config_label
        ]
        if not profile_rows:
            continue
        if not any(_float(row["fixed_route_dp_calls"]) > 0 for row in profile_rows):
            issues.append(f"runs: {config_label} has no fixed_route_dp_calls > 0")
        if not any(_float(row["fixed_route_dp_objective_evaluations"]) > 0 for row in profile_rows):
            issues.append(f"runs: {config_label} has no fixed_route_dp_objective_evaluations > 0")

    regret_rows = [row for row in rows if row["config_label"] == "phase6_ils_regret"]
    if regret_rows and not any("route_block+regret" in row.get("perturbation_operator_counts", "") for row in regret_rows):
        issues.append("runs: phase6_ils_regret did not record route_block+regret operator counts")
    route_segment_rows = [row for row in rows if row["config_label"] == "phase6_ils_route_segment_dp"]
    if route_segment_rows and not all("neighborhood_profile=phase6_route_segment_dp" in row["parameter_signature"] for row in route_segment_rows):
        issues.append("runs: phase6_ils_route_segment_dp parameter_signature lacks phase6_route_segment_dp")

    return {
        "exists": True,
        "path": _display(path),
        "row_count": len(rows),
        "profiles": sorted(f"{algorithm}:{label}" for algorithm, label in observed_profiles),
    }


def _validate_aggregate_rows(path: Path, label: str, issues: list[str]) -> dict[str, Any]:
    rows = _read_rows(path, label, issues)
    if not rows:
        return {"exists": path.exists(), "path": _display(path), "row_count": 0}
    headers = set(rows[0])
    missing = sorted((REQUIRED_AGGREGATE_COLUMNS | {"algorithm", "config_label", "over_budget_runs"}) - headers)
    if missing:
        issues.append(f"{label}: missing columns {missing}")
    observed_profiles = {(row["algorithm"], row["config_label"]) for row in rows}
    missing_profiles = sorted(REQUIRED_PROFILES - observed_profiles)
    if missing_profiles:
        issues.append(f"{label}: missing profiles {missing_profiles}")
    for index, row in enumerate(rows, start=2):
        _validate_common_row(row, f"{label} line {index}", issues, require_status=False)
        over_budget_runs = _as_int(row, "over_budget_runs", f"{label} line {index}", issues)
        if over_budget_runs not in (None, 0):
            issues.append(f"{label} line {index}: over_budget_runs={over_budget_runs}; expected 0")
    return {
        "exists": True,
        "path": _display(path),
        "row_count": len(rows),
        "profiles": sorted(f"{algorithm}:{profile}" for algorithm, profile in observed_profiles),
    }


def _validate_common_row(
    row: dict[str, str],
    prefix: str,
    issues: list[str],
    *,
    require_status: bool = True,
) -> None:
    expected = {
        "protocol_label": "phase6_grasp_ils_telemetry_smoke_v1",
        "semantic_profile": INTENDED_CORRECTED,
        "returnable_rule": "all",
        "exact_semantic_profile": INTENDED_CORRECTED,
        "work_units_kind": "solution_cost_calls",
        "budget_note": "phase6_hard_solution_cost_call_telemetry_smoke",
        "evidence_label": "diagnostic_evidence",
        "analysis_scope": "phase6_grasp_ils_telemetry_smoke",
    }
    for key, value in expected.items():
        if key in row and row[key] != value:
            issues.append(f"{prefix}: {key}={row[key]!r}; expected {value!r}")
    if require_status and row.get("status") != "ok":
        issues.append(f"{prefix}: status={row.get('status')!r}; expected 'ok'")
    if row.get("class") and row["class"] != "noneuclidean":
        issues.append(f"{prefix}: class={row['class']!r}; expected 'noneuclidean'")
    if row.get("over_budget") == "True":
        issues.append(f"{prefix}: over_budget=True")


def _telemetry_fields() -> set[str]:
    return {
        "complete_evaluations",
        "fixed_route_dp_calls",
        "fixed_route_dp_states",
        "fixed_route_dp_wall_s",
        "fixed_route_dp_cpu_s",
        "fixed_route_dp_objective_evaluations",
    }


def _read_rows(path: Path, label: str, issues: list[str]) -> list[dict[str, str]]:
    if not path.exists():
        issues.append(f"{label}: missing {path}")
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _as_int(row: dict[str, str], key: str, prefix: str, issues: list[str]) -> int | None:
    try:
        return int(row[key])
    except (KeyError, ValueError):
        issues.append(f"{prefix}: {key}={row.get(key)!r}; expected integer")
        return None


def _as_float(row: dict[str, str], key: str, prefix: str, issues: list[str]) -> float | None:
    try:
        return float(row[key])
    except (KeyError, ValueError):
        issues.append(f"{prefix}: {key}={row.get(key)!r}; expected number")
        return None


def _float(value: str) -> float:
    return 0.0 if value == "" else float(value)


def _display(path: Path) -> str:
    return str(path.relative_to(ROOT) if path.is_absolute() and path.is_relative_to(ROOT) else path)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--runs", default=str(DEFAULT_RUNS))
    parser.add_argument("--by-instance", default=str(DEFAULT_BY_INSTANCE))
    parser.add_argument("--summary", default=str(DEFAULT_SUMMARY))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=12)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
