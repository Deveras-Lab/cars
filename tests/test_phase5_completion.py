from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_phase5_completion.py"

spec = importlib.util.spec_from_file_location("validate_phase5_completion", SCRIPT)
assert spec is not None
phase5_completion = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = phase5_completion
spec.loader.exec_module(phase5_completion)


class Phase5CompletionTests(unittest.TestCase):
    def test_current_state_passes_phase5_gate(self) -> None:
        result = phase5_completion.validate_completion()

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertEqual(result.summary["completion_status"], "phase5_memetic_complete")
        self.assertEqual(result.summary["phase5_gate_status"], "passed")
        self.assertEqual(result.summary["phase6_gate_status"], "unblocked")
        self.assertEqual(result.summary["reference_optima"]["row_count"], 26)
        self.assertEqual(result.summary["historical_anchor"]["paper_runs"]["row_count"], 30)
        self.assertEqual(result.summary["historical_anchor"]["corrected_runs"]["row_count"], 60)

    def test_missing_historical_anchor_protocol_blocks_phase6(self) -> None:
        with TemporaryDirectory() as directory:
            result = phase5_completion.validate_completion(
                historical_anchor_protocol=Path(directory) / "missing_protocol.json",
            )

        self.assertGreater(result.issue_count, 0)
        self.assertEqual(result.summary["phase5_gate_status"], "not_passed")
        self.assertEqual(result.summary["phase6_gate_status"], "blocked")
        self.assertTrue(
            any("historical 30-run protocol: missing artifact" in issue for issue in result.issues),
            result.issues,
        )

    def test_missing_historical_run_rows_blocks_phase6(self) -> None:
        with TemporaryDirectory() as directory:
            result = phase5_completion.validate_completion(
                paper_anchor_runs=Path(directory) / "missing_runs.csv",
            )

        self.assertGreater(result.issue_count, 0)
        self.assertEqual(result.summary["phase5_gate_status"], "not_passed")
        self.assertTrue(
            any("paper-faithful historical 30-run raw: missing artifact" in issue for issue in result.issues),
            result.issues,
        )


if __name__ == "__main__":
    unittest.main()
