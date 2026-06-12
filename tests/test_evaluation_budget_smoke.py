from __future__ import annotations

import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class EvaluationBudgetSmokeScriptTests(unittest.TestCase):
    def test_script_writes_common_budget_rows(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "budget.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_evaluation_budget_smoke.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--grasp-iterations",
                    "1",
                    "--memetic-population",
                    "6",
                    "--memetic-iterations",
                    "1",
                    "--output",
                    str(output),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("wrote 2 rows", completed.stdout)
            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))

        self.assertEqual({row["algorithm"] for row in rows}, {"grasp_vnd", "memetic"})
        self.assertTrue(all(row["work_units_kind"] == "solution_cost_calls" for row in rows))
        self.assertTrue(all(int(row["evaluations"]) > 0 for row in rows))
        self.assertTrue(all(row["analysis_scope"] == "budget_instrumentation_smoke" for row in rows))


if __name__ == "__main__":
    unittest.main()
