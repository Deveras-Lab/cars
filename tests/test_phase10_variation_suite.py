from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase10_variation_suite import REQUIRED_AXES, REQUIRED_SUITES, build_phase10_suite  # noqa: E402
from validate_phase10_variation_suite import validate_phase10_suite  # noqa: E402


class Phase10VariationSuiteTests(unittest.TestCase):
    def test_model_contains_required_suites_axes_and_witnesses(self) -> None:
        model = build_phase10_suite(generated_on="2026-06-29")

        rows = model["manifest_rows"]
        self.assertEqual({row["suite"] for row in rows}, set(REQUIRED_SUITES))
        self.assertEqual({row["axis"] for row in rows}, set(REQUIRED_AXES))
        witness = model["witnesses"]
        self.assertTrue(witness["reuse_same_type_witness"]["same_type_reused"])
        self.assertEqual(witness["reuse_same_type_witness"]["exact_cost"], 23)
        self.assertTrue(witness["return_set_restriction_witness"]["restriction_alters_optimum"])
        self.assertEqual(witness["return_set_restriction_witness"]["restricted_exact_cost"], 35)
        self.assertEqual(model["protocol"]["final_holdout_policy"]["locked"], True)
        self.assertFalse(model["protocol"]["final_holdout_policy"]["execution_allowed"])

    def test_current_phase10_suite_artifacts_pass(self) -> None:
        result = validate_phase10_suite()

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertEqual(result.summary["phase10_gate_status"], "generated_variation_suites_ready")
        self.assertFalse(result.summary["final_holdout_unlocked"])
        self.assertGreater(result.summary["manifest_rows"], 0)
        self.assertEqual(result.summary["suite_count"], len(REQUIRED_SUITES))
        self.assertEqual(result.summary["axis_count"], len(REQUIRED_AXES))

    def test_validator_rejects_missing_required_suite(self) -> None:
        with TemporaryDirectory() as directory:
            tmp = Path(directory)
            manifest = tmp / "manifest.csv"
            witnesses = tmp / "witnesses.json"
            witness_car = tmp / "witness.car"
            scenario_config = tmp / "scenario.json"
            protocol = tmp / "protocol.json"
            report = tmp / "report.md"
            shutil.copyfile(ROOT / "data/generated/phase10_variations/phase10_variation_suite_manifest.csv", manifest)
            shutil.copyfile(ROOT / "data/generated/phase10_variations/phase10_exact_witnesses.json", witnesses)
            shutil.copyfile(ROOT / "data/generated/phase10_variations/phase10_reuse_r_witness.car", witness_car)
            shutil.copyfile(ROOT / "experiments/configs/phase10_variation_scenarios_v1.json", scenario_config)
            shutil.copyfile(ROOT / "experiments/protocols/phase10_generated_variation_suite_v1.json", protocol)
            shutil.copyfile(ROOT / "docs/PHASE10_GENERATED_VARIATIONS.md", report)
            text = manifest.read_text(encoding="utf-8")
            filtered = "\n".join(line for line in text.splitlines() if ",large," not in line) + "\n"
            manifest.write_text(filtered, encoding="utf-8")

            result = validate_phase10_suite(
                manifest_path=manifest,
                witnesses_path=witnesses,
                witness_car_path=witness_car,
                scenario_config_path=scenario_config,
                protocol_path=protocol,
                report_path=report,
            )

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("manifest.suites" in issue for issue in result.issues))


if __name__ == "__main__":
    unittest.main()
