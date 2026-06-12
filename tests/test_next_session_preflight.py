from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "inspect_next_session_preflight.py"

spec = importlib.util.spec_from_file_location("inspect_next_session_preflight", SCRIPT)
assert spec is not None
preflight = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = preflight
spec.loader.exec_module(preflight)


class NextSessionPreflightTests(unittest.TestCase):
    def test_default_payload_selects_next_cycle_and_preserves_boundaries(self) -> None:
        payload = preflight.build_payload(ROOT)

        self.assertEqual(payload["preflight_version"], "research_start_preflight_v1")
        self.assertEqual(payload["protocol_label"], "next_session_preflight_v1")
        self.assertEqual(payload["status"], "execution_ready_for_selected_cycles")
        self.assertEqual(payload["evidence_label"], "diagnostic_evidence")
        self.assertEqual(payload["missing_paths"], [])
        self.assertIn("does not execute experiments", payload["purpose"])
        self.assertIn("scripts/inspect_next_session_preflight.py", payload["evidence_scope"]["scripts_used"])
        self.assertIn("scripts/check_research_cycle_readiness.py", payload["evidence_scope"]["scripts_used"])
        self.assertIn("scripts/inspect_direct_benchmark_extraction.py", payload["evidence_scope"]["scripts_used"])
        self.assertIn("scripts/inspect_research_hypotheses.py", payload["evidence_scope"]["scripts_used"])
        self.assertIn(
            "docs/literature/direct-benchmark-extraction-template.csv",
            payload["evidence_scope"]["files_read"],
        )
        self.assertIn(
            "docs/reproducibility/research-hypothesis-registry.md",
            payload["evidence_scope"]["files_read"],
        )
        self.assertIn(
            "docs/reproducibility/original-benchmark-framing.md",
            payload["evidence_scope"]["files_read"],
        )

        boundary = payload["scientific_boundary"]
        self.assertEqual(
            boundary["benchmark_framing"]["status"],
            "original_benchmark_inspired_by_sbpo2025",
        )
        self.assertIn("original CaRS benchmark", boundary["benchmark_framing"]["allowed_global_claim"])
        self.assertEqual(boundary["primary_validation"]["track"], "sbpo_noneuclidean_explicit_matrix")
        self.assertEqual(
            boundary["euclidean_boundary"]["status"],
            "historical_comparability_limited",
        )
        self.assertIn(
            "original EUC_2D/VECTOR",
            " ".join(boundary["euclidean_boundary"]["paper_equivalence_requires"]),
        )
        readiness = payload["readiness_summary"]
        self.assertEqual(
            readiness["benchmark_framing_status"],
            "original_benchmark_inspired_by_sbpo2025",
        )
        self.assertEqual(readiness["noneuclidean_track_status"], "primary_validation_ready")
        self.assertEqual(readiness["euclidean_track_status"], "historical_comparability_limited")
        self.assertIn("do not claim Euclidean reproduction", " ".join(readiness["euclidean_limits"]))

        selected = payload["queue_summary"]["selected_cycles"]
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["cycle_label"], "next_metaheuristic_experiment")
        self.assertEqual(selected[0]["axis"], "metaheuristics")
        self.assertIn("--candidate-id mh_gvns_route_segment_order", selected[0]["record_command"])
        self.assertEqual(payload["selected_candidate"]["candidate_id"], "mh_gvns_route_segment_order")
        self.assertEqual(payload["cycle_readiness"][0]["status"], "ready")
        self.assertEqual(payload["cycle_readiness"][0]["issue_count"], 0)
        self.assertEqual(payload["record_readiness"]["status"], "ready")
        self.assertEqual(payload["record_readiness"]["issues"], [])
        self.assertIn("command", payload["commands"]["inspect_queue"])
        self.assertIn("source", payload["commands"]["inspect_queue"])
        focused_commands = [entry["command"] for entry in payload["commands"]["focused_tests"]]
        self.assertIn("PYTHONPATH=src python -m unittest tests.test_baselines", focused_commands)
        self.assertIn("PYTHONPATH=src python -m unittest tests.test_hard_budget_sweep", focused_commands)
        self.assertIn("PYTHONPATH=src python -m unittest tests.test_ils", focused_commands)
        portfolio = payload["literature_summary"]["portfolio_summary"]
        self.assertEqual(portfolio["total_clusters"], 1)
        self.assertEqual(portfolio["by_axis"]["metaheuristics"], 1)
        self.assertEqual(portfolio["queue_binding_counts"], {"queued": 1})
        self.assertEqual(portfolio["contested_queued_cycles"], {})
        self.assertIn("planning metadata only", portfolio["evidence_boundary"])
        matrix_summary = payload["literature_summary"]["method_matrix_summary"]
        self.assertEqual(matrix_summary["row_count"], 38)
        self.assertEqual(matrix_summary["selected_source_count"], 3)
        self.assertIn("ledger-level extraction", matrix_summary["evidence_boundary"])
        direct_benchmark = payload["direct_benchmark_summary"]
        self.assertEqual(direct_benchmark["protocol_label"], "direct_benchmark_extraction_v1")
        self.assertEqual(direct_benchmark["work_units_kind"], "literature_source_rows")
        self.assertEqual(direct_benchmark["total_template_rows"], 21)
        self.assertEqual(direct_benchmark["priority_counts"], {"P0": 1, "P1": 3, "P2": 7, "P3": 4, "P4": 6})
        self.assertEqual(direct_benchmark["extraction_status_counts"], {"not_started": 21})
        self.assertIn("extraction queue", direct_benchmark["evidence_boundary"])
        hypotheses = payload["hypothesis_summary"]
        self.assertEqual(hypotheses["protocol_label"], "research_hypothesis_registry_v1")
        self.assertEqual(hypotheses["work_units_kind"], "research_hypothesis_rows")
        self.assertEqual(hypotheses["total_hypotheses"], 11)
        self.assertEqual(hypotheses["selected_hypothesis_count"], 1)
        self.assertEqual(hypotheses["by_status"], {"hypothesis": 11})
        self.assertEqual(
            {row["candidate_id"] for row in hypotheses["selected_hypotheses"]},
            {"mh_gvns_route_segment_order"},
        )
        self.assertIn("hypotheses only", hypotheses["evidence_boundary"])
        self.assertEqual(
            payload["commands"]["candidate_smoke"],
            None,
        )
        self.assertIn("focused tests", payload["uncertainty"]["not_run"])
        self.assertTrue(
            any("check_research_cycle_readiness.py" in command for command in payload["next_commands"])
        )
        self.assertIn("PYTHONPATH=src python -m unittest tests.test_hard_budget_sweep", payload["next_commands"])
        self.assertTrue(
            any("validate_reproducibility_hygiene.py --include-csv --json" in command
                for command in payload["next_commands"])
        )
        self.assertIn("python scripts/inspect_direct_benchmark_extraction.py --list", payload["next_commands"])
        self.assertIn("python scripts/inspect_research_hypotheses.py --list", payload["next_commands"])
        self.assertIn(
            "python scripts/inspect_research_hypotheses.py --candidate-id mh_gvns_route_segment_order",
            payload["next_commands"],
        )
        self.assertIn(
            "inspect_direct_benchmark_extraction",
            payload["commands"],
        )
        self.assertIn(
            "inspect_research_hypotheses",
            payload["commands"],
        )

    def test_literature_cluster_infers_matching_queued_cycle(self) -> None:
        payload = preflight.build_payload(ROOT, literature_cluster="Segment-aware local search")

        selected = payload["queue_summary"]["selected_cycles"]
        self.assertEqual(selected[0]["cycle_label"], "local_search_move_ablation_next")
        self.assertEqual(selected[0]["axis"], "local_search")
        self.assertEqual(payload["cycle_readiness"][0]["starter_record"], "docs/reproducibility/research-cycle-local-search-move-ablation-next.md")
        self.assertEqual(payload["literature_summary"]["selected_clusters"][0]["cluster"], "Segment-aware local search")
        self.assertEqual(
            len(payload["literature_summary"]["selected_clusters"][0]["method_matrix_entries"]),
            3,
        )
        self.assertEqual(
            payload["literature_summary"]["selected_clusters"][0]["queue_binding"]["status"],
            "queued",
        )
        self.assertEqual(payload["literature_summary"]["portfolio_summary"]["by_axis"], {"local_search": 1})
        self.assertEqual(
            payload["literature_summary"]["portfolio_summary"]["clusters_by_queued_cycle"],
            {"local_search_move_ablation_next": ["Segment-aware local search"]},
        )
        self.assertEqual(payload["hypothesis_summary"]["selected_hypothesis_count"], 1)
        self.assertEqual(
            {row["candidate_id"] for row in payload["hypothesis_summary"]["selected_hypotheses"]},
            {"ls_two_opt_segment_reopt"},
        )
        self.assertEqual(payload["selected_candidate"]["candidate_id"], "ls_two_opt_segment_reopt")
        self.assertEqual(payload["record_readiness"]["status"], "ready")
        self.assertIn(
            "Segment-aware local search",
            payload["commands"]["inspect_literature_cluster"]["command"],
        )
        self.assertIn(
            "ls_two_opt_segment_reopt",
            payload["commands"]["inspect_research_hypotheses"]["command"],
        )

    def test_axis_filter_selects_problem_variation_cycle(self) -> None:
        payload = preflight.build_payload(ROOT, axis="problem_variations")

        selected = payload["queue_summary"]["selected_cycles"]
        self.assertEqual([cycle["cycle_label"] for cycle in selected], ["next_formal_variation"])
        self.assertEqual(payload["cycle_readiness"][0]["axis"], "problem_variations")
        self.assertEqual(payload["hypothesis_summary"]["selected_hypothesis_count"], 1)
        self.assertEqual(payload["selected_candidate"]["candidate_id"], "var_topology_dependent_return_costs")
        self.assertEqual(payload["record_readiness"]["status"], "ready")
        self.assertTrue(
            any("problem-variation-formalization-gate.md" in command for command in payload["next_commands"])
            or selected[0]["required_gate"].endswith("problem-variation-formalization-gate.md")
        )

    def test_cli_json_outputs_machine_readable_preflight(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--json"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

        payload = json.loads(completed.stdout)

        self.assertEqual(payload["protocol_label"], "next_session_preflight_v1")
        self.assertEqual(payload["queue_summary"]["selected_cycle_count"], 1)
        self.assertEqual(payload["cycle_readiness"][0]["status"], "ready")

    def test_candidate_payload_surfaces_smoke_and_pairwise_commands(self) -> None:
        payload = preflight.build_payload(
            ROOT,
            cycle_label="next_metaheuristic_experiment",
            candidate_algorithm="ils",
            candidate_config="ils_candidate:100:2:1:greedy:2:default:improvement:block_reinsert",
        )

        smoke = payload["commands"]["candidate_smoke"]
        pairwise = payload["commands"]["candidate_pairwise"]
        self.assertIsInstance(smoke, dict)
        self.assertIsInstance(pairwise, dict)
        smoke_command = smoke["command"]
        pairwise_command = pairwise["command"]
        self.assertIn("scripts/run_hard_budget_sweep.py", smoke_command)
        self.assertIn("data/instances/noneuclidean/Mauritania10n.car", smoke_command)
        self.assertIn("--exact-source experiments/runs/rust_exact_noneuclidean_upto14.csv", smoke_command)
        self.assertIn("--evidence-label diagnostic_evidence", smoke_command)
        self.assertIn("--ils-config ils_p2_block_default", smoke_command)
        self.assertIn("--grasp-config grasp_rcl2_lsp1:100:2:1", smoke_command)
        self.assertIn("--memetic-config memetic_p50_lp1:50:100:1", smoke_command)
        self.assertIn(
            "--ils-config ils_candidate:100:2:1:greedy:2:default:improvement:block_reinsert",
            smoke_command,
        )
        self.assertIn("scripts/analyze_config_pairwise.py", pairwise_command)
        self.assertIn(
            "--pair ils_candidate_vs_ils_p2_block_default:ils:ils_candidate:ils:ils_p2_block_default",
            pairwise_command,
        )
        self.assertTrue(smoke["template_only"])
        self.assertTrue(pairwise["template_only"])
        self.assertNotIn(smoke_command, payload["next_commands"])
        self.assertNotIn(pairwise_command, payload["next_commands"])
        self.assertIn("--candidate-algorithm ils", payload["commands"]["inspect_queue"]["command"])
        self.assertIn("--candidate-config", payload["commands"]["inspect_queue"]["command"])
        self.assertEqual(payload["status"], "execution_ready_for_selected_cycles")

    def test_candidate_id_infers_cycle_cluster_and_record_command(self) -> None:
        payload = preflight.build_payload(ROOT, candidate_id="mh_gvns_route_segment_order")

        self.assertEqual(payload["selected_candidate"]["candidate_id"], "mh_gvns_route_segment_order")
        self.assertEqual(payload["selected_candidate"]["axis"], "metaheuristics")
        self.assertEqual(payload["selected_candidate"]["queued_cycle"], "next_metaheuristic_experiment")
        self.assertEqual(payload["selected_candidate"]["literature_cluster"], "ILS and VNS")
        selected = payload["queue_summary"]["selected_cycles"]
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["cycle_label"], "next_metaheuristic_experiment")
        self.assertIn("--candidate-id mh_gvns_route_segment_order", selected[0]["record_command"])
        self.assertEqual(payload["literature_summary"]["selected_clusters"][0]["cluster"], "ILS and VNS")
        self.assertEqual(payload["hypothesis_summary"]["selected_hypothesis_count"], 1)
        self.assertEqual(
            payload["hypothesis_summary"]["selected_hypotheses"][0]["candidate_id"],
            "mh_gvns_route_segment_order",
        )
        self.assertIn(
            "--candidate-id mh_gvns_route_segment_order",
            payload["commands"]["create_record_dry_run"]["command"],
        )
        self.assertIn(
            "--candidate-id mh_gvns_route_segment_order",
            payload["commands"]["inspect_research_hypotheses"]["command"],
        )
        self.assertIn(
            'inspect_literature_traceability.py --cluster "ILS and VNS"',
            payload["commands"]["inspect_literature_cluster"]["command"],
        )
        self.assertIn(
            "python scripts/inspect_research_hypotheses.py --candidate-id mh_gvns_route_segment_order",
            payload["next_commands"],
        )
        self.assertTrue(
            any("--candidate-id mh_gvns_route_segment_order" in command for command in payload["next_commands"])
        )
        self.assertEqual(payload["status"], "execution_ready_for_selected_cycles")

    def test_cli_human_output_includes_next_commands_and_anticlaims(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--literature-cluster", "Problem variations"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertIn("CaRS next-session preflight", completed.stdout)
        self.assertIn("next_formal_variation", completed.stdout)
        self.assertIn("ready", completed.stdout)
        self.assertIn("var_topology_dependent_return_costs", completed.stdout)
        self.assertIn("portfolio by axis:", completed.stdout)
        self.assertIn("method matrix: 38 rows", completed.stdout)
        self.assertIn("method matrix boundary:", completed.stdout)
        self.assertIn("Direct benchmark extraction:", completed.stdout)
        self.assertIn("Research hypothesis registry:", completed.stdout)
        self.assertIn("Benchmark framing: original_benchmark_inspired_by_sbpo2025", completed.stdout)
        self.assertIn('"P1": 3', completed.stdout)
        self.assertIn('"problem_variations": 1', completed.stdout)
        self.assertIn("var_topology_dependent_return_costs", completed.stdout)
        self.assertIn("Next commands:", completed.stdout)
        self.assertIn("Anti-claims:", completed.stdout)
        self.assertIn("Do not claim Euclidean reproduction is complete", completed.stdout)

    def test_cli_human_output_includes_candidate_commands_when_provided(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--cycle-label",
                "next_metaheuristic_experiment",
                "--candidate-algorithm",
                "ils",
                "--candidate-config",
                "ils_candidate:100:2:1:greedy:2:default:improvement:block_reinsert",
            ],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertIn("candidate command templates (not run by preflight):", completed.stdout)
        self.assertIn("candidate_smoke:", completed.stdout)
        self.assertIn("scripts/run_hard_budget_sweep.py", completed.stdout)
        self.assertIn("candidate_pairwise:", completed.stdout)
        self.assertIn("scripts/analyze_config_pairwise.py", completed.stdout)
        self.assertIn("Do not claim Euclidean reproduction is complete", completed.stdout)

    def test_cli_human_output_includes_selected_candidate(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--candidate-id", "mh_gvns_route_segment_order"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertIn("Selected candidate:", completed.stdout)
        self.assertIn("mh_gvns_route_segment_order", completed.stdout)
        self.assertIn("ILS and VNS", completed.stdout)
        self.assertIn("--candidate-id mh_gvns_route_segment_order", completed.stdout)
        self.assertIn("selected hypotheses: 1", completed.stdout)

    def test_cli_rejects_incomplete_candidate_arguments(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--candidate-algorithm", "ils"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(completed.returncode, 2)
        self.assertIn("candidate_algorithm and candidate_config must be provided together", completed.stderr)

    def test_cli_rejects_candidate_label_that_matches_control(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--cycle-label",
                "next_metaheuristic_experiment",
                "--candidate-algorithm",
                "ils",
                "--candidate-config",
                "ils_p2_block_default:100:2:1",
            ],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(completed.returncode, 2)
        self.assertIn("candidate config label must be distinct from required control labels", completed.stderr)

    def test_cli_rejects_candidate_id_that_conflicts_with_axis(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--axis",
                "metaheuristics",
                "--candidate-id",
                "ls_segment_boundary_shift",
            ],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(completed.returncode, 2)
        self.assertIn("belongs to axis 'local_search'", completed.stderr)

    def test_cli_rejects_unknown_literature_cluster(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--literature-cluster", "missing cluster"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(completed.returncode, 2)
        self.assertIn("unknown literature cluster", completed.stderr)


if __name__ == "__main__":
    unittest.main()
