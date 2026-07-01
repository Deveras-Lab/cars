#!/usr/bin/env python3
"""Validate Phase 4 GLPK readiness without executing long solver runs."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.validate_glpk_reproduction_protocol import (  # noqa: E402
    INSTANCE_COUNT,
    PAPER_PROFILES,
    TASK_COUNT,
    TIME_LIMIT_S,
    validate_protocol,
)
from scripts.write_glpk_dat import CORRECTED, PAPER_LITERAL_FAMILY, load_normalized_instance, mathprog_data  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "reproduction_glpk_historical_v1.json"
DEFAULT_HISTORICAL_MANIFEST = ROOT / "data" / "manifests" / "historical_58_instances.csv"
DEFAULT_DOWNLOADS_MANIFEST = ROOT / "data" / "manifests" / "downloads.csv"
DEFAULT_PUBLISHED = ROOT / "data" / "published" / "sbpo2025_results.csv"
DEFAULT_HISTORICAL_PREFLIGHT_PLAN = (
    ROOT / "experiments" / "runs" / "raw" / "phase4_historical_glpk455_10000_preflight" / "run_plan.json"
)
DEFAULT_MODERN_PREFLIGHT_PLAN = (
    ROOT / "experiments" / "runs" / "raw" / "phase4_modern_glpk50_10000_preflight" / "run_plan.json"
)
DEFAULT_HISTORICAL_LONG_OUTPUT = ROOT / "experiments" / "runs" / "raw" / "phase4_historical_glpk455_10000_runs.csv"
DEFAULT_MODERN_LONG_OUTPUT = ROOT / "experiments" / "runs" / "raw" / "phase4_modern_glpk50_10000_runs.csv"


CommandRunner = Callable[[list[str]], subprocess.CompletedProcess[str]]


@dataclass(frozen=True)
class ReadinessResult:
    issue_count: int
    issues: list[str]
    warning_count: int
    warnings: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_readiness(
        protocol_path=Path(args.protocol),
        historical_manifest=Path(args.historical_manifest),
        downloads_manifest=Path(args.downloads_manifest),
        published_path=Path(args.published),
        historical_preflight_plan=Path(args.historical_preflight_plan),
        modern_preflight_plan=Path(args.modern_preflight_plan),
        historical_long_output=Path(args.historical_long_output),
        modern_long_output=Path(args.modern_long_output),
        skip_environment=args.skip_environment,
    )
    payload = {
        "status": "ok" if result.issue_count == 0 else "failed",
        **result.summary,
        "issue_count": result.issue_count,
        "issues": result.issues,
        "warning_count": result.warning_count,
        "warnings": result.warnings,
    }
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase4 readiness {payload['status']}: {result.issue_count} issue(s), {result.warning_count} warning(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- issue: {issue}")
        for warning in result.warnings[: args.max_printed_issues]:
            print(f"- warning: {warning}")
    return 0 if result.issue_count == 0 else 2


def validate_readiness(
    *,
    protocol_path: Path = DEFAULT_PROTOCOL,
    historical_manifest: Path = DEFAULT_HISTORICAL_MANIFEST,
    downloads_manifest: Path = DEFAULT_DOWNLOADS_MANIFEST,
    published_path: Path = DEFAULT_PUBLISHED,
    historical_preflight_plan: Path = DEFAULT_HISTORICAL_PREFLIGHT_PLAN,
    modern_preflight_plan: Path = DEFAULT_MODERN_PREFLIGHT_PLAN,
    historical_long_output: Path = DEFAULT_HISTORICAL_LONG_OUTPUT,
    modern_long_output: Path = DEFAULT_MODERN_LONG_OUTPUT,
    skip_environment: bool = False,
    command_runner: CommandRunner | None = None,
) -> ReadinessResult:
    issues: list[str] = []
    warnings: list[str] = []
    protocol_result = validate_protocol(protocol_path, check_preflight_artifacts=True)
    issues.extend(f"protocol: {issue}" for issue in protocol_result.issues)

    historical_rows = _validate_historical_manifest(historical_manifest, issues)
    download_rows = _validate_downloads_manifest(downloads_manifest, issues)
    published_rows = _validate_published_results(published_path, historical_rows, issues)
    preflight_summaries = [
        _validate_preflight_plan(
            historical_preflight_plan,
            expected_track="glpk_4_55_legacy",
            expected_label="phase4_historical_glpk455_10000_preflight",
            historical_rows=historical_rows,
            issues=issues,
        ),
        _validate_preflight_plan(
            modern_preflight_plan,
            expected_track="glpk_5_0_modern",
            expected_label="phase4_modern_glpk50_10000_preflight",
            historical_rows=historical_rows,
            issues=issues,
        ),
    ]
    _validate_cross_track_semantic_signature(preflight_summaries, issues)
    environment_summary = (
        {"skipped": True}
        if skip_environment
        else _validate_environment(command_runner or _run_command, issues)
    )
    long_run_artifacts = _long_run_artifact_summary(historical_long_output, modern_long_output, warnings)

    summary = {
        "readiness_status": "ready_for_full_glpk_runs" if not issues else "not_ready",
        "phase4_gate_status": "not_passed",
        "protocol": _display(protocol_path),
        "historical_manifest_rows": len(historical_rows),
        "downloads_manifest_rows": len(download_rows),
        "published_rows": len(published_rows),
        "expected_instance_count": INSTANCE_COUNT,
        "expected_task_count_per_track": TASK_COUNT,
        "expected_time_limit_s": TIME_LIMIT_S,
        "paper_profiles": list(PAPER_PROFILES),
        "preflight_plans": preflight_summaries,
        "environment": environment_summary,
        "long_run_artifacts": long_run_artifacts,
        "anti_claims": [
            "This readiness gate does not execute GLPK model solves.",
            "This readiness gate is not historical reproduction evidence.",
            "Phase 4 remains not passed until strict historical and modern 10,000-second runs and comparisons pass.",
        ],
    }
    return ReadinessResult(len(issues), issues, len(warnings), warnings, summary)


def _validate_historical_manifest(path: Path, issues: list[str]) -> list[dict[str, str]]:
    rows = _read_csv_checked(path, issues, "historical manifest")
    if len(rows) != INSTANCE_COUNT:
        issues.append(f"historical manifest has {len(rows)} rows; expected {INSTANCE_COUNT}")
    class_counts: dict[str, int] = {}
    for row in rows:
        class_counts[row.get("class", "")] = class_counts.get(row.get("class", ""), 0) + 1
        for key in ("instance_id", "class", "source_path", "source_sha256", "normalized_path", "normalized_sha256"):
            if not row.get(key, ""):
                issues.append(f"historical manifest row missing {key}: {row}")
        _validate_hash(row.get("source_path", ""), row.get("source_sha256", ""), f"source {row.get('instance_id', '')}", issues)
        _validate_hash(
            row.get("normalized_path", ""),
            row.get("normalized_sha256", ""),
            f"normalized {row.get('instance_id', '')}",
            issues,
        )
    if class_counts.get("euclidean", 0) != 29 or class_counts.get("noneuclidean", 0) != 29:
        issues.append(f"historical manifest class counts={class_counts}; expected euclidean=29 noneuclidean=29")
    return rows


def _validate_downloads_manifest(path: Path, issues: list[str]) -> list[dict[str, str]]:
    rows = _read_csv_checked(path, issues, "downloads manifest")
    if len(rows) < 1:
        issues.append("downloads manifest has no rows")
    preserved_zip = ROOT / "data" / "raw" / "carslib" / "Instancias-CaRS.zip"
    if not preserved_zip.exists():
        issues.append(f"preserved CaRSLIB ZIP is missing: {_display(preserved_zip)}")
    else:
        matching = [row for row in rows if row.get("artifact_id") == "Instancias-CaRS.zip"]
        if not matching:
            issues.append("downloads manifest has no Instancias-CaRS.zip row")
        elif matching[0].get("sha256") != sha256(preserved_zip.read_bytes()).hexdigest():
            issues.append("downloads manifest Instancias-CaRS.zip sha256 does not match preserved ZIP")
    return rows


def _validate_published_results(
    path: Path,
    historical_rows: list[dict[str, str]],
    issues: list[str],
) -> list[dict[str, str]]:
    rows = _read_csv_checked(path, issues, "published results")
    if len(rows) != INSTANCE_COUNT:
        issues.append(f"published results has {len(rows)} rows; expected {INSTANCE_COUNT}")
    manifest_ids = {row.get("instance_id", "") for row in historical_rows}
    published_ids = {row.get("instance_id", "") for row in rows}
    if manifest_ids and published_ids != manifest_ids:
        missing = sorted(manifest_ids - published_ids)
        extra = sorted(published_ids - manifest_ids)
        issues.append(f"published instance ids do not match historical manifest; missing={missing} extra={extra}")
    for row in rows:
        if not row.get("reported_glpk_incumbent", ""):
            issues.append(f"published results row lacks reported_glpk_incumbent: {row.get('instance_id', '<missing>')}")
        if row.get("reported_solver_status", "") != "not_reported":
            issues.append(f"published results row must keep reported_solver_status=not_reported: {row.get('instance_id', '<missing>')}")
        if "not_certified" not in row.get("optimality_label", ""):
            issues.append(f"published results row must keep uncertified optimality_label: {row.get('instance_id', '<missing>')}")
    return rows


def _validate_preflight_plan(
    path: Path,
    *,
    expected_track: str,
    expected_label: str,
    historical_rows: list[dict[str, str]],
    issues: list[str],
) -> dict[str, Any]:
    if not path.exists():
        issues.append(f"preflight plan is missing: {_display(path)}")
        return {"path": _display(path), "status": "missing"}
    payload = _read_json(path, issues, f"preflight plan {_display(path)}")
    tasks = payload.get("tasks", []) if isinstance(payload, dict) else []
    if not isinstance(tasks, list):
        issues.append(f"preflight plan tasks must be a list: {_display(path)}")
        tasks = []
    expected = {
        "schema_version": "glpk_profile_run_plan_v1",
        "run_label": expected_label,
        "solver_track": expected_track,
        "task_count": TASK_COUNT,
        "time_limit_s": int(TIME_LIMIT_S),
        "dry_run": True,
        "max_jobs": 0,
    }
    for key, expected_value in expected.items():
        if payload.get(key) != expected_value:
            issues.append(f"{_display(path)} {key}={payload.get(key)!r}; expected {expected_value!r}")
    statuses = _counts(str(task.get("plan_status", "")) for task in tasks if isinstance(task, dict))
    if statuses != {"deferred_max_jobs": TASK_COUNT}:
        issues.append(f"{_display(path)} plan_status counts={statuses}; expected deferred_max_jobs={TASK_COUNT}")
    if {str(task.get("semantic_profile", "")) for task in tasks if isinstance(task, dict)} != set(PAPER_PROFILES):
        issues.append(f"{_display(path)} semantic profiles do not match paper diagnostic profiles")
    task_summary = _validate_preflight_tasks(path, tasks, historical_rows, issues)
    return {
        "path": _display(path),
        "status": "ok",
        "solver_track": payload.get("solver_track"),
        "task_count": len(tasks),
        "plan_status_counts": statuses,
        "plan_sha256": payload.get("plan_sha256"),
        "task_set_sha256": payload.get("task_set_sha256"),
        **task_summary,
    }


def _validate_preflight_tasks(
    path: Path,
    tasks: list[Any],
    historical_rows: list[dict[str, str]],
    issues: list[str],
) -> dict[str, Any]:
    path_label = _display(path)
    expected_pairs = {
        (row["instance_id"], profile)
        for row in historical_rows
        if row.get("instance_id")
        for profile in PAPER_PROFILES
    }
    pair_counts: dict[tuple[str, str], int] = {}
    semantic_rows: list[dict[str, str]] = []
    dat_rows: list[dict[str, str]] = []
    normalized_cache: dict[str, tuple[Any, dict[str, Any]]] = {}
    for task in tasks:
        if not isinstance(task, dict):
            issues.append(f"{path_label} task is not an object: {task!r}")
            continue
        instance_id = str(task.get("instance_id", ""))
        profile = str(task.get("semantic_profile", ""))
        pair = (instance_id, profile)
        pair_counts[pair] = pair_counts.get(pair, 0) + 1
        if int(task.get("root", -1)) != 1:
            issues.append(f"{path_label} task {instance_id}/{profile} root={task.get('root')!r}; expected 1")
        if task.get("model_family") != "paper_literal_family":
            issues.append(f"{path_label} task {instance_id}/{profile} model_family={task.get('model_family')!r}; expected paper_literal_family")
        if task.get("model_path") != "models/glpk/paper_literal.mod":
            issues.append(f"{path_label} task {instance_id}/{profile} model_path={task.get('model_path')!r}; expected models/glpk/paper_literal.mod")
        _validate_hash(str(task.get("model_path", "")), str(task.get("model_sha256", "")), f"task model {instance_id}/{profile}", issues)
        _validate_hash(
            str(task.get("normalized_path", "")),
            str(task.get("normalized_sha256", "")),
            f"task normalized {instance_id}/{profile}",
            issues,
        )
        _validate_hash(
            _instance_path_from_task(task),
            str(task.get("instance_sha256", "")),
            f"task source {instance_id}/{profile}",
            issues,
        )
        semantic_rows.append(_semantic_task_row(task))
        dat_hash = _render_dat_payload_sha256(task, normalized_cache, issues, path_label)
        if dat_hash:
            dat_rows.append({**_semantic_task_row(task), "dat_sha256": dat_hash})
    duplicates = sorted(pair for pair, count in pair_counts.items() if count > 1)
    if duplicates:
        issues.append(f"{path_label} duplicate instance/profile pairs: {_format_pairs(duplicates)}")
    actual_pairs = set(pair_counts)
    missing = sorted(expected_pairs - actual_pairs)
    extra = sorted(actual_pairs - expected_pairs)
    if missing or extra:
        issues.append(f"{path_label} does not cover exact 58x4 task matrix; missing={_format_pairs(missing)} extra={_format_pairs(extra)}")
    return {
        "unique_instance_profile_pairs": len(actual_pairs),
        "duplicate_instance_profile_pairs": len(duplicates),
        "semantic_signature_sha256": _digest_rows(semantic_rows),
        "dat_payload_count": len(dat_rows),
        "dat_payload_signature_sha256": _digest_rows(dat_rows),
    }


def _validate_cross_track_semantic_signature(summaries: list[dict[str, Any]], issues: list[str]) -> None:
    if len(summaries) != 2:
        return
    historical, modern = summaries
    for key in ("semantic_signature_sha256", "dat_payload_signature_sha256"):
        if historical.get(key) and modern.get(key) and historical.get(key) != modern.get(key):
            issues.append(
                "historical and modern preflight plans differ in "
                f"{key}: {historical.get(key)!r} != {modern.get(key)!r}"
            )
    for summary in summaries:
        if summary.get("dat_payload_count") != TASK_COUNT:
            issues.append(f"{summary.get('path')} rendered {summary.get('dat_payload_count')} DAT payloads; expected {TASK_COUNT}")


def _semantic_task_row(task: dict[str, Any]) -> dict[str, str]:
    keys = (
        "instance_id",
        "class",
        "semantic_profile",
        "root",
        "model_family",
        "model_path",
        "model_sha256",
        "normalized_path",
        "normalized_sha256",
        "instance_sha256",
    )
    return {key: str(task.get(key, "")) for key in keys}


def _render_dat_payload_sha256(
    task: dict[str, Any],
    normalized_cache: dict[str, tuple[Any, dict[str, Any]]],
    issues: list[str],
    path_label: str,
) -> str:
    instance_id = str(task.get("instance_id", ""))
    profile = str(task.get("semantic_profile", ""))
    normalized_path = str(task.get("normalized_path", ""))
    try:
        if normalized_path not in normalized_cache:
            normalized_cache[normalized_path] = load_normalized_instance(ROOT / normalized_path)
        instance, payload = normalized_cache[normalized_path]
        data = mathprog_data(
            instance,
            root=int(task.get("root", 1)),
            model_family=_writer_model_family(str(task.get("model_family", ""))),
            diagnostic_profile=profile,
            source_path=ROOT / normalized_path,
            normalized_payload=payload,
        )
    except Exception as exc:
        issues.append(f"{path_label} cannot render DAT payload for {instance_id}/{profile}: {exc}")
        return ""
    required_fragments = (
        f"# instance_id: {instance_id}",
        f"# semantic_profile: {profile}",
        "# model_family: paper_literal",
        "param n :=",
        "param gamma :=",
        "end;",
    )
    for fragment in required_fragments:
        if fragment not in data:
            issues.append(f"{path_label} DAT payload for {instance_id}/{profile} missing fragment {fragment!r}")
    return sha256(data.encode("utf-8")).hexdigest()


def _writer_model_family(plan_model_family: str) -> str:
    if plan_model_family == "paper_literal_family":
        return PAPER_LITERAL_FAMILY
    if plan_model_family == "corrected_position_segment":
        return CORRECTED
    return plan_model_family


def _instance_path_from_task(task: dict[str, Any]) -> str:
    cls = str(task.get("class", ""))
    instance_id = str(task.get("instance_id", ""))
    if cls and instance_id:
        return f"data/instances/{cls}/{instance_id}.car"
    return ""


def _digest_rows(rows: list[dict[str, str]]) -> str:
    return sha256(json.dumps(sorted(rows, key=lambda row: tuple(row.values())), sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _format_pairs(pairs: list[tuple[str, str]], *, limit: int = 8) -> str:
    rendered = [f"{instance_id}/{profile}" for instance_id, profile in pairs[:limit]]
    if len(pairs) > limit:
        rendered.append(f"...+{len(pairs) - limit}")
    return "[" + ", ".join(rendered) + "]"


def _validate_environment(command_runner: CommandRunner, issues: list[str]) -> dict[str, Any]:
    summary: dict[str, Any] = {"skipped": False}
    modern = _run_checked(command_runner, ["glpsol", "--version"], "modern GLPK", issues)
    legacy = _run_checked(command_runner, ["docker", "run", "--rm", "cars-glpk:4.55", "--version"], "legacy GLPK", issues)
    summary["modern_glpk_version"] = modern
    summary["legacy_glpk_version"] = legacy
    if modern and "GLPK LP/MIP Solver 5.0" not in modern:
        issues.append(f"modern GLPK version is not 5.0: {modern!r}")
    if legacy and "v4.55" not in legacy and "4.55" not in legacy:
        issues.append(f"legacy GLPK version is not 4.55: {legacy!r}")
    return summary


def _long_run_artifact_summary(
    historical_output: Path,
    modern_output: Path,
    warnings: list[str],
) -> list[dict[str, Any]]:
    artifacts = []
    for label, path in (
        ("historical_glpk455_10000", historical_output),
        ("modern_glpk50_10000", modern_output),
    ):
        exists = path.exists()
        artifacts.append({"label": label, "path": _display(path), "exists": exists})
        if exists:
            warnings.append(f"long-run output already exists and must be resumed/appended carefully: {_display(path)}")
    return artifacts


def _run_checked(command_runner: CommandRunner, command: list[str], label: str, issues: list[str]) -> str:
    try:
        completed = command_runner(command)
    except FileNotFoundError as exc:
        issues.append(f"{label} command is unavailable: {command[0]}")
        return ""
    except subprocess.SubprocessError as exc:
        issues.append(f"{label} command failed before producing output: {exc}")
        return ""
    text = (completed.stdout or "") + (completed.stderr or "")
    first_line = text.splitlines()[0].strip() if text.splitlines() else ""
    if completed.returncode != 0:
        issues.append(f"{label} command returned {completed.returncode}: {first_line}")
    return first_line


def _run_command(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, capture_output=True, text=True, check=False)


def _read_csv_checked(path: Path, issues: list[str], label: str) -> list[dict[str, str]]:
    if not path.exists():
        issues.append(f"{label} is missing: {_display(path)}")
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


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


def _validate_hash(relative_path: str, expected_sha256: str, label: str, issues: list[str]) -> None:
    if not relative_path or not expected_sha256:
        return
    path = ROOT / relative_path
    if not path.exists():
        issues.append(f"{label} path is missing: {relative_path}")
        return
    if sha256(path.read_bytes()).hexdigest() != expected_sha256:
        issues.append(f"{label} sha256 mismatch: {relative_path}")


def _counts(values: Any) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return counts


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--historical-manifest", default=str(DEFAULT_HISTORICAL_MANIFEST))
    parser.add_argument("--downloads-manifest", default=str(DEFAULT_DOWNLOADS_MANIFEST))
    parser.add_argument("--published", default=str(DEFAULT_PUBLISHED))
    parser.add_argument("--historical-preflight-plan", default=str(DEFAULT_HISTORICAL_PREFLIGHT_PLAN))
    parser.add_argument("--modern-preflight-plan", default=str(DEFAULT_MODERN_PREFLIGHT_PLAN))
    parser.add_argument("--historical-long-output", default=str(DEFAULT_HISTORICAL_LONG_OUTPUT))
    parser.add_argument("--modern-long-output", default=str(DEFAULT_MODERN_LONG_OUTPUT))
    parser.add_argument("--skip-environment", action="store_true")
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
