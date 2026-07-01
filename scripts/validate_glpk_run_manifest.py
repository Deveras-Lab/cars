#!/usr/bin/env python3
"""Validate GLPK sweep plan/events/raw rows before strict published comparison."""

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
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.glpk import parse_glpk_log  # noqa: E402

STRICT_RUN_STATUSES = {"OPTIMAL", "TIME_LIMIT", "INFEASIBLE"}
SUPERSEDED_ATTEMPT_STATUSES = {"ERROR", "UNKNOWN"}
EVENT_TYPES = {"started", "completed", "failed", "skipped_existing"}
PLAN_ROW_KEYS = [
    "run_key",
    "plan_status",
    "skip_reason",
    "run_label",
    "config_sha256",
    "instance_id",
    "class",
    "semantic_profile",
    "solver_track",
    "root",
    "time_limit_s",
    "model_path",
    "data_path",
    "log_path",
    "instance_path",
    "instance_sha256",
    "normalized_path",
    "normalized_sha256",
]
RAW_RUN_COLUMNS = [
    "run_label",
    "commit_sha",
    "config_sha256",
    "instance_id",
    "class",
    "semantic_profile",
    "solver_track",
    "solver_version",
    "status",
    "objective",
    "best_bound",
    "gap_percent",
    "nodes",
    "wall_time_s",
    "time_limit_s",
    "return_code",
    "root",
    "model_path",
    "data_path",
    "log_path",
    "instance_path",
    "instance_sha256",
    "normalized_path",
    "normalized_sha256",
]


@dataclass(frozen=True)
class ValidationResult:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_manifest(
        plan_path=Path(args.plan),
        events_path=Path(args.events),
        runs_path=Path(args.runs),
        strict_gate=args.strict_gate,
        expected_solver_track=args.expected_solver_track,
        expected_time_limit_s=args.expected_time_limit_s,
        expected_task_count=args.expected_task_count,
        expected_instance_count=args.expected_instances,
        expected_profiles=_split_csv(args.expected_profiles) if args.expected_profiles else None,
        expected_min_parallel_workers=args.expected_min_parallel_workers,
    )
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"manifest validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
        if result.issue_count > args.max_printed_issues:
            print(f"- ... {result.issue_count - args.max_printed_issues} additional issue(s) omitted")
    return 0 if result.issue_count == 0 else 2


