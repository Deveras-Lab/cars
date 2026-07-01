#!/usr/bin/env python3
"""Validate the Phase 4 GLPK reproduction protocol without running solvers."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import shlex
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.validate_glpk_run_manifest import validate_manifest  # noqa: E402

DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "reproduction_glpk_historical_v1.json"

PAPER_PROFILES = (
    "paper_literal",
    "paper_odd_returns",
    "paper_gamma_reversed",
    "paper_single_car_allowed",
)
PAPER_PROFILES_CSV = ",".join(PAPER_PROFILES)
TASK_COUNT = 232
INSTANCE_COUNT = 58
TIME_LIMIT_S = "10000"
REQUIRED_MODERN_ALLOWED_FLAGS = {
    "published_status_missing",
    "solver_track_mismatch",
    "solver_version_mismatch",
}


@dataclass(frozen=True)
class ProtocolValidationResult:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_protocol(Path(args.protocol), check_preflight_artifacts=args.check_preflight_artifacts)
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"GLPK reproduction protocol validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
        if result.issue_count > args.max_printed_issues:
            print(f"- ... {result.issue_count - args.max_printed_issues} additional issue(s) omitted")
    return 0 if result.issue_count == 0 else 2


def validate_protocol(
    protocol_path: Path = DEFAULT_PROTOCOL,
    *,
    check_preflight_artifacts: bool = False,
) -> ProtocolValidationResult:
    data = _read_protocol(protocol_path)
    issues: list[str] = []
    commands = _required_list(data, "recommended_commands", issues)
    expected_outputs = set(_string_values(data.get("expected_outputs_after_execution", [])))
    parsed_commands = [_parse_command(command, index, issues) for index, command in enumerate(commands)]

    _validate_protocol_metadata(data, issues)
    _validate_required_phase_text(data, issues)
    _validate_command_sequence(parsed_commands, issues)
    _validate_expected_outputs(parsed_commands, expected_outputs, issues)
    _validate_modern_diagnostic_boundaries(data, parsed_commands, expected_outputs, issues)
    preflight_checks = (
        _validate_existing_preflight_artifacts(parsed_commands, issues) if check_preflight_artifacts else []
    )

    summary = {
        "protocol": _display(protocol_path),
        "command_count": len(commands),
        "expected_output_count": len(expected_outputs),
        "paper_profiles": list(PAPER_PROFILES),
        "expected_task_count": TASK_COUNT,
        "expected_instance_count": INSTANCE_COUNT,
        "expected_time_limit_s": TIME_LIMIT_S,
        "checked_preflight_artifacts": check_preflight_artifacts,
        "preflight_artifact_checks": preflight_checks,
    }
    return ProtocolValidationResult(len(issues), issues, summary)


def _validate_protocol_metadata(data: dict[str, Any], issues: list[str]) -> None:
    expected_scalars = {
        "protocol_label": "reproduction_glpk_historical_v1",
        "status": "planned",
        "evidence_label": "diagnostic_evidence",
        "work_units_kind": "solution_cost_calls",
    }
    for key, expected in expected_scalars.items():
        if data.get(key) != expected:
            issues.append(f"{key}={data.get(key)!r}; expected {expected!r}")
    validation_track = data.get("validation_track", {})
    if not isinstance(validation_track, dict):
        issues.append("validation_track must be an object")
        return
    expected_track = {
        "primary_track": "historical_reproduction_glpk",
        "instance_count": INSTANCE_COUNT,
        "historical_solver_track": "glpk_4_55_legacy",
        "modern_diagnostic_track": "glpk_5_0_modern",
        "time_limit_s": int(TIME_LIMIT_S),
        "gate_status": "not_passed",
    }
    for key, expected in expected_track.items():
        if validation_track.get(key) != expected:
            issues.append(f"validation_track.{key}={validation_track.get(key)!r}; expected {expected!r}")
    if tuple(_string_values(validation_track.get("semantic_profiles", []))) != PAPER_PROFILES:
        issues.append("validation_track.semantic_profiles does not match the four printed-model diagnostic profiles")


def _validate_required_phase_text(data: dict[str, Any], issues: list[str]) -> None:
    anti_claims = " ".join(_string_values(data.get("anti_claims", []))).lower()
    for phrase in (
        "not an executed reproduction result",
        "diagnostic solver-track audit",
        "do not make it historical reproduction evidence",
    ):
        if phrase not in anti_claims:
            issues.append(f"anti_claims missing phrase: {phrase!r}")
    phases = data.get("required_phases", [])
    if not isinstance(phases, list):
        issues.append("required_phases must be a list")
        return
    phase_text = {str(phase.get("name", "")): " ".join(_string_values(phase.get("minimum_evidence", []))) for phase in phases if isinstance(phase, dict)}
    for phase_name in ("historical_glpk455_profile_run", "modern_glpk50_diagnostic_run"):
        text = phase_text.get(phase_name, "")
        if "strict manifest validation reparses log_path" not in text:
            issues.append(f"{phase_name} minimum_evidence must require strict log_path reparse")
        if "solver_version, status, objective, best_bound, gap_percent and nodes" not in text:
            issues.append(f"{phase_name} minimum_evidence must name parsed log fields")
    historical_text = phase_text.get("historical_glpk455_profile_run", "")
    if "legacy GLPK summary JSON files" not in historical_text:
        issues.append("historical_glpk455_profile_run must require legacy summary JSON evidence")
    modern_text = phase_text.get("modern_glpk50_diagnostic_run", "")
    if "explicitly allow solver_track_mismatch and solver_version_mismatch" not in modern_text:
        issues.append("modern_glpk50_diagnostic_run must require explicit solver mismatch allowances")
    if "solver_version containing GLPK 5.0" not in modern_text:
        issues.append("modern_glpk50_diagnostic_run must require GLPK 5.0 solver_version evidence")


def _validate_command_sequence(commands: list[dict[str, Any]], issues: list[str]) -> None:
    if len(commands) != 13:
        issues.append(f"recommended_commands has {len(commands)} entries; expected 13")
        return
    _validate_sweep_command(commands[0], track="legacy", label="phase4_historical_glpk455_10000_preflight", output="experiments/runs/raw/phase4_historical_glpk455_10000_preflight_runs.csv", preflight=True, issues=issues)
    _validate_manifest_command(commands[1], track="glpk_4_55_legacy", plan="experiments/runs/raw/phase4_historical_glpk455_10000_preflight/run_plan.json", events="experiments/runs/raw/phase4_historical_glpk455_10000_preflight/run_events.jsonl", runs="experiments/runs/raw/phase4_historical_glpk455_10000_preflight_runs.csv", strict=False, issues=issues)
    _validate_sweep_command(commands[2], track="modern", label="phase4_modern_glpk50_10000_preflight", output="experiments/runs/raw/phase4_modern_glpk50_10000_preflight_runs.csv", preflight=True, issues=issues)
    _validate_manifest_command(commands[3], track="glpk_5_0_modern", plan="experiments/runs/raw/phase4_modern_glpk50_10000_preflight/run_plan.json", events="experiments/runs/raw/phase4_modern_glpk50_10000_preflight/run_events.jsonl", runs="experiments/runs/raw/phase4_modern_glpk50_10000_preflight_runs.csv", strict=False, issues=issues)
    _validate_sweep_command(commands[4], track="legacy", label="phase4_historical_glpk455_10000", output="experiments/runs/raw/phase4_historical_glpk455_10000_runs.csv", preflight=False, issues=issues)
    _validate_sweep_command(commands[5], track="modern", label="phase4_modern_glpk50_10000", output="experiments/runs/raw/phase4_modern_glpk50_10000_runs.csv", preflight=False, issues=issues)
    _validate_manifest_command(commands[6], track="glpk_4_55_legacy", plan="experiments/runs/raw/phase4_historical_glpk455_10000/run_plan.json", events="experiments/runs/raw/phase4_historical_glpk455_10000/run_events.jsonl", runs="experiments/runs/raw/phase4_historical_glpk455_10000_runs.csv", strict=True, issues=issues)
    _validate_manifest_command(commands[7], track="glpk_5_0_modern", plan="experiments/runs/raw/phase4_modern_glpk50_10000/run_plan.json", events="experiments/runs/raw/phase4_modern_glpk50_10000/run_events.jsonl", runs="experiments/runs/raw/phase4_modern_glpk50_10000_runs.csv", strict=True, issues=issues)
    _validate_compare_command(commands[8], track="glpk_4_55_legacy", runs="experiments/runs/raw/phase4_historical_glpk455_10000_runs.csv", plan="experiments/runs/raw/phase4_historical_glpk455_10000/run_plan.json", events="experiments/runs/raw/phase4_historical_glpk455_10000/run_events.jsonl", output="experiments/runs/raw/phase4_historical_glpk455_10000_comparison.csv", report="experiments/runs/raw/phase4_historical_glpk455_10000_gate_report.json", modern=False, issues=issues)
    _validate_compare_command(commands[9], track="glpk_5_0_modern", runs="experiments/runs/raw/phase4_modern_glpk50_10000_runs.csv", plan="experiments/runs/raw/phase4_modern_glpk50_10000/run_plan.json", events="experiments/runs/raw/phase4_modern_glpk50_10000/run_events.jsonl", output="experiments/runs/raw/phase4_modern_glpk50_10000_comparison.csv", report="experiments/runs/raw/phase4_modern_glpk50_10000_gate_report.json", modern=True, issues=issues)
    _validate_completion_command(commands[10], issues)
    _validate_static_protocol_validator_command(commands[11], issues)
    _validate_hygiene_command(commands[12], issues)


def _validate_sweep_command(command: dict[str, Any], *, track: str, label: str, output: str, preflight: bool, issues: list[str]) -> None:
    _expect_program(command, "scripts/run_glpk_profile_sweep.py", issues)
    options = command["options"]
    _expect_option(command, "--profiles", PAPER_PROFILES_CSV, issues)
    _expect_option(command, "--time-limit-s", TIME_LIMIT_S, issues)
    _expect_option(command, "--solver-track", track, issues)
    _expect_option(command, "--run-label", label, issues)
    _expect_option(command, "--output", output, issues)
    for flag in ("--resume", "--append-output"):
        if flag not in command["flags"]:
            issues.append(f"command {command['index']} must include {flag}")
    if "--overwrite-output" in command["flags"]:
        issues.append(f"command {command['index']} must not use --overwrite-output")
    if preflight:
        if "--dry-run" not in command["flags"]:
            issues.append(f"command {command['index']} preflight must include --dry-run")
        _expect_option(command, "--max-jobs", "0", issues)
    else:
        if "--dry-run" in command["flags"]:
            issues.append(f"command {command['index']} long run must not include --dry-run")
        if "--max-jobs" in options:
            issues.append(f"command {command['index']} long run must not include --max-jobs")
        _expect_min_int_option(command, "--workers", 10, issues)
        _expect_option(command, "--plan-output", output.replace("_runs.csv", "_plan.csv"), issues)


def _validate_manifest_command(command: dict[str, Any], *, track: str, plan: str, events: str, runs: str, strict: bool, issues: list[str]) -> None:
    _expect_program(command, "scripts/validate_glpk_run_manifest.py", issues)
    _expect_option(command, "--plan", plan, issues)
    _expect_option(command, "--events", events, issues)
    _expect_option(command, "--runs", runs, issues)
    _expect_option(command, "--expected-solver-track", track, issues)
    _expect_option(command, "--expected-time-limit-s", TIME_LIMIT_S, issues)
    _expect_option(command, "--expected-task-count", str(TASK_COUNT), issues)
    _expect_option(command, "--expected-instances", str(INSTANCE_COUNT), issues)
    _expect_option(command, "--expected-profiles", PAPER_PROFILES_CSV, issues)
    if "--json" not in command["flags"]:
        issues.append(f"command {command['index']} must include --json")
    if strict and "--strict-gate" not in command["flags"]:
        issues.append(f"command {command['index']} must include --strict-gate")
    if not strict and "--strict-gate" in command["flags"]:
        issues.append(f"command {command['index']} preflight manifest validation must not include --strict-gate")


def _validate_compare_command(command: dict[str, Any], *, track: str, runs: str, plan: str, events: str, output: str, report: str, modern: bool, issues: list[str]) -> None:
    _expect_program(command, "scripts/compare_published_results.py", issues)
    _expect_option(command, "--published", "data/published/sbpo2025_results.csv", issues)
    _expect_option(command, "--runs", runs, issues)
    _expect_option(command, "--profiles", PAPER_PROFILES_CSV, issues)
    _expect_option(command, "--manifest-plan", plan, issues)
    _expect_option(command, "--manifest-events", events, issues)
    _expect_option(command, "--strict-solver-track", track, issues)
    _expect_option(command, "--strict-time-limit-s", TIME_LIMIT_S, issues)
    _expect_option(command, "--strict-expected-instances", str(INSTANCE_COUNT), issues)
    _expect_option(command, "--strict-expected-profiles", PAPER_PROFILES_CSV, issues)
    _expect_option(command, "--output", output, issues)
    _expect_option(command, "--gate-report-json", report, issues)
    if "--strict-gate" not in command["flags"]:
        issues.append(f"command {command['index']} comparison must include --strict-gate")
    raw_flags = command["options"].get("--strict-allowed-flags", "")
    allowed_flags = set(_csv_values(raw_flags))
    if modern:
        if allowed_flags != REQUIRED_MODERN_ALLOWED_FLAGS:
            issues.append(
                f"command {command['index']} modern comparison strict-allowed-flags={sorted(allowed_flags)}; "
                f"expected {sorted(REQUIRED_MODERN_ALLOWED_FLAGS)}"
            )
    elif raw_flags:
        issues.append(f"command {command['index']} historical comparison must not override --strict-allowed-flags")


def _validate_hygiene_command(command: dict[str, Any], issues: list[str]) -> None:
    _expect_program(command, "scripts/validate_reproducibility_hygiene.py", issues)
    for flag in ("--include-csv", "--json"):
        if flag not in command["flags"]:
            issues.append(f"command {command['index']} hygiene validation must include {flag}")


def _validate_static_protocol_validator_command(command: dict[str, Any], issues: list[str]) -> None:
    _expect_program(command, "scripts/validate_glpk_reproduction_protocol.py", issues)
    if "--json" not in command["flags"]:
        issues.append(f"command {command['index']} static protocol validation must include --json")


def _validate_completion_command(command: dict[str, Any], issues: list[str]) -> None:
    _expect_program(command, "scripts/validate_phase4_completion.py", issues)
    if "--json" not in command["flags"]:
        issues.append(f"command {command['index']} completion validation must include --json")
    for forbidden in ("--skip-readiness", "--skip-environment"):
        if forbidden in command["flags"]:
            issues.append(f"command {command['index']} completion validation must not include {forbidden}")


def _validate_expected_outputs(commands: list[dict[str, Any]], expected_outputs: set[str], issues: list[str]) -> None:
    required_outputs = {
        value
        for command in commands
        for key, value in command["options"].items()
        if key in {"--output", "--plan-output", "--gate-report-json"}
    }
    for command in commands:
        for key in ("--plan", "--events", "--manifest-plan", "--manifest-events"):
            value = command["options"].get(key, "")
            if value:
                required_outputs.add(value)
    missing = sorted(required_outputs - expected_outputs)
    if missing:
        issues.append("expected_outputs_after_execution missing command artifacts: " + ", ".join(missing))
    if "experiments/runs/raw/phase4_protocol_execution_v1.jsonl" not in expected_outputs:
        issues.append("expected_outputs_after_execution must include phase4_protocol_execution_v1.jsonl")
    if "experiments/runs/raw/phase4_historical_glpk455_10000/summaries/*.json" not in expected_outputs:
        issues.append("expected_outputs_after_execution must include legacy summary JSON glob")


def _validate_modern_diagnostic_boundaries(
    data: dict[str, Any],
    commands: list[dict[str, Any]],
    expected_outputs: set[str],
    issues: list[str],
) -> None:
    modern_commands = [command for command in commands if "glpk_5_0_modern" in command["raw"] or "phase4_modern_glpk50" in command["raw"] or "--solver-track modern" in command["raw"]]
    for command in modern_commands:
        if "historical_glpk455" in command["raw"]:
            issues.append(f"command {command['index']} mixes modern and historical path labels")
    for output in expected_outputs:
        if "phase4_modern" in output and "historical" in output:
            issues.append(f"modern expected output must not include historical label: {output}")
    purpose = str(data.get("purpose", "")).lower()
    if "without claiming" not in purpose or "reproduction" not in purpose:
        issues.append("purpose must state that the protocol does not claim executed reproduction")


def _validate_existing_preflight_artifacts(commands: list[dict[str, Any]], issues: list[str]) -> list[dict[str, Any]]:
    if len(commands) < 4:
        issues.append("cannot check preflight artifacts because the command sequence is incomplete")
        return []
    checks: list[dict[str, Any]] = []
    for command_index, label in ((1, "historical_glpk455_preflight"), (3, "modern_glpk50_preflight")):
        command = commands[command_index]
        options = command["options"]
        required = (
            "--plan",
            "--events",
            "--runs",
            "--expected-solver-track",
            "--expected-time-limit-s",
            "--expected-task-count",
            "--expected-instances",
            "--expected-profiles",
        )
        missing_options = [option for option in required if option not in options]
        if missing_options:
            issues.append(f"{label} manifest command is missing options: {', '.join(missing_options)}")
            continue
        result = validate_manifest(
            plan_path=ROOT / options["--plan"],
            events_path=ROOT / options["--events"],
            runs_path=ROOT / options["--runs"],
            strict_gate=False,
            expected_solver_track=options["--expected-solver-track"],
            expected_time_limit_s=options["--expected-time-limit-s"],
            expected_task_count=int(options["--expected-task-count"]),
            expected_instance_count=int(options["--expected-instances"]),
            expected_profiles=tuple(_csv_values(options["--expected-profiles"])),
        )
        for issue in result.issues:
            issues.append(f"{label}: {issue}")
        _validate_preflight_plan_shape(label, ROOT / options["--plan"], result.summary, issues)
        checks.append(
            {
                "label": label,
                "status": "ok" if result.issue_count == 0 else "failed",
                "task_count": result.summary.get("task_count"),
                "queued_task_count": result.summary.get("queued_task_count"),
                "deferred_task_count": result.summary.get("deferred_task_count"),
                "run_row_count": result.summary.get("run_row_count"),
                "completed_event_count": result.summary.get("completed_event_count"),
                "failed_event_count": result.summary.get("failed_event_count"),
            }
        )
    return checks


def _validate_preflight_plan_shape(
    label: str,
    plan_path: Path,
    manifest_summary: dict[str, Any],
    issues: list[str],
) -> None:
    if not plan_path.exists():
        issues.append(f"{label}: preflight run_plan.json is missing: {_display(plan_path)}")
        return
    plan = _read_protocol(plan_path)
    expected_scalars = {
        "dry_run": True,
        "max_jobs": 0,
        "task_count": TASK_COUNT,
    }
    for key, expected in expected_scalars.items():
        if plan.get(key) != expected:
            issues.append(f"{label}: run_plan {key}={plan.get(key)!r}; expected {expected!r}")
    expected_counts = {
        "queued_task_count": 0,
        "deferred_task_count": TASK_COUNT,
        "run_row_count": 0,
        "completed_event_count": 0,
        "failed_event_count": 0,
    }
    for key, expected in expected_counts.items():
        if manifest_summary.get(key) != expected:
            issues.append(f"{label}: {key}={manifest_summary.get(key)!r}; expected {expected!r}")


def _expect_program(command: dict[str, Any], expected: str, issues: list[str]) -> None:
    if command["program"] != expected:
        issues.append(f"command {command['index']} program={command['program']!r}; expected {expected!r}")


def _expect_option(command: dict[str, Any], option: str, expected: str, issues: list[str]) -> None:
    actual = command["options"].get(option)
    if actual != expected:
        issues.append(f"command {command['index']} {option}={actual!r}; expected {expected!r}")


def _expect_min_int_option(command: dict[str, Any], option: str, minimum: int, issues: list[str]) -> None:
    actual = command["options"].get(option)
    try:
        parsed = int(actual) if actual is not None else None
    except ValueError:
        parsed = None
    if parsed is None or parsed < minimum:
        issues.append(f"command {command['index']} {option}={actual!r}; expected integer >= {minimum}")


def _parse_command(command: str, index: int, issues: list[str]) -> dict[str, Any]:
    try:
        parts = shlex.split(command)
    except ValueError as exc:
        issues.append(f"command {index} cannot be parsed: {exc}")
        parts = []
    effective = list(parts)
    if effective and "=" in effective[0] and effective[0].startswith("PYTHONPATH="):
        effective = effective[1:]
    if effective[:1] == ["python"] or (effective and effective[0].endswith("/python")):
        effective = effective[1:]
    program = effective[0] if effective else ""
    options: dict[str, str] = {}
    flags: set[str] = set()
    position = 1
    while position < len(effective):
        token = effective[position]
        if not token.startswith("--"):
            position += 1
            continue
        if position + 1 < len(effective) and not effective[position + 1].startswith("--"):
            options[token] = effective[position + 1]
            position += 2
        else:
            flags.add(token)
            position += 1
    return {"index": index, "raw": command, "parts": parts, "effective": effective, "program": program, "options": options, "flags": flags}


def _read_protocol(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise ValueError(f"protocol must be a JSON object: {path}")
    return payload


def _required_list(data: dict[str, Any], key: str, issues: list[str]) -> list[str]:
    value = data.get(key)
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        issues.append(f"{key} must be a list of strings")
        return []
    return value


def _string_values(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value if item is not None]
    return []


def _csv_values(raw: str) -> list[str]:
    return [value.strip() for value in raw.split(",") if value.strip()]


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument(
        "--check-preflight-artifacts",
        action="store_true",
        help="also validate the existing dry-run preflight plan/events/raw artifacts referenced by the protocol",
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
