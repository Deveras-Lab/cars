from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.baselines import build_baseline_manifest


class BaselineManifestTests(unittest.TestCase):
    def test_manifest_captures_paper_table_scope(self) -> None:
        manifest = build_baseline_manifest(ROOT)

        self.assertEqual(manifest["schema_version"], 1)
        self.assertEqual(manifest["paper_tables"]["combined"]["summary"]["count"], 58)
        self.assertEqual(
            manifest["scientific_status"]["noneuclidean"]["status"],
            "primary_validation_track",
        )
        self.assertEqual(
            manifest["scientific_status"]["euclidean"]["status"],
            "unresolved_instance_semantics",
        )

    def test_manifest_summarizes_known_exact_artifacts(self) -> None:
        manifest = build_baseline_manifest(ROOT)
        artifacts = {artifact["label"]: artifact for artifact in manifest["artifacts"]}

        exact = artifacts["rust_exact_noneuclidean_upto14"]
        self.assertEqual(exact["row_count"], 17)
        self.assertEqual(exact["ok_count"], 17)
        self.assertEqual(exact["matches_paper_memetic"], 17)
        self.assertEqual(exact["class_counts"]["noneuclidean"], 17)

        euclidean = artifacts["rust_exact_euclidean_upto14"]
        self.assertEqual(euclidean["class_counts"]["euclidean"], 17)
        self.assertGreater(euclidean["below_paper_glpk"], 0)

    def test_manifest_records_current_heuristic_control_registry(self) -> None:
        manifest = build_baseline_manifest(ROOT)
        registry = manifest["control_registry"]
        controls = {control["label"]: control for control in registry["heuristic_controls"]}

        self.assertEqual(registry["primary_validation_track"], "noneuclidean_exact_known")
        self.assertEqual(registry["exact_reference_artifact"], "rust_exact_noneuclidean_upto14")
        self.assertEqual(
            registry["euclidean_boundary"],
            "diagnostic_only_until_EUC_2D_VECTOR_semantics_are_resolved",
        )
        self.assertEqual(
            set(registry["required_for_new_metaheuristic_cycle"]),
            {"ils_p2_block_default", "grasp_rcl2_lsp1", "memetic_p50_lp1"},
        )
        self.assertNotIn(
            "asymmetric_travel_grasp_vnd_r10_b600_b1200",
            registry["required_for_new_metaheuristic_cycle"],
        )
        self.assertNotIn(
            "topology_return_cost_ils_return_cost_b600_b1200",
            registry["required_for_new_metaheuristic_cycle"],
        )

        self.assertEqual(controls["ils_p2_block_default"]["status"], "current_control")
        self.assertEqual(
            controls["ils_p2_block_default"]["role"],
            "current_best_hard_budget_heuristic_control",
        )
        self.assertEqual(controls["ils_p2_block_default"]["runner"], "scripts/run_hard_budget_sweep.py")
        self.assertEqual(controls["ils_p2_block_default"]["runner_config_flag"], "--ils-config")
        self.assertEqual(
            controls["ils_p2_block_default"]["runner_config"],
            "ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert",
        )
        self.assertEqual(controls["grasp_rcl2_lsp1"]["role"], "historical_grasp_vnd_control")
        self.assertEqual(controls["grasp_rcl2_lsp1"]["runner_config_flag"], "--grasp-config")
        self.assertEqual(controls["grasp_rcl2_lsp1"]["runner_config"], "grasp_rcl2_lsp1:100:2:1")
        self.assertEqual(
            controls["memetic_p50_lp1"]["role"],
            "local_memetic_comparator_not_original_sbpo_implementation",
        )
        self.assertEqual(controls["memetic_p50_lp1"]["runner_config_flag"], "--memetic-config")
        self.assertEqual(controls["memetic_p50_lp1"]["runner_config"], "memetic_p50_lp1:50:100:1")
        for control in controls.values():
            self.assertEqual(control["summary_status"], "available")
            self.assertEqual(control["summary"]["work_units_kind"], "solution_cost_calls")
            self.assertEqual(control["summary"]["evidence_label"], "new_heuristic_result")

    def test_manifest_records_scoped_variant_comparators_separately(self) -> None:
        manifest = build_baseline_manifest(ROOT)
        registry = manifest["control_registry"]
        comparators = {
            comparator["label"]: comparator
            for comparator in registry["scoped_variant_comparators"]
        }

        comparator = comparators["asymmetric_travel_grasp_vnd_r10_b600_b1200"]
        self.assertEqual(comparator["variation"], "asymmetric_travel_costs")
        self.assertEqual(comparator["algorithm"], "grasp_vnd")
        self.assertEqual(
            comparator["recommended_comparator"],
            {"algorithm": "grasp_vnd", "config_label": "grasp_rcl2_lsp1"},
        )
        self.assertEqual(
            comparator["compared_against"],
            [{"algorithm": "ils", "config_label": "ils_p2_block_default"}],
        )
        self.assertEqual(
            comparator["scenario_config"],
            "experiments/configs/asymmetric_travel_smoke_scenarios_v1.json",
        )
        self.assertEqual(comparator["status"], "scoped_comparator_not_global_baseline")
        self.assertEqual(comparator["primary_track"], "noneuclidean_exact_known")
        self.assertEqual(comparator["summary_status"], "available")
        self.assertEqual(comparator["scope"]["budgets"], [600, 1200])
        self.assertEqual(comparator["scope"]["instance_class"], "noneuclidean")
        self.assertEqual(comparator["scope"]["instance_count"], 6)
        self.assertEqual(comparator["scope"]["work_units_kind"], "solution_cost_calls")
        self.assertEqual(
            comparator["scope"]["comparison_basis"],
            "equal_cap_not_equal_consumed_evaluations",
        )
        self.assertIn("not a global CaRS baseline", comparator["limits"])
        self.assertEqual(
            set(comparator["evidence_labels"]),
            {"new_variant_exact_result", "new_variant_heuristic_result"},
        )

        topology = comparators["topology_return_cost_ils_return_cost_b600_b1200"]
        self.assertEqual(topology["variation"], "topology_dependent_return_costs")
        self.assertEqual(topology["algorithm"], "ils_return_cost")
        self.assertEqual(
            topology["recommended_comparator"],
            {"algorithm": "ils_return_cost", "config_label": "alns_return_cost_regret"},
        )
        self.assertEqual(
            topology["scenario_config"],
            "experiments/configs/topology_return_cost_smoke_scenarios_v1.json",
        )
        self.assertEqual(topology["status"], "scoped_comparator_not_global_baseline")
        self.assertEqual(topology["primary_track"], "noneuclidean_exact_known")
        self.assertEqual(topology["summary_status"], "available")
        self.assertEqual(topology["scope"]["budgets"], [600, 1200])
        self.assertEqual(topology["scope"]["instance_class"], "noneuclidean")
        self.assertEqual(topology["scope"]["instance_count"], 6)
        self.assertEqual(topology["scope"]["work_units_kind"], "solution_cost_calls")
        self.assertIn("not a global CaRS baseline", topology["limits"])
        self.assertIn("mixed", topology["interpretation"])
        self.assertEqual(
            set(topology["evidence_labels"]),
            {"new_variant_exact_result", "new_variant_heuristic_result"},
        )


if __name__ == "__main__":
    unittest.main()
