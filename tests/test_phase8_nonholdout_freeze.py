from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase8_nonholdout_report import build_freeze_model, render_report  # noqa: E402
from validate_phase8_nonholdout_freeze import validate_freeze  # noqa: E402


FREEZE = ROOT / "experiments" / "configs" / "phase8_nonholdout_freeze_v1.json"
REPORT = ROOT / "docs" / "PHASE8_NONHOLDOUT_REPORT.md"


class Phase8NonHoldoutFreezeTests(unittest.TestCase):
    def test_current_freeze_artifacts_pass(self) -> None:
        result = validate_freeze(check_code_snapshot=False)

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertEqual(result.summary["phase8_gate_status"], "nonholdout_report_freeze_validated_holdout_locked")
        self.assertEqual(result.summary["phase9_gate_status"], "ready_for_train_validation_improvement_cycle")
        self.assertFalse(result.summary["final_holdout_unlocked"])
        self.assertEqual(result.summary["code_snapshot_check"], "record_shape_only")

    def test_model_records_complete_nonholdout_coverage_and_locked_holdout(self) -> None:
        model = build_freeze_model(generated_on="2026-06-29")

        self.assertEqual(model["validation_summary"]["phase8_execution_status"], "complete_nonholdout_execution")
        self.assertEqual(model["validation_summary"]["total_planned_rows"], 43200)
        self.assertEqual(model["validation_summary"]["total_covered_rows"], 43200)
        self.assertEqual(model["validation_summary"]["total_pending_rows"], 0)
        self.assertFalse(model["final_holdout_unlocked"])
        self.assertFalse(model["final_holdout_execution_allowed"])
        self.assertIn("phase8_ils_regret_control", json.dumps(model["family_summaries"]["heuristics"]))

    def test_report_contains_claim_boundaries(self) -> None:
        model = build_freeze_model(generated_on="2026-06-29")
        report = render_report(model)

        self.assertIn("## Scope and Anti-Claims", report)
        self.assertIn("The final holdout remains locked", report)
        self.assertIn("Synthetic Euclidean Variant Findings", report)
        self.assertIn("not evidence for the lost historical euclidean cost matrices", report)

    def test_validator_rejects_holdout_unlock(self) -> None:
        with TemporaryDirectory() as directory:
            freeze = Path(directory) / "freeze.json"
            report = Path(directory) / "report.md"
            shutil.copyfile(FREEZE, freeze)
            shutil.copyfile(REPORT, report)
            data = json.loads(freeze.read_text(encoding="utf-8"))
            data["final_holdout_unlocked"] = True
            freeze.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_freeze(freeze, report, check_code_snapshot=False)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("final_holdout_unlocked" in issue for issue in result.issues))


if __name__ == "__main__":
    unittest.main()
