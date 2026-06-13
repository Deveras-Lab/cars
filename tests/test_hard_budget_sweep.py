from __future__ import annotations

import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class HardBudgetSweepScriptTests(unittest.TestCase):
    def test_script_writes_budget_bounded_sweep_outputs(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "120",
                    "--budget",
                    "180",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--memetic-config",
                    "m1:6:100:1",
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

            self.assertIn("wrote 4 rows", completed.stdout)
            self.assertIn("wrote 4 instance rows", completed.stdout)
            self.assertIn("wrote 4 summary rows", completed.stdout)
            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with by_instance.open(newline="", encoding="utf-8") as handle:
                instance_rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        self.assertEqual({row["algorithm"] for row in raw_rows}, {"grasp_vnd", "memetic"})
        self.assertEqual({row["config_label"] for row in raw_rows}, {"g1", "m1"})
        self.assertEqual({row["max_evaluations"] for row in raw_rows}, {"120", "180"})
        self.assertTrue(all(row["work_units_kind"] == "solution_cost_calls" for row in raw_rows))
        self.assertTrue(all(row["protocol_label"] == "hard_budget_sweep" for row in raw_rows))
        self.assertTrue(all(row["analysis_scope"] == "hard_budget_sweep" for row in raw_rows))
        self.assertTrue(all(row["evidence_label"] == "diagnostic_evidence" for row in raw_rows))
        self.assertTrue(
            all(int(row["evaluations"]) <= int(row["max_evaluations"]) for row in raw_rows)
        )
        self.assertTrue(all(row["over_budget"] == "False" for row in raw_rows))
        self.assertEqual(len(instance_rows), 4)
        self.assertTrue(all(row["rank_by_best_cost"] != "" for row in instance_rows))
        self.assertEqual(len(summary_rows), 4)
        self.assertTrue(all(float(row["mean_evaluations"]) > 0 for row in summary_rows))
        self.assertTrue(all(row["over_budget_runs"] == "0" for row in summary_rows))

    def test_script_accepts_research_metadata_overrides(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "120",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--memetic-config",
                    "m1:6:100:1",
                    "--protocol-label",
                    "equal_budget_test",
                    "--evidence-label",
                    "new_heuristic_result",
                    "--analysis-scope",
                    "equal_budget_replication",
                    "--budget-note",
                    "hard_solution_cost_call_equal_budget_replication",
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

            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with by_instance.open(newline="", encoding="utf-8") as handle:
                instance_rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        for rows in (raw_rows, instance_rows, summary_rows):
            self.assertTrue(all(row["protocol_label"] == "equal_budget_test" for row in rows))
            self.assertTrue(all(row["evidence_label"] == "new_heuristic_result" for row in rows))
            self.assertTrue(all(row["analysis_scope"] == "equal_budget_replication" for row in rows))
            self.assertTrue(
                all(row["budget_note"] == "hard_solution_cost_call_equal_budget_replication" for row in rows)
            )

    def test_script_accepts_randomized_vnd_grasp_config(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "120",
                    "--grasp-config",
                    "g_rand:100:2:1:true",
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

            self.assertIn("wrote 3 rows", completed.stdout)
            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        grasp_rows = [row for row in raw_rows if row["config_label"] == "g_rand"]
        grasp_summary = [row for row in summary_rows if row["config_label"] == "g_rand"]
        self.assertEqual(len(grasp_rows), 1)
        self.assertEqual(len(grasp_summary), 1)
        self.assertEqual(grasp_rows[0]["algorithm"], "grasp_vnd")
        self.assertIn("randomize_vnd_order=True", grasp_rows[0]["parameter_signature"])
        self.assertIn("randomize_vnd_order=True", grasp_summary[0]["parameter_signature"])
        self.assertIn("vnd_order_updates", grasp_rows[0])
        self.assertIn("final_vnd_neighborhoods", grasp_rows[0])
        self.assertIn("final_vnd_scores", grasp_rows[0])
        self.assertLessEqual(int(grasp_rows[0]["evaluations"]), 120)

    def test_script_accepts_adaptive_vnd_grasp_config(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "120",
                    "--grasp-config",
                    "g_adapt:100:2:1:adaptive",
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

            self.assertIn("wrote 3 rows", completed.stdout)
            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        grasp_rows = [row for row in raw_rows if row["config_label"] == "g_adapt"]
        grasp_summary = [row for row in summary_rows if row["config_label"] == "g_adapt"]
        self.assertEqual(len(grasp_rows), 1)
        self.assertEqual(len(grasp_summary), 1)
        self.assertEqual(grasp_rows[0]["algorithm"], "grasp_vnd")
        self.assertIn("randomize_vnd_order=False", grasp_rows[0]["parameter_signature"])
        self.assertIn("adaptive_vnd_order=True", grasp_rows[0]["parameter_signature"])
        self.assertIn("adaptive_vnd_order=True", grasp_summary[0]["parameter_signature"])
        self.assertNotEqual(grasp_rows[0]["vnd_order_updates"], "")
        self.assertNotEqual(grasp_rows[0]["final_vnd_neighborhoods"], "")
        self.assertLessEqual(int(grasp_rows[0]["evaluations"]), 120)

    def test_script_accepts_scored_vnd_grasp_config(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "120",
                    "--grasp-config",
                    "g_scored:100:2:1:scored",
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

            self.assertIn("wrote 3 rows", completed.stdout)
            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        grasp_rows = [row for row in raw_rows if row["config_label"] == "g_scored"]
        grasp_summary = [row for row in summary_rows if row["config_label"] == "g_scored"]
        self.assertEqual(len(grasp_rows), 1)
        self.assertEqual(len(grasp_summary), 1)
        self.assertEqual(grasp_rows[0]["algorithm"], "grasp_vnd")
        self.assertIn("scored_vnd_order=True", grasp_rows[0]["parameter_signature"])
        self.assertIn("vnd_score_decay=0.75", grasp_rows[0]["parameter_signature"])
        self.assertIn("scored_vnd_order=True", grasp_summary[0]["parameter_signature"])
        self.assertNotEqual(grasp_rows[0]["final_vnd_scores"], "")
        self.assertLessEqual(int(grasp_rows[0]["evaluations"]), 120)

    def test_script_accepts_scored_vnd_decay_config(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "120",
                    "--grasp-config",
                    "g_scored05:100:2:1:scored:0.5",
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

            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        grasp_rows = [row for row in raw_rows if row["config_label"] == "g_scored05"]
        grasp_summary = [row for row in summary_rows if row["config_label"] == "g_scored05"]
        self.assertEqual(len(grasp_rows), 1)
        self.assertEqual(len(grasp_summary), 1)
        self.assertIn("scored_vnd_order=True", grasp_rows[0]["parameter_signature"])
        self.assertIn("vnd_score_decay=0.5", grasp_rows[0]["parameter_signature"])
        self.assertIn("vnd_score_decay=0.5", grasp_summary[0]["parameter_signature"])
        self.assertNotEqual(grasp_rows[0]["final_vnd_scores"], "")

    def test_script_accepts_ils_config(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "120",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--ils-config",
                    "ils1:100:2:1",
                    "--memetic-config",
                    "m1:6:100:1",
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

            self.assertIn("wrote 3 rows", completed.stdout)
            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        ils_rows = [row for row in raw_rows if row["config_label"] == "ils1"]
        ils_summary = [row for row in summary_rows if row["config_label"] == "ils1"]
        self.assertEqual(len(ils_rows), 1)
        self.assertEqual(len(ils_summary), 1)
        self.assertEqual(ils_rows[0]["algorithm"], "ils")
        self.assertIn("perturbation_strength=2", ils_rows[0]["parameter_signature"])
        self.assertNotEqual(ils_rows[0]["accepted_moves"], "")
        self.assertNotEqual(ils_rows[0]["best_updates"], "")
        self.assertLessEqual(int(ils_rows[0]["evaluations"]), 120)

    def test_script_accepts_greedy_ils_config(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "120",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--ils-config",
                    "ils_greedy:100:2:1:greedy:2",
                    "--memetic-config",
                    "m1:6:100:1",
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

            self.assertIn("wrote 3 rows", completed.stdout)
            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))

        ils_rows = [row for row in raw_rows if row["config_label"] == "ils_greedy"]
        self.assertEqual(len(ils_rows), 1)
        self.assertIn("initialization=greedy", ils_rows[0]["parameter_signature"])
        self.assertIn("rcl_size=2", ils_rows[0]["parameter_signature"])
        self.assertGreater(int(ils_rows[0]["construction_evaluations"]), 0)
        self.assertLessEqual(int(ils_rows[0]["evaluations"]), 120)

    def test_script_accepts_route_dp_ils_profile(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "160",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--ils-config",
                    "ils_route_dp:100:2:1:greedy:2:route_dp",
                    "--memetic-config",
                    "m1:6:100:1",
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

            self.assertIn("wrote 3 rows", completed.stdout)
            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))

        ils_rows = [row for row in raw_rows if row["config_label"] == "ils_route_dp"]
        self.assertEqual(len(ils_rows), 1)
        self.assertIn("initialization=greedy", ils_rows[0]["parameter_signature"])
        self.assertIn("neighborhood_profile=route_dp", ils_rows[0]["parameter_signature"])
        self.assertGreater(int(ils_rows[0]["construction_evaluations"]), 0)
        self.assertLessEqual(int(ils_rows[0]["evaluations"]), 160)

    def test_script_accepts_gvns_route_segment_ils_profile(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "160",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--ils-config",
                    "ils_gvns_order:100:2:1:greedy:2:gvns_route_segment_order",
                    "--memetic-config",
                    "m1:6:100:1",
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

            self.assertIn("wrote 3 rows", completed.stdout)
            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))

        ils_rows = [row for row in raw_rows if row["config_label"] == "ils_gvns_order"]
        self.assertEqual(len(ils_rows), 1)
        self.assertIn("initialization=greedy", ils_rows[0]["parameter_signature"])
        self.assertIn(
            "neighborhood_profile=gvns_route_segment_order",
            ils_rows[0]["parameter_signature"],
        )
        self.assertGreater(int(ils_rows[0]["construction_evaluations"]), 0)
        self.assertLessEqual(int(ils_rows[0]["evaluations"]), 160)

    def test_script_accepts_ils_acceptance_mode(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "160",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--ils-config",
                    "ils_always:100:2:1:greedy:2:default:always",
                    "--memetic-config",
                    "m1:6:100:1",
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

            self.assertIn("wrote 3 rows", completed.stdout)
            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))

        ils_rows = [row for row in raw_rows if row["config_label"] == "ils_always"]
        self.assertEqual(len(ils_rows), 1)
        self.assertIn("acceptance=always", ils_rows[0]["parameter_signature"])
        self.assertNotEqual(ils_rows[0]["worsening_acceptances"], "")
        self.assertLessEqual(int(ils_rows[0]["evaluations"]), 160)

    def test_script_accepts_threshold_ils_acceptance(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "160",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--ils-config",
                    "ils_threshold:100:2:1:greedy:2:default:threshold:2.5",
                    "--memetic-config",
                    "m1:6:100:1",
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

            self.assertIn("wrote 3 rows", completed.stdout)
            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))

        ils_rows = [row for row in raw_rows if row["config_label"] == "ils_threshold"]
        self.assertEqual(len(ils_rows), 1)
        self.assertIn("acceptance=threshold", ils_rows[0]["parameter_signature"])
        self.assertIn("acceptance_threshold_percent=2.5", ils_rows[0]["parameter_signature"])
        self.assertLessEqual(int(ils_rows[0]["evaluations"]), 160)

    def test_script_rejects_malformed_threshold_ils_acceptance(self) -> None:
        missing_parameter = subprocess.run(
            [
                sys.executable,
                "scripts/run_hard_budget_sweep.py",
                "--instances",
                "data/instances/noneuclidean/Mauritania10n.car",
                "--runs",
                "1",
                "--budget",
                "160",
                "--ils-config",
                "ils_threshold:100:2:1:greedy:2:default:threshold",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        extra_parameter = subprocess.run(
            [
                sys.executable,
                "scripts/run_hard_budget_sweep.py",
                "--instances",
                "data/instances/noneuclidean/Mauritania10n.car",
                "--runs",
                "1",
                "--budget",
                "160",
                "--ils-config",
                "ils_bad:100:2:1:greedy:2:default:always:2.5",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )

        self.assertNotEqual(missing_parameter.returncode, 0)
        self.assertIn("requires acceptance_threshold_percent", missing_parameter.stderr)
        self.assertNotEqual(extra_parameter.returncode, 0)
        self.assertIn("only valid for threshold or annealed acceptance", extra_parameter.stderr)

    def test_script_accepts_annealed_ils_acceptance(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "180",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--ils-config",
                    "ils_annealed:100:2:1:greedy:2:default:annealed:2.5:0.8:block_reinsert",
                    "--memetic-config",
                    "m1:6:100:1",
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

            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        ils_rows = [row for row in raw_rows if row["config_label"] == "ils_annealed"]
        ils_summary = [row for row in summary_rows if row["config_label"] == "ils_annealed"]
        self.assertEqual(len(ils_rows), 1)
        self.assertEqual(len(ils_summary), 1)
        self.assertIn("acceptance=annealed", ils_rows[0]["parameter_signature"])
        self.assertIn("acceptance_initial_temperature_percent=2.5", ils_rows[0]["parameter_signature"])
        self.assertIn("acceptance_decay=0.8", ils_rows[0]["parameter_signature"])
        self.assertIn("acceptance_decay=0.8", ils_summary[0]["parameter_signature"])
        self.assertIn("perturbation_profile=block_reinsert", ils_rows[0]["parameter_signature"])
        self.assertLessEqual(int(ils_rows[0]["evaluations"]), 180)

    def test_script_rejects_malformed_annealed_ils_acceptance(self) -> None:
        missing_decay = subprocess.run(
            [
                sys.executable,
                "scripts/run_hard_budget_sweep.py",
                "--instances",
                "data/instances/noneuclidean/Mauritania10n.car",
                "--runs",
                "1",
                "--budget",
                "180",
                "--ils-config",
                "ils_bad:100:2:1:greedy:2:default:annealed:2.5",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        invalid_decay = subprocess.run(
            [
                sys.executable,
                "scripts/run_hard_budget_sweep.py",
                "--instances",
                "data/instances/noneuclidean/Mauritania10n.car",
                "--runs",
                "1",
                "--budget",
                "180",
                "--ils-config",
                "ils_bad:100:2:1:greedy:2:default:annealed:2.5:1.5",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )

        self.assertNotEqual(missing_decay.returncode, 0)
        self.assertIn("annealed acceptance requires", missing_decay.stderr)
        self.assertNotEqual(invalid_decay.returncode, 0)
        self.assertIn("acceptance_decay", invalid_decay.stderr)

    def test_script_accepts_ils_block_reinsert_profile(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "160",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--ils-config",
                    "ils_block:100:2:1:greedy:2:default:improvement:block_reinsert",
                    "--memetic-config",
                    "m1:6:100:1",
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

            self.assertIn("wrote 3 rows", completed.stdout)
            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))

        ils_rows = [row for row in raw_rows if row["config_label"] == "ils_block"]
        self.assertEqual(len(ils_rows), 1)
        self.assertIn("perturbation_profile=block_reinsert", ils_rows[0]["parameter_signature"])
        self.assertLessEqual(int(ils_rows[0]["evaluations"]), 160)

    def test_script_accepts_ils_alns_light_profile(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "160",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--ils-config",
                    "ils_alns:100:2:1:greedy:2:default:improvement:alns_light",
                    "--memetic-config",
                    "m1:6:100:1",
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

            self.assertIn("wrote 3 rows", completed.stdout)
            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))

        ils_rows = [row for row in raw_rows if row["config_label"] == "ils_alns"]
        self.assertEqual(len(ils_rows), 1)
        self.assertIn("perturbation_profile=alns_light", ils_rows[0]["parameter_signature"])
        self.assertIn("perturbation_operator_counts", ils_rows[0])
        self.assertNotEqual(ils_rows[0]["perturbation_operator_counts"], "")
        self.assertLessEqual(int(ils_rows[0]["evaluations"]), 160)

    def test_script_accepts_fixed_alns_profile_and_writes_operator_counts(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "220",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--ils-config",
                    "ils_fixed:100:2:1:greedy:2:default:improvement:alns_expensive_edge_regret",
                    "--memetic-config",
                    "m1:6:100:1",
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

            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        ils_rows = [row for row in raw_rows if row["config_label"] == "ils_fixed"]
        ils_summary = [row for row in summary_rows if row["config_label"] == "ils_fixed"]
        self.assertEqual(len(ils_rows), 1)
        self.assertEqual(len(ils_summary), 1)
        self.assertIn("perturbation_profile=alns_expensive_edge_regret", ils_rows[0]["parameter_signature"])
        self.assertIn("expensive_edge+regret", ils_rows[0]["perturbation_operator_counts"])
        self.assertIn("expensive_edge+regret", ils_summary[0]["perturbation_operator_counts"])
        self.assertLessEqual(int(ils_rows[0]["evaluations"]), 220)

    def test_script_accepts_return_cost_alns_profile_and_writes_operator_counts(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "220",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--ils-config",
                    "ils_return:100:2:1:greedy:2:default:improvement:alns_return_cost_regret",
                    "--memetic-config",
                    "m1:6:100:1",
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

            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        ils_rows = [row for row in raw_rows if row["config_label"] == "ils_return"]
        ils_summary = [row for row in summary_rows if row["config_label"] == "ils_return"]
        self.assertEqual(len(ils_rows), 1)
        self.assertEqual(len(ils_summary), 1)
        self.assertIn("perturbation_profile=alns_return_cost_regret", ils_rows[0]["parameter_signature"])
        self.assertIn("return_cost+regret", ils_rows[0]["perturbation_operator_counts"])
        self.assertIn("return_cost+regret", ils_summary[0]["perturbation_operator_counts"])
        self.assertLessEqual(int(ils_rows[0]["evaluations"]), 220)

    def test_script_accepts_segment_rebuild_dp_profile_and_writes_operator_counts(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "40",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--ils-config",
                    "ils_rebuild:100:1:0:random:2:default:improvement:alns_segment_rebuild_dp",
                    "--memetic-config",
                    "m1:6:100:1",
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

            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        ils_rows = [row for row in raw_rows if row["config_label"] == "ils_rebuild"]
        ils_summary = [row for row in summary_rows if row["config_label"] == "ils_rebuild"]
        self.assertEqual(len(ils_rows), 1)
        self.assertEqual(len(ils_summary), 1)
        self.assertIn("perturbation_profile=alns_segment_rebuild_dp", ils_rows[0]["parameter_signature"])
        self.assertIn("segment_rebuild+fixed_route_dp", ils_rows[0]["perturbation_operator_counts"])
        self.assertIn("segment_rebuild+fixed_route_dp", ils_summary[0]["perturbation_operator_counts"])
        self.assertLessEqual(int(ils_rows[0]["evaluations"]), 40)

    def test_script_accepts_adaptive_alns_profile_and_writes_final_weights(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "260",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--ils-config",
                    "ils_adaptive:100:2:1:greedy:2:default:improvement:alns_adaptive:1.0:0.9:0.1:5.0",
                    "--memetic-config",
                    "m1:6:100:1",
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

            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        ils_rows = [row for row in raw_rows if row["config_label"] == "ils_adaptive"]
        ils_summary = [row for row in summary_rows if row["config_label"] == "ils_adaptive"]
        self.assertEqual(len(ils_rows), 1)
        self.assertEqual(len(ils_summary), 1)
        self.assertIn("perturbation_profile=alns_adaptive", ils_rows[0]["parameter_signature"])
        self.assertIn("adaptive_alns_reward=1.0", ils_rows[0]["parameter_signature"])
        self.assertNotEqual(ils_rows[0]["perturbation_operator_counts"], "")
        self.assertIn("route_block+block_best", ils_rows[0]["adaptive_alns_final_weights"])
        self.assertIn("route_block+block_best", ils_summary[0]["adaptive_alns_final_weights"])
        self.assertLessEqual(int(ils_rows[0]["evaluations"]), 260)

    def test_script_accepts_relative_improvement_adaptive_alns_profile(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "260",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--ils-config",
                    (
                        "ils_adaptive_rel:100:2:1:greedy:2:default:improvement:"
                        "alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.0"
                    ),
                    "--memetic-config",
                    "m1:6:100:1",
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

            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        ils_rows = [row for row in raw_rows if row["config_label"] == "ils_adaptive_rel"]
        ils_summary = [row for row in summary_rows if row["config_label"] == "ils_adaptive_rel"]
        self.assertEqual(len(ils_rows), 1)
        self.assertEqual(len(ils_summary), 1)
        self.assertIn("adaptive_alns_reward_mode=relative_improvement", ils_rows[0]["parameter_signature"])
        self.assertIn("adaptive_alns_no_improvement_reward=0.0", ils_rows[0]["parameter_signature"])
        self.assertEqual(ils_rows[0]["adaptive_alns_reward_mode"], "relative_improvement")
        self.assertEqual(ils_summary[0]["adaptive_alns_reward_mode"], "relative_improvement")
        self.assertNotEqual(ils_rows[0]["adaptive_alns_final_weights"], "")
        self.assertLessEqual(int(ils_rows[0]["evaluations"]), 260)

    def test_script_accepts_adaptive_alns_penalty_parameters(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "260",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--ils-config",
                    (
                        "ils_adaptive_penalty:100:2:1:greedy:2:default:improvement:"
                        "alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.02:0.2:1.0"
                    ),
                    "--memetic-config",
                    "m1:6:100:1",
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

            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with summary.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

        ils_rows = [row for row in raw_rows if row["config_label"] == "ils_adaptive_penalty"]
        ils_summary = [row for row in summary_rows if row["config_label"] == "ils_adaptive_penalty"]
        self.assertEqual(len(ils_rows), 1)
        self.assertEqual(len(ils_summary), 1)
        self.assertIn("adaptive_alns_penalty=0.2", ils_rows[0]["parameter_signature"])
        self.assertIn(
            "adaptive_alns_penalty_threshold_percent=1.0",
            ils_rows[0]["parameter_signature"],
        )
        self.assertIn("adaptive_alns_penalty_counts", ils_rows[0])
        self.assertIn("adaptive_alns_penalty_counts", ils_summary[0])
        self.assertLessEqual(int(ils_rows[0]["evaluations"]), 260)

    def test_script_rejects_malformed_adaptive_alns_parameters(self) -> None:
        incomplete_parameters = subprocess.run(
            [
                sys.executable,
                "scripts/run_hard_budget_sweep.py",
                "--instances",
                "data/instances/noneuclidean/Mauritania10n.car",
                "--runs",
                "1",
                "--budget",
                "260",
                "--ils-config",
                "ils_bad:100:2:1:greedy:2:default:improvement:alns_adaptive:1.0",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        non_adaptive_parameters = subprocess.run(
            [
                sys.executable,
                "scripts/run_hard_budget_sweep.py",
                "--instances",
                "data/instances/noneuclidean/Mauritania10n.car",
                "--runs",
                "1",
                "--budget",
                "260",
                "--ils-config",
                "ils_bad:100:2:1:greedy:2:default:improvement:block_reinsert:1.0:0.9:0.1:5.0",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        invalid_reward_mode = subprocess.run(
            [
                sys.executable,
                "scripts/run_hard_budget_sweep.py",
                "--instances",
                "data/instances/noneuclidean/Mauritania10n.car",
                "--runs",
                "1",
                "--budget",
                "260",
                "--ils-config",
                "ils_bad:100:2:1:greedy:2:default:improvement:alns_adaptive:1.0:0.9:0.1:5.0:bad_mode",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        invalid_penalty = subprocess.run(
            [
                sys.executable,
                "scripts/run_hard_budget_sweep.py",
                "--instances",
                "data/instances/noneuclidean/Mauritania10n.car",
                "--runs",
                "1",
                "--budget",
                "260",
                "--ils-config",
                (
                    "ils_bad:100:2:1:greedy:2:default:improvement:"
                    "alns_adaptive:1.0:0.9:0.1:5.0:best_update:0.0:-0.1"
                ),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        invalid_penalty_threshold = subprocess.run(
            [
                sys.executable,
                "scripts/run_hard_budget_sweep.py",
                "--instances",
                "data/instances/noneuclidean/Mauritania10n.car",
                "--runs",
                "1",
                "--budget",
                "260",
                "--ils-config",
                (
                    "ils_bad:100:2:1:greedy:2:default:improvement:"
                    "alns_adaptive:1.0:0.9:0.1:5.0:best_update:0.0:0.1:-1.0"
                ),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )

        self.assertNotEqual(incomplete_parameters.returncode, 0)
        self.assertIn("adaptive ALNS parameters require", incomplete_parameters.stderr)
        self.assertNotEqual(non_adaptive_parameters.returncode, 0)
        self.assertIn("only valid for alns_adaptive", non_adaptive_parameters.stderr)
        self.assertNotEqual(invalid_reward_mode.returncode, 0)
        self.assertIn("adaptive_alns_reward_mode", invalid_reward_mode.stderr)
        self.assertNotEqual(invalid_penalty.returncode, 0)
        self.assertIn("adaptive_alns_penalty", invalid_penalty.stderr)
        self.assertNotEqual(invalid_penalty_threshold.returncode, 0)
        self.assertIn("adaptive_alns_penalty_threshold_percent", invalid_penalty_threshold.stderr)

    def test_script_accepts_threshold_ils_with_block_reinsert_profile(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            subprocess.run(
                [
                    sys.executable,
                    "scripts/run_hard_budget_sweep.py",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--budget",
                    "160",
                    "--grasp-config",
                    "g1:100:2:1",
                    "--ils-config",
                    "ils_threshold_block:100:2:1:greedy:2:default:threshold:2.5:block_reinsert",
                    "--memetic-config",
                    "m1:6:100:1",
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

            with raw.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))

        ils_rows = [row for row in raw_rows if row["config_label"] == "ils_threshold_block"]
        self.assertEqual(len(ils_rows), 1)
        self.assertIn("acceptance=threshold", ils_rows[0]["parameter_signature"])
        self.assertIn("acceptance_threshold_percent=2.5", ils_rows[0]["parameter_signature"])
        self.assertIn("perturbation_profile=block_reinsert", ils_rows[0]["parameter_signature"])
        self.assertLessEqual(int(ils_rows[0]["evaluations"]), 160)


if __name__ == "__main__":
    unittest.main()
