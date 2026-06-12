from __future__ import annotations

import csv
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "literature" / "literature-to-experiment-traceability.md"
PROTOCOL = ROOT / "experiments" / "protocols" / "literature_to_experiment_traceability_v1.json"
QUEUE = ROOT / "experiments" / "protocols" / "research_cycle_queue_v1.json"
MATRIX = ROOT / "docs" / "literature" / "literature-method-matrix.csv"


class LiteratureTraceabilityTests(unittest.TestCase):
    def test_traceability_protocol_preserves_evidence_boundaries(self) -> None:
        protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))

        self.assertEqual(protocol["protocol_label"], "literature_to_experiment_traceability_v1")
        self.assertEqual(protocol["evidence_label"], "diagnostic_evidence")
        self.assertEqual(protocol["validation_track"]["instance_class"], "noneuclidean")
        self.assertIn("EUC_2D/VECTOR", protocol["validation_track"]["euclidean_status"])
        self.assertIn("solution_cost_calls", protocol["work_units_kind"])

        forbidden_claims = " ".join(protocol["forbidden_claims"])
        for term in [
            "systematic literature review",
            "performance on the SBPO 2025 CaRS variant",
            "Euclidean reproduction is complete",
            "heuristic baseline from literature support alone",
            "heuristic-only evidence",
        ]:
            with self.subTest(term=term):
                self.assertIn(term, forbidden_claims)
        self.assertIn(
            "inspect_literature_traceability.py",
            "\n".join(protocol["recommended_commands"]),
        )

    def test_traceability_clusters_map_to_existing_gates_and_queue_cycles(self) -> None:
        protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
        queue = json.loads(QUEUE.read_text(encoding="utf-8"))
        queued_labels = {cycle["cycle_label"] for cycle in queue["queued_cycles"]}

        clusters = protocol["traceability_clusters"]
        self.assertGreaterEqual(len(clusters), 7)

        cluster_names = {cluster["cluster"] for cluster in clusters}
        for cluster_name in [
            "ILS and VNS",
            "GRASP plus VND/VNS construction",
            "Segment-aware local search",
            "Matheuristic repair",
            "ACO",
            "Automatic configuration",
            "Problem variations",
        ]:
            with self.subTest(cluster=cluster_name):
                self.assertIn(cluster_name, cluster_names)

        for cluster in clusters:
            with self.subTest(cluster=cluster["cluster"]):
                gate = ROOT / cluster["gate"]
                self.assertTrue(gate.exists(), cluster["gate"])
                self.assertEqual(cluster["claim_status_before_execution"], "hypothesis")
                self.assertTrue(cluster["literature_basis"])
                self.assertIn(
                    cluster["recommended_axis"],
                    {"metaheuristics", "local_search", "problem_variations"},
                )
                self.assertTrue(cluster["local_hypothesis"])
                self.assertTrue(cluster["first_local_artifact"])
                self.assertTrue(cluster["required_controls"])
                self.assertTrue(cluster["minimum_evidence_before_interpretation"])
                self.assertTrue(cluster["promotion_boundary"])
                queued_cycle = cluster.get("queued_cycle")
                if queued_cycle:
                    self.assertIn(queued_cycle, queued_labels)

    def test_method_matrix_preserves_ledger_level_evidence_boundaries(self) -> None:
        with MATRIX.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 38)
        required_columns = {
            "source_key",
            "ledger_number",
            "support_type",
            "method_family",
            "local_research_clusters",
            "local_axis",
            "benchmark_detail_status",
            "seed_reporting_status",
            "statistical_testing_status",
            "code_data_availability_status",
            "allowed_use",
            "forbidden_use",
            "extraction_status",
            "evidence_note",
        }
        self.assertTrue(required_columns.issubset(rows[0]))
        self.assertEqual([int(row["ledger_number"]) for row in rows], list(range(1, 39)))

        expected_keys = {f"direct_source_{index}" for index in range(1, 22)}
        expected_keys.update(f"adjacent_source_{index}" for index in range(22, 39))
        by_key = {row["source_key"]: row for row in rows}
        self.assertEqual(set(by_key), expected_keys)

        for row in rows:
            number = int(row["ledger_number"])
            with self.subTest(source=row["source_key"]):
                if number <= 21:
                    self.assertEqual(row["support_type"], "direct_cars_tcrp_or_variant")
                    self.assertTrue(row["source_key"].startswith("direct_source_"))
                else:
                    self.assertEqual(row["support_type"], "adjacent_method_or_foundation")
                    self.assertTrue(row["source_key"].startswith("adjacent_source_"))
                    self.assertIn(
                        "do_not_use_as_direct_cars_tcrp_performance_evidence",
                        row["forbidden_use"],
                    )
                self.assertIn("not_extracted", row["benchmark_detail_status"])
                self.assertIn("not_extracted", row["seed_reporting_status"])
                self.assertIn("not_extracted", row["statistical_testing_status"])
                self.assertEqual(
                    row["extraction_status"],
                    "ledger_summary_only_not_full_paper_extraction",
                )

        self.assertEqual(by_key["direct_source_14"]["method_family"], "iterated_local_search")
        self.assertEqual(by_key["direct_source_19"]["local_research_clusters"], "ACO")
        self.assertEqual(
            by_key["adjacent_source_36"]["method_family"],
            "automatic_algorithm_configuration",
        )
        self.assertEqual(by_key["direct_source_21"]["problem_scope"], "sbpo2025_variant")
        self.assertEqual(
            by_key["direct_source_21"]["code_data_availability_status"],
            "unavailable_original_code_and_glpk_artifacts",
        )

    def test_markdown_traceability_map_mentions_queue_controls_and_promotion_boundaries(self) -> None:
        text = DOC.read_text(encoding="utf-8")
        normalized_text = re.sub(r"\s+", " ", text)

        required_terms = [
            "No new external search",
            "Direct CaRS/TCRP papers may motivate",
            "Adjacent routing and metaheuristic papers provide design vocabulary only",
            "All literature-derived algorithmic ideas start as `hypothesis`",
            "docs/reproducibility/metaheuristic-experiment-gate.md",
            "docs/reproducibility/local-search-move-ablation-gate.md",
            "docs/reproducibility/problem-variation-formalization-gate.md",
            "next_metaheuristic_experiment",
            "local_search_move_ablation_next",
            "next_formal_variation",
            "ils_p2_block_default",
            "grasp_rcl2_lsp1",
            "memetic_p50_lp1",
            "local_search_no_new_move_control",
            "new_variant_model_scaffold",
            "new_variant_exact_result",
            "new_variant_heuristic_result",
            "non-Euclidean",
            "EUC_2D`/`VECTOR",
            "heuristic-only",
            "Inspector Command",
            "inspect_literature_traceability.py",
            "inspect_literature_traceability.py --list",
            "portfolio summary by research axis",
            "method-matrix entries",
            "ledger-level method-matrix row count",
            "contested queued cycle",
            "first local artifact",
            "required controls",
            "minimum evidence before",
        ]
        for term in required_terms:
            with self.subTest(term=term):
                self.assertIn(term, normalized_text)

    def test_markdown_and_protocol_reference_same_core_artifacts(self) -> None:
        protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
        text = DOC.read_text(encoding="utf-8")

        self.assertEqual(protocol["report"], "docs/literature/literature-to-experiment-traceability.md")
        self.assertIn(protocol["report"], "\n".join(protocol["recommended_commands"]))

        for artifact in protocol["evidence_base"]:
            with self.subTest(artifact=artifact):
                self.assertTrue((ROOT / artifact).exists(), artifact)
                self.assertIn(artifact, text)


if __name__ == "__main__":
    unittest.main()
