from __future__ import annotations

import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]


class CityCarAvailabilityPairwiseAnalysisTests(unittest.TestCase):
    def test_script_writes_pairwise_outputs(self) -> None:
        with TemporaryDirectory() as directory:
            input_path = Path(directory) / "availability_runs.csv"
            raw = Path(directory) / "paired.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            _write_minimal_availability_runs(input_path)

            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/analyze_city_car_availability_pairwise.py",
                    "--input",
                    str(input_path),
                    "--pair",
                    "ils_vs_grasp:ils:grasp_vnd",
                    "--protocol-label",
                    "availability_pairwise_test",
                    "--budget-label",
                    "b120",
                    "--evidence-label",
                    "new_variant_heuristic_result",
                    "--analysis-scope",
                    "availability_pairwise_unit_test",
                    "--output",
                    str(raw),
                    "--instance-output",
                    str(by_instance),
                    "--summary-output",
                    str(summary),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("wrote 2 paired run rows", completed.stdout)
            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with by_instance.open(newline="", encoding="utf-8") as handle:
                instance_rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        self.assertEqual(len(raw_rows), 2)
        self.assertEqual(len(instance_rows), 1)
        self.assertEqual(len(summary_rows), 1)
        self.assertEqual(summary_rows[0]["pair_label"], "ils_vs_grasp")
        self.assertEqual(summary_rows[0]["budget_label"], "b120")
        self.assertEqual(summary_rows[0]["scenario"], "all")
        self.assertEqual(summary_rows[0]["first_better_runs"], "1")
        self.assertEqual(summary_rows[0]["second_better_runs"], "0")
        self.assertEqual(summary_rows[0]["tie_runs"], "1")
        self.assertEqual(summary_rows[0]["work_units_kind"], "solution_cost_calls")
        self.assertEqual(
            summary_rows[0]["evidence_label"],
            "new_variant_heuristic_result",
        )


def _write_minimal_availability_runs(path: Path) -> None:
    rows = [
        _exact_row(),
        _heuristic_row("ils", 0, 100),
        _heuristic_row("grasp_vnd", 0, 110),
        _heuristic_row("ils", 1, 90),
        _heuristic_row("grasp_vnd", 1, 90),
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _exact_row() -> dict[str, object]:
    row = _heuristic_row("exact_dp", "", 90)
    row.update(
        {
            "run": "",
            "seed": "",
            "states": 100,
            "evaluations": "",
            "budget_exhausted": "",
            "work_units_kind": "dp_states",
            "evidence_label": "new_variant_exact_result",
        }
    )
    return row


def _heuristic_row(algorithm: str, run: int | str, cost: float) -> dict[str, object]:
    exact_cost = 90
    return {
        "name": "Toy10n",
        "class": "noneuclidean",
        "path": "data/instances/noneuclidean/Toy10n.car",
        "scenario": "all",
        "scenario_source": "named",
        "description": "toy scenario",
        "cities": 10,
        "cars": 2,
        "restricted_city_count": 0,
        "available_pair_count": 20,
        "total_possible_pairs": 20,
        "availability_signature": "1:1,2",
        "algorithm": algorithm,
        "run": run,
        "seed": "" if run == "" else 123 + int(run),
        "cost": cost,
        "exact_cost": exact_cost,
        "gap_to_exact_percent": (cost - exact_cost) / exact_cost * 100,
        "all_available_exact_cost": exact_cost,
        "delta_vs_all_available_exact": cost - exact_cost,
        "gap_vs_all_available_percent": (cost - exact_cost) / exact_cost * 100,
        "states": "",
        "evaluations": 120 if algorithm != "exact_dp" else "",
        "elapsed_s": "0.001",
        "budget_exhausted": True if algorithm != "exact_dp" else "",
        "work_units_kind": "solution_cost_calls",
        "evidence_label": "new_variant_heuristic_result",
        "analysis_scope": "source_availability_scope",
        "status": "ok",
    }


if __name__ == "__main__":
    unittest.main()