def validate_manifest(
    *,
    plan_path: Path,
    events_path: Path,
    runs_path: Path,
    strict_gate: bool,
    expected_solver_track: str | None = None,
    expected_time_limit_s: str | None = None,
    expected_task_count: int | None = None,
    expected_instance_count: int | None = None,
    expected_profiles: tuple[str, ...] | None = None,
    expected_min_parallel_workers: int | None = None,
) -> ValidationResult:
    plan = _read_json(plan_path)
    events = _read_jsonl(events_path)
    rows = _read_csv(runs_path)
    issues: list[str] = []

    if plan.get("schema_version") != "glpk_profile_run_plan_v1":
        issues.append(f"unexpected run plan schema_version={plan.get('schema_version')!r}")
    if _display(runs_path) != plan.get("output_path"):
        issues.append(f"run plan output_path={plan.get('output_path')!r}; expected {_display(runs_path)!r}")
    manifest_path = ROOT / str(plan.get("manifest_path", ""))
    if not manifest_path.exists():
        issues.append(f"run plan manifest_path is missing: {plan.get('manifest_path')!r}")
    elif plan.get("manifest_sha256") != sha256(manifest_path.read_bytes()).hexdigest():
        issues.append("run plan manifest_sha256 does not match manifest_path")
    raw_header = _csv_header(runs_path)
    if raw_header != RAW_RUN_COLUMNS:
        issues.append("raw run CSV header does not match GLPK sweep schema")
    tasks = plan.get("tasks", [])
    if not isinstance(tasks, list):
        return ValidationResult(1, ["run plan tasks must be a list"], {"task_count": 0, "run_row_count": len(rows)})
    task_count = len(tasks)
    if plan.get("task_count") != task_count:
        issues.append(f"run plan task_count={plan.get('task_count')!r} but tasks list has {task_count}")
    expected_plan_sha = _plan_sha256_from_tasks(plan, tasks)
    if plan.get("plan_sha256") != expected_plan_sha:
        issues.append("run plan plan_sha256 does not match task payload")
    expected_task_set_sha = _task_set_sha256_from_tasks(plan, tasks)
    if plan.get("task_set_sha256"):
        if plan.get("task_set_sha256") != expected_task_set_sha:
            issues.append("run plan task_set_sha256 does not match task payload")
    elif strict_gate:
        issues.append("strict gate requires run_plan task_set_sha256")

    task_by_id: dict[str, dict[str, Any]] = {}
    for task in tasks:
        task_id = _required_text(task, "task_id", issues)
        if not task_id:
            continue
        if task_id in task_by_id:
            issues.append(f"duplicate task_id in run plan: {task_id}")
        task_by_id[task_id] = task
        _validate_task_identity(task, plan, issues)
        _validate_task_files(task, strict_gate, issues)
        _validate_expected_command(task, plan, issues)
    queued_tasks = [task for task in tasks if task.get("plan_status") == "queued"]
    deferred_tasks = [task for task in tasks if str(task.get("plan_status", "")).startswith("deferred")]
    skipped_tasks = [task for task in tasks if task.get("plan_status") == "skipped_existing"]

    if expected_task_count is not None and task_count != expected_task_count:
        issues.append(f"run plan has {task_count} tasks; expected {expected_task_count}")
    instance_ids = {str(task.get("instance_id", "")) for task in tasks if task.get("instance_id")}
    profiles = {str(task.get("semantic_profile", "")) for task in tasks if task.get("semantic_profile")}
    if expected_instance_count is not None and len(instance_ids) != expected_instance_count:
        issues.append(f"run plan has {len(instance_ids)} instances; expected {expected_instance_count}")
    if expected_profiles is not None and profiles != set(expected_profiles):
        issues.append(_profile_mismatch_text(profiles, set(expected_profiles)))
    if strict_gate:
        if plan.get("class_filter") is not None:
            issues.append(f"strict gate rejects class_filter={plan.get('class_filter')!r}")
        if plan.get("max_instances") is not None:
            issues.append(f"strict gate rejects max_instances={plan.get('max_instances')!r}")
        if plan.get("max_jobs") is not None:
            issues.append(f"strict gate rejects max_jobs={plan.get('max_jobs')!r}")
        duplicate_pairs = _duplicate_instance_profile_pairs(tasks)
        for pair in duplicate_pairs:
            issues.append(f"strict gate rejects duplicate instance/profile candidate: {pair[0]}/{pair[1]}")
    if expected_solver_track and plan.get("solver_track") != expected_solver_track:
        issues.append(f"run plan solver_track={plan.get('solver_track')!r}; expected {expected_solver_track!r}")
    if expected_time_limit_s is not None:
        plan_time_limit = "" if plan.get("time_limit_s") is None else str(plan.get("time_limit_s"))
        if not _same_number(plan_time_limit, expected_time_limit_s):
            issues.append(f"run plan time_limit_s={plan_time_limit!r}; expected {expected_time_limit_s!r}")
    if expected_min_parallel_workers is not None:
        plan_parallel_workers = _optional_int(plan.get("parallel_workers"))
        if plan_parallel_workers is None:
            issues.append("run plan parallel_workers is missing or not an integer")
        elif plan_parallel_workers < expected_min_parallel_workers:
            issues.append(
                f"run plan parallel_workers={plan_parallel_workers}; "
                f"expected at least {expected_min_parallel_workers}"
            )

    run_by_task = _index_run_rows(rows, issues)
    event_summary = _summarize_events(events, plan, task_by_id, issues)
    completed_by_task = event_summary["completed_by_task"]
    started_by_task = event_summary["started_by_task"]
    failed_by_task = event_summary["failed_by_task"]
    skipped_event_by_task = event_summary["skipped_event_by_task"]

    for task in queued_tasks:
        task_id = str(task["task_id"])
        if task_id not in started_by_task:
            issues.append(f"queued task has no started event: {task_id}")
        row = run_by_task.get(task_id)
        if row is None:
            issues.append(f"queued task has no raw run row: {task_id}")
            continue
        _validate_row_against_task(row, task, plan, strict_gate, expected_solver_track, expected_time_limit_s, issues)
        completed = completed_by_task.get(task_id)
        if completed is None:
            issues.append(f"queued task has no completed event: {task_id}")
        else:
            _validate_completed_event(completed, row, task, strict_gate, issues)
        if strict_gate and task_id in failed_by_task:
            issues.append(f"strict gate rejects failed event for task_id: {task_id}")
    for task in skipped_tasks:
        task_id = str(task["task_id"])
        skipped_event = skipped_event_by_task.get(task_id)
        if skipped_event is None:
            issues.append(f"skipped_existing task has no skipped_existing event: {task_id}")
        row = run_by_task.get(task_id)
        if row is None:
            issues.append(f"skipped_existing task has no verified raw run row: {task_id}")
            continue
        _validate_row_against_task(row, task, plan, strict_gate, expected_solver_track, expected_time_limit_s, issues)
        if skipped_event is not None:
            _validate_skipped_existing_event(skipped_event, row, task, strict_gate, issues)
    for task_id in sorted(set(run_by_task) - {str(task["task_id"]) for task in queued_tasks}):
        if task_id not in {str(task["task_id"]) for task in skipped_tasks}:
            issues.append(f"raw run row is not associated with a queued or skipped_existing task: {task_id}")

    selected_run_row_count = len(run_by_task)
    if strict_gate:
        if plan.get("dry_run") is not False:
            issues.append("strict gate requires run_plan dry_run=false")
        if deferred_tasks:
            issues.append(f"strict gate rejects deferred tasks: {len(deferred_tasks)}")
        if selected_run_row_count != len(tasks):
            issues.append(
                "strict gate requires one selected raw run row per task: "
                f"selected_rows={selected_run_row_count} tasks={len(tasks)} raw_attempt_rows={len(rows)}"
            )
        if event_summary["failed_event_count"]:
            issues.append(f"strict gate rejects failed events: {event_summary['failed_event_count']}")

    summary = {
        "plan": _display(plan_path),
        "events": _display(events_path),
        "runs": _display(runs_path),
        "task_count": task_count,
        "queued_task_count": len(queued_tasks),
        "deferred_task_count": len(deferred_tasks),
        "skipped_task_count": len(skipped_tasks),
        "run_row_count": len(rows),
        "selected_run_row_count": selected_run_row_count,
        "completed_event_count": event_summary["completed_event_count"],
        "failed_event_count": event_summary["failed_event_count"],
        "superseded_error_attempt_count": event_summary["superseded_error_attempt_count"],
        "parallel_workers": plan.get("parallel_workers"),
        "strict_gate": strict_gate,
    }
    return ValidationResult(len(issues), issues, summary)


