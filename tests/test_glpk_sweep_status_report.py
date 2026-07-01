from __future__ import annotations

import contextlib
import csv
import importlib.util
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "report_glpk_sweep_status.py"

spec = importlib.util.spec_from_file_location("report_glpk_sweep_status", SCRIPT)
assert spec is not None
reporter = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = reporter
spec.loader.exec_module(reporter)


class GLPKSweepStatusReportTests(unittest.TestCase):
    def test_reports_in_progress_with_superseded_error_and_missing_row(self) -> None:
        with TemporaryDirectory() as tmp:
            fixture = _write_fixture(
                Path(tmp),
                tasks=("A|paper_literal|glpk_5_0_modern|1|cfg", "B|paper_literal|glpk_5_0_modern|1|cfg", "C|paper_literal|glpk_5_0_modern|1|cfg"),
                rows=[
                    _row("A", "paper_literal", "ERROR"),
                    _row("A", "paper_literal", "TIME_LIMIT"),
                    _row("B", "paper_literal", "ERROR"),
                ],
            )

            summary = reporter.summarize_sweep(
                label="unit",
                plan=fixture["plan"],
                events=fixture["events"],
                runs=fixture["runs"],
            )

        self.assertEqual(summary["operational_status"], "in_progress")
        self.assertEqual(summary["task_count"], 3)
        self.assertEqual(summary["raw_attempt_row_count"], 3)
        self.assertEqual(summary["selected_run_row_count"], 2)
        self.assertEqual(summary["strict_terminal_task_count"], 1)
        self.assertEqual(summary["pending_task_count"], 2)
        self.assertEqual(summary["missing_run_row_task_count"], 1)
        self.assertEqual(summary["error_only_task_count"], 1)
        self.assertEqual(summary["superseded_error_attempt_count"], 1)
        self.assertEqual(summary["selected_status_counts"], {"TIME_LIMIT": 1, "ERROR": 1})
        self.assertEqual(summary["live_process"], {"available": False, "reason": "no_active_lock_pid"})

    def test_conflicting_strict_duplicates_are_visible(self) -> None:
        with TemporaryDirectory() as tmp:
            first = _row("A", "paper_literal", "TIME_LIMIT")
            second = {**_row("A", "paper_literal", "TIME_LIMIT"), "objective": "99"}
            fixture = _write_fixture(
                Path(tmp),
                tasks=("A|paper_literal|glpk_5_0_modern|1|cfg",),
                rows=[first, second],
            )

            summary = reporter.summarize_sweep(
                label="unit",
                plan=fixture["plan"],
                events=fixture["events"],
                runs=fixture["runs"],
            )

        self.assertEqual(summary["operational_status"], "complete")
        self.assertEqual(summary["duplicate_raw_task_count"], 1)
        self.assertEqual(summary["conflicting_duplicate_raw_task_count"], 1)
        self.assertEqual(summary["strict_terminal_task_count"], 1)

    def test_cli_writes_json_payload(self) -> None:
        with TemporaryDirectory() as tmp:
            fixture = _write_fixture(
                Path(tmp),
                tasks=("A|paper_literal|glpk_5_0_modern|1|cfg",),
                rows=[_row("A", "paper_literal", "OPTIMAL")],
            )
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                rc = reporter.main(
                    [
                        "--label",
                        "unit",
                        "--plan",
                        str(fixture["plan"]),
                        "--events",
                        str(fixture["events"]),
                        "--runs",
                        str(fixture["runs"]),
                        "--json",
                    ]
                )

        payload = json.loads(stdout.getvalue())
        self.assertEqual(rc, 0)
        self.assertTrue(payload["all_tracks_operationally_complete"])
        self.assertEqual(payload["tracks"][0]["strict_terminal_status_counts"], {"OPTIMAL": 1})

    def test_proc_stat_parser_handles_command_names_with_spaces(self) -> None:
        parsed = reporter._parse_proc_stat("123 (glpsol worker) R 45 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 98765")

        self.assertEqual(parsed, {"comm": "glpsol worker", "state": "R", "ppid": 45, "start_ticks": 98765})

    def test_ps_process_table_parses_elapsed_and_remaining_time(self) -> None:
        completed = mock.Mock(returncode=0, stdout=" 10 1 30 S python runner\n 11 10 7 R glpsol --tmlim 10000\n")

        with mock.patch.object(reporter.subprocess, "run", return_value=completed):
            table = reporter._ps_process_table(100)

        self.assertEqual(table[10]["ppid"], 1)
        self.assertEqual(table[10]["elapsed_s"], 30)
        self.assertEqual(table[10]["remaining_to_time_limit_s"], 70)
        self.assertEqual(table[11]["ppid"], 10)
        self.assertEqual(table[11]["remaining_to_time_limit_s"], 93)


def _write_fixture(
    root: Path,
    *,
    tasks: tuple[str, ...],
    rows: list[dict[str, str]],
) -> dict[str, Path]:
    run_dir = root / "run"
    run_dir.mkdir()
    plan = run_dir / "run_plan.json"
    events = run_dir / "run_events.jsonl"
    runs = root / "runs.csv"
    plan_payload = {
        "schema_version": "glpk_profile_run_plan_v1",
        "run_label": "unit",
        "solver_track": "glpk_5_0_modern",
        "config_sha256": "cfg",
        "time_limit_s": 10000,
        "parallel_workers": 10,
        "tasks": [
            {
                "task_id": task_id,
                "plan_status": "queued",
                "instance_id": task_id.split("|")[0],
                "semantic_profile": task_id.split("|")[1],
                "root": int(task_id.split("|")[3]),
            }
            for task_id in tasks
        ],
    }
    plan.write_text(json.dumps(plan_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    events.write_text("", encoding="utf-8")
    with runs.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(_row("A", "paper_literal", "OPTIMAL")))
        writer.writeheader()
        writer.writerows(rows)
    return {"plan": plan, "events": events, "runs": runs}


def _row(instance_id: str, profile: str, status: str) -> dict[str, str]:
    return {
        "run_label": "unit",
        "commit_sha": "sha",
        "config_sha256": "cfg",
        "instance_id": instance_id,
        "class": "noneuclidean",
        "semantic_profile": profile,
        "solver_track": "glpk_5_0_modern",
        "solver_version": "GLPK",
        "status": status,
        "objective": "1" if status != "ERROR" else "",
        "best_bound": "1" if status != "ERROR" else "",
        "gap_percent": "0" if status != "ERROR" else "",
        "nodes": "0" if status != "ERROR" else "",
        "wall_time_s": "1",
        "time_limit_s": "10000",
        "return_code": "0" if status != "ERROR" else "1",
        "root": "1",
        "model_path": "models/glpk/paper_literal.mod",
        "data_path": "",
        "log_path": "",
        "instance_path": "",
        "instance_sha256": "",
        "normalized_path": "",
        "normalized_sha256": "",
    }


if __name__ == "__main__":
    unittest.main()
