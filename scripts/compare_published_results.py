#!/usr/bin/env python3
"""Compare GLPK profile runs against the reviewed SBPO 2025 published table."""

from __future__ import annotations

import argparse
import csv
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.validate_glpk_run_manifest import validate_manifest  # noqa: E402

DEFAULT_PUBLISHED = ROOT / "data" / "published" / "sbpo2025_results.csv"
DEFAULT_OUTPUT = ROOT / "experiments" / "runs" / "raw" / "published_glpk_profile_comparison.csv"
DEFAULT_PROFILES = (
    "paper_literal",
    "paper_odd_returns",
    "paper_gamma_reversed",
    "paper_single_car_allowed",
    "intended_corrected",
)
DEFAULT_STRICT_ALLOWED_FLAGS = ("published_status_missing",)
STRICT_TERMINAL_STATUSES = {"OPTIMAL", "TIME_LIMIT", "INFEASIBLE"}
EUCLIDEAN_PATH_C_LABEL = "euclidean_variant_not_reproducible_generator_unavailable"
NONEUCLIDEAN_PATH_C_LABEL = "reproduced_paper_odd_returns"
MATCHES_TRUE_OPTIMA_LABEL = "matches_true_optima_unrestricted"
DP_CONFIRMED_TRUE_OPTIMA_INSTANCES = frozenset(
    {
        "Mauritania10n",
        "Colombia11n",
        "Angola12n",
        "Peru13n",
    }
)

OUTPUT_COLUMNS = [
    "instance_id",
    "class",
    "semantic_profile",
    "evidence_label",
    "evidence_label_scope",
    "true_optimum_label",
    "true_optimum_label_scope",
    "diagnostic_dimension",
    "published_semantic_profile",
    "published_solver",
    "published_time_limit_s",
    "published_solver_status",
    "published_optimality_label",
    "published_source_table",
    "published_source_row",
    "published_glpk_incumbent",
    "published_glpk_gap_percent",
    "published_instance_sha256",
    "published_normalized_sha256",
    "run_label",
    "run_commit_sha",
    "run_config_sha256",
    "solver_track",
    "run_status",
    "run_objective",
    "run_best_bound",
    "run_gap_percent",
    "run_nodes",
    "run_wall_time_s",
    "run_time_limit_s",
    "run_return_code",
    "run_root",
    "solver_version",
    "objective_delta_run_minus_published",
    "selected_run_candidates",
    "comparability_flags",
    "classification",
    "discrepancy_category",
    "classification_detail",
    "run_model_path",
    "run_data_path",
    "run_log_path",
    "run_instance_sha256",
    "run_normalized_sha256",
]


def main(argv: list[str] | None = None) -> int:
    command_argv = list(sys.argv[1:] if argv is None else argv)
    args = _parse_args(argv)
    profiles = _split_profiles(args.profiles)
    published_rows = _read_csv(Path(args.published))
    run_rows = _read_run_rows([Path(path) for path in args.runs])
    manifest_issues: list[str] = []
    comparison_issues: list[str] = []
    if args.strict_gate:
        manifest_issues = _manifest_strict_gate_issues(args)
        if not manifest_issues:
            run_rows = _canonical_manifest_run_rows(run_rows)
    comparison = compare_rows(published_rows, run_rows, profiles)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    _write_rows(output, comparison)
    print(f"wrote {_display(output)} with {len(comparison)} rows")
    exit_code = 0
    if args.strict_gate:
        comparison_issues = strict_gate_issues(
            comparison,
            expected_solver_track=args.strict_solver_track,
            expected_time_limit_s=args.strict_time_limit_s,
            expected_instance_count=args.strict_expected_instances,
            expected_profiles=_split_profiles(args.strict_expected_profiles) if args.strict_expected_profiles else None,
            allowed_flags=_split_flags(args.strict_allowed_flags),
        )
        issues = manifest_issues + comparison_issues
        if issues:
            print(f"strict gate failed with {len(issues)} issue(s)", file=sys.stderr)
            max_issues = args.strict_max_printed_issues
            for issue in issues[:max_issues]:
                print(f"- {issue}", file=sys.stderr)
            if len(issues) > max_issues:
                print(f"- ... {len(issues) - max_issues} additional issue(s) omitted", file=sys.stderr)
            exit_code = 2
        else:
            print("strict gate passed")
    if args.gate_report_json:
        _write_gate_report(
            Path(args.gate_report_json),
            args=args,
            output_path=output,
            comparison=comparison,
            manifest_issues=manifest_issues,
            comparison_issues=comparison_issues,
            exit_code=exit_code,
            command_argv=command_argv,
        )
    return exit_code


