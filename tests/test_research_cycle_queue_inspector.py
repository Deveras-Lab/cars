from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "inspect_research_cycle_queue.py"

spec = importlib.util.spec_from_file_location("inspect_research_cycle_queue", SCRIPT)
assert spec is not None
inspector = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = inspector
spec.loader.exec_module(inspector)


class ResearchCycleQueueInspectorTests(unittest.TestCase):
    def test_select_next_cycle_uses_priority_order(self) -> None:
        queue = inspector.load_queue(ROOT)

        cycles = inspector.select_cycles(queue, next_only=True)

        self.assertEqual(len(cycles), 1)
        self.assertEqual(cycles[0]["cycle_label"], "next_metaheuristic_experiment")
        self.assertEqual(cycles[0]["axis"], "metaheuristics")

    def test_axis_filter_selects_local_search_cycle(self) -> None:
        queue = inspector.load_queue(ROOT)

        cycles = inspector.select_cycles(queue, axis="local_search")

        self.assertEqual([cycle["cycle_label"] for cycle in cycles], ["local_search_move_ablation_next"])

    def test_payload_contains_commands_and_existing_paths(self) -> None:
        queue = inspector.load_queue(ROOT)
        cycles = inspector.select_cycles(queue, next_only=True)

        payload = inspector.build_payload(ROOT, queue, cycles)

        self.assertEqual(payload["missing_paths"], [])
        self.assertEqual(payload["selected_cycle_count"], 1)
        control_summary = payload["baseline_control_summary"]
        self.assertEqual(control_summary["status"], "available")
        self.assertEqual(
            set(control_summary["required_for_new_metaheuristic_cycle"]),
            {"ils_p2_block_default", "grasp_rcl2_lsp1", "memetic_p50_lp1"},
        )
        self.assertIn(
            "asymmetric_travel_grasp_vnd_r10_b600_b1200",
            {comparator["label"] for comparator in control_summary["scoped_variant_comparators"]},
        )
        comparator = {
            comparator["label"]: comparator
            for comparator in control_summary["scoped_variant_comparators"]
        }["asymmetric_travel_grasp_vnd_r10_b600_b1200"]
        self.assertEqual(comparator["status"], "scoped_comparator_not_global_baseline")
        control = {
            control["label"]: control for control in control_summary["global_controls"]
        }["ils_p2_block_default"]
        self.assertEqual(control["runner_config_flag"], "--ils-config")
        self.assertEqual(
            control["runner_config"],
            "ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert",
        )
        self.assertIn("candidate_command_hint", payload["selected_cycles"][0])
        self.assertNotIn("candidate_commands", payload["selected_cycles"][0])
        self.assertIn("non_euclidean_primary_validation", payload["do_not_skip"])
        self.assertIn("axis_gate", payload["do_not_skip"])
        self.assertIn("hygiene_validator", payload["do_not_skip"])
        self.assertTrue(
            any("heuristic-only" in claim.lower() for claim in payload["queue_forbidden_claims"])
        )
        self.assertIn(
            "implementation_and_validation",
            [phase["phase"] for phase in payload["required_phases"]],
        )
        template = payload["selected_cycles"][0]["execution_template"]
        self.assertEqual(template["seed_base"], 20260612)
        self.assertEqual(template["runner"], "scripts/run_hard_budget_sweep.py")
        self.assertEqual(template["exact_source"], "experiments/runs/rust_exact_noneuclidean_upto14.csv")
        self.assertEqual(template["budgets"], [600])
        self.assertEqual(template["control_labels"], ["ils_p2_block_default", "grasp_rcl2_lsp1", "memetic_p50_lp1"])
        commands = payload["selected_cycles"][0]["start_commands"]
        self.assertIn("git status --short", commands)
        self.assertIn(
            "python scripts/create_research_cycle_record.py --cycle-label next_metaheuristic_experiment "
            "--axis metaheuristics --date 2026-06-12 --dry-run",
            commands,
        )
        self.assertEqual(
            payload["selected_cycles"][0]["focused_test_commands"],
            [
                "PYTHONPATH=src python -m unittest tests.test_baselines",
                "PYTHONPATH=src python -m unittest tests.test_hard_budget_sweep",
                "PYTHONPATH=src python -m unittest tests.test_ils",
                "PYTHONPATH=src python -m unittest tests.test_grasp_vnd",
                "PYTHONPATH=src python -m unittest tests.test_memetic",
            ],
        )
        self.assertIn("PYTHONPATH=src python -m unittest tests.test_hard_budget_sweep", commands)
        self.assertTrue(any("validate_reproducibility_hygiene.py" in command for command in commands))
        self.assertTrue(any("unittest discover" in command for command in commands))

    def test_generic_metaheuristic_cycle_still_emits_global_control_args(self) -> None:
        queue = inspector.load_queue(ROOT)
        cycles = inspector.select_cycles(queue, cycle_label="next_metaheuristic_experiment")

        payload = inspector.build_payload(ROOT, queue, cycles)
        cycle = payload["selected_cycles"][0]

        self.assertIn(
            "--ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert",
            cycle["control_config_arguments"],
        )
        self.assertEqual(cycle["execution_template"]["exact_source"], "experiments/runs/rust_exact_noneuclidean_upto14.csv")
        self.assertEqual(cycle["execution_template"]["control_labels"], ["ils_p2_block_default", "grasp_rcl2_lsp1", "memetic_p50_lp1"])

    def test_payload_exposes_record_command_for_non_metaheuristic_cycles(self) -> None:
        queue = inspector.load_queue(ROOT)
        cycles = inspector.select_cycles(queue, axis="local_search")

        payload = inspector.build_payload(ROOT, queue, cycles)
        cycle = payload["selected_cycles"][0]

        self.assertEqual(
            cycle["record_command"],
            "python scripts/create_research_cycle_record.py --cycle-label local_search_move_ablation_next "
            "--axis local_search --date 2026-06-12 --dry-run",
        )
        self.assertEqual(
            cycle["focused_test_commands"],
            ["PYTHONPATH=src python -m unittest tests.test_local_search"],
        )
        self.assertIn(cycle["record_command"], cycle["start_commands"])
        self.assertIn("PYTHONPATH=src python -m unittest tests.test_local_search", cycle["start_commands"])
        self.assertIn("No candidate-command template", cycle["candidate_command_hint"])
        self.assertIn("no-new-move control", cycle["candidate_command_hint"])
        contract = cycle["orientation_contract"]
        self.assertEqual(contract["contract_kind"], "local_search_orientation")
        self.assertIn("local_search_no_new_move_control", contract["control_policy"])
        self.assertEqual(contract["max_city_count"], 12)
        self.assertEqual(
            contract["expected_outputs"]["by_instance"],
            "experiments/runs/local_search_move_ablation_next_by_instance.csv",
        )
        self.assertEqual(
            contract["expected_outputs"]["pairwise_runs"],
            "experiments/runs/local_search_move_ablation_next_pairwise_runs.csv",
        )
        self.assertEqual(
            contract["expected_outputs"]["pairwise_by_instance"],
            "experiments/runs/local_search_move_ablation_next_pairwise_by_instance.csv",
        )
        self.assertEqual(
            contract["expected_outputs"]["pairwise_summary"],
            "experiments/runs/local_search_move_ablation_next_pairwise_summary.csv",
        )

    def test_payload_exposes_variation_record_command_without_fabricated_smoke(self) -> None:
        queue = inspector.load_queue(ROOT)
        cycles = inspector.select_cycles(queue, axis="problem_variations")

        payload = inspector.build_payload(ROOT, queue, cycles)
        cycle = payload["selected_cycles"][0]

        self.assertEqual(
            cycle["record_command"],
            "python scripts/create_research_cycle_record.py --cycle-label next_formal_variation "
            "--axis problem_variations --date 2026-06-12 --dry-run",
        )
        self.assertEqual(cycle["focused_test_commands"], [])
        self.assertIn(cycle["record_command"], cycle["start_commands"])
        self.assertIn("No heuristic candidate-command template", cycle["candidate_command_hint"])
        self.assertIn("theory/input contract", cycle["candidate_command_hint"])
        contract = cycle["orientation_contract"]
        self.assertEqual(contract["contract_kind"], "problem_variation_orientation")
        self.assertIn("docs/theory/", contract["first_artifact"])
        self.assertEqual(
            contract["evidence_label_policy"]["theory_or_scaffold"],
            "new_variant_model_scaffold",
        )
        self.assertEqual(
            contract["expected_outputs"]["summary"],
            "experiments/runs/next_formal_variation_exact_smoke_summary.csv",
        )

    def test_cli_json_next_outputs_selected_cycle(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--next", "--json"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

        payload = json.loads(completed.stdout)

        self.assertEqual(payload["selected_cycle_count"], 1)
        self.assertEqual(payload["selected_cycles"][0]["cycle_label"], "next_metaheuristic_experiment")
        self.assertEqual(payload["missing_paths"], [])
        self.assertEqual(payload["baseline_control_summary"]["status"], "available")

    def test_cli_human_next_outputs_control_summary(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--next"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertIn("Global controls:", completed.stdout)
        self.assertIn("ils_p2_block_default", completed.stdout)
        self.assertIn("--ils-config ils_p2_block_default", completed.stdout)
        self.assertIn("candidate command hint:", completed.stdout)
        self.assertIn("Pass --candidate-algorithm", completed.stdout)
        self.assertIn("research-cycle record command:", completed.stdout)
        self.assertIn("Do-not-skip gates:", completed.stdout)
        self.assertIn("non_euclidean_primary_validation", completed.stdout)
        self.assertIn("axis_gate", completed.stdout)
        self.assertIn("hygiene_validator", completed.stdout)
        self.assertIn("Queue forbidden claims:", completed.stdout)
        self.assertIn("heuristic-only", completed.stdout)
        self.assertIn("Scoped variant comparators:", completed.stdout)
        self.assertIn("scoped_comparator_not_global_baseline", completed.stdout)
        self.assertIn("asymmetric_travel_grasp_vnd_r10_b600_b1200", completed.stdout)
        self.assertIn("topology_return_cost_ils_return_cost_b600_b1200", completed.stdout)

    def test_cli_human_local_search_does_not_show_candidate_algorithm_hint(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--axis", "local_search"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertIn("No candidate-command template", completed.stdout)
        self.assertNotIn("--candidate-algorithm", completed.stdout)
        self.assertIn("focused test commands:", completed.stdout)
        self.assertIn("orientation contract:", completed.stdout)
        self.assertIn("local_search_orientation", completed.stdout)
        self.assertIn("expected_outputs:", completed.stdout)
        self.assertIn("local_search_move_ablation_next_pairwise_by_instance.csv", completed.stdout)

    def test_cli_human_problem_variation_shows_theory_first_hint(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--axis", "problem_variations"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertIn("No heuristic candidate-command template", completed.stdout)
        self.assertIn("theory/input contract", completed.stdout)
        self.assertNotIn("--candidate-algorithm", completed.stdout)
        self.assertIn("orientation contract:", completed.stdout)
        self.assertIn("problem_variation_orientation", completed.stdout)
        self.assertIn("evidence_label_policy:", completed.stdout)
        self.assertIn("new_variant_model_scaffold", completed.stdout)

    def test_candidate_commands_generate_smoke_and_pairwise_templates(self) -> None:
        queue = inspector.load_queue(ROOT)
        cycles = inspector.select_cycles(queue, cycle_label="next_metaheuristic_experiment")

        payload = inspector.build_payload(
            ROOT,
            queue,
            cycles,
            candidate_algorithm="ils",
            candidate_config="ils_candidate:100:2:1:greedy:2:default:improvement:alns_route_block_regret",
        )
        commands = payload["selected_cycles"][0]["candidate_commands"]

        self.assertEqual(commands["candidate_algorithm"], "ils")
        self.assertEqual(commands["candidate_config_label"], "ils_candidate")
        self.assertEqual(commands["budgets"], [600])
        self.assertEqual(commands["runs"], 3)
        self.assertEqual(commands["seed_base"], 20260612)
        self.assertEqual(commands["exact_source"], "experiments/runs/rust_exact_noneuclidean_upto14.csv")
        self.assertIn("data/instances/noneuclidean/Mauritania10n.car", commands["smoke_command"])
        self.assertIn("--exact-source experiments/runs/rust_exact_noneuclidean_upto14.csv", commands["smoke_command"])
        self.assertIn("--ils-config ils_p2_block_default", commands["smoke_command"])
        self.assertIn("--grasp-config grasp_rcl2_lsp1:100:2:1", commands["smoke_command"])
        self.assertIn("--memetic-config memetic_p50_lp1:50:100:1", commands["smoke_command"])
        self.assertIn(
            "--ils-config ils_candidate:100:2:1:greedy:2:default:improvement:alns_route_block_regret",
            commands["smoke_command"],
        )
        self.assertIn(
            "--pair ils_candidate_vs_ils_p2_block_default:ils:ils_candidate:ils:ils_p2_block_default",
            commands["pairwise_command"],
        )
        self.assertIn(
            "--pair ils_candidate_vs_grasp_rcl2_lsp1:ils:ils_candidate:grasp_vnd:grasp_rcl2_lsp1",
            commands["pairwise_command"],
        )
        self.assertIn(
            "--pair ils_candidate_vs_memetic_p50_lp1:ils:ils_candidate:memetic:memetic_p50_lp1",
            commands["pairwise_command"],
        )
        self.assertEqual(
            commands["outputs"]["pairwise_summary"],
            "experiments/runs/next_metaheuristic_experiment_smoke_pairwise_summary.csv",
        )

    def test_candidate_commands_quote_shell_sensitive_candidate_config(self) -> None:
        queue = inspector.load_queue(ROOT)
        cycles = inspector.select_cycles(queue, cycle_label="next_metaheuristic_experiment")

        payload = inspector.build_payload(
            ROOT,
            queue,
            cycles,
            candidate_algorithm="ils",
            candidate_config="candidate;echo:100:2:1",
        )
        commands = payload["selected_cycles"][0]["candidate_commands"]

        self.assertIn("--ils-config 'candidate;echo:100:2:1'", commands["smoke_command"])
        self.assertIn(
            "'candidate_echo_vs_ils_p2_block_default:ils:candidate;echo:ils:ils_p2_block_default'",
            commands["pairwise_command"],
        )

    def test_cli_human_outputs_candidate_commands_when_candidate_is_provided(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--cycle-label",
                "next_metaheuristic_experiment",
                "--candidate-algorithm",
                "ils",
                "--candidate-config",
                "ils_candidate:100:2:1:greedy:2:default:improvement:alns_route_block_regret",
            ],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertIn("candidate smoke command:", completed.stdout)
        self.assertIn("scripts/run_hard_budget_sweep.py", completed.stdout)
        self.assertIn("candidate pairwise command:", completed.stdout)
        self.assertIn("scripts/analyze_config_pairwise.py", completed.stdout)

    def test_cli_rejects_incomplete_candidate_arguments(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--next",
                "--candidate-algorithm",
                "ils",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )

        self.assertEqual(completed.returncode, 2)
        self.assertIn("must be provided together", completed.stderr)

    def test_cli_returns_failure_for_missing_referenced_path(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            protocol_dir = root / "experiments" / "protocols"
            protocol_dir.mkdir(parents=True)
            queue = inspector.load_queue(ROOT)
            for cycle in queue["queued_cycles"]:
                if cycle["cycle_label"] == "next_metaheuristic_experiment":
                    cycle["starter_record"] = "docs/reproducibility/missing-record.md"
            (protocol_dir / "research_cycle_queue_v1.json").write_text(
                json.dumps(queue),
                encoding="utf-8",
            )
            for path_text in [
                queue["baseline_manifest"],
                *[cycle["required_gate"] for cycle in queue["queued_cycles"]],
                *[
                    cycle["starter_record"]
                    for cycle in queue["queued_cycles"]
                    if cycle["starter_record"] != "docs/reproducibility/missing-record.md"
                ],
            ]:
                path = root / path_text
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("placeholder\n", encoding="utf-8")

            completed = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root), "--next", "--json"],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )

        self.assertEqual(completed.returncode, 1)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["missing_paths"], ["docs/reproducibility/missing-record.md"])


if __name__ == "__main__":
    unittest.main()
