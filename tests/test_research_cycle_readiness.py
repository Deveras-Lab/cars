from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_research_cycle_readiness.py"
STARTER_RECORDS = [
    ROOT / "docs" / "reproducibility" / "research-cycle-next-metaheuristic-experiment.md",
    ROOT / "docs" / "reproducibility" / "research-cycle-local-search-move-ablation-next.md",
    ROOT / "docs" / "reproducibility" / "research-cycle-next-formal-variation.md",
]
INFRA_RECORD = ROOT / "docs" / "reproducibility" / "research-cycle-infrastructure-cycle-record-tooling.md"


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


class ResearchCycleReadinessTests(unittest.TestCase):
    def test_starter_records_are_not_execution_ready(self) -> None:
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

    def test_concrete_execution_handoff_passes(self) -> None:
        with TemporaryDirectory() as directory:
            record_path = Path(directory) / "research-cycle-ready.md"
            text = STARTER_RECORDS[0].read_text(encoding="utf-8")
            replacements = {
                "cycle_owned_files": "scripts/run_hard_budget_sweep.py, scripts/analyze_config_pairwise.py, experiments/runs/ready_runs.csv, docs/reproducibility/ready-report.md",
                "out_of_scope_dirty_entries": "existing unrelated literature and historical experiment artifacts are out of scope for this execution handoff",
                "hypothesis": "GRASP+VND with config `grasp_rcl2_lsp1` will match or improve the selected ILS control on three non-Euclidean smoke instances under the same solution_cost_calls budget.",
                "expected_mechanism": "Restricted candidate construction plus local route improvement should reduce early poor city-car choices while preserving feasible return points.",
                "failure_mode": "The candidate loses paired runs or exceeds the configured solution_cost_calls budget on the smoke set.",
                "falsification_signal": "At least two of three instances favor the selected control, or exact gaps worsen on every paired instance.",
                "broader_followup_threshold": "Proceed only if the candidate wins at least half of non-tie paired runs without missing output metrics.",
                "scenario_or_config_path": "`experiments/protocols/research_cycle_queue_v1.json` queued cycle `next_metaheuristic_experiment` execution_template; candidate `grasp_rcl2_lsp1`",
                "focused_smoke_command": "PYTHONPATH=src python scripts/inspect_research_cycle_queue.py --cycle-label next_metaheuristic_experiment --candidate-algorithm grasp_vnd --candidate-config grasp_rcl2_lsp1; emitted smoke command: PYTHONPATH=src python scripts/run_hard_budget_sweep.py --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car --algorithm grasp_vnd --grasp-config grasp_rcl2_lsp1 --max-evaluations 600 --runs 3 --seed-base 20260612 --exact-source experiments/runs/rust_exact_noneuclidean_upto14.csv --output experiments/runs/ready_runs.csv --by-instance-output experiments/runs/ready_by_instance.csv --summary-output experiments/runs/ready_summary.csv",
                "readiness_preflight_command": f"python scripts/check_research_cycle_readiness.py {record_path}",
                "seeds_budget_scenarios_outputs_recorded": "yes; seed base 20260612, budget 600 solution_cost_calls, three non-Euclidean smoke instances, queue scenario, and output paths are recorded in this handoff.",
            }
            for field, value in replacements.items():
                text = _set_field(text, field, value)
            record_path.write_text(text, encoding="utf-8")

            completed = _run_checker(record_path)
            payload = _payload(completed)

        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertEqual(payload["status"], "ready")
        self.assertEqual(payload["issue_count"], 0)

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
