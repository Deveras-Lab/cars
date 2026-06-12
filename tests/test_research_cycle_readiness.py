from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_research_cycle_readiness.py"
METAHEURISTIC_RECORD = ROOT / "docs" / "reproducibility" / "research-cycle-next-metaheuristic-experiment.md"
LOCAL_SEARCH_RECORD = ROOT / "docs" / "reproducibility" / "research-cycle-local-search-move-ablation-next.md"
STARTER_RECORDS = [
    ROOT / "docs" / "reproducibility" / "research-cycle-next-formal-variation.md",
]
INFRA_RECORD = ROOT / "docs" / "reproducibility" / "research-cycle-infrastructure-cycle-record-tooling.md"
INSPECT_COMMAND = (
    "PYTHONPATH=src python scripts/inspect_research_cycle_queue.py "
    "--cycle-label next_metaheuristic_experiment "
    "--candidate-algorithm ils "
    "--candidate-config "
    "ils_candidate_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret"
)
SMOKE_COMMAND = (
    "PYTHONPATH=src python scripts/run_hard_budget_sweep.py "
    "--instances data/instances/noneuclidean/Mauritania10n.car "
    "data/instances/noneuclidean/Colombia11n.car "
    "data/instances/noneuclidean/Angola12n.car "
    "--runs 3 "
    "--budget 600 "
    "--seed-base 20260612 "
    "--exact-source experiments/runs/rust_exact_noneuclidean_upto14.csv "
    "--protocol-label next_metaheuristic_experiment_smoke "
    "--evidence-label diagnostic_evidence "
    "--analysis-scope next_metaheuristic_experiment_smoke "
    "--budget-note hard_solution_cost_call_next_metaheuristic_experiment_smoke "
    "--ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert "
    "--grasp-config grasp_rcl2_lsp1:100:2:1 "
    "--memetic-config memetic_p50_lp1:50:100:1 "
    "--ils-config "
    "ils_candidate_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret "
    "--output experiments/runs/next_metaheuristic_experiment_smoke_runs.csv "
    "--instance-output experiments/runs/next_metaheuristic_experiment_smoke_by_instance.csv "
    "--summary-output experiments/runs/next_metaheuristic_experiment_smoke_summary.csv"
)
PAIRWISE_COMMAND = (
    "PYTHONPATH=src python scripts/analyze_config_pairwise.py "
    "--input experiments/runs/next_metaheuristic_experiment_smoke_runs.csv "
    "--pair "
    "ils_candidate_route_block_regret_vs_ils_p2_block_default:ils:"
    "ils_candidate_route_block_regret:ils:ils_p2_block_default "
    "--pair "
    "ils_candidate_route_block_regret_vs_grasp_rcl2_lsp1:ils:"
    "ils_candidate_route_block_regret:grasp_vnd:grasp_rcl2_lsp1 "
    "--pair "
    "ils_candidate_route_block_regret_vs_memetic_p50_lp1:ils:"
    "ils_candidate_route_block_regret:memetic:memetic_p50_lp1 "
    "--protocol-label next_metaheuristic_experiment_smoke_pairwise "
    "--evidence-label diagnostic_evidence "
    "--analysis-scope next_metaheuristic_experiment_smoke_pairwise "
    "--output experiments/runs/next_metaheuristic_experiment_smoke_pairwise_runs.csv "
    "--instance-output experiments/runs/next_metaheuristic_experiment_smoke_pairwise_by_instance.csv "
    "--summary-output experiments/runs/next_metaheuristic_experiment_smoke_pairwise_summary.csv"
)
FOCUSED_COMMAND = (
    f"{INSPECT_COMMAND}; emitted smoke command: {SMOKE_COMMAND}; "
    f"emitted pairwise command: {PAIRWISE_COMMAND}"
)


def _run_checker(record_path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(record_path), "--json"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )


def _payload(completed: subprocess.CompletedProcess[str]) -> dict[str, object]:
    return json.loads(completed.stdout)


