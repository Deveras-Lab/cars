from __future__ import annotations

import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class NextEqualBudgetProtocolScriptTests(unittest.TestCase):
    def test_script_builds_protocol_from_hard_budget_sweep(self) -> None:
        with TemporaryDirectory() as directory:
            decision = Path(directory) / "decision.csv"
            protocol_json = Path(directory) / "protocol.json"
            protocol_md = Path(directory) / "protocol.md"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/build_next_equal_budget_protocol.py",
                    "--decision-output",
                    str(decision),
                    "--json-output",
                    str(protocol_json),
                    "--markdown-output",
                    str(protocol_md),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("selected budgets: 600,1200", completed.stdout)
            self.assertIn("included configs: 3", completed.stdout)
            with decision.open(newline="", encoding="utf-8") as handle:
                decision_rows = list(csv.DictReader(handle))
            with protocol_json.open(encoding="utf-8") as handle:
                protocol = json.load(handle)
            markdown = protocol_md.read_text(encoding="utf-8")

        self.assertEqual(len(decision_rows), 6)
        self.assertTrue(any(row["selected_for_replication"] == "True" for row in decision_rows))
        self.assertEqual(protocol["status"], "proposed_not_executed")
        self.assertEqual(protocol["current_artifact_evidence_label"], "hypothesis")
        self.assertEqual(protocol["source_evidence_label"], "diagnostic_evidence")
        self.assertEqual(protocol["planned_result_evidence_label_after_execution"], "new_heuristic_result")
        self.assertEqual(protocol["analysis_scope_after_execution"], "equal_budget_replication")
        self.assertEqual(
            protocol["budget_note_after_execution"],
            "hard_solution_cost_call_equal_budget_replication",
        )
        self.assertEqual(protocol["selected_budgets"], [600, 1200])
        self.assertEqual(protocol["runs_per_instance"], 10)
        self.assertEqual(
            {config["config_label"] for config in protocol["included_configs"]},
            {"grasp_rcl2_lsp1", "memetic_p20_lp1", "memetic_p50_lp1"},
        )
        self.assertIn("python scripts/run_hard_budget_sweep.py", protocol["recommended_command"])
        self.assertIn("--protocol-label equal_budget_replication_v1", protocol["recommended_command"])
        self.assertIn("--evidence-label new_heuristic_result", protocol["recommended_command"])
        self.assertIn("--analysis-scope equal_budget_replication", protocol["recommended_command"])
        self.assertIn("This is a proposed next experiment, not an executed result.", markdown)


if __name__ == "__main__":
    unittest.main()