def _manifest_strict_gate_issues(args: argparse.Namespace) -> list[str]:
    issues: list[str] = []
    if not args.manifest_plan or not args.manifest_events:
        return ["strict gate requires --manifest-plan and --manifest-events"]
    if len(args.runs) != 1:
        issues.append(f"strict manifest validation requires exactly one --runs CSV; got {len(args.runs)}")
    required_args = {
        "--strict-solver-track": args.strict_solver_track,
        "--strict-time-limit-s": args.strict_time_limit_s,
        "--strict-expected-instances": args.strict_expected_instances,
        "--strict-expected-profiles": args.strict_expected_profiles,
    }
    for name, value in required_args.items():
        if value in {None, ""}:
            issues.append(f"strict manifest validation requires {name}")
    if issues:
        return issues
    expected_profiles = _split_profiles(args.strict_expected_profiles)
    expected_task_count = int(args.strict_expected_instances) * len(expected_profiles)
    result = validate_manifest(
        plan_path=Path(args.manifest_plan),
        events_path=Path(args.manifest_events),
        runs_path=Path(args.runs[0]),
        strict_gate=True,
        expected_solver_track=args.strict_solver_track,
        expected_time_limit_s=args.strict_time_limit_s,
        expected_task_count=expected_task_count,
        expected_instance_count=args.strict_expected_instances,
        expected_profiles=expected_profiles,
    )
    return [f"manifest: {issue}" for issue in result.issues]


def compare_rows(
    published_rows: list[dict[str, str]],
    run_rows: list[dict[str, str]],
    profiles: tuple[str, ...] = DEFAULT_PROFILES,
) -> list[dict[str, str]]:
    runs = _index_runs(run_rows)
    output: list[dict[str, str]] = []
    for published in published_rows:
        instance_id = _required(published, "instance_id")
        for profile in profiles:
            run = runs.get((instance_id, profile))
            output.append(_comparison_row(published, profile, run))
    return output


