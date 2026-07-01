from __future__ import annotations

import importlib.util
import contextlib
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_glpk_run_manifest.py"
SWEEP_SCRIPT = ROOT / "scripts" / "run_glpk_profile_sweep.py"
PLAN = ROOT / "experiments" / "runs" / "raw" / "phase4_glpk_profile_resume_manifest_dryrun" / "run_plan.json"
EVENTS = ROOT / "experiments" / "runs" / "raw" / "phase4_glpk_profile_resume_manifest_dryrun" / "run_events.jsonl"
RUNS = ROOT / "experiments" / "runs" / "raw" / "phase4_glpk_profile_resume_manifest_dryrun_runs.csv"

spec = importlib.util.spec_from_file_location("validate_glpk_run_manifest", SCRIPT)
assert spec is not None
validator = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = validator
spec.loader.exec_module(validator)

sweep_spec = importlib.util.spec_from_file_location("run_glpk_profile_sweep_for_validator_test", SWEEP_SCRIPT)
assert sweep_spec is not None
sweep = importlib.util.module_from_spec(sweep_spec)
assert sweep_spec.loader is not None
sys.modules[sweep_spec.name] = sweep
sweep_spec.loader.exec_module(sweep)


class GLPKRunManifestValidatorTests(unittest.TestCase):
    def test_dry_run_manifest_passes_structural_validation(self) -> None:
        result = validator.validate_manifest(
            plan_path=PLAN,
            events_path=EVENTS,
            runs_path=RUNS,
            strict_gate=False,
            expected_solver_track="glpk_5_0_modern",
            expected_time_limit_s="10000",
            expected_task_count=4,
            expected_instance_count=2,
            expected_profiles=("paper_literal", "paper_odd_returns"),
        )

        self.assertEqual(result.issue_count, 0)
        self.assertEqual(result.summary["queued_task_count"], 2)
        self.assertEqual(result.summary["deferred_task_count"], 2)
        self.assertEqual(result.summary["completed_event_count"], 2)

    def test_expected_min_parallel_workers_is_enforced(self) -> None:
        with TemporaryDirectory() as tmp:
            plan_payload = json.loads(PLAN.read_text(encoding="utf-8"))
            plan_payload["parallel_workers"] = 10
            plan = Path(tmp) / "run_plan.json"
            plan.write_text(json.dumps(plan_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validator.validate_manifest(
                plan_path=plan,
                events_path=EVENTS,
                runs_path=RUNS,
                strict_gate=False,
                expected_solver_track="glpk_5_0_modern",
                expected_time_limit_s="10000",
                expected_task_count=4,
                expected_instance_count=2,
                expected_profiles=("paper_literal", "paper_odd_returns"),
                expected_min_parallel_workers=10,
            )

            plan_payload["parallel_workers"] = 4
            plan.write_text(json.dumps(plan_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            low_result = validator.validate_manifest(
                plan_path=plan,
                events_path=EVENTS,
                runs_path=RUNS,
                strict_gate=False,
                expected_solver_track="glpk_5_0_modern",
                expected_time_limit_s="10000",
                expected_task_count=4,
                expected_instance_count=2,
                expected_profiles=("paper_literal", "paper_odd_returns"),
                expected_min_parallel_workers=10,
            )

        self.assertEqual(result.issues, [])
        self.assertTrue(
            any("run plan parallel_workers=4; expected at least 10" in issue for issue in low_result.issues),
            low_result.issues,
        )

    def test_dry_run_manifest_fails_historical_strict_gate(self) -> None:
        result = validator.validate_manifest(
            plan_path=PLAN,
            events_path=EVENTS,
            runs_path=RUNS,
            strict_gate=True,
            expected_solver_track="glpk_4_55_legacy",
            expected_time_limit_s="10000",
            expected_task_count=232,
            expected_instance_count=58,
            expected_profiles=(
                "paper_literal",
                "paper_odd_returns",
                "paper_gamma_reversed",
                "paper_single_car_allowed",
            ),
        )

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("run plan has 4 tasks; expected 232" in issue for issue in result.issues))
        self.assertTrue(any("strict gate requires run_plan dry_run=false" in issue for issue in result.issues))
        self.assertTrue(any("strict gate rejects deferred tasks: 2" in issue for issue in result.issues))

    def test_completed_event_data_hash_is_verified(self) -> None:
        with TemporaryDirectory() as tmp:
            events = Path(tmp) / "events.jsonl"
            event_rows = [json.loads(line) for line in EVENTS.read_text(encoding="utf-8").splitlines()]
            for row in event_rows:
                if row["event_type"] == "completed":
                    row["data_sha256"] = "bad-hash"
                    break
            events.write_text("\n".join(json.dumps(row, sort_keys=True) for row in event_rows) + "\n", encoding="utf-8")

            result = validator.validate_manifest(
                plan_path=PLAN,
                events_path=events,
                runs_path=RUNS,
                strict_gate=False,
                expected_solver_track="glpk_5_0_modern",
                expected_time_limit_s="10000",
                expected_task_count=4,
                expected_instance_count=2,
                expected_profiles=("paper_literal", "paper_odd_returns"),
            )

        self.assertTrue(any("completed event data_sha256 does not match data_path" in issue for issue in result.issues))

    def test_strict_gate_rejects_unknown_status(self) -> None:
        with TemporaryDirectory() as tmp:
            runs = Path(tmp) / "runs.csv"
            with RUNS.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            rows[0]["status"] = "UNKNOWN"
            with runs.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=validator.RAW_RUN_COLUMNS)
                writer.writeheader()
                writer.writerows(rows)

            result = validator.validate_manifest(
                plan_path=PLAN,
                events_path=EVENTS,
                runs_path=runs,
                strict_gate=True,
                expected_solver_track="glpk_5_0_modern",
                expected_time_limit_s="10000",
                expected_task_count=4,
                expected_instance_count=2,
                expected_profiles=("paper_literal", "paper_odd_returns"),
            )

        self.assertTrue(any("raw row status='UNKNOWN' is not a strict terminal status" in issue for issue in result.issues))

    def test_strict_gate_accepts_verified_skipped_existing_task(self) -> None:
        with TemporaryDirectory() as tmp:
            fixture = _build_modern_skipped_fixture(Path(tmp))

            result = validator.validate_manifest(
                plan_path=fixture["plan"],
                events_path=fixture["events"],
                runs_path=fixture["runs"],
                strict_gate=True,
                expected_solver_track="glpk_5_0_modern",
                expected_time_limit_s="10000",
                expected_task_count=1,
                expected_instance_count=1,
                expected_profiles=("paper_literal",),
            )

        self.assertEqual(result.issues, [])
        self.assertEqual(result.issue_count, 0)

    def test_strict_gate_allows_superseded_error_raw_attempt(self) -> None:
        with TemporaryDirectory() as tmp:
            fixture = _build_modern_skipped_fixture(Path(tmp))
            rows = _read_run_rows(fixture["runs"])
            error_row = {**rows[0]}
            error_row.update(
                {
                    "solver_version": "UNKNOWN",
                    "status": "ERROR",
                    "objective": "",
                    "best_bound": "",
                    "gap_percent": "",
                    "nodes": "",
                    "wall_time_s": "0.01",
                    "return_code": "1",
                }
            )
            _write_run_rows(fixture["runs"], [error_row, rows[0]])

            result = validator.validate_manifest(
                plan_path=fixture["plan"],
                events_path=fixture["events"],
                runs_path=fixture["runs"],
                strict_gate=True,
                expected_solver_track="glpk_5_0_modern",
                expected_time_limit_s="10000",
                expected_task_count=1,
                expected_instance_count=1,
                expected_profiles=("paper_literal",),
            )

        self.assertEqual(result.issues, [])
        self.assertEqual(result.summary["run_row_count"], 2)
        self.assertEqual(result.summary["selected_run_row_count"], 1)

    def test_completed_event_prefers_terminal_attempt_over_superseded_error(self) -> None:
        error_event = {
            "status": "ERROR",
            "return_code": "1",
            "objective": "",
            "best_bound": "",
            "gap_percent": "",
            "nodes": "",
            "wall_time_s": "0.01",
            "model_sha256": "m",
            "data_sha256": "d",
            "log_sha256": "error-log",
            "summary_path": "",
            "summary_sha256": "",
            "error_type": "",
            "error_message": "",
        }
        terminal_event = {
            "status": "OPTIMAL",
            "return_code": "0",
            "objective": "1",
            "best_bound": "1",
            "gap_percent": "0",
            "nodes": "0",
            "wall_time_s": "0.1",
            "model_sha256": "m",
            "data_sha256": "d",
            "log_sha256": "terminal-log",
            "summary_path": "",
            "summary_sha256": "",
            "error_type": "",
            "error_message": "",
        }
        issues: list[str] = []

        canonical, superseded_count = validator._canonical_terminal_event(
            "unit-task",
            "completed",
            [error_event, terminal_event],
            issues,
        )

        self.assertEqual(issues, [])
        self.assertEqual(canonical, terminal_event)
        self.assertEqual(superseded_count, 1)

    def test_strict_gate_reparses_modern_log_fields(self) -> None:
        with TemporaryDirectory() as tmp:
            fixture = _build_modern_skipped_fixture(Path(tmp))
            events = _rewrite_modern_fixture_log(
                fixture=fixture,
                events_path=Path(tmp) / "bad_modern_log_events.jsonl",
                log_text="\n".join(
                    [
                        "GLPSOL--GLPK LP/MIP Solver 5.0",
                        "mip = 2 >= 1   0.0% (0; 0)",
                        "INTEGER OPTIMAL SOLUTION FOUND",
                        "objective 2",
                        "",
                    ]
                ),
            )

            result = validator.validate_manifest(
                plan_path=fixture["plan"],
                events_path=events,
                runs_path=fixture["runs"],
                strict_gate=True,
                expected_solver_track="glpk_5_0_modern",
                expected_time_limit_s="10000",
                expected_task_count=1,
                expected_instance_count=1,
                expected_profiles=("paper_literal",),
            )

        self.assertTrue(
            any(
                "skipped_existing log objective='2'; raw row objective='1'" in issue
                for issue in result.issues
            ),
            result.issues,
        )

    def test_strict_modern_gate_requires_glpk_50_solver_version(self) -> None:
        with TemporaryDirectory() as tmp:
            fixture = _build_modern_skipped_fixture(Path(tmp))
            rows = _read_run_rows(fixture["runs"])
            rows[0]["solver_version"] = "GLPSOL: GLPK LP/MIP Solver, v4.55"
            _write_run_rows(fixture["runs"], rows)

            result = validator.validate_manifest(
                plan_path=fixture["plan"],
                events_path=fixture["events"],
                runs_path=fixture["runs"],
                strict_gate=True,
                expected_solver_track="glpk_5_0_modern",
                expected_time_limit_s="10000",
                expected_task_count=1,
                expected_instance_count=1,
                expected_profiles=("paper_literal",),
            )

        self.assertTrue(
            any("strict modern row lacks GLPK 5.0 solver_version" in issue for issue in result.issues),
            result.issues,
        )

    def test_resume_events_from_previous_plan_remain_valid_by_task_set_hash(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            run_label = "unit_resume_task_set"
            work_dir = tmp_path / "raw" / run_label
            runs = tmp_path / "runs.csv"
            manifest = _two_noneuclidean_manifest(tmp_path)
            sweep.run_sweep(
                manifest_path=manifest,
                profiles=("paper_literal",),
                run_label=run_label,
                work_dir=work_dir,
                max_instances=None,
                class_filter=None,
                time_limit_s=10000,
                dry_run=True,
                solver_track="modern",
                config_sha256="resume-config",
                max_jobs=1,
                output_path=runs,
                plan_json_output=work_dir / "run_plan.json",
                events_output=work_dir / "run_events.jsonl",
                incremental_output_path=runs,
            )
            with runs.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 1)
            first_row = rows[0]
            first_row.update(
                {
                    "solver_version": "GLPSOL--GLPK LP/MIP Solver 5.0",
                    "status": "OPTIMAL",
                    "objective": "1",
                    "best_bound": "1",
                    "gap_percent": "0",
                    "nodes": "0",
                    "wall_time_s": "0.1",
                    "return_code": "0",
                }
            )
            Path(first_row["log_path"]).parent.mkdir(parents=True, exist_ok=True)
            Path(first_row["log_path"]).write_text(_modern_log_text(first_row), encoding="utf-8")
            _write_run_rows(runs, [first_row])

            sweep.run_sweep(
                manifest_path=manifest,
                profiles=("paper_literal",),
                run_label=run_label,
                work_dir=work_dir,
                max_instances=None,
                class_filter=None,
                time_limit_s=10000,
                dry_run=True,
                solver_track="modern",
                config_sha256="resume-config",
                skip_existing_rows=[first_row],
                max_jobs=1,
                output_path=runs,
                plan_json_output=work_dir / "run_plan.json",
                events_output=work_dir / "run_events.jsonl",
                incremental_output_path=runs,
                incremental_append=True,
            )

            plan = json.loads((work_dir / "run_plan.json").read_text(encoding="utf-8"))
            event_rows = [json.loads(line) for line in (work_dir / "run_events.jsonl").read_text(encoding="utf-8").splitlines()]
            result = validator.validate_manifest(
                plan_path=work_dir / "run_plan.json",
                events_path=work_dir / "run_events.jsonl",
                runs_path=runs,
                strict_gate=False,
                expected_solver_track="glpk_5_0_modern",
                expected_time_limit_s="10000",
                expected_task_count=2,
                expected_instance_count=2,
                expected_profiles=("paper_literal",),
            )

        self.assertNotEqual(event_rows[0]["plan_sha256"], plan["plan_sha256"])
        self.assertEqual({event["task_set_sha256"] for event in event_rows}, {plan["task_set_sha256"]})
        self.assertEqual(result.issues, [])

    def test_strict_gate_accepts_full_run_assembled_across_resume_sessions(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            run_label = "unit_strict_resume_full"
            work_dir = tmp_path / "raw" / run_label
            runs = tmp_path / "runs.csv"
            manifest = _two_noneuclidean_manifest(tmp_path)
            sweep.run_sweep(
                manifest_path=manifest,
                profiles=("paper_literal",),
                run_label=run_label,
                work_dir=work_dir,
                max_instances=None,
                class_filter=None,
                time_limit_s=10000,
                dry_run=True,
                solver_track="modern",
                config_sha256="strict-resume-config",
                max_jobs=1,
                output_path=runs,
                plan_json_output=work_dir / "run_plan.json",
                events_output=work_dir / "run_events.jsonl",
                incremental_output_path=runs,
            )
            first_row = _as_modern_optimal(_read_run_rows(runs)[0], objective="1")
            _write_run_rows(runs, [first_row])
            _write_modern_log_for_row(first_row)
            sweep.run_sweep(
                manifest_path=manifest,
                profiles=("paper_literal",),
                run_label=run_label,
                work_dir=work_dir,
                max_instances=None,
                class_filter=None,
                time_limit_s=10000,
                dry_run=True,
                solver_track="modern",
                config_sha256="strict-resume-config",
                skip_existing_rows=[first_row],
                max_jobs=None,
                output_path=runs,
                plan_json_output=work_dir / "run_plan.json",
                events_output=work_dir / "run_events.jsonl",
                incremental_output_path=runs,
                incremental_append=True,
            )
            rows = _read_run_rows(runs)
            rows[0] = _as_modern_optimal(rows[0], objective="1")
            rows[1] = _as_modern_optimal(rows[1], objective="2")
            for row in rows:
                _write_modern_log_for_row(row)
            _write_run_rows(runs, rows)
            _inject_resume_duplicate_events(events_path=work_dir / "run_events.jsonl")
            _rewrite_events_from_rows(events_path=work_dir / "run_events.jsonl", rows=rows)
            plan_payload = json.loads((work_dir / "run_plan.json").read_text(encoding="utf-8"))
            self.assertIsNone(plan_payload["max_jobs"])
            plan_payload["dry_run"] = False
            (work_dir / "run_plan.json").write_text(json.dumps(plan_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validator.validate_manifest(
                plan_path=work_dir / "run_plan.json",
                events_path=work_dir / "run_events.jsonl",
                runs_path=runs,
                strict_gate=True,
                expected_solver_track="glpk_5_0_modern",
                expected_time_limit_s="10000",
                expected_task_count=2,
                expected_instance_count=2,
                expected_profiles=("paper_literal",),
            )

        self.assertEqual(result.issues, [])

    def test_legacy_summary_hash_is_verified(self) -> None:
        with TemporaryDirectory() as tmp:
            fixture = _build_legacy_summary_fixture(Path(tmp))
            result = validator.validate_manifest(
                plan_path=fixture["plan"],
                events_path=fixture["events"],
                runs_path=fixture["runs"],
                strict_gate=True,
                expected_solver_track="glpk_4_55_legacy",
                expected_time_limit_s="10000",
                expected_task_count=1,
                expected_instance_count=1,
                expected_profiles=("paper_literal",),
            )
            event_rows = [json.loads(line) for line in fixture["events"].read_text(encoding="utf-8").splitlines()]
            event_rows[0]["summary_sha256"] = "bad-summary-hash"
            bad_events = Path(tmp) / "bad_events.jsonl"
            bad_events.write_text("\n".join(json.dumps(row, sort_keys=True) for row in event_rows) + "\n", encoding="utf-8")
            bad_result = validator.validate_manifest(
                plan_path=fixture["plan"],
                events_path=bad_events,
                runs_path=fixture["runs"],
                strict_gate=True,
                expected_solver_track="glpk_4_55_legacy",
                expected_time_limit_s="10000",
                expected_task_count=1,
                expected_instance_count=1,
                expected_profiles=("paper_literal",),
            )

        self.assertEqual(result.issues, [])
        self.assertTrue(any("summary_sha256 does not match summary_path" in issue for issue in bad_result.issues))

    def test_strict_event_model_hash_is_verified(self) -> None:
        with TemporaryDirectory() as tmp:
            fixture = _build_legacy_summary_fixture(Path(tmp))
            event_rows = [json.loads(line) for line in fixture["events"].read_text(encoding="utf-8").splitlines()]
            event_rows[0]["model_sha256"] = "bad-model-hash"
            bad_events = Path(tmp) / "bad_model_hash_events.jsonl"
            bad_events.write_text("\n".join(json.dumps(row, sort_keys=True) for row in event_rows) + "\n", encoding="utf-8")

            result = validator.validate_manifest(
                plan_path=fixture["plan"],
                events_path=bad_events,
                runs_path=fixture["runs"],
                strict_gate=True,
                expected_solver_track="glpk_4_55_legacy",
                expected_time_limit_s="10000",
                expected_task_count=1,
                expected_instance_count=1,
                expected_profiles=("paper_literal",),
            )

        self.assertTrue(any("event model_sha256 does not match model_path" in issue for issue in result.issues))

    def test_legacy_event_requires_summary_path(self) -> None:
        with TemporaryDirectory() as tmp:
            fixture = _build_legacy_summary_fixture(Path(tmp))
            event_rows = [json.loads(line) for line in fixture["events"].read_text(encoding="utf-8").splitlines()]
            event_rows[0]["summary_path"] = ""
            bad_events = Path(tmp) / "missing_summary_path_events.jsonl"
            bad_events.write_text("\n".join(json.dumps(row, sort_keys=True) for row in event_rows) + "\n", encoding="utf-8")

            result = validator.validate_manifest(
                plan_path=fixture["plan"],
                events_path=bad_events,
                runs_path=fixture["runs"],
                strict_gate=True,
                expected_solver_track="glpk_4_55_legacy",
                expected_time_limit_s="10000",
                expected_task_count=1,
                expected_instance_count=1,
                expected_profiles=("paper_literal",),
            )

        self.assertTrue(any("strict gate requires skipped_existing event summary_path" in issue for issue in result.issues))

    def test_legacy_expected_command_must_match_exact_argv(self) -> None:
        with TemporaryDirectory() as tmp:
            fixture = _build_legacy_summary_fixture(Path(tmp))
            plan_payload = json.loads(fixture["plan"].read_text(encoding="utf-8"))
            plan_payload["tasks"][0]["expected_command_argv"].extend(["--summary", "wrong.json"])
            bad_plan = Path(tmp) / "bad_plan.json"
            bad_plan.write_text(json.dumps(plan_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validator.validate_manifest(
                plan_path=bad_plan,
                events_path=fixture["events"],
                runs_path=fixture["runs"],
                strict_gate=True,
                expected_solver_track="glpk_4_55_legacy",
                expected_time_limit_s="10000",
                expected_task_count=1,
                expected_instance_count=1,
                expected_profiles=("paper_literal",),
            )

        self.assertTrue(any("expected_command_argv does not match legacy GLPK command" in issue for issue in result.issues))

    def test_legacy_log_parse_must_match_raw_row_fields(self) -> None:
        cases = {
            "solver_version": (
                [
                    "GLPSOL: GLPK LP/MIP Solver, v5.0",
                    "mip = 1 >= 1   0.0% (0; 0)",
                    "INTEGER OPTIMAL SOLUTION FOUND",
                    "",
                ],
                "log solver_version='GLPSOL: GLPK LP/MIP Solver, v5.0'; raw row solver_version='GLPSOL: GLPK LP/MIP Solver, v4.55'",
            ),
            "status": (
                [
                    "GLPSOL: GLPK LP/MIP Solver, v4.55",
                    "mip = 1 >= 1   0.0% (0; 0)",
                    "TIME LIMIT EXCEEDED; SEARCH TERMINATED",
                    "",
                ],
                "log status='TIME_LIMIT'; raw row status='OPTIMAL'",
            ),
            "objective": (
                [
                    "GLPSOL: GLPK LP/MIP Solver, v4.55",
                    "mip = 2 >= 1   0.0% (0; 0)",
                    "INTEGER OPTIMAL SOLUTION FOUND",
                    "",
                ],
                "log objective='2'; raw row objective='1'",
            ),
            "best_bound": (
                [
                    "GLPSOL: GLPK LP/MIP Solver, v4.55",
                    "mip = 1 >= 2   0.0% (0; 0)",
                    "INTEGER OPTIMAL SOLUTION FOUND",
                    "",
                ],
                "log best_bound='2'; raw row best_bound='1'",
            ),
            "gap_percent": (
                [
                    "GLPSOL: GLPK LP/MIP Solver, v4.55",
                    "mip = 1 >= 1   5.0% (0; 0)",
                    "INTEGER OPTIMAL SOLUTION FOUND",
                    "",
                ],
                "log gap_percent='5'; raw row gap_percent='0'",
            ),
            "nodes": (
                [
                    "GLPSOL: GLPK LP/MIP Solver, v4.55",
                    "mip = 1 >= 1   0.0% (0; 9)",
                    "INTEGER OPTIMAL SOLUTION FOUND",
                    "",
                ],
                "log nodes='9'; raw row nodes='0'",
            ),
        }
        with TemporaryDirectory() as tmp:
            for field, (log_lines, expected_issue) in cases.items():
                with self.subTest(field=field):
                    fixture = _build_legacy_summary_fixture(Path(tmp) / field)
                    events = _rewrite_legacy_fixture_log(
                        fixture=fixture,
                        events_path=Path(tmp) / f"{field}_events.jsonl",
                        log_text="\n".join(log_lines),
                    )
                    result = validator.validate_manifest(
                        plan_path=fixture["plan"],
                        events_path=events,
                        runs_path=fixture["runs"],
                        strict_gate=True,
                        expected_solver_track="glpk_4_55_legacy",
                        expected_time_limit_s="10000",
                        expected_task_count=1,
                        expected_instance_count=1,
                        expected_profiles=("paper_literal",),
                    )

                    self.assertTrue(any(expected_issue in issue for issue in result.issues), result.issues)

    def test_summary_number_normalizes_json_numeric_values(self) -> None:
        cases = [
            (1, "1"),
            (1.0, "1"),
            ("1e+00", "1"),
            (0, "0"),
            (0.0, "0"),
            (None, ""),
            ("", ""),
        ]

        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(validator._summary_number(value), expected)

    def test_cli_returns_nonzero_for_strict_gate_failure(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()):
            exit_code = validator.main(
                [
                    "--plan",
                    str(PLAN),
                    "--events",
                    str(EVENTS),
                    "--runs",
                    str(RUNS),
                    "--strict-gate",
                    "--expected-solver-track",
                    "glpk_4_55_legacy",
                    "--expected-time-limit-s",
                    "10000",
                    "--expected-task-count",
                    "232",
                    "--expected-instances",
                    "58",
                    "--expected-profiles",
                    "paper_literal,paper_odd_returns,paper_gamma_reversed,paper_single_car_allowed",
                    "--max-printed-issues",
                    "1",
                ]
            )

        self.assertEqual(exit_code, 2)


def _single_noneuclidean_manifest(tmp: Path) -> Path:
    source = ROOT / "data" / "manifests" / "historical_58_instances.csv"
    with source.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames
        assert fieldnames is not None
        selected = next(row for row in reader if row["instance_id"] == "Mauritania10n")
    manifest = tmp / "manifest.csv"
    with manifest.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerow(selected)
    return manifest


def _two_noneuclidean_manifest(tmp: Path) -> Path:
    source = ROOT / "data" / "manifests" / "historical_58_instances.csv"
    with source.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames
        assert fieldnames is not None
        selected = [row for row in reader if row["class"] == "noneuclidean"][:2]
    assert len(selected) == 2
    manifest = tmp / "manifest_two.csv"
    with manifest.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(selected)
    return manifest


def _build_legacy_summary_fixture(tmp_path: Path) -> dict[str, Path]:
    run_label = "unit_legacy_summary"
    work_dir = tmp_path / "work"
    runs = tmp_path / "runs.csv"
    plan = work_dir / "run_plan.json"
    events = work_dir / "run_events.jsonl"
    data_path = work_dir / "data" / "Mauritania10n_paper_literal_root1.dat"
    log_path = work_dir / "logs" / "Mauritania10n_paper_literal_root1.log"
    summary_path = work_dir / "summaries" / "Mauritania10n_paper_literal_root1.json"
    data_path.parent.mkdir(parents=True)
    log_path.parent.mkdir(parents=True)
    data_path.write_text("data artifact\n", encoding="utf-8")
    log_path.write_text("log artifact\n", encoding="utf-8")
    existing = _existing_legacy_optimal_row(
        run_label=run_label,
        config_sha256="legacy-summary-config",
        data_path=data_path,
        log_path=log_path,
    )
    _write_legacy_summary(summary_path=summary_path, row=existing)
    rows = sweep.run_sweep(
        manifest_path=_single_noneuclidean_manifest(tmp_path),
        profiles=("paper_literal",),
        run_label=run_label,
        work_dir=work_dir,
        max_instances=None,
        class_filter=None,
        time_limit_s=10000,
        dry_run=False,
        solver_track="legacy",
        config_sha256="legacy-summary-config",
        skip_existing_rows=[existing],
        output_path=runs,
        plan_json_output=plan,
        events_output=events,
    )
    assert rows == []
    _write_run_rows(runs, [existing])
    return {"plan": plan, "events": events, "runs": runs, "summary": summary_path}


def _build_modern_skipped_fixture(tmp_path: Path) -> dict[str, Path]:
    run_label = "unit_strict_skipped"
    work_dir = tmp_path / "work"
    runs = tmp_path / "runs.csv"
    plan = work_dir / "run_plan.json"
    events = work_dir / "run_events.jsonl"
    data_path = work_dir / "data" / "Mauritania10n_paper_literal_root1.dat"
    log_path = work_dir / "logs" / "Mauritania10n_paper_literal_root1.log"
    data_path.parent.mkdir(parents=True)
    log_path.parent.mkdir(parents=True)
    data_path.write_text("data artifact\n", encoding="utf-8")
    existing = _existing_modern_optimal_row(
        run_label=run_label,
        config_sha256="strict-skip-config",
        data_path=data_path,
        log_path=log_path,
    )
    log_path.write_text(_modern_log_text(existing), encoding="utf-8")

    rows = sweep.run_sweep(
        manifest_path=_single_noneuclidean_manifest(tmp_path),
        profiles=("paper_literal",),
        run_label=run_label,
        work_dir=work_dir,
        max_instances=None,
        class_filter=None,
        time_limit_s=10000,
        dry_run=False,
        solver_track="modern",
        config_sha256="strict-skip-config",
        skip_existing_rows=[existing],
        output_path=runs,
        plan_json_output=plan,
        events_output=events,
    )
    assert rows == []
    _write_run_rows(runs, [existing])
    return {"plan": plan, "events": events, "runs": runs}


def _existing_modern_optimal_row(
    *,
    run_label: str,
    config_sha256: str,
    data_path: Path,
    log_path: Path,
) -> dict[str, str]:
    return {
        "run_label": run_label,
        "commit_sha": "test",
        "config_sha256": config_sha256,
        "instance_id": "Mauritania10n",
        "class": "noneuclidean",
        "semantic_profile": "paper_literal",
        "solver_track": "glpk_5_0_modern",
        "solver_version": "GLPSOL--GLPK LP/MIP Solver 5.0",
        "status": "OPTIMAL",
        "objective": "1",
        "best_bound": "1",
        "gap_percent": "0",
        "nodes": "0",
        "wall_time_s": "0.1",
        "time_limit_s": "10000",
        "return_code": "0",
        "root": "1",
        "model_path": "models/glpk/paper_literal.mod",
        "data_path": sweep._display(data_path),
        "log_path": sweep._display(log_path),
        "instance_path": "data/instances/noneuclidean/Mauritania10n.car",
        "instance_sha256": _sha256(ROOT / "data" / "instances" / "noneuclidean" / "Mauritania10n.car"),
        "normalized_path": "data/normalized/noneuclidean/Mauritania10n.json",
        "normalized_sha256": _sha256(ROOT / "data" / "normalized" / "noneuclidean" / "Mauritania10n.json"),
    }


def _existing_legacy_optimal_row(
    *,
    run_label: str,
    config_sha256: str,
    data_path: Path,
    log_path: Path,
) -> dict[str, str]:
    row = _existing_modern_optimal_row(
        run_label=run_label,
        config_sha256=config_sha256,
        data_path=data_path,
        log_path=log_path,
    )
    row["solver_track"] = "glpk_4_55_legacy"
    row["solver_version"] = "GLPSOL: GLPK LP/MIP Solver, v4.55"
    return row


def _write_legacy_summary(*, summary_path: Path, row: dict[str, str]) -> None:
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    Path(row["log_path"]).write_text(_legacy_log_text(row), encoding="utf-8")
    summary_path.write_text(
        json.dumps(
            {
                "schema_version": "glpk_legacy_summary_v1",
                "semantic_profile": row["semantic_profile"],
                "model_path": row["model_path"],
                "data_path": row["data_path"],
                "model_sha256": _sha256(ROOT / row["model_path"]),
                "data_sha256": _sha256(Path(row["data_path"])),
                "solver_version": row["solver_version"],
                "status": row["status"],
                "objective": float(row["objective"]),
                "best_bound": float(row["best_bound"]),
                "gap_percent": float(row["gap_percent"]),
                "nodes": int(row["nodes"]),
                "wall_time_s": float(row["wall_time_s"]),
                "time_limit_s": int(row["time_limit_s"]),
                "return_code": int(row["return_code"]),
                "log_path": row["log_path"],
                "log_sha256": _sha256(Path(row["log_path"])),
                "image": "cars-glpk:4.55",
                "command_argv": ["docker", "run", "cars-glpk:4.55"],
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )


def _rewrite_legacy_fixture_log(*, fixture: dict[str, Path], events_path: Path, log_text: str) -> Path:
    summary_path = fixture["summary"]
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    log_path = Path(summary["log_path"])
    log_path.write_text(log_text, encoding="utf-8")
    summary["log_sha256"] = _sha256(log_path)
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    summary_hash = _sha256(summary_path)
    event_rows = [json.loads(line) for line in fixture["events"].read_text(encoding="utf-8").splitlines()]
    for row in event_rows:
        row["log_sha256"] = summary["log_sha256"]
        row["summary_sha256"] = summary_hash
    events_path.write_text("\n".join(json.dumps(row, sort_keys=True) for row in event_rows) + "\n", encoding="utf-8")
    return events_path


def _rewrite_modern_fixture_log(*, fixture: dict[str, Path], events_path: Path, log_text: str) -> Path:
    rows = _read_run_rows(fixture["runs"])
    assert len(rows) == 1
    log_path = Path(rows[0]["log_path"])
    log_path.write_text(log_text, encoding="utf-8")
    log_hash = _sha256(log_path)
    event_rows = [json.loads(line) for line in fixture["events"].read_text(encoding="utf-8").splitlines()]
    for row in event_rows:
        row["log_sha256"] = log_hash
    events_path.write_text("\n".join(json.dumps(row, sort_keys=True) for row in event_rows) + "\n", encoding="utf-8")
    return events_path


def _legacy_log_text(row: dict[str, str]) -> str:
    return "\n".join(
        [
            row["solver_version"],
            f"mip = {row['objective']} >= {row['best_bound']}   {float(row['gap_percent']):.1f}% (0; {row['nodes']})",
            "INTEGER OPTIMAL SOLUTION FOUND",
            "",
        ]
    )


def _modern_log_text(row: dict[str, str]) -> str:
    return "\n".join(
        [
            row["solver_version"],
            f"mip = {row['objective']} >= {row['best_bound']}   {float(row['gap_percent']):.1f}% (0; {row['nodes']})",
            "INTEGER OPTIMAL SOLUTION FOUND",
            f"objective {row['objective']}",
            "",
        ]
    )


def _as_modern_optimal(row: dict[str, str], *, objective: str) -> dict[str, str]:
    updated = dict(row)
    updated.update(
        {
            "solver_version": "GLPSOL--GLPK LP/MIP Solver 5.0",
            "status": "OPTIMAL",
            "objective": objective,
            "best_bound": objective,
            "gap_percent": "0",
            "nodes": "0",
            "wall_time_s": "0.1",
            "return_code": "0",
        }
    )
    return updated


def _write_modern_log_for_row(row: dict[str, str]) -> None:
    log_path = Path(row["log_path"])
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(_modern_log_text(row), encoding="utf-8")


def _rewrite_events_from_rows(*, events_path: Path, rows: list[dict[str, str]]) -> None:
    by_task = {validator._run_key_from_row(row): row for row in rows}
    events = [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines()]
    for event in events:
        row = by_task.get(str(event.get("task_id", "")))
        if row is None or event.get("event_type") not in {"completed", "skipped_existing"}:
            continue
        event.update(
            {
                "status": row["status"],
                "return_code": row["return_code"],
                "objective": row["objective"],
                "best_bound": row["best_bound"],
                "gap_percent": row["gap_percent"],
                "nodes": row["nodes"],
                "wall_time_s": row["wall_time_s"],
                "model_sha256": _sha256(ROOT / row["model_path"]),
                "data_sha256": _sha256(Path(row["data_path"])),
                "log_sha256": _sha256(Path(row["log_path"])),
            }
        )
    events_path.write_text("\n".join(json.dumps(event, sort_keys=True) for event in events) + "\n", encoding="utf-8")


def _inject_resume_duplicate_events(*, events_path: Path) -> None:
    events = [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines()]
    skipped_existing = next(event for event in events if event["event_type"] == "skipped_existing")
    second_started = next(
        event
        for event in events
        if event["event_type"] == "started" and event["task_id"] != skipped_existing["task_id"]
    )
    insert_at = events.index(skipped_existing)
    events.insert(insert_at, dict(second_started))
    events.insert(insert_at + 1, dict(skipped_existing))
    events_path.write_text("\n".join(json.dumps(event, sort_keys=True) for event in events) + "\n", encoding="utf-8")


def _read_run_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_run_rows(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=validator.RAW_RUN_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def _sha256(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    unittest.main()
