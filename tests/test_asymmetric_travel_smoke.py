from __future__ import annotations

import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class AsymmetricTravelSmokeScriptTests(unittest.TestCase):
    def test_r10_b600_b1200_protocol_preserves_scoped_boundaries(self) -> None:
        protocol_path = (
            ROOT
            / "experiments"
            / "protocols"
            / "asymmetric_travel_confirm_r10_b600_b1200_v1.json"
        )
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label_after_execution"], "new_variant_heuristic_result")
        self.assertEqual(
            protocol["evidence_components_after_execution"]["exact_dp_rows"],
            "new_variant_exact_result",
        )
        self.assertEqual(
            protocol["evidence_components_after_execution"]["heuristic_comparison_rows"],
            "new_variant_heuristic_result",
        )
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertEqual(protocol["validation_track"]["instances"], 6)
        self.assertEqual(protocol["validation_track"]["max_cities"], 14)
        self.assertIn("excluded", protocol["validation_track"]["euclidean_status"])
        self.assertEqual(protocol["budgets"], [600, 1200])
        self.assertEqual(protocol["runs_per_instance_scenario_heuristic"], 10)
        self.assertEqual(protocol["seed_base"], 20260612)
        self.assertEqual(protocol["work_units_kind"], "solution_cost_calls")
        self.assertEqual(
            {heuristic["algorithm"] for heuristic in protocol["heuristics"]},
            {"grasp_vnd", "ils"},
        )
        self.assertEqual(
            set(protocol["scenarios"]),
            {"paper_matrix", "penalize_car1_city2_to_city1", "penalize_first_witness_arcs"},
        )
        self.assertTrue(all((ROOT / path).exists() for path in protocol["instance_paths"]))
        output_paths = [
            output_path
            for outputs_by_budget in protocol["outputs_after_execution"].values()
            for output_path in outputs_by_budget.values()
        ]
        self.assertEqual(len(output_paths), 10)
        self.assertTrue(all((ROOT / output_path).exists() for output_path in output_paths))
        self.assertTrue((ROOT / protocol["execution_report"]).exists())
        self.assertTrue(
            any("Do not select a global CaRS baseline" in claim for claim in protocol["forbidden_claims"])
        )

    def test_b600_confirmation_protocol_preserves_variant_boundaries(self) -> None:
        protocol_path = ROOT / "experiments" / "protocols" / "asymmetric_travel_confirm_b600_v1.json"
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label_after_execution"], "new_variant_heuristic_result")
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertEqual(protocol["validation_track"]["instances"], 6)
        self.assertEqual(protocol["validation_track"]["max_cities"], 14)
        self.assertIn("excluded", protocol["validation_track"]["euclidean_status"])
        self.assertEqual(protocol["budget"], 600)
        self.assertEqual(protocol["runs_per_instance_scenario_heuristic"], 5)
        self.assertEqual(protocol["seed_base"], 20260612)
        self.assertEqual(protocol["work_units_kind"], "solution_cost_calls")
        self.assertEqual(
            {heuristic["algorithm"] for heuristic in protocol["heuristics"]},
            {"grasp_vnd", "ils"},
        )
        self.assertEqual(
            set(protocol["scenarios"]),
            {"paper_matrix", "penalize_car1_city2_to_city1", "penalize_first_witness_arcs"},
        )
        self.assertTrue(all((ROOT / path).exists() for path in protocol["instance_paths"]))
        self.assertTrue(
            all(
                (ROOT / output_path).exists()
                for output_path in protocol["outputs_after_execution"].values()
            )
        )
        self.assertTrue(
            any(
                "Do not select a final asymmetric-travel baseline" in claim
                for claim in protocol["forbidden_claims"]
            )
        )

    def test_runner_writes_exact_and_heuristic_rows(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "asymmetric.csv"
            summary = Path(directory) / "asymmetric_summary.csv"
            subprocess.run(
                [
                    sys.executable,
                    "scripts/run_asymmetric_travel_smoke.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--heuristic",
                    "local_search",
                    "--heuristic-runs",
                    "1",
                    "--heuristic-budget",
                    "80",
                    "--output",
                    str(output),
                    "--summary-output",
                    str(summary),
                ],
                cwd=ROOT,
                check=True,
            )

            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 6)
        algorithms = {row["algorithm"] for row in rows}
        self.assertEqual(algorithms, {"exact_dp", "local_search"})
        self.assertTrue(all(row["class"] == "noneuclidean" for row in rows))
        self.assertTrue(all(row["scenario"] == row["config_label"] for row in rows))
        self.assertTrue(all(row["solution_tour"] for row in rows))
        self.assertEqual(
            {row["evidence_label"] for row in rows if row["algorithm"] == "exact_dp"},
            {"new_variant_exact_result"},
        )
        self.assertEqual(
            {row["evidence_label"] for row in rows if row["algorithm"] == "local_search"},
            {"new_variant_heuristic_result"},
        )
        self.assertTrue(
            all(row["max_evaluations"] == "80" for row in rows if row["algorithm"] == "local_search")
        )
        self.assertTrue(
            all(row["over_budget"] == "False" for row in rows if row["algorithm"] == "local_search")
        )
        self.assertTrue(all(row["over_budget"] == "" for row in rows if row["algorithm"] == "exact_dp"))
        self.assertEqual(len(summary_rows), 6)
        self.assertEqual({row["algorithm"] for row in summary_rows}, {"exact_dp", "local_search"})
        self.assertTrue(
            all(row["over_budget_runs"] == "0" for row in summary_rows if row["algorithm"] == "local_search")
        )


if __name__ == "__main__":
    unittest.main()