def strict_gate_issues(
    rows: list[dict[str, str]],
    *,
    expected_solver_track: str | None,
    expected_time_limit_s: str | None,
    expected_instance_count: int | None = None,
    expected_profiles: tuple[str, ...] | None = None,
    allowed_flags: tuple[str, ...] = DEFAULT_STRICT_ALLOWED_FLAGS,
) -> list[str]:
    issues: list[str] = []
    allowed_flag_set = set(allowed_flags)
    if not rows:
        return ["comparison has no rows"]
    instance_ids = {row.get("instance_id", "") for row in rows if row.get("instance_id", "")}
    profiles = {row.get("semantic_profile", "") for row in rows if row.get("semantic_profile", "")}
    if expected_instance_count is not None and len(instance_ids) != expected_instance_count:
        issues.append(f"comparison has {len(instance_ids)} instances; expected {expected_instance_count}")
    if expected_profiles is not None:
        expected_profile_set = set(expected_profiles)
        if profiles != expected_profile_set:
            missing = sorted(expected_profile_set - profiles)
            extra = sorted(profiles - expected_profile_set)
            details = []
            if missing:
                details.append("missing profiles: " + ",".join(missing))
            if extra:
                details.append("extra profiles: " + ",".join(extra))
            issues.append("comparison profile set mismatch" + (": " + "; ".join(details) if details else ""))
        expected_rows = len(instance_ids) * len(expected_profiles)
        if len(rows) != expected_rows:
            issues.append(f"comparison has {len(rows)} rows; expected {expected_rows}")
    keys: set[tuple[str, str]] = set()
    for row in rows:
        key = (_required(row, "instance_id"), _required(row, "semantic_profile"))
        if key in keys:
            issues.append(f"{_gate_key(row)} appears more than once in comparison output")
        keys.add(key)
        if row.get("classification") == "not_run":
            issues.append(f"{_gate_key(row)} has no selected run")
        candidate_count = int(row.get("selected_run_candidates", "0") or "0")
        if candidate_count != 1:
            issues.append(f"{_gate_key(row)} has {candidate_count} selected run candidates")
        status = row.get("run_status", "")
        if status not in STRICT_TERMINAL_STATUSES:
            issues.append(f"{_gate_key(row)} has non-terminal or unsupported run_status={status!r}")
        if status == "OPTIMAL" and not row.get("run_objective", ""):
            issues.append(f"{_gate_key(row)} is OPTIMAL but has no objective")
        if expected_solver_track and row.get("solver_track", "") != expected_solver_track:
            issues.append(
                f"{_gate_key(row)} solver_track={row.get('solver_track', '')!r} "
                f"does not match expected {expected_solver_track!r}"
            )
        if expected_time_limit_s:
            run_time_limit = row.get("run_time_limit_s", "")
            if not run_time_limit:
                issues.append(f"{_gate_key(row)} has no run_time_limit_s")
            elif not _same_number(run_time_limit, expected_time_limit_s):
                issues.append(
                    f"{_gate_key(row)} run_time_limit_s={run_time_limit!r} "
                    f"does not match expected {expected_time_limit_s!r}"
                )
        extra_flags = _flags(row.get("comparability_flags", "")) - allowed_flag_set
        if extra_flags:
            issues.append(f"{_gate_key(row)} has disallowed comparability_flags={';'.join(sorted(extra_flags))}")
    return issues


