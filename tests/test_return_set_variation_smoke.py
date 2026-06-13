from __future__ import annotations

import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReturnSetVariationSmokeScriptTests(unittest.TestCase):
    def test_script_loads_config_and_runs_grasp_variant_smoke(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "return_set_variation.csv"
            instance_output = Path(directory) / "return_set_variation_by_instance.csv"
            summary_output = Path(directory) / "return_set_variation_summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_return_set_variation_smoke.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--scenario-config",
                    "experiments/protocols/return_set_variation_explicit_v1.json",
                    "--heuristic",
                    "grasp_vnd",
                    "--heuristic-runs",
                    "1",
                    "--heuristic-budget",
                    "120",
                    "--heuristic-iterations",
                    "2",
                    "--heuristic-rcl-size",
                    "2",
                    "--analysis-scope",
                    "return_set_variation_test_scope",
                    "--output",
                    str(output),
                    "--instance-output",
                    str(instance_output),
                    "--summary-output",
                    str(summary_output),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("wrote 10 rows", completed.stdout)
            self.assertIn("wrote 10 instance rows", completed.stdout)
            self.assertIn("wrote 10 summary rows", completed.stdout)
            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            with instance_output.open(newline="", encoding="utf-8") as handle:
                instance_rows = list(csv.DictReader(handle))
            with summary_output.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 10)
        self.assertEqual(len(instance_rows), 10)
        self.assertEqual(len(summary_rows), 10)
        self.assertEqual({row["algorithm"] for row in rows}, {"exact_dp", "grasp_vnd"})
        self.assertIn("odd_plus_city_2", {row["scenario"] for row in rows})
        self.assertIn("odd_without_last", {row["scenario"] for row in rows})

        exact_rows = [row for row in rows if row["algorithm"] == "exact_dp"]
        heuristic_rows = [row for row in rows if row["algorithm"] == "grasp_vnd"]
        self.assertTrue(all(row["evidence_label"] == "new_variant_exact_result" for row in exact_rows))
        self.assertTrue(
            all(row["evidence_label"] == "new_variant_heuristic_result" for row in heuristic_rows)
        )
        self.assertTrue(all(row["paper_odd_exact_cost"] for row in rows))
        self.assertTrue(all(int(row["evaluations"]) <= 120 for row in heuristic_rows))
        self.assertTrue(all(row["max_evaluations"] == "120" for row in heuristic_rows))
        self.assertTrue(all(row["over_budget"] == "False" for row in heuristic_rows))
        self.assertTrue(all(row["max_evaluations"] == "" for row in exact_rows))
        self.assertTrue(all(row["over_budget"] == "" for row in exact_rows))
        self.assertTrue(all(row["paper_odd_same_algorithm_cost"] for row in heuristic_rows))
        self.assertTrue(all(row["analysis_scope"] == "return_set_variation_test_scope" for row in rows))
        self.assertTrue(
            all(row["analysis_scope"] == "return_set_variation_test_scope" for row in instance_rows)
        )
        self.assertTrue(
            all(row["analysis_scope"] == "return_set_variation_test_scope" for row in summary_rows)
        )
        heuristic_summary = [
            row
            for row in summary_rows
            if row["algorithm"] == "grasp_vnd" and row["scenario"] == "paper_odd"
        ]
        self.assertEqual(len(heuristic_summary), 1)
        self.assertEqual(heuristic_summary[0]["total_runs"], "1")
        self.assertEqual(heuristic_summary[0]["max_evaluations"], "120")
        self.assertEqual(heuristic_summary[0]["over_budget_runs"], "0")
        self.assertNotEqual(heuristic_summary[0]["mean_run_gap_to_exact_percent"], "")

    def test_script_can_compare_grasp_and_ils_on_return_set_variants(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "return_set_variation_all.csv"
            instance_output = Path(directory) / "return_set_variation_all_by_instance.csv"
            summary_output = Path(directory) / "return_set_variation_all_summary.csv"
            comparison_output = Path(directory) / "return_set_variation_all_comparison.csv"
            comparison_summary_output = (
                Path(directory) / "return_set_variation_all_comparison_summary.csv"
            )
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_return_set_variation_smoke.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--scenario-config",
                    "experiments/protocols/return_set_variation_explicit_v1.json",
                    "--heuristic",
                    "all",
                    "--heuristic-runs",
                    "1",
                    "--heuristic-budget",
                    "160",
                    "--heuristic-iterations",
                    "2",
                    "--ils-iterations",
                    "2",
                    "--ils-perturbation-strength",
                    "2",
                    "--analysis-scope",
                    "return_set_variation_compare_test",
                    "--output",
                    str(output),
                    "--instance-output",
                    str(instance_output),
                    "--summary-output",
                    str(summary_output),
                    "--comparison-output",
                    str(comparison_output),
                    "--comparison-summary-output",
                    str(comparison_summary_output),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("wrote 15 rows", completed.stdout)
            self.assertIn("wrote 5 comparison rows", completed.stdout)
            self.assertIn("wrote 5 comparison summary rows", completed.stdout)
            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            with summary_output.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))
            with comparison_output.open(newline="", encoding="utf-8") as handle:
                comparison_rows = list(csv.DictReader(handle))
            with comparison_summary_output.open(newline="", encoding="utf-8") as handle:
                comparison_summary_rows = list(csv.DictReader(handle))

        self.assertEqual({row["algorithm"] for row in rows}, {"exact_dp", "grasp_vnd", "ils"})
        heuristic_rows = [row for row in rows if row["algorithm"] in {"grasp_vnd", "ils"}]
        self.assertEqual(len(heuristic_rows), 10)
        self.assertTrue(all(int(row["evaluations"]) <= 160 for row in heuristic_rows))
        self.assertTrue(all(row["max_evaluations"] == "160" for row in heuristic_rows))
        self.assertTrue(all(row["over_budget"] == "False" for row in heuristic_rows))
        self.assertTrue(all(row["paper_odd_same_algorithm_cost"] for row in heuristic_rows))
        self.assertEqual(
            {(row["algorithm"], row["scenario"]) for row in summary_rows},
            {
                (algorithm, scenario)
                for algorithm in ("exact_dp", "grasp_vnd", "ils")
                for scenario in (
                    "all",
                    "odd_plus_city_2",
                    "odd_without_last",
                    "paper_odd",
                    "start_only",
                )
            },
        )
        self.assertEqual(len(comparison_rows), 5)
        self.assertEqual(len(comparison_summary_rows), 5)
        self.assertEqual(
            {(row["first_algorithm"], row["second_algorithm"]) for row in comparison_rows},
            {("grasp_vnd", "ils")},
        )
        self.assertTrue(all(row["first_max_evaluations"] == "160" for row in comparison_rows))
        self.assertTrue(all(row["second_max_evaluations"] == "160" for row in comparison_rows))
        self.assertTrue(all(row["first_over_budget"] == "False" for row in comparison_rows))
        self.assertTrue(all(row["second_over_budget"] == "False" for row in comparison_rows))
        self.assertTrue(all(row["paired_runs"] == "1" for row in comparison_summary_rows))
        self.assertTrue(all(row["first_over_budget_runs"] == "0" for row in comparison_summary_rows))
        self.assertTrue(all(row["second_over_budget_runs"] == "0" for row in comparison_summary_rows))


if __name__ == "__main__":
    unittest.main()