def _set_field(markdown: str, field: str, value: str) -> str:
    lines = []
    prefix = f"- `{field}`"
    replaced = False
    for line in markdown.splitlines():
        if line.startswith(prefix):
            before, _separator, _after = line.partition(":")
            lines.append(f"{before}: {value}")
            replaced = True
        else:
            lines.append(line)
    if not replaced:
        raise AssertionError(f"field not found: {field}")
    return "\n".join(lines) + "\n"


def _ready_metaheuristic_record(record_path: Path) -> str:
    text = METAHEURISTIC_RECORD.read_text(encoding="utf-8")
    replacements = {
        "candidate_id": "mh_gvns_route_segment_order",
        "cycle_owned_files": (
            "scripts/run_hard_budget_sweep.py, scripts/analyze_config_pairwise.py, "
            "experiments/runs/next_metaheuristic_experiment_smoke_runs.csv, "
            "experiments/runs/next_metaheuristic_experiment_smoke_by_instance.csv, "
            "experiments/runs/next_metaheuristic_experiment_smoke_summary.csv, "
            "experiments/runs/next_metaheuristic_experiment_smoke_pairwise_runs.csv, "
            "experiments/runs/next_metaheuristic_experiment_smoke_pairwise_by_instance.csv, "
            "experiments/runs/next_metaheuristic_experiment_smoke_pairwise_summary.csv, "
            "docs/reproducibility/ready-report.md"
        ),
        "out_of_scope_dirty_entries": (
            "existing unrelated literature and historical experiment artifacts are out of scope "
            "for this execution handoff"
        ),
        "hypothesis": (
            "ILS candidate `ils_candidate_route_block_regret` will match or improve the selected "
            "controls on three non-Euclidean smoke instances under the same solution_cost_calls budget."
        ),
        "expected_mechanism": (
            "ALNS route-block regret perturbation plus local route improvement should reduce early "
            "poor city-car choices while preserving feasible return points."
        ),
        "failure_mode": (
            "The candidate loses paired runs or exceeds the configured solution_cost_calls budget "
            "on the smoke set."
        ),
        "falsification_signal": (
            "At least two of three instances favor the selected controls, or exact gaps worsen on every "
            "paired instance."
        ),
        "broader_followup_threshold": (
            "Proceed only if the candidate wins at least half of non-tie paired runs without missing "
            "output metrics."
        ),
        "scenario_or_config_path": (
            "`experiments/protocols/research_cycle_queue_v1.json` queued cycle "
            "`next_metaheuristic_experiment` execution_template; candidate "
            "`ils_candidate_route_block_regret`"
        ),
        "focused_smoke_command": FOCUSED_COMMAND,
        "readiness_preflight_command": f"python scripts/check_research_cycle_readiness.py {record_path}",
        "commands_recorded": (
            "yes; queue inspector command plus emitted smoke and pairwise commands are recorded above."
        ),
        "seeds_budget_scenarios_outputs_recorded": (
            "yes; seed base 20260612, budget 600 solution_cost_calls, three non-Euclidean smoke "
            "instances, queue scenario, and output paths are recorded in this handoff."
        ),
        "outputs_saved": (
            "planned output CSV paths are recorded before execution; files will be generated by the "
            "focused smoke and pairwise commands."
        ),
        "evidence_labels_checked": "yes; smoke and pairwise commands use `diagnostic_evidence`.",
        "pairwise_comparison_when_controlled": (
            "yes; emitted `analyze_config_pairwise.py` command is recorded for all three selected controls."
        ),
    }
    for field, value in replacements.items():
        text = _set_field(text, field, value)
    return text