def _comparison_row(
    published: dict[str, str],
    profile: str,
    run_selection: tuple[dict[str, str], int] | None,
) -> dict[str, str]:
    published_value = _required(published, "reported_glpk_incumbent")
    published_gap = _required(published, "reported_glpk_gap_percent")
    diagnostic_dimension = _diagnostic_dimension(profile)
    if run_selection is None:
        run: dict[str, str] | None = None
        selected_run_candidates = "0"
        classification = "not_run"
        discrepancy_category = "not_run"
        detail = "no run row was provided for this instance/profile"
    else:
        run, candidate_count = run_selection
        selected_run_candidates = str(candidate_count)
        run_status = run.get("status", "")
        run_objective = run.get("objective", "")
        solver_version = run.get("solver_version", "")
        classification, discrepancy_category, detail = _classify(
            profile,
            published_value,
            run_status,
            run_objective,
            solver_version,
        )
    run = None if run_selection is None else run_selection[0]
    instance_id = _required(published, "instance_id")
    instance_class = _required(published, "class")
    run_status = "" if run is None else run.get("status", "")
    run_objective = "" if run is None else run.get("objective", "")
    run_gap = "" if run is None else run.get("gap_percent", "")
    solver_version = "" if run is None else run.get("solver_version", "")
    delta = _delta(run_objective, published_value)
    flags = _comparability_flags(published, run, int(selected_run_candidates))
    true_optimum_label = _true_optimum_label(instance_id, instance_class)

    return {
        "instance_id": instance_id,
        "class": instance_class,
        "semantic_profile": profile,
        "evidence_label": _path_c_evidence_label(instance_class),
        "evidence_label_scope": "class_level_path_c_status",
        "true_optimum_label": true_optimum_label,
        "true_optimum_label_scope": "instance_exact_dp_anchor" if true_optimum_label else "",
        "diagnostic_dimension": diagnostic_dimension,
        "published_semantic_profile": _required(published, "semantic_profile"),
        "published_solver": published.get("reported_solver", ""),
        "published_time_limit_s": published.get("reported_time_limit_s", ""),
        "published_solver_status": published.get("reported_solver_status", ""),
        "published_optimality_label": published.get("optimality_label", ""),
        "published_source_table": published.get("source_table", ""),
        "published_source_row": published.get("source_row", ""),
        "published_glpk_incumbent": published_value,
        "published_glpk_gap_percent": published_gap,
        "published_instance_sha256": published.get("instance_source_sha256", ""),
        "published_normalized_sha256": published.get("normalized_sha256", ""),
        "run_label": "" if run is None else run.get("run_label", ""),
        "run_commit_sha": "" if run is None else run.get("commit_sha", ""),
        "run_config_sha256": "" if run is None else run.get("config_sha256", ""),
        "solver_track": "" if run is None else run.get("solver_track", ""),
        "run_status": run_status,
        "run_objective": run_objective,
        "run_best_bound": "" if run is None else run.get("best_bound", ""),
        "run_gap_percent": run_gap,
        "run_nodes": "" if run is None else run.get("nodes", ""),
        "run_wall_time_s": "" if run is None else run.get("wall_time_s", ""),
        "run_time_limit_s": "" if run is None else run.get("time_limit_s", ""),
        "run_return_code": "" if run is None else run.get("return_code", ""),
        "run_root": "" if run is None else run.get("root", ""),
        "solver_version": solver_version,
        "objective_delta_run_minus_published": delta,
        "selected_run_candidates": selected_run_candidates,
        "comparability_flags": ";".join(flags) if flags else "none",
        "classification": classification,
        "discrepancy_category": discrepancy_category,
        "classification_detail": detail,
        "run_model_path": "" if run is None else run.get("model_path", ""),
        "run_data_path": "" if run is None else run.get("data_path", ""),
        "run_log_path": "" if run is None else run.get("log_path", ""),
        "run_instance_sha256": "" if run is None else run.get("instance_sha256", ""),
        "run_normalized_sha256": "" if run is None else run.get("normalized_sha256", ""),
    }


def _path_c_evidence_label(instance_class: str) -> str:
    if instance_class == "euclidean":
        return EUCLIDEAN_PATH_C_LABEL
    if instance_class == "noneuclidean":
        return NONEUCLIDEAN_PATH_C_LABEL
    return "unknown_class_path_c_status"


def _true_optimum_label(instance_id: str, instance_class: str) -> str:
    if instance_class == "noneuclidean" and instance_id in DP_CONFIRMED_TRUE_OPTIMA_INSTANCES:
        return MATCHES_TRUE_OPTIMA_LABEL
    return ""


