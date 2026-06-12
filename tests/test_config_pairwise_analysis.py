from __future__ import annotations

import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ConfigPairwiseAnalysisTests(unittest.TestCase):
    def test_script_writes_pairwise_outputs(self) -> None:
        with TemporaryDirectory() as directory:
            input_path = Path(directory) / "runs.csv"
            raw = Path(directory) / "paired.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            _write_minimal_runs(input_path)

            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/analyze_config_pairwise.py",
                    "--input",
                    str(input_path),
                    "--pair",
                    "a_vs_b:ils:a:ils:b",
                    "--protocol-label",
                    "pairwise_test",
                    "--evidence-label",
                    "diagnostic_evidence",
                    "--analysis-scope",
                    "pairwise_unit_test",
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
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        self.assertEqual(len(raw_rows), 2)
        self.assertEqual(len(summary_rows), 1)
        self.assertEqual(summary_rows[0]["first_better_runs"], "1")
        self.assertEqual(summary_rows[0]["second_better_runs"], "0")
        self.assertEqual(summary_rows[0]["tie_runs"], "1")
        self.assertEqual(summary_rows[0]["pair_label"], "a_vs_b")
        self.assertEqual(summary_rows[0]["work_units_kind"], "solution_cost_calls")


def _write_minimal_runs(path: Path) -> None:
    rows = [
        _row("a", 0, 100),
        _row("b", 0, 110),
        _row("a", 1, 90),
        _row("b", 1, 90),
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _row(config_label: str, run: int, cost: float) -> dict[str, object]:
    return {
        "protocol_label": "source_protocol",
        "algorithm": "ils",
        "config_label": config_label,
        "name": "Toy10n",
        "class": "noneuclidean",
        "path": "data/instances/noneuclidean/Toy10n.car",
        "cities": 10,
        "cars": 2,
        "run": run,
        "seed": 123 + run,
        "best_cost": cost,
        "exact_cost": 90,
        "gap_to_exact_percent": (cost - 90) / 90 * 100,
        "max_evaluations": 120,
        "evaluations": 120,
        "over_budget": False,
        "work_units_kind": "solution_cost_calls",
        "elapsed_s": "0.001",
        "status": "ok",
    }


if __name__ == "__main__":
    unittest.main()
