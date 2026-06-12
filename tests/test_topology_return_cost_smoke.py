from __future__ import annotations

import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class TopologyReturnCostSmokeScriptTests(unittest.TestCase):
    def test_protocol_preserves_original_benchmark_boundaries(self) -> None:
        protocol_path = ROOT / "experiments" / "protocols" / "topology_return_cost_smoke_v1.json"
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label_after_execution"], "new_variant_exact_result")
        self.assertEqual(protocol["scientific_framing"]["benchmark_status"], "original_local_benchmark")
        self.assertEqual(protocol["scientific_framing"]["relationship_to_sbpo2025"], "reference_and_inspiration_only")
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertEqual(protocol["validation_track"]["instances"], 3)
        self.assertEqual(protocol["validation_track"]["max_cities"], 12)
        self.assertIn("excluded", protocol["validation_track"]["euclidean_status"])
        self.assertEqual(protocol["work_units_kind"], "dp_states")
        self.assertEqual(
            set(protocol["scenarios"]),
            {
                "base_return_table",
                "penalize_car1_city1_to_city2_return",
                "penalize_smoke_witness_returns",
            },
        )
        self.assertTrue(all((ROOT / path).exists() for path in protocol["instance_paths"]))
        self.assertTrue(all((ROOT / path).exists() for path in protocol["outputs_after_execution"].values()))
        self.assertTrue((ROOT / protocol["execution_report"]).exists())
        self.assertTrue(
            any("Do not claim topology-return-cost results reproduce" in claim for claim in protocol["forbidden_claims"])
        )

    def test_runner_writes_exact_rows(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "topology_return_cost.csv"
            summary = Path(directory) / "topology_return_cost_summary.csv"
            subprocess.run(
                [
                    sys.executable,
                    "scripts/run_topology_return_cost_smoke.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--max-cities",
                    "12",
                    "--max-states",
                    "2000000",
                    "--output",
                    str(output),
                    "--summary-output",
                    str(summary),
                ],
                cwd=ROOT,
                check=True,
            )

            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 3)
        self.assertEqual({row["algorithm"] for row in rows}, {"exact_dp"})
        self.assertEqual({row["class"] for row in rows}, {"noneuclidean"})
        self.assertEqual({row["evidence_label"] for row in rows}, {"new_variant_exact_result"})
        self.assertTrue(all(row["scenario"] == row["config_label"] for row in rows))
        self.assertTrue(all(row["solution_tour"] for row in rows))
        self.assertTrue(all(row["work_units_kind"] == "dp_states" for row in rows))
        self.assertEqual(len(summary_rows), 3)
        self.assertEqual({row["algorithm"] for row in summary_rows}, {"exact_dp"})


if __name__ == "__main__":
    unittest.main()
