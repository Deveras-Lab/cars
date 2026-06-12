from __future__ import annotations

import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
READINESS_JSON = ROOT / "experiments" / "protocols" / "research_platform_readiness_v1.json"
READINESS_REPORT = ROOT / "docs" / "reproducibility" / "research-platform-readiness-audit.md"
ROADMAP = ROOT / "docs" / "reproducibility" / "next-session-roadmap.md"


def _normalized_text(path: Path) -> str:
    return re.sub(r"\s+", " ", path.read_text(encoding="utf-8")).lower()


class ResearchPlatformReadinessTests(unittest.TestCase):
    def test_readiness_manifest_preserves_scientific_boundaries(self) -> None:
        with READINESS_JSON.open(encoding="utf-8") as handle:
            manifest = json.load(handle)

        self.assertEqual(manifest["status"], "active")
        self.assertEqual(manifest["evidence_label"], "diagnostic_evidence")
        self.assertEqual(
            manifest["overall_assessment"],
            "ready_for_incremental_noneuclidean_research_not_goal_complete",
        )
        self.assertIn("validated_compatibility", manifest["evidence_classes"])
        self.assertIn("validated_reproduction", manifest["evidence_classes"])
        self.assertIn("diagnostic_evidence", manifest["evidence_classes"])
        self.assertIn("new_heuristic_result", manifest["evidence_classes"])
        self.assertIn("new_variant_exact_result", manifest["evidence_classes"])
        self.assertIn("new_variant_heuristic_support", manifest["evidence_classes"])
        self.assertIn("new_variant_heuristic_result", manifest["evidence_classes"])
        self.assertIn(
            "new_variant_heuristic_result_without_exact_reference",
            manifest["evidence_classes"],
        )
        self.assertIn("hypothesis", manifest["evidence_classes"])
        framing = manifest["benchmark_framing"]
        self.assertEqual(framing["status"], "original_benchmark_inspired_by_sbpo2025")
        self.assertEqual(framing["framing_report"], "docs/reproducibility/original-benchmark-framing.md")
        self.assertIn("local original benchmark", framing["decision"])
        self.assertIn("original GLPK model files", " ".join(framing["non_equivalence_reasons"]))
        self.assertIn("successful Euclidean table reproduction", " ".join(framing["forbidden_global_claims"]))
        self.assertIn(
            "docs/reproducibility/original-benchmark-framing.md",
            manifest["core_protocols"],
        )
        legacy = manifest["legacy_evidence_classes"][0]
        self.assertEqual(legacy["label"], "validated_reproduction")
        self.assertEqual(legacy["replacement_for_new_reports"], "validated_compatibility")

        tracks = {track["track"]: track for track in manifest["scientific_tracks"]}
        self.assertEqual(
            tracks["sbpo_noneuclidean_explicit_matrix"]["status"],
            "primary_validation_ready",
        )
        self.assertEqual(
            tracks["sbpo_euclidean_euc2d_vector"]["status"],
            "historical_comparability_limited",
        )
        self.assertIn(
            "do not claim Euclidean reproduction",
            " ".join(tracks["sbpo_euclidean_euc2d_vector"]["limits"]),
        )

        axes = {axis["axis"]: axis for axis in manifest["research_axes"]}
        self.assertEqual(axes["metaheuristics"]["readiness"], "ready_with_controls_and_gates")
        self.assertEqual(
            axes["local_search"]["readiness"],
            "ready_for_incremental_moves_and_ablations",
        )
        self.assertEqual(
            axes["problem_variations"]["readiness"],
            "three_variants_active_with_scoped_evidence",
        )
        self.assertEqual(
            set(axes["problem_variations"]["implemented_variants"]),
            {
                "arbitrary_return_city_set",
                "city_car_pickup_availability",
                "asymmetric_travel_costs",
            },
        )
        self.assertIn(
            "docs/theory/asymmetric_travel_costs_variant.md",
            axes["problem_variations"]["evidence"],
        )
        self.assertIn(
            "docs/reproducibility/asymmetric-travel-confirm-r10-b600-b1200-report.md",
            axes["problem_variations"]["evidence"],
        )
        self.assertEqual(
            axes["experiment_infrastructure"]["readiness"],
            "usable_with_hygiene_risk",
        )
        self.assertIn("ils_p2_block_default", axes["metaheuristics"]["current_controls"])
        self.assertIn("grasp_rcl2_lsp1", axes["metaheuristics"]["current_controls"])
        self.assertIn(
            "docs/reproducibility/metaheuristic-experiment-gate.md",
            axes["metaheuristics"]["evidence"],
        )

        anti_claims = " ".join(manifest["anti_claims"])
        self.assertIn("Do not claim the broad project objective is complete", anti_claims)
        self.assertIn("full reproduction of the original SBPO 2025 benchmark", anti_claims)
        self.assertIn("Do not claim Euclidean reproduction is complete", anti_claims)
        self.assertIn("local GNU GLPK 5.0 is the original GLPK environment", anti_claims)
        self.assertIn("Do not label new variant results as SBPO 2025 reproduction", anti_claims)

        gates = " ".join(manifest["minimum_next_session_gates"])
        required_gate_terms = [
            "identify research axis",
            "git status",
            "cycle-owned changes",
            "create or update research-cycle record",
            "hypothesis and failure mode",
            "comparison controls",
            "baseline manifest",
            "non-Euclidean explicit-matrix",
            "exact references",
            "record seeds",
            "scenario config",
            "minimum experiment metrics contract",
            "execution-readiness preflight",
            "raw CSV plus summary and pairwise outputs",
            "roadmap and artifact index",
            "full Python suite",
            "Rust tests if Rust code or exact-baseline claims are touched",
            "Euclidean claims diagnostic or local-semantics-only",
        ]
        for term in required_gate_terms:
            with self.subTest(gate_term=term):
                self.assertIn(term, gates)

        sessions = {session["name"]: session for session in manifest["recommended_next_sessions"]}
        hygiene_session = sessions["protocol_result_hygiene_validator"]
        self.assertEqual(hygiene_session["status"], "initial_validator_implemented")
        self.assertIn(
            "scripts/validate_reproducibility_hygiene.py",
            hygiene_session["implemented_artifacts"],
        )
        session_axes = {session["axis"] for session in manifest["recommended_next_sessions"]}
        self.assertTrue(
            {"metaheuristics", "local_search", "problem_variations", "experiment_infrastructure"}.issubset(
                session_axes
            )
        )
        self.assertEqual(
            sessions["local_search_move_ablation_next"]["evidence_base"],
            "docs/reproducibility/local-search-ablation-report.md",
        )
        self.assertEqual(
            sessions["next_metaheuristic_experiment"]["required_gate"],
            "docs/reproducibility/metaheuristic-experiment-gate.md",
        )
        self.assertEqual(
            sessions["local_search_move_ablation_next"]["required_gate"],
            "docs/reproducibility/local-search-move-ablation-gate.md",
        )
        self.assertEqual(
            sessions["next_formal_variation"]["required_gate"],
            "docs/reproducibility/problem-variation-formalization-gate.md",
        )

    def test_readiness_manifest_references_existing_artifacts(self) -> None:
        with READINESS_JSON.open(encoding="utf-8") as handle:
            manifest = json.load(handle)

        paths: list[str] = [manifest["report"], *manifest["core_protocols"]]
        for track in manifest["scientific_tracks"]:
            paths.extend(track["evidence"])
        for axis in manifest["research_axes"]:
            paths.extend(axis["evidence"])
        for session in manifest["recommended_next_sessions"]:
            for key, value in session.items():
                if not (
                    key.startswith("required")
                    or key == "evidence_base"
                    or key == "implemented_artifacts"
                ):
                    continue
                if isinstance(value, list):
                    paths.extend(value)
                else:
                    paths.append(value)

        missing = [path for path in paths if not (ROOT / path).exists()]
        self.assertEqual(missing, [])

    def test_readiness_report_states_not_complete_and_non_euclidean_boundary(self) -> None:
        text = READINESS_REPORT.read_text(encoding="utf-8")
        normalized_text = _normalized_text(READINESS_REPORT)

        self.assertIn("not a new benchmark result", text)
        self.assertIn("does not close the broad project goal", text)
        self.assertIn("original CaRS benchmark and research platform inspired by SBPO 2025", text)
        self.assertIn(
            "local gnu glpk 5.0 is not verified as the original solver environment",
            normalized_text,
        )
        self.assertIn("non-Euclidean explicit-matrix instances", text)
        self.assertIn(
            "euclidean track is a historical comparability limit",
            normalized_text,
        )
        self.assertIn("Asymmetric travel-cost variation", text)
        self.assertIn("no longer a next-formalization candidate", text)
        self.assertIn("inspect `git status --short`", text)
        self.assertIn("list which files belong to the cycle", text)
        self.assertIn("Do not claim", text)

    def test_minimum_next_session_gates_are_reflected_in_human_handoffs(self) -> None:
        with READINESS_JSON.open(encoding="utf-8") as handle:
            manifest = json.load(handle)

        report_text = _normalized_text(READINESS_REPORT)
        roadmap_text = _normalized_text(ROADMAP)
        gate_expectations = {
            "identify research axis": (
                ["identify the axis"],
                ["identify the axis"],
            ),
            "inspect git status and list cycle-owned changes": (
                ["git status --short", "files belong to the cycle"],
                ["git status --short", "files belong to the current cycle"],
            ),
            "create or update research-cycle record": (
                ["create or update a research-cycle record", "create_research_cycle_record.py"],
                ["create or update a research-cycle record", "create_research_cycle_record.py"],
            ),
            "state hypothesis and failure mode": (
                ["hypothesis and failure mode"],
                ["hypothesis", "failure mode"],
            ),
            "choose comparison controls from baseline manifest": (
                ["baseline manifest", "comparison controls"],
                ["baseline manifest", "comparison controls"],
            ),
            "use non-Euclidean explicit-matrix instances first": (
                ["non-euclidean explicit-matrix instances first"],
                ["non-euclidean instances"],
            ),
            "keep exact references enabled where feasible": (
                ["exact references enabled where feasible"],
                ["exact references enabled where feasible"],
            ),
            "record seeds, budget, scenario config, and output paths": (
                ["record seeds", "budget", "scenario config", "output paths"],
                ["record seeds", "budget", "scenario config", "output paths"],
            ),
            "apply minimum experiment metrics contract": (
                ["minimum experiment metrics contract", "experiment-metrics-contract.md"],
                ["minimum experiment metrics contract", "experiment-metrics-contract.md"],
            ),
            "run research-cycle execution-readiness preflight": (
                ["execution-readiness preflight", "check_research_cycle_readiness.py"],
                ["execution-readiness preflight", "check_research_cycle_readiness.py"],
            ),
            "write raw CSV plus summary and pairwise outputs when stochastic": (
                ["raw csv plus summary and pairwise outputs when stochastic"],
                ["raw", "summary", "pairwise outputs when stochastic"],
            ),
            "update roadmap and artifact index": (
                ["roadmap and artifact index"],
                ["roadmap and artifact index"],
            ),
            "run focused tests and full Python suite": (
                ["focused tests", "full python suite"],
                ["focused tests", "full python suite"],
            ),
            "run Rust tests if Rust code or exact-baseline claims are touched": (
                ["rust tests", "parser semantics", "exact-baseline claims"],
                ["rust tests", "parser semantics", "exact-baseline claims"],
            ),
            "keep Euclidean claims diagnostic or local-semantics-only": (
                ["euclidean claims diagnostic or local-semantics-only"],
                ["euclidean results diagnostic or local-semantics-only"],
            ),
        }

        gates = set(manifest["minimum_next_session_gates"])
        self.assertEqual(set(gate_expectations), gates)
        for gate, (report_terms, roadmap_terms) in gate_expectations.items():
            with self.subTest(gate=gate, document="readiness_report"):
                for term in report_terms:
                    self.assertIn(term.lower(), report_text)
            with self.subTest(gate=gate, document="roadmap"):
                for term in roadmap_terms:
                    self.assertIn(term.lower(), roadmap_text)


if __name__ == "__main__":
    unittest.main()
