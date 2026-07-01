#!/usr/bin/env python3
"""Validate append-only Phase 4 protocol-runner command events."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import shlex
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "reproduction_glpk_historical_v1.json"
DEFAULT_LOG = ROOT / "experiments" / "runs" / "raw" / "phase4_protocol_execution_v1.jsonl"
EVENT_SCHEMA = "phase4_protocol_command_event_v1"
EVENT_TYPES = {"started", "completed", "failed", "refused"}


@dataclass(frozen=True)
class CommandSpec:
    index: int
    raw: str
    argv: list[str]
    env_updates: dict[str, str]
    command_kind: str
    command_sha256: str
    is_long_glpk_solve: bool


@dataclass(frozen=True)
class ExecutionValidationResult:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_execution_log(
        protocol_path=Path(args.protocol),
        log_path=Path(args.log_jsonl),
        require_log=args.require_log,
        require_long_terminal=args.require_long_terminal,
        allow_in_progress_command_kinds=tuple(args.allow_in_progress_command_kind),
    )
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase4 protocol execution validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
        if result.issue_count > args.max_printed_issues:
            print(f"- ... {result.issue_count - args.max_printed_issues} additional issue(s) omitted")
    return 0 if result.issue_count == 0 else 2


def validate_execution_log(
    *,
    protocol_path: Path = DEFAULT_PROTOCOL,
    log_path: Path = DEFAULT_LOG,
    require_log: bool = False,
    require_long_terminal: bool = False,
    allow_in_progress_command_kinds: tuple[str, ...] = (),
) -> ExecutionValidationResult:
    issues: list[str] = []
    protocol_sha256 = _sha256_file(protocol_path)
    commands = _command_specs(_read_protocol(protocol_path))
    command_by_index = {command.index: command for command in commands}
    if not log_path.exists():
        if require_log:
            issues.append(f"protocol execution log is missing: {_display(log_path)}")
        return ExecutionValidationResult(
            len(issues),
            issues,
            {
                "protocol": _display(protocol_path),
                "protocol_sha256": protocol_sha256,
                "log_jsonl": _display(log_path),
                "execution_log_status": "missing",
                "event_count": 0,
                "started_event_count": 0,
                "completed_event_count": 0,
                "failed_event_count": 0,
                "refused_event_count": 0,
                "executed_command_count": 0,
                "refused_command_count": 0,
                "long_started_event_count": 0,
                "require_long_terminal": require_long_terminal,
                "allow_in_progress_command_kinds": list(allow_in_progress_command_kinds),
                "anti_claims": _anti_claims(),
            },
        )
    events = _read_jsonl(log_path, issues)
    active_started: dict[int, list[dict[str, Any]]] = {}
    completed_commands: set[int] = set()
    failed_commands: set[int] = set()
    refused_commands: set[int] = set()
    long_started_count = 0
    terminal_commands: set[int] = set()
    for line_number, event in events:
        _validate_event_shape(
            line_number,
            event,
            protocol_path=protocol_path,
            protocol_sha256=protocol_sha256,
            command_by_index=command_by_index,
            issues=issues,
        )
        command_index = _optional_int(event.get("command_index"))
        event_type = str(event.get("event_type", ""))
        command = command_by_index.get(command_index) if command_index is not None else None
        if command is not None and event_type == "started":
            active_started.setdefault(command.index, []).append(event)
            if command.is_long_glpk_solve:
                long_started_count += 1
        elif command is not None and event_type in {"completed", "failed"}:
            started = active_started.get(command.index, [])
            if not started:
                issues.append(f"line {line_number}: {event_type} event has no unmatched started event for command {command.index}")
            else:
                started.pop()
            if event_type == "completed":
                completed_commands.add(command.index)
            else:
                failed_commands.add(command.index)
            terminal_commands.add(command.index)
        elif command is not None and event_type == "refused":
            refused_commands.add(command.index)
            if active_started.get(command.index):
                issues.append(f"line {line_number}: refused event appears while command {command.index} has an unmatched started event")
    for command_index, unmatched in sorted(active_started.items()):
        if unmatched:
            command = command_by_index.get(command_index)
            allowed_kinds = set(allow_in_progress_command_kinds)
            if command_index in terminal_commands:
                continue
            if command is None or command.command_kind not in allowed_kinds:
                issues.append(f"command {command_index} has {len(unmatched)} unmatched started event(s)")
    if require_long_terminal:
        missing_long_terminal = [
            command.index for command in commands if command.is_long_glpk_solve and command.index not in terminal_commands
        ]
        if missing_long_terminal:
            issues.append(
                "long GLPK solve commands lack terminal events: "
                + ",".join(str(command_index) for command_index in missing_long_terminal)
            )
    event_type_counts = _counts(str(event.get("event_type", "")) for _line, event in events)
    summary = {
        "protocol": _display(protocol_path),
        "protocol_sha256": protocol_sha256,
        "log_jsonl": _display(log_path),
        "execution_log_status": "present",
        "event_count": len(events),
        "started_event_count": event_type_counts.get("started", 0),
        "completed_event_count": event_type_counts.get("completed", 0),
        "failed_event_count": event_type_counts.get("failed", 0),
        "refused_event_count": event_type_counts.get("refused", 0),
        "executed_command_count": len(completed_commands | failed_commands),
        "refused_command_count": len(refused_commands),
        "long_started_event_count": long_started_count,
        "require_long_terminal": require_long_terminal,
        "allow_in_progress_command_kinds": list(allow_in_progress_command_kinds),
        "anti_claims": _anti_claims(),
    }
    return ExecutionValidationResult(len(issues), issues, summary)


def _validate_event_shape(
    line_number: int,
    event: dict[str, Any],
    *,
    protocol_path: Path,
    protocol_sha256: str,
    command_by_index: dict[int, CommandSpec],
    issues: list[str],
) -> None:
    if event.get("schema_version") != EVENT_SCHEMA:
        issues.append(f"line {line_number}: schema_version={event.get('schema_version')!r}; expected {EVENT_SCHEMA!r}")
    event_type = str(event.get("event_type", ""))
    if event_type not in EVENT_TYPES:
        issues.append(f"line {line_number}: unsupported event_type={event_type!r}")
    if event.get("protocol_path") != _display(protocol_path):
        issues.append(f"line {line_number}: protocol_path={event.get('protocol_path')!r}; expected {_display(protocol_path)!r}")
    for key in ("protocol_sha256", "expected_protocol_sha256"):
        if event.get(key) != protocol_sha256:
            issues.append(f"line {line_number}: {key}={event.get(key)!r}; expected {protocol_sha256!r}")
    command_index = _optional_int(event.get("command_index"))
    if command_index is None:
        issues.append(f"line {line_number}: command_index must be an integer")
        return
    command = command_by_index.get(command_index)
    if command is None:
        issues.append(f"line {line_number}: command_index={command_index} is not in the current protocol")
        return
    expected = {
        "command_kind": command.command_kind,
        "command_sha256": command.command_sha256,
        "raw_command": command.raw,
        "is_long_glpk_solve": command.is_long_glpk_solve,
        "argv": command.argv,
        "env_updates": command.env_updates,
    }
    for key, expected_value in expected.items():
        if event.get(key) != expected_value:
            issues.append(f"line {line_number}: {key}={event.get(key)!r}; expected {expected_value!r}")
    if not event.get("event_at_utc"):
        issues.append(f"line {line_number}: event_at_utc is required")
    if not event.get("cwd"):
        issues.append(f"line {line_number}: cwd is required")
    allow_long_runs = event.get("allow_long_runs")
    if not isinstance(allow_long_runs, bool):
        issues.append(f"line {line_number}: allow_long_runs must be boolean")
    if command.is_long_glpk_solve and event_type == "started" and allow_long_runs is not True:
        issues.append(f"line {line_number}: long GLPK solve command {command.index} started without allow_long_runs=true")
    _validate_exit_fields(line_number, event, event_type, issues)
    for key in ("stdout_bytes", "stderr_bytes"):
        value = event.get(key)
        if not isinstance(value, int) or value < 0:
            issues.append(f"line {line_number}: {key} must be a non-negative integer")
    for key in ("stdout_tail", "stderr_tail"):
        if not isinstance(event.get(key, ""), str):
            issues.append(f"line {line_number}: {key} must be a string")


def _validate_exit_fields(line_number: int, event: dict[str, Any], event_type: str, issues: list[str]) -> None:
    exit_code = event.get("exit_code")
    wall_time = event.get("wall_time_s")
    if event_type == "started":
        if exit_code is not None:
            issues.append(f"line {line_number}: started event must not have exit_code")
        if wall_time is not None:
            issues.append(f"line {line_number}: started event must not have wall_time_s")
    elif event_type == "completed":
        if exit_code != 0:
            issues.append(f"line {line_number}: completed event exit_code={exit_code!r}; expected 0")
        if not isinstance(wall_time, (int, float)) or wall_time < 0:
            issues.append(f"line {line_number}: completed event wall_time_s must be non-negative")
    elif event_type == "failed":
        if not isinstance(exit_code, int) or exit_code == 0:
            issues.append(f"line {line_number}: failed event exit_code must be a nonzero integer")
        if not isinstance(wall_time, (int, float)) or wall_time < 0:
            issues.append(f"line {line_number}: failed event wall_time_s must be non-negative")
    elif event_type == "refused":
        if exit_code is not None:
            issues.append(f"line {line_number}: refused event must not have exit_code")


def _command_specs(protocol: dict[str, Any]) -> list[CommandSpec]:
    commands = protocol.get("recommended_commands", [])
    if not isinstance(commands, list) or not all(isinstance(command, str) for command in commands):
        raise ValueError("protocol recommended_commands must be a list of strings")
    return [_parse_command(command, index) for index, command in enumerate(commands)]


def _parse_command(raw: str, index: int) -> CommandSpec:
    parts = shlex.split(raw)
    env_updates: dict[str, str] = {}
    while parts and _is_env_assignment(parts[0]):
        key, value = parts.pop(0).split("=", 1)
        env_updates[key] = value
    if not parts:
        raise ValueError(f"protocol command {index} is empty after environment assignments")
    return CommandSpec(
        index=index,
        raw=raw,
        argv=parts,
        env_updates=env_updates,
        command_kind=_command_kind(parts),
        command_sha256=sha256(raw.encode("utf-8")).hexdigest(),
        is_long_glpk_solve=_is_long_glpk_solve(parts),
    )


def _is_env_assignment(token: str) -> bool:
    key, sep, _value = token.partition("=")
    return bool(sep and key and key.replace("_", "").isalnum() and not key[0].isdigit())


def _command_kind(argv: list[str]) -> str:
    joined = " ".join(argv)
    if "scripts/run_glpk_profile_sweep.py" in joined:
        return "glpk_profile_sweep"
    if "scripts/validate_glpk_run_manifest.py" in joined:
        return "manifest_validation"
    if "scripts/compare_published_results.py" in joined:
        return "published_comparison"
    if "scripts/validate_phase4_completion.py" in joined:
        return "phase4_completion"
    if "scripts/validate_glpk_reproduction_protocol.py" in joined:
        return "protocol_validation"
    if "scripts/validate_reproducibility_hygiene.py" in joined:
        return "hygiene_validation"
    return "other"


def _is_long_glpk_solve(argv: list[str]) -> bool:
    if "scripts/run_glpk_profile_sweep.py" not in argv:
        return False
    flags = set(argv)
    return "--dry-run" not in flags and "--max-jobs" not in flags


def _read_protocol(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise ValueError(f"protocol must be a JSON object: {path}")
    return payload


def _read_jsonl(path: Path, issues: list[str]) -> list[tuple[int, dict[str, Any]]]:
    rows: list[tuple[int, dict[str, Any]]] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                payload = json.loads(stripped)
            except json.JSONDecodeError as exc:
                issues.append(f"line {line_number}: invalid JSON: {exc}")
                continue
            if not isinstance(payload, dict):
                issues.append(f"line {line_number}: event must be a JSON object")
                continue
            rows.append((line_number, payload))
    return rows


def _counts(values: Any) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return counts


def _optional_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    return None


def _sha256_file(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _anti_claims() -> list[str]:
    return [
        "This validator checks runner provenance only.",
        "It does not interpret GLPK solver results or published-result agreement.",
        "A valid runner log is not Phase 4 completion evidence without strict run manifests, comparisons, and gate reports.",
    ]


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--log-jsonl", default=str(DEFAULT_LOG))
    parser.add_argument("--require-log", action="store_true", help="fail if the protocol execution JSONL log is absent")
    parser.add_argument("--require-long-terminal", action="store_true", help="require terminal events for the long GLPK solve commands")
    parser.add_argument(
        "--allow-in-progress-command-kind",
        action="append",
        default=[],
        help="allow unmatched started events for this command kind; repeat for multiple kinds",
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
