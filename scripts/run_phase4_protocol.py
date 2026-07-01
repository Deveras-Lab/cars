#!/usr/bin/env python3
"""Run the Phase 4 protocol commands with append-only command provenance."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
from time import perf_counter
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.validate_glpk_reproduction_protocol import validate_protocol  # noqa: E402
from scripts.validate_phase4_readiness import validate_readiness  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "reproduction_glpk_historical_v1.json"
DEFAULT_LOG = ROOT / "experiments" / "runs" / "raw" / "phase4_protocol_execution_v1.jsonl"
OUTPUT_LIMIT = 4000
ALLOWED_ENV_UPDATES = {"PYTHONPATH": "src"}
ALLOWED_PYTHON_TARGETS = {
    "scripts/run_glpk_profile_sweep.py",
    "scripts/validate_glpk_run_manifest.py",
    "scripts/compare_published_results.py",
    "scripts/validate_phase4_completion.py",
    "scripts/validate_glpk_reproduction_protocol.py",
    "scripts/validate_reproducibility_hygiene.py",
}
ALLOWED_SCRIPT_FLAGS = {
    "scripts/run_glpk_profile_sweep.py": {
        "--profiles",
        "--time-limit-s",
        "--solver-track",
        "--run-label",
        "--output",
        "--plan-output",
        "--max-jobs",
        "--workers",
        "--dry-run",
        "--resume",
        "--append-output",
    },
    "scripts/validate_glpk_run_manifest.py": {
        "--plan",
        "--events",
        "--runs",
        "--expected-solver-track",
        "--expected-time-limit-s",
        "--expected-task-count",
        "--expected-instances",
        "--expected-profiles",
        "--strict-gate",
        "--json",
    },
    "scripts/compare_published_results.py": {
        "--published",
        "--runs",
        "--profiles",
        "--strict-gate",
        "--manifest-plan",
        "--manifest-events",
        "--strict-solver-track",
        "--strict-time-limit-s",
        "--strict-expected-instances",
        "--strict-expected-profiles",
        "--strict-allowed-flags",
        "--output",
        "--gate-report-json",
    },
    "scripts/validate_phase4_completion.py": {"--json"},
    "scripts/validate_glpk_reproduction_protocol.py": {"--json"},
    "scripts/validate_reproducibility_hygiene.py": {"--include-csv", "--json"},
}
SHELL_CONTROL_TOKENS = {"|", "||", "&&", ";"}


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
class RunnerResult:
    exit_code: int
    summary: dict[str, Any]


@dataclass(frozen=True)
class CommandExecution:
    exit_code: int
    wall_time_s: float
    stdout_bytes: int
    stderr_bytes: int
    stdout_tail: str
    stderr_tail: str
    stdout_log_path: str
    stderr_log_path: str


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = run_protocol(
        protocol_path=Path(args.protocol),
        log_jsonl=Path(args.log_jsonl),
        start_index=args.start_index,
        end_index=args.end_index,
        execute=args.execute,
        allow_long_runs=args.allow_long_runs,
        skip_static_validation=args.skip_static_validation,
        cwd=Path(args.cwd),
    )
    payload = {"status": "ok" if result.exit_code == 0 else "failed", **result.summary}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(
            "phase4 protocol runner "
            f"{payload['status']}: selected={payload['selected_command_count']} "
            f"executed={payload['executed_command_count']} refused={payload['refused_command_count']}"
        )
        for command in payload["commands"]:
            print(
                f"- #{command['index']}: {command['command_kind']} "
                f"long={command['is_long_glpk_solve']} status={command['status']}"
            )
    return result.exit_code


def run_protocol(
    *,
    protocol_path: Path = DEFAULT_PROTOCOL,
    log_jsonl: Path = DEFAULT_LOG,
    start_index: int = 0,
    end_index: int | None = None,
    execute: bool = False,
    allow_long_runs: bool = False,
    skip_static_validation: bool = False,
    cwd: Path = ROOT,
) -> RunnerResult:
    initial_protocol_sha256 = _sha256_file(protocol_path)
    protocol = _read_protocol(protocol_path)
    commands = _command_specs(protocol)
    selected = _slice_commands(commands, start_index=start_index, end_index=end_index)
    issues: list[str] = _validate_command_specs(commands, allow_python_c=skip_static_validation)
    if not skip_static_validation:
        validation = validate_protocol(protocol_path, check_preflight_artifacts=True)
        issues.extend(validation.issues)
    if not selected:
        issues.append("no protocol commands selected")
    long_commands = [command for command in selected if command.is_long_glpk_solve]
    if execute and long_commands and not allow_long_runs:
        issues.append(
            "refusing long GLPK solve commands without --allow-long-runs: "
            + ",".join(str(command.index) for command in long_commands)
        )
    if execute and long_commands and allow_long_runs:
        readiness = validate_readiness(protocol_path=protocol_path, skip_environment=False)
        if readiness.issue_count:
            issues.extend(f"readiness: {issue}" for issue in readiness.issues)
    command_rows = [_command_row(command, status="planned") for command in selected]
    if issues:
        if execute:
            for command in selected:
                _append_event(
                    log_jsonl,
                    protocol_path=protocol_path,
                    expected_protocol_sha256=initial_protocol_sha256,
                    command=command,
                    event_type="refused",
                    cwd=cwd,
                    allow_long_runs=allow_long_runs,
                    exit_code=None,
                    wall_time_s=None,
                    stdout="",
                    stderr="\n".join(issues),
                )
        return RunnerResult(
            2,
            _summary(
                protocol_path=protocol_path,
                log_jsonl=log_jsonl,
                selected=selected,
                command_rows=[_command_row(command, status=("refused" if execute else "not_run")) for command in selected],
                execute=execute,
                allow_long_runs=allow_long_runs,
                issues=issues,
            ),
        )
    if not execute:
        return RunnerResult(
            0,
            _summary(
                protocol_path=protocol_path,
                log_jsonl=log_jsonl,
                selected=selected,
                command_rows=command_rows,
                execute=execute,
                allow_long_runs=allow_long_runs,
                issues=[],
            ),
        )

    executed_rows: list[dict[str, Any]] = []
    exit_code = 0
    for offset, command in enumerate(selected):
        current_protocol_sha256 = _sha256_file(protocol_path)
        if current_protocol_sha256 != initial_protocol_sha256:
            stderr = (
                "protocol changed during execution: "
                f"initial_sha256={initial_protocol_sha256} current_sha256={current_protocol_sha256}"
            )
            _append_event(
                log_jsonl,
                protocol_path=protocol_path,
                expected_protocol_sha256=initial_protocol_sha256,
                command=command,
                event_type="refused",
                cwd=cwd,
                allow_long_runs=allow_long_runs,
                stderr=stderr,
            )
            executed_rows.append({**_command_row(command, status="refused"), "exit_code": None, "wall_time_s": None})
            executed_rows.extend(_command_row(remaining, status="not_run") for remaining in selected[offset + 1 :])
            exit_code = 2
            break
        _append_event(
            log_jsonl,
            protocol_path=protocol_path,
            expected_protocol_sha256=initial_protocol_sha256,
            command=command,
            event_type="started",
            cwd=cwd,
            allow_long_runs=allow_long_runs,
        )
        execution = _run_command_streamed(
            command,
            cwd=cwd,
            env={**os.environ, **command.env_updates},
            log_jsonl=log_jsonl,
        )
        event_type = "completed" if execution.exit_code == 0 else "failed"
        _append_event(
            log_jsonl,
            protocol_path=protocol_path,
            expected_protocol_sha256=initial_protocol_sha256,
            command=command,
            event_type=event_type,
            cwd=cwd,
            allow_long_runs=allow_long_runs,
            exit_code=execution.exit_code,
            wall_time_s=execution.wall_time_s,
            stdout_bytes=execution.stdout_bytes,
            stderr_bytes=execution.stderr_bytes,
            stdout_tail=execution.stdout_tail,
            stderr_tail=execution.stderr_tail,
            stdout_log_path=execution.stdout_log_path,
            stderr_log_path=execution.stderr_log_path,
        )
        executed_rows.append(
            {
                **_command_row(command, status=event_type),
                "exit_code": execution.exit_code,
                "wall_time_s": execution.wall_time_s,
            }
        )
        if execution.exit_code != 0:
            exit_code = execution.exit_code or 1
            executed_rows.extend(_command_row(remaining, status="not_run") for remaining in selected[offset + 1 :])
            break
    return RunnerResult(
        exit_code,
        _summary(
            protocol_path=protocol_path,
            log_jsonl=log_jsonl,
            selected=selected,
            command_rows=executed_rows,
            execute=execute,
            allow_long_runs=allow_long_runs,
            issues=[],
        ),
    )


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


def _validate_command_specs(commands: list[CommandSpec], *, allow_python_c: bool) -> list[str]:
    issues: list[str] = []
    for command in commands:
        if command.env_updates and command.env_updates != ALLOWED_ENV_UPDATES:
            issues.append(
                f"command {command.index} has unsupported environment assignments: "
                f"{command.env_updates!r}; only {ALLOWED_ENV_UPDATES!r} is allowed"
            )
        control_tokens = [token for token in command.argv if token in SHELL_CONTROL_TOKENS]
        if control_tokens:
            issues.append(f"command {command.index} contains shell control tokens: {control_tokens!r}")
        executable = command.argv[0]
        if not _is_allowed_python_executable(executable):
            issues.append(f"command {command.index} uses unsupported executable: {executable!r}")
            continue
        if len(command.argv) < 2:
            issues.append(f"command {command.index} has no Python target script")
            continue
        target = command.argv[1]
        if target == "-c":
            if not allow_python_c:
                issues.append(f"command {command.index} uses python -c outside a test fixture")
            continue
        if target not in ALLOWED_PYTHON_TARGETS:
            issues.append(f"command {command.index} uses unsupported Python target: {target!r}")
            continue
        allowed_flags = ALLOWED_SCRIPT_FLAGS[target]
        for token in command.argv[2:]:
            if token.startswith("-"):
                flag = token.split("=", 1)[0]
                if flag not in allowed_flags:
                    issues.append(f"command {command.index} uses unsupported flag for {target}: {token!r}")
    return issues


def _is_allowed_python_executable(executable: str) -> bool:
    name = Path(executable).name
    if name in {"python", "python3", Path(sys.executable).name}:
        return True
    if name.startswith("python3."):
        return all(part.isdigit() for part in name.removeprefix("python").split(".") if part)
    return False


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
    return "--dry-run" not in flags


def _slice_commands(commands: list[CommandSpec], *, start_index: int, end_index: int | None) -> list[CommandSpec]:
    if start_index < 0:
        raise ValueError("start_index must be non-negative")
    if end_index is not None and end_index < start_index:
        raise ValueError("end_index must be >= start_index")
    stop = len(commands) - 1 if end_index is None else end_index
    return [command for command in commands if start_index <= command.index <= stop]


def _append_event(
    path: Path,
    *,
    protocol_path: Path,
    expected_protocol_sha256: str | None,
    command: CommandSpec,
    event_type: str,
    cwd: Path,
    allow_long_runs: bool,
    exit_code: int | None = None,
    wall_time_s: float | None = None,
    stdout: str = "",
    stderr: str = "",
    stdout_bytes: int | None = None,
    stderr_bytes: int | None = None,
    stdout_tail: str | None = None,
    stderr_tail: str | None = None,
    stdout_log_path: str = "",
    stderr_log_path: str = "",
) -> None:
    resolved_stdout_bytes = len(stdout.encode("utf-8")) if stdout_bytes is None else stdout_bytes
    resolved_stderr_bytes = len(stderr.encode("utf-8")) if stderr_bytes is None else stderr_bytes
    resolved_stdout_tail = stdout[-OUTPUT_LIMIT:] if stdout_tail is None else stdout_tail
    resolved_stderr_tail = stderr[-OUTPUT_LIMIT:] if stderr_tail is None else stderr_tail
    payload = {
        "schema_version": "phase4_protocol_command_event_v1",
        "event_at_utc": _utc_now(),
        "event_type": event_type,
        "protocol_path": _display(protocol_path),
        "protocol_sha256": _sha256_file(protocol_path),
        "expected_protocol_sha256": expected_protocol_sha256,
        "command_index": command.index,
        "command_kind": command.command_kind,
        "command_sha256": command.command_sha256,
        "raw_command": command.raw,
        "is_long_glpk_solve": command.is_long_glpk_solve,
        "argv": command.argv,
        "env_updates": command.env_updates,
        "cwd": _display(cwd),
        "allow_long_runs": allow_long_runs,
        "exit_code": exit_code,
        "wall_time_s": wall_time_s,
        "stdout_bytes": resolved_stdout_bytes,
        "stderr_bytes": resolved_stderr_bytes,
        "stdout_tail": resolved_stdout_tail,
        "stderr_tail": resolved_stderr_tail,
        "stdout_log_path": stdout_log_path,
        "stderr_log_path": stderr_log_path,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, sort_keys=True) + "\n")


def _run_command_streamed(
    command: CommandSpec,
    *,
    cwd: Path,
    env: dict[str, str],
    log_jsonl: Path,
) -> CommandExecution:
    log_dir = log_jsonl.parent / "phase4_protocol_command_logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    stem = f"command_{command.index:03d}_{command.command_sha256[:12]}"
    stdout_log = log_dir / f"{stem}.stdout.log"
    stderr_log = log_dir / f"{stem}.stderr.log"
    started = perf_counter()
    with stdout_log.open("w", encoding="utf-8") as stdout_handle, stderr_log.open("w", encoding="utf-8") as stderr_handle:
        completed = subprocess.Popen(
            command.argv,
            cwd=cwd,
            env=env,
            stdout=stdout_handle,
            stderr=stderr_handle,
            text=True,
        )
        exit_code = completed.wait()
    wall_time_s = perf_counter() - started
    stdout_bytes, stdout_tail = _file_tail(stdout_log)
    stderr_bytes, stderr_tail = _file_tail(stderr_log)
    return CommandExecution(
        exit_code=exit_code,
        wall_time_s=wall_time_s,
        stdout_bytes=stdout_bytes,
        stderr_bytes=stderr_bytes,
        stdout_tail=stdout_tail,
        stderr_tail=stderr_tail,
        stdout_log_path=_display(stdout_log),
        stderr_log_path=_display(stderr_log),
    )


def _file_tail(path: Path) -> tuple[int, str]:
    data = path.read_bytes()
    return len(data), data[-OUTPUT_LIMIT * 4 :].decode("utf-8", errors="replace")[-OUTPUT_LIMIT:]


def _command_row(command: CommandSpec, *, status: str) -> dict[str, Any]:
    return {
        "index": command.index,
        "command_kind": command.command_kind,
        "command_sha256": command.command_sha256,
        "is_long_glpk_solve": command.is_long_glpk_solve,
        "status": status,
    }


def _summary(
    *,
    protocol_path: Path,
    log_jsonl: Path,
    selected: list[CommandSpec],
    command_rows: list[dict[str, Any]],
    execute: bool,
    allow_long_runs: bool,
    issues: list[str],
) -> dict[str, Any]:
    return {
        "protocol": _display(protocol_path),
        "protocol_sha256": _sha256_file(protocol_path),
        "log_jsonl": _display(log_jsonl),
        "execute": execute,
        "allow_long_runs": allow_long_runs,
        "selected_command_count": len(selected),
        "long_command_count": sum(1 for command in selected if command.is_long_glpk_solve),
        "executed_command_count": sum(1 for row in command_rows if row["status"] in {"completed", "failed"}),
        "refused_command_count": sum(1 for row in command_rows if row["status"] == "refused"),
        "issues": issues,
        "commands": command_rows,
        "anti_claims": [
            "This runner records protocol command execution only.",
            "It does not interpret solver results or mark Phase 4 complete.",
            "Phase 4 completion remains governed by scripts/validate_phase4_completion.py.",
        ],
    }


def _read_protocol(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise ValueError(f"protocol must be a JSON object: {path}")
    return payload


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--log-jsonl", default=str(DEFAULT_LOG))
    parser.add_argument("--cwd", default=str(ROOT))
    parser.add_argument("--start-index", type=int, default=0)
    parser.add_argument("--end-index", type=int)
    parser.add_argument("--execute", action="store_true", help="actually run selected commands; default only plans")
    parser.add_argument("--allow-long-runs", action="store_true", help="allow selected long GLPK solve commands to run")
    parser.add_argument("--skip-static-validation", action="store_true", help="for test fixtures only; skips protocol static validation")
    parser.add_argument("--json", action="store_true")
    return parser.parse_args(argv)


def _utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _sha256_file(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
