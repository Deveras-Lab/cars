#!/usr/bin/env python3
"""Report operational progress for GLPK profile sweeps.

This is a status reporter, not a proof checker. It intentionally does not turn
TIME_LIMIT or ERROR rows into optimality claims.
"""

from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_glpk_run_manifest import (  # noqa: E402
    STRICT_RUN_STATUSES,
    SUPERSEDED_ATTEMPT_STATUSES,
)


TRACKS = {
    "modern": {
        "label": "modern_glpk50_10000",
        "plan": ROOT / "experiments/runs/raw/phase4_modern_glpk50_10000/run_plan.json",
        "events": ROOT / "experiments/runs/raw/phase4_modern_glpk50_10000/run_events.jsonl",
        "runs": ROOT / "experiments/runs/raw/phase4_modern_glpk50_10000_runs.csv",
    },
    "historical": {
        "label": "historical_glpk455_10000",
        "plan": ROOT / "experiments/runs/raw/phase4_historical_glpk455_10000/run_plan.json",
        "events": ROOT / "experiments/runs/raw/phase4_historical_glpk455_10000/run_events.jsonl",
        "runs": ROOT / "experiments/runs/raw/phase4_historical_glpk455_10000_runs.csv",
    },
}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    track_specs = _selected_track_specs(args)
    summaries = [summarize_sweep(**spec) for spec in track_specs]
    payload = {
        "schema_version": "glpk_sweep_status_report_v1",
        "track_count": len(summaries),
        "tracks": summaries,
        "all_tracks_operationally_complete": all(
            summary["operational_status"] == "complete" for summary in summaries
        ),
    }
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        _print_human(payload)
    return 0


def summarize_sweep(*, label: str, plan: Path, events: Path, runs: Path) -> dict[str, Any]:
    plan_payload = _read_json(plan)
    tasks = plan_payload.get("tasks", [])
    if not isinstance(tasks, list):
        raise ValueError(f"plan tasks must be a list: {plan}")
    task_ids = [str(task.get("task_id", "")) for task in tasks if task.get("task_id")]
    rows = _read_csv(runs) if runs.exists() else []
    events_rows = _read_jsonl(events) if events.exists() else []
    row_buckets = _bucket_rows_by_task(rows)
    selected_rows = _select_rows(row_buckets)
    strict_terminal_by_task = {
        task_id: row
        for task_id, row in selected_rows.items()
        if row.get("status", "") in STRICT_RUN_STATUSES
    }
    pending_task_ids = [task_id for task_id in task_ids if task_id not in strict_terminal_by_task]
    missing_run_row_task_ids = [task_id for task_id in task_ids if task_id not in row_buckets]
    error_only_task_ids = [
        task_id
        for task_id, bucket in row_buckets.items()
        if task_id in task_ids
        and bucket
        and not any(row.get("status", "") in STRICT_RUN_STATUSES for row in bucket)
        and selected_rows.get(task_id, {}).get("status", "") in SUPERSEDED_ATTEMPT_STATUSES
    ]
    duplicate_task_ids = sorted(task_id for task_id, bucket in row_buckets.items() if len(bucket) > 1)
    conflicting_duplicate_task_ids = [
        task_id for task_id, bucket in row_buckets.items() if _has_conflicting_terminal_duplicates(bucket)
    ]
    event_counts = Counter(str(event.get("event_type", "")) for event in events_rows)
    event_task_counts = _event_task_counts(events_rows)
    lock = _read_lock(plan.parent / ".glpk_profile_sweep.lock")
    live_process = _live_process_snapshot(lock, _as_int(plan_payload.get("time_limit_s")))
    operational_status = "complete" if not pending_task_ids else "in_progress"
    if not tasks:
        operational_status = "missing_plan"
    return {
        "label": label,
        "plan_path": _display(plan),
        "events_path": _display(events),
        "runs_path": _display(runs),
        "run_label": str(plan_payload.get("run_label", "")),
        "solver_track": str(plan_payload.get("solver_track", "")),
        "config_sha256": str(plan_payload.get("config_sha256", "")),
        "time_limit_s": "" if plan_payload.get("time_limit_s") is None else str(plan_payload.get("time_limit_s")),
        "parallel_workers": plan_payload.get("parallel_workers"),
        "task_count": len(task_ids),
        "plan_status_counts": dict(Counter(str(task.get("plan_status", "")) for task in tasks)),
        "raw_attempt_row_count": len(rows),
        "raw_attempt_status_counts": dict(Counter(row.get("status", "") for row in rows)),
        "selected_run_row_count": len(selected_rows),
        "selected_status_counts": dict(Counter(row.get("status", "") for row in selected_rows.values())),
        "strict_terminal_task_count": len(strict_terminal_by_task),
        "strict_terminal_status_counts": dict(Counter(row.get("status", "") for row in strict_terminal_by_task.values())),
        "pending_task_count": len(pending_task_ids),
        "missing_run_row_task_count": len(missing_run_row_task_ids),
        "error_only_task_count": len(error_only_task_ids),
        "duplicate_raw_task_count": len(duplicate_task_ids),
        "conflicting_duplicate_raw_task_count": len(conflicting_duplicate_task_ids),
        "superseded_error_attempt_count": _superseded_error_attempt_count(row_buckets),
        "pending_task_ids_preview": pending_task_ids[:20],
        "missing_run_row_task_ids_preview": missing_run_row_task_ids[:20],
        "error_only_task_ids_preview": error_only_task_ids[:20],
        "duplicate_raw_task_ids_preview": duplicate_task_ids[:20],
        "conflicting_duplicate_raw_task_ids_preview": conflicting_duplicate_task_ids[:20],
        "event_count": len(events_rows),
        "event_type_counts": dict(event_counts),
        "event_task_counts": event_task_counts,
        "lock": lock,
        "live_process": live_process,
        "operational_status": operational_status,
        "anti_claims": [
            "This report is operational progress only.",
            "TIME_LIMIT rows are incumbents with bounds/gaps, not optimality certificates.",
            "ERROR rows are failed attempts unless a later strict terminal row supersedes them.",
        ],
    }


