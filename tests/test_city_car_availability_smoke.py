from __future__ import annotations

import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CityCarAvailabilitySmokeScriptTests(unittest.TestCase):
    def test_paired_protocol_preserves_reproducibility_boundaries(self) -> None:
        protocol_path = ROOT / "experiments" / "protocols" / "city_car_availability_paired_v1.json"
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label_after_execution"], "new_variant_heuristic_result")
        self.assertEqual(
            protocol["execution_reports"],
            [
                "docs/reproducibility/city-car-availability-paired-b600-report.md",
                "docs/reproducibility/city-car-availability-paired-b1200-report.md",
            ],
        )
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertIn("excluded", protocol["validation_track"]["euclidean_status"])
        self.assertEqual(protocol["work_units_kind"], "solution_cost_calls")
        self.assertEqual(protocol["budgets"], [600, 1200])
        self.assertEqual(protocol["runs_per_instance_scenario_heuristic"], 10)
        self.assertIn("all", protocol["scenarios"])
        self.assertIn("paper_odd_primary_only", protocol["scenarios"])
        self.assertIn(
            "memetic",
            {heuristic["algorithm"] for heuristic in protocol["heuristics"]},
        )
        self.assertTrue(
            all("--heuristic memetic" in command["command"] for command in protocol["recommended_commands"])
        )
        self.assertTrue(
            all("memetic" in command["command"] for command in protocol["recommended_pairwise_commands"])
        )
        self.assertTrue(
            all((ROOT / path).exists() for path in protocol["instance_paths"])
        )
        self.assertTrue(
            all(
                command["command"].startswith("python scripts/run_city_car_availability_smoke.py")
                for command in protocol["recommended_commands"]
            )
        )
        self.assertTrue(
            all(
                "experiments/runs/city_car_availability_paired_" in output["raw_runs"]
                for output in protocol["outputs_after_execution"]
            )
        )

    def test_full29_heuristic_only_protocol_preserves_missing_exact_boundary(self) -> None:
        protocol_path = (
            ROOT / "experiments" / "protocols" / "city_car_availability_full29_heuristic_only_v1.json"
        )
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["executed_budgets"], [1200, 2400])
        self.assertEqual(protocol["pending_budgets"], [])
        self.assertEqual(
            protocol["execution_reports"],
            [
                "docs/reproducibility/city-car-availability-full29-heuristic-only-b1200-report.md",
                "docs/reproducibility/city-car-availability-full29-heuristic-only-b2400-report.md",
            ],
        )
        self.assertEqual(
            protocol["evidence_label_after_execution"],
            "new_variant_heuristic_result_without_exact_reference",
        )
        self.assertTrue(protocol["exact_reference_policy"]["skip_exact"])
        self.assertTrue(
            any(
                "Do not report gap to exact" in claim
                for claim in protocol["exact_reference_policy"]["forbidden_claims"]
            )
        )
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertEqual(protocol["validation_track"]["instances"], 29)
        self.assertEqual(protocol["validation_track"]["max_cities"], 17)
        self.assertEqual(protocol["budgets"], [1200, 2400])
        self.assertEqual(
            {heuristic["algorithm"] for heuristic in protocol["heuristics"]},
            {"grasp_vnd", "ils"},
        )
        self.assertTrue(all((ROOT / path).exists() for path in protocol["instance_paths"]))
        self.assertTrue(all("--skip-exact" in command["command"] for command in protocol["recommended_commands"]))
        self.assertTrue(
            all(
                "new_variant_heuristic_result_without_exact_reference" in command["command"]
                for command in protocol["recommended_pairwise_commands"]
            )
        )

    def test_exact_anchor_budget_sensitivity_protocol_preserves_exact_boundary(self) -> None:
        protocol_path = (
            ROOT
            / "experiments"
            / "protocols"
            / "city_car_availability_exact_anchor_budget_sensitivity_v1.json"
        )
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label_after_execution"], "new_variant_heuristic_result")
        self.assertFalse(protocol["exact_reference_policy"]["skip_exact"])
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertEqual(protocol["validation_track"]["instances"], 6)
        self.assertEqual(protocol["validation_track"]["max_cities"], 14)
        self.assertEqual(protocol["scenario_config"], "experiments/protocols/city_car_availability_dynamic_v1.json")
        self.assertEqual(
            protocol["scenarios"],
            ["all", "even_primary_only", "last_city_primary_only"],
        )
        self.assertEqual(protocol["budget"], 2400)
        self.assertEqual(
            {heuristic["algorithm"] for heuristic in protocol["heuristics"]},
            {"grasp_vnd", "ils"},
        )
        self.assertTrue(all((ROOT / path).exists() for path in protocol["instance_paths"]))
        self.assertNotIn("--skip-exact", protocol["recommended_command"])
        self.assertIn("--scenarios all", protocol["recommended_command"])
        self.assertIn("--scenario-config experiments/protocols/city_car_availability_dynamic_v1.json", protocol["recommended_command"])
        self.assertIn("ils_vs_grasp:ils:grasp_vnd", protocol["recommended_pairwise_command"])
        self.assertTrue(
            all(
                (ROOT / output[key]).exists()
                for output in protocol["outputs_after_execution"]
                for key in ("raw_runs", "summary", "pairwise", "pairwise_by_instance", "pairwise_summary")
            )
        )

    def test_ils_route_dp_smoke_protocol_preserves_diagnostic_boundary(self) -> None:
        protocol_path = (
            ROOT
            / "experiments"
            / "protocols"
            / "city_car_availability_ils_route_dp_smoke_v1.json"
        )
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label_after_execution"], "new_variant_heuristic_result")
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertEqual(protocol["validation_track"]["instances"], 3)
        self.assertEqual(protocol["budget"], 600)
        self.assertEqual(
            {heuristic["algorithm"] for heuristic in protocol["heuristics"]},
            {"ils", "ils_route_dp"},
        )
        self.assertIn("--heuristic ils_route_dp", protocol["recommended_command"])
        self.assertIn("route_dp_vs_default:ils_route_dp:ils", protocol["recommended_pairwise_command"])
        self.assertTrue(all((ROOT / path).exists() for path in protocol["instance_paths"]))
        self.assertTrue(
            all(
                (ROOT / output[key]).exists()
                for output in protocol["outputs_after_execution"]
                for key in ("raw_runs", "summary", "pairwise", "pairwise_by_instance", "pairwise_summary")
            )
        )

    def test_grasp_pickup_lookahead_smoke_protocol_preserves_diagnostic_boundary(self) -> None:
        protocol_path = (
            ROOT
            / "experiments"
            / "protocols"
            / "city_car_availability_grasp_pickup_lookahead_smoke_v1.json"
        )
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label_after_execution"], "new_variant_heuristic_result")
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertEqual(protocol["validation_track"]["instances"], 3)
        self.assertEqual(protocol["budget"], 600)
        self.assertEqual(
            {heuristic["algorithm"] for heuristic in protocol["heuristics"]},
            {"grasp_vnd", "grasp_pickup_lookahead"},
        )
        lookahead = [
            heuristic
            for heuristic in protocol["heuristics"]
            if heuristic["algorithm"] == "grasp_pickup_lookahead"
        ][0]
        self.assertEqual(
            lookahead["parameters"]["grasp_construction_profile"],
            "pickup_lookahead",
        )
        self.assertIn("--heuristic grasp_pickup_lookahead", protocol["recommended_command"])
        self.assertIn(
            "pickup_lookahead_vs_grasp:grasp_pickup_lookahead:grasp_vnd",
            protocol["recommended_pairwise_command"],
        )
        self.assertTrue(all((ROOT / path).exists() for path in protocol["instance_paths"]))
        self.assertTrue(
            all(
                (ROOT / output[key]).exists()
                for output in protocol["outputs_after_execution"]
                for key in ("raw_runs", "summary", "pairwise", "pairwise_by_instance", "pairwise_summary")
            )
        )

    def test_grasp_pickup_lookahead_confirmation_protocol_preserves_exact_boundary(self) -> None:
        protocol_path = (
            ROOT
            / "experiments"
            / "protocols"
            / "city_car_availability_grasp_pickup_lookahead_confirm_v1.json"
        )
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label_after_execution"], "new_variant_heuristic_result")
        self.assertFalse(protocol["exact_reference_policy"]["skip_exact"])
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertEqual(protocol["validation_track"]["instances"], 6)
        self.assertEqual(protocol["validation_track"]["max_cities"], 14)
        self.assertEqual(protocol["budget"], 600)
        self.assertEqual(
            {heuristic["algorithm"] for heuristic in protocol["heuristics"]},
            {"grasp_vnd", "grasp_pickup_lookahead"},
        )
        self.assertIn(
            "Do not promote pickup lookahead",
            " ".join(protocol["exact_reference_policy"]["forbidden_claims"]),
        )
        self.assertIn("--heuristic grasp_pickup_lookahead", protocol["recommended_command"])
        self.assertIn(
            "pickup_lookahead_vs_grasp:grasp_pickup_lookahead:grasp_vnd",
            protocol["recommended_pairwise_command"],
        )
        self.assertTrue(all((ROOT / path).exists() for path in protocol["instance_paths"]))
        self.assertTrue(
            all(
                (ROOT / output[key]).exists()
                for output in protocol["outputs_after_execution"]
                for key in ("raw_runs", "summary", "pairwise", "pairwise_by_instance", "pairwise_summary")
            )
        )

    def test_grasp_segment_boundary_smoke_protocol_preserves_diagnostic_boundary(self) -> None:
        protocol_path = (
            ROOT
            / "experiments"
            / "protocols"
            / "city_car_availability_grasp_segment_boundary_smoke_v1.json"
        )
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label_after_execution"], "new_variant_heuristic_result")
        self.assertEqual(protocol["structural_evidence_label"], "diagnostic_evidence")
        self.assertFalse(protocol["exact_reference_policy"]["skip_exact"])
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertEqual(protocol["validation_track"]["instances"], 3)
        self.assertEqual(protocol["validation_track"]["max_cities"], 12)
        self.assertEqual(protocol["budget"], 600)
        self.assertEqual(
            {heuristic["algorithm"] for heuristic in protocol["heuristics"]},
            {"grasp_vnd", "grasp_segment_boundary"},
        )
        segment_boundary = [
            heuristic
            for heuristic in protocol["heuristics"]
            if heuristic["algorithm"] == "grasp_segment_boundary"
        ][0]
        self.assertEqual(
            segment_boundary["parameters"]["grasp_construction_profile"],
            "segment_boundary",
        )
        self.assertIn(
            "Do not promote grasp_segment_boundary",
            " ".join(protocol["exact_reference_policy"]["forbidden_claims"]),
        )
        self.assertIn("--heuristic grasp_segment_boundary", protocol["recommended_command"])
        self.assertIn(
            "segment_boundary_vs_grasp:grasp_segment_boundary:grasp_vnd",
            protocol["recommended_pairwise_command"],
        )
        self.assertTrue(all((ROOT / path).exists() for path in protocol["instance_paths"]))
        self.assertTrue(
            all((ROOT / path).exists() for path in protocol["outputs_after_execution"].values())
        )
        self.assertTrue((ROOT / protocol["execution_report"]).exists())

    def test_grasp_construction_gate_protocol_preserves_promotion_boundaries(self) -> None:
        protocol_path = (
            ROOT
            / "experiments"
            / "protocols"
            / "city_car_availability_grasp_construction_gate_v1.json"
        )
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["status"], "active")
        self.assertEqual(protocol["evidence_label"], "diagnostic_evidence")
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertIn("excluded", protocol["validation_track"]["euclidean_status"])
        self.assertEqual(protocol["baseline_control"]["algorithm"], "grasp_vnd")
        self.assertEqual(
            protocol["gate_scenarios"],
            ["all", "even_primary_only", "last_city_primary_only"],
        )
        self.assertEqual(protocol["work_units_kind"], "solution_cost_calls")
        self.assertFalse(protocol["smoke_gate"]["exact_reference_policy"]["skip_exact"])
        self.assertEqual(protocol["smoke_gate"]["runs_per_instance_scenario_heuristic"], 3)
        self.assertEqual(protocol["confirmation_gate"]["runs_per_instance_scenario_heuristic"], 10)
        self.assertTrue(protocol["confirmation_gate"]["required_before_full29"])
        self.assertTrue(protocol["full29_policy"]["allowed_only_after_confirmation_gate_passes"])
        self.assertTrue(protocol["full29_policy"]["skip_exact_required"])

        phase_names = {phase["name"] for phase in protocol["required_phases"]}
        self.assertTrue(
            {
                "unit_semantics",
                "runner_label",
                "three_instance_smoke",
                "six_instance_confirmation",
                "full29_heuristic_only",
            }.issubset(phase_names)
        )
        criteria = " ".join(protocol["smoke_gate"]["promotion_criteria"])
        self.assertIn("neither restricted scenario", criteria)
        self.assertIn("segment diagnostics", criteria)

        statuses = {
            candidate["algorithm"]: candidate["status"]
            for candidate in protocol["current_candidate_status"]
        }
        self.assertEqual(statuses["grasp_pickup_lookahead"], "failed_six_instance_confirmation")
        self.assertEqual(statuses["grasp_segment_boundary"], "held_after_three_instance_smoke")

        forbidden_claims = " ".join(
            protocol["forbidden_claims"] + protocol["full29_policy"]["forbidden_claims"]
        )
        self.assertIn("Do not promote grasp_pickup_lookahead", forbidden_claims)
        self.assertIn("Do not promote grasp_segment_boundary", forbidden_claims)
        self.assertIn("Do not report exact gaps from full29", forbidden_claims)

        path_fields = [
            protocol["scenario_config"],
            protocol["report"],
            *protocol["smoke_gate"]["instance_paths"],
            *protocol["confirmation_gate"]["instance_paths"],
        ]
        candidate_reports = [
            report
            for candidate in protocol["current_candidate_status"]
            for report in candidate["evidence_reports"]
        ]
        self.assertTrue(all((ROOT / path).exists() for path in path_fields + candidate_reports))

    def test_script_loads_config_and_runs_exact_smoke(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "city_car_availability.csv"
            summary_output = Path(directory) / "city_car_availability_summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_city_car_availability_smoke.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--scenarios",
                    "all",
                    "--scenario-config",
                    "experiments/protocols/city_car_availability_dynamic_v1.json",
                    "--analysis-scope",
                    "city_car_availability_test_scope",
                    "--output",
                    str(output),
                    "--summary-output",
                    str(summary_output),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("wrote 3 rows", completed.stdout)
            self.assertIn("wrote 3 summary rows", completed.stdout)
            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            with summary_output.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 3)
        self.assertEqual(len(summary_rows), 3)
        self.assertEqual({row["algorithm"] for row in rows}, {"exact_dp"})
        self.assertEqual(
            {row["scenario"] for row in rows},
            {"all", "even_primary_only", "last_city_primary_only"},
        )
        self.assertTrue(all(row["class"] == "noneuclidean" for row in rows))
        self.assertTrue(
            all(row["evidence_label"] == "new_variant_exact_result" for row in rows)
        )
        self.assertTrue(
            all(row["analysis_scope"] == "city_car_availability_test_scope" for row in rows)
        )
        self.assertTrue(
            all(row["analysis_scope"] == "city_car_availability_test_scope" for row in summary_rows)
        )
        self.assertTrue(all(float(row["delta_vs_all_available_exact"]) >= 0 for row in rows))
        self.assertEqual(
            [row for row in rows if row["scenario"] == "all"][0]["delta_vs_all_available_exact"],
            "0.0",
        )
        self.assertTrue(all(row["solution_segment_count"] == "" for row in rows))
        self.assertTrue(all(row["segment_start_signature"] == "" for row in rows))
        self.assertTrue(all(row["segment_return_signature"] == "" for row in rows))
        restricted_rows = [row for row in rows if row["scenario"] != "all"]
        self.assertTrue(all(int(row["restricted_city_count"]) > 0 for row in restricted_rows))
        self.assertTrue(all(row["availability_signature"] for row in rows))

    def test_script_runs_hard_budget_heuristic_smoke(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "city_car_availability_heuristic.csv"
            summary_output = Path(directory) / "city_car_availability_heuristic_summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_city_car_availability_smoke.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--scenarios",
                    "all",
                    "city_1_primary_only",
                    "--heuristic",
                    "all",
                    "--heuristic-runs",
                    "1",
                    "--heuristic-budget",
                    "120",
                    "--grasp-iterations",
                    "2",
                    "--ils-iterations",
                    "2",
                    "--local-search-passes",
                    "1",
                    "--analysis-scope",
                    "city_car_availability_heuristic_test_scope",
                    "--output",
                    str(output),
                    "--summary-output",
                    str(summary_output),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("wrote 8 rows", completed.stdout)
            self.assertIn("wrote 8 summary rows", completed.stdout)
            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            with summary_output.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 8)
        self.assertEqual(len(summary_rows), 8)
        self.assertEqual(
            {row["algorithm"] for row in rows},
            {"exact_dp", "grasp_vnd", "ils", "local_search"},
        )
        heuristic_rows = [row for row in rows if row["algorithm"] != "exact_dp"]
        exact_rows = [row for row in rows if row["algorithm"] == "exact_dp"]
        self.assertTrue(
            all(row["evidence_label"] == "new_variant_heuristic_result" for row in heuristic_rows)
        )
        self.assertTrue(all(int(row["evaluations"]) <= 120 for row in heuristic_rows))
        self.assertTrue(all(row["max_evaluations"] == "120" for row in heuristic_rows))
        self.assertTrue(all(row["over_budget"] == "False" for row in heuristic_rows))
        self.assertTrue(all(row["max_evaluations"] == "" for row in exact_rows))
        self.assertTrue(all(row["over_budget"] == "" for row in exact_rows))
        self.assertTrue(all(row["gap_to_exact_percent"] != "" for row in rows))
        self.assertTrue(all(row["solution_segment_count"] == "" for row in exact_rows))
        self.assertTrue(all(int(row["solution_segment_count"]) >= 1 for row in heuristic_rows))
        self.assertTrue(all(row["segment_start_positions"] for row in heuristic_rows))
        self.assertTrue(all(row["segment_start_signature"] for row in heuristic_rows))
        self.assertTrue(all(row["segment_return_signature"] for row in heuristic_rows))
        restricted_heuristic_rows = [
            row for row in heuristic_rows if row["scenario"] == "city_1_primary_only"
        ]
        self.assertTrue(
            all("1" in row["restricted_city_positions"] for row in restricted_heuristic_rows)
        )
        self.assertTrue(
            all(row["restricted_segment_start_count"] != "" for row in restricted_heuristic_rows)
        )
        heuristic_summary_rows = [row for row in summary_rows if row["algorithm"] != "exact_dp"]
        self.assertTrue(all(row["max_evaluations"] == "120" for row in heuristic_summary_rows))
        self.assertTrue(all(row["over_budget_runs"] == "0" for row in heuristic_summary_rows))
        self.assertTrue(
            all(row["mean_solution_segment_count"] != "" for row in heuristic_summary_rows)
        )
        self.assertTrue(
            all(row["mean_available_cars_at_segment_start"] != "" for row in heuristic_summary_rows)
        )
        self.assertEqual(
            {(row["algorithm"], row["scenario"]) for row in summary_rows},
            {
                (algorithm, scenario)
                for algorithm in ("exact_dp", "grasp_vnd", "ils", "local_search")
                for scenario in ("all", "city_1_primary_only")
            },
        )
        self.assertTrue(
            all(row["analysis_scope"] == "city_car_availability_heuristic_test_scope" for row in rows)
        )

    def test_script_runs_memetic_availability_smoke(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "city_car_availability_memetic.csv"
            summary_output = Path(directory) / "city_car_availability_memetic_summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_city_car_availability_smoke.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--scenarios",
                    "all",
                    "city_1_primary_only",
                    "--heuristic",
                    "memetic",
                    "--heuristic-runs",
                    "1",
                    "--heuristic-budget",
                    "80",
                    "--memetic-population-size",
                    "6",
                    "--memetic-iterations",
                    "2",
                    "--memetic-local-passes",
                    "1",
                    "--analysis-scope",
                    "city_car_availability_memetic_test_scope",
                    "--output",
                    str(output),
                    "--summary-output",
                    str(summary_output),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("wrote 4 rows", completed.stdout)
            self.assertIn("wrote 4 summary rows", completed.stdout)
            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            with summary_output.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 4)
        self.assertEqual(len(summary_rows), 4)
        self.assertEqual({row["algorithm"] for row in rows}, {"exact_dp", "memetic"})
        memetic_rows = [row for row in rows if row["algorithm"] == "memetic"]
        self.assertEqual(len(memetic_rows), 2)
        self.assertTrue(
            all(row["evidence_label"] == "new_variant_heuristic_result" for row in memetic_rows)
        )
        self.assertTrue(all(int(row["evaluations"]) <= 80 for row in memetic_rows))
        self.assertEqual({row["scenario"] for row in memetic_rows}, {"all", "city_1_primary_only"})
        self.assertTrue(
            all(row["analysis_scope"] == "city_car_availability_memetic_test_scope" for row in memetic_rows)
        )

    def test_script_runs_ils_route_dp_variant_as_separate_algorithm(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "city_car_availability_ils_route_dp.csv"
            summary_output = Path(directory) / "city_car_availability_ils_route_dp_summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_city_car_availability_smoke.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--scenarios",
                    "all",
                    "city_1_primary_only",
                    "--heuristic",
                    "ils",
                    "--heuristic",
                    "ils_route_dp",
                    "--heuristic-runs",
                    "1",
                    "--heuristic-budget",
                    "160",
                    "--ils-iterations",
                    "2",
                    "--ils-local-search-passes",
                    "1",
                    "--analysis-scope",
                    "city_car_availability_ils_route_dp_test_scope",
                    "--output",
                    str(output),
                    "--summary-output",
                    str(summary_output),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("wrote 6 rows", completed.stdout)
            self.assertIn("wrote 6 summary rows", completed.stdout)
            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            with summary_output.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 6)
        self.assertEqual(len(summary_rows), 6)
        self.assertEqual({row["algorithm"] for row in rows}, {"exact_dp", "ils", "ils_route_dp"})
        route_dp_rows = [row for row in rows if row["algorithm"] == "ils_route_dp"]
        self.assertEqual(len(route_dp_rows), 2)
        self.assertTrue(all(int(row["evaluations"]) <= 160 for row in route_dp_rows))
        self.assertTrue(all(row["gap_to_exact_percent"] != "" for row in route_dp_rows))
        self.assertTrue(
            all(row["evidence_label"] == "new_variant_heuristic_result" for row in route_dp_rows)
        )
        self.assertEqual(
            {(row["algorithm"], row["scenario"]) for row in summary_rows},
            {
                (algorithm, scenario)
                for algorithm in ("exact_dp", "ils", "ils_route_dp")
                for scenario in ("all", "city_1_primary_only")
            },
        )

    def test_script_runs_grasp_pickup_lookahead_as_separate_algorithm(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "city_car_availability_grasp_lookahead.csv"
            summary_output = Path(directory) / "city_car_availability_grasp_lookahead_summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_city_car_availability_smoke.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--scenarios",
                    "all",
                    "city_1_primary_only",
                    "--heuristic",
                    "grasp_vnd",
                    "--heuristic",
                    "grasp_pickup_lookahead",
                    "--heuristic-runs",
                    "1",
                    "--heuristic-budget",
                    "160",
                    "--grasp-iterations",
                    "2",
                    "--grasp-local-search-passes",
                    "1",
                    "--analysis-scope",
                    "city_car_availability_grasp_pickup_lookahead_test_scope",
                    "--output",
                    str(output),
                    "--summary-output",
                    str(summary_output),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("wrote 6 rows", completed.stdout)
            self.assertIn("wrote 6 summary rows", completed.stdout)
            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            with summary_output.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 6)
        self.assertEqual(len(summary_rows), 6)
        self.assertEqual(
            {row["algorithm"] for row in rows},
            {"exact_dp", "grasp_vnd", "grasp_pickup_lookahead"},
        )
        lookahead_rows = [row for row in rows if row["algorithm"] == "grasp_pickup_lookahead"]
        self.assertEqual(len(lookahead_rows), 2)
        self.assertTrue(all(int(row["evaluations"]) <= 160 for row in lookahead_rows))
        self.assertTrue(all(row["gap_to_exact_percent"] != "" for row in lookahead_rows))
        self.assertTrue(
            all(row["evidence_label"] == "new_variant_heuristic_result" for row in lookahead_rows)
        )
        self.assertEqual(
            {(row["algorithm"], row["scenario"]) for row in summary_rows},
            {
                (algorithm, scenario)
                for algorithm in ("exact_dp", "grasp_vnd", "grasp_pickup_lookahead")
                for scenario in ("all", "city_1_primary_only")
            },
        )

    def test_script_runs_grasp_segment_boundary_as_separate_algorithm(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "city_car_availability_grasp_segment_boundary.csv"
            summary_output = Path(directory) / "city_car_availability_grasp_segment_boundary_summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_city_car_availability_smoke.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--scenarios",
                    "all",
                    "city_1_primary_only",
                    "--heuristic",
                    "grasp_vnd",
                    "--heuristic",
                    "grasp_segment_boundary",
                    "--heuristic-runs",
                    "1",
                    "--heuristic-budget",
                    "160",
                    "--grasp-iterations",
                    "2",
                    "--grasp-local-search-passes",
                    "1",
                    "--analysis-scope",
                    "city_car_availability_grasp_segment_boundary_test_scope",
                    "--output",
                    str(output),
                    "--summary-output",
                    str(summary_output),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("wrote 6 rows", completed.stdout)
            self.assertIn("wrote 6 summary rows", completed.stdout)
            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            with summary_output.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 6)
        self.assertEqual(len(summary_rows), 6)
        self.assertEqual(
            {row["algorithm"] for row in rows},
            {"exact_dp", "grasp_vnd", "grasp_segment_boundary"},
        )
        segment_rows = [row for row in rows if row["algorithm"] == "grasp_segment_boundary"]
        self.assertEqual(len(segment_rows), 2)
        self.assertTrue(all(int(row["evaluations"]) <= 160 for row in segment_rows))
        self.assertTrue(all(row["gap_to_exact_percent"] != "" for row in segment_rows))
        self.assertTrue(all(row["solution_segment_count"] for row in segment_rows))
        self.assertTrue(
            all(row["evidence_label"] == "new_variant_heuristic_result" for row in segment_rows)
        )
        self.assertEqual(
            {(row["algorithm"], row["scenario"]) for row in summary_rows},
            {
                (algorithm, scenario)
                for algorithm in ("exact_dp", "grasp_vnd", "grasp_segment_boundary")
                for scenario in ("all", "city_1_primary_only")
            },
        )

    def test_script_runs_heuristic_only_without_exact_reference(self) -> None:
        with TemporaryDirectory() as directory:
            output = Path(directory) / "city_car_availability_heuristic_only.csv"
            summary_output = Path(directory) / "city_car_availability_heuristic_only_summary.csv"
            pairwise_output = Path(directory) / "city_car_availability_heuristic_only_pairwise.csv"
            pairwise_instance_output = (
                Path(directory) / "city_car_availability_heuristic_only_pairwise_by_instance.csv"
            )
            pairwise_summary_output = (
                Path(directory) / "city_car_availability_heuristic_only_pairwise_summary.csv"
            )
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_city_car_availability_smoke.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--scenarios",
                    "all",
                    "city_1_primary_only",
                    "--heuristic",
                    "grasp_vnd",
                    "--heuristic",
                    "ils",
                    "--heuristic-runs",
                    "1",
                    "--heuristic-budget",
                    "80",
                    "--grasp-iterations",
                    "2",
                    "--ils-iterations",
                    "2",
                    "--skip-exact",
                    "--analysis-scope",
                    "city_car_availability_heuristic_only_test_scope",
                    "--output",
                    str(output),
                    "--summary-output",
                    str(summary_output),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )
            paired = subprocess.run(
                [
                    sys.executable,
                    "scripts/analyze_city_car_availability_pairwise.py",
                    "--input",
                    str(output),
                    "--pair",
                    "ils_vs_grasp:ils:grasp_vnd",
                    "--protocol-label",
                    "city_car_availability_heuristic_only_test",
                    "--budget-label",
                    "b80",
                    "--evidence-label",
                    "new_variant_heuristic_result_without_exact_reference",
                    "--analysis-scope",
                    "city_car_availability_heuristic_only_pairwise_test_scope",
                    "--output",
                    str(pairwise_output),
                    "--instance-output",
                    str(pairwise_instance_output),
                    "--summary-output",
                    str(pairwise_summary_output),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("run without exact DP", completed.stdout)
            self.assertIn("wrote 4 rows", completed.stdout)
            self.assertIn("wrote 4 summary rows", completed.stdout)
            self.assertIn("wrote 2 paired run rows", paired.stdout)
            with output.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            with summary_output.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))
            with pairwise_summary_output.open(newline="", encoding="utf-8") as handle:
                pairwise_summary_rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 4)
        self.assertEqual(len(summary_rows), 4)
        self.assertEqual({row["algorithm"] for row in rows}, {"grasp_vnd", "ils"})
        self.assertTrue(all(row["exact_cost"] == "" for row in rows))
        self.assertTrue(all(row["gap_to_exact_percent"] == "" for row in rows))
        self.assertTrue(all(row["all_available_exact_cost"] == "" for row in rows))
        self.assertTrue(all(row["delta_vs_all_available_exact"] == "" for row in rows))
        self.assertTrue(
            all(
                row["evidence_label"] == "new_variant_heuristic_result_without_exact_reference"
                for row in rows
            )
        )
        self.assertTrue(all(row["mean_gap_to_exact_percent"] == "" for row in summary_rows))
        self.assertTrue(all(row["exact_match_runs"] == "" for row in summary_rows))
        self.assertEqual(len(pairwise_summary_rows), 2)
        self.assertTrue(
            all(row["mean_first_gap_to_exact_percent"] == "" for row in pairwise_summary_rows)
        )
        self.assertTrue(
            all(row["mean_second_gap_to_exact_percent"] == "" for row in pairwise_summary_rows)
        )


if __name__ == "__main__":
    unittest.main()
