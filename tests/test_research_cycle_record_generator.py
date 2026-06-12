from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "create_research_cycle_record.py"

spec = importlib.util.spec_from_file_location("create_research_cycle_record", SCRIPT)
assert spec is not None
generator = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = generator
spec.loader.exec_module(generator)


class ResearchCycleRecordGeneratorTests(unittest.TestCase):
    def test_build_record_contains_every_required_field_token(self) -> None:
        protocol = generator.load_protocol(ROOT)

        record = generator.build_cycle_record(
            protocol,
            cycle_label="demo-metaheuristic-cycle",
            date="2026-06-12",
            research_axis="metaheuristics",
        )

        for section in protocol["required_sections"]:
            title = generator.SECTION_TITLES[section]
            self.assertIn(f"## {title}", record)
        for fields in protocol["required_fields"].values():
            for field_name in fields:
                self.assertIn(f"`{field_name}`", record)
        self.assertIn("docs/reproducibility/metaheuristic-experiment-gate.md", record)
        self.assertIn("non-Euclidean explicit-matrix instances", record)
        self.assertIn("control_registry.heuristic_controls", record)
        self.assertIn("control_registry.scoped_variant_comparators", record)
        self.assertIn("## Metrics Contract", record)
        self.assertIn("`benchmark_framing_status` Benchmark framing status: original_benchmark_inspired_by_sbpo2025", record)
        self.assertIn("docs/reproducibility/original-benchmark-framing.md", record)
        self.assertIn("not original GLPK or Euclidean-environment equivalence", record)
        self.assertIn("`candidate_id` Hypothesis registry candidate id:", record)
        self.assertIn("inspect_research_hypotheses.py", record)
        self.assertIn("docs/reproducibility/experiment-metrics-contract.md", record)
        self.assertIn("experiments/protocols/experiment_metrics_contract_v1.json", record)
        self.assertIn("check_research_cycle_readiness.py", record)
        self.assertIn("raw runs; by-instance; summary; pairwise when controlled", record)
        self.assertIn("time_to_best_s", record)
        self.assertIn("gap_to_exact_percent", record)
        self.assertIn("sign test", record)
        self.assertIn("ils_p2_block_default", record)
        self.assertIn("grasp_rcl2_lsp1", record)
        self.assertIn("memetic_p50_lp1", record)
        self.assertIn("rust_exact_noneuclidean_upto14", record)
        self.assertIn("asymmetric_travel_grasp_vnd_r10_b600_b1200", record)
        self.assertIn("never treat as a global CaRS baseline", record)
        self.assertNotIn("`exact_reference_artifact` Exact reference artifact: TBD", record)
        self.assertIn("Do not claim Euclidean reproduction is complete.", record)
        self.assertIn("Do not claim local GNU GLPK 5.0 is the original GLPK environment.", record)

    def test_build_record_uses_axis_aware_control_defaults(self) -> None:
        protocol = generator.load_protocol(ROOT)

        metaheuristic_record = generator.build_cycle_record(
            protocol,
            cycle_label="meta-cycle",
            date="2026-06-12",
            research_axis="metaheuristics",
        )
        local_search_record = generator.build_cycle_record(
            protocol,
            cycle_label="local-cycle",
            date="2026-06-12",
            research_axis="local_search",
        )
        infrastructure_record = generator.build_cycle_record(
            protocol,
            cycle_label="infra-cycle",
            date="2026-06-12",
            research_axis="experiment_infrastructure",
        )

        self.assertIn(
            "`selected_controls` Current controls selected: `required_for_new_metaheuristic_cycle`",
            metaheuristic_record,
        )
        self.assertIn("`ils_p2_block_default`, `grasp_rcl2_lsp1`, `memetic_p50_lp1`", metaheuristic_record)
        self.assertIn("use isolated local-search controls first", local_search_record)
        self.assertIn("none; infrastructure cycle audits registry wiring", infrastructure_record)

    def test_build_record_inherits_queue_execution_template_for_queued_cycle(self) -> None:
        protocol = generator.load_protocol(ROOT)

        record = generator.build_cycle_record(
            protocol,
            cycle_label="next-metaheuristic-experiment",
            date="2026-06-12",
            research_axis="metaheuristics",
        )

        self.assertIn("research_cycle_queue_v1.json", record)
        self.assertIn("execution_template", record)
        self.assertIn("next_metaheuristic_experiment", record)
        self.assertIn("mh_gvns_route_segment_order", record)
        self.assertIn("mh_grasp_car_aware_construction", record)
        for instance_path in [
            "data/instances/noneuclidean/Mauritania10n.car",
            "data/instances/noneuclidean/Colombia11n.car",
            "data/instances/noneuclidean/Angola12n.car",
        ]:
            self.assertIn(instance_path, record)
        self.assertIn("Maximum city count: 12", record)
        self.assertIn("fixed seed base `20260612`", record)
        self.assertIn("hard `solution_cost_calls` budget(s): 600", record)
        self.assertIn("runs per instance: 3", record)
        self.assertIn("experiments/runs/rust_exact_noneuclidean_upto14.csv", record)
        self.assertIn("inspect_research_cycle_queue.py --cycle-label next_metaheuristic_experiment", record)
        self.assertIn("--candidate-algorithm <ils|grasp_vnd|memetic>", record)
        self.assertIn("--candidate-config <candidate-config>", record)
        for output_path in [
            "experiments/runs/next_metaheuristic_experiment_smoke_runs.csv",
            "experiments/runs/next_metaheuristic_experiment_smoke_by_instance.csv",
            "experiments/runs/next_metaheuristic_experiment_smoke_summary.csv",
            "experiments/runs/next_metaheuristic_experiment_smoke_pairwise_runs.csv",
            "experiments/runs/next_metaheuristic_experiment_smoke_pairwise_by_instance.csv",
            "experiments/runs/next_metaheuristic_experiment_smoke_pairwise_summary.csv",
        ]:
            self.assertIn(output_path, record)
        self.assertIn(
            "`ils_p2_block_default`, `grasp_rcl2_lsp1`, `memetic_p50_lp1`",
            record,
        )
        self.assertIn("execution commands still must be recorded", record)

    def test_build_record_binds_selected_hypothesis_candidate(self) -> None:
        protocol = generator.load_protocol(ROOT)

        record = generator.build_cycle_record(
            protocol,
            cycle_label="next-metaheuristic-experiment",
            date="2026-06-12",
            research_axis="metaheuristics",
            candidate_id="mh_gvns_route_segment_order",
        )

        self.assertIn("`candidate_id` Hypothesis registry candidate id: mh_gvns_route_segment_order", record)
        self.assertIn("GVNS-style ordering", record)
        self.assertIn("route, segment, and car-reassignment neighborhoods", record)
        self.assertIn("Mean and median exact gaps degrade", record)
        self.assertIn("Do not claim GVNS is a new baseline from this registry row.", record)

    def test_build_record_marks_infrastructure_candidate_not_applicable(self) -> None:
        protocol = generator.load_protocol(ROOT)

        record = generator.build_cycle_record(
            protocol,
            cycle_label="infrastructure-cycle",
            date="2026-06-12",
            research_axis="experiment_infrastructure",
        )

        self.assertIn(
            "`candidate_id` Hypothesis registry candidate id: not_applicable_infrastructure_cycle",
            record,
        )

    def test_build_record_rejects_unknown_candidate_id(self) -> None:
        protocol = generator.load_protocol(ROOT)

        with self.assertRaisesRegex(ValueError, "unknown candidate_id"):
            generator.build_cycle_record(
                protocol,
                cycle_label="next-metaheuristic-experiment",
                date="2026-06-12",
                research_axis="metaheuristics",
                candidate_id="mh_missing_candidate",
            )

    def test_build_record_rejects_candidate_from_wrong_axis(self) -> None:
        protocol = generator.load_protocol(ROOT)

        with self.assertRaisesRegex(ValueError, "belongs to axis 'local_search'"):
            generator.build_cycle_record(
                protocol,
                cycle_label="next-metaheuristic-experiment",
                date="2026-06-12",
                research_axis="metaheuristics",
                candidate_id="ls_segment_boundary_shift",
            )

    def test_build_record_rejects_candidate_from_wrong_queue(self) -> None:
        protocol = generator.load_protocol(ROOT)

        with self.assertRaisesRegex(ValueError, "is queued for 'next_metaheuristic_experiment'"):
            generator.build_cycle_record(
                protocol,
                cycle_label="other-metaheuristic-cycle",
                date="2026-06-12",
                research_axis="metaheuristics",
                candidate_id="mh_gvns_route_segment_order",
            )

    def test_build_record_inherits_local_search_orientation_contract(self) -> None:
        protocol = generator.load_protocol(ROOT)

        record = generator.build_cycle_record(
            protocol,
            cycle_label="local-search-move-ablation-next",
            date="2026-06-12",
            research_axis="local_search",
        )

        self.assertIn("research_cycle_queue_v1.json", record)
        self.assertIn("orientation_contract", record)
        self.assertIn("one named move definition plus focused toy-instance tests before any integration", record)
        self.assertIn("local_search_no_new_move_control", record)
        self.assertIn("ils_p2_block_default_for_later_integration", record)
        for instance_path in [
            "data/instances/noneuclidean/Mauritania10n.car",
            "data/instances/noneuclidean/Colombia11n.car",
            "data/instances/noneuclidean/Angola12n.car",
        ]:
            self.assertIn(instance_path, record)
        self.assertIn("Maximum city count: 12", record)
        self.assertIn("deterministic move tests first", record)
        self.assertIn("fixed seed base 20260612", record)
        self.assertIn("solution_cost_calls", record)
        self.assertIn("experiments/runs/rust_exact_noneuclidean_upto14.csv", record)
        self.assertIn("tests.test_local_search", record)
        self.assertIn("no-new-move control", record)
        for output_path in [
            "experiments/runs/local_search_move_ablation_next_runs.csv",
            "experiments/runs/local_search_move_ablation_next_by_instance.csv",
            "experiments/runs/local_search_move_ablation_next_summary.csv",
            "experiments/runs/local_search_move_ablation_next_pairwise_runs.csv",
            "experiments/runs/local_search_move_ablation_next_pairwise_by_instance.csv",
            "experiments/runs/local_search_move_ablation_next_pairwise_summary.csv",
        ]:
            self.assertIn(output_path, record)
        self.assertIn("inherited from the queue orientation_contract", record)

    def test_build_record_inherits_problem_variation_orientation_contract(self) -> None:
        protocol = generator.load_protocol(ROOT)

        record = generator.build_cycle_record(
            protocol,
            cycle_label="next-formal-variation",
            date="2026-06-12",
            research_axis="problem_variations",
        )

        self.assertIn("research_cycle_queue_v1.json", record)
        self.assertIn("orientation_contract", record)
        self.assertIn("theory document under docs/theory/ before parser", record)
        self.assertIn("exact_anchor_before_heuristic_controls", record)
        self.assertIn("ils_p2_block_default_or_grasp_rcl2_lsp1_after_formalization", record)
        self.assertIn("exact/reference rows", record)
        self.assertIn("semantics match", record)
        self.assertIn("deterministic theory, parser, evaluator, and exact-anchor tests first", record)
        self.assertIn("exact anchors before heuristic-only expansion", record)
        self.assertIn("variation-specific exact anchors", record)
        self.assertIn("rust_exact_noneuclidean_upto14", record)
        self.assertIn("create docs/theory/<variation>.md", record)
        self.assertIn("experiments/runs/next_formal_variation_exact_smoke.csv", record)
        self.assertIn("experiments/runs/next_formal_variation_exact_smoke_summary.csv", record)
        for evidence_label in [
            "diagnostic_evidence",
            "new_variant_model_scaffold",
            "new_variant_exact_result",
            "new_variant_heuristic_result",
        ]:
            self.assertIn(evidence_label, record)
        self.assertIn("inherited from the queue orientation_contract", record)

    def test_build_record_rejects_unknown_axis(self) -> None:
        protocol = generator.load_protocol(ROOT)

        with self.assertRaisesRegex(ValueError, "unknown research axis"):
            generator.build_cycle_record(
                protocol,
                cycle_label="bad-cycle",
                date="2026-06-12",
                research_axis="unsupported_axis",
            )

    def test_cli_writes_requested_output_without_touching_workspace(self) -> None:
        with TemporaryDirectory() as directory:
            output_path = Path(directory) / "cycle.md"
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--cycle-label",
                    "local-search-smoke",
                    "--axis",
                    "local_search",
                    "--date",
                    "2026-06-12",
                    "--output",
                    str(output_path),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            record = output_path.read_text(encoding="utf-8")

        self.assertIn(str(output_path), completed.stdout)
        self.assertIn("# Research Cycle Record: local-search-smoke", record)
        self.assertIn("docs/reproducibility/local-search-move-ablation-gate.md", record)
        self.assertIn("`hygiene_validator_command`", record)
        self.assertIn("`readiness_preflight_command`", record)
        self.assertIn("`metrics_contract_protocol`", record)
        self.assertIn("`benchmark_framing_status`", record)
        self.assertIn("`benchmark_framing_report`", record)
        self.assertIn("`candidate_id`", record)
        self.assertIn("experiment_metrics_contract_v1.json", record)

    def test_cli_refuses_to_overwrite_without_force(self) -> None:
        with TemporaryDirectory() as directory:
            output_path = Path(directory) / "cycle.md"
            output_path.write_text("existing\n", encoding="utf-8")

            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--cycle-label",
                    "meta-cycle",
                    "--axis",
                    "metaheuristics",
                    "--date",
                    "2026-06-12",
                    "--output",
                    str(output_path),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("refusing to overwrite", completed.stderr)

    def test_cli_reports_candidate_binding_errors_without_traceback(self) -> None:
        completed = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--cycle-label",
                "next-metaheuristic-experiment",
                "--axis",
                "metaheuristics",
                "--candidate-id",
                "ls_segment_boundary_shift",
                "--date",
                "2026-06-12",
                "--dry-run",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )

        self.assertEqual(completed.returncode, 2)
        self.assertIn("error: candidate_id 'ls_segment_boundary_shift' belongs to axis 'local_search'", completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)


if __name__ == "__main__":
    unittest.main()