def _validate_row_against_task(
    row: dict[str, str],
    task: dict[str, Any],
    plan: dict[str, Any],
    strict_gate: bool,
    expected_solver_track: str | None,
    expected_time_limit_s: str | None,
    issues: list[str],
) -> None:
    task_id = str(task["task_id"])
    checks = {
        "run_label": str(plan.get("run_label", "")),
        "config_sha256": str(plan.get("config_sha256", "")),
        "instance_id": str(task.get("instance_id", "")),
        "class": str(task.get("class", "")),
        "semantic_profile": str(task.get("semantic_profile", "")),
        "solver_track": str(plan.get("solver_track", "")),
        "root": str(task.get("root", "")),
        "model_path": str(task.get("model_path", "")),
        "data_path": str(task.get("data_path", "")),
        "log_path": str(task.get("log_path", "")),
        "instance_path": _instance_path_from_class(task),
        "instance_sha256": str(task.get("instance_sha256", "")),
        "normalized_path": str(task.get("normalized_path", "")),
        "normalized_sha256": str(task.get("normalized_sha256", "")),
    }
    for key, expected in checks.items():
        if row.get(key, "") != expected:
            issues.append(f"{task_id} raw row {key}={row.get(key, '')!r}; expected {expected!r}")
    if row.get("time_limit_s", "") != str(plan.get("time_limit_s", "")):
        issues.append(f"{task_id} raw row time_limit_s={row.get('time_limit_s', '')!r}; expected plan time_limit_s={plan.get('time_limit_s')!r}")
    if expected_solver_track and row.get("solver_track", "") != expected_solver_track:
        issues.append(f"{task_id} raw row solver_track={row.get('solver_track', '')!r}; expected {expected_solver_track!r}")
    if expected_time_limit_s and not _same_number(row.get("time_limit_s", ""), expected_time_limit_s):
        issues.append(f"{task_id} raw row time_limit_s={row.get('time_limit_s', '')!r}; expected {expected_time_limit_s!r}")
    if strict_gate and row.get("status", "") not in STRICT_RUN_STATUSES:
        issues.append(f"{task_id} raw row status={row.get('status', '')!r} is not a strict terminal status")
    if strict_gate and row.get("status", "") == "OPTIMAL" and not row.get("objective", ""):
        issues.append(f"{task_id} raw row is OPTIMAL but objective is blank")
    if strict_gate and expected_solver_track == "glpk_4_55_legacy" and "4.55" not in row.get("solver_version", ""):
        issues.append(f"{task_id} strict historical row lacks GLPK 4.55 solver_version")
    if strict_gate and expected_solver_track == "glpk_5_0_modern" and "5.0" not in row.get("solver_version", ""):
        issues.append(f"{task_id} strict modern row lacks GLPK 5.0 solver_version")
    if strict_gate:
        _validate_strict_artifact_path(row, "data_path", task_id, issues)
        _validate_strict_artifact_path(row, "log_path", task_id, issues)


def _validate_completed_event(
    event: dict[str, Any],
    row: dict[str, str],
    task: dict[str, Any],
    strict_gate: bool,
    issues: list[str],
) -> None:
    task_id = str(task["task_id"])
    if str(event.get("status", "")) != row.get("status", ""):
        issues.append(f"{task_id} completed event status={event.get('status')!r}; raw row status={row.get('status', '')!r}")
    for key in ("objective", "best_bound", "gap_percent", "nodes", "wall_time_s", "return_code"):
        if str(event.get(key, "")) != row.get(key, ""):
            issues.append(f"{task_id} completed event {key}={event.get(key)!r}; raw row {key}={row.get(key, '')!r}")
    data_path = ROOT / row.get("data_path", "")
    _validate_event_artifact_hash(event, row, "model_path", "model_sha256", "completed", task_id, strict_gate, issues)
    if data_path.exists():
        expected_data_hash = sha256(data_path.read_bytes()).hexdigest()
        if event.get("data_sha256", "") != expected_data_hash:
            issues.append(f"{task_id} completed event data_sha256 does not match data_path")
    else:
        issues.append(f"{task_id} data_path is missing: {row.get('data_path', '')}")
    log_path = ROOT / row.get("log_path", "")
    log_hash = event.get("log_sha256", "")
    if strict_gate and not log_hash:
        issues.append(f"{task_id} strict gate requires completed event log_sha256")
    if log_hash and log_path.exists() and log_hash != sha256(log_path.read_bytes()).hexdigest():
        issues.append(f"{task_id} completed event log_sha256 does not match log_path")
    _validate_strict_log_fields(row, task, "completed", strict_gate, issues)
    _validate_legacy_summary_event(event, row, task, strict_gate, "completed", issues)


