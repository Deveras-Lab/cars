from __future__ import annotations

import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]


class CityCarAvailabilitySegmentDiagnosticsTests(unittest.TestCase):
    def test_segment_diagnostics_protocol_preserves_diagnostic_boundary(self) -> None:
        protocol_path = (
            ROOT
            / "experiments"
            / "protocols"
            / "city_car_availability_grasp_pickup_lookahead_segment_diagnostics_v1.json"
        )
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label_after_execution"], "diagnostic_evidence")
        self.assertFalse(protocol["exact_reference_policy"]["skip_exact"])
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertEqual(protocol["validation_track"]["instances"], 6)
        self.assertEqual(protocol["budget"], 600)
        self.assertEqual(
            protocol["target_diagnostic_instances"],
            ["Colombia11n", "Peru13n", "BrasilRJ14n"],
        )
        self.assertIn("solution_segment_count", protocol["diagnostic_fields"])
        self.assertIn("--instance Colombia11n", protocol["recommended_segment_diagnostics_command"])
        self.assertIn(
            "Do not promote pickup lookahead",
            " ".join(protocol["exact_reference_policy"]["forbidden_claims"]),
        )
        self.assertTrue(all((ROOT / path).exists() for path in protocol["instance_paths"]))
        self.assertTrue(
            all((ROOT / path).exists() for path in protocol["outputs_after_execution"].values())
        )
        self.assertTrue((ROOT / protocol["execution_report"]).exists())

    def test_script_writes_paired_segment_diagnostics(self) -> None:
        with TemporaryDirectory() as directory:
            input_path = Path(directory) / "availability_runs.csv"
            paired_output = Path(directory) / "segment_paired.csv"
            summary_output = Path(directory) / "segment_summary.csv"
            _write_minimal_segment_runs(input_path)

            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/analyze_city_car_availability_segment_diagnostics.py",
                    "--input",
                    str(input_path),
                    "--pair",
                    "pickup_lookahead_vs_grasp:grasp_pickup_lookahead:grasp_vnd",
                    "--instance",
                    "Toy10n",
                    "--protocol-label",
                    "segment_diagnostics_test",
                    "--budget-label",
                    "b80",
                    "--evidence-label",
                    "diagnostic_evidence",
                    "--analysis-scope",
                    "segment_diagnostics_unit_test",
                    "--output",
                    str(paired_output),
                    "--summary-output",
                    str(summary_output),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("wrote 2 segment diagnostic paired rows", completed.stdout)
            with paired_output.open(newline="", encoding="utf-8") as handle:
                paired_rows = list(csv.DictReader(handle))
            with summary_output.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        self.assertEqual(len(paired_rows), 2)
        self.assertEqual(len(summary_rows), 1)
        self.assertEqual(paired_rows[0]["pair_label"], "pickup_lookahead_vs_grasp")
        self.assertEqual(paired_rows[0]["relation_for_first"], "worse")
        self.assertEqual(paired_rows[1]["relation_for_first"], "better")
        self.assertEqual(float(paired_rows[0]["delta_solution_segment_count_first_minus_second"]), 1.0)
        self.assertEqual(float(paired_rows[1]["delta_solution_segment_count_first_minus_second"]), 0.0)
        self.assertIn("1:2", paired_rows[0]["first_restricted_city_positions"])
        self.assertEqual(summary_rows[0]["first_better_runs"], "1")
        self.assertEqual(summary_rows[0]["second_better_runs"], "1")
        self.assertEqual(float(summary_rows[0]["mean_delta_cost_first_minus_second"]), 2.5)
        self.assertEqual(float(summary_rows[0]["mean_delta_solution_segment_count_first_minus_second"]), 0.5)
        self.assertEqual(summary_rows[0]["restricted_city_positions_differ_runs"], "0")
        self.assertEqual(summary_rows[0]["segment_start_signature_differ_runs"], "0")
        self.assertEqual(summary_rows[0]["evidence_label"], "diagnostic_evidence")


