from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase9_train_validation_analysis import build_analysis_model, render_report  # noqa: E402
from validate_phase9_readiness import validate_phase9_readiness  # noqa: E402


PROTOCOL = ROOT / "experiments" / "protocols" / "phase9_iterative_improvement_v1.json"
ANALYSIS = ROOT / "experiments" / "runs" / "phase9_train_validation_baseline_analysis.json"
REPORT = ROOT / "docs" / "PHASE9_ITERATIVE_IMPROVEMENT.md"


class Phase9ReadinessTests(unittest.TestCase):
    def test_current_phase9_readiness_artifacts_pass(self) -> None:
        result = validate_phase9_readiness()

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertEqual(result.summary["phase9_gate_status"], "ready_for_cycle_1_train_tuning")
        self.assertFalse(result.summary["final_holdout_unlocked"])
        self.assertLessEqual(result.summary["cycle_count"], result.summary["max_hypothesis_cycles"])

    def test_analysis_model_uses_train_validation_only(self) -> None:
        protocol = _read_json(PROTOCOL)
        model = build_analysis_model(protocol, generated_on="2026-06-29")

        self.assertEqual(model["status"], "ok")
        self.assertEqual(set(model["splits"]), {"train", "validation"})
        self.assertEqual(model["final_holdout_rows"], 0)
        self.assertFalse(model["final_holdout_unlocked"])
        self.assertEqual(model["row_count"], 43200)
        self.assertTrue(model["split_rankings"])

    def test_report_preserves_holdout_boundary(self) -> None:
        protocol = _read_json(PROTOCOL)
        model = build_analysis_model(protocol, generated_on="2026-06-29")
        report = render_report(model, protocol)

        self.assertIn("## Scope and Lock", report)
        self.assertIn("final holdout remains locked", report.lower())
        self.assertIn("not an exact optimality gap", report.lower())

    def test_validator_rejects_holdout_unlock_in_protocol(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            protocol = root / "protocol.json"
            analysis = root / "analysis.json"
            report = root / "report.md"
            shutil.copyfile(PROTOCOL, protocol)
            shutil.copyfile(ANALYSIS, analysis)
            shutil.copyfile(REPORT, report)
            data = _read_json(protocol)
            data["final_holdout_policy"]["execution_allowed"] = True
            protocol.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_phase9_readiness(
                protocol_path=protocol,
                analysis_path=analysis,
                report_path=report,
            )

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("execution_allowed" in issue for issue in result.issues))


def _read_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


if __name__ == "__main__":
    unittest.main()