def _classify(
    profile: str,
    published_value: str,
    run_status: str,
    run_objective: str,
    solver_version: str,
) -> tuple[str, str, str]:
    if not run_status:
        return "not_run", "not_run", "run row has no status"
    if run_status == "TIME_LIMIT":
        if not run_objective:
            return "timeout_no_incumbent", "timeout", "solver hit the time limit without an incumbent"
        if _same_number(published_value, run_objective):
            return "timeout_incumbent_match", "timeout", "time-limited incumbent equals the published incumbent"
        return "timeout_incumbent_mismatch", "timeout", "time-limited incumbent differs from the published incumbent"
    if run_status in {"INFEASIBLE", "ERROR", "UNKNOWN"}:
        return "unknown", "unknown", f"solver status {run_status} is not an exact comparable result"
    if not run_objective:
        return "unknown", "unknown", "run row has no objective"
    if _same_number(published_value, run_objective):
        return "match", "match", "run incumbent equals the published GLPK incumbent"
    profile_hint = {
        "paper_gamma_reversed": (
            "mismatch",
            "gamma_orientation",
            "mismatch in gamma-orientation diagnostic profile; this is diagnostic evidence, not a causal proof by itself",
        ),
        "paper_odd_returns": (
            "mismatch",
            "return_constraint",
            "mismatch in odd-return diagnostic profile; this is diagnostic evidence, not a causal proof by itself",
        ),
        "paper_single_car_allowed": (
            "mismatch",
            "single_car",
            "mismatch in single-car diagnostic profile; this is diagnostic evidence, not a causal proof by itself",
        ),
        "paper_pairing_corrected": (
            "mismatch",
            "pairing",
            "mismatch in pairing diagnostic profile; this is diagnostic evidence, not a causal proof by itself",
        ),
        "paper_literal": (
            "solver_version" if not _is_glpk_455(solver_version) else "unknown",
            "solver_version" if not _is_glpk_455(solver_version) else "unknown",
            (
                "paper-literal mismatch under a non-4.55 solver; solver version is a primary discrepancy candidate"
                if not _is_glpk_455(solver_version)
                else "paper-literal mismatch needs data/parser/pairing/solver-log audit"
            ),
        ),
        "intended_corrected": (
            "unknown",
            "unknown",
            "corrected-semantics mismatch is expected until data/parser/profile audit completes",
        ),
    }
    return profile_hint.get(profile, ("unknown", "unknown", "unrecognized semantic profile"))


def _is_glpk_455(solver_version: str) -> bool:
    return "4.55" in solver_version


def _diagnostic_dimension(profile: str) -> str:
    return {
        "paper_literal": "printed_model_literal",
        "paper_odd_returns": "return_constraint",
        "paper_gamma_reversed": "gamma_orientation",
        "paper_single_car_allowed": "single_car",
        "paper_pairing_corrected": "pairing",
        "intended_corrected": "corrected_semantics",
    }.get(profile, "unknown")


def _comparability_flags(
    published: dict[str, str],
    run: dict[str, str] | None,
    candidate_count: int,
) -> list[str]:
    flags: list[str] = []
    if run is None:
        return ["not_run"]
    if candidate_count > 1:
        flags.append("multiple_run_candidates")
    published_status = published.get("reported_solver_status", "")
    if published_status in {"", "not_reported"}:
        flags.append("published_status_missing")
    published_solver = published.get("reported_solver", "")
    solver_track = run.get("solver_track", "")
    solver_version = run.get("solver_version", "")
    if "4.55" in published_solver:
        if solver_track and solver_track != "glpk_4_55_legacy":
            flags.append("solver_track_mismatch")
        if solver_version and not _is_glpk_455(solver_version):
            flags.append("solver_version_mismatch")
    published_time_limit = published.get("reported_time_limit_s", "")
    run_time_limit = run.get("time_limit_s", "")
    if published_time_limit:
        if not run_time_limit:
            flags.append("run_time_limit_missing")
        elif not _same_number(published_time_limit, run_time_limit):
            flags.append("time_limit_mismatch")
    if _hash_mismatch(published.get("instance_source_sha256", ""), run.get("instance_sha256", "")):
        flags.append("instance_hash_mismatch")
    if _hash_mismatch(published.get("normalized_sha256", ""), run.get("normalized_sha256", "")):
        flags.append("normalized_hash_mismatch")
    return flags


def _hash_mismatch(left: str, right: str) -> bool:
    return bool(left and right and left != right)


def _index_runs(rows: list[dict[str, str]]) -> dict[tuple[str, str], tuple[dict[str, str], int]]:
    buckets: dict[tuple[str, str], list[dict[str, str]]] = {}
    for row in rows:
        key = (_required(row, "instance_id"), _required(row, "semantic_profile"))
        buckets.setdefault(key, []).append(row)
    indexed: dict[tuple[str, str], tuple[dict[str, str], int]] = {}
    for key, candidates in buckets.items():
        selected = candidates[0]
        for candidate in candidates[1:]:
            if _is_better_run(candidate, selected):
                selected = candidate
        indexed[key] = (selected, len(candidates))
    return indexed


