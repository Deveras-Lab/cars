from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import threading
import time
from types import SimpleNamespace
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_glpk_profile_sweep.py"

spec = importlib.util.spec_from_file_location("run_glpk_profile_sweep", SCRIPT)
assert spec is not None
sweep = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = sweep
spec.loader.exec_module(sweep)


class GLPKProfileSweepTests(unittest.TestCase):
    def test_dry_run_builds_profile_rows_and_dat_files(self) -> None:
        with TemporaryDirectory() as tmp:
            rows = sweep.run_sweep(
                manifest_path=ROOT / "data" / "manifests" / "historical_58_instances.csv",
                profiles=("paper_literal", "intended_corrected"),
                run_label="unit_glpk_sweep",
                work_dir=Path(tmp) / "work",
                max_instances=1,
                class_filter="euclidean",
                time_limit_s=1,
                dry_run=True,
                solver_track="modern",
                config_sha256="abc123",
            )

        self.assertEqual(len(rows), 6)
        self.assertEqual({row["status"] for row in rows}, {"DRY_RUN"})
        self.assertEqual({row["semantic_profile"] for row in rows}, {"paper_literal", "intended_corrected"})
        corrected_roots = sorted(
            int(row["root"]) for row in rows if row["semantic_profile"] == "intended_corrected"
        )
        self.assertEqual(corrected_roots, [1, 3, 5, 7, 9])
        self.assertTrue(all(row["config_sha256"] == "abc123" for row in rows))
        self.assertEqual({row["time_limit_s"] for row in rows}, {"1"})

    def test_cli_dry_run_writes_csv(self) -> None:
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "runs.csv"
            exit_code = sweep.main(
                [
                    "--profiles",
                    "paper_literal",
                    "--max-instances",
                    "1",
                    "--class-filter",
                    "noneuclidean",
                    "--dry-run",
                    "--solver-track",
                    "legacy",
                    "--run-label",
                    "unit_cli_sweep",
                    "--work-dir",
                    str(Path(tmp) / "raw"),
                    "--output",
                    str(output),
                ]
            )
            self.assertEqual(exit_code, 0)
            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["instance_id"], "Mauritania10n")
        self.assertEqual(rows[0]["semantic_profile"], "paper_literal")
        self.assertEqual(rows[0]["solver_track"], "glpk_4_55_legacy")
        self.assertEqual(rows[0]["status"], "DRY_RUN")
        self.assertEqual(rows[0]["time_limit_s"], "")

    def test_resume_skips_existing_terminal_rows_and_writes_plan(self) -> None:
        with TemporaryDirectory() as tmp:
            plan_output = Path(tmp) / "plan.csv"
            existing = [
                {
                    "instance_id": "Mauritania10e",
                    "semantic_profile": "paper_literal",
                    "solver_track": "glpk_5_0_modern",
                    "root": "1",
                    "config_sha256": "abc123",
                    "status": "OPTIMAL",
                }
            ]
            rows = sweep.run_sweep(
                manifest_path=ROOT / "data" / "manifests" / "historical_58_instances.csv",
                profiles=("paper_literal",),
                run_label="unit_resume",
                work_dir=Path(tmp) / "work",
                max_instances=2,
                class_filter="euclidean",
                time_limit_s=1,
                dry_run=True,
                solver_track="modern",
                config_sha256="abc123",
                skip_existing_rows=existing,
                max_jobs=None,
                plan_output=plan_output,
            )
            with plan_output.open(newline="", encoding="utf-8") as handle:
                plan_rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 1)
        self.assertNotEqual(rows[0]["instance_id"], "Mauritania10e")
        self.assertEqual([row["plan_status"] for row in plan_rows], ["skipped_existing", "queued"])
        self.assertEqual(plan_rows[0]["skip_reason"], "matching terminal row already exists")

    def test_resume_does_not_skip_unknown_existing_rows(self) -> None:
        with TemporaryDirectory() as tmp:
            plan_output = Path(tmp) / "plan.csv"
            existing = [
                {
                    "instance_id": "Mauritania10e",
                    "semantic_profile": "paper_literal",
                    "solver_track": "glpk_5_0_modern",
                    "root": "1",
                    "config_sha256": "abc123",
                    "status": "UNKNOWN",
                }
            ]
            rows = sweep.run_sweep(
                manifest_path=ROOT / "data" / "manifests" / "historical_58_instances.csv",
                profiles=("paper_literal",),
                run_label="unit_resume_unknown",
                work_dir=Path(tmp) / "work",
                max_instances=1,
                class_filter="euclidean",
                time_limit_s=1,
                dry_run=True,
                solver_track="modern",
                config_sha256="abc123",
                skip_existing_rows=existing,
                max_jobs=None,
                plan_output=plan_output,
            )
            with plan_output.open(newline="", encoding="utf-8") as handle:
                plan_rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "DRY_RUN")
        self.assertEqual([row["plan_status"] for row in plan_rows], ["queued"])

    def test_skipped_existing_events_include_existing_row_hashes(self) -> None:
        with TemporaryDirectory() as tmp:
            run_label = "unit_skip_hashes"
            work_dir = Path(tmp) / "work"
            events_output = work_dir / "run_events.jsonl"
            data_path = work_dir / "data" / "Mauritania10n_paper_literal_root1.dat"
            log_path = work_dir / "logs" / "Mauritania10n_paper_literal_root1.log"
            data_path.parent.mkdir(parents=True)
            log_path.parent.mkdir(parents=True)
            data_path.write_text("data artifact\n", encoding="utf-8")
            log_path.write_text("log artifact\n", encoding="utf-8")
            existing = _existing_row(
                run_label=run_label,
                config_sha256="abc123",
                data_path=data_path,
                log_path=log_path,
            )

            rows = sweep.run_sweep(
                manifest_path=_single_noneuclidean_manifest(Path(tmp)),
                profiles=("paper_literal",),
                run_label=run_label,
                work_dir=work_dir,
                max_instances=None,
                class_filter=None,
                time_limit_s=10000,
                dry_run=False,
                solver_track="modern",
                config_sha256="abc123",
                skip_existing_rows=[existing],
                output_path=Path(tmp) / "runs.csv",
                events_output=events_output,
            )
            events = [json.loads(line) for line in events_output.read_text(encoding="utf-8").splitlines()]

        self.assertEqual(rows, [])
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event_type"], "skipped_existing")
        self.assertEqual(events[0]["status"], "OPTIMAL")
        self.assertEqual(events[0]["model_sha256"], _sha256(ROOT / existing["model_path"]))
        self.assertTrue(events[0]["data_sha256"])
        self.assertTrue(events[0]["log_sha256"])

    def test_legacy_skipped_existing_event_includes_summary_hash(self) -> None:
        with TemporaryDirectory() as tmp:
            run_label = "unit_legacy_skip_summary"
            work_dir = Path(tmp) / "work"
            events_output = work_dir / "run_events.jsonl"
            data_path = work_dir / "data" / "Mauritania10n_paper_literal_root1.dat"
            log_path = work_dir / "logs" / "Mauritania10n_paper_literal_root1.log"
            summary_path = work_dir / "summaries" / "Mauritania10n_paper_literal_root1.json"
            data_path.parent.mkdir(parents=True)
            log_path.parent.mkdir(parents=True)
            data_path.write_text("data artifact\n", encoding="utf-8")
            log_path.write_text("log artifact\n", encoding="utf-8")
            existing = _existing_row(
                run_label=run_label,
                config_sha256="abc123",
                data_path=data_path,
                log_path=log_path,
            )
            existing["solver_track"] = "glpk_4_55_legacy"
            existing["solver_version"] = "GLPSOL: GLPK LP/MIP Solver, v4.55"
            _write_legacy_summary(summary_path=summary_path, row=existing)

            rows = sweep.run_sweep(
                manifest_path=_single_noneuclidean_manifest(Path(tmp)),
                profiles=("paper_literal",),
                run_label=run_label,
                work_dir=work_dir,
                max_instances=None,
                class_filter=None,
                time_limit_s=10000,
                dry_run=False,
                solver_track="legacy",
                config_sha256="abc123",
                skip_existing_rows=[existing],
                output_path=Path(tmp) / "runs.csv",
                events_output=events_output,
            )
            events = [json.loads(line) for line in events_output.read_text(encoding="utf-8").splitlines()]
            expected_summary_hash = _sha256(summary_path)

        self.assertEqual(rows, [])
        self.assertEqual(events[0]["event_type"], "skipped_existing")
        self.assertEqual(events[0]["model_sha256"], _sha256(ROOT / existing["model_path"]))
        self.assertEqual(events[0]["summary_path"], sweep._display(summary_path))
        self.assertEqual(events[0]["summary_sha256"], expected_summary_hash)

    def test_legacy_runner_does_not_reuse_stale_summary_after_failure(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            dat_path = tmp_path / "data.dat"
            log_path = tmp_path / "run.log"
            summary_path = tmp_path / "summary.json"
            dat_path.write_text("data;\n", encoding="utf-8")
            summary_path.write_text('{"status": "OPTIMAL"}\n', encoding="utf-8")
            original_run = sweep.subprocess.run

            def fake_run(*args, **kwargs):
                return SimpleNamespace(stdout="", stderr="legacy failure\n", returncode=9)

            sweep.subprocess.run = fake_run
            try:
                result = sweep._run_legacy_glpk(
                    model_path=ROOT / "models" / "glpk" / "paper_literal.mod",
                    dat_path=dat_path,
                    log_path=log_path,
                    summary_path=summary_path,
                    semantic_profile="paper_literal",
                    time_limit_s=10000,
                )
            finally:
                sweep.subprocess.run = original_run
            summary_exists_after_run = summary_path.exists()

        self.assertEqual(result["status"], "ERROR")
        self.assertEqual(result["return_code"], 9)
        self.assertFalse(summary_exists_after_run)

    def test_max_jobs_defers_remaining_cells_in_plan(self) -> None:
        with TemporaryDirectory() as tmp:
            plan_output = Path(tmp) / "plan.csv"
            rows = sweep.run_sweep(
                manifest_path=ROOT / "data" / "manifests" / "historical_58_instances.csv",
                profiles=("paper_literal", "intended_corrected"),
                run_label="unit_max_jobs",
                work_dir=Path(tmp) / "work",
                max_instances=1,
                class_filter="euclidean",
                time_limit_s=1,
                dry_run=True,
                solver_track="modern",
                config_sha256="abc123",
                skip_existing_rows=[],
                max_jobs=2,
                plan_output=plan_output,
            )
            with plan_output.open(newline="", encoding="utf-8") as handle:
                plan_rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 2)
        self.assertEqual(
            [row["plan_status"] for row in plan_rows],
            ["queued", "queued", "deferred_max_jobs", "deferred_max_jobs", "deferred_max_jobs", "deferred_max_jobs"],
        )
        self.assertTrue(all(row["time_limit_s"] == "1" for row in plan_rows))

    def test_config_sha_treats_max_jobs_as_scheduling_only(self) -> None:
        manifest = ROOT / "data" / "manifests" / "historical_58_instances.csv"

        def args(**overrides):
            values = {
                "class_filter": None,
                "dry_run": False,
                "manifest": manifest,
                "max_instances": None,
                "max_jobs": None,
                "solver_track": "legacy",
                "time_limit_s": 10000,
                "workers": 1,
            }
            values.update(overrides)
            return SimpleNamespace(**values)

        canonical = sweep._config_sha(
            args(max_jobs=None),
            profiles=("paper_literal", "paper_odd_returns"),
            run_label="phase4_historical_glpk455_10000",
        )
        chunked = sweep._config_sha(
            args(max_jobs=25),
            profiles=("paper_literal", "paper_odd_returns"),
            run_label="phase4_historical_glpk455_10000",
        )
        parallel = sweep._config_sha(
            args(workers=10),
            profiles=("paper_literal", "paper_odd_returns"),
            run_label="phase4_historical_glpk455_10000",
        )
        changed_solver = sweep._config_sha(
            args(max_jobs=25, solver_track="modern"),
            profiles=("paper_literal", "paper_odd_returns"),
            run_label="phase4_historical_glpk455_10000",
        )
        changed_limit = sweep._config_sha(
            args(max_jobs=25, time_limit_s=100),
            profiles=("paper_literal", "paper_odd_returns"),
            run_label="phase4_historical_glpk455_10000",
        )

        self.assertEqual(canonical, chunked)
        self.assertEqual(canonical, parallel)
        self.assertNotEqual(canonical, changed_solver)
        self.assertNotEqual(canonical, changed_limit)

    def test_config_sha_includes_manifest_contents(self) -> None:
        with TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "manifest.csv"
            manifest.write_text("instance_id,class\nA,euclidean\n", encoding="utf-8")
            args = SimpleNamespace(
                class_filter=None,
                dry_run=False,
                manifest=manifest,
                max_instances=None,
                max_jobs=None,
                solver_track="modern",
                time_limit_s=10000,
            )
            before = sweep._config_sha(args, profiles=("paper_literal",), run_label="unit_manifest_hash")

            manifest.write_text("instance_id,class\nB,noneuclidean\n", encoding="utf-8")
            after = sweep._config_sha(args, profiles=("paper_literal",), run_label="unit_manifest_hash")

        self.assertNotEqual(before, after)

    def test_zero_max_jobs_writes_empty_event_log_for_preflight(self) -> None:
        with TemporaryDirectory() as tmp:
            work_dir = Path(tmp) / "work"
            output = Path(tmp) / "runs.csv"
            events_output = work_dir / "run_events.jsonl"
            rows = sweep.run_sweep(
                manifest_path=ROOT / "data" / "manifests" / "historical_58_instances.csv",
                profiles=("paper_literal",),
                run_label="unit_zero_job_preflight",
                work_dir=work_dir,
                max_instances=2,
                class_filter="noneuclidean",
                time_limit_s=10000,
                dry_run=True,
                solver_track="legacy",
                config_sha256="abc123",
                skip_existing_rows=[],
                max_jobs=0,
                output_path=output,
                plan_json_output=work_dir / "run_plan.json",
                events_output=events_output,
                incremental_output_path=output,
                incremental_append=True,
            )
            plan = json.loads((work_dir / "run_plan.json").read_text(encoding="utf-8"))
            with output.open(newline="", encoding="utf-8") as handle:
                output_rows = list(csv.DictReader(handle))
            event_log_exists = events_output.exists()
            event_log_text = events_output.read_text(encoding="utf-8")

        self.assertEqual(rows, [])
        self.assertEqual(output_rows, [])
        self.assertTrue(event_log_exists)
        self.assertEqual(event_log_text, "")
        self.assertEqual([task["plan_status"] for task in plan["tasks"]], ["deferred_max_jobs", "deferred_max_jobs"])
        self.assertTrue(plan["task_set_sha256"])

    def test_cli_refuses_to_overwrite_existing_raw_output_by_default(self) -> None:
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "runs.csv"
            output.write_text("already here\n", encoding="utf-8")

            with self.assertRaisesRegex(FileExistsError, "use --append-output or --overwrite-output"):
                sweep.main(
                    [
                        "--profiles",
                        "paper_literal",
                        "--max-instances",
                        "1",
                        "--class-filter",
                        "noneuclidean",
                        "--dry-run",
                        "--run-label",
                        "unit_no_overwrite",
                        "--work-dir",
                        str(Path(tmp) / "raw"),
                        "--output",
                        str(output),
                    ]
                )

    def test_cli_refuses_existing_run_directory_without_resume(self) -> None:
        with TemporaryDirectory() as tmp:
            existing_run_dir = Path(tmp) / "raw" / "unit_existing_dir"
            existing_run_dir.mkdir(parents=True)

            with self.assertRaisesRegex(FileExistsError, "run work directory already exists"):
                sweep.main(
                    [
                        "--profiles",
                        "paper_literal",
                        "--max-instances",
                        "1",
                        "--class-filter",
                        "noneuclidean",
                        "--dry-run",
                        "--run-label",
                        "unit_existing_dir",
                        "--work-dir",
                        str(Path(tmp) / "raw"),
                    ]
                )

        self.assertFalse((existing_run_dir / "data").exists())

    def test_cli_writes_run_plan_json_and_append_only_events(self) -> None:
        with TemporaryDirectory() as tmp:
            raw_dir = Path(tmp) / "raw"
            output = Path(tmp) / "runs.csv"
            exit_code = sweep.main(
                [
                    "--profiles",
                    "paper_literal",
                    "--max-instances",
                    "1",
                    "--class-filter",
                    "noneuclidean",
                    "--time-limit-s",
                    "10000",
                    "--dry-run",
                    "--run-label",
                    "unit_plan_events",
                    "--work-dir",
                    str(raw_dir),
                    "--output",
                    str(output),
                ]
            )
            self.assertEqual(exit_code, 0)
            plan = json.loads((raw_dir / "unit_plan_events" / "run_plan.json").read_text(encoding="utf-8"))
            events = [
                json.loads(line)
                for line in (raw_dir / "unit_plan_events" / "run_events.jsonl").read_text(encoding="utf-8").splitlines()
            ]

        self.assertEqual(plan["schema_version"], "glpk_profile_run_plan_v1")
        self.assertEqual(plan["task_count"], 1)
        self.assertEqual(plan["time_limit_s"], 10000)
        self.assertTrue(plan["task_set_sha256"])
        self.assertEqual(plan["tasks"][0]["plan_status"], "queued")
        self.assertEqual(
            plan["tasks"][0]["model_sha256"],
            _sha256(ROOT / plan["tasks"][0]["model_path"]),
        )
        self.assertEqual(plan["tasks"][0]["expected_command_argv"][-2:], ["--tmlim", "10000"])
        self.assertEqual([event["event_type"] for event in events], ["started", "completed"])
        self.assertEqual(events[-1]["status"], "DRY_RUN")
        self.assertEqual(events[-1]["task_set_sha256"], plan["task_set_sha256"])
        self.assertEqual(events[-1]["model_sha256"], _sha256(ROOT / plan["tasks"][0]["model_path"]))
        self.assertTrue(events[-1]["data_sha256"])

    def test_cli_append_output_skips_existing_terminal_rows(self) -> None:
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "runs.csv"
            first_exit = sweep.main(
                [
                    "--profiles",
                    "paper_literal",
                    "--max-instances",
                    "1",
                    "--class-filter",
                    "noneuclidean",
                    "--dry-run",
                    "--run-label",
                    "unit_append",
                    "--work-dir",
                    str(Path(tmp) / "raw"),
                    "--output",
                    str(output),
                ]
            )
            self.assertEqual(first_exit, 0)
            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            rows[0]["status"] = "OPTIMAL"
            rows[0]["objective"] = "1"
            with output.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=sweep.OUTPUT_COLUMNS)
                writer.writeheader()
                writer.writerows(rows)

            second_exit = sweep.main(
                [
                    "--profiles",
                    "paper_literal",
                    "--max-instances",
                    "1",
                    "--class-filter",
                    "noneuclidean",
                    "--dry-run",
                    "--run-label",
                    "unit_append",
                    "--work-dir",
                    str(Path(tmp) / "raw"),
                    "--output",
                    str(output),
                    "--append-output",
                ]
            )
            self.assertEqual(second_exit, 0)
            with output.open(newline="", encoding="utf-8") as handle:
                appended_rows = list(csv.DictReader(handle))

        self.assertEqual(len(appended_rows), 1)
        self.assertEqual(appended_rows[0]["status"], "OPTIMAL")

    def test_cli_append_output_reads_resume_csv_under_run_lock(self) -> None:
        with TemporaryDirectory() as tmp:
            raw_dir = Path(tmp) / "raw"
            output = Path(tmp) / "runs.csv"
            run_label = "unit_append_lock"
            first_exit = sweep.main(
                [
                    "--profiles",
                    "paper_literal",
                    "--max-instances",
                    "1",
                    "--class-filter",
                    "noneuclidean",
                    "--dry-run",
                    "--run-label",
                    run_label,
                    "--work-dir",
                    str(raw_dir),
                    "--output",
                    str(output),
                ]
            )
            self.assertEqual(first_exit, 0)
            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            rows[0]["status"] = "OPTIMAL"
            with output.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=sweep.OUTPUT_COLUMNS)
                writer.writeheader()
                writer.writerows(rows)

            original_read_csv = sweep._read_csv
            observed_output_read_under_lock = False

            def spy_read_csv(path):
                nonlocal observed_output_read_under_lock
                if Path(path) == output:
                    observed_output_read_under_lock = (raw_dir / run_label / ".glpk_profile_sweep.lock").exists()
                return original_read_csv(path)

            sweep._read_csv = spy_read_csv
            try:
                second_exit = sweep.main(
                    [
                        "--profiles",
                        "paper_literal",
                        "--max-instances",
                        "1",
                        "--class-filter",
                        "noneuclidean",
                        "--dry-run",
                        "--run-label",
                        run_label,
                        "--work-dir",
                        str(raw_dir),
                        "--output",
                        str(output),
                        "--append-output",
                    ]
                )
            finally:
                sweep._read_csv = original_read_csv

        self.assertEqual(second_exit, 0)
        self.assertTrue(observed_output_read_under_lock)

    def test_cli_append_output_rejects_mismatched_existing_config(self) -> None:
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "runs.csv"
            first_exit = sweep.main(
                [
                    "--profiles",
                    "paper_literal",
                    "--max-instances",
                    "1",
                    "--class-filter",
                    "noneuclidean",
                    "--dry-run",
                    "--run-label",
                    "unit_config_mismatch",
                    "--work-dir",
                    str(Path(tmp) / "raw"),
                    "--output",
                    str(output),
                ]
            )
            self.assertEqual(first_exit, 0)
            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            rows[0]["config_sha256"] = "different-config"
            rows[0]["status"] = "OPTIMAL"
            with output.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=sweep.OUTPUT_COLUMNS)
                writer.writeheader()
                writer.writerows(rows)

            with self.assertRaisesRegex(ValueError, "different config_sha256"):
                sweep.main(
                    [
                        "--profiles",
                        "paper_literal",
                        "--max-instances",
                        "1",
                        "--class-filter",
                        "noneuclidean",
                        "--dry-run",
                        "--run-label",
                        "unit_config_mismatch",
                        "--work-dir",
                        str(Path(tmp) / "raw"),
                        "--output",
                        str(output),
                        "--append-output",
                    ]
                )

    def test_incremental_output_preserves_completed_row_after_crash(self) -> None:
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "runs.csv"
            events_output = Path(tmp) / "events.jsonl"
            original_run_one = sweep._run_one
            calls = 0

            def flaky_run_one(**kwargs):
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise RuntimeError("simulated crash")
                return original_run_one(**kwargs)

            sweep._run_one = flaky_run_one
            try:
                with self.assertRaisesRegex(RuntimeError, "simulated crash"):
                    sweep.run_sweep(
                        manifest_path=ROOT / "data" / "manifests" / "historical_58_instances.csv",
                        profiles=("paper_literal",),
                        run_label="unit_incremental_crash",
                        work_dir=Path(tmp) / "work",
                        max_instances=2,
                        class_filter="noneuclidean",
                        time_limit_s=1,
                        dry_run=True,
                        solver_track="modern",
                        config_sha256="abc123",
                        incremental_output_path=output,
                        events_output=events_output,
                    )
            finally:
                sweep._run_one = original_run_one

            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            events = [json.loads(line) for line in events_output.read_text(encoding="utf-8").splitlines()]

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "DRY_RUN")
        self.assertEqual([event["event_type"] for event in events], ["started", "completed", "started", "failed"])

    def test_parallel_workers_run_jobs_concurrently_with_single_writer_events(self) -> None:
        with TemporaryDirectory() as tmp:
            work_dir = Path(tmp) / "work"
            output = Path(tmp) / "runs.csv"
            events_output = work_dir / "run_events.jsonl"
            original_run_one = sweep._run_one
            active = 0
            max_active = 0
            lock = threading.Lock()

            def delayed_run_one(**kwargs):
                nonlocal active, max_active
                with lock:
                    active += 1
                    max_active = max(max_active, active)
                try:
                    time.sleep(0.05)
                    return original_run_one(**kwargs)
                finally:
                    with lock:
                        active -= 1

            sweep._run_one = delayed_run_one
            try:
                rows = sweep.run_sweep(
                    manifest_path=ROOT / "data" / "manifests" / "historical_58_instances.csv",
                    profiles=("paper_literal",),
                    run_label="unit_parallel_workers",
                    work_dir=work_dir,
                    max_instances=4,
                    class_filter="noneuclidean",
                    time_limit_s=1,
                    dry_run=True,
                    solver_track="modern",
                    config_sha256="abc123",
                    max_jobs=4,
                    plan_json_output=work_dir / "run_plan.json",
                    events_output=events_output,
                    incremental_output_path=output,
                    incremental_append=True,
                    parallel_workers=4,
                )
            finally:
                sweep._run_one = original_run_one

            with output.open(newline="", encoding="utf-8") as handle:
                output_rows = list(csv.DictReader(handle))
            events = [json.loads(line) for line in events_output.read_text(encoding="utf-8").splitlines()]
            plan = json.loads((work_dir / "run_plan.json").read_text(encoding="utf-8"))

        self.assertEqual(len(rows), 4)
        self.assertEqual(len(output_rows), 4)
        self.assertGreaterEqual(max_active, 2)
        self.assertEqual(plan["parallel_workers"], 4)
        self.assertEqual(sum(event["event_type"] == "started" for event in events), 4)
        self.assertEqual(sum(event["event_type"] == "completed" for event in events), 4)
        self.assertEqual(len({_event_task_id(event) for event in events if event["event_type"] == "completed"}), 4)

    def test_parallel_failure_does_not_submit_replacement_jobs(self) -> None:
        with TemporaryDirectory() as tmp:
            work_dir = Path(tmp) / "work"
            events_output = work_dir / "run_events.jsonl"
            original_run_one = sweep._run_one
            starts = 0
            barrier = threading.Barrier(2)
            lock = threading.Lock()

            def synchronized_flaky_run_one(**kwargs):
                nonlocal starts
                with lock:
                    starts += 1
                    current_start = starts
                barrier.wait(timeout=5)
                if current_start == 1:
                    raise RuntimeError("simulated parallel failure")
                return original_run_one(**kwargs)

            sweep._run_one = synchronized_flaky_run_one
            try:
                with self.assertRaisesRegex(RuntimeError, "simulated parallel failure"):
                    sweep.run_sweep(
                        manifest_path=ROOT / "data" / "manifests" / "historical_58_instances.csv",
                        profiles=("paper_literal",),
                        run_label="unit_parallel_failure",
                        work_dir=work_dir,
                        max_instances=4,
                        class_filter="noneuclidean",
                        time_limit_s=1,
                        dry_run=True,
                        solver_track="modern",
                        config_sha256="abc123",
                        max_jobs=4,
                        events_output=events_output,
                        parallel_workers=2,
                    )
            finally:
                sweep._run_one = original_run_one
            events = [json.loads(line) for line in events_output.read_text(encoding="utf-8").splitlines()]

        self.assertEqual(starts, 2)
        self.assertEqual(sum(event["event_type"] == "started" for event in events), 2)

    def test_duplicate_planned_run_keys_are_rejected_before_artifact_writes(self) -> None:
        with TemporaryDirectory() as tmp:
            work_dir = Path(tmp) / "work"

            with self.assertRaisesRegex(ValueError, "duplicate planned run_key"):
                sweep.run_sweep(
                    manifest_path=ROOT / "data" / "manifests" / "historical_58_instances.csv",
                    profiles=("paper_literal", "paper_literal"),
                    run_label="unit_duplicate_plan_keys",
                    work_dir=work_dir,
                    max_instances=1,
                    class_filter="noneuclidean",
                    time_limit_s=1,
                    dry_run=True,
                    solver_track="modern",
                    config_sha256="abc123",
                )
            self.assertFalse((work_dir / "data").exists())

    def test_run_lock_rejects_concurrent_coordinator_for_same_work_dir(self) -> None:
        with TemporaryDirectory() as tmp:
            work_dir = Path(tmp) / "work"
            work_dir.mkdir()
            (work_dir / ".glpk_profile_sweep.lock").write_text('{"pid": 1}\n', encoding="utf-8")

            with self.assertRaisesRegex(RuntimeError, "run lock already exists"):
                sweep.run_sweep(
                    manifest_path=ROOT / "data" / "manifests" / "historical_58_instances.csv",
                    profiles=("paper_literal",),
                    run_label="unit_locked_run",
                    work_dir=work_dir,
                    max_instances=1,
                    class_filter="noneuclidean",
                    time_limit_s=1,
                    dry_run=True,
                    solver_track="modern",
                    config_sha256="abc123",
                )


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


def _existing_row(*, run_label: str, config_sha256: str, data_path: Path, log_path: Path) -> dict[str, str]:
    return {
        "run_label": run_label,
        "commit_sha": "test",
        "config_sha256": config_sha256,
        "instance_id": "Mauritania10n",
        "class": "noneuclidean",
        "semantic_profile": "paper_literal",
        "solver_track": "glpk_5_0_modern",
        "solver_version": "GLPK 5.0",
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


def _legacy_log_text(row: dict[str, str]) -> str:
    return "\n".join(
        [
            row["solver_version"],
            f"mip = {row['objective']} >= {row['best_bound']}   {float(row['gap_percent']):.1f}% (0; {row['nodes']})",
            "INTEGER OPTIMAL SOLUTION FOUND",
            "",
        ]
    )


def _sha256(path: Path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


def _event_task_id(event: dict[str, object]) -> str:
    task_id = event.get("task_id")
    assert isinstance(task_id, str)
    return task_id


if __name__ == "__main__":
    unittest.main()
