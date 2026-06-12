from __future__ import annotations

import csv
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.experiment_analysis import (  # noqa: E402
    build_grasp_i40_memetic_comparison,
    build_grasp_i40_memetic_r10_comparison,
    build_smoke_algorithm_comparison,
    summarize_grasp_i40_memetic_comparison,
    summarize_grasp_i40_memetic_r10_comparison,
    summarize_algorithm_comparison,
    write_grasp_i40_memetic_comparison,
    write_grasp_i40_memetic_r10_comparison,
    write_smoke_algorithm_comparison,
)


class SmokeAlgorithmComparisonTests(unittest.TestCase):
    def test_main_smoke_algorithms_are_normalized(self) -> None:
        rows = build_smoke_algorithm_comparison(ROOT, include_ablation=False)
        algorithms = {row["algorithm"] for row in rows}

        self.assertEqual(len(rows), 24)
        self.assertEqual(
            algorithms,
            {
                "local_search_default",
                "fixed_route_reopt",
                "ils",
                "grasp_vnd",
            },
        )
        self.assertTrue(all(row["class"] == "noneuclidean" for row in rows))
        self.assertTrue(all(row["cities"] != "" for row in rows))
        self.assertTrue(all(row["cars"] != "" for row in rows))
        self.assertTrue(all(row["evidence_label"] == "new_heuristic_result" for row in rows))
        self.assertTrue(all(row["analysis_scope"] == "smoke_scale_exploratory" for row in rows))

    def test_summary_identifies_grasp_vnd_as_current_smoke_best(self) -> None:
        rows = build_smoke_algorithm_comparison(ROOT, include_ablation=False)
        summaries = {
            row["algorithm"]: row
            for row in summarize_algorithm_comparison(rows)
        }

        grasp = summaries["grasp_vnd"]
        self.assertEqual(grasp["instances"], 6)
        self.assertEqual(grasp["total_runs"], 18)
        self.assertEqual(grasp["exact_match_instances"], 6)
        self.assertEqual(grasp["best_observed_instances"], 6)
        self.assertEqual(float(grasp["mean_gap_to_exact_percent"]), 0.0)

        ils = summaries["ils"]
        self.assertEqual(ils["instances"], 6)
        self.assertGreater(float(ils["mean_gap_to_exact_percent"]), 0.0)

    def test_ablation_rows_can_be_included(self) -> None:
        rows = build_smoke_algorithm_comparison(ROOT, include_ablation=True)
        algorithms = {row["algorithm"] for row in rows}

        self.assertEqual(len(rows), 84)
        self.assertIn("local_search_ablation:fixed_route_reopt", algorithms)
        self.assertIn("local_search_ablation:default_combo", algorithms)

    def test_writer_creates_raw_and_summary_csvs(self) -> None:
        with TemporaryDirectory() as directory:
            raw_path = Path(directory) / "raw.csv"
            summary_path = Path(directory) / "summary.csv"
            _, _, raw_count, summary_count = write_smoke_algorithm_comparison(
                ROOT,
                raw_path,
                summary_path,
                include_ablation=False,
            )

            self.assertEqual(raw_count, 24)
            self.assertEqual(summary_count, 4)
            with raw_path.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with summary_path.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

            self.assertEqual(len(raw_rows), 24)
            self.assertEqual(len(summary_rows), 4)


