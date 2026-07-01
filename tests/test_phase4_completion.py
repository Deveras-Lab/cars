from __future__ import annotations

import importlib.util
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_phase4_completion.py"

spec = importlib.util.spec_from_file_location("validate_phase4_completion", SCRIPT)
assert spec is not None
completion = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = completion
spec.loader.exec_module(completion)


class Phase4CompletionTests(unittest.TestCase):
    def test_current_state_passes_reproduction_gate_with_glpk_ledger_incomplete(self) -> None:
        result = completion.validate_completion(skip_readiness=True)

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertEqual(result.issues, [])
        self.assertEqual(result.summary["completion_status"], "phase4_reproduction_complete")
        self.assertEqual(result.summary["phase4_gate_status"], "passed")
        self.assertEqual(result.summary["phase5_gate_status"], "unblocked")
        self.assertEqual(result.summary["glpk_ledger_status"], "incomplete")
        self.assertEqual(result.summary["reproduction_gate"]["status"], "passed")
        ledger_issues = result.summary["glpk_ledger_issues"]
        self.assertTrue(
            any("protocol_execution: long GLPK solve commands lack terminal events: 4,5" in issue for issue in ledger_issues),
            ledger_issues,
        )
        self.assertTrue(
            any(
                issue.startswith("historical_glpk455_10000: ")
                and (
                    "missing runs artifact" in issue
                    or "missing comparison artifact" in issue
                    or "manifest: strict gate" in issue
                )
                for issue in ledger_issues
            ),
            ledger_issues,
        )
        self.assertTrue(
            any(
                issue.startswith("modern_glpk50_10000: ")
                and (
                    "missing runs artifact" in issue
                    or "missing comparison artifact" in issue
                    or "manifest: strict gate" in issue
                )
                for issue in ledger_issues
            ),
            ledger_issues,
        )

    def test_missing_protocol_execution_log_is_nonfatal_ledger_issue_by_default(self) -> None:
        with TemporaryDirectory() as tmp:
            result = completion.validate_completion(
                skip_readiness=True,
                protocol_execution_log=Path(tmp) / "missing_protocol_execution.jsonl",
            )

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertEqual(result.summary["phase4_gate_status"], "passed")
        self.assertTrue(
            any("protocol_execution: protocol execution log is missing" in issue for issue in result.summary["glpk_ledger_issues"]),
            result.summary["glpk_ledger_issues"],
        )
        self.assertEqual(result.summary["protocol_execution"]["execution_log_status"], "missing")

    def test_strict_ledger_can_still_fail_on_protocol_execution_log(self) -> None:
        with TemporaryDirectory() as tmp:
            result = completion.validate_completion(
                skip_readiness=True,
                protocol_execution_log=Path(tmp) / "missing_protocol_execution.jsonl",
                strict_ledger=True,
            )

        self.assertGreater(result.issue_count, 0)
        self.assertEqual(result.summary["phase4_gate_status"], "passed")
        self.assertTrue(
            any("strict_ledger: protocol_execution: protocol execution log is missing" in issue for issue in result.issues),
            result.issues,
        )

    def test_reproduction_gate_requires_literature_true_optima(self) -> None:
        with TemporaryDirectory() as tmp:
            result = completion.validate_completion(
                skip_readiness=True,
                literature_true_optima=Path(tmp) / "missing_true_optima.csv",
            )

        self.assertGreater(result.issue_count, 0)
        self.assertEqual(result.summary["completion_status"], "not_complete")
        self.assertEqual(result.summary["phase4_gate_status"], "not_passed")
        self.assertEqual(result.summary["phase5_gate_status"], "blocked")
        self.assertTrue(
            any("reproduction: literature true optima: missing artifact" in issue for issue in result.issues),
            result.issues,
        )

    def test_gate_report_validator_accepts_strict_passed_report(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "gate_report.json"
            _write_report(path, _valid_report())
            issues: list[str] = []

            summary = completion._validate_gate_report(
                path,
                label="historical_glpk455_10000",
                solver_track="glpk_4_55_legacy",
                allowed_flags=("published_status_missing",),
                issues=issues,
            )

        self.assertEqual(issues, [])
        self.assertEqual(summary["gate_status"], "passed")
        self.assertEqual(summary["issue_count"], 0)

    def test_gate_report_validator_checks_referenced_artifact_hashes(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            runs = _write_text(root / "runs.csv", "runs\n")
            plan = _write_text(root / "run_plan.json", "{}\n")
            events = _write_text(root / "run_events.jsonl", "")
            comparison = _write_text(root / "comparison.csv", "comparison\n")
            report = _valid_report()
            report["input_artifacts"] = {
                "runs": [_artifact_record(runs)],
                "manifest_plan": _artifact_record(plan),
                "manifest_events": _artifact_record(events),
            }
            report["comparison_artifact"] = _artifact_record(comparison)
            report["comparison_output_path"] = completion._display(comparison)
            report["comparison_output_sha256"] = sha256(comparison.read_bytes()).hexdigest()
            path = root / "gate_report.json"
            _write_report(path, report)
            issues: list[str] = []

            completion._validate_gate_report(
                path,
                label="historical_glpk455_10000",
                solver_track="glpk_4_55_legacy",
                allowed_flags=("published_status_missing",),
                issues=issues,
                runs=runs,
                plan=plan,
                events=events,
                comparison=comparison,
            )

        self.assertEqual(issues, [])

    def test_gate_report_validator_rejects_artifact_hash_mismatch(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            runs = _write_text(root / "runs.csv", "runs\n")
            plan = _write_text(root / "run_plan.json", "{}\n")
            events = _write_text(root / "run_events.jsonl", "")
            comparison = _write_text(root / "comparison.csv", "comparison\n")
            report = _valid_report()
            report["input_artifacts"] = {
                "runs": [{**_artifact_record(runs), "sha256": "bad"}],
                "manifest_plan": _artifact_record(plan),
                "manifest_events": _artifact_record(events),
            }
            report["comparison_artifact"] = {**_artifact_record(comparison), "sha256": "bad"}
            report["comparison_output_path"] = completion._display(comparison)
            report["comparison_output_sha256"] = "bad"
            path = root / "gate_report.json"
            _write_report(path, report)
            issues: list[str] = []

            completion._validate_gate_report(
                path,
                label="historical_glpk455_10000",
                solver_track="glpk_4_55_legacy",
                allowed_flags=("published_status_missing",),
                issues=issues,
                runs=runs,
                plan=plan,
                events=events,
                comparison=comparison,
            )

        self.assertTrue(any("runs artifact sha256" in issue for issue in issues), issues)
        self.assertTrue(any("comparison artifact sha256" in issue for issue in issues), issues)
        self.assertTrue(any("comparison_output_sha256 does not match" in issue for issue in issues), issues)

    def test_gate_report_validator_rejects_success_claim_and_issues(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "gate_report.json"
            report = _valid_report()
            report["reproduction_success"] = True
            report["issue_count"] = 1
            report["gate_status"] = "failed"
            _write_report(path, report)
            issues: list[str] = []

            completion._validate_gate_report(
                path,
                label="historical_glpk455_10000",
                solver_track="glpk_4_55_legacy",
                allowed_flags=("published_status_missing",),
                issues=issues,
            )

        self.assertTrue(any("gate report gate_status='failed'; expected 'passed'" in issue for issue in issues), issues)
        self.assertTrue(any("gate report issue_count=1; expected 0" in issue for issue in issues), issues)
        self.assertTrue(any("reproduction_success must remain false" in issue for issue in issues), issues)

    def test_gate_report_validator_rejects_modern_allowed_flags_mismatch(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "gate_report.json"
            report = _valid_report(
                solver_track="glpk_5_0_modern",
                allowed_flags=["published_status_missing"],
            )
            _write_report(path, report)
            issues: list[str] = []

            completion._validate_gate_report(
                path,
                label="modern_glpk50_10000",
                solver_track="glpk_5_0_modern",
                allowed_flags=("published_status_missing", "solver_track_mismatch", "solver_version_mismatch"),
                issues=issues,
            )

        self.assertTrue(any("strict_allowed_flags" in issue for issue in issues), issues)


def _valid_report(
    *,
    solver_track: str = "glpk_4_55_legacy",
    allowed_flags: list[str] | None = None,
) -> dict[str, object]:
    return {
        "schema_version": "published_comparison_gate_report_v1",
        "status": "passed",
        "gate_status": "passed",
        "strict_gate": True,
        "exit_code": 0,
        "issue_count": 0,
        "manifest_issue_count": 0,
        "comparison_issue_count": 0,
        "strict_solver_track": solver_track,
        "strict_time_limit_s": "10000",
        "strict_expected_instances": 58,
        "strict_expected_profiles": [
            "paper_literal",
            "paper_odd_returns",
            "paper_gamma_reversed",
            "paper_single_car_allowed",
        ],
        "strict_allowed_flags": allowed_flags if allowed_flags is not None else ["published_status_missing"],
        "reproduction_success": False,
        "comparison_row_count": 232,
        "scope_summary": {
            "observed_row_count": 232,
            "observed_instance_count": 58,
        },
    }


def _write_report(path: Path, payload: dict[str, object]) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _write_text(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def _artifact_record(path: Path) -> dict[str, object]:
    return {
        "path": completion._display(path),
        "exists": True,
        "bytes": path.stat().st_size,
        "sha256": sha256(path.read_bytes()).hexdigest(),
    }


if __name__ == "__main__":
    unittest.main()
