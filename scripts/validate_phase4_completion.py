#!/usr/bin/env python3
"""Validate the Phase 4 reproduction gate and report GLPK ledger state."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.compare_published_results import strict_gate_issues  # noqa: E402
from scripts.validate_glpk_reproduction_protocol import PAPER_PROFILES, TASK_COUNT, TIME_LIMIT_S  # noqa: E402
from scripts.validate_glpk_run_manifest import validate_manifest  # noqa: E402
from scripts.validate_phase4_protocol_execution import validate_execution_log  # noqa: E402
from scripts.validate_phase4_readiness import validate_readiness  # noqa: E402


PAPER_PROFILES_CSV = ",".join(PAPER_PROFILES)

DEFAULT_PROTOCOL_EXECUTION_LOG = ROOT / "experiments" / "runs" / "raw" / "phase4_protocol_execution_v1.jsonl"
DEFAULT_HISTORICAL_RUNS = ROOT / "experiments" / "runs" / "raw" / "phase4_historical_glpk455_10000_runs.csv"
DEFAULT_HISTORICAL_PLAN = ROOT / "experiments" / "runs" / "raw" / "phase4_historical_glpk455_10000" / "run_plan.json"
DEFAULT_HISTORICAL_EVENTS = ROOT / "experiments" / "runs" / "raw" / "phase4_historical_glpk455_10000" / "run_events.jsonl"
DEFAULT_HISTORICAL_COMPARISON = ROOT / "experiments" / "runs" / "raw" / "phase4_historical_glpk455_10000_comparison.csv"
DEFAULT_HISTORICAL_REPORT = ROOT / "experiments" / "runs" / "raw" / "phase4_historical_glpk455_10000_gate_report.json"
DEFAULT_HISTORICAL_SUMMARIES = ROOT / "experiments" / "runs" / "raw" / "phase4_historical_glpk455_10000" / "summaries"

DEFAULT_MODERN_RUNS = ROOT / "experiments" / "runs" / "raw" / "phase4_modern_glpk50_10000_runs.csv"
DEFAULT_MODERN_PLAN = ROOT / "experiments" / "runs" / "raw" / "phase4_modern_glpk50_10000" / "run_plan.json"
DEFAULT_MODERN_EVENTS = ROOT / "experiments" / "runs" / "raw" / "phase4_modern_glpk50_10000" / "run_events.jsonl"
DEFAULT_MODERN_COMPARISON = ROOT / "experiments" / "runs" / "raw" / "phase4_modern_glpk50_10000_comparison.csv"
DEFAULT_MODERN_REPORT = ROOT / "experiments" / "runs" / "raw" / "phase4_modern_glpk50_10000_gate_report.json"

DEFAULT_TRUE_OPTIMA = ROOT / "data" / "published" / "literature_true_optima.csv"
DEFAULT_DP_VALIDATION = ROOT / "experiments" / "runs" / "phase4_literature_true_optima_dp_validation.csv"
DEFAULT_PATH_C_COMPARISON = ROOT / "experiments" / "runs" / "phase4_path_c_published_comparison_grid.csv"
DEFAULT_PHASE4_REPORT = ROOT / "docs" / "PHASE4_REPRODUCTION_REPORT.md"

EUCLIDEAN_PATH_C_LABEL = "euclidean_variant_not_reproducible_generator_unavailable"
NONEUCLIDEAN_REPRODUCED_LABEL = "reproduced_paper_odd_returns"
TRUE_OPTIMUM_MATCH_LABEL = "matches_true_optima_unrestricted"
DP_EVIDENCE_LABEL = "validated_reproduction"
DP_PATH_C_EVIDENCE_LABELS = f"{TRUE_OPTIMUM_MATCH_LABEL};{NONEUCLIDEAN_REPRODUCED_LABEL}"

EXPECTED_TRUE_OPTIMA = {
    "Mauritania10e": ("euclidean", "10", "2", "540"),
    "Colombia11e": ("euclidean", "11", "2", "620"),
    "Angola12e": ("euclidean", "12", "2", "719"),
    "Peru13e": ("euclidean", "13", "2", "672"),
    "Libia14e": ("euclidean", "14", "2", "730"),
    "Congo15e": ("euclidean", "15", "2", "756"),
    "Argentina16e": ("euclidean", "16", "2", "955"),
    "BrasilRJ14e": ("euclidean", "14", "2", "294"),
    "BrasilRN16e": ("euclidean", "16", "2", "375"),
    "Mauritania10n": ("noneuclidean", "10", "2", "571"),
    "Colombia11n": ("noneuclidean", "11", "2", "639"),
    "Angola12n": ("noneuclidean", "12", "2", "656"),
    "Peru13n": ("noneuclidean", "13", "2", "693"),
    "Libia14n": ("noneuclidean", "14", "2", "760"),
    "Congo15n": ("noneuclidean", "15", "2", "886"),
    "Argentina16n": ("noneuclidean", "16", "2", "894"),
    "BrasilRJ14n": ("noneuclidean", "14", "2", "167"),
    "BrasilRN16n": ("noneuclidean", "16", "2", "188"),
}

EXPECTED_DP_ANCHORS = {
    "Mauritania10n": ("571", "612", "41"),
    "Colombia11n": ("639", "639", "0"),
    "Angola12n": ("656", "671", "15"),
    "Peru13n": ("693", "707", "14"),
}


@dataclass(frozen=True)
class CompletionResult:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_completion(
        skip_readiness=args.skip_readiness,
        skip_environment=args.skip_environment,
        protocol_execution_log=Path(args.protocol_execution_log),
        historical_runs=Path(args.historical_runs),
        historical_plan=Path(args.historical_plan),
        historical_events=Path(args.historical_events),
        historical_summaries=Path(args.historical_summaries),
        historical_comparison=Path(args.historical_comparison),
        historical_report=Path(args.historical_report),
        modern_runs=Path(args.modern_runs),
        modern_plan=Path(args.modern_plan),
        modern_events=Path(args.modern_events),
        modern_comparison=Path(args.modern_comparison),
        modern_report=Path(args.modern_report),
        literature_true_optima=Path(args.literature_true_optima),
        dp_validation=Path(args.dp_validation),
        path_c_comparison=Path(args.path_c_comparison),
        phase4_report=Path(args.phase4_report),
        strict_ledger=args.strict_ledger,
    )
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase4 completion {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
        if result.issue_count > args.max_printed_issues:
            print(f"- ... {result.issue_count - args.max_printed_issues} additional issue(s) omitted")
        ledger_count = int(result.summary.get("glpk_ledger_issue_count", 0))
        if result.issue_count == 0 and ledger_count:
            print(f"GLPK ledger incomplete: {ledger_count} non-fatal issue(s)")
    return 0 if result.issue_count == 0 else 2


def validate_completion(
    *,
    skip_readiness: bool = False,
    skip_environment: bool = False,
    protocol_execution_log: Path = DEFAULT_PROTOCOL_EXECUTION_LOG,
    historical_runs: Path = DEFAULT_HISTORICAL_RUNS,
    historical_plan: Path = DEFAULT_HISTORICAL_PLAN,
    historical_events: Path = DEFAULT_HISTORICAL_EVENTS,
    historical_summaries: Path = DEFAULT_HISTORICAL_SUMMARIES,
    historical_comparison: Path = DEFAULT_HISTORICAL_COMPARISON,
    historical_report: Path = DEFAULT_HISTORICAL_REPORT,
    modern_runs: Path = DEFAULT_MODERN_RUNS,
    modern_plan: Path = DEFAULT_MODERN_PLAN,
    modern_events: Path = DEFAULT_MODERN_EVENTS,
    modern_comparison: Path = DEFAULT_MODERN_COMPARISON,
    modern_report: Path = DEFAULT_MODERN_REPORT,
    literature_true_optima: Path = DEFAULT_TRUE_OPTIMA,
    dp_validation: Path = DEFAULT_DP_VALIDATION,
    path_c_comparison: Path = DEFAULT_PATH_C_COMPARISON,
    phase4_report: Path = DEFAULT_PHASE4_REPORT,
    strict_ledger: bool = False,
) -> CompletionResult:
    reproduction_issues: list[str] = []
    ledger_issues: list[str] = []
    readiness_summary: dict[str, Any] | None = None
    if not skip_readiness:
        readiness = validate_readiness(skip_environment=skip_environment)
        readiness_summary = readiness.summary
        ledger_issues.extend(f"readiness: {issue}" for issue in readiness.issues)
    reproduction_summary = _validate_reproduction_gate(
        literature_true_optima=literature_true_optima,
        dp_validation=dp_validation,
        path_c_comparison=path_c_comparison,
        phase4_report=phase4_report,
        issues=reproduction_issues,
    )
    protocol_execution = validate_execution_log(
        log_path=protocol_execution_log,
        require_log=True,
        require_long_terminal=True,
        allow_in_progress_command_kinds=("phase4_completion",),
    )
    ledger_issues.extend(f"protocol_execution: {issue}" for issue in protocol_execution.issues)
    historical_summary = _validate_track(
        label="historical_glpk455_10000",
        runs=historical_runs,
        plan=historical_plan,
        events=historical_events,
        summaries=historical_summaries,
        comparison=historical_comparison,
        report=historical_report,
        solver_track="glpk_4_55_legacy",
        allowed_flags=("published_status_missing",),
        issues=ledger_issues,
    )
    modern_summary = _validate_track(
        label="modern_glpk50_10000",
        runs=modern_runs,
        plan=modern_plan,
        events=modern_events,
        summaries=None,
        comparison=modern_comparison,
        report=modern_report,
        solver_track="glpk_5_0_modern",
        allowed_flags=("published_status_missing", "solver_track_mismatch", "solver_version_mismatch"),
        issues=ledger_issues,
    )
    issues = list(reproduction_issues)
    if strict_ledger:
        issues.extend(f"strict_ledger: {issue}" for issue in ledger_issues)
    reproduction_passed = not reproduction_issues
    ledger_complete = not ledger_issues
    summary = {
        "completion_status": "phase4_reproduction_complete" if reproduction_passed else "not_complete",
        "phase4_gate_status": "passed" if reproduction_passed else "not_passed",
        "phase5_gate_status": "unblocked" if reproduction_passed else "blocked",
        "glpk_ledger_status": "complete" if ledger_complete else "incomplete",
        "strict_ledger": strict_ledger,
        "expected_task_count_per_track": TASK_COUNT,
        "expected_time_limit_s": TIME_LIMIT_S,
        "paper_profiles": list(PAPER_PROFILES),
        "reproduction_gate": reproduction_summary,
        "readiness": readiness_summary,
        "protocol_execution": protocol_execution.summary,
        "tracks": [historical_summary, modern_summary],
        "reproduction_issue_count": len(reproduction_issues),
        "glpk_ledger_issue_count": len(ledger_issues),
        "glpk_ledger_issues": ledger_issues,
        "anti_claims": [
            "This validator does not run solvers or generate comparison outputs.",
            "Phase 4 reproduction is gated by literature true optima, exact DP anchors, Path C labels, and report provenance.",
            "GLPK sweep completeness is tracked as a ledger; by default it is not a Phase 5 blocker.",
            "A valid runner execution log is provenance only, not reproduction evidence.",
            "No TIME_LIMIT or ERROR incumbent is an optimality certificate.",
        ],
    }
    return CompletionResult(len(issues), issues, summary)


def _validate_reproduction_gate(
    *,
    literature_true_optima: Path,
    dp_validation: Path,
    path_c_comparison: Path,
    phase4_report: Path,
    issues: list[str],
) -> dict[str, Any]:
    true_optima_summary = _validate_true_optima(literature_true_optima, issues)
    dp_summary = _validate_dp_validation(dp_validation, issues)
    path_c_summary = _validate_path_c_comparison(path_c_comparison, issues)
    report_summary = _validate_phase4_report(phase4_report, issues)
    return {
        "status": "passed" if not issues else "failed",
        "literature_true_optima": true_optima_summary,
        "dp_validation": dp_summary,
        "path_c_comparison": path_c_summary,
        "phase4_report": report_summary,
    }


def _validate_true_optima(path: Path, issues: list[str]) -> dict[str, Any]:
    label = "reproduction: literature true optima"
    if not path.exists():
        issues.append(f"{label}: missing artifact: {_display(path)}")
        return {"path": _display(path), "exists": False}
    rows = _read_csv_checked(path, issues, label)
    by_instance = {row.get("instance", ""): row for row in rows if row.get("instance")}
    if len(rows) != len(EXPECTED_TRUE_OPTIMA):
        issues.append(f"{label}: row_count={len(rows)}; expected {len(EXPECTED_TRUE_OPTIMA)}")
    if len(by_instance) != len(rows):
        issues.append(f"{label}: duplicate or blank instance rows found")
    missing = sorted(set(EXPECTED_TRUE_OPTIMA) - set(by_instance))
    extra = sorted(set(by_instance) - set(EXPECTED_TRUE_OPTIMA))
    if missing:
        issues.append(f"{label}: missing expected instances: {missing}")
    if extra:
        issues.append(f"{label}: unexpected instances: {extra}")
    for instance, (expected_class, n_cities, n_cars, optimum) in EXPECTED_TRUE_OPTIMA.items():
        row = by_instance.get(instance)
        if row is None:
            continue
        expected_values = {
            "class": expected_class,
            "semantic_profile": "intended_corrected",
            "n_cities": n_cities,
            "n_cars": n_cars,
            "true_optimum": optimum,
            "table": "IntechOpen Table 1; RAIRO-RO Table 3",
            "method": "backtrack/MTZ/P2/MILS",
            "proven": "true",
        }
        for key, expected_value in expected_values.items():
            if row.get(key) != expected_value:
                issues.append(f"{label}: {instance} {key}={row.get(key)!r}; expected {expected_value!r}")
        source = row.get("source", "")
        if "Goldbarg" not in source or "Dias" not in source:
            issues.append(f"{label}: {instance} source lacks Goldbarg/Dias provenance")
    return {
        "path": _display(path),
        "exists": True,
        "row_count": len(rows),
        "instance_count": len(by_instance),
        "class_counts": _counts(row.get("class", "") for row in rows),
    }


def _validate_dp_validation(path: Path, issues: list[str]) -> dict[str, Any]:
    label = "reproduction: corrected DP validation"
    if not path.exists():
        issues.append(f"{label}: missing artifact: {_display(path)}")
        return {"path": _display(path), "exists": False}
    rows = _read_csv_checked(path, issues, label)
    by_instance = {row.get("instance", ""): row for row in rows if row.get("instance")}
    if set(by_instance) != set(EXPECTED_DP_ANCHORS):
        issues.append(
            f"{label}: instance set={sorted(by_instance)}; expected {sorted(EXPECTED_DP_ANCHORS)}"
        )
    for instance, (true_value, sbpo_value, delta) in EXPECTED_DP_ANCHORS.items():
        row = by_instance.get(instance)
        if row is None:
            continue
        expected_values = {
            "class": "noneuclidean",
            "semantic_profile": "intended_corrected",
            "unrestricted_return_profile": "all",
            "sbpo_return_profile": "paper_odd",
            "true_optimum": true_value,
            "sbpo2025_value": sbpo_value,
            "dp_unrestricted_cost": true_value,
            "dp_paper_odd_cost": sbpo_value,
            "delta_sbpo_minus_true": delta,
            "all_matches_true_optimum": "true",
            "odd_matches_sbpo2025": "true",
            "oracle": "corrected_exact_dp",
            "evidence_label": DP_EVIDENCE_LABEL,
            "path_c_evidence_labels": DP_PATH_C_EVIDENCE_LABELS,
            "status": "ok",
        }
        for key, expected_value in expected_values.items():
            if row.get(key) != expected_value:
                issues.append(f"{label}: {instance} {key}={row.get(key)!r}; expected {expected_value!r}")
    return {
        "path": _display(path),
        "exists": True,
        "row_count": len(rows),
        "instance_count": len(by_instance),
        "status_counts": _counts(row.get("status", "") for row in rows),
    }


def _validate_path_c_comparison(path: Path, issues: list[str]) -> dict[str, Any]:
    label = "reproduction: Path C comparison grid"
    if not path.exists():
        issues.append(f"{label}: missing artifact: {_display(path)}")
        return {"path": _display(path), "exists": False}
    rows = _read_csv_checked(path, issues, label)
    if len(rows) != 290:
        issues.append(f"{label}: row_count={len(rows)}; expected 290")
    blank_semantic = sum(1 for row in rows if not row.get("semantic_profile"))
    if blank_semantic:
        issues.append(f"{label}: blank semantic_profile rows={blank_semantic}")
    for row in rows:
        instance = row.get("instance_id", "<blank>")
        instance_class = row.get("class", "")
        evidence_label = row.get("evidence_label", "")
        if instance_class == "euclidean" and evidence_label != EUCLIDEAN_PATH_C_LABEL:
            issues.append(f"{label}: {instance} euclidean evidence_label={evidence_label!r}")
        if instance_class == "noneuclidean" and evidence_label != NONEUCLIDEAN_REPRODUCED_LABEL:
            issues.append(f"{label}: {instance} noneuclidean evidence_label={evidence_label!r}")
        if instance in EXPECTED_DP_ANCHORS and row.get("true_optimum_label") != TRUE_OPTIMUM_MATCH_LABEL:
            issues.append(f"{label}: {instance} true_optimum_label={row.get('true_optimum_label')!r}")
        if row.get("run_status") == "TIME_LIMIT" and _row_claims_optimal(row):
            issues.append(f"{label}: {instance} TIME_LIMIT row is labeled optimal")
    return {
        "path": _display(path),
        "exists": True,
        "row_count": len(rows),
        "class_counts": _counts(row.get("class", "") for row in rows),
        "evidence_labels": _counts(row.get("evidence_label", "") for row in rows),
        "true_optimum_labels": _counts(row.get("true_optimum_label", "") for row in rows),
    }


def _validate_phase4_report(path: Path, issues: list[str]) -> dict[str, Any]:
    label = "reproduction: Phase 4 report"
    if not path.exists():
        issues.append(f"{label}: missing artifact: {_display(path)}")
        return {"path": _display(path), "exists": False}
    text = path.read_text(encoding="utf-8")
    required_fragments = (
        "Phase 4 is finalized around the literature true-optima anchor and SD-12 Path C.",
        "The non-euclidean class is reproduced",
        EUCLIDEAN_PATH_C_LABEL,
        "No time-limited GLPK incumbent is labeled optimal",
        "Goldbarg",
        "Dias",
        "docs/SD12_EUCLIDEAN_RESOLUTION.md",
    )
    for fragment in required_fragments:
        if fragment not in text:
            issues.append(f"{label}: missing required fragment {fragment!r}")
    return {"path": _display(path), "exists": True, "bytes": path.stat().st_size}


def _row_claims_optimal(row: dict[str, str]) -> bool:
    forbidden_exact = {"optimal", "proved_optimal", "certified_optimal", "solver_optimal"}
    for key in ("published_optimality_label", "true_optimum_label", "classification", "evidence_label"):
        value = row.get(key, "").strip().lower()
        if value in forbidden_exact:
            return True
    return False


def _validate_track(
    *,
    label: str,
    runs: Path,
    plan: Path,
    events: Path,
    summaries: Path | None,
    comparison: Path,
    report: Path,
    solver_track: str,
    allowed_flags: tuple[str, ...],
    issues: list[str],
) -> dict[str, Any]:
    track_issues_start = len(issues)
    artifacts = {
        "runs": runs,
        "plan": plan,
        "events": events,
        "comparison": comparison,
        "report": report,
    }
    if summaries is not None:
        artifacts["summaries"] = summaries
    for name, path in artifacts.items():
        if not path.exists():
            issues.append(f"{label}: missing {name} artifact: {_display(path)}")
    if summaries is not None and summaries.exists():
        summary_count = len(list(summaries.glob("*.json")))
        if summary_count < TASK_COUNT:
            issues.append(f"{label}: summaries directory has {summary_count} JSON files; expected at least {TASK_COUNT}")
    manifest_summary: dict[str, Any] | None = None
    if runs.exists() and plan.exists() and events.exists():
        manifest_result = validate_manifest(
            plan_path=plan,
            events_path=events,
            runs_path=runs,
            strict_gate=True,
            expected_solver_track=solver_track,
            expected_time_limit_s=TIME_LIMIT_S,
            expected_task_count=TASK_COUNT,
            expected_instance_count=58,
            expected_profiles=PAPER_PROFILES,
        )
        manifest_summary = manifest_result.summary
        issues.extend(f"{label}: manifest: {issue}" for issue in manifest_result.issues)
    comparison_summary: dict[str, Any] | None = None
    if comparison.exists():
        comparison_rows = _read_csv(comparison)
        comparison_summary = _comparison_summary(comparison_rows)
        comparison_issues = strict_gate_issues(
            comparison_rows,
            expected_solver_track=solver_track,
            expected_time_limit_s=TIME_LIMIT_S,
            expected_instance_count=58,
            expected_profiles=PAPER_PROFILES,
            allowed_flags=allowed_flags,
        )
        issues.extend(f"{label}: comparison: {issue}" for issue in comparison_issues)
    report_summary: dict[str, Any] | None = None
    if report.exists():
        report_summary = _validate_gate_report(
            report,
            label=label,
            solver_track=solver_track,
            allowed_flags=allowed_flags,
            issues=issues,
            runs=runs,
            plan=plan,
            events=events,
            comparison=comparison,
        )
    return {
        "label": label,
        "solver_track": solver_track,
        "status": "passed" if len(issues) == track_issues_start else "failed",
        "artifacts": {name: {"path": _display(path), "exists": path.exists()} for name, path in artifacts.items()},
        "manifest": manifest_summary,
        "comparison": comparison_summary,
        "gate_report": report_summary,
    }


def _validate_gate_report(
    path: Path,
    *,
    label: str,
    solver_track: str,
    allowed_flags: tuple[str, ...],
    issues: list[str],
    runs: Path | None = None,
    plan: Path | None = None,
    events: Path | None = None,
    comparison: Path | None = None,
) -> dict[str, Any]:
    payload = _read_json(path, issues, f"{label}: gate report")
    if not payload:
        return {"path": _display(path), "status": "invalid"}
    expected = {
        "schema_version": "published_comparison_gate_report_v1",
        "status": "passed",
        "gate_status": "passed",
        "strict_gate": True,
        "exit_code": 0,
        "issue_count": 0,
        "manifest_issue_count": 0,
        "comparison_issue_count": 0,
        "strict_solver_track": solver_track,
        "strict_time_limit_s": TIME_LIMIT_S,
        "strict_expected_instances": 58,
    }
    for key, expected_value in expected.items():
        if payload.get(key) != expected_value:
            issues.append(f"{label}: gate report {key}={payload.get(key)!r}; expected {expected_value!r}")
    if payload.get("reproduction_success") is not False:
        issues.append(f"{label}: gate report reproduction_success must remain false, got {payload.get('reproduction_success')!r}")
    if runs is not None:
        _validate_gate_report_artifact(payload, ("input_artifacts", "runs", 0), runs, f"{label}: gate report runs artifact", issues)
    if plan is not None:
        _validate_gate_report_artifact(payload, ("input_artifacts", "manifest_plan"), plan, f"{label}: gate report manifest_plan artifact", issues)
    if events is not None:
        _validate_gate_report_artifact(payload, ("input_artifacts", "manifest_events"), events, f"{label}: gate report manifest_events artifact", issues)
    if comparison is not None:
        _validate_gate_report_artifact(payload, ("comparison_artifact",), comparison, f"{label}: gate report comparison artifact", issues)
        if payload.get("comparison_output_path") != _display(comparison):
            issues.append(
                f"{label}: gate report comparison_output_path={payload.get('comparison_output_path')!r}; "
                f"expected {_display(comparison)!r}"
            )
        expected_comparison_hash = _sha256_file(comparison) if comparison.exists() and comparison.is_file() else ""
        if payload.get("comparison_output_sha256") != expected_comparison_hash:
            issues.append(f"{label}: gate report comparison_output_sha256 does not match comparison artifact")
    observed_profiles = tuple(payload.get("strict_expected_profiles", []))
    if observed_profiles != PAPER_PROFILES:
        issues.append(f"{label}: gate report strict_expected_profiles={observed_profiles!r}; expected {PAPER_PROFILES!r}")
    observed_flags = tuple(payload.get("strict_allowed_flags", []))
    if observed_flags != allowed_flags:
        issues.append(f"{label}: gate report strict_allowed_flags={observed_flags!r}; expected {allowed_flags!r}")
    scope = payload.get("scope_summary", {})
    if isinstance(scope, dict):
        if scope.get("observed_row_count") != TASK_COUNT:
            issues.append(f"{label}: gate report observed_row_count={scope.get('observed_row_count')!r}; expected {TASK_COUNT}")
        if scope.get("observed_instance_count") != 58:
            issues.append(f"{label}: gate report observed_instance_count={scope.get('observed_instance_count')!r}; expected 58")
    else:
        issues.append(f"{label}: gate report scope_summary must be an object")
    return {
        "path": _display(path),
        "gate_status": payload.get("gate_status"),
        "issue_count": payload.get("issue_count"),
        "comparison_row_count": payload.get("comparison_row_count"),
        "strict_solver_track": payload.get("strict_solver_track"),
    }


def _validate_gate_report_artifact(
    payload: dict[str, Any],
    path_keys: tuple[str | int, ...],
    expected_path: Path,
    label: str,
    issues: list[str],
) -> None:
    current: Any = payload
    for key in path_keys:
        if isinstance(key, int):
            if not isinstance(current, list) or len(current) <= key:
                issues.append(f"{label} is missing")
                return
            current = current[key]
        else:
            if not isinstance(current, dict) or key not in current:
                issues.append(f"{label} is missing")
                return
            current = current[key]
    if not isinstance(current, dict):
        issues.append(f"{label} must be an object")
        return
    expected_display = _display(expected_path)
    if current.get("path") != expected_display:
        issues.append(f"{label} path={current.get('path')!r}; expected {expected_display!r}")
    if current.get("exists") is not True:
        issues.append(f"{label} exists={current.get('exists')!r}; expected True")
    expected_hash = _sha256_file(expected_path) if expected_path.exists() and expected_path.is_file() else ""
    if current.get("sha256") != expected_hash:
        issues.append(f"{label} sha256 does not match {_display(expected_path)}")


def _comparison_summary(rows: list[dict[str, str]]) -> dict[str, Any]:
    return {
        "row_count": len(rows),
        "instance_count": len({row.get("instance_id", "") for row in rows if row.get("instance_id", "")}),
        "profiles": sorted({row.get("semantic_profile", "") for row in rows if row.get("semantic_profile", "")}),
        "run_status": _counts(row.get("run_status", "") for row in rows),
        "classification": _counts(row.get("classification", "") for row in rows),
    }


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _read_csv_checked(path: Path, issues: list[str], label: str) -> list[dict[str, str]]:
    try:
        return _read_csv(path)
    except OSError as exc:
        issues.append(f"{label}: cannot read CSV {_display(path)}: {exc}")
    except csv.Error as exc:
        issues.append(f"{label}: invalid CSV {_display(path)}: {exc}")
    return []


def _read_json(path: Path, issues: list[str], label: str) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        issues.append(f"{label} is not valid JSON: {exc}")
        return {}
    if not isinstance(payload, dict):
        issues.append(f"{label} must be a JSON object")
        return {}
    return payload


def _sha256_file(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _counts(values: Any) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        key = value or "<blank>"
        counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-readiness", action="store_true")
    parser.add_argument("--skip-environment", action="store_true")
    parser.add_argument("--protocol-execution-log", default=str(DEFAULT_PROTOCOL_EXECUTION_LOG))
    parser.add_argument("--historical-runs", default=str(DEFAULT_HISTORICAL_RUNS))
    parser.add_argument("--historical-plan", default=str(DEFAULT_HISTORICAL_PLAN))
    parser.add_argument("--historical-events", default=str(DEFAULT_HISTORICAL_EVENTS))
    parser.add_argument("--historical-summaries", default=str(DEFAULT_HISTORICAL_SUMMARIES))
    parser.add_argument("--historical-comparison", default=str(DEFAULT_HISTORICAL_COMPARISON))
    parser.add_argument("--historical-report", default=str(DEFAULT_HISTORICAL_REPORT))
    parser.add_argument("--modern-runs", default=str(DEFAULT_MODERN_RUNS))
    parser.add_argument("--modern-plan", default=str(DEFAULT_MODERN_PLAN))
    parser.add_argument("--modern-events", default=str(DEFAULT_MODERN_EVENTS))
    parser.add_argument("--modern-comparison", default=str(DEFAULT_MODERN_COMPARISON))
    parser.add_argument("--modern-report", default=str(DEFAULT_MODERN_REPORT))
    parser.add_argument("--literature-true-optima", default=str(DEFAULT_TRUE_OPTIMA))
    parser.add_argument("--dp-validation", default=str(DEFAULT_DP_VALIDATION))
    parser.add_argument("--path-c-comparison", default=str(DEFAULT_PATH_C_COMPARISON))
    parser.add_argument("--phase4-report", default=str(DEFAULT_PHASE4_REPORT))
    parser.add_argument(
        "--strict-ledger",
        action="store_true",
        help="Also fail on incomplete GLPK runner/comparison ledger artifacts.",
    )
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=25)
    return parser.parse_args(argv)


def _display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
