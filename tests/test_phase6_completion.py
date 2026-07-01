from __future__ import annotations

import csv
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from validate_phase6_completion import (  # noqa: E402
    DEFAULT_BY_INSTANCE,
    DEFAULT_PROTOCOL,
    DEFAULT_RUNS,
    DEFAULT_SUMMARY,
    validate_completion,
)


class Phase6CompletionTests(unittest.TestCase):
    def test_current_phase6_smoke_gate_passes(self) -> None:
        result = validate_completion()

        self.assertEqual(result.issue_count, 0, result.issues[:5])
        self.assertEqual(result.summary["phase6_gate_status"], "passed")
        self.assertEqual(result.summary["phase7_gate_status"], "unblocked")
        self.assertGreaterEqual(result.summary["runs"]["row_count"], 15)

    def test_rejects_missing_dp_telemetry(self) -> None:
        with TemporaryDirectory() as directory:
            tmp = Path(directory)
            protocol = tmp / "protocol.json"
            runs = tmp / "runs.csv"
            by_instance = tmp / "by_instance.csv"
            summary = tmp / "summary.csv"
            shutil.copy(DEFAULT_PROTOCOL, protocol)
            shutil.copy(DEFAULT_BY_INSTANCE, by_instance)
            shutil.copy(DEFAULT_SUMMARY, summary)
            rows = _read_rows(DEFAULT_RUNS)
            for row in rows:
                if row["config_label"] == "phase6_grasp_vnd":
                    row["fixed_route_dp_calls"] = "0"
                    row["fixed_route_dp_objective_evaluations"] = "0"
                    row["complete_evaluations"] = row["evaluations"]
            _write_rows(runs, rows)

            result = validate_completion(
                protocol=protocol,
                runs=runs,
                by_instance=by_instance,
                summary=summary,
            )

        self.assertNotEqual(result.issue_count, 0)
        self.assertTrue(any("phase6_grasp_vnd" in issue for issue in result.issues))

    def test_rejects_missing_regret_operator_counts(self) -> None:
        with TemporaryDirectory() as directory:
            tmp = Path(directory)
            protocol = tmp / "protocol.json"
            runs = tmp / "runs.csv"
            by_instance = tmp / "by_instance.csv"
            summary = tmp / "summary.csv"
            shutil.copy(DEFAULT_PROTOCOL, protocol)
            shutil.copy(DEFAULT_BY_INSTANCE, by_instance)
            shutil.copy(DEFAULT_SUMMARY, summary)
            rows = _read_rows(DEFAULT_RUNS)
            for row in rows:
                if row["config_label"] == "phase6_ils_regret":
                    row["perturbation_operator_counts"] = ""
            _write_rows(runs, rows)

            result = validate_completion(
                protocol=protocol,
                runs=runs,
                by_instance=by_instance,
                summary=summary,
            )

        self.assertNotEqual(result.issue_count, 0)
        self.assertTrue(any("route_block+regret" in issue for issue in result.issues))


def _read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_rows(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    unittest.main()
