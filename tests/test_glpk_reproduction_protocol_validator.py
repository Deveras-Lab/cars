from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_glpk_reproduction_protocol.py"
PROTOCOL = ROOT / "experiments" / "protocols" / "reproduction_glpk_historical_v1.json"

spec = importlib.util.spec_from_file_location("validate_glpk_reproduction_protocol", SCRIPT)
assert spec is not None
validator = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = validator
spec.loader.exec_module(validator)


class GLPKReproductionProtocolValidatorTests(unittest.TestCase):
    def test_current_phase4_protocol_passes_static_validation(self) -> None:
        result = validator.validate_protocol(PROTOCOL)

        self.assertEqual(result.issues, [])
        self.assertEqual(result.summary["command_count"], 13)
        self.assertEqual(result.summary["expected_task_count"], 232)

    def test_current_phase4_preflight_artifacts_pass_optional_validation(self) -> None:
        result = validator.validate_protocol(PROTOCOL, check_preflight_artifacts=True)

        self.assertEqual(result.issues, [])
        self.assertTrue(result.summary["checked_preflight_artifacts"])
        self.assertEqual(len(result.summary["preflight_artifact_checks"]), 2)
        for check in result.summary["preflight_artifact_checks"]:
            self.assertEqual(check["status"], "ok")
            self.assertEqual(check["task_count"], 232)
            self.assertEqual(check["queued_task_count"], 0)
            self.assertEqual(check["deferred_task_count"], 232)
            self.assertEqual(check["run_row_count"], 0)

    def test_modern_comparison_requires_explicit_solver_mismatch_allowance(self) -> None:
        with TemporaryDirectory() as tmp:
            protocol = _mutated_protocol(Path(tmp))
            payload = _read_protocol()
            payload["recommended_commands"][9] = payload["recommended_commands"][9].replace(
                " --strict-allowed-flags published_status_missing,solver_track_mismatch,solver_version_mismatch",
                "",
            )
            _write_protocol(protocol, payload)

            result = validator.validate_protocol(protocol)

        self.assertTrue(
            any("modern comparison strict-allowed-flags" in issue for issue in result.issues),
            result.issues,
        )

    def test_historical_comparison_must_not_allow_modern_solver_mismatch_flags(self) -> None:
        with TemporaryDirectory() as tmp:
            protocol = _mutated_protocol(Path(tmp))
            payload = _read_protocol()
            payload["recommended_commands"][8] = payload["recommended_commands"][8].replace(
                " --output experiments/runs/raw/phase4_historical_glpk455_10000_comparison.csv",
                " --strict-allowed-flags published_status_missing,solver_track_mismatch,solver_version_mismatch"
                " --output experiments/runs/raw/phase4_historical_glpk455_10000_comparison.csv",
            )
            _write_protocol(protocol, payload)

            result = validator.validate_protocol(protocol)

        self.assertTrue(
            any("historical comparison must not override --strict-allowed-flags" in issue for issue in result.issues),
            result.issues,
        )

    def test_command_outputs_must_be_listed_as_expected_outputs(self) -> None:
        with TemporaryDirectory() as tmp:
            protocol = _mutated_protocol(Path(tmp))
            payload = _read_protocol()
            payload["expected_outputs_after_execution"].remove(
                "experiments/runs/raw/phase4_modern_glpk50_10000_gate_report.json"
            )
            _write_protocol(protocol, payload)

            result = validator.validate_protocol(protocol)

        self.assertTrue(
            any("expected_outputs_after_execution missing command artifacts" in issue for issue in result.issues),
            result.issues,
        )

    def test_preflight_plan_and_events_must_be_listed_as_expected_outputs(self) -> None:
        with TemporaryDirectory() as tmp:
            protocol = _mutated_protocol(Path(tmp))
            payload = _read_protocol()
            payload["expected_outputs_after_execution"].remove(
                "experiments/runs/raw/phase4_historical_glpk455_10000_preflight/run_plan.json"
            )
            payload["expected_outputs_after_execution"].remove(
                "experiments/runs/raw/phase4_historical_glpk455_10000_preflight/run_events.jsonl"
            )
            _write_protocol(protocol, payload)

            result = validator.validate_protocol(protocol)

        self.assertTrue(
            any("phase4_historical_glpk455_10000_preflight/run_plan.json" in issue for issue in result.issues),
            result.issues,
        )
        self.assertTrue(
            any("phase4_historical_glpk455_10000_preflight/run_events.jsonl" in issue for issue in result.issues),
            result.issues,
        )

    def test_protocol_execution_log_must_be_listed_as_expected_output(self) -> None:
        with TemporaryDirectory() as tmp:
            protocol = _mutated_protocol(Path(tmp))
            payload = _read_protocol()
            payload["expected_outputs_after_execution"].remove(
                "experiments/runs/raw/phase4_protocol_execution_v1.jsonl"
            )
            _write_protocol(protocol, payload)

            result = validator.validate_protocol(protocol)

        self.assertTrue(
            any("phase4_protocol_execution_v1.jsonl" in issue for issue in result.issues),
            result.issues,
        )

    def test_modern_phase_must_require_glpk_50_solver_version_evidence(self) -> None:
        with TemporaryDirectory() as tmp:
            protocol = _mutated_protocol(Path(tmp))
            payload = _read_protocol()
            modern_phase = next(
                phase
                for phase in payload["required_phases"]
                if phase["name"] == "modern_glpk50_diagnostic_run"
            )
            modern_phase["minimum_evidence"] = [
                item
                for item in modern_phase["minimum_evidence"]
                if "solver_version containing GLPK 5.0" not in item
            ]
            _write_protocol(protocol, payload)

            result = validator.validate_protocol(protocol)

        self.assertTrue(
            any("must require GLPK 5.0 solver_version evidence" in issue for issue in result.issues),
            result.issues,
        )

    def test_long_sweeps_must_not_be_dry_runs_or_chunked(self) -> None:
        with TemporaryDirectory() as tmp:
            protocol = _mutated_protocol(Path(tmp))
            payload = _read_protocol()
            payload["recommended_commands"][4] = payload["recommended_commands"][4].replace(
                " --workers 10 --resume --append-output",
                " --max-jobs 1 --dry-run --workers 10 --resume --append-output",
            )
            _write_protocol(protocol, payload)

            result = validator.validate_protocol(protocol)

        self.assertTrue(any("long run must not include --dry-run" in issue for issue in result.issues), result.issues)
        self.assertTrue(any("long run must not include --max-jobs" in issue for issue in result.issues), result.issues)

    def test_long_sweeps_require_at_least_ten_workers(self) -> None:
        with TemporaryDirectory() as tmp:
            protocol = _mutated_protocol(Path(tmp))
            payload = _read_protocol()
            payload["recommended_commands"][4] = payload["recommended_commands"][4].replace(
                " --workers 10 ",
                " --workers 9 ",
            )
            _write_protocol(protocol, payload)

            result = validator.validate_protocol(protocol)

        self.assertTrue(any("--workers='9'; expected integer >= 10" in issue for issue in result.issues), result.issues)

    def test_long_sweeps_allow_more_than_ten_workers(self) -> None:
        with TemporaryDirectory() as tmp:
            protocol = _mutated_protocol(Path(tmp))
            payload = _read_protocol()
            payload["recommended_commands"][4] = payload["recommended_commands"][4].replace(
                " --workers 10 ",
                " --workers 12 ",
            )
            _write_protocol(protocol, payload)

            result = validator.validate_protocol(protocol)

        self.assertFalse(any("--workers" in issue for issue in result.issues), result.issues)

    def test_completion_gate_must_not_skip_readiness_or_environment(self) -> None:
        with TemporaryDirectory() as tmp:
            protocol = _mutated_protocol(Path(tmp))
            payload = _read_protocol()
            payload["recommended_commands"][10] = "python scripts/validate_phase4_completion.py --skip-readiness --skip-environment --json"
            _write_protocol(protocol, payload)

            result = validator.validate_protocol(protocol)

        self.assertTrue(any("completion validation must not include --skip-readiness" in issue for issue in result.issues), result.issues)
        self.assertTrue(any("completion validation must not include --skip-environment" in issue for issue in result.issues), result.issues)

    def test_preflight_artifact_check_rejects_non_zero_preflight_max_jobs(self) -> None:
        plan_path = ROOT / "experiments/runs/raw/phase4_modern_glpk50_10000_preflight/run_plan.json"
        with TemporaryDirectory() as tmp:
            protocol = _mutated_protocol(Path(tmp))
            fake_plan = Path(tmp) / "run_plan.json"
            payload = _read_protocol()
            plan_payload = json.loads(plan_path.read_text(encoding="utf-8"))
            plan_payload["max_jobs"] = 1
            fake_plan.write_text(json.dumps(plan_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            payload["recommended_commands"][3] = payload["recommended_commands"][3].replace(
                "experiments/runs/raw/phase4_modern_glpk50_10000_preflight/run_plan.json",
                str(fake_plan),
            )
            _write_protocol(protocol, payload)

            result = validator.validate_protocol(protocol, check_preflight_artifacts=True)

        self.assertTrue(any("run_plan max_jobs=1; expected 0" in issue for issue in result.issues), result.issues)


def _read_protocol() -> dict[str, object]:
    with PROTOCOL.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    assert isinstance(payload, dict)
    return payload


def _write_protocol(path: Path, payload: dict[str, object]) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _mutated_protocol(tmp: Path) -> Path:
    return tmp / "reproduction_glpk_historical_v1.json"


if __name__ == "__main__":
    unittest.main()
