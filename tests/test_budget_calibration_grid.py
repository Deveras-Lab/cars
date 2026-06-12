from __future__ import annotations

import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class BudgetCalibrationGridScriptTests(unittest.TestCase):
    def test_script_writes_raw_and_summary_rows(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            summary = Path(directory) / "summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_budget_calibration_grid.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--grasp-config",
                    "g1:1:2:1",
                    "--memetic-config",
                    "m1:6:1:1",
                    "--output",
                    str(raw),
                    "--summary-output",
                    str(summary),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("wrote 2 rows", completed.stdout)
            self.assertIn("wrote 2 summary rows", completed.stdout)
            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        self.assertEqual({row["algorithm"] for row in raw_rows}, {"grasp_vnd", "memetic"})
        self.assertEqual({row["config_label"] for row in raw_rows}, {"g1", "m1"})
        self.assertTrue(all(row["work_units_kind"] == "solution_cost_calls" for row in raw_rows))
        self.assertTrue(all(row["analysis_scope"] == "budget_calibration_grid" for row in raw_rows))
        self.assertEqual(len(summary_rows), 2)
        self.assertTrue(all(float(row["mean_evaluations"]) > 0 for row in summary_rows))


if __name__ == "__main__":
    unittest.main()
