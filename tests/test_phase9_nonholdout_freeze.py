from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase9_nonholdout_freeze import build_freeze_model, render_report  # noqa: E402
from validate_phase9_nonholdout_freeze import validate_freeze  # noqa: E402


FREEZE = ROOT / "experiments" / "configs" / "phase9_nonholdout_freeze_v1.json"
REPORT = ROOT / "docs" / "PHASE9_NONHOLDOUT_FREEZE.md"


class Phase9NonHoldoutFreezeTests(unittest.TestCase):
    def test_current_freeze_artifacts_pass(self) -> None:
        result = validate_freeze(check_code_snapshot=False)

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertEqual(result.summary["phase9_gate_status"], "selected_nonholdout_candidate_frozen_holdout_locked")
        self.assertEqual(result.summary["phase10_gate_status"], "ready_for_generated_instances_and_variations")
        self.assertFalse(result.summary["final_holdout_unlocked"])
        self.assertEqual(result.summary["selected_candidate"], "phase9_ils_regret_i60_nonworsening")

    def test_model_freezes_selected_candidate_and_holdout_lock(self) -> None:
        model = build_freeze_model(generated_on="2026-06-29")

        self.assertEqual(model["status"], "phase9_selected_candidate_frozen_holdout_locked")
        self.assertEqual(model["selected_candidate"]["label"], "phase9_ils_regret_i60_nonworsening")
        self.assertEqual(model["selected_candidate"]["selection_metric"], "validation mean run cost")
        self.assertFalse(model["final_holdout_unlocked"])
        self.assertFalse(model["final_holdout_execution_allowed"])
        self.assertEqual(model["validation_freeze"]["row_counts"]["validation_raw_rows"], 21870)
        self.assertEqual(model["validation_freeze"]["row_counts"]["pairwise_summary_rows"], 24)
        self.assertTrue(
            all(row["selected"]["rank"] == 1 for row in model["validation_freeze"]["rankings_by_budget"])
        )

    def test_report_contains_selection_and_caveats(self) -> None:
        model = build_freeze_model(generated_on="2026-06-29")
        report = render_report(model)

        self.assertIn("## Selected Candidate", report)
        self.assertIn("phase9_ils_regret_i60_nonworsening", report)
        self.assertIn("The final holdout remains locked", report)
        self.assertIn("uniform stochastic dominator", report)
        self.assertIn("Synthetic euclidean evidence", report)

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

    def test_validator_rejects_non_first_selected_rank(self) -> None:
        with TemporaryDirectory() as directory:
            freeze = Path(directory) / "freeze.json"
            report = Path(directory) / "report.md"
            shutil.copyfile(FREEZE, freeze)
            shutil.copyfile(REPORT, report)
            data = json.loads(freeze.read_text(encoding="utf-8"))
            data["validation_freeze"]["rankings_by_budget"][0]["selected"]["rank"] = 2
            freeze.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_freeze(freeze, report, check_code_snapshot=False)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("selected.rank" in issue for issue in result.issues))


if __name__ == "__main__":
    unittest.main()