def _validate_skipped_existing_event(
    event: dict[str, Any],
    row: dict[str, str],
    task: dict[str, Any],
    strict_gate: bool,
    issues: list[str],
) -> None:
    task_id = str(task["task_id"])
    if str(event.get("status", "")) != row.get("status", ""):
        issues.append(f"{task_id} skipped_existing event status={event.get('status')!r}; raw row status={row.get('status', '')!r}")
    for key in ("objective", "best_bound", "gap_percent", "nodes", "wall_time_s", "return_code"):
        if str(event.get(key, "")) != row.get(key, ""):
            issues.append(f"{task_id} skipped_existing event {key}={event.get(key)!r}; raw row {key}={row.get(key, '')!r}")
    data_path = ROOT / row.get("data_path", "")
    _validate_event_artifact_hash(event, row, "model_path", "model_sha256", "skipped_existing", task_id, strict_gate, issues)
    data_hash = event.get("data_sha256", "")
    if strict_gate and not data_hash:
        issues.append(f"{task_id} strict gate requires skipped_existing event data_sha256")
    if data_hash and data_path.exists() and data_hash != sha256(data_path.read_bytes()).hexdigest():
        issues.append(f"{task_id} skipped_existing event data_sha256 does not match data_path")
    log_path = ROOT / row.get("log_path", "")
    log_hash = event.get("log_sha256", "")
    if strict_gate and not log_hash:
        issues.append(f"{task_id} strict gate requires skipped_existing event log_sha256")
    if log_hash and log_path.exists() and log_hash != sha256(log_path.read_bytes()).hexdigest():
        issues.append(f"{task_id} skipped_existing event log_sha256 does not match log_path")
    _validate_strict_log_fields(row, task, "skipped_existing", strict_gate, issues)
    _validate_legacy_summary_event(event, row, task, strict_gate, "skipped_existing", issues)


