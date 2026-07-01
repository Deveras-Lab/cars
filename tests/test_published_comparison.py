from __future__ import annotations

import csv
import contextlib
from hashlib import sha256
import io
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "compare_published_results.py"
SWEEP_SCRIPT = ROOT / "scripts" / "run_glpk_profile_sweep.py"

spec = importlib.util.spec_from_file_location("compare_published_results", SCRIPT)
assert spec is not None
compare = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = compare
spec.loader.exec_module(compare)

sweep_spec = importlib.util.spec_from_file_location("run_glpk_profile_sweep_for_published_comparison_test", SWEEP_SCRIPT)
assert sweep_spec is not None
sweep = importlib.util.module_from_spec(sweep_spec)
assert sweep_spec.loader is not None
sys.modules[sweep_spec.name] = sweep
sweep_spec.loader.exec_module(sweep)


class PublishedComparisonTests(unittest.TestCase):
    def test_compare_rows_marks_missing_runs_without_fabricating_results(self) -> None:
        published_rows = _published_rows()[:2]

        rows = compare.compare_rows(published_rows, [], profiles=("paper_literal",))

        self.assertEqual(len(rows), 2)
        self.assertEqual({row["classification"] for row in rows}, {"not_run"})
        self.assertEqual({row["discrepancy_category"] for row in rows}, {"not_run"})
        self.assertTrue(all(row["run_objective"] == "" for row in rows))

    def test_compare_rows_attaches_path_c_labels(self) -> None:
        published_rows = [
            next(row for row in _published_rows() if row["instance_id"] == "Mauritania10e"),
            next(row for row in _published_rows() if row["instance_id"] == "Mauritania10n"),
            next(row for row in _published_rows() if row["instance_id"] == "Libia14n"),
        ]

        rows = compare.compare_rows(published_rows, [], profiles=("paper_odd_returns",))
        by_instance = {row["instance_id"]: row for row in rows}

        self.assertEqual(
            by_instance["Mauritania10e"]["evidence_label"],
            "euclidean_variant_not_reproducible_generator_unavailable",
        )
        self.assertEqual(by_instance["Mauritania10e"]["true_optimum_label"], "")
        self.assertEqual(
            by_instance["Mauritania10n"]["evidence_label"],
            "reproduced_paper_odd_returns",
        )
        self.assertEqual(
            by_instance["Mauritania10n"]["true_optimum_label"],
            "matches_true_optima_unrestricted",
        )
        self.assertEqual(
            by_instance["Mauritania10n"]["true_optimum_label_scope"],
            "instance_exact_dp_anchor",
        )
        self.assertEqual(
            by_instance["Libia14n"]["evidence_label"],
            "reproduced_paper_odd_returns",
        )
        self.assertEqual(by_instance["Libia14n"]["true_optimum_label"], "")

    def test_compare_rows_classifies_matches_timeouts_and_profile_hints(self) -> None:
        published_rows = _published_rows()[:1]
        run_rows = [
            {
                "instance_id": "Mauritania10e",
                "semantic_profile": "paper_literal",
                "status": "OPTIMAL",
                "objective": "622",
                "gap_percent": "0",
                "solver_version": "GLPSOL: GLPK LP/MIP Solver, v4.55",
                "log_path": "logs/match.log",
            },
            {
                "instance_id": "Mauritania10e",
                "semantic_profile": "paper_odd_returns",
                "status": "TIME_LIMIT",
                "objective": "625",
                "gap_percent": "1.0",
                "solver_version": "GLPSOL: GLPK LP/MIP Solver, v5.0",
                "log_path": "logs/timeout.log",
            },
            {
                "instance_id": "Mauritania10e",
                "semantic_profile": "paper_gamma_reversed",
                "status": "OPTIMAL",
                "objective": "700",
                "gap_percent": "0",
                "solver_version": "GLPSOL: GLPK LP/MIP Solver, v5.0",
                "log_path": "logs/gamma.log",
            },
        ]

        rows = compare.compare_rows(
            published_rows,
            run_rows,
            profiles=("paper_literal", "paper_odd_returns", "paper_gamma_reversed"),
        )
        by_profile = {row["semantic_profile"]: row for row in rows}

        self.assertEqual(by_profile["paper_literal"]["classification"], "match")
        self.assertEqual(by_profile["paper_literal"]["discrepancy_category"], "match")
        self.assertEqual(by_profile["paper_odd_returns"]["classification"], "timeout_incumbent_mismatch")
        self.assertEqual(by_profile["paper_odd_returns"]["discrepancy_category"], "timeout")
        self.assertEqual(by_profile["paper_gamma_reversed"]["classification"], "mismatch")
        self.assertEqual(
            by_profile["paper_gamma_reversed"]["discrepancy_category"],
            "gamma_orientation",
        )
        self.assertEqual(
            by_profile["paper_gamma_reversed"]["diagnostic_dimension"],
            "gamma_orientation",
        )
        self.assertEqual(
            by_profile["paper_gamma_reversed"]["objective_delta_run_minus_published"],
            "78",
        )

    def test_paper_literal_mismatch_distinguishes_solver_version_when_supported(self) -> None:
        published_rows = _published_rows()[:1]
        run_rows = [
            {
                "instance_id": "Mauritania10e",
                "semantic_profile": "paper_literal",
                "status": "OPTIMAL",
                "objective": "508",
                "gap_percent": "0",
                "solver_version": "GLPSOL--GLPK LP/MIP Solver 5.0",
                "log_path": "logs/modern.log",
            },
            {
                "instance_id": "Mauritania10e",
                "semantic_profile": "paper_single_car_allowed",
                "status": "OPTIMAL",
                "objective": "508",
                "gap_percent": "0",
                "solver_version": "GLPSOL: GLPK LP/MIP Solver, v4.55",
                "log_path": "logs/single.log",
            },
        ]

        rows = compare.compare_rows(
            published_rows,
            run_rows,
            profiles=("paper_literal", "paper_single_car_allowed"),
        )
        by_profile = {row["semantic_profile"]: row for row in rows}

        self.assertEqual(by_profile["paper_literal"]["classification"], "solver_version")
        self.assertEqual(by_profile["paper_literal"]["discrepancy_category"], "solver_version")
        self.assertEqual(by_profile["paper_single_car_allowed"]["classification"], "mismatch")
        self.assertEqual(by_profile["paper_single_car_allowed"]["discrepancy_category"], "single_car")

    def test_compare_rows_preserves_run_provenance_and_comparability_flags(self) -> None:
        published_rows = _published_rows()[:1]
        run_rows = [
            {
                "run_label": "unit_profile_run",
                "commit_sha": "abc123",
                "config_sha256": "def456",
                "instance_id": "Mauritania10e",
                "semantic_profile": "paper_literal",
                "solver_track": "glpk_5_0_modern",
                "status": "OPTIMAL",
                "objective": "508",
                "best_bound": "508",
                "gap_percent": "0",
                "nodes": "12",
                "wall_time_s": "1.5",
                "time_limit_s": "1",
                "return_code": "0",
                "root": "1",
                "solver_version": "GLPSOL--GLPK LP/MIP Solver 5.0",
                "model_path": "models/glpk/paper_literal.mod",
                "data_path": "experiments/runs/raw/unit/data.dat",
                "log_path": "experiments/runs/raw/unit/log.txt",
                "instance_sha256": "different-instance-hash",
                "normalized_sha256": "different-normalized-hash",
            }
        ]

        rows = compare.compare_rows(published_rows, run_rows, profiles=("paper_literal",))
        row = rows[0]
        flags = set(row["comparability_flags"].split(";"))

        self.assertEqual(row["run_label"], "unit_profile_run")
        self.assertEqual(row["run_commit_sha"], "abc123")
        self.assertEqual(row["run_config_sha256"], "def456")
        self.assertEqual(row["solver_track"], "glpk_5_0_modern")
        self.assertEqual(row["run_time_limit_s"], "1")
        self.assertEqual(row["run_root"], "1")
        self.assertEqual(row["run_model_path"], "models/glpk/paper_literal.mod")
        self.assertEqual(row["selected_run_candidates"], "1")
        self.assertEqual(
            flags,
            {
                "published_status_missing",
                "solver_track_mismatch",
                "solver_version_mismatch",
                "time_limit_mismatch",
                "instance_hash_mismatch",
                "normalized_hash_mismatch",
            },
        )

    def test_compare_rows_reports_duplicate_candidate_count_and_selects_best(self) -> None:
        published_rows = _published_rows()[:1]
        run_rows = [
            {
                "instance_id": "Mauritania10e",
                "semantic_profile": "paper_literal",
                "status": "TIME_LIMIT",
                "objective": "625",
                "gap_percent": "1.0",
                "solver_version": "GLPSOL: GLPK LP/MIP Solver, v4.55",
                "log_path": "logs/timeout.log",
            },
            {
                "instance_id": "Mauritania10e",
                "semantic_profile": "paper_literal",
                "status": "OPTIMAL",
                "objective": "622",
                "gap_percent": "0",
                "solver_version": "GLPSOL: GLPK LP/MIP Solver, v4.55",
                "log_path": "logs/optimal.log",
            },
        ]

        rows = compare.compare_rows(published_rows, run_rows, profiles=("paper_literal",))
        row = rows[0]

        self.assertEqual(row["selected_run_candidates"], "2")
        self.assertIn("multiple_run_candidates", row["comparability_flags"].split(";"))
        self.assertEqual(row["run_status"], "OPTIMAL")
        self.assertEqual(row["run_objective"], "622")
        self.assertEqual(row["classification"], "match")

    def test_strict_gate_passes_for_single_comparable_terminal_run(self) -> None:
        published_rows = _published_rows()[:1]
        published = published_rows[0]
        run_rows = [
            {
                "run_label": "unit_historical",
                "commit_sha": "abc123",
                "config_sha256": "def456",
                "instance_id": "Mauritania10e",
                "semantic_profile": "paper_literal",
                "solver_track": "glpk_4_55_legacy",
                "status": "OPTIMAL",
                "objective": "622",
                "best_bound": "622",
                "gap_percent": "0",
                "nodes": "12",
                "wall_time_s": "7",
                "time_limit_s": "10000",
                "return_code": "0",
                "root": "1",
                "solver_version": "GLPSOL: GLPK LP/MIP Solver, v4.55",
                "model_path": "models/glpk/paper_literal.mod",
                "data_path": "experiments/runs/raw/unit/data.dat",
                "log_path": "experiments/runs/raw/unit/log.txt",
                "instance_sha256": published["instance_source_sha256"],
                "normalized_sha256": published["normalized_sha256"],
            }
        ]

        rows = compare.compare_rows(published_rows, run_rows, profiles=("paper_literal",))
        issues = compare.strict_gate_issues(
            rows,
            expected_solver_track="glpk_4_55_legacy",
            expected_time_limit_s="10000",
            expected_instance_count=1,
            expected_profiles=("paper_literal",),
        )

        self.assertEqual(issues, [])

    def test_modern_glpk_diagnostic_run_can_pass_strict_gate_when_solver_mismatches_are_allowed(self) -> None:
        published_rows = _published_rows()[:1]
        run_rows = [_modern_glpk_50_run_row(published_rows[0])]

        rows = compare.compare_rows(published_rows, run_rows, profiles=("paper_literal",))
        row = rows[0]
        flags = set(row["comparability_flags"].split(";"))
        issues = compare.strict_gate_issues(
            rows,
            expected_solver_track="glpk_5_0_modern",
            expected_time_limit_s="10000",
            expected_instance_count=1,
            expected_profiles=("paper_literal",),
            allowed_flags=(
                "published_status_missing",
                "solver_track_mismatch",
                "solver_version_mismatch",
            ),
        )

        self.assertEqual(row["classification"], "match")
        self.assertEqual(row["run_objective"], row["published_glpk_incumbent"])
        self.assertEqual(
            flags,
            {
                "published_status_missing",
                "solver_track_mismatch",
                "solver_version_mismatch",
            },
        )
        self.assertEqual(issues, [])

    def test_modern_glpk_diagnostic_run_fails_strict_gate_without_solver_mismatch_allowance(self) -> None:
        published_rows = _published_rows()[:1]
        run_rows = [_modern_glpk_50_run_row(published_rows[0])]

        rows = compare.compare_rows(published_rows, run_rows, profiles=("paper_literal",))
        issues = compare.strict_gate_issues(
            rows,
            expected_solver_track="glpk_5_0_modern",
            expected_time_limit_s="10000",
            expected_instance_count=1,
            expected_profiles=("paper_literal",),
            allowed_flags=("published_status_missing",),
        )

        self.assertTrue(
            any(
                "paper_literal has disallowed comparability_flags" in issue
                and "solver_track_mismatch" in issue
                and "solver_version_mismatch" in issue
                for issue in issues
            )
        )

    def test_strict_gate_rejects_not_run_duplicates_and_protocol_mismatch(self) -> None:
        published_rows = _published_rows()[:1]
        run_rows = [
            {
                "instance_id": "Mauritania10e",
                "semantic_profile": "paper_literal",
                "solver_track": "glpk_5_0_modern",
                "status": "TIME_LIMIT",
                "objective": "625",
                "gap_percent": "1.0",
                "time_limit_s": "1",
                "root": "1",
                "solver_version": "GLPSOL: GLPK LP/MIP Solver, v5.0",
                "log_path": "logs/timeout.log",
            },
            {
                "instance_id": "Mauritania10e",
                "semantic_profile": "paper_literal",
                "solver_track": "glpk_5_0_modern",
                "status": "TIME_LIMIT",
                "objective": "626",
                "gap_percent": "1.0",
                "time_limit_s": "1",
                "root": "1",
                "solver_version": "GLPSOL: GLPK LP/MIP Solver, v5.0",
                "log_path": "logs/timeout2.log",
            },
        ]

        rows = compare.compare_rows(
            published_rows,
            run_rows,
            profiles=("paper_literal", "paper_odd_returns"),
        )
        issues = compare.strict_gate_issues(
            rows,
            expected_solver_track="glpk_4_55_legacy",
            expected_time_limit_s="10000",
            expected_instance_count=1,
            expected_profiles=("paper_literal", "paper_odd_returns"),
        )

        self.assertTrue(any("paper_literal has 2 selected run candidates" in issue for issue in issues))
        self.assertTrue(any("paper_literal solver_track='glpk_5_0_modern'" in issue for issue in issues))
        self.assertTrue(any("paper_literal run_time_limit_s='1'" in issue for issue in issues))
        self.assertTrue(any("paper_literal has disallowed comparability_flags" in issue for issue in issues))
        self.assertTrue(any("paper_odd_returns has no selected run" in issue for issue in issues))

    def test_strict_gate_checks_expected_scope(self) -> None:
        published_rows = _published_rows()[:1]
        run_rows = [
            {
                "instance_id": "Mauritania10e",
                "semantic_profile": "paper_literal",
                "solver_track": "glpk_4_55_legacy",
                "status": "OPTIMAL",
                "objective": "622",
                "time_limit_s": "10000",
                "root": "1",
                "solver_version": "GLPSOL: GLPK LP/MIP Solver, v4.55",
                "instance_sha256": published_rows[0]["instance_source_sha256"],
                "normalized_sha256": published_rows[0]["normalized_sha256"],
            }
        ]

        rows = compare.compare_rows(published_rows, run_rows, profiles=("paper_literal", "intended_corrected"))
        issues = compare.strict_gate_issues(
            rows,
            expected_solver_track="glpk_4_55_legacy",
            expected_time_limit_s="10000",
            expected_instance_count=58,
            expected_profiles=("paper_literal", "paper_odd_returns", "paper_gamma_reversed", "paper_single_car_allowed"),
        )

        self.assertTrue(any("comparison has 1 instances; expected 58" in issue for issue in issues))
        self.assertTrue(any("comparison profile set mismatch" in issue for issue in issues))

    def test_cli_writes_line_by_line_profile_grid(self) -> None:
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "comparison.csv"
            exit_code = compare.main(
                [
                    "--published",
                    str(ROOT / "data" / "published" / "sbpo2025_results.csv"),
                    "--profiles",
                    "paper_literal,paper_odd_returns",
                    "--output",
                    str(output),
                ]
            )
            self.assertEqual(exit_code, 0)
            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 116)
        self.assertEqual({row["classification"] for row in rows}, {"not_run"})

    def test_cli_strict_gate_returns_nonzero_for_not_run_ledger(self) -> None:
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "comparison.csv"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                exit_code = compare.main(
                    [
                        "--published",
                        str(ROOT / "data" / "published" / "sbpo2025_results.csv"),
                        "--profiles",
                        "paper_literal",
                        "--strict-gate",
                        "--strict-solver-track",
                        "glpk_4_55_legacy",
                        "--strict-time-limit-s",
                        "10000",
                        "--strict-expected-instances",
                        "58",
                        "--strict-expected-profiles",
                        "paper_literal",
                        "--strict-max-printed-issues",
                        "1",
                        "--output",
                        str(output),
                    ]
                )

        self.assertEqual(exit_code, 2)

    def test_cli_strict_gate_requires_manifest_paths(self) -> None:
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "comparison.csv"
            stderr = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                exit_code = compare.main(
                    [
                        "--published",
                        str(ROOT / "data" / "published" / "sbpo2025_results.csv"),
                        "--profiles",
                        "paper_literal",
                        "--strict-gate",
                        "--strict-solver-track",
                        "glpk_4_55_legacy",
                        "--strict-time-limit-s",
                        "10000",
                        "--strict-expected-instances",
                        "58",
                        "--strict-expected-profiles",
                        "paper_literal",
                        "--strict-max-printed-issues",
                        "5",
                        "--output",
                        str(output),
                    ]
                )

        self.assertEqual(exit_code, 2)
        self.assertIn("strict gate requires --manifest-plan and --manifest-events", stderr.getvalue())

    def test_cli_strict_gate_passes_with_validated_manifest(self) -> None:
        with TemporaryDirectory() as tmp:
            fixture = _build_manifest_backed_comparison_fixture(Path(tmp))

            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                exit_code = compare.main(
                    [
                        "--published",
                        str(fixture["published"]),
                        "--runs",
                        str(fixture["runs"]),
                        "--profiles",
                        "paper_literal",
                        "--output",
                        str(fixture["comparison"]),
                        "--strict-gate",
                        "--manifest-plan",
                        str(fixture["plan"]),
                        "--manifest-events",
                        str(fixture["events"]),
                        "--strict-solver-track",
                        "glpk_4_55_legacy",
                        "--strict-time-limit-s",
                        "10000",
                        "--strict-expected-instances",
                        "1",
                        "--strict-expected-profiles",
                        "paper_literal",
                    ]
                )
            rows = _read_csv(fixture["comparison"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["selected_run_candidates"], "1")
        self.assertEqual(rows[0]["solver_track"], "glpk_4_55_legacy")

    def test_cli_strict_gate_propagates_manifest_runs_path_mismatch(self) -> None:
        with TemporaryDirectory() as tmp:
            fixture = _build_manifest_backed_comparison_fixture(Path(tmp))
            wrong_runs = Path(tmp) / "wrong_runs.csv"
            _write_run_rows(wrong_runs, [fixture["row"]])
            stderr = io.StringIO()

            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                exit_code = compare.main(
                    [
                        "--published",
                        str(fixture["published"]),
                        "--runs",
                        str(wrong_runs),
                        "--profiles",
                        "paper_literal",
                        "--output",
                        str(fixture["comparison"]),
                        "--strict-gate",
                        "--manifest-plan",
                        str(fixture["plan"]),
                        "--manifest-events",
                        str(fixture["events"]),
                        "--strict-solver-track",
                        "glpk_4_55_legacy",
                        "--strict-time-limit-s",
                        "10000",
                        "--strict-expected-instances",
                        "1",
                        "--strict-expected-profiles",
                        "paper_literal",
                    ]
                )

        self.assertEqual(exit_code, 2)
        self.assertIn("manifest: run plan output_path=", stderr.getvalue())
        self.assertNotIn("strict gate passed", stderr.getvalue())

    def test_cli_strict_gate_rejects_duplicate_manifest_raw_rows(self) -> None:
        with TemporaryDirectory() as tmp:
            fixture = _build_manifest_backed_comparison_fixture(Path(tmp))
            _write_run_rows(fixture["runs"], [fixture["row"], fixture["row"]])
            stderr = io.StringIO()

            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                exit_code = compare.main(
                    [
                        "--published",
                        str(fixture["published"]),
                        "--runs",
                        str(fixture["runs"]),
                        "--profiles",
                        "paper_literal",
                        "--output",
                        str(fixture["comparison"]),
                        "--strict-gate",
                        "--manifest-plan",
                        str(fixture["plan"]),
                        "--manifest-events",
                        str(fixture["events"]),
                        "--strict-solver-track",
                        "glpk_4_55_legacy",
                        "--strict-time-limit-s",
                        "10000",
                        "--strict-expected-instances",
                        "1",
                        "--strict-expected-profiles",
                        "paper_literal",
                    ]
                )

        self.assertEqual(exit_code, 2)
        self.assertIn("manifest: duplicate raw run row for task_id", stderr.getvalue())

    def test_cli_strict_gate_uses_manifest_canonical_row_for_superseded_error(self) -> None:
        with TemporaryDirectory() as tmp:
            fixture = _build_manifest_backed_comparison_fixture(Path(tmp))
            error_row = {**fixture["row"]}
            error_row.update(
                {
                    "solver_version": "UNKNOWN",
                    "status": "ERROR",
                    "objective": "",
                    "best_bound": "",
                    "gap_percent": "",
                    "nodes": "",
                    "return_code": "1",
                }
            )
            _write_run_rows(fixture["runs"], [error_row, fixture["row"]])

            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                exit_code = compare.main(
                    [
                        "--published",
                        str(fixture["published"]),
                        "--runs",
                        str(fixture["runs"]),
                        "--profiles",
                        "paper_literal",
                        "--output",
                        str(fixture["comparison"]),
                        "--strict-gate",
                        "--manifest-plan",
                        str(fixture["plan"]),
                        "--manifest-events",
                        str(fixture["events"]),
                        "--strict-solver-track",
                        "glpk_4_55_legacy",
                        "--strict-time-limit-s",
                        "10000",
                        "--strict-expected-instances",
                        "1",
                        "--strict-expected-profiles",
                        "paper_literal",
                    ]
                )
            rows = _read_csv(fixture["comparison"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(rows[0]["selected_run_candidates"], "1")
        self.assertEqual(rows[0]["run_status"], fixture["row"]["status"])
        self.assertEqual(rows[0]["run_objective"], fixture["row"]["objective"])

    def test_cli_strict_gate_requires_manifest_scope_arguments(self) -> None:
        with TemporaryDirectory() as tmp:
            fixture = _build_manifest_backed_comparison_fixture(Path(tmp))
            stderr = io.StringIO()

            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                exit_code = compare.main(
                    [
                        "--published",
                        str(fixture["published"]),
                        "--runs",
                        str(fixture["runs"]),
                        "--profiles",
                        "paper_literal",
                        "--output",
                        str(fixture["comparison"]),
                        "--strict-gate",
                        "--manifest-plan",
                        str(fixture["plan"]),
                        "--manifest-events",
                        str(fixture["events"]),
                        "--strict-solver-track",
                        "glpk_4_55_legacy",
                        "--strict-time-limit-s",
                        "10000",
                        "--strict-expected-instances",
                        "1",
                    ]
                )

        self.assertEqual(exit_code, 2)
        self.assertIn("strict manifest validation requires --strict-expected-profiles", stderr.getvalue())

    def test_cli_strict_gate_failure_writes_json_gate_report(self) -> None:
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "comparison.csv"
            report = Path(tmp) / "gate_report.json"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                exit_code = compare.main(
                    [
                        "--published",
                        str(ROOT / "data" / "published" / "sbpo2025_results.csv"),
                        "--profiles",
                        "paper_literal",
                        "--strict-gate",
                        "--strict-solver-track",
                        "glpk_4_55_legacy",
                        "--strict-time-limit-s",
                        "10000",
                        "--strict-expected-instances",
                        "58",
                        "--strict-expected-profiles",
                        "paper_literal",
                        "--strict-max-printed-issues",
                        "1",
                        "--output",
                        str(output),
                        "--gate-report-json",
                        str(report),
                    ]
                )
            payload = json.loads(report.read_text(encoding="utf-8"))
            output_hash = _sha256(output)

        self.assertEqual(exit_code, 2)
        self.assertEqual(payload["schema_version"], "published_comparison_gate_report_v1")
        self.assertEqual(payload["report_type"], "published_comparison_gate")
        self.assertEqual(payload["status"], "failed")
        self.assertEqual(payload["gate_status"], "failed")
        self.assertEqual(payload["exit_code"], 2)
        self.assertFalse(payload["reproduction_success"])
        self.assertGreater(payload["issue_count"], 0)
        self.assertEqual(payload["printed_issue_count"], 1)
        self.assertGreater(payload["omitted_issue_count"], 0)
        self.assertEqual(payload["gate_issues"], payload["issues"])
        self.assertTrue(any("strict gate requires --manifest-plan" in issue for issue in payload["manifest_issues"]))
        self.assertEqual(payload["input_artifacts"]["published"]["sha256"], _sha256(ROOT / "data" / "published" / "sbpo2025_results.csv"))
        self.assertEqual(payload["comparison_artifact"]["row_count"], 58)
        self.assertEqual(payload["comparison_output_sha256"], output_hash)
        self.assertEqual(payload["row_summaries"]["classification"], {"not_run": 58})

    def test_cli_strict_gate_pass_writes_json_gate_report(self) -> None:
        with TemporaryDirectory() as tmp:
            fixture = _build_manifest_backed_comparison_fixture(Path(tmp))
            report = Path(tmp) / "gate_report.json"

            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                exit_code = compare.main(
                    [
                        "--published",
                        str(fixture["published"]),
                        "--runs",
                        str(fixture["runs"]),
                        "--profiles",
                        "paper_literal",
                        "--output",
                        str(fixture["comparison"]),
                        "--gate-report-json",
                        str(report),
                        "--strict-gate",
                        "--manifest-plan",
                        str(fixture["plan"]),
                        "--manifest-events",
                        str(fixture["events"]),
                        "--strict-solver-track",
                        "glpk_4_55_legacy",
                        "--strict-time-limit-s",
                        "10000",
                        "--strict-expected-instances",
                        "1",
                        "--strict-expected-profiles",
                        "paper_literal",
                    ]
                )
            payload = json.loads(report.read_text(encoding="utf-8"))
            output_hash = _sha256(fixture["comparison"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(payload["status"], "passed")
        self.assertEqual(payload["gate_status"], "passed")
        self.assertFalse(payload["reproduction_success"])
        self.assertEqual(payload["issue_count"], 0)
        self.assertEqual(payload["gate_issues"], [])
        self.assertEqual(payload["comparison_row_count"], 1)
        self.assertEqual(payload["scope_summary"]["expected_task_count"], 1)
        self.assertEqual(payload["strict_expected_profiles"], ["paper_literal"])
        self.assertEqual(payload["strict_policy"]["terminal_statuses"], ["INFEASIBLE", "OPTIMAL", "TIME_LIMIT"])
        self.assertEqual(payload["comparison_artifact"]["columns"], compare.OUTPUT_COLUMNS)
        self.assertEqual(payload["comparison_output_sha256"], output_hash)


def _published_rows() -> list[dict[str, str]]:
    with (ROOT / "data" / "published" / "sbpo2025_results.csv").open(
        newline="",
        encoding="utf-8",
    ) as handle:
        return list(csv.DictReader(handle))


def _modern_glpk_50_run_row(published: dict[str, str]) -> dict[str, str]:
    return {
        "run_label": "unit_modern_diagnostic",
        "commit_sha": "abc123",
        "config_sha256": "def456",
        "instance_id": published["instance_id"],
        "semantic_profile": "paper_literal",
        "solver_track": "glpk_5_0_modern",
        "status": "OPTIMAL",
        "objective": published["reported_glpk_incumbent"],
        "best_bound": published["reported_glpk_incumbent"],
        "gap_percent": "0",
        "nodes": "12",
        "wall_time_s": "7",
        "time_limit_s": "10000",
        "return_code": "0",
        "root": "1",
        "solver_version": "GLPSOL: GLPK LP/MIP Solver, v5.0",
        "model_path": "models/glpk/paper_literal.mod",
        "data_path": "experiments/runs/raw/unit/data.dat",
        "log_path": "experiments/runs/raw/unit/log.txt",
        "instance_sha256": published["instance_source_sha256"],
        "normalized_sha256": published["normalized_sha256"],
    }


def _build_manifest_backed_comparison_fixture(tmp_path: Path) -> dict[str, object]:
    run_label = "unit_compare_manifest"
    work_dir = tmp_path / "work"
    runs = tmp_path / "runs.csv"
    plan = work_dir / "run_plan.json"
    events = work_dir / "run_events.jsonl"
    comparison = tmp_path / "comparison.csv"
    published = _single_published_csv(tmp_path, "Mauritania10n")
    published_row = _read_one_csv_row(published)
    data_path = work_dir / "data" / "Mauritania10n_paper_literal_root1.dat"
    log_path = work_dir / "logs" / "Mauritania10n_paper_literal_root1.log"
    data_path.parent.mkdir(parents=True)
    log_path.parent.mkdir(parents=True)
    data_path.write_text("data artifact\n", encoding="utf-8")
    log_path.write_text("log artifact\n", encoding="utf-8")
    existing = _legacy_existing_row(
        run_label=run_label,
        config_sha256="manifest-compare-config",
        objective=published_row["reported_glpk_incumbent"],
        data_path=data_path,
        log_path=log_path,
    )
    _write_legacy_summary(
        summary_path=work_dir / "summaries" / "Mauritania10n_paper_literal_root1.json",
        row=existing,
    )
    sweep.run_sweep(
        manifest_path=_single_manifest_csv(tmp_path, "Mauritania10n"),
        profiles=("paper_literal",),
        run_label=run_label,
        work_dir=work_dir,
        max_instances=None,
        class_filter=None,
        time_limit_s=10000,
        dry_run=False,
        solver_track="legacy",
        config_sha256="manifest-compare-config",
        skip_existing_rows=[existing],
        output_path=runs,
        plan_json_output=plan,
        events_output=events,
    )
    _write_run_rows(runs, [existing])
    return {
        "published": published,
        "runs": runs,
        "plan": plan,
        "events": events,
        "comparison": comparison,
        "row": existing,
    }


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _read_one_csv_row(path: Path) -> dict[str, str]:
    rows = _read_csv(path)
    assert len(rows) == 1
    return rows[0]


def _single_published_csv(tmp: Path, instance_id: str) -> Path:
    rows = _published_rows()
    selected = next(row for row in rows if row["instance_id"] == instance_id)
    path = tmp / "published.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerow(selected)
    return path


def _single_manifest_csv(tmp: Path, instance_id: str) -> Path:
    source = ROOT / "data" / "manifests" / "historical_58_instances.csv"
    with source.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames
        assert fieldnames is not None
        selected = next(row for row in reader if row["instance_id"] == instance_id)
    path = tmp / "manifest.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerow(selected)
    return path


def _legacy_existing_row(
    *,
    run_label: str,
    config_sha256: str,
    objective: str,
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
        "solver_track": "glpk_4_55_legacy",
        "solver_version": "GLPSOL: GLPK LP/MIP Solver, v4.55",
        "status": "OPTIMAL",
        "objective": objective,
        "best_bound": objective,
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


def _write_run_rows(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=sweep.OUTPUT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def _write_legacy_summary(*, summary_path: Path, row: dict[str, str]) -> None:
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    Path(row["log_path"]).write_text(_legacy_log_text(row), encoding="utf-8")
    summary_path.write_text(
        json_dumps(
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
            }
        ),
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


def json_dumps(payload: dict[str, object]) -> str:
    import json

    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def _sha256(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    unittest.main()
