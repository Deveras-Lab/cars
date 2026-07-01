from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import shlex
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_phase4_protocol.py"

spec = importlib.util.spec_from_file_location("run_phase4_protocol", SCRIPT)
assert spec is not None
runner = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = runner
spec.loader.exec_module(runner)


class Phase4ProtocolRunnerTests(unittest.TestCase):
    def test_current_protocol_plans_without_execution(self) -> None:
        with TemporaryDirectory() as tmp:
            log = Path(tmp) / "events.jsonl"

            result = runner.run_protocol(log_jsonl=log)

        self.assertEqual(result.exit_code, 0)
        self.assertFalse(log.exists())
        self.assertEqual(result.summary["selected_command_count"], 13)
        self.assertEqual(result.summary["executed_command_count"], 0)
        self.assertEqual(result.summary["long_command_count"], 2)

    def test_executes_short_fixture_command_and_logs_events(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / "out.txt"
            protocol = root / "protocol.json"
            log = root / "events.jsonl"
            command = (
                "PYTHONPATH=src python -c "
                + shlex.quote(
                    "import os; from pathlib import Path; "
                    f"Path({str(output)!r}).write_text(os.environ['PYTHONPATH'], encoding='utf-8')"
                )
            )
            _write_protocol(protocol, [command])

            result = runner.run_protocol(
                protocol_path=protocol,
                log_jsonl=log,
                execute=True,
                skip_static_validation=True,
            )

            events = _read_jsonl(log)

            self.assertEqual(result.exit_code, 0, result.summary)
            self.assertEqual(output.read_text(encoding="utf-8"), "src")
            self.assertEqual([event["event_type"] for event in events], ["started", "completed"])
            self.assertEqual(events[-1]["exit_code"], 0)
            self.assertEqual(events[-1]["raw_command"], command)
            self.assertEqual(events[-1]["cwd"], ".")
            self.assertFalse(events[-1]["allow_long_runs"])
            self.assertTrue((ROOT / events[-1]["stdout_log_path"]).exists())
            self.assertTrue((ROOT / events[-1]["stderr_log_path"]).exists())

    def test_streams_command_output_to_sidecar_logs(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            protocol = root / "protocol.json"
            log = root / "events.jsonl"
            command = "python -c " + shlex.quote(
                "import sys; print('hello stdout'); print('hello stderr', file=sys.stderr)"
            )
            _write_protocol(protocol, [command])

            result = runner.run_protocol(
                protocol_path=protocol,
                log_jsonl=log,
                execute=True,
                skip_static_validation=True,
            )

            events = _read_jsonl(log)
            completed = events[-1]
            stdout_log = ROOT / completed["stdout_log_path"]
            stderr_log = ROOT / completed["stderr_log_path"]
            stdout_text = stdout_log.read_text(encoding="utf-8")
            stderr_text = stderr_log.read_text(encoding="utf-8")

        self.assertEqual(result.exit_code, 0, result.summary)
        self.assertEqual(completed["event_type"], "completed")
        self.assertGreater(completed["stdout_bytes"], 0)
        self.assertGreater(completed["stderr_bytes"], 0)
        self.assertIn("hello stdout", completed["stdout_tail"])
        self.assertIn("hello stderr", completed["stderr_tail"])
        self.assertIn("hello stdout", stdout_text)
        self.assertIn("hello stderr", stderr_text)

    def test_refuses_long_glpk_command_without_explicit_allowance(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            protocol = root / "protocol.json"
            log = root / "events.jsonl"
            marker = root / "marker.txt"
            long_command = (
                "python scripts/run_glpk_profile_sweep.py --profiles paper_literal "
                "--time-limit-s 10000 --solver-track legacy --run-label should_not_run "
                f"--output {marker} --resume --append-output"
            )
            _write_protocol(protocol, [long_command])

            result = runner.run_protocol(
                protocol_path=protocol,
                log_jsonl=log,
                execute=True,
                skip_static_validation=True,
            )

            events = _read_jsonl(log)

            self.assertEqual(result.exit_code, 2)
            self.assertFalse(marker.exists())
            self.assertEqual(result.summary["refused_command_count"], 1)
            self.assertTrue(result.summary["commands"][0]["is_long_glpk_solve"])
            self.assertEqual(events[0]["event_type"], "refused")
            self.assertFalse(events[0]["allow_long_runs"])

    def test_rejects_unsupported_environment_assignment(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            protocol = root / "protocol.json"
            log = root / "events.jsonl"
            marker = root / "marker.txt"
            command = "PYTHONPATH=/tmp python -c " + shlex.quote(
                f"from pathlib import Path; Path({str(marker)!r}).write_text('ran', encoding='utf-8')"
            )
            _write_protocol(protocol, [command])

            result = runner.run_protocol(
                protocol_path=protocol,
                log_jsonl=log,
                execute=True,
                skip_static_validation=True,
            )

            events = _read_jsonl(log)

            self.assertEqual(result.exit_code, 2)
            self.assertFalse(marker.exists())
            self.assertEqual(result.summary["refused_command_count"], 1)
            self.assertIn("unsupported environment assignments", result.summary["issues"][0])
            self.assertEqual(events[0]["event_type"], "refused")

    def test_rejects_non_python_program(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            protocol = root / "protocol.json"
            log = root / "events.jsonl"
            _write_protocol(protocol, ["echo hello"])

            result = runner.run_protocol(
                protocol_path=protocol,
                log_jsonl=log,
                execute=True,
                skip_static_validation=True,
            )

            events = _read_jsonl(log)

            self.assertEqual(result.exit_code, 2)
            self.assertEqual(result.summary["refused_command_count"], 1)
            self.assertIn("unsupported executable", result.summary["issues"][0])
            self.assertEqual(events[0]["event_type"], "refused")


def _write_protocol(path: Path, commands: list[str]) -> None:
    path.write_text(json.dumps({"recommended_commands": commands}, indent=2) + "\n", encoding="utf-8")


def _read_jsonl(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


if __name__ == "__main__":
    unittest.main()
