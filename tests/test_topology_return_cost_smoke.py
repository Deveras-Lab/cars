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

    def test_heuristic_protocol_preserves_smoke_boundaries(self) -> None:
        protocol_path = (
            ROOT
            / "experiments"
            / "protocols"
            / "topology_return_cost_heuristic_smoke_v1.json"
        )
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label_after_execution"], "new_variant_heuristic_result")
        self.assertEqual(protocol["scientific_framing"]["benchmark_status"], "original_local_benchmark")
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertEqual(protocol["validation_track"]["instances"], 3)
        self.assertEqual(protocol["validation_track"]["max_cities"], 12)
        self.assertEqual(protocol["runs_per_instance_scenario_heuristic"], 3)
        self.assertEqual(protocol["seed_base"], 20260612)
        self.assertEqual(protocol["budget"], 300)
        self.assertEqual(protocol["work_units_kind"], "solution_cost_calls")
        self.assertEqual(
            {heuristic["algorithm"] for heuristic in protocol["heuristics"]},
            {"grasp_vnd", "ils", "local_search"},
        )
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
            any("Do not select a final topology-return-cost baseline" in claim for claim in protocol["forbidden_claims"])
        )

    def test_b600_confirmation_protocol_preserves_variant_boundaries(self) -> None:
        protocol_path = (
            ROOT
            / "experiments"
            / "protocols"
            / "topology_return_cost_confirm_b600_v1.json"
        )
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label_after_execution"], "new_variant_heuristic_result")
        self.assertEqual(protocol["scientific_framing"]["benchmark_status"], "original_local_benchmark")
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertEqual(protocol["validation_track"]["instances"], 6)
        self.assertEqual(protocol["validation_track"]["max_cities"], 14)
        self.assertEqual(protocol["validation_track"]["max_states"], 25_000_000)
        self.assertEqual(protocol["runs_per_instance_scenario_heuristic"], 10)
        self.assertEqual(protocol["seed_base"], 20260612)
        self.assertEqual(protocol["budget"], 600)
        self.assertEqual(protocol["work_units_kind"], "solution_cost_calls")
        self.assertEqual(
            {heuristic["algorithm"] for heuristic in protocol["heuristics"]},
            {"grasp_vnd", "ils"},
        )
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
            any("Do not claim topology-specific heuristic adaptation" in claim for claim in protocol["forbidden_claims"])
        )

    def test_ils_return_cost_protocol_preserves_candidate_boundaries(self) -> None:
        protocol_path = (
            ROOT
            / "experiments"
            / "protocols"
            / "topology_return_cost_ils_return_cost_smoke_v1.json"
        )
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label_after_execution"], "new_variant_heuristic_result")
        self.assertEqual(protocol["scientific_framing"]["benchmark_status"], "original_local_benchmark")
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertEqual(protocol["validation_track"]["instances"], 3)
        self.assertEqual(protocol["validation_track"]["max_cities"], 12)
        self.assertEqual(protocol["runs_per_instance_scenario_heuristic"], 3)
        self.assertEqual(protocol["budget"], 600)
        self.assertEqual(protocol["work_units_kind"], "solution_cost_calls")
        self.assertEqual(
            {heuristic["algorithm"] for heuristic in protocol["heuristics"]},
            {"grasp_vnd", "ils", "ils_return_cost"},
        )
        candidate = [
            heuristic for heuristic in protocol["heuristics"]
            if heuristic["algorithm"] == "ils_return_cost"
        ][0]
        self.assertEqual(candidate["perturbation_profile"], "alns_return_cost_regret")
        self.assertEqual(candidate["operator_label"], "return_cost+regret")
        self.assertTrue(all((ROOT / path).exists() for path in protocol["instance_paths"]))
        self.assertTrue(all((ROOT / path).exists() for path in protocol["outputs_after_execution"].values()))
        self.assertTrue((ROOT / protocol["execution_report"]).exists())
        self.assertTrue(
            any("Do not promote ils_return_cost" in claim for claim in protocol["forbidden_claims"])
        )

    def test_ils_return_cost_confirmation_protocol_preserves_candidate_boundaries(self) -> None:
        protocol_path = (
            ROOT
            / "experiments"
            / "protocols"
            / "topology_return_cost_ils_return_cost_confirm_b600_v1.json"
        )
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label_after_execution"], "new_variant_heuristic_result")
        self.assertEqual(protocol["scientific_framing"]["benchmark_status"], "original_local_benchmark")
        self.assertEqual(protocol["scientific_framing"]["relationship_to_sbpo2025"], "reference_and_inspiration_only")
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertEqual(protocol["validation_track"]["instances"], 6)
        self.assertEqual(protocol["validation_track"]["max_cities"], 14)
        self.assertEqual(protocol["validation_track"]["max_states"], 25_000_000)
        self.assertEqual(protocol["runs_per_instance_scenario_heuristic"], 10)
        self.assertEqual(protocol["budget"], 600)
        self.assertEqual(protocol["work_units_kind"], "solution_cost_calls")
        self.assertEqual(
            {heuristic["algorithm"] for heuristic in protocol["heuristics"]},
            {"grasp_vnd", "ils", "ils_return_cost"},
        )
        candidate = [
            heuristic for heuristic in protocol["heuristics"]
            if heuristic["algorithm"] == "ils_return_cost"
        ][0]
        self.assertEqual(candidate["perturbation_profile"], "alns_return_cost_regret")
        self.assertEqual(candidate["operator_label"], "return_cost+regret")
        self.assertEqual(protocol["row_counts_after_execution"]["raw_rows"], 558)
        self.assertEqual(protocol["row_counts_after_execution"]["pairwise_rows"], 360)
        self.assertTrue(all((ROOT / path).exists() for path in protocol["instance_paths"]))
        self.assertTrue(all((ROOT / path).exists() for path in protocol["outputs_after_execution"].values()))
        self.assertTrue((ROOT / protocol["execution_report"]).exists())
        self.assertTrue(
            any("global CaRS baseline" in claim for claim in protocol["forbidden_claims"])
        )

    def test_ils_return_cost_budget_sensitivity_protocol_preserves_boundaries(self) -> None:
        protocol_path = (
            ROOT
            / "experiments"
            / "protocols"
            / "topology_return_cost_ils_return_cost_budget_sensitivity_v1.json"
        )
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label_after_execution"], "new_variant_heuristic_result")
        self.assertEqual(protocol["scientific_framing"]["benchmark_status"], "original_local_benchmark")
        self.assertEqual(protocol["scientific_framing"]["relationship_to_sbpo2025"], "reference_and_inspiration_only")
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertEqual(protocol["validation_track"]["instances"], 6)
        self.assertEqual(protocol["validation_track"]["max_cities"], 14)
        self.assertEqual(protocol["validation_track"]["max_states"], 25_000_000)
        self.assertEqual(protocol["runs_per_instance_scenario_heuristic"], 10)
        self.assertEqual(protocol["budgets"], [600, 1200])
        self.assertEqual(protocol["work_units_kind"], "solution_cost_calls")
        self.assertIn("not equal consumed", protocol["equal_cap_note"])
        self.assertEqual(
            {heuristic["algorithm"] for heuristic in protocol["heuristics"]},
            {"grasp_vnd", "ils", "ils_return_cost"},
        )
        self.assertEqual(protocol["row_counts_after_execution"]["b600"]["raw_rows"], 558)
        self.assertEqual(protocol["row_counts_after_execution"]["b600"]["pairwise_rows"], 360)
        self.assertEqual(protocol["row_counts_after_execution"]["b1200"]["raw_rows"], 558)
        self.assertEqual(protocol["row_counts_after_execution"]["b1200"]["pairwise_rows"], 360)
        self.assertLess(
            protocol["result_digest"]["b1200"]["base_return_table"]["ils_return_cost_mean_gap_percent"],
            protocol["result_digest"]["b1200"]["base_return_table"]["grasp_vnd_mean_gap_percent"],
        )
        self.assertTrue(all((ROOT / path).exists() for path in protocol["instance_paths"]))
        for budget_outputs in protocol["outputs_after_execution"].values():
            self.assertTrue(all((ROOT / path).exists() for path in budget_outputs.values()))
        self.assertTrue((ROOT / protocol["execution_report"]).exists())
        self.assertTrue(
            any("global CaRS baseline" in claim for claim in protocol["forbidden_claims"])
        )
        self.assertTrue(
            any("equal hard caps" in claim for claim in protocol["forbidden_claims"])
        )

    def test_route_return_mix_protocol_preserves_mixed_result_boundaries(self) -> None:
        protocol_path = (
            ROOT
            / "experiments"
            / "protocols"
            / "topology_return_cost_route_return_mix_v1.json"
        )
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label_after_execution"], "new_variant_heuristic_result")
        self.assertEqual(protocol["scientific_framing"]["benchmark_status"], "original_local_benchmark")
        self.assertEqual(protocol["scientific_framing"]["relationship_to_sbpo2025"], "reference_and_inspiration_only")
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertEqual(protocol["validation_track"]["instances"], 6)
        self.assertEqual(protocol["validation_track"]["max_cities"], 14)
        self.assertEqual(protocol["validation_track"]["max_states"], 25_000_000)
        self.assertEqual(protocol["runs_per_instance_scenario_heuristic"], 10)
        self.assertEqual(protocol["budgets"], [600, 1200])
        self.assertEqual(protocol["work_units_kind"], "solution_cost_calls")
        self.assertEqual(
            {heuristic["algorithm"] for heuristic in protocol["heuristics"]},
            {"grasp_vnd", "ils", "ils_return_cost", "ils_route_return_mix"},
        )
        candidate = [
            heuristic for heuristic in protocol["heuristics"]
            if heuristic["algorithm"] == "ils_route_return_mix"
        ][0]
        self.assertEqual(candidate["perturbation_profile"], "alns_route_return_mix")
        self.assertEqual(candidate["operator_labels"], ["return_cost+regret", "route_block+regret"])
        self.assertEqual(protocol["row_counts_after_execution"]["b600"]["raw_rows"], 738)
        self.assertEqual(protocol["row_counts_after_execution"]["b600"]["pairwise_rows"], 540)
        self.assertEqual(protocol["row_counts_after_execution"]["b1200"]["raw_rows"], 738)
        self.assertEqual(protocol["row_counts_after_execution"]["b1200"]["pairwise_rows"], 540)
        self.assertLess(
            protocol["result_digest"]["b1200"]["penalize_smoke_witness_returns"][
                "ils_route_return_mix_mean_gap_percent"
            ],
            protocol["result_digest"]["b1200"]["penalize_smoke_witness_returns"][
                "grasp_vnd_mean_gap_percent"
            ],
        )
        self.assertTrue(all((ROOT / path).exists() for path in protocol["instance_paths"]))
        for budget_outputs in protocol["outputs_after_execution"].values():
            self.assertTrue(all((ROOT / path).exists() for path in budget_outputs.values()))
        self.assertTrue((ROOT / protocol["execution_report"]).exists())
        self.assertTrue(
            any("Do not promote ils_route_return_mix" in claim for claim in protocol["forbidden_claims"])
        )
        self.assertTrue(
            any("Do not replace ils_return_cost" in claim for claim in protocol["forbidden_claims"])
        )

    def test_runner_writes_exact_and_heuristic_rows(self) -> None:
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
                    "--heuristic",
                    "local_search",
                    "--heuristic-runs",
                    "1",
                    "--heuristic-budget",
                    "80",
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

        self.assertEqual(len(rows), 6)
        self.assertEqual({row["algorithm"] for row in rows}, {"exact_dp", "local_search"})
        self.assertEqual({row["class"] for row in rows}, {"noneuclidean"})
        self.assertEqual(
            {row["evidence_label"] for row in rows if row["algorithm"] == "exact_dp"},
            {"new_variant_exact_result"},
        )
        self.assertEqual(
            {row["evidence_label"] for row in rows if row["algorithm"] == "local_search"},
            {"new_variant_heuristic_result"},
        )
        self.assertTrue(all(row["scenario"] == row["config_label"] for row in rows))
        self.assertTrue(all(row["solution_tour"] for row in rows))
        self.assertTrue(all(row["work_units_kind"] == "dp_states" for row in rows if row["algorithm"] == "exact_dp"))
        self.assertTrue(
            all(row["work_units_kind"] == "solution_cost_calls" for row in rows if row["algorithm"] == "local_search")
        )
        self.assertTrue(
            all(row["max_evaluations"] == "80" for row in rows if row["algorithm"] == "local_search")
        )
        self.assertTrue(
            all(row["over_budget"] == "False" for row in rows if row["algorithm"] == "local_search")
        )
        self.assertTrue(all(row["over_budget"] == "" for row in rows if row["algorithm"] == "exact_dp"))
        self.assertEqual(len(summary_rows), 6)
        self.assertEqual({row["algorithm"] for row in summary_rows}, {"exact_dp", "local_search"})
        self.assertTrue(
            all(row["over_budget_runs"] == "0" for row in summary_rows if row["algorithm"] == "local_search")
        )

    def test_runner_accepts_return_cost_ils_as_topology_aware_candidate(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "topology_return_cost_ils_return_cost.csv"
            summary = Path(directory) / "topology_return_cost_ils_return_cost_summary.csv"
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
                    "--heuristic",
                    "ils_return_cost",
                    "--heuristic-runs",
                    "1",
                    "--heuristic-budget",
                    "300",
                    "--ils-iterations",
                    "3",
                    "--ils-initialization",
                    "random",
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

        self.assertEqual(len(rows), 6)
        self.assertEqual({row["algorithm"] for row in rows}, {"exact_dp", "ils_return_cost"})
        candidate_rows = [row for row in rows if row["algorithm"] == "ils_return_cost"]
        self.assertEqual(len(candidate_rows), 3)
        self.assertTrue(
            all("perturbation_profile=alns_return_cost_regret" in row["parameter_signature"] for row in candidate_rows)
        )
        self.assertTrue(
            all("return_cost+regret" in row["perturbation_operator_counts"] for row in candidate_rows)
        )
        self.assertTrue(all(int(row["evaluations"]) <= 300 for row in candidate_rows))
        candidate_summary = [row for row in summary_rows if row["algorithm"] == "ils_return_cost"]
        self.assertEqual(len(candidate_summary), 3)
        self.assertTrue(
            all("return_cost+regret" in row["perturbation_operator_counts"] for row in candidate_summary)
        )

    def test_runner_accepts_route_return_mix_as_topology_candidate(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "topology_return_cost_route_return_mix.csv"
            summary = Path(directory) / "topology_return_cost_route_return_mix_summary.csv"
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
                    "--heuristic",
                    "ils_route_return_mix",
                    "--heuristic-runs",
                    "1",
                    "--heuristic-budget",
                    "300",
                    "--ils-iterations",
                    "3",
                    "--ils-initialization",
                    "random",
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

        self.assertEqual(len(rows), 6)
        self.assertEqual({row["algorithm"] for row in rows}, {"exact_dp", "ils_route_return_mix"})
        candidate_rows = [row for row in rows if row["algorithm"] == "ils_route_return_mix"]
        self.assertEqual(len(candidate_rows), 3)
        self.assertTrue(
            all("perturbation_profile=alns_route_return_mix" in row["parameter_signature"] for row in candidate_rows)
        )
        self.assertTrue(
            all("return_cost+regret" in row["perturbation_operator_counts"] for row in candidate_rows)
        )
        self.assertTrue(
            all("route_block+regret" in row["perturbation_operator_counts"] for row in candidate_rows)
        )
        self.assertTrue(all(int(row["evaluations"]) <= 300 for row in candidate_rows))
        candidate_summary = [row for row in summary_rows if row["algorithm"] == "ils_route_return_mix"]
        self.assertEqual(len(candidate_summary), 3)
        self.assertTrue(
            all("return_cost+regret" in row["perturbation_operator_counts"] for row in candidate_summary)
        )
        self.assertTrue(
            all("route_block+regret" in row["perturbation_operator_counts"] for row in candidate_summary)
        )


if __name__ == "__main__":
    unittest.main()