def _selected_track_specs(args: argparse.Namespace) -> list[dict[str, Any]]:
    if args.plan or args.events or args.runs:
        if not (args.plan and args.events and args.runs):
            raise SystemExit("--plan, --events, and --runs must be supplied together")
        return [
            {
                "label": args.label or "custom",
                "plan": Path(args.plan),
                "events": Path(args.events),
                "runs": Path(args.runs),
            }
        ]
    track_names = ("modern", "historical") if args.track == "all" else (args.track,)
    return [TRACKS[name] for name in track_names]


def _bucket_rows_by_task(rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    buckets: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        task_id = _run_key_from_row(row)
        buckets.setdefault(task_id, []).append(row)
    return buckets


def _select_rows(row_buckets: dict[str, list[dict[str, str]]]) -> dict[str, dict[str, str]]:
    selected: dict[str, dict[str, str]] = {}
    for task_id, bucket in row_buckets.items():
        strict_rows = [row for row in bucket if row.get("status", "") in STRICT_RUN_STATUSES]
        superseded_rows = [row for row in bucket if row.get("status", "") in SUPERSEDED_ATTEMPT_STATUSES]
        if len(strict_rows) == 1 and len(strict_rows) + len(superseded_rows) == len(bucket):
            selected[task_id] = strict_rows[0]
        else:
            selected[task_id] = bucket[-1]
    return selected


def _has_conflicting_terminal_duplicates(bucket: list[dict[str, str]]) -> bool:
    strict_rows = [row for row in bucket if row.get("status", "") in STRICT_RUN_STATUSES]
    if len(strict_rows) <= 1:
        return False
    signatures = {_terminal_signature(row) for row in strict_rows}
    return len(signatures) > 1 or len(strict_rows) > 1


def _terminal_signature(row: dict[str, str]) -> tuple[str, ...]:
    keys = ("status", "objective", "best_bound", "gap_percent", "nodes", "return_code", "log_path")
    return tuple(row.get(key, "") for key in keys)


def _superseded_error_attempt_count(row_buckets: dict[str, list[dict[str, str]]]) -> int:
    count = 0
    for bucket in row_buckets.values():
        has_strict = any(row.get("status", "") in STRICT_RUN_STATUSES for row in bucket)
        if has_strict:
            count += sum(1 for row in bucket if row.get("status", "") in SUPERSEDED_ATTEMPT_STATUSES)
    return count


def _event_task_counts(events: list[dict[str, Any]]) -> dict[str, int]:
    buckets: dict[str, set[str]] = {}
    for event in events:
        event_type = str(event.get("event_type", ""))
        task_id = str(event.get("task_id", ""))
        if event_type and task_id:
            buckets.setdefault(event_type, set()).add(task_id)
    return {event_type: len(task_ids) for event_type, task_ids in sorted(buckets.items())}


def _read_lock(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False, "path": _display(path)}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {"exists": True, "path": _display(path), "parse_error": str(exc)}
    if not isinstance(payload, dict):
        return {"exists": True, "path": _display(path), "parse_error": "lock JSON is not an object"}
    return {"exists": True, "path": _display(path), **payload}


def _live_process_snapshot(lock: dict[str, Any], time_limit_s: int | None) -> dict[str, Any]:
    pid = _as_int(lock.get("pid"))
    if not lock.get("exists") or pid is None:
        return {"available": False, "reason": "no_active_lock_pid"}
    parent = _proc_snapshot(pid, time_limit_s)
    ps_table: dict[int, dict[str, Any]] = {}
    if parent is None:
        ps_table = _ps_process_table(time_limit_s)
        parent = ps_table.get(pid)
    if parent is None:
        return {"available": False, "pid": pid, "reason": "lock_pid_not_running"}
    if ps_table:
        children = sorted(
            (row for row in ps_table.values() if row.get("ppid") == pid),
            key=lambda item: item["pid"],
        )
    else:
        children = sorted(_direct_child_snapshots(pid, time_limit_s), key=lambda item: item["pid"])
    running_children = [child for child in children if child.get("state") != "Z"]
    max_elapsed = max((child.get("elapsed_s", 0) for child in running_children), default=0)
    min_remaining_values = [
        child["remaining_to_time_limit_s"]
        for child in running_children
        if child.get("remaining_to_time_limit_s") is not None
    ]
    return {
        "available": True,
        "parent": parent,
        "active_child_count": len(running_children),
        "active_children_preview": running_children[:20],
        "max_child_elapsed_s": max_elapsed,
        "min_child_remaining_to_time_limit_s": min(min_remaining_values) if min_remaining_values else None,
    }


def _direct_child_snapshots(parent_pid: int, time_limit_s: int | None) -> list[dict[str, Any]]:
    proc = Path("/proc")
    if not proc.exists():
        return []
    snapshots: list[dict[str, Any]] = []
    for entry in proc.iterdir():
        if not entry.name.isdigit():
            continue
        snapshot = _proc_snapshot(int(entry.name), time_limit_s)
        if snapshot and snapshot.get("ppid") == parent_pid:
            snapshots.append(snapshot)
    return snapshots


def _ps_process_table(time_limit_s: int | None) -> dict[int, dict[str, Any]]:
    try:
        completed = subprocess.run(
            ["ps", "-eo", "pid=,ppid=,etimes=,state=,args="],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except (FileNotFoundError, OSError):
        return {}
    if completed.returncode != 0:
        return {}
    table: dict[int, dict[str, Any]] = {}
    for line in completed.stdout.splitlines():
        parts = line.strip().split(maxsplit=4)
        if len(parts) < 4:
            continue
        try:
            pid = int(parts[0])
            ppid = int(parts[1])
            elapsed_s = int(float(parts[2]))
        except ValueError:
            continue
        command = parts[4] if len(parts) >= 5 else ""
        remaining = None
        if time_limit_s is not None:
            remaining = max(0, time_limit_s - elapsed_s)
        table[pid] = {
            "pid": pid,
            "ppid": ppid,
            "state": parts[3],
            "elapsed_s": elapsed_s,
            "remaining_to_time_limit_s": remaining,
            "command": command[:240],
        }
    return table


def _proc_snapshot(pid: int, time_limit_s: int | None) -> dict[str, Any] | None:
    stat_path = Path("/proc") / str(pid) / "stat"
    cmdline_path = Path("/proc") / str(pid) / "cmdline"
    try:
        stat_text = stat_path.read_text(encoding="utf-8")
        uptime_s = float(Path("/proc/uptime").read_text(encoding="utf-8").split()[0])
    except (FileNotFoundError, ProcessLookupError, PermissionError, ValueError):
        return None
    parsed = _parse_proc_stat(stat_text)
    if parsed is None:
        return None
    try:
        ticks_per_second = int(os.sysconf("SC_CLK_TCK"))
    except (OSError, ValueError):
        ticks_per_second = 100
    elapsed_s = max(0, int(uptime_s - (parsed["start_ticks"] / ticks_per_second)))
    command = ""
    try:
        command = cmdline_path.read_bytes().replace(b"\0", b" ").decode("utf-8", errors="replace").strip()
    except (FileNotFoundError, ProcessLookupError, PermissionError):
        command = parsed["comm"]
    remaining = None
    if time_limit_s is not None:
        remaining = max(0, time_limit_s - elapsed_s)
    return {
        "pid": pid,
        "ppid": parsed["ppid"],
        "state": parsed["state"],
        "elapsed_s": elapsed_s,
        "remaining_to_time_limit_s": remaining,
        "command": command[:240],
    }


def _parse_proc_stat(stat_text: str) -> dict[str, Any] | None:
    close = stat_text.rfind(")")
    open_ = stat_text.find("(")
    if open_ < 0 or close < open_:
        return None
    comm = stat_text[open_ + 1 : close]
    fields = stat_text[close + 2 :].split()
    if len(fields) <= 19:
        return None
    try:
        return {
            "comm": comm,
            "state": fields[0],
            "ppid": int(fields[1]),
            "start_ticks": int(fields[19]),
        }
    except ValueError:
        return None


def _as_int(value: Any) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _run_key_from_row(row: dict[str, str]) -> str:
    return "|".join(
        (
            row.get("instance_id", ""),
            row.get("semantic_profile", ""),
            row.get("solver_track", ""),
            row.get("root", ""),
            row.get("config_sha256", ""),
        )
    )


def _read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise ValueError(f"JSON object expected: {path}")
    return payload


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            payload = json.loads(line)
            if not isinstance(payload, dict):
                raise ValueError(f"JSON object expected at {path}:{line_number}")
            rows.append(payload)
    return rows


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _print_human(payload: dict[str, Any]) -> None:
    for summary in payload["tracks"]:
        print(f"{summary['label']}: {summary['operational_status']}")
        print(
            "  tasks: "
            f"{summary['strict_terminal_task_count']}/{summary['task_count']} strict-terminal, "
            f"{summary['pending_task_count']} pending"
        )
        print(
            "  raw attempts: "
            f"{summary['raw_attempt_row_count']} rows, statuses={summary['raw_attempt_status_counts']}"
        )
        print(
            "  duplicates/errors: "
            f"duplicates={summary['duplicate_raw_task_count']}, "
            f"conflicting_duplicates={summary['conflicting_duplicate_raw_task_count']}, "
            f"error_only={summary['error_only_task_count']}, "
            f"superseded_errors={summary['superseded_error_attempt_count']}"
        )
        live_process = summary.get("live_process", {})
        if live_process.get("available"):
            min_remaining = live_process.get("min_child_remaining_to_time_limit_s")
            remaining_text = "unknown" if min_remaining is None else f"{min_remaining}s"
            print(
                "  live processes: "
                f"children={live_process.get('active_child_count', 0)}, "
                f"max_elapsed={live_process.get('max_child_elapsed_s', 0)}s, "
                f"min_remaining_to_tmlim={remaining_text}"
            )
        elif summary.get("lock", {}).get("exists"):
            print(f"  live processes: unavailable ({live_process.get('reason', 'unknown')})")
        if summary["pending_task_ids_preview"]:
            print("  pending preview:")
            for task_id in summary["pending_task_ids_preview"][:10]:
                print(f"    - {task_id}")


def _display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--track", choices=("modern", "historical", "all"), default="all")
    parser.add_argument("--label")
    parser.add_argument("--plan")
    parser.add_argument("--events")
    parser.add_argument("--runs")
    parser.add_argument("--json", action="store_true")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
