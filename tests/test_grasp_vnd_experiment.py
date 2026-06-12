from __future__ import annotations

import csv
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.grasp_vnd_experiment import (  # noqa: E402
    GRASPVNDExperimentConfig,
    GRASPVNDSensitivityCase,
    default_arabia14n_sensitivity_cases,
    exact_noneuclidean_instance_paths,
    run_grasp_vnd_experiment,
    run_grasp_vnd_sensitivity,
    write_grasp_vnd_experiment,
    write_grasp_vnd_sensitivity,
)


class GRASPVNDExperimentTests(unittest.TestCase):
    def test_default_arabia_sensitivity_cases_are_explicit(self) -> None:
        cases = default_arabia14n_sensitivity_cases(runs=2)

        self.assertEqual(len(cases), 5)
        self.assertEqual(cases[0].label, "baseline_i20_rcl3_lsp1")
        self.assertTrue(all(case.runs == 2 for case in cases))
        self.assertIn(
            (40, 5, 2),
            {(case.iterations, case.rcl_size, case.local_search_passes) for case in cases},
        )

    def test_selects_exact_known_noneuclidean_instances(self) -> None:
        paths = exact_noneuclidean_instance_paths(ROOT)

        self.assertEqual(len(paths), 17)
        self.assertEqual(paths[0], "data/instances/noneuclidean/Mauritania10n.car")
        self.assertTrue(all("noneuclidean" in path for path in paths))
        self.assertTrue(all((ROOT / path).exists() for path in paths))

    def test_run_minimal_experiment_preserves_protocol_metadata(self) -> None:
        config = GRASPVNDExperimentConfig(
            runs=1,
            iterations=1,
            seed_base=123,
            protocol_label="unit_grasp_vnd_protocol",
            analysis_scope="unit_test",
        )
        rows, summaries = run_grasp_vnd_experiment(
            ROOT,
            ["data/instances/noneuclidean/Mauritania10n.car"],
            config,
        )

        self.assertEqual(len(rows), 1)
        self.assertEqual(len(summaries), 1)
        self.assertEqual(rows[0]["protocol_label"], "unit_grasp_vnd_protocol")
        self.assertEqual(rows[0]["seed"], 123)
        self.assertEqual(rows[0]["evidence_label"], "new_heuristic_result")
        self.assertEqual(rows[0]["analysis_scope"], "unit_test")
        self.assertGreater(rows[0]["evaluations"], 0)
        self.assertGreater(rows[0]["construction_evaluations"], 0)
        self.assertGreater(rows[0]["local_search_evaluations"], 0)
        self.assertEqual(summaries[0]["runs"], 1)
        self.assertEqual(summaries[0]["exact_cost"], 612.0)
        self.assertGreater(summaries[0]["mean_evaluations"], 0)

    def test_writer_creates_raw_and_summary_outputs(self) -> None:
        config = GRASPVNDExperimentConfig(runs=1, iterations=1, seed_base=321)
        with TemporaryDirectory() as directory:
            raw_path = Path(directory) / "runs.csv"
            summary_path = Path(directory) / "summary.csv"
            _, _, raw_count, summary_count = write_grasp_vnd_experiment(
                ROOT,
                raw_path,
                summary_path,
                config,
                instance_paths=["data/instances/noneuclidean/Mauritania10n.car"],
            )

            self.assertEqual(raw_count, 1)
            self.assertEqual(summary_count, 1)
            with raw_path.open(newline="", encoding="utf-8") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 1)
            with summary_path.open(newline="", encoding="utf-8") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 1)

    def test_sensitivity_grid_preserves_case_metadata(self) -> None:
        cases = [
            GRASPVNDSensitivityCase("unit_a", runs=1, iterations=1, rcl_size=2, local_search_passes=1),
            GRASPVNDSensitivityCase("unit_b", runs=1, iterations=1, rcl_size=3, local_search_passes=1),
        ]
        rows, summaries = run_grasp_vnd_sensitivity(
            ROOT,
            "data/instances/noneuclidean/Mauritania10n.car",
            cases,
            seed_base=999,
            protocol_label="unit_sensitivity",
        )

        self.assertEqual(len(rows), 2)
        self.assertEqual(len(summaries), 2)
        self.assertEqual({row["sensitivity_label"] for row in rows}, {"unit_a", "unit_b"})
        self.assertTrue(all(row["analysis_scope"] == "sensitivity_experiment" for row in rows))
        self.assertTrue(all(row["protocol_label"] == "unit_sensitivity" for row in rows))
        self.assertIn("iterations=1", rows[0]["parameter_signature"])

    def test_sensitivity_writer_creates_outputs(self) -> None:
        cases = [
            GRASPVNDSensitivityCase("unit_a", runs=1, iterations=1, rcl_size=2, local_search_passes=1),
        ]
        with TemporaryDirectory() as directory:
            raw_path = Path(directory) / "sensitivity_runs.csv"
            summary_path = Path(directory) / "sensitivity_summary.csv"
            _, _, raw_count, summary_count = write_grasp_vnd_sensitivity(
                ROOT,
                raw_path,
                summary_path,
                "data/instances/noneuclidean/Mauritania10n.car",
                cases,
                seed_base=111,
            )

            self.assertEqual(raw_count, 1)
            self.assertEqual(summary_count, 1)
            with raw_path.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            self.assertEqual(raw_rows[0]["sensitivity_label"], "unit_a")


if __name__ == "__main__":
    unittest.main()
