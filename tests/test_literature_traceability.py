from __future__ import annotations

import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "literature" / "literature-to-experiment-traceability.md"
PROTOCOL = ROOT / "experiments" / "protocols" / "literature_to_experiment_traceability_v1.json"
QUEUE = ROOT / "experiments" / "protocols" / "research_cycle_queue_v1.json"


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

    def test_markdown_traceability_map_mentions_queue_controls_and_promotion_boundaries(self) -> None:
        text = DOC.read_text(encoding="utf-8")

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
            "contested queued cycle",
            "first local artifact",
            "required controls",
            "minimum evidence before",
        ]
        for term in required_terms:
            with self.subTest(term=term):
                self.assertIn(term, text)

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
