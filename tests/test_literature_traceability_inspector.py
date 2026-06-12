from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "inspect_literature_traceability.py"

spec = importlib.util.spec_from_file_location("inspect_literature_traceability", SCRIPT)
assert spec is not None
inspector = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = inspector
spec.loader.exec_module(inspector)


class LiteratureTraceabilityInspectorTests(unittest.TestCase):
    def test_select_specific_cluster_case_insensitive(self) -> None:
        protocol = inspector.load_protocol(ROOT)

        clusters = inspector.select_clusters(protocol, "aco")

        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]["cluster"], "ACO")

    def test_payload_exposes_handoff_fields_without_missing_paths(self) -> None:
        protocol = inspector.load_protocol(ROOT)
        clusters = inspector.select_clusters(protocol, "ILS and VNS")

        payload = inspector.build_payload(ROOT, protocol, clusters)
        cluster = payload["selected_clusters"][0]

        self.assertEqual(payload["missing_paths"], [])
        self.assertEqual(payload["evidence_label"], "diagnostic_evidence")
        self.assertEqual(cluster["recommended_axis"], "metaheuristics")
        self.assertEqual(cluster["queued_cycle"], "next_metaheuristic_experiment")
        self.assertEqual(
            cluster["queued_starter_record"],
            "docs/reproducibility/research-cycle-next-metaheuristic-experiment.md",
        )
        self.assertEqual(cluster["claim_status_before_execution"], "hypothesis")
        self.assertIn("ils_p2_block_default", cluster["required_controls"])
        self.assertEqual(cluster["queue_binding"]["status"], "queued")
        self.assertEqual(
            cluster["literature_basis_details"][0]["support_type"],
            "direct_cars_tcrp_or_variant",
        )
        self.assertEqual(
            cluster["literature_basis_details"][1]["support_type"],
            "adjacent_method_or_foundation",
        )
        matrix_entries = cluster["method_matrix_entries"]
        self.assertEqual(len(matrix_entries), 3)
        self.assertTrue(all(entry["status"] == "available" for entry in matrix_entries))
        self.assertEqual(matrix_entries[0]["method_family"], "iterated_local_search")
        self.assertEqual(
            matrix_entries[0]["extraction_status"],
            "ledger_summary_only_not_full_paper_extraction",
        )
        self.assertIn("not_extracted", matrix_entries[0]["benchmark_detail_status"])
        self.assertEqual(
            cluster["control_requirements"][0]["source_registry"],
            "baseline_manifest.control_registry",
        )
        self.assertIn(
            "new_heuristic_result",
            cluster["promotion_requirements"]["allowed_result_labels"],
        )
        self.assertIn("three-instance exact-anchored smoke", cluster["minimum_evidence_before_interpretation"])
        self.assertIn("scripts/create_research_cycle_record.py", cluster["record_command"])
        self.assertIn("--axis metaheuristics", cluster["record_command"])
        self.assertTrue(
            any("inspect_research_cycle_queue.py --cycle-label next_metaheuristic_experiment" in command
                for command in cluster["start_commands"])
        )
        self.assertTrue(
            any("check_research_cycle_readiness.py" in command for command in cluster["start_commands"])
        )
        portfolio = payload["portfolio_summary"]
        self.assertEqual(portfolio["total_clusters"], 1)
        self.assertEqual(portfolio["by_axis"], {"metaheuristics": 1})
        self.assertEqual(portfolio["queue_binding_counts"], {"queued": 1})
        self.assertEqual(
            portfolio["clusters_by_queued_cycle"],
            {"next_metaheuristic_experiment": ["ILS and VNS"]},
        )
        self.assertEqual(portfolio["nonqueued_clusters"], [])
        self.assertEqual(portfolio["cycle_selection_warning"], "")
        self.assertIn("planning metadata only", portfolio["evidence_boundary"])
        matrix_summary = payload["method_matrix_summary"]
        self.assertEqual(matrix_summary["path"], "docs/literature/literature-method-matrix.csv")
        self.assertEqual(matrix_summary["row_count"], 38)
        self.assertEqual(matrix_summary["selected_source_count"], 3)
        self.assertEqual(
            matrix_summary["support_type_counts"],
            {"adjacent_method_or_foundation": 17, "direct_cars_tcrp_or_variant": 21},
        )
        self.assertEqual(
            matrix_summary["selected_extraction_status_counts"],
            {"ledger_summary_only_not_full_paper_extraction": 3},
        )
        self.assertIn("variable_neighborhood_search", matrix_summary["selected_method_families"])
        self.assertIn("ledger-level extraction", matrix_summary["evidence_boundary"])

    def test_payload_portfolio_summarizes_all_clusters_and_contested_cycles(self) -> None:
        protocol = inspector.load_protocol(ROOT)
        clusters = inspector.select_clusters(protocol)

        payload = inspector.build_payload(ROOT, protocol, clusters)
        portfolio = payload["portfolio_summary"]

        self.assertEqual(portfolio["total_clusters"], 7)
        self.assertEqual(portfolio["by_axis"]["metaheuristics"], 5)
        self.assertEqual(portfolio["by_axis"]["local_search"], 1)
        self.assertEqual(portfolio["by_axis"]["problem_variations"], 1)
        self.assertEqual(portfolio["queue_binding_counts"], {"not_in_immediate_queue": 3, "queued": 4})
        self.assertEqual(
            portfolio["clusters_by_queued_cycle"]["next_metaheuristic_experiment"],
            ["ILS and VNS", "GRASP plus VND/VNS construction"],
        )
        self.assertEqual(
            portfolio["nonqueued_clusters"],
            ["ACO", "Automatic configuration", "Matheuristic repair"],
        )
        self.assertIn("next_metaheuristic_experiment", portfolio["contested_queued_cycles"])
        self.assertIn("choose one hypothesis", portfolio["cycle_selection_warning"])
        self.assertEqual(payload["method_matrix_summary"]["selected_source_count"], 21)
        self.assertIn(
            "automatic_algorithm_configuration",
            payload["method_matrix_summary"]["selected_method_families"],
        )

    def test_payload_for_nonqueued_cluster_uses_literature_label(self) -> None:
        protocol = inspector.load_protocol(ROOT)
        clusters = inspector.select_clusters(protocol, "ACO")

        payload = inspector.build_payload(ROOT, protocol, clusters)
        cluster = payload["selected_clusters"][0]

        self.assertEqual(payload["missing_paths"], [])
        self.assertEqual(cluster["queued_cycle"], "")
        self.assertEqual(cluster["queued_starter_record"], "")
        self.assertEqual(cluster["queue_binding"]["status"], "not_in_immediate_queue")
        self.assertIn("--cycle-label literature-aco", cluster["record_command"])
        self.assertFalse(cluster["control_requirements"][-1]["required"])
        self.assertEqual(cluster["control_requirements"][-1]["condition"], "where budget allows")
        self.assertIn("ACO literature supports method diversity only", cluster["promotion_boundary"])

    def test_cli_json_outputs_selected_cluster(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--cluster", "Segment-aware local search", "--json"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

        payload = json.loads(completed.stdout)
        cluster = payload["selected_clusters"][0]

        self.assertEqual(payload["selected_cluster_count"], 1)
        self.assertEqual(cluster["recommended_axis"], "local_search")
        self.assertEqual(cluster["queued_cycle"], "local_search_move_ablation_next")
        self.assertIn("local_search_no_new_move_control", cluster["required_controls"])
        self.assertEqual(
            cluster["control_requirements"][0]["source_registry"],
            "local_search_move_ablation_gate",
        )

    def test_cli_list_outputs_concise_cluster_inventory(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--list"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertIn("Literature clusters:", completed.stdout)
        self.assertIn("ILS and VNS | axis=metaheuristics | queue=queued", completed.stdout)
        self.assertIn("ACO | axis=metaheuristics | queue=not_in_immediate_queue", completed.stdout)
        self.assertIn("Summary by axis:", completed.stdout)
        self.assertIn('"metaheuristics": 5', completed.stdout)
        self.assertIn("Method matrix: 38 rows", completed.stdout)
        self.assertIn("Method matrix boundary:", completed.stdout)
        self.assertIn("Warning: Multiple literature clusters map", completed.stdout)

    def test_cli_human_output_preserves_hypothesis_boundary(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--cluster", "Automatic configuration"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertIn("Cluster: Automatic configuration", completed.stdout)
        self.assertIn("Portfolio summary:", completed.stdout)
        self.assertIn("Method matrix summary:", completed.stdout)
        self.assertIn("method matrix entries:", completed.stdout)
        self.assertIn("nonqueued clusters: Automatic configuration", completed.stdout)
        self.assertIn("claim status before execution: hypothesis", completed.stdout)
        self.assertIn("Configuration can overfit", completed.stdout)
        self.assertIn("train/confirmation split", completed.stdout)

    def test_cli_rejects_unknown_cluster(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--cluster", "missing cluster"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(completed.returncode, 2)
        self.assertIn("unknown literature cluster", completed.stderr)


if __name__ == "__main__":
    unittest.main()
