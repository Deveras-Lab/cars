from __future__ import annotations

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
ROADMAP = ROOT / "docs" / "reproducibility" / "next-session-roadmap.md"


class NextSessionRoadmapTests(unittest.TestCase):
    def test_roadmap_preserves_required_evidence_boundaries(self) -> None:
        text = ROADMAP.read_text(encoding="utf-8")

        required_terms = [
            "non-Euclidean",
            "Euclidean",
            "diagnostic_evidence",
            "new_heuristic_result",
            "new_variant_exact_result",
            "validated_compatibility",
            "validated_reproduction",
            "original CaRS benchmark",
            "Anti-Claims",
        ]
        for term in required_terms:
            with self.subTest(term=term):
                self.assertIn(term, text)

    def test_start_of_session_checklist_preserves_research_cycle_gates(self) -> None:
        text = ROADMAP.read_text(encoding="utf-8")
        checklist_start = text.index("## Start-of-Session Checklist")
        checklist_end = text.index("## Anti-Claims", checklist_start)
        checklist = text[checklist_start:checklist_end]
        normalized_checklist = re.sub(r"\s+", " ", checklist)

        required_terms = [
            "git status --short",
            "files belong to the current cycle",
            "metaheuristic, local search, or problem variation",
            "hypothesis",
            "failure mode",
            "validation set",
            "scripts/inspect_next_session_preflight.py",
            "starter-record readiness",
            "scripts/inspect_literature_traceability.py",
            "literature support as performance evidence",
            "method-matrix entries",
            "scripts/inspect_direct_benchmark_extraction.py",
            "extraction task list",
            "research hypothesis registry",
            "scripts/inspect_research_hypotheses.py",
            "candidate_id",
            "work_units_kind=research_hypothesis_rows",
            "docs/reproducibility/research-cycle-record-template.md",
            "baseline manifest",
            "experiments/baselines/baseline_manifest.json",
            "exact references enabled where feasible",
            "non-Euclidean instances",
            "Record seeds, budget, scenario config, and output paths",
            "minimum experiment metrics contract",
            "docs/reproducibility/experiment-metrics-contract.md",
            "experiments/protocols/experiment_metrics_contract_v1.json",
            "research-cycle execution-readiness preflight",
            "scripts/check_research_cycle_readiness.py",
            "raw, by-instance, summary, and pairwise outputs",
            "roadmap and artifact index",
            "focused tests and the full Python suite",
            "Rust tests when Rust code, parser semantics, or exact-baseline claims",
            "Euclidean results diagnostic",
            "docs/reproducibility/metaheuristic-experiment-gate.md",
        ]
        for term in required_terms:
            with self.subTest(term=term):
                self.assertIn(term, normalized_checklist)

    def test_referenced_local_artifacts_exist(self) -> None:
        text = ROADMAP.read_text(encoding="utf-8")
        referenced_paths = sorted(
            {
                match.group(0).rstrip("`.,)")
                for match in re.finditer(
                    r"(?:docs|experiments|data|scripts|src|tests)/[A-Za-z0-9_./-]+",
                    text,
                )
            }
        )

        required_paths = {
            "docs/theory/cars_variant.md",
            "docs/theory/topology_dependent_return_costs_variant.md",
            "docs/reproducibility/topology-dependent-return-costs-formalization-report.md",
            "docs/reproducibility/reproducibility-artifact-index.md",
            "docs/reproducibility/original-benchmark-framing.md",
            "docs/reproducibility/research-platform-readiness-audit.md",
            "docs/literature/literature-method-matrix.csv",
            "docs/literature/direct-benchmark-extraction-protocol.md",
            "docs/literature/direct-benchmark-extraction-template.csv",
            "docs/reproducibility/research-hypothesis-registry.md",
            "docs/reproducibility/reproducibility-hygiene-validator-report.md",
            "docs/reproducibility/experiment-metrics-contract.md",
            "docs/reproducibility/research-cycle-record-template.md",
            "docs/reproducibility/equal-budget-pairwise-analysis-report.md",
            "experiments/protocols/research_cycle_record_template_v1.json",
            "experiments/protocols/experiment_metrics_contract_v1.json",
            "experiments/protocols/research_hypothesis_registry_v1.json",
            "experiments/baselines/baseline_manifest.json",
            "docs/reproducibility/grasp-variant-equal-budget-v1-report.md",
            "docs/reproducibility/ils-structural-ablation-report.md",
            "docs/reproducibility/ils-acceptance-ablation-report.md",
            "docs/reproducibility/ils-threshold-acceptance-report.md",
            "docs/reproducibility/ils-block-reinsert-report.md",
            "docs/reproducibility/ils-block-reinsert-confirmation-report.md",
            "docs/reproducibility/ils-alns-light-report.md",
            "docs/reproducibility/ils-alns-fixed-pair-report.md",
            "docs/reproducibility/ils-adaptive-alns-report.md",
            "docs/reproducibility/ils-adaptive-alns-reward-report.md",
            "docs/reproducibility/ils-adaptive-alns-fallback-report.md",
            "docs/reproducibility/ils-adaptive-alns-penalty-report.md",
            "docs/reproducibility/ils-annealed-acceptance-report.md",
            "docs/reproducibility/ils-segment-cost-alns-report.md",
            "docs/reproducibility/ils-segment-rebuild-dp-report.md",
            "docs/reproducibility/return-set-variation-smoke-report.md",
            "docs/reproducibility/return-set-variation-replication-report.md",
            "docs/reproducibility/return-set-variation-heuristic-comparison-report.md",
            "docs/reproducibility/return-set-variation-budget-extension-report.md",
            "docs/reproducibility/return-set-variation-full17-report.md",
            "docs/reproducibility/return-set-variation-full17-statistics-report.md",
            "docs/reproducibility/metaheuristic-experiment-gate.md",
            "docs/reproducibility/city-car-availability-grasp-construction-gate.md",
            "docs/reproducibility/euc2d-vector-semantics-sweep-report.md",
            "experiments/runs/ils_segment_cost_alns_v1_summary.csv",
            "experiments/runs/ils_segment_cost_alns_v1_pairwise_summary.csv",
            "experiments/runs/ils_segment_rebuild_dp_v1_summary.csv",
            "experiments/runs/ils_segment_rebuild_dp_v1_pairwise_summary.csv",
            "experiments/protocols/return_set_variation_explicit_v1.json",
            "experiments/protocols/city_car_availability_grasp_construction_gate_v1.json",
            "experiments/protocols/research_platform_readiness_v1.json",
            "experiments/runs/return_set_variation_config_heuristic_smoke.csv",
            "experiments/runs/return_set_variation_config_heuristic_r10_b600.csv",
            "experiments/runs/return_set_variation_config_heuristic_r10_b600_by_instance.csv",
            "experiments/runs/return_set_variation_config_heuristic_r10_b600_summary.csv",
            "experiments/runs/return_set_variation_grasp_ils_r10_b600.csv",
            "experiments/runs/return_set_variation_grasp_ils_r10_b600_by_instance.csv",
            "experiments/runs/return_set_variation_grasp_ils_r10_b600_summary.csv",
            "experiments/runs/return_set_variation_grasp_ils_r10_b600_pairwise.csv",
            "experiments/runs/return_set_variation_grasp_ils_r10_b600_pairwise_summary.csv",
            "experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600.csv",
            "experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600_by_instance.csv",
            "experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600_summary.csv",
            "experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600_pairwise.csv",
            "experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600_pairwise_summary.csv",
            "experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200.csv",
            "experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200_by_instance.csv",
            "experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200_summary.csv",
            "experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200_pairwise.csv",
            "experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200_pairwise_summary.csv",
            "experiments/protocols/return_set_variation_dynamic_v1.json",
            "experiments/runs/return_set_variation_grasp_ils_17inst_r10_b600.csv",
            "experiments/runs/return_set_variation_grasp_ils_17inst_r10_b600_by_instance.csv",
            "experiments/runs/return_set_variation_grasp_ils_17inst_r10_b600_summary.csv",
            "experiments/runs/return_set_variation_grasp_ils_17inst_r10_b600_pairwise.csv",
            "experiments/runs/return_set_variation_grasp_ils_17inst_r10_b600_pairwise_summary.csv",
            "experiments/runs/return_set_variation_grasp_ils_17inst_r10_b1200.csv",
            "experiments/runs/return_set_variation_grasp_ils_17inst_r10_b1200_by_instance.csv",
            "experiments/runs/return_set_variation_grasp_ils_17inst_r10_b1200_summary.csv",
            "experiments/runs/return_set_variation_grasp_ils_17inst_r10_b1200_pairwise.csv",
            "experiments/runs/return_set_variation_grasp_ils_17inst_r10_b1200_pairwise_summary.csv",
            "experiments/runs/return_set_variation_full17_statistical_summary.csv",
            "scripts/analyze_return_set_statistics.py",
            "scripts/validate_reproducibility_hygiene.py",
            "scripts/check_research_cycle_readiness.py",
            "scripts/inspect_next_session_preflight.py",
            "scripts/inspect_literature_traceability.py",
            "scripts/inspect_direct_benchmark_extraction.py",
            "scripts/inspect_research_hypotheses.py",
            "data/instances/noneuclidean/Mauritania10n.car",
            "data/instances/noneuclidean/Bolivia10n.car",
            "data/instances/noneuclidean/Angola12n.car",
            "data/instances/noneuclidean/Colombia11n.car",
            "data/instances/noneuclidean/AfricaSul11n.car",
            "data/instances/noneuclidean/Niger12n.car",
            "scripts/run_hard_budget_sweep.py",
            "scripts/run_return_set_variation_smoke.py",
        }
        self.assertTrue(required_paths.issubset(set(referenced_paths)))

        missing = [path for path in required_paths if not (ROOT / path).exists()]
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()