def _validate_legacy_summary_event(
    event: dict[str, Any],
    row: dict[str, str],
    task: dict[str, Any],
    strict_gate: bool,
    event_label: str,
    issues: list[str],
) -> None:
    if row.get("solver_track", "") != "glpk_4_55_legacy":
        return
    task_id = str(task["task_id"])
    summary_path = str(task.get("summary_path", ""))
    expected_summary_path = _summary_path_from_data_path(str(task.get("data_path", "")))
    if summary_path != expected_summary_path:
        issues.append(f"{task_id} summary_path={summary_path!r}; expected {expected_summary_path!r}")
    if strict_gate and not event.get("summary_path", ""):
        issues.append(f"{task_id} strict gate requires {event_label} event summary_path")
    if event.get("summary_path", "") and event.get("summary_path", "") != summary_path:
        issues.append(f"{task_id} {event_label} event summary_path={event.get('summary_path')!r}; expected {summary_path!r}")
    summary_hash = event.get("summary_sha256", "")
    if strict_gate and not summary_hash:
        issues.append(f"{task_id} strict gate requires {event_label} event summary_sha256")
    if not summary_path:
        if strict_gate:
            issues.append(f"{task_id} strict gate requires summary_path")
        return
    summary_file = ROOT / summary_path
    if not summary_file.exists() or not summary_file.is_file():
        if strict_gate:
            issues.append(f"{task_id} strict gate requires existing summary_path: {summary_path}")
        return
    expected_hash = sha256(summary_file.read_bytes()).hexdigest()
    if summary_hash and summary_hash != expected_hash:
        issues.append(f"{task_id} {event_label} event summary_sha256 does not match summary_path")
    try:
        summary = json.loads(summary_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        issues.append(f"{task_id} summary_path is not valid JSON: {exc}")
        return
    if not isinstance(summary, dict):
        issues.append(f"{task_id} summary_path JSON must be an object")
        return
    _validate_legacy_summary_fields(summary, row, task, event_label, strict_gate, issues)


def _validate_legacy_summary_fields(
    summary: dict[str, Any],
    row: dict[str, str],
    task: dict[str, Any],
    event_label: str,
    strict_gate: bool,
    issues: list[str],
) -> None:
    task_id = str(task["task_id"])
    expected = {
        "semantic_profile": str(task.get("semantic_profile", "")),
        "model_path": str(task.get("model_path", "")),
        "data_path": str(task.get("data_path", "")),
        "log_path": str(task.get("log_path", "")),
        "solver_version": row.get("solver_version", ""),
        "status": row.get("status", ""),
        "return_code": row.get("return_code", ""),
    }
    for key, expected_value in expected.items():
        actual = "" if summary.get(key) is None else str(summary.get(key))
        if actual != expected_value:
            issues.append(f"{task_id} {event_label} summary {key}={actual!r}; expected {expected_value!r}")
    numeric_checks = {
        "objective": row.get("objective", ""),
        "best_bound": row.get("best_bound", ""),
        "gap_percent": row.get("gap_percent", ""),
        "wall_time_s": row.get("wall_time_s", ""),
    }
    for key, expected_value in numeric_checks.items():
        actual = _summary_number(summary.get(key))
        if actual != expected_value:
            issues.append(f"{task_id} {event_label} summary {key}={actual!r}; expected {expected_value!r}")
    nodes = "" if summary.get("nodes") is None else str(summary.get("nodes"))
    if nodes != row.get("nodes", ""):
        issues.append(f"{task_id} {event_label} summary nodes={nodes!r}; expected {row.get('nodes', '')!r}")
    if strict_gate:
        provenance = {
            "schema_version": "glpk_legacy_summary_v1",
            "time_limit_s": row.get("time_limit_s", ""),
            "model_sha256": _sha256_existing_path(str(task.get("model_path", ""))),
            "data_sha256": _sha256_existing_path(str(task.get("data_path", ""))),
            "log_sha256": _sha256_existing_path(str(task.get("log_path", ""))),
        }
        for key, expected_value in provenance.items():
            actual = "" if summary.get(key) is None else str(summary.get(key))
            if actual != expected_value:
                issues.append(f"{task_id} {event_label} summary {key}={actual!r}; expected {expected_value!r}")
        command = summary.get("command_argv")
        if not isinstance(command, list) or not command:
            issues.append(f"{task_id} {event_label} summary command_argv must be a non-empty list")


def _summary_number(value: Any) -> str:
    if value is None or value == "":
        return ""
    return f"{float(value):.12g}"


def _validate_strict_log_fields(
    row: dict[str, str],
    task: dict[str, Any],
    event_label: str,
    strict_gate: bool,
    issues: list[str],
) -> None:
    if not strict_gate:
        return
    task_id = str(task["task_id"])
    log_path = str(task.get("log_path", ""))
    log_file = ROOT / log_path
    if not log_file.exists() or not log_file.is_file():
        issues.append(f"{task_id} strict gate requires parseable log_path: {log_path}")
        return
    try:
        return_code = int(row.get("return_code", "0") or "0")
    except ValueError:
        issues.append(f"{task_id} raw row return_code={row.get('return_code', '')!r} is not an integer")
        return
    parsed = parse_glpk_log(log_file.read_text(encoding="utf-8"), return_code=return_code)
    parsed_values = {
        "solver_version": parsed.solver_version,
        "status": parsed.status,
        "objective": _summary_number(parsed.objective),
        "best_bound": _summary_number(parsed.best_bound),
        "gap_percent": _summary_number(parsed.gap_percent),
        "nodes": "" if parsed.nodes is None else str(parsed.nodes),
    }
    for key, parsed_value in parsed_values.items():
        expected = row.get(key, "")
        if parsed_value != expected:
            issues.append(f"{task_id} {event_label} log {key}={parsed_value!r}; raw row {key}={expected!r}")


def _validate_event_artifact_hash(
    event: dict[str, Any],
    row: dict[str, str],
    path_key: str,
    hash_key: str,
    event_label: str,
    task_id: str,
    strict_gate: bool,
    issues: list[str],
) -> None:
    artifact_hash = str(event.get(hash_key, ""))
    if strict_gate and not artifact_hash:
        issues.append(f"{task_id} strict gate requires {event_label} event {hash_key}")
    if not artifact_hash:
        return
    artifact_path = ROOT / row.get(path_key, "")
    if not artifact_path.exists() or not artifact_path.is_file():
        issues.append(f"{task_id} {path_key} is missing: {row.get(path_key, '')}")
        return
    if artifact_hash != sha256(artifact_path.read_bytes()).hexdigest():
        issues.append(f"{task_id} {event_label} event {hash_key} does not match {path_key}")


def _validate_strict_artifact_path(row: dict[str, str], key: str, task_id: str, issues: list[str]) -> None:
    raw_path = row.get(key, "")
    if not raw_path:
        issues.append(f"{task_id} strict gate requires raw row {key}")
        return
    path = ROOT / raw_path
    if not path.exists() or not path.is_file():
        issues.append(f"{task_id} strict gate requires existing {key}: {raw_path}")


def _sha256_existing_path(raw_path: str) -> str:
    if not raw_path:
        return ""
    path = ROOT / raw_path
    if not path.exists() or not path.is_file():
        return ""
    return sha256(path.read_bytes()).hexdigest()


def _index_run_rows(rows: list[dict[str, str]], issues: list[str]) -> dict[str, dict[str, str]]:
    buckets: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        try:
            task_id = _run_key_from_row(row)
        except ValueError as exc:
            issues.append(str(exc))
            continue
        buckets.setdefault(task_id, []).append(row)
    indexed: dict[str, dict[str, str]] = {}
    for task_id, task_rows in buckets.items():
        selected = _canonical_raw_run_row(task_id, task_rows, issues)
        if selected is not None:
            indexed[task_id] = selected
    return indexed


def _canonical_raw_run_row(
    task_id: str,
    rows: list[dict[str, str]],
    issues: list[str],
) -> dict[str, str] | None:
    if not rows:
        return None
    if len(rows) == 1:
        return rows[0]
    strict_rows = [row for row in rows if row.get("status", "") in STRICT_RUN_STATUSES]
    superseded_rows = [row for row in rows if row.get("status", "") in SUPERSEDED_ATTEMPT_STATUSES]
    if len(strict_rows) == 1 and len(strict_rows) + len(superseded_rows) == len(rows):
        return strict_rows[0]
    issues.append(f"duplicate raw run row for task_id: {task_id}")
    return rows[-1]


def _summarize_events(
    events: list[dict[str, Any]],
    plan: dict[str, Any],
    task_by_id: dict[str, dict[str, Any]],
    issues: list[str],
) -> dict[str, Any]:
    started_events_by_task: dict[str, list[dict[str, Any]]] = {}
    completed_events_by_task: dict[str, list[dict[str, Any]]] = {}
    failed_events_by_task: dict[str, list[dict[str, Any]]] = {}
    skipped_events_by_task: dict[str, list[dict[str, Any]]] = {}
    for event in events:
        if event.get("schema_version") != "glpk_profile_run_event_v1":
            issues.append(f"unexpected event schema_version={event.get('schema_version')!r}")
        event_type = event.get("event_type")
        if event_type not in EVENT_TYPES:
            issues.append(f"unexpected event_type={event_type!r}")
        task_id = str(event.get("task_id", ""))
        if task_id not in task_by_id:
            issues.append(f"event references unknown task_id: {task_id!r}")
            continue
        if event.get("config_sha256") != plan.get("config_sha256"):
            issues.append(f"{task_id} event config_sha256={event.get('config_sha256')!r}; expected {plan.get('config_sha256')!r}")
        event_task_set_sha = event.get("task_set_sha256", "")
        plan_task_set_sha = plan.get("task_set_sha256", "")
        if plan_task_set_sha and event_task_set_sha:
            if event_task_set_sha != plan_task_set_sha:
                issues.append(f"{task_id} event task_set_sha256={event_task_set_sha!r}; expected {plan_task_set_sha!r}")
        elif plan_task_set_sha and not event_task_set_sha:
            issues.append(f"{task_id} event task_set_sha256 is missing; expected {plan_task_set_sha!r}")
        elif event.get("plan_sha256") != plan.get("plan_sha256"):
            issues.append(f"{task_id} event plan_sha256={event.get('plan_sha256')!r}; expected {plan.get('plan_sha256')!r}")
        if event.get("event_type") == "started":
            started_events_by_task.setdefault(task_id, []).append(event)
        if event.get("event_type") == "completed":
            completed_events_by_task.setdefault(task_id, []).append(event)
        if event.get("event_type") == "failed":
            failed_events_by_task.setdefault(task_id, []).append(event)
        if event.get("event_type") == "skipped_existing":
            skipped_events_by_task.setdefault(task_id, []).append(event)
    completed_by_task: dict[str, dict[str, Any]] = {}
    superseded_error_attempt_count = 0
    for task_id, task_events in completed_events_by_task.items():
        canonical, superseded_count = _canonical_terminal_event(task_id, "completed", task_events, issues)
        superseded_error_attempt_count += superseded_count
        if canonical is not None:
            completed_by_task[task_id] = canonical
    skipped_event_by_task: dict[str, dict[str, Any]] = {}
    for task_id, task_events in skipped_events_by_task.items():
        canonical, _superseded_count = _canonical_terminal_event(task_id, "skipped_existing", task_events, issues)
        if canonical is not None:
            skipped_event_by_task[task_id] = canonical
    failed_by_task = {
        task_id: task_events[-1]
        for task_id, task_events in failed_events_by_task.items()
        if task_id not in completed_by_task and task_id not in skipped_event_by_task
    }
    return {
        "started_by_task": {task_id: task_events[-1] for task_id, task_events in started_events_by_task.items()},
        "completed_by_task": completed_by_task,
        "failed_by_task": failed_by_task,
        "skipped_event_by_task": skipped_event_by_task,
        "completed_event_count": len(completed_by_task),
        "failed_event_count": len(failed_by_task),
        "superseded_error_attempt_count": superseded_error_attempt_count,
        "observed_failed_event_count": sum(len(task_events) for task_events in failed_events_by_task.values()),
        "duplicate_started_event_count": sum(max(0, len(task_events) - 1) for task_events in started_events_by_task.values()),
    }


def _canonical_terminal_event(
    task_id: str,
    event_type: str,
    events: list[dict[str, Any]],
    issues: list[str],
) -> tuple[dict[str, Any] | None, int]:
    if not events:
        return None, 0
    if event_type == "completed":
        strict_events = [event for event in events if str(event.get("status", "")) in STRICT_RUN_STATUSES]
        superseded_events = [
            event for event in events if str(event.get("status", "")) in SUPERSEDED_ATTEMPT_STATUSES
        ]
        if len(strict_events) == 1 and len(strict_events) + len(superseded_events) == len(events):
            return strict_events[0], len(superseded_events)
    first_signature = _terminal_event_signature(events[0])
    for event in events[1:]:
        if _terminal_event_signature(event) != first_signature:
            issues.append(f"conflicting duplicate {event_type} event for task_id: {task_id}")
            return events[-1], 0
    return events[-1], 0


def _terminal_event_signature(event: dict[str, Any]) -> tuple[tuple[str, str], ...]:
    keys = (
        "status",
        "return_code",
        "objective",
        "best_bound",
        "gap_percent",
        "nodes",
        "wall_time_s",
        "model_sha256",
        "data_sha256",
        "log_sha256",
        "summary_path",
        "summary_sha256",
        "error_type",
        "error_message",
    )
    return tuple((key, str(event.get(key, ""))) for key in keys)


def _validate_task_identity(task: dict[str, Any], plan: dict[str, Any], issues: list[str]) -> None:
    expected = "|".join(
        (
            str(task.get("instance_id", "")),
            str(task.get("semantic_profile", "")),
            str(plan.get("solver_track", "")),
            str(task.get("root", "")),
            str(plan.get("config_sha256", "")),
        )
    )
    if task.get("task_id") != expected:
        issues.append(f"task_id={task.get('task_id')!r}; expected {expected!r}")


def _validate_task_files(task: dict[str, Any], strict_gate: bool, issues: list[str]) -> None:
    task_id = str(task.get("task_id", "<missing-task>"))
    model_path = ROOT / str(task.get("model_path", ""))
    if not model_path.exists():
        issues.append(f"{task_id} model_path is missing: {task.get('model_path')!r}")
    elif task.get("model_sha256"):
        if task.get("model_sha256") != sha256(model_path.read_bytes()).hexdigest():
            issues.append(f"{task_id} model_sha256 does not match model file")
    elif strict_gate:
        issues.append(f"{task_id} strict gate requires task model_sha256")
    instance_path = ROOT / _instance_path_from_class(task)
    if not instance_path.exists():
        issues.append(f"{task_id} instance_path is missing: {_display(instance_path)}")
    elif task.get("instance_sha256") != sha256(instance_path.read_bytes()).hexdigest():
        issues.append(f"{task_id} instance_sha256 does not match instance file")
    normalized_path = ROOT / str(task.get("normalized_path", ""))
    if not normalized_path.exists():
        issues.append(f"{task_id} normalized_path is missing: {task.get('normalized_path')!r}")
    elif task.get("normalized_sha256") != sha256(normalized_path.read_bytes()).hexdigest():
        issues.append(f"{task_id} normalized_sha256 does not match normalized file")


def _validate_expected_command(task: dict[str, Any], plan: dict[str, Any], issues: list[str]) -> None:
    command = [str(part) for part in task.get("expected_command_argv", [])]
    task_id = str(task.get("task_id", "<missing-task>"))
    solver_track = str(plan.get("solver_track", ""))
    time_limit_s = "" if plan.get("time_limit_s") is None else str(plan.get("time_limit_s"))
    if solver_track == "glpk_5_0_modern":
        expected = [
            "glpsol",
            "--math",
            str(task.get("model_path", "")),
            "--data",
            str(task.get("data_path", "")),
        ]
        if time_limit_s:
            expected.extend(["--tmlim", time_limit_s])
        if command != expected:
            issues.append(f"{task_id} expected_command_argv does not match modern GLPK command")
    elif solver_track == "glpk_4_55_legacy":
        expected_summary_path = _summary_path_from_data_path(str(task.get("data_path", "")))
        if task.get("summary_path", "") != expected_summary_path:
            issues.append(f"{task_id} summary_path={task.get('summary_path')!r}; expected {expected_summary_path!r}")
        expected = [
            command[0] if command else "",
            "scripts/run_glpk_legacy.py",
            "--model",
            str(task.get("model_path", "")),
            "--data",
            str(task.get("data_path", "")),
            "--log",
            str(task.get("log_path", "")),
            "--summary",
            str(task.get("summary_path", "")),
            "--semantic-profile",
            str(task.get("semantic_profile", "")),
        ]
        if time_limit_s:
            expected.extend(["--time-limit-s", time_limit_s])
        if command != expected:
            issues.append(f"{task_id} expected_command_argv does not match legacy GLPK command")
    else:
        issues.append(f"{task_id} unexpected solver_track in run plan: {solver_track!r}")


def _duplicate_instance_profile_pairs(tasks: list[dict[str, Any]]) -> list[tuple[str, str]]:
    seen: set[tuple[str, str]] = set()
    duplicates: set[tuple[str, str]] = set()
    for task in tasks:
        pair = (str(task.get("instance_id", "")), str(task.get("semantic_profile", "")))
        if pair in seen:
            duplicates.add(pair)
        seen.add(pair)
    return sorted(duplicates)


def _plan_sha256_from_tasks(plan: dict[str, Any], tasks: list[dict[str, Any]]) -> str:
    rows = _plan_rows_from_tasks(plan, tasks)
    return sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _task_set_sha256_from_tasks(plan: dict[str, Any], tasks: list[dict[str, Any]]) -> str:
    rows = [
        {key: value for key, value in row.items() if key not in {"plan_status", "skip_reason"}}
        for row in _plan_rows_from_tasks(plan, tasks)
    ]
    return sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _plan_rows_from_tasks(plan: dict[str, Any], tasks: list[dict[str, Any]]) -> list[dict[str, str]]:
    rows = []
    for task in tasks:
        row = {
            "run_key": str(task.get("task_id", "")),
            "plan_status": str(task.get("plan_status", "")),
            "skip_reason": str(task.get("skip_reason", "")),
            "run_label": str(plan.get("run_label", "")),
            "config_sha256": str(plan.get("config_sha256", "")),
            "instance_id": str(task.get("instance_id", "")),
            "class": str(task.get("class", "")),
            "semantic_profile": str(task.get("semantic_profile", "")),
            "solver_track": str(plan.get("solver_track", "")),
            "root": str(task.get("root", "")),
            "time_limit_s": "" if plan.get("time_limit_s") is None else str(plan.get("time_limit_s")),
            "model_path": str(task.get("model_path", "")),
            "data_path": str(task.get("data_path", "")),
            "log_path": str(task.get("log_path", "")),
            "instance_path": _instance_path_from_class(task),
            "instance_sha256": str(task.get("instance_sha256", "")),
            "normalized_path": str(task.get("normalized_path", "")),
            "normalized_sha256": str(task.get("normalized_sha256", "")),
        }
        rows.append({key: row[key] for key in PLAN_ROW_KEYS})
    return rows


def _instance_path_from_class(task: dict[str, Any]) -> str:
    cls = str(task.get("class", ""))
    instance_id = str(task.get("instance_id", ""))
    if cls and instance_id:
        return f"data/instances/{cls}/{instance_id}.car"
    return ""


def _summary_path_from_data_path(data_path: str) -> str:
    path = Path(data_path)
    if len(path.parts) >= 2 and path.parts[-2] == "data":
        return str(Path(*path.parts[:-2]) / "summaries" / (path.stem + ".json"))
    return str(path.with_suffix(".summary.json"))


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


def _profile_mismatch_text(actual: set[str], expected: set[str]) -> str:
    parts = []
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    if missing:
        parts.append("missing profiles: " + ",".join(missing))
    if extra:
        parts.append("extra profiles: " + ",".join(extra))
    return "run plan profile set mismatch" + (": " + "; ".join(parts) if parts else "")


def _read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise ValueError(f"JSON object expected: {path}")
    return payload


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    events = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            payload = json.loads(line)
            if not isinstance(payload, dict):
                raise ValueError(f"JSON object expected at {path}:{line_number}")
            events.append(payload)
    return events


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _csv_header(path: Path) -> list[str]:
    with path.open(newline="", encoding="utf-8") as handle:
        return next(csv.reader(handle), [])


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--events", required=True)
    parser.add_argument("--runs", required=True)
    parser.add_argument("--strict-gate", action="store_true")
    parser.add_argument("--expected-solver-track", choices=("glpk_4_55_legacy", "glpk_5_0_modern"))
    parser.add_argument("--expected-time-limit-s")
    parser.add_argument("--expected-task-count", type=int)
    parser.add_argument("--expected-instances", type=int)
    parser.add_argument("--expected-profiles")
    parser.add_argument("--expected-min-parallel-workers", type=int)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=25)
    return parser.parse_args(argv)


def _split_csv(raw: str) -> tuple[str, ...]:
    return tuple(value.strip() for value in raw.split(",") if value.strip())


def _same_number(left: str, right: str) -> bool:
    if not left or not right:
        return False
    return abs(float(left) - float(right)) <= 1e-9


def _optional_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return None
    return None


def _required(row: dict[str, str], key: str) -> str:
    value = row.get(key)
    if value is None or value == "":
        raise ValueError(f"row is missing required field {key!r}")
    return value


def _required_text(row: dict[str, Any], key: str, issues: list[str]) -> str:
    value = row.get(key)
    if value is None or value == "":
        issues.append(f"task is missing required field {key!r}")
        return ""
    return str(value)


def _display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
