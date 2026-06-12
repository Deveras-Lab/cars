from __future__ import annotations

import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_local_search_ablation.py"


class LocalSearchAblationRunnerTests(unittest.TestCase):
    def test_cli_runs_selected_configs_and_writes_instance_summary(self) -> None:
        with TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            raw = tmp / "local_search_move_ablation_next_runs.csv"
            by_instance = tmp / "local_search_move_ablation_next_by_instance.csv"
            summary = tmp / "local_search_move_ablation_next_summary.csv"

            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--passes",
                    "1",
                    "--max-evaluations",
                    "80",
                    "--protocol-label",
                    "local_search_move_ablation_next",
                    "--evidence-label",
                    "diagnostic_evidence",
                    "--analysis-scope",
                    "local_search_move_ablation_next",
                    "--budget-note",
                    "unit_test_local_search_move_ablation_next",
                    "--config",
                    "local_search_no_new_move_control",
                    "--config",
                    "two_opt_segment_reopt",
                    "--output",
                    str(raw),
                    "--instance-output",
                    str(by_instance),
                    "--summary-output",
                    str(summary),
                ],
                cwd=ROOT,
                check=True,
                text=True,
                capture_output=True,
            )

            self.assertIn("wrote 2 rows", completed.stdout)
            raw_rows = _read_rows(raw)
            instance_rows = _read_rows(by_instance)
            summary_rows = _read_rows(summary)
            labels = {row["config_label"] for row in raw_rows}
            self.assertEqual(labels, {"local_search_no_new_move_control", "two_opt_segment_reopt"})
            self.assertEqual(len(instance_rows), 2)
            self.assertEqual(len(summary_rows), 2)
            self.assertEqual({row["evidence_label"] for row in raw_rows}, {"diagnostic_evidence"})
            self.assertTrue(all(row["work_units_kind"] == "solution_cost_calls" for row in raw_rows))
            self.assertTrue(all(row["class"] == "noneuclidean" for row in raw_rows))


def _read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


if __name__ == "__main__":
    unittest.main()
