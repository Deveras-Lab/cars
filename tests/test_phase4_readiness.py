from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_phase4_readiness.py"

spec = importlib.util.spec_from_file_location("validate_phase4_readiness", SCRIPT)
assert spec is not None
readiness = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = readiness
spec.loader.exec_module(readiness)


class Phase4ReadinessTests(unittest.TestCase):
    def test_current_phase4_preflight_state_is_ready_without_environment_probe(self) -> None:
        result = readiness.validate_readiness(skip_environment=True)

        self.assertEqual(result.issues, [])
        self.assertEqual(result.summary["readiness_status"], "ready_for_full_glpk_runs")
        self.assertEqual(result.summary["phase4_gate_status"], "not_passed")
        self.assertEqual(result.summary["historical_manifest_rows"], 58)
        self.assertEqual(result.summary["published_rows"], 58)
        self.assertTrue(result.summary["environment"]["skipped"])
        self.assertEqual(result.summary["preflight_plans"][0]["unique_instance_profile_pairs"], 232)
        self.assertEqual(result.summary["preflight_plans"][0]["dat_payload_count"], 232)
        self.assertEqual(
            result.summary["preflight_plans"][0]["semantic_signature_sha256"],
            result.summary["preflight_plans"][1]["semantic_signature_sha256"],
        )
        self.assertEqual(
            result.summary["preflight_plans"][0]["dat_payload_signature_sha256"],
            result.summary["preflight_plans"][1]["dat_payload_signature_sha256"],
        )

    def test_environment_probe_accepts_expected_solver_versions(self) -> None:
        result = readiness.validate_readiness(
            command_runner=_fake_runner(
                modern_stdout="GLPK LP/MIP Solver 5.0\n",
                legacy_stdout="GLPK LP/MIP Solver, v4.55\n",
            )
        )

        self.assertEqual(result.issues, [])
        self.assertEqual(result.summary["environment"]["modern_glpk_version"], "GLPK LP/MIP Solver 5.0")
        self.assertEqual(result.summary["environment"]["legacy_glpk_version"], "GLPK LP/MIP Solver, v4.55")

    def test_environment_probe_rejects_wrong_solver_versions(self) -> None:
        result = readiness.validate_readiness(
            command_runner=_fake_runner(
                modern_stdout="GLPK LP/MIP Solver 4.65\n",
                legacy_stdout="GLPK LP/MIP Solver, v5.0\n",
            )
        )

        self.assertTrue(any("modern GLPK version is not 5.0" in issue for issue in result.issues), result.issues)
        self.assertTrue(any("legacy GLPK version is not 4.55" in issue for issue in result.issues), result.issues)
        self.assertEqual(result.summary["readiness_status"], "not_ready")

    def test_missing_published_results_blocks_readiness(self) -> None:
        with TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing.csv"

            result = readiness.validate_readiness(skip_environment=True, published_path=missing)

        self.assertTrue(any("published results is missing" in issue for issue in result.issues), result.issues)
        self.assertEqual(result.summary["published_rows"], 0)
        self.assertEqual(result.summary["readiness_status"], "not_ready")

    def test_duplicate_preflight_task_blocks_cartesian_readiness(self) -> None:
        with TemporaryDirectory() as tmp:
            plan = _mutated_plan(Path(tmp), readiness.DEFAULT_HISTORICAL_PREFLIGHT_PLAN)
            payload = _read_plan(readiness.DEFAULT_HISTORICAL_PREFLIGHT_PLAN)
            payload["tasks"][0]["semantic_profile"] = payload["tasks"][1]["semantic_profile"]
            plan.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = readiness.validate_readiness(skip_environment=True, historical_preflight_plan=plan)

        self.assertTrue(any("duplicate instance/profile pairs" in issue for issue in result.issues), result.issues)
        self.assertTrue(any("does not cover exact 58x4 task matrix" in issue for issue in result.issues), result.issues)
        self.assertEqual(result.summary["readiness_status"], "not_ready")

    def test_bad_plan_model_family_blocks_dat_rendering(self) -> None:
        with TemporaryDirectory() as tmp:
            plan = _mutated_plan(Path(tmp), readiness.DEFAULT_HISTORICAL_PREFLIGHT_PLAN)
            payload = _read_plan(readiness.DEFAULT_HISTORICAL_PREFLIGHT_PLAN)
            payload["tasks"][0]["model_family"] = "unknown_family"
            plan.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = readiness.validate_readiness(skip_environment=True, historical_preflight_plan=plan)

        self.assertTrue(any("model_family='unknown_family'" in issue for issue in result.issues), result.issues)
        self.assertTrue(any("cannot render DAT payload" in issue for issue in result.issues), result.issues)
        self.assertEqual(result.summary["readiness_status"], "not_ready")


def _fake_runner(*, modern_stdout: str, legacy_stdout: str):
    def run(command: list[str]) -> subprocess.CompletedProcess[str]:
        if command == ["glpsol", "--version"]:
            return subprocess.CompletedProcess(command, 0, modern_stdout, "")
        if command == ["docker", "run", "--rm", "cars-glpk:4.55", "--version"]:
            return subprocess.CompletedProcess(command, 0, legacy_stdout, "")
        raise AssertionError(f"unexpected command: {command}")

    return run


def _read_plan(path: Path) -> dict[str, object]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(payload, dict)
    return payload


def _mutated_plan(tmp: Path, source: Path) -> Path:
    return tmp / source.name


if __name__ == "__main__":
    unittest.main()
