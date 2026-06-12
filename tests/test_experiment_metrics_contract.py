from __future__ import annotations

import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "reproducibility" / "experiment-metrics-contract.md"
PROTOCOL = ROOT / "experiments" / "protocols" / "experiment_metrics_contract_v1.json"
ARTIFACT_INDEX = ROOT / "docs" / "reproducibility" / "reproducibility-artifact-index.md"
ROADMAP = ROOT / "docs" / "reproducibility" / "next-session-roadmap.md"
README = ROOT / "README.md"


class ExperimentMetricsContractTests(unittest.TestCase):
    def test_protocol_preserves_reproducibility_boundaries(self) -> None:
        protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))

        self.assertEqual(protocol["protocol_label"], "experiment_metrics_contract_v1")
        self.assertEqual(protocol["status"], "active")
        self.assertEqual(protocol["evidence_label"], "diagnostic_evidence")
        self.assertEqual(protocol["work_units_kind"], "solution_cost_calls")
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertIn("EUC_2D/VECTOR", protocol["validation_track"]["euclidean_status"])

        policy_text = " ".join(protocol["metric_policy"].values())
        self.assertIn("Leave exact-gap fields blank", policy_text)
        self.assertIn("heuristic-only", policy_text)
        self.assertIn("time_to_best_s", policy_text)

        forbidden_claims = " ".join(protocol["forbidden_claims"])
        for term in [
            "heuristic-only",
            "Euclidean reproduction is complete",
            "smoke-only",
            "different work_units_kind",
            "time_to_best_s",
        ]:
            with self.subTest(term=term):
                self.assertIn(term, forbidden_claims)

    def test_required_output_families_cover_minimum_goal_metrics(self) -> None:
        protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
        families = protocol["required_output_families"]

        for family in [
            "raw_runs",
            "by_instance",
            "summary",
            "pairwise",
            "instance_class_behavior",
            "report",
        ]:
            with self.subTest(family=family):
                self.assertIn(family, families)

        combined = json.dumps(families, sort_keys=True)
        for term in [
            "best_cost",
            "mean_cost",
            "stdev_cost",
            "median_cost",
            "mean_elapsed_s",
            "time_to_best_s",
            "best_solution_frequency",
            "gap_to_exact_percent",
            "mean_evaluations",
            "paired_runs",
            "first_better",
            "second_better",
            "ties",
            "sign_test_p",
            "bootstrap_ci",
            "instance_class",
            "car_count_band",
            "scenario_label",
        ]:
            with self.subTest(term=term):
                self.assertIn(term, combined)

    def test_required_phases_keep_metrics_tied_to_execution_evidence(self) -> None:
        protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
        phase_names = {phase["name"] for phase in protocol["required_phases"]}

        for phase_name in [
            "schema_selection",
            "raw_run_capture",
            "aggregation",
            "paired_or_statistical_comparison",
            "class_behavior_reporting",
            "claim_boundary_check",
        ]:
            with self.subTest(phase=phase_name):
                self.assertIn(phase_name, phase_names)

        phase_text = json.dumps(protocol["required_phases"], sort_keys=True)
        for term in [
            "solution_cost_calls",
            "standard deviation",
            "best-solution frequency",
            "gap percent",
            "sign test",
            "confidence interval",
            "no exact-gap claim",
            "no Euclidean reproduction claim",
        ]:
            with self.subTest(term=term):
                self.assertIn(term, phase_text)

    def test_document_and_handoffs_reference_the_contract(self) -> None:
        protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
        doc_text = DOC.read_text(encoding="utf-8")

        self.assertEqual(protocol["report"], "docs/reproducibility/experiment-metrics-contract.md")
        for term in [
            "minimum metric surface",
            "Raw runs",
            "By instance",
            "Pairwise",
            "time_to_best_s",
            "heuristic-only",
            "EUC_2D`/`VECTOR",
            "solution_cost_calls",
        ]:
            with self.subTest(term=term):
                self.assertIn(term, doc_text)

        for path in [
            "docs/reproducibility/experiment-metrics-contract.md",
            "experiments/protocols/experiment_metrics_contract_v1.json",
            "tests/test_experiment_metrics_contract.py",
        ]:
            with self.subTest(path=path):
                self.assertIn(path, ARTIFACT_INDEX.read_text(encoding="utf-8"))

        roadmap_text = ROADMAP.read_text(encoding="utf-8")
        readme_text = README.read_text(encoding="utf-8")
        self.assertIn("docs/reproducibility/experiment-metrics-contract.md", roadmap_text)
        self.assertIn("experiments/protocols/experiment_metrics_contract_v1.json", roadmap_text)
        self.assertIn("docs/reproducibility/experiment-metrics-contract.md", readme_text)


if __name__ == "__main__":
    unittest.main()
