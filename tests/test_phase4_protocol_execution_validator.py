from __future__ import annotations

from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import shlex
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_phase4_protocol_execution.py"

spec = importlib.util.spec_from_file_location("validate_phase4_protocol_execution", SCRIPT)
assert spec is not None
validator = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = validator
spec.loader.exec_module(validator)


class Phase4ProtocolExecutionValidatorTests(unittest.TestCase):
    def test_missing_log_is_informational_by_default(self) -> None:
        with TemporaryDirectory() as tmp:
            protocol, _command = _write_fixture_protocol(Path(tmp))
            result = validator.validate_execution_log(
                protocol_path=protocol,
                log_path=Path(tmp) / "missing.jsonl",
            )

        self.assertEqual(result.issue_count, 0)
        self.assertEqual(result.summary["execution_log_status"], "missing")

    def test_missing_log_can_be_required(self) -> None:
        with TemporaryDirectory() as tmp:
            protocol, _command = _write_fixture_protocol(Path(tmp))
            result = validator.validate_execution_log(
                protocol_path=protocol,
                log_path=Path(tmp) / "missing.jsonl",
                require_log=True,
            )

        self.assertEqual(result.issue_count, 1)
        self.assertIn("protocol execution log is missing", result.issues[0])

    def test_valid_started_completed_fixture_passes(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            protocol, command = _write_fixture_protocol(root)
            log = root / "events.jsonl"
            _write_jsonl(log, [_event(protocol, command, "started"), _event(protocol, command, "completed", exit_code=0, wall_time_s=0.01)])

            result = validator.validate_execution_log(protocol_path=protocol, log_path=log, require_log=True)

        self.assertEqual(result.issues, [])
        self.assertEqual(result.summary["event_count"], 2)
        self.assertEqual(result.summary["completed_event_count"], 1)
        self.assertEqual(result.summary["executed_command_count"], 1)

    def test_mismatched_raw_command_is_rejected(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            protocol, command = _write_fixture_protocol(root)
            log = root / "events.jsonl"
            event = _event(protocol, command, "started")
            event["raw_command"] = "python scripts/other.py"
            _write_jsonl(log, [event])

            result = validator.validate_execution_log(protocol_path=protocol, log_path=log)

        self.assertTrue(any("raw_command" in issue for issue in result.issues), result.issues)

    def test_unmatched_started_event_is_rejected(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            protocol, command = _write_fixture_protocol(root)
            log = root / "events.jsonl"
            _write_jsonl(log, [_event(protocol, command, "started")])

            result = validator.validate_execution_log(protocol_path=protocol, log_path=log)

        self.assertTrue(any("unmatched started" in issue for issue in result.issues), result.issues)

    def test_long_started_event_requires_allowance(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            protocol = root / "protocol.json"
            command = "python scripts/run_glpk_profile_sweep.py --profiles paper_literal --time-limit-s 10000 --solver-track legacy --run-label long --output runs.csv --resume --append-output"
            protocol.write_text(json.dumps({"recommended_commands": [command]}, indent=2) + "\n", encoding="utf-8")
            log = root / "events.jsonl"
            _write_jsonl(log, [_event(protocol, command, "started", allow_long_runs=False)])

            result = validator.validate_execution_log(protocol_path=protocol, log_path=log)

        self.assertTrue(any("started without allow_long_runs=true" in issue for issue in result.issues), result.issues)

    def test_superseded_long_started_event_is_allowed_after_terminal_event(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            protocol = root / "protocol.json"
            command = "python scripts/run_glpk_profile_sweep.py --profiles paper_literal --time-limit-s 10000 --solver-track legacy --run-label long --output runs.csv --resume --append-output"
            protocol.write_text(json.dumps({"recommended_commands": [command]}, indent=2) + "\n", encoding="utf-8")
            log = root / "events.jsonl"
            _write_jsonl(
                log,
                [
                    _event(protocol, command, "started", allow_long_runs=True),
                    _event(protocol, command, "started", allow_long_runs=True),
                    _event(protocol, command, "completed", exit_code=0, wall_time_s=0.01, allow_long_runs=True),
                ],
            )

            result = validator.validate_execution_log(
                protocol_path=protocol,
                log_path=log,
                require_long_terminal=True,
            )

        self.assertEqual(result.issues, [])

    def test_require_long_terminal_rejects_missing_long_terminal_events(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            protocol = root / "protocol.json"
            command = "python scripts/run_glpk_profile_sweep.py --profiles paper_literal --time-limit-s 10000 --solver-track legacy --run-label long --output runs.csv --resume --append-output"
            protocol.write_text(json.dumps({"recommended_commands": [command]}, indent=2) + "\n", encoding="utf-8")
            log = root / "events.jsonl"
            _write_jsonl(log, [])

            result = validator.validate_execution_log(protocol_path=protocol, log_path=log, require_long_terminal=True)

        self.assertTrue(any("lack terminal events" in issue for issue in result.issues), result.issues)

    def test_can_allow_completion_command_in_progress(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            protocol = root / "protocol.json"
            command = "python scripts/validate_phase4_completion.py --json"
            protocol.write_text(json.dumps({"recommended_commands": [command]}, indent=2) + "\n", encoding="utf-8")
            log = root / "events.jsonl"
            _write_jsonl(log, [_event(protocol, command, "started")])

            result = validator.validate_execution_log(
                protocol_path=protocol,
                log_path=log,
                allow_in_progress_command_kinds=("phase4_completion",),
            )

        self.assertEqual(result.issues, [])


def _write_fixture_protocol(root: Path) -> tuple[Path, str]:
    protocol = root / "protocol.json"
    command = "PYTHONPATH=src python -c " + shlex.quote("print('ok')")
    protocol.write_text(json.dumps({"recommended_commands": [command]}, indent=2) + "\n", encoding="utf-8")
    return protocol, command


def _event(
    protocol: Path,
    command: str,
    event_type: str,
    *,
    exit_code: int | None = None,
    wall_time_s: float | None = None,
    allow_long_runs: bool = False,
) -> dict[str, object]:
    argv = shlex.split(command)
    env_updates = {}
    if argv and argv[0].startswith("PYTHONPATH="):
        env_update = argv.pop(0)
        key, value = env_update.split("=", 1)
        env_updates[key] = value
    protocol_sha = sha256(protocol.read_bytes()).hexdigest()
    return {
        "schema_version": "phase4_protocol_command_event_v1",
        "event_at_utc": "2026-06-24T00:00:00Z",
        "event_type": event_type,
        "protocol_path": str(protocol),
        "protocol_sha256": protocol_sha,
        "expected_protocol_sha256": protocol_sha,
        "command_index": 0,
        "command_kind": _command_kind(argv),
        "command_sha256": sha256(command.encode("utf-8")).hexdigest(),
        "raw_command": command,
        "is_long_glpk_solve": _is_long_glpk_solve(argv),
        "argv": argv,
        "env_updates": env_updates,
        "cwd": ".",
        "allow_long_runs": allow_long_runs,
        "exit_code": exit_code,
        "wall_time_s": wall_time_s,
        "stdout_bytes": 0,
        "stderr_bytes": 0,
        "stdout_tail": "",
        "stderr_tail": "",
    }


def _write_jsonl(path: Path, events: list[dict[str, object]]) -> None:
    path.write_text("".join(json.dumps(event, sort_keys=True) + "\n" for event in events), encoding="utf-8")


def _command_kind(argv: list[str]) -> str:
    joined = " ".join(argv)
    if "scripts/run_glpk_profile_sweep.py" in joined:
        return "glpk_profile_sweep"
    if "scripts/validate_phase4_completion.py" in joined:
        return "phase4_completion"
    return "other"


def _is_long_glpk_solve(argv: list[str]) -> bool:
    if "scripts/run_glpk_profile_sweep.py" not in argv:
        return False
    flags = set(argv)
    return "--dry-run" not in flags and "--max-jobs" not in flags


if __name__ == "__main__":
    unittest.main()
