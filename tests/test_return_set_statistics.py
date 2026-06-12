from __future__ import annotations

import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ReturnSetStatisticsTests(unittest.TestCase):
    def test_script_writes_paired_statistical_summary(self) -> None:
        with TemporaryDirectory() as directory:
            input_path = Path(directory) / "pairwise.csv"
            output_path = Path(directory) / "statistics.csv"
            _write_pairwise_rows(input_path)

            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/analyze_return_set_statistics.py",
                    "--input",
                    f"600:{input_path}",
                    "--output",
                    str(output_path),
                    "--analysis-scope",
                    "return_set_statistics_test",
                    "--bootstrap-samples",
                    "20",
                    "--bootstrap-seed",
                    "123",
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("wrote 2 statistical summary rows", completed.stdout)
            with output_path.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 2)
        by_scenario = {row["scenario"]: row for row in rows}

        all_row = by_scenario["all"]
        self.assertEqual(all_row["first_algorithm"], "grasp_vnd")
        self.assertEqual(all_row["second_algorithm"], "ils")
        self.assertEqual(all_row["paired_runs"], "8")
        self.assertEqual(all_row["second_better_runs"], "8")
        self.assertEqual(all_row["first_better_runs"], "0")
        self.assertEqual(all_row["directional_support"], "supports_ils_lower_gap")
        self.assertEqual(all_row["holm_reject_0p05"], "True")
        self.assertEqual(float(all_row["mean_delta_gap_bootstrap_ci95_low_pp"]), 10.0)
        self.assertEqual(float(all_row["mean_delta_gap_bootstrap_ci95_high_pp"]), 10.0)

        start_only_row = by_scenario["start_only"]
        self.assertEqual(start_only_row["first_better_runs"], "8")
        self.assertEqual(start_only_row["second_better_runs"], "0")
        self.assertEqual(start_only_row["directional_support"], "supports_grasp_vnd_lower_gap")
        self.assertEqual(start_only_row["holm_reject_0p05"], "True")


def _write_pairwise_rows(path: Path) -> None:
    rows = []
    for run in range(8):
        rows.append(_row("all", run, first_cost=110, second_cost=100, first_gap=10, second_gap=0))
        rows.append(
            _row(
                "start_only",
                run,
                first_cost=100,
                second_cost=105,
                first_gap=0,
                second_gap=5,
            )
        )
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _row(
    scenario: str,
    run: int,
    *,
    first_cost: float,
    second_cost: float,
    first_gap: float,
    second_gap: float,
) -> dict[str, object]:
    return {
        "analysis_scope": "source",
        "name": "Toy10n",
        "class": "noneuclidean",
        "path": "data/instances/noneuclidean/Toy10n.car",
        "scenario": scenario,
        "scenario_source": "unit",
        "run": run,
        "seed": 1000 + run,
        "first_algorithm": "grasp_vnd",
        "second_algorithm": "ils",
        "first_cost": first_cost,
        "second_cost": second_cost,
        "delta_cost_first_minus_second": first_cost - second_cost,
        "exact_cost": 100,
        "first_gap_to_exact_percent": first_gap,
        "second_gap_to_exact_percent": second_gap,
        "delta_gap_first_minus_second": first_gap - second_gap,
        "first_evaluations": 600,
        "second_evaluations": 600,
        "first_budget_exhausted": True,
        "second_budget_exhausted": True,
        "work_units_kind": "solution_cost_calls",
        "evidence_label": "new_variant_heuristic_result",
    }


if __name__ == "__main__":
    unittest.main()