class GRASPI40MemeticComparisonTests(unittest.TestCase):
    def test_builds_paired_exact_noneuclidean_rows(self) -> None:
        rows = build_grasp_i40_memetic_comparison(ROOT)

        self.assertEqual(len(rows), 17)
        self.assertTrue(all(row["class"] == "noneuclidean" for row in rows))
        self.assertTrue(all(float(row["grasp_vnd_i40_gap_to_exact_percent"]) == 0.0 for row in rows))
        self.assertTrue(all(row["evidence_label"] == "new_heuristic_result" for row in rows))
        self.assertTrue(all(row["analysis_scope"] == "paired_baseline_comparison" for row in rows))

    def test_records_expected_pairwise_relations(self) -> None:
        rows = build_grasp_i40_memetic_comparison(ROOT)

        self.assertEqual(
            sum(1 for row in rows if row["relation_vs_python_memetic"] == "better"),
            2,
        )
        self.assertEqual(
            sum(1 for row in rows if row["relation_vs_rust_memetic"] == "better"),
            2,
        )
        self.assertEqual(
            sum(1 for row in rows if row["relation_vs_paper_memetic"] == "tie"),
            17,
        )

    def test_summary_captures_exact_match_counts(self) -> None:
        summaries = {
            row["method"]: row
            for row in summarize_grasp_i40_memetic_comparison(
                build_grasp_i40_memetic_comparison(ROOT)
            )
        }

        self.assertEqual(summaries["grasp_vnd_i40"]["exact_match_instances"], 17)
        self.assertEqual(summaries["paper_memetic_min"]["exact_match_instances"], 17)
        self.assertEqual(summaries["python_memetic_p50_i10_r30"]["exact_match_instances"], 15)
        self.assertEqual(summaries["rust_memetic_p50_i10_r30"]["exact_match_instances"], 15)

    def test_writer_creates_paired_and_summary_outputs(self) -> None:
        with TemporaryDirectory() as directory:
            raw_path = Path(directory) / "paired.csv"
            summary_path = Path(directory) / "summary.csv"
            _, _, raw_count, summary_count = write_grasp_i40_memetic_comparison(
                ROOT,
                raw_path,
                summary_path,
            )

            self.assertEqual(raw_count, 17)
            self.assertEqual(summary_count, 4)
            with raw_path.open(newline="", encoding="utf-8") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 17)
            with summary_path.open(newline="", encoding="utf-8") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 4)


class GRASPI40MemeticR10ComparisonTests(unittest.TestCase):
    def test_builds_run_level_comparison_rows(self) -> None:
        rows = build_grasp_i40_memetic_r10_comparison(ROOT)

        self.assertEqual(len(rows), 17)
        self.assertTrue(all(row["analysis_scope"] == "run_level_baseline_comparison" for row in rows))
        self.assertEqual(sum(1 for row in rows if row["relation_vs_memetic"] == "better"), 4)
        self.assertEqual(sum(1 for row in rows if row["relation_vs_memetic"] == "tie"), 13)
        self.assertEqual(sum(1 for row in rows if row["relation_vs_memetic"] == "worse"), 0)

    def test_run_level_summary_captures_exact_match_counts(self) -> None:
        summaries = {
            row["method"]: row
            for row in summarize_grasp_i40_memetic_r10_comparison(
                build_grasp_i40_memetic_r10_comparison(ROOT)
            )
        }

        self.assertEqual(summaries["grasp_vnd_i40"]["exact_match_instances"], 17)
        self.assertEqual(summaries["python_memetic_p50_i10_r10"]["exact_match_instances"], 13)
        self.assertEqual(summaries["grasp_vnd_i40"]["run_level_exact_matches"], 133)
        self.assertEqual(summaries["python_memetic_p50_i10_r10"]["run_level_exact_matches"], 44)

    def test_run_level_writer_creates_outputs(self) -> None:
        with TemporaryDirectory() as directory:
            raw_path = Path(directory) / "paired.csv"
            summary_path = Path(directory) / "summary.csv"
            _, _, raw_count, summary_count = write_grasp_i40_memetic_r10_comparison(
                ROOT,
                raw_path,
                summary_path,
            )

            self.assertEqual(raw_count, 17)
            self.assertEqual(summary_count, 2)
            with raw_path.open(newline="", encoding="utf-8") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 17)
            with summary_path.open(newline="", encoding="utf-8") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 2)


if __name__ == "__main__":
    unittest.main()
