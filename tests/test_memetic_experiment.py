from __future__ import annotations

import csv
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.memetic_experiment import (  # noqa: E402
    MemeticExperimentConfig,
    run_memetic_experiment,
    write_memetic_experiment,
)


class MemeticExperimentTests(unittest.TestCase):
    def test_run_minimal_experiment_preserves_protocol_metadata(self) -> None:
        config = MemeticExperimentConfig(
            runs=1,
            population_size=6,
            iterations=1,
            seed_base=456,
            protocol_label="unit_memetic_protocol",
            analysis_scope="unit_test",
        )
        rows, summaries = run_memetic_experiment(
            ROOT,
            ["data/instances/noneuclidean/Mauritania10n.car"],
            config,
        )

        self.assertEqual(len(rows), 1)
        self.assertEqual(len(summaries), 1)
        self.assertEqual(rows[0]["protocol_label"], "unit_memetic_protocol")
        self.assertEqual(rows[0]["seed"], 456)
        self.assertEqual(rows[0]["evidence_label"], "baseline_reference")
        self.assertEqual(rows[0]["analysis_scope"], "unit_test")
        self.assertGreater(rows[0]["evaluations"], 0)
        self.assertEqual(summaries[0]["runs"], 1)
        self.assertEqual(summaries[0]["exact_cost"], 612.0)
        self.assertGreater(summaries[0]["mean_evaluations"], 0)

    def test_writer_creates_raw_and_summary_outputs(self) -> None:
        config = MemeticExperimentConfig(runs=1, population_size=6, iterations=1)
        with TemporaryDirectory() as directory:
            raw_path = Path(directory) / "runs.csv"
            summary_path = Path(directory) / "summary.csv"
            _, _, raw_count, summary_count = write_memetic_experiment(
                ROOT,
                raw_path,
                summary_path,
                config,
                instance_paths=["data/instances/noneuclidean/Mauritania10n.car"],
            )

            self.assertEqual(raw_count, 1)
            self.assertEqual(summary_count, 1)
            with raw_path.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with summary_path.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

            self.assertEqual(len(raw_rows), 1)
            self.assertEqual(len(summary_rows), 1)


if __name__ == "__main__":
    unittest.main()
