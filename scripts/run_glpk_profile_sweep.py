#!/usr/bin/env python3
"""Run GLPK semantic-profile sweeps over normalized historical CaRS instances."""

from __future__ import annotations

import argparse
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from contextlib import contextmanager
import csv
from datetime import datetime, UTC
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.glpk import GLPKRunResult, run_glpk_mathprog  # noqa: E402
from scripts.write_glpk_dat import (  # noqa: E402
    CORRECTED,
    PAPER_LITERAL_FAMILY,
    load_normalized_instance,
    mathprog_data,
)


DEFAULT_MANIFEST = ROOT / "data" / "manifests" / "historical_58_instances.csv"
DEFAULT_PROFILES = (
    "paper_literal",
    "paper_odd_returns",
    "paper_gamma_reversed",
    "paper_single_car_allowed",
    "intended_corrected",
)
PAPER_PROFILES = {
    "paper_literal",
    "paper_odd_returns",
    "paper_gamma_reversed",
    "paper_single_car_allowed",
}

OUTPUT_COLUMNS = [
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
PLAN_COLUMNS = [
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
SKIPPABLE_EXISTING_STATUSES = {"OPTIMAL", "TIME_LIMIT", "INFEASIBLE"}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    profiles = _split_profiles(args.profiles)
    run_label = args.run_label or "glpk_profile_sweep_" + datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    work_dir = Path(args.work_dir) / run_label
    output = Path(args.output) if args.output else work_dir / "runs.csv"
    config_sha = _config_sha(args, profiles=profiles, run_label=run_label)
    append_rows = args.append_output or args.resume
    work_dir_existed_before_lock = work_dir.exists()
    if work_dir_existed_before_lock and not (args.resume or args.append_output or args.overwrite_output):
        raise FileExistsError(f"run work directory already exists: {_display(work_dir)}; use --resume, --append-output, or --overwrite-output")
    plan_json_output = Path(args.plan_json_output) if args.plan_json_output else work_dir / "run_plan.json"
    events_output = Path(args.events_output) if args.events_output else work_dir / "run_events.jsonl"
    with _exclusive_run_lock(work_dir=work_dir, run_label=run_label):
        if output.exists():
            if append_rows:
                _validate_existing_header(output, OUTPUT_COLUMNS)
            elif not args.overwrite_output:
                raise FileExistsError(f"output already exists: {_display(output)}; use --append-output or --overwrite-output")
        skip_paths = [Path(path) for path in args.skip_existing_runs]
        output_rows: list[dict[str, str]] = []
        if append_rows and output.exists():
            output_rows = _read_csv(output)
            _validate_existing_output_config(output, output_rows, expected_config_sha256=config_sha)
            skip_paths.append(output)
        existing_rows = output_rows + _read_run_rows(skip_paths[:-1] if output_rows else skip_paths)
        rows = _run_sweep_unlocked(
            manifest_path=Path(args.manifest),
            profiles=profiles,
            run_label=run_label,
            work_dir=work_dir,
            max_instances=args.max_instances,
            class_filter=args.class_filter,
            time_limit_s=args.time_limit_s,
            dry_run=args.dry_run,
            solver_track=args.solver_track,
            config_sha256=config_sha,
            skip_existing_rows=existing_rows,
            max_jobs=args.max_jobs,
            parallel_workers=args.workers,
            plan_output=Path(args.plan_output) if args.plan_output else None,
            output_path=output,
            plan_json_output=plan_json_output,
            events_output=events_output,
            incremental_output_path=output,
            incremental_append=append_rows,
            argv=list(sys.argv[1:] if argv is None else argv),
        )
    print(f"wrote {_display(output)} with {len(rows)} rows")
    return 0


def run_sweep(
    *,
    manifest_path: Path,
    profiles: tuple[str, ...],
    run_label: str,
    work_dir: Path,
    max_instances: int | None,
    class_filter: str | None,
    time_limit_s: int | None,
    dry_run: bool,
    solver_track: str,
    config_sha256: str,
    skip_existing_rows: list[dict[str, str]] | None = None,
    max_jobs: int | None = None,
    parallel_workers: int = 1,
    plan_output: Path | None = None,
    output_path: Path | None = None,
    plan_json_output: Path | None = None,
    events_output: Path | None = None,
    incremental_output_path: Path | None = None,
    incremental_append: bool = False,
    argv: list[str] | None = None,
) -> list[dict[str, str]]:
    if parallel_workers < 1:
        raise ValueError("parallel_workers must be at least 1")
    with _exclusive_run_lock(work_dir=work_dir, run_label=run_label):
        return _run_sweep_unlocked(
            manifest_path=manifest_path,
            profiles=profiles,
            run_label=run_label,
            work_dir=work_dir,
            max_instances=max_instances,
            class_filter=class_filter,
            time_limit_s=time_limit_s,
            dry_run=dry_run,
            solver_track=solver_track,
            config_sha256=config_sha256,
            skip_existing_rows=skip_existing_rows,
            max_jobs=max_jobs,
            parallel_workers=parallel_workers,
            plan_output=plan_output,
            output_path=output_path,
            plan_json_output=plan_json_output,
            events_output=events_output,
            incremental_output_path=incremental_output_path,
            incremental_append=incremental_append,
            argv=argv,
        )


def _run_sweep_unlocked(
    *,
    manifest_path: Path,
    profiles: tuple[str, ...],
    run_label: str,
    work_dir: Path,
    max_instances: int | None,
    class_filter: str | None,
    time_limit_s: int | None,
    dry_run: bool,
    solver_track: str,
    config_sha256: str,
    skip_existing_rows: list[dict[str, str]] | None = None,
    max_jobs: int | None = None,
    parallel_workers: int = 1,
    plan_output: Path | None = None,
    output_path: Path | None = None,
    plan_json_output: Path | None = None,
    events_output: Path | None = None,
    incremental_output_path: Path | None = None,
    incremental_append: bool = False,
    argv: list[str] | None = None,
) -> list[dict[str, str]]:
    manifest_rows = _select_manifest_rows(
        _read_csv(manifest_path),
        max_instances=max_instances,
        class_filter=class_filter,
    )
    rows: list[dict[str, str]] = []
    plan_rows: list[dict[str, str]] = []
    commit_sha = _commit_sha()
    existing_rows_by_key = _existing_run_rows_by_key(skip_existing_rows or [])
    queued_jobs = 0
    jobs: list[dict[str, Any]] = []
    for manifest in manifest_rows:
        instance_path = ROOT / manifest["normalized_path"]
        instance, payload = load_normalized_instance(instance_path)
        for profile in profiles:
            roots = _roots_for_profile(profile, instance.returnable_cities)
            for root in roots:
                run_key = _run_key(
                    instance_id=manifest["instance_id"],
                    semantic_profile=profile,
                    solver_track=_solver_track_label(solver_track),
                    root=root,
                    config_sha256=config_sha256,
                )
                plan_base = _plan_row(
                    manifest=manifest,
                    profile=profile,
                    root=root,
                    run_label=run_label,
                    config_sha256=config_sha256,
                    solver_track=solver_track,
                    time_limit_s=time_limit_s,
                    work_dir=work_dir,
                    run_key=run_key,
                )
                if run_key in existing_rows_by_key:
                    plan_rows.append(
                        {
                            **plan_base,
                            "plan_status": "skipped_existing",
                            "skip_reason": "matching terminal row already exists",
                        }
                    )
                    continue
                if max_jobs is not None and queued_jobs >= max_jobs:
                    plan_rows.append(
                        {
                            **plan_base,
                            "plan_status": "deferred_max_jobs",
                            "skip_reason": f"max_jobs={max_jobs} reached",
                        }
                    )
                    continue
                queued_jobs += 1
                plan_rows.append({**plan_base, "plan_status": "queued", "skip_reason": ""})
                jobs.append(
                    {
                        "manifest": manifest,
                        "instance": instance,
                        "normalized_payload": payload,
                        "normalized_path": instance_path,
                        "profile": profile,
                        "root": root,
                        "run_key": run_key,
                    }
                )
    _assert_unique_plan_run_keys(plan_rows)
    plan_sha256 = _plan_sha256(plan_rows)
    task_set_sha256 = _task_set_sha256(plan_rows)
    if plan_output is not None:
        plan_output.parent.mkdir(parents=True, exist_ok=True)
        _write_plan_rows(plan_output, plan_rows)
    if plan_json_output is not None:
        _write_plan_json(
            path=plan_json_output,
            plan_rows=plan_rows,
            run_label=run_label,
            work_dir=work_dir,
            output_path=output_path,
            argv=argv or [],
            commit_sha=commit_sha,
            manifest_path=manifest_path,
            profiles=profiles,
            class_filter=class_filter,
            max_instances=max_instances,
            max_jobs=max_jobs,
            parallel_workers=parallel_workers,
            time_limit_s=time_limit_s,
            solver_track=solver_track,
            dry_run=dry_run,
            config_sha256=config_sha256,
            plan_sha256=plan_sha256,
            task_set_sha256=task_set_sha256,
        )
    _ensure_event_log(events_output)
    for plan_row in plan_rows:
        if plan_row["plan_status"] == "skipped_existing":
            _append_run_event(
                events_output,
                run_label=run_label,
                config_sha256=config_sha256,
                plan_sha256=plan_sha256,
                task_set_sha256=task_set_sha256,
                run_key=plan_row["run_key"],
                event_type="skipped_existing",
                row=existing_rows_by_key.get(plan_row["run_key"]),
                error=None,
            )
    rows = _run_queued_jobs(
        jobs=jobs,
        run_label=run_label,
        work_dir=work_dir,
        time_limit_s=time_limit_s,
        dry_run=dry_run,
        solver_track=solver_track,
        config_sha256=config_sha256,
        commit_sha=commit_sha,
        events_output=events_output,
        plan_sha256=plan_sha256,
        task_set_sha256=task_set_sha256,
        incremental_output_path=incremental_output_path,
        incremental_append=incremental_append,
        parallel_workers=parallel_workers,
    )
    if incremental_output_path is not None and not rows:
        if not incremental_append or not incremental_output_path.exists():
            _write_rows(incremental_output_path, [], append=incremental_append)
    return rows


def _run_queued_jobs(
    *,
    jobs: list[dict[str, Any]],
    run_label: str,
    work_dir: Path,
    time_limit_s: int | None,
    dry_run: bool,
    solver_track: str,
    config_sha256: str,
    commit_sha: str,
    events_output: Path | None,
    plan_sha256: str,
    task_set_sha256: str,
    incremental_output_path: Path | None,
    incremental_append: bool,
    parallel_workers: int,
) -> list[dict[str, str]]:
    if parallel_workers == 1 or len(jobs) <= 1:
        return _run_queued_jobs_sequential(
            jobs=jobs,
            run_label=run_label,
            work_dir=work_dir,
            time_limit_s=time_limit_s,
            dry_run=dry_run,
            solver_track=solver_track,
            config_sha256=config_sha256,
            commit_sha=commit_sha,
            events_output=events_output,
            plan_sha256=plan_sha256,
            task_set_sha256=task_set_sha256,
            incremental_output_path=incremental_output_path,
            incremental_append=incremental_append,
        )
    return _run_queued_jobs_parallel(
        jobs=jobs,
        run_label=run_label,
        work_dir=work_dir,
        time_limit_s=time_limit_s,
        dry_run=dry_run,
        solver_track=solver_track,
        config_sha256=config_sha256,
        commit_sha=commit_sha,
        events_output=events_output,
        plan_sha256=plan_sha256,
        task_set_sha256=task_set_sha256,
        incremental_output_path=incremental_output_path,
        incremental_append=incremental_append,
        parallel_workers=parallel_workers,
    )


def _run_queued_jobs_sequential(
    *,
    jobs: list[dict[str, Any]],
    run_label: str,
    work_dir: Path,
    time_limit_s: int | None,
    dry_run: bool,
    solver_track: str,
    config_sha256: str,
    commit_sha: str,
    events_output: Path | None,
    plan_sha256: str,
    task_set_sha256: str,
    incremental_output_path: Path | None,
    incremental_append: bool,
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    incremental_started = False
    for job in jobs:
        _append_job_event(
            events_output,
            run_label=run_label,
            config_sha256=config_sha256,
            plan_sha256=plan_sha256,
            task_set_sha256=task_set_sha256,
            job=job,
            event_type="started",
        )
        try:
            row = _execute_job(
                job=job,
                run_label=run_label,
                work_dir=work_dir,
                time_limit_s=time_limit_s,
                dry_run=dry_run,
                solver_track=solver_track,
                config_sha256=config_sha256,
                commit_sha=commit_sha,
            )
        except Exception as exc:
            _append_job_event(
                events_output,
                run_label=run_label,
                config_sha256=config_sha256,
                plan_sha256=plan_sha256,
                task_set_sha256=task_set_sha256,
                job=job,
                event_type="failed",
                error=exc,
            )
            raise
        rows.append(row)
        incremental_started = _write_incremental_result(
            incremental_output_path,
            row,
            incremental_append=incremental_append,
            incremental_started=incremental_started,
        )
        _append_job_event(
            events_output,
            run_label=run_label,
            config_sha256=config_sha256,
            plan_sha256=plan_sha256,
            task_set_sha256=task_set_sha256,
            job=job,
            event_type="completed",
            row=row,
        )
    return rows


def _run_queued_jobs_parallel(
    *,
    jobs: list[dict[str, Any]],
    run_label: str,
    work_dir: Path,
    time_limit_s: int | None,
    dry_run: bool,
    solver_track: str,
    config_sha256: str,
    commit_sha: str,
    events_output: Path | None,
    plan_sha256: str,
    task_set_sha256: str,
    incremental_output_path: Path | None,
    incremental_append: bool,
    parallel_workers: int,
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    pending: dict[Future[dict[str, str]], dict[str, Any]] = {}
    next_job_index = 0
    incremental_started = False
    first_failure: Exception | None = None

    def submit_next(executor: ThreadPoolExecutor) -> None:
        nonlocal next_job_index
        job = jobs[next_job_index]
        next_job_index += 1
        _append_job_event(
            events_output,
            run_label=run_label,
            config_sha256=config_sha256,
            plan_sha256=plan_sha256,
            task_set_sha256=task_set_sha256,
            job=job,
            event_type="started",
        )
        pending[
            executor.submit(
                _execute_job,
                job=job,
                run_label=run_label,
                work_dir=work_dir,
                time_limit_s=time_limit_s,
                dry_run=dry_run,
                solver_track=solver_track,
                config_sha256=config_sha256,
                commit_sha=commit_sha,
            )
        ] = job

    with ThreadPoolExecutor(max_workers=parallel_workers) as executor:
        initial_jobs = min(parallel_workers, len(jobs))
        for _ in range(initial_jobs):
            submit_next(executor)
        while pending:
            done, _ = wait(pending, return_when=FIRST_COMPLETED)
            completed_without_failure = 0
            for future in done:
                job = pending.pop(future)
                try:
                    row = future.result()
                except Exception as exc:
                    _append_job_event(
                        events_output,
                        run_label=run_label,
                        config_sha256=config_sha256,
                        plan_sha256=plan_sha256,
                        task_set_sha256=task_set_sha256,
                        job=job,
                        event_type="failed",
                        error=exc,
                    )
                    if first_failure is None:
                        first_failure = exc
                    continue
                rows.append(row)
                completed_without_failure += 1
                incremental_started = _write_incremental_result(
                    incremental_output_path,
                    row,
                    incremental_append=incremental_append,
                    incremental_started=incremental_started,
                )
                _append_job_event(
                    events_output,
                    run_label=run_label,
                    config_sha256=config_sha256,
                    plan_sha256=plan_sha256,
                    task_set_sha256=task_set_sha256,
                    job=job,
                    event_type="completed",
                    row=row,
                )
            if first_failure is None:
                for _ in range(completed_without_failure):
                    if next_job_index >= len(jobs):
                        break
                    submit_next(executor)
    if first_failure is not None:
        raise first_failure
    return rows


def _execute_job(
    *,
    job: dict[str, Any],
    run_label: str,
    work_dir: Path,
    time_limit_s: int | None,
    dry_run: bool,
    solver_track: str,
    config_sha256: str,
    commit_sha: str,
) -> dict[str, str]:
    return _run_one(
        manifest=job["manifest"],
        instance=job["instance"],
        normalized_payload=job["normalized_payload"],
        normalized_path=job["normalized_path"],
        profile=job["profile"],
        root=job["root"],
        run_label=run_label,
        work_dir=work_dir,
        time_limit_s=time_limit_s,
        dry_run=dry_run,
        solver_track=solver_track,
        config_sha256=config_sha256,
        commit_sha=commit_sha,
    )


def _append_job_event(
    path: Path | None,
    *,
    run_label: str,
    config_sha256: str,
    plan_sha256: str,
    task_set_sha256: str,
    job: dict[str, Any],
    event_type: str,
    row: dict[str, str] | None = None,
    error: Exception | None = None,
) -> None:
    _append_run_event(
        path,
        run_label=run_label,
        config_sha256=config_sha256,
        plan_sha256=plan_sha256,
        task_set_sha256=task_set_sha256,
        run_key=job["run_key"],
        event_type=event_type,
        row=row,
        error=error,
    )


def _write_incremental_result(
    path: Path | None,
    row: dict[str, str],
    *,
    incremental_append: bool,
    incremental_started: bool,
) -> bool:
    if path is None:
        return incremental_started
    _write_rows(path, [row], append=incremental_append or incremental_started)
    return True


def _run_one(
    *,
    manifest: dict[str, str],
    instance: Any,
    normalized_payload: dict[str, Any],
    normalized_path: Path,
    profile: str,
    root: int,
    run_label: str,
    work_dir: Path,
    time_limit_s: int | None,
    dry_run: bool,
    solver_track: str,
    config_sha256: str,
    commit_sha: str,
) -> dict[str, str]:
    model_family = PAPER_LITERAL_FAMILY if profile in PAPER_PROFILES else CORRECTED
    model_path = (
        ROOT / "models" / "glpk" / "paper_literal.mod"
        if model_family == PAPER_LITERAL_FAMILY
        else ROOT / "models" / "glpk" / "corrected_position_segment.mod"
    )
    stem = f"{manifest['instance_id']}_{profile}_root{root}"
    dat_path = work_dir / "data" / f"{stem}.dat"
    log_path = work_dir / "logs" / f"{stem}.log"
    dat_path.parent.mkdir(parents=True, exist_ok=True)
    dat_path.write_text(
        mathprog_data(
            instance,
            root=root,
            model_family=model_family,
            diagnostic_profile=profile if model_family == PAPER_LITERAL_FAMILY else None,
            source_path=normalized_path,
            normalized_payload=normalized_payload,
        ),
        encoding="utf-8",
    )
    if dry_run:
        result = None
        legacy_summary = None
    elif solver_track == "modern":
        result = run_glpk_mathprog(
            model_path=model_path,
            data_path=dat_path,
            semantic_profile=profile,
            log_path=log_path,
            time_limit_s=time_limit_s,
        )
        legacy_summary = None
    elif solver_track == "legacy":
        result = None
        legacy_summary = _run_legacy_glpk(
            model_path=model_path,
            dat_path=dat_path,
            log_path=log_path,
            summary_path=work_dir / "summaries" / f"{stem}.json",
            semantic_profile=profile,
            time_limit_s=time_limit_s,
        )
    else:
        raise ValueError(f"unknown solver_track: {solver_track}")
    return _result_row(
        manifest=manifest,
        profile=profile,
        root=root,
        run_label=run_label,
        config_sha256=config_sha256,
        commit_sha=commit_sha,
        model_path=model_path,
        dat_path=dat_path,
        log_path=log_path,
        result=result,
        legacy_summary=legacy_summary,
        solver_track=solver_track,
        time_limit_s=time_limit_s,
        dry_run=dry_run,
    )


def _result_row(
    *,
    manifest: dict[str, str],
    profile: str,
    root: int,
    run_label: str,
    config_sha256: str,
    commit_sha: str,
    model_path: Path,
    dat_path: Path,
    log_path: Path,
    result: GLPKRunResult | None,
    legacy_summary: dict[str, Any] | None,
    solver_track: str,
    time_limit_s: int | None,
    dry_run: bool,
) -> dict[str, str]:
    if legacy_summary is not None:
        solver_version = str(legacy_summary.get("solver_version", ""))
        status = str(legacy_summary.get("status", "UNKNOWN"))
        objective = _optional_json_number(legacy_summary.get("objective"))
        best_bound = _optional_json_number(legacy_summary.get("best_bound"))
        gap_percent = _optional_json_number(legacy_summary.get("gap_percent"))
        nodes_value = legacy_summary.get("nodes")
        nodes = "" if nodes_value is None else str(nodes_value)
        wall_time_s = _optional_json_number(legacy_summary.get("wall_time_s"))
        return_code = str(legacy_summary.get("return_code", ""))
        written_log = str(legacy_summary.get("log_path", _display(log_path)))
    elif result is None:
        solver_version = ""
        status = "DRY_RUN" if dry_run else "NOT_RUN"
        objective = best_bound = gap_percent = nodes = wall_time_s = return_code = ""
        written_log = ""
    else:
        solver_version = result.solver_version
        status = result.status
        objective = _optional_number(result.objective)
        best_bound = _optional_number(result.best_bound)
        gap_percent = _optional_number(result.gap_percent)
        nodes = "" if result.nodes is None else str(result.nodes)
        wall_time_s = f"{result.wall_time_s:.9f}"
        return_code = str(result.return_code)
        written_log = _display(Path(result.log_path))
    return {
        "run_label": run_label,
        "commit_sha": commit_sha,
        "config_sha256": config_sha256,
        "instance_id": manifest["instance_id"],
        "class": manifest["class"],
        "semantic_profile": profile,
        "solver_track": _solver_track_label(solver_track),
        "solver_version": solver_version,
        "status": status,
        "objective": objective,
        "best_bound": best_bound,
        "gap_percent": gap_percent,
        "nodes": nodes,
        "wall_time_s": wall_time_s,
        "time_limit_s": "" if time_limit_s is None else str(time_limit_s),
        "return_code": return_code,
        "root": str(root),
        "model_path": _display(model_path),
        "data_path": _display(dat_path),
        "log_path": written_log or _display(log_path),
        "instance_path": manifest["source_path"],
        "instance_sha256": manifest["source_sha256"],
        "normalized_path": manifest["normalized_path"],
        "normalized_sha256": manifest["normalized_sha256"],
    }


def _solver_track_label(solver_track: str) -> str:
    return "glpk_4_55_legacy" if solver_track == "legacy" else "glpk_5_0_modern"


def _model_path_for_profile(profile: str) -> Path:
    return (
        ROOT / "models" / "glpk" / "paper_literal.mod"
        if profile in PAPER_PROFILES
        else ROOT / "models" / "glpk" / "corrected_position_segment.mod"
    )


def _plan_row(
    *,
    manifest: dict[str, str],
    profile: str,
    root: int,
    run_label: str,
    config_sha256: str,
    solver_track: str,
    time_limit_s: int | None,
    work_dir: Path,
    run_key: str,
) -> dict[str, str]:
    model_path = _model_path_for_profile(profile)
    stem = f"{manifest['instance_id']}_{profile}_root{root}"
    dat_path = work_dir / "data" / f"{stem}.dat"
    log_path = work_dir / "logs" / f"{stem}.log"
    return {
        "run_key": run_key,
        "plan_status": "",
        "skip_reason": "",
        "run_label": run_label,
        "config_sha256": config_sha256,
        "instance_id": manifest["instance_id"],
        "class": manifest["class"],
        "semantic_profile": profile,
        "solver_track": _solver_track_label(solver_track),
        "root": str(root),
        "time_limit_s": "" if time_limit_s is None else str(time_limit_s),
        "model_path": _display(model_path),
        "data_path": _display(dat_path),
        "log_path": _display(log_path),
        "instance_path": manifest["source_path"],
        "instance_sha256": manifest["source_sha256"],
        "normalized_path": manifest["normalized_path"],
        "normalized_sha256": manifest["normalized_sha256"],
    }


def _existing_run_rows_by_key(rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    indexed: dict[str, dict[str, str]] = {}
    for row in rows:
        status = row.get("status", "")
        if status not in SKIPPABLE_EXISTING_STATUSES:
            continue
        key = _run_key_from_row(row)
        if key in indexed:
            raise ValueError(f"duplicate skippable existing run key: {key}")
        indexed[key] = row
    return indexed


def _assert_unique_plan_run_keys(plan_rows: list[dict[str, str]]) -> None:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for row in plan_rows:
        run_key = row["run_key"]
        if run_key in seen:
            duplicates.add(run_key)
        seen.add(run_key)
    if duplicates:
        sample = ", ".join(sorted(duplicates)[:5])
        raise ValueError(f"duplicate planned run_key values would clobber GLPK artifacts: {sample}")


def _run_key_from_row(row: dict[str, str]) -> str:
    return _run_key(
        instance_id=_required(row, "instance_id"),
        semantic_profile=_required(row, "semantic_profile"),
        solver_track=_required(row, "solver_track"),
        root=int(_required(row, "root")),
        config_sha256=_required(row, "config_sha256"),
    )


def _run_key(
    *,
    instance_id: str,
    semantic_profile: str,
    solver_track: str,
    root: int,
    config_sha256: str,
) -> str:
    return "|".join((instance_id, semantic_profile, solver_track, str(root), config_sha256))


def _roots_for_profile(profile: str, returnable_cities: frozenset[int] | None) -> list[int]:
    if profile in PAPER_PROFILES:
        return [1]
    roots = sorted(returnable_cities or frozenset())
    if not roots:
        raise ValueError(f"profile {profile} requires at least one corrected return root")
    return roots


def _select_manifest_rows(
    rows: list[dict[str, str]],
    *,
    max_instances: int | None,
    class_filter: str | None,
) -> list[dict[str, str]]:
    selected = [row for row in rows if class_filter is None or row["class"] == class_filter]
    if max_instances is not None:
        selected = selected[:max_instances]
    return selected


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    parser.add_argument("--profiles", default=",".join(DEFAULT_PROFILES))
    parser.add_argument("--run-label")
    parser.add_argument("--work-dir", default=str(ROOT / "experiments" / "runs" / "raw"))
    parser.add_argument("--output")
    parser.add_argument("--max-instances", type=int)
    parser.add_argument("--max-jobs", type=int, help="Run at most this many non-skipped instance/profile/root jobs")
    parser.add_argument("--workers", type=int, default=1, help="Run up to this many GLPK jobs concurrently")
    parser.add_argument("--class-filter", choices=("euclidean", "noneuclidean"))
    parser.add_argument("--time-limit-s", type=int)
    parser.add_argument("--solver-track", choices=("modern", "legacy"), default="modern")
    parser.add_argument("--skip-existing-runs", action="append", default=[], help="Raw run CSVs whose terminal rows should be skipped")
    parser.add_argument("--resume", action="store_true", help="Allow an existing run directory and append/skip existing terminal rows")
    parser.add_argument("--append-output", action="store_true", help="Append rows to --output and skip matching existing terminal rows")
    parser.add_argument("--overwrite-output", action="store_true", help="Allow replacing --output; do not use for historical raw runs")
    parser.add_argument("--plan-output", help="Write a CSV plan with queued, skipped, and deferred jobs")
    parser.add_argument("--plan-json-output", help="Write a JSON run manifest; defaults to work-dir/run-label/run_plan.json")
    parser.add_argument("--events-output", help="Append JSONL run events; defaults to work-dir/run-label/run_events.jsonl")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if args.append_output and args.overwrite_output:
        parser.error("--append-output and --overwrite-output are mutually exclusive")
    if args.max_jobs is not None and args.max_jobs < 0:
        parser.error("--max-jobs must be non-negative")
    if args.workers < 1:
        parser.error("--workers must be at least 1")
    return args


def _split_profiles(raw: str) -> tuple[str, ...]:
    profiles = tuple(profile.strip() for profile in raw.split(",") if profile.strip())
    if not profiles:
        raise ValueError("at least one profile must be supplied")
    unknown = sorted(set(profiles) - set(DEFAULT_PROFILES))
    if unknown:
        raise ValueError(f"unknown profiles: {', '.join(unknown)}")
    return profiles


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"CSV does not exist: {path}")
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _read_run_rows(paths: Iterable[Path]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for path in paths:
        rows.extend(_read_csv(path))
    return rows


def _validate_existing_output_config(path: Path, rows: list[dict[str, str]], *, expected_config_sha256: str) -> None:
    mismatches = sorted(
        {
            row.get("config_sha256", "")
            for row in rows
            if row.get("config_sha256", "") and row.get("config_sha256", "") != expected_config_sha256
        }
    )
    if mismatches:
        sample = ", ".join(mismatches[:3])
        raise ValueError(
            "refusing to append/resume into an output CSV created with a different config_sha256: "
            f"{_display(path)} has {sample}, current is {expected_config_sha256}"
        )


def _write_rows(path: Path, rows: Iterable[dict[str, str]], *, append: bool = False) -> None:
    write_header = not append or not path.exists()
    if append and path.exists():
        _validate_existing_header(path, OUTPUT_COLUMNS)
    with path.open("a" if append else "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS, extrasaction="raise")
        if write_header:
            writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _write_plan_rows(path: Path, rows: Iterable[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=PLAN_COLUMNS, extrasaction="raise")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _write_plan_json(
    *,
    path: Path,
    plan_rows: list[dict[str, str]],
    run_label: str,
    work_dir: Path,
    output_path: Path | None,
    argv: list[str],
    commit_sha: str,
    manifest_path: Path,
    profiles: tuple[str, ...],
    class_filter: str | None,
    max_instances: int | None,
    max_jobs: int | None,
    parallel_workers: int,
    time_limit_s: int | None,
    solver_track: str,
    dry_run: bool,
    config_sha256: str,
    plan_sha256: str,
    task_set_sha256: str,
) -> None:
    tasks = [_plan_task(row, index=index, solver_track=solver_track) for index, row in enumerate(plan_rows)]
    payload = {
        "schema_version": "glpk_profile_run_plan_v1",
        "created_at_utc": _utc_now(),
        "run_label": run_label,
        "work_dir": _display(work_dir),
        "output_path": "" if output_path is None else _display(output_path),
        "argv": argv,
        "commit_sha": commit_sha,
        "manifest_path": _display(manifest_path),
        "manifest_sha256": _sha256_file(manifest_path),
        "profiles": list(profiles),
        "class_filter": class_filter,
        "max_instances": max_instances,
        "max_jobs": max_jobs,
        "parallel_workers": parallel_workers,
        "time_limit_s": time_limit_s,
        "solver_track": _solver_track_label(solver_track),
        "dry_run": dry_run,
        "config_sha256": config_sha256,
        "plan_sha256": plan_sha256,
        "task_set_sha256": task_set_sha256,
        "task_count": len(tasks),
        "tasks": tasks,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _plan_task(row: dict[str, str], *, index: int, solver_track: str) -> dict[str, Any]:
    return {
        "task_id": row["run_key"],
        "sequence_index": index,
        "plan_status": row["plan_status"],
        "skip_reason": row["skip_reason"],
        "instance_id": row["instance_id"],
        "class": row["class"],
        "semantic_profile": row["semantic_profile"],
        "root": int(row["root"]),
        "model_family": "paper_literal_family" if row["semantic_profile"] in PAPER_PROFILES else "corrected_position_segment",
        "model_path": row["model_path"],
        "model_sha256": _sha256_existing(row["model_path"]),
        "data_path": row["data_path"],
        "log_path": row["log_path"],
        "summary_path": _summary_path_for_data(row["data_path"]),
        "normalized_path": row["normalized_path"],
        "normalized_sha256": row["normalized_sha256"],
        "instance_sha256": row["instance_sha256"],
        "expected_command_argv": _expected_command_argv(row, solver_track=solver_track),
    }


def _expected_command_argv(row: dict[str, str], *, solver_track: str) -> list[str]:
    if solver_track == "legacy":
        command = [
            sys.executable,
            "scripts/run_glpk_legacy.py",
            "--model",
            row["model_path"],
            "--data",
            row["data_path"],
            "--log",
            row["log_path"],
            "--summary",
            _summary_path_for_data(row["data_path"]),
            "--semantic-profile",
            row["semantic_profile"],
        ]
        if row["time_limit_s"]:
            command.extend(["--time-limit-s", row["time_limit_s"]])
        return command
    command = ["glpsol", "--math", row["model_path"], "--data", row["data_path"]]
    if row["time_limit_s"]:
        command.extend(["--tmlim", row["time_limit_s"]])
    return command


def _summary_path_for_data(data_path: str) -> str:
    path = Path(data_path)
    if len(path.parts) >= 2 and path.parts[-2] == "data":
        return str(Path(*path.parts[:-2]) / "summaries" / (path.stem + ".json"))
    return str(path.with_suffix(".summary.json"))


def _plan_sha256(plan_rows: list[dict[str, str]]) -> str:
    payload = json.dumps(plan_rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(payload).hexdigest()


def _task_set_sha256(plan_rows: list[dict[str, str]]) -> str:
    task_rows = [
        {key: value for key, value in row.items() if key not in {"plan_status", "skip_reason"}}
        for row in plan_rows
    ]
    payload = json.dumps(task_rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(payload).hexdigest()


def _append_run_event(
    path: Path | None,
    *,
    run_label: str,
    config_sha256: str,
    plan_sha256: str,
    task_set_sha256: str,
    run_key: str,
    event_type: str,
    row: dict[str, str] | None,
    error: Exception | None,
) -> None:
    if path is None:
        return
    payload: dict[str, Any] = {
        "schema_version": "glpk_profile_run_event_v1",
        "event_id": sha256(f"{_utc_now()}|{run_key}|{event_type}".encode("utf-8")).hexdigest(),
        "timestamp_utc": _utc_now(),
        "run_label": run_label,
        "config_sha256": config_sha256,
        "plan_sha256": plan_sha256,
        "task_set_sha256": task_set_sha256,
        "task_id": run_key,
        "event_type": event_type,
        "status": "" if row is None else row.get("status", ""),
        "return_code": "" if row is None else row.get("return_code", ""),
        "objective": "" if row is None else row.get("objective", ""),
        "best_bound": "" if row is None else row.get("best_bound", ""),
        "gap_percent": "" if row is None else row.get("gap_percent", ""),
        "nodes": "" if row is None else row.get("nodes", ""),
        "wall_time_s": "" if row is None else row.get("wall_time_s", ""),
        "model_sha256": "" if row is None else _sha256_existing(row.get("model_path", "")),
        "data_sha256": "" if row is None else _sha256_existing(row.get("data_path", "")),
        "log_sha256": "" if row is None else _sha256_existing(row.get("log_path", "")),
        "summary_path": "" if row is None else _summary_path_for_data(row.get("data_path", "")),
        "summary_sha256": "" if row is None else _sha256_existing(_summary_path_for_data(row.get("data_path", ""))),
        "error_type": "" if error is None else type(error).__name__,
        "error_message": "" if error is None else str(error),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, sort_keys=True) + "\n")


def _ensure_event_log(path: Path | None) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(exist_ok=True)


@contextmanager
def _exclusive_run_lock(*, work_dir: Path, run_label: str) -> Iterable[None]:
    lock_path = work_dir / ".glpk_profile_sweep.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError as exc:
        raise RuntimeError(
            f"GLPK sweep run lock already exists for {run_label}: {_display(lock_path)}; "
            "verify no coordinator is active before removing the lock"
        ) from exc
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    {
                        "created_at_utc": _utc_now(),
                        "pid": os.getpid(),
                        "run_label": run_label,
                    },
                    sort_keys=True,
                )
                + "\n"
            )
        yield
    finally:
        try:
            lock_path.unlink()
        except FileNotFoundError:
            pass


def _sha256_file(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _sha256_existing(path: str) -> str:
    if not path:
        return ""
    candidate = ROOT / path if not Path(path).is_absolute() else Path(path)
    if not candidate.exists() or not candidate.is_file():
        return ""
    return _sha256_file(candidate)


def _utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _validate_existing_header(path: Path, expected_columns: list[str]) -> None:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader, None)
    if header != expected_columns:
        raise ValueError(f"existing output header does not match current schema: {_display(path)}")


def _config_sha(args: argparse.Namespace, *, profiles: tuple[str, ...], run_label: str) -> str:
    manifest_path = Path(args.manifest)
    payload = {
        "class_filter": args.class_filter,
        "dry_run": bool(args.dry_run),
        "manifest": str(manifest_path),
        "manifest_sha256": _sha256_file(manifest_path),
        "max_instances": args.max_instances,
        "profiles": profiles,
        "run_label": run_label,
        "solver_track": args.solver_track,
        "time_limit_s": args.time_limit_s,
    }
    return sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()


def _commit_sha() -> str:
    completed = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        return "unknown"
    return completed.stdout.strip()


def _optional_number(value: float | None) -> str:
    if value is None:
        return ""
    return f"{value:.12g}"


def _optional_json_number(value: Any) -> str:
    if value is None or value == "":
        return ""
    return f"{float(value):.12g}"


def _required(row: dict[str, str], key: str) -> str:
    value = row.get(key)
    if value is None or value == "":
        raise ValueError(f"row is missing required field {key!r}")
    return value


def _run_legacy_glpk(
    *,
    model_path: Path,
    dat_path: Path,
    log_path: Path,
    summary_path: Path,
    semantic_profile: str,
    time_limit_s: int | None,
) -> dict[str, Any]:
    command = [
        sys.executable,
        str(ROOT / "scripts" / "run_glpk_legacy.py"),
        "--model",
        _display(model_path),
        "--data",
        _display(dat_path),
        "--log",
        _display(log_path),
        "--summary",
        _display(summary_path),
        "--semantic-profile",
        semantic_profile,
    ]
    if time_limit_s is not None:
        command.extend(["--time-limit-s", str(time_limit_s)])
    if summary_path.exists():
        summary_path.unlink()
    wrapper_log_path = summary_path.with_suffix(".wrapper.log")
    wrapper_log_path.parent.mkdir(parents=True, exist_ok=True)
    with wrapper_log_path.open("w", encoding="utf-8") as wrapper_log:
        completed = subprocess.run(
            command,
            stdout=wrapper_log,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
    if summary_path.exists():
        return json.loads(summary_path.read_text(encoding="utf-8"))
    log_path.parent.mkdir(parents=True, exist_ok=True)
    if not log_path.exists():
        log_path.write_text(wrapper_log_path.read_text(encoding="utf-8"), encoding="utf-8")
    return {
        "solver_version": "UNKNOWN",
        "status": "ERROR",
        "objective": None,
        "best_bound": None,
        "gap_percent": None,
        "nodes": None,
        "wall_time_s": None,
        "return_code": completed.returncode,
        "log_path": _display(log_path),
    }


def _display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