def _write_minimal_segment_runs(path: Path) -> None:
    rows = [
        _exact_row(),
        _heuristic_row(
            algorithm="grasp_pickup_lookahead",
            run=0,
            cost=100,
            segment_count=3,
            restricted_starts=2,
            restricted_ratio=2 / 3,
            mean_available=1.25,
            min_available=1,
            restricted_positions="1:2|4:5",
        ),
        _heuristic_row(
            algorithm="grasp_vnd",
            run=0,
            cost=90,
            segment_count=2,
            restricted_starts=1,
            restricted_ratio=0.5,
            mean_available=1.5,
            min_available=1,
            restricted_positions="1:2|4:5",
        ),
        _heuristic_row(
            algorithm="grasp_pickup_lookahead",
            run=1,
            cost=80,
            segment_count=2,
            restricted_starts=0,
            restricted_ratio=0.0,
            mean_available=2.0,
            min_available=2,
            restricted_positions="2:3",
        ),
        _heuristic_row(
            algorithm="grasp_vnd",
            run=1,
            cost=85,
            segment_count=2,
            restricted_starts=1,
            restricted_ratio=0.5,
            mean_available=1.5,
            min_available=1,
            restricted_positions="2:3",
        ),
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _exact_row() -> dict[str, object]:
    row = _heuristic_row(
        algorithm="exact_dp",
        run="",
        cost=80,
        segment_count="",
        restricted_starts="",
        restricted_ratio="",
        mean_available="",
        min_available="",
        restricted_positions="",
    )
    row.update(
        {
            "seed": "",
            "states": 100,
            "evaluations": "",
            "budget_exhausted": "",
            "work_units_kind": "dp_states",
            "evidence_label": "new_variant_exact_result",
        }
    )
    return row


def _heuristic_row(
    *,
    algorithm: str,
    run: int | str,
    cost: float,
    segment_count: int | str,
    restricted_starts: int | str,
    restricted_ratio: float | str,
    mean_available: float | str,
    min_available: int | str,
    restricted_positions: str,
) -> dict[str, object]:
    exact_cost = 80
    seed = "" if run == "" else 20260612 + int(run)
    return {
        "name": "Toy10n",
        "class": "noneuclidean",
        "path": "data/instances/noneuclidean/Toy10n.car",
        "scenario": "city_1_primary_only",
        "scenario_source": "named",
        "description": "toy scenario",
        "cities": 10,
        "cars": 2,
        "restricted_city_count": 2,
        "available_pair_count": 18,
        "total_possible_pairs": 20,
        "availability_signature": "1:1;2:1,2",
        "restricted_city_positions": restricted_positions,
        "solution_segment_count": segment_count,
        "segment_start_positions": "" if segment_count == "" else "0:1|3:4",
        "restricted_segment_start_count": restricted_starts,
        "restricted_segment_start_ratio": restricted_ratio,
        "min_available_cars_at_segment_start": min_available,
        "mean_available_cars_at_segment_start": mean_available,
        "segment_start_signature": "" if segment_count == "" else "0:1:car1:avail2:1,2",
        "segment_return_signature": "" if segment_count == "" else "3:4:returnable1",
        "algorithm": algorithm,
        "run": run,
        "seed": seed,
        "cost": cost,
        "exact_cost": exact_cost,
        "gap_to_exact_percent": (cost - exact_cost) / exact_cost * 100,
        "all_available_exact_cost": exact_cost,
        "delta_vs_all_available_exact": cost - exact_cost,
        "gap_vs_all_available_percent": (cost - exact_cost) / exact_cost * 100,
        "states": "",
        "evaluations": "" if algorithm == "exact_dp" else 80,
        "elapsed_s": "0.001",
        "budget_exhausted": "" if algorithm == "exact_dp" else True,
        "work_units_kind": "dp_states" if algorithm == "exact_dp" else "solution_cost_calls",
        "evidence_label": "new_variant_heuristic_result",
        "analysis_scope": "source_segment_scope",
        "status": "ok",
    }


if __name__ == "__main__":
    unittest.main()