def _canonical_manifest_run_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    buckets: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        buckets.setdefault(_run_key_from_row(row), []).append(row)
    selected: list[dict[str, str]] = []
    for bucket in buckets.values():
        strict_rows = [row for row in bucket if row.get("status", "") in STRICT_TERMINAL_STATUSES]
        superseded_rows = [row for row in bucket if row.get("status", "") in {"ERROR", "UNKNOWN"}]
        if len(strict_rows) == 1 and len(strict_rows) + len(superseded_rows) == len(bucket):
            selected.append(strict_rows[0])
        else:
            selected.append(bucket[-1])
    return selected


def _run_key_from_row(row: dict[str, str]) -> str:
    return "|".join(
        (
            _required(row, "instance_id"),
            _required(row, "semantic_profile"),
            _required(row, "solver_track"),
            _required(row, "root"),
            _required(row, "config_sha256"),
        )
    )


def _is_better_run(candidate: dict[str, str], current: dict[str, str]) -> bool:
    rank = {"OPTIMAL": 0, "TIME_LIMIT": 1, "UNKNOWN": 2, "INFEASIBLE": 3, "ERROR": 4}
    candidate_rank = rank.get(candidate.get("status", ""), 5)
    current_rank = rank.get(current.get("status", ""), 5)
    if candidate_rank != current_rank:
        return candidate_rank < current_rank
    return _float_or_inf(candidate.get("objective", "")) < _float_or_inf(current.get("objective", ""))