class ResearchCycleReadinessTests(unittest.TestCase):
    def test_metaheuristic_record_is_execution_ready(self) -> None:
        completed = _run_checker(METAHEURISTIC_RECORD)
        payload = _payload(completed)

        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertEqual(payload["status"], "ready")
        self.assertEqual(payload["issue_count"], 0)

    def test_local_search_record_is_execution_ready(self) -> None:
        completed = _run_checker(LOCAL_SEARCH_RECORD)
        payload = _payload(completed)

        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertEqual(payload["status"], "ready")
        self.assertEqual(payload["issue_count"], 0)

    def test_remaining_starter_records_are_not_execution_ready(self) -> None:
        for record_path in STARTER_RECORDS:
            with self.subTest(record=record_path.name):
                completed = _run_checker(record_path)
                payload = _payload(completed)

                self.assertEqual(completed.returncode, 1)
                self.assertEqual(payload["status"], "not_ready")
                issues = payload["issues"]
                self.assertIsInstance(issues, list)
                self.assertGreater(len(issues), 0)

    def test_infrastructure_record_does_not_fail_on_prose_tbd_mentions(self) -> None:
        completed = _run_checker(INFRA_RECORD)
        payload = _payload(completed)
        combined_messages = "\n".join(
            str(issue["message"]) + "\n" + str(issue.get("value", ""))
            for issue in payload["issues"]  # type: ignore[index]
            if isinstance(issue, dict)
        )

        self.assertNotIn("whether filled cycle records", combined_messages)
        self.assertNotIn("workflow hypothesis until future algorithmic cycles", combined_messages)
        self.assertNotIn("candidate_id must exist", combined_messages)

    def test_concrete_execution_handoff_passes(self) -> None:
        with TemporaryDirectory() as directory:
            record_path = Path(directory) / "research-cycle-ready.md"
            text = _ready_metaheuristic_record(record_path)
            record_path.write_text(text, encoding="utf-8")

            completed = _run_checker(record_path)
            payload = _payload(completed)

        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertEqual(payload["status"], "ready")
        self.assertEqual(payload["issue_count"], 0)

    def test_semantic_checker_rejects_control_label_as_candidate(self) -> None:
        with TemporaryDirectory() as directory:
            record_path = Path(directory) / "research-cycle-control-candidate.md"
            text = _ready_metaheuristic_record(record_path).replace(
                "--candidate-config "
                "ils_candidate_route_block_regret:100:2:1:greedy:2:default:improvement:"
                "alns_route_block_regret",
                "--candidate-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert",
            )
            record_path.write_text(text, encoding="utf-8")

            completed = _run_checker(record_path)
            payload = _payload(completed)

        messages = "\n".join(str(issue["message"]) for issue in payload["issues"])  # type: ignore[index]
        self.assertEqual(completed.returncode, 1)
        self.assertIn("candidate config label must be distinct", messages)

    def test_semantic_checker_rejects_output_path_drift(self) -> None:
        with TemporaryDirectory() as directory:
            record_path = Path(directory) / "research-cycle-output-drift.md"
            text = _ready_metaheuristic_record(record_path).replace(
                "experiments/runs/next_metaheuristic_experiment_smoke_summary.csv",
                "experiments/runs/drifted_summary.csv",
            )
            record_path.write_text(text, encoding="utf-8")

            completed = _run_checker(record_path)
            payload = _payload(completed)

        messages = "\n".join(str(issue["message"]) for issue in payload["issues"])  # type: ignore[index]
        self.assertEqual(completed.returncode, 1)
        self.assertIn("output fields must include queue output paths", messages)

    def test_semantic_checker_rejects_missing_pairwise_comparison(self) -> None:
        with TemporaryDirectory() as directory:
            record_path = Path(directory) / "research-cycle-no-pairwise.md"
            text = _set_field(
                _ready_metaheuristic_record(record_path),
                "pairwise_comparison_when_controlled",
                "no",
            )
            record_path.write_text(text, encoding="utf-8")

            completed = _run_checker(record_path)
            payload = _payload(completed)

        messages = "\n".join(str(issue["message"]) for issue in payload["issues"])  # type: ignore[index]
        self.assertEqual(completed.returncode, 1)
        self.assertIn("pairwise comparison command", messages)

    def test_semantic_checker_rejects_missing_original_benchmark_framing(self) -> None:
        with TemporaryDirectory() as directory:
            record_path = Path(directory) / "research-cycle-wrong-framing.md"
            text = _set_field(
                _ready_metaheuristic_record(record_path),
                "benchmark_framing_status",
                "full_reproduction",
            )
            record_path.write_text(text, encoding="utf-8")

            completed = _run_checker(record_path)
            payload = _payload(completed)

        messages = "\n".join(str(issue["message"]) for issue in payload["issues"])  # type: ignore[index]
        self.assertEqual(completed.returncode, 1)
        self.assertIn("benchmark_framing_status must be original_benchmark_inspired_by_sbpo2025", messages)

    def test_semantic_checker_rejects_unknown_candidate_id(self) -> None:
        with TemporaryDirectory() as directory:
            record_path = Path(directory) / "research-cycle-unknown-candidate.md"
            text = _set_field(
                _ready_metaheuristic_record(record_path),
                "candidate_id",
                "mh_missing_candidate",
            )
            record_path.write_text(text, encoding="utf-8")

            completed = _run_checker(record_path)
            payload = _payload(completed)

        messages = "\n".join(str(issue["message"]) for issue in payload["issues"])  # type: ignore[index]
        self.assertEqual(completed.returncode, 1)
        self.assertIn("candidate_id must exist", messages)

    def test_semantic_checker_rejects_placeholder_candidate_id(self) -> None:
        with TemporaryDirectory() as directory:
            record_path = Path(directory) / "research-cycle-placeholder-candidate.md"
            text = _set_field(
                _ready_metaheuristic_record(record_path),
                "candidate_id",
                "TBD; choose candidate_id before execution",
            )
            record_path.write_text(text, encoding="utf-8")

            completed = _run_checker(record_path)
            payload = _payload(completed)

        issues = payload["issues"]  # type: ignore[index]
        self.assertEqual(completed.returncode, 1)
        self.assertTrue(
            any(
                issue["field"] == "candidate_id" and "placeholder" in issue["message"]
                for issue in issues
            )
        )

    def test_semantic_checker_rejects_wrong_axis_candidate_id(self) -> None:
        with TemporaryDirectory() as directory:
            record_path = Path(directory) / "research-cycle-wrong-axis-candidate.md"
            text = _set_field(
                _ready_metaheuristic_record(record_path),
                "candidate_id",
                "ls_segment_boundary_shift",
            )
            record_path.write_text(text, encoding="utf-8")

            completed = _run_checker(record_path)
            payload = _payload(completed)

        messages = "\n".join(str(issue["message"]) for issue in payload["issues"])  # type: ignore[index]
        self.assertEqual(completed.returncode, 1)
        self.assertIn("belongs to axis 'local_search'", messages)

    def test_semantic_checker_rejects_wrong_queue_candidate_id(self) -> None:
        with TemporaryDirectory() as directory:
            record_path = Path(directory) / "research-cycle-wrong-queue-candidate.md"
            text = _set_field(
                _ready_metaheuristic_record(record_path),
                "cycle_label",
                "other-metaheuristic-cycle",
            )
            record_path.write_text(text, encoding="utf-8")

            completed = _run_checker(record_path)
            payload = _payload(completed)

        messages = "\n".join(str(issue["message"]) for issue in payload["issues"])  # type: ignore[index]
        self.assertEqual(completed.returncode, 1)
        self.assertIn("candidate_id mh_gvns_route_segment_order is queued for 'next_metaheuristic_experiment'", messages)

    def test_semantic_checker_rejects_infrastructure_sentinel_for_algorithm_cycle(self) -> None:
        with TemporaryDirectory() as directory:
            record_path = Path(directory) / "research-cycle-bad-sentinel.md"
            text = _set_field(
                _ready_metaheuristic_record(record_path),
                "candidate_id",
                "not_applicable_infrastructure_cycle",
            )
            record_path.write_text(text, encoding="utf-8")

            completed = _run_checker(record_path)
            payload = _payload(completed)

        messages = "\n".join(str(issue["message"]) for issue in payload["issues"])  # type: ignore[index]
        self.assertEqual(completed.returncode, 1)
        self.assertIn("valid only for research_axis='experiment_infrastructure'", messages)

    def test_hygiene_validator_still_accepts_starter_record_structure(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "validate_reproducibility_hygiene.py"), "--json"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        payload = json.loads(completed.stdout)

        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["error_count"], 0)
        self.assertGreaterEqual(payload["checked_research_cycle_records"], len(STARTER_RECORDS))


if __name__ == "__main__":
    unittest.main()
