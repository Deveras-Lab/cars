from __future__ import annotations

import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class EqualBudgetPairwiseAnalysisScriptTests(unittest.TestCase):
    def test_script_writes_paired_run_instance_and_summary_rows(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            paired = Path(directory) / "paired.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            _write_fixture(raw)

            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/analyze_equal_budget_replication.py",
                    "--input",
                    str(raw),
                    "--output",
                    str(paired),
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

            self.assertIn("wrote 4 paired run rows", completed.stdout)
            self.assertIn("wrote 2 paired instance rows", completed.stdout)
            self.assertIn("wrote 1 paired summary rows", completed.stdout)
            paired_rows = _read_csv(paired)
            instance_rows = _read_csv(by_instance)
            summary_rows = _read_csv(summary)

        self.assertEqual(len(paired_rows), 4)
        self.assertEqual({row["relation_for_baseline"] for row in paired_rows}, {"better", "worse"})
        self.assertTrue(all(row["evidence_label"] == "new_heuristic_result" for row in paired_rows))
        self.assertTrue(all(row["analysis_scope"] == "equal_budget_pairwise_analysis" for row in paired_rows))
        self.assertEqual(len(instance_rows), 2)
        self.assertEqual(len(summary_rows), 1)
        summary = summary_rows[0]
        self.assertEqual(summary["paired_runs"], "4")
        self.assertEqual(summary["baseline_better_runs"], "3")
        self.assertEqual(summary["candidate_better_runs"], "1")
        self.assertEqual(summary["tie_runs"], "0")
        self.assertAlmostEqual(float(summary["two_sided_sign_test_p"]), 0.625)


def _write_fixture(path: Path) -> None:
    header = [
        "protocol_label",
        "algorithm",
        "config_label",
        "name",
        "class",
        "path",
        "cities",
        "cars",
        "run",
        "seed",
        "best_cost",
        "exact_cost",
        "gap_to_exact_percent",
        "max_evaluations",
        "evaluations",
        "over_budget",
        "work_units_kind",
        "elapsed_s",
        "evidence_label",
        "analysis_scope",
        "status",
    ]
    rows = []
    for name, exact, pairs in (
        ("A", 100.0, [(100.0, 110.0), (112.0, 109.0)]),
        ("B", 200.0, [(205.0, 215.0), (210.0, 220.0)]),
    ):
        for run, (baseline_cost, candidate_cost) in enumerate(pairs):
            seed = 9000 + run
            rows.append(
                _row(name, run, seed, "grasp_vnd", "grasp_rcl2_lsp1", baseline_cost, exact)
            )
            rows.append(_row(name, run, seed, "memetic", "memetic_p20_lp1", candidate_cost, exact))
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=header)
        writer.writeheader()
        writer.writerows(rows)


def _row(
    name: str,
    run: int,
    seed: int,
    algorithm: str,
    config: str,
    cost: float,
    exact: float,
) -> dict[str, object]:
    return {
        "protocol_label": "fixture",
        "algorithm": algorithm,
        "config_label": config,
        "name": name,
        "class": "noneuclidean",
        "path": f"{name}.car",
        "cities": 3,
        "cars": 2,
        "run": run,
        "seed": seed,
        "best_cost": cost,
        "exact_cost": exact,
        "gap_to_exact_percent": 100.0 * (cost - exact) / exact,
        "max_evaluations": 100,
        "evaluations": 100,
        "over_budget": False,
        "work_units_kind": "solution_cost_calls",
        "elapsed_s": 0.01,
        "evidence_label": "new_heuristic_result",
        "analysis_scope": "equal_budget_replication",
        "status": "ok",
    }


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


if __name__ == "__main__":
    unittest.main()