def _read_run_rows(paths: Iterable[Path]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for path in paths:
        rows.extend(_read_csv(path))
    return rows


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"CSV does not exist: {path}")
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_rows(path: Path, rows: Iterable[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS, extrasaction="raise")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _write_gate_report(
    path: Path,
    *,
    args: argparse.Namespace,
    output_path: Path,
    comparison: list[dict[str, str]],
    manifest_issues: list[str],
    comparison_issues: list[str],
    exit_code: int,
    command_argv: list[str],
) -> None:
    issues = manifest_issues + comparison_issues
    strict_expected_profiles = (
        list(_split_profiles(args.strict_expected_profiles)) if args.strict_expected_profiles else []
    )
    expected_task_count = (
        args.strict_expected_instances * len(strict_expected_profiles)
        if args.strict_expected_instances is not None and strict_expected_profiles
        else None
    )
    gate_status = "not_requested" if not args.strict_gate else ("passed" if exit_code == 0 else "failed")
    printed_issue_count = min(len(issues), args.strict_max_printed_issues) if args.strict_gate else 0
    payload = {
        "schema_version": "published_comparison_gate_report_v1",
        "report_type": "published_comparison_gate",
        "generated_at_utc": _utc_now(),
        "tool": "scripts/compare_published_results.py",
        "tool_artifact": _artifact_record(ROOT / "scripts" / "compare_published_results.py"),
        "status": gate_status,
        "gate_status": gate_status,
        "strict_gate": bool(args.strict_gate),
        "strict_gate_requested": bool(args.strict_gate),
        "exit_code": exit_code,
        "reproduction_success": False,
        "evidence_label": "diagnostic_gate_evidence",
        "claim_scope": "This report audits a comparison gate only; it is not a standalone claim that the historical reproduction succeeded.",
        "command_argv": command_argv,
        "effective_options": {
            "published": _display(Path(args.published)),
            "runs": [_display(Path(run_path)) for run_path in args.runs],
            "profiles": list(_split_profiles(args.profiles)),
            "output": _display(output_path),
            "gate_report_json": _display(path),
            "strict_gate": bool(args.strict_gate),
            "manifest_plan": "" if not args.manifest_plan else _display(Path(args.manifest_plan)),
            "manifest_events": "" if not args.manifest_events else _display(Path(args.manifest_events)),
            "strict_solver_track": args.strict_solver_track,
            "strict_time_limit_s": args.strict_time_limit_s,
            "strict_expected_instances": args.strict_expected_instances,
            "strict_expected_profiles": strict_expected_profiles,
            "strict_allowed_flags": list(_split_flags(args.strict_allowed_flags)),
            "strict_max_printed_issues": args.strict_max_printed_issues,
        },
        "input_artifacts": {
            "published": _artifact_record(Path(args.published)),
            "runs": [_artifact_record(Path(run_path)) for run_path in args.runs],
            "manifest_plan": None if not args.manifest_plan else _artifact_record(Path(args.manifest_plan)),
            "manifest_events": None if not args.manifest_events else _artifact_record(Path(args.manifest_events)),
        },
        "comparison_artifact": {
            **_artifact_record(output_path),
            "written": output_path.exists(),
            "row_count": len(comparison),
            "columns": OUTPUT_COLUMNS,
            "schema_version": "published_comparison_csv_v1",
        },
        "scope_summary": _scope_summary(
            comparison,
            expected_instance_count=args.strict_expected_instances,
            expected_profiles=tuple(strict_expected_profiles),
            expected_task_count=expected_task_count,
        ),
        "row_summaries": _row_summaries(comparison),
        "strict_policy": {
            "allowed_flags": list(_split_flags(args.strict_allowed_flags)),
            "terminal_statuses": sorted(STRICT_TERMINAL_STATUSES),
            "numeric_tolerance": 1e-9,
            "expected_solver_track": args.strict_solver_track,
            "expected_time_limit_s": args.strict_time_limit_s,
            "expected_instance_count": args.strict_expected_instances,
            "expected_profiles": strict_expected_profiles,
        },
        "issue_count": len(issues),
        "manifest_issue_count": len(manifest_issues),
        "comparison_issue_count": len(comparison_issues),
        "printed_issue_count": printed_issue_count,
        "omitted_issue_count": max(0, len(issues) - printed_issue_count),
        "issue_summary": {
            "manifest": len(manifest_issues),
            "comparison": len(comparison_issues),
            "total": len(issues),
        },
        "gate_issues": issues,
        "issues": issues,
        "manifest_issues": manifest_issues,
        "comparison_issues": comparison_issues,
        "comparison_row_count": len(comparison),
        "published_path": _display(Path(args.published)),
        "run_paths": [_display(Path(path)) for path in args.runs],
        "comparison_output_path": _display(output_path),
        "comparison_output_sha256": _sha256_file(output_path),
        "profiles": list(_split_profiles(args.profiles)),
        "strict_solver_track": args.strict_solver_track,
        "strict_time_limit_s": args.strict_time_limit_s,
        "strict_expected_instances": args.strict_expected_instances,
        "strict_expected_profiles": (
            list(_split_profiles(args.strict_expected_profiles)) if args.strict_expected_profiles else []
        ),
        "strict_allowed_flags": list(_split_flags(args.strict_allowed_flags)),
        "manifest_plan": "" if not args.manifest_plan else _display(Path(args.manifest_plan)),
        "manifest_events": "" if not args.manifest_events else _display(Path(args.manifest_events)),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _artifact_record(path: Path) -> dict[str, object]:
    exists = path.exists()
    return {
        "path": _display(path),
        "exists": exists,
        "bytes": path.stat().st_size if exists and path.is_file() else None,
        "sha256": _sha256_file(path) if exists and path.is_file() else "",
    }


def _scope_summary(
    rows: list[dict[str, str]],
    *,
    expected_instance_count: int | None,
    expected_profiles: tuple[str, ...],
    expected_task_count: int | None,
) -> dict[str, object]:
    observed_instances = sorted({row.get("instance_id", "") for row in rows if row.get("instance_id", "")})
    observed_profiles = sorted({row.get("semantic_profile", "") for row in rows if row.get("semantic_profile", "")})
    return {
        "expected_instance_count": expected_instance_count,
        "observed_instance_count": len(observed_instances),
        "expected_profiles": sorted(expected_profiles),
        "observed_profiles": observed_profiles,
        "expected_row_count": (
            expected_instance_count * len(expected_profiles)
            if expected_instance_count is not None and expected_profiles
            else None
        ),
        "observed_row_count": len(rows),
        "expected_task_count": expected_task_count,
    }


def _row_summaries(rows: list[dict[str, str]]) -> dict[str, dict[str, int]]:
    return {
        "classification": _value_counts(row.get("classification", "") for row in rows),
        "discrepancy_category": _value_counts(row.get("discrepancy_category", "") for row in rows),
        "comparability_flags": _flag_counts(row.get("comparability_flags", "") for row in rows),
        "run_status": _value_counts(row.get("run_status", "") for row in rows),
        "solver_track": _value_counts(row.get("solver_track", "") for row in rows),
        "selected_run_candidates": _value_counts(row.get("selected_run_candidates", "") for row in rows),
    }


def _value_counts(values: Iterable[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        key = value or "<blank>"
        counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))


def _flag_counts(values: Iterable[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for raw in values:
        flags = _flags(raw)
        if not flags:
            flags = {"none"}
        for flag in flags:
            counts[flag] = counts.get(flag, 0) + 1
    return dict(sorted(counts.items()))


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--published", default=str(DEFAULT_PUBLISHED))
    parser.add_argument("--runs", nargs="*", default=[], help="Run CSVs to compare")
    parser.add_argument("--profiles", default=",".join(DEFAULT_PROFILES))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--gate-report-json", help="Write a JSON strict-gate report with issues and output checksums")
    parser.add_argument("--strict-gate", action="store_true", help="Fail unless rows are a comparable canonical gate run")
    parser.add_argument("--manifest-plan", help="Run-plan JSON required by --strict-gate")
    parser.add_argument("--manifest-events", help="Run-events JSONL required by --strict-gate")
    parser.add_argument("--strict-solver-track", choices=("glpk_4_55_legacy", "glpk_5_0_modern"))
    parser.add_argument("--strict-time-limit-s", help="Required run_time_limit_s for strict gate rows")
    parser.add_argument("--strict-expected-instances", type=int, help="Required unique instance count for strict gate")
    parser.add_argument("--strict-expected-profiles", help="Required comma-separated semantic profile set for strict gate")
    parser.add_argument(
        "--strict-allowed-flags",
        default=",".join(DEFAULT_STRICT_ALLOWED_FLAGS),
        help="Comma-separated comparability flags tolerated by strict gate",
    )
    parser.add_argument("--strict-max-printed-issues", type=int, default=25)
    return parser.parse_args(argv)


def _split_profiles(raw: str) -> tuple[str, ...]:
    profiles = tuple(profile.strip() for profile in raw.split(",") if profile.strip())
    if not profiles:
        raise ValueError("at least one profile must be supplied")
    return profiles


def _split_flags(raw: str) -> tuple[str, ...]:
    if raw.strip().lower() in {"", "none"}:
        return ()
    return tuple(flag.strip() for flag in raw.split(",") if flag.strip())


def _flags(raw: str) -> set[str]:
    if not raw or raw == "none":
        return set()
    return set(flag for flag in raw.split(";") if flag and flag != "none")


def _gate_key(row: dict[str, str]) -> str:
    return f"{row.get('instance_id', '<missing-instance>')}/{row.get('semantic_profile', '<missing-profile>')}"


def _required(row: dict[str, str], key: str) -> str:
    value = row.get(key)
    if value is None or value == "":
        raise ValueError(f"row is missing required field {key!r}")
    return value


def _same_number(left: str, right: str) -> bool:
    return abs(float(left) - float(right)) <= 1e-9


def _delta(run_objective: str, published_value: str) -> str:
    if not run_objective:
        return ""
    return f"{float(run_objective) - float(published_value):.12g}"


def _float_or_inf(value: str) -> float:
    if not value:
        return float("inf")
    return float(value)


def _sha256_file(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
