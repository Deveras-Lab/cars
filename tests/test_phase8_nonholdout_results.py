from __future__ import annotations

import csv
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_phase8_nonholdout_results import validate_results  # noqa: E402


SOURCE_HEURISTIC_PREFIX = ROOT / "experiments" / "runs" / "phase8_nonholdout_pilot_heuristics"
SOURCE_VARIANT_PREFIX = ROOT / "experiments" / "runs" / "phase8_nonholdout_pilot_variants"


class Phase8NonHoldoutResultsValidationTests(unittest.TestCase):
    def test_current_pilot_artifacts_pass(self) -> None:
        result = validate_results()

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertGreaterEqual(result.summary["present_artifact_group_count"], 2)
        self.assertEqual(result.summary["phase8_gate_status"], "nonholdout_results_validated_holdout_locked")
        prefixes = {
            row["artifact_prefix"]
            for row in result.summary["artifact_groups"]
            if row["artifact_status"] == "present"
        }
        self.assertIn("experiments/runs/phase8_nonholdout_pilot_heuristics", prefixes)
        self.assertIn("experiments/runs/phase8_nonholdout_pilot_variants", prefixes)
        self.assertIn(
            result.summary["phase8_execution_status"],
            {"partial_nonholdout_execution", "complete_nonholdout_execution"},
        )
        self.assertEqual(result.summary["nonholdout_coverage"]["total_planned_row_count"], 43200)

    def test_reports_partial_official_execution_coverage(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            heuristic_prefix = _copy_artifact_group(
                root,
                SOURCE_HEURISTIC_PREFIX,
                "phase8_corrected_heuristic_benchmark",
            )
            variant_prefix = _copy_artifact_group(root, SOURCE_VARIANT_PREFIX, "phase8_variant_benchmark")
            heuristic_rows = len(_read_csv(Path(f"{heuristic_prefix}_runs.csv")))
            variant_rows = len(_read_csv(Path(f"{variant_prefix}_runs.csv")))

            result = validate_results(artifact_prefixes=[heuristic_prefix, variant_prefix])

        self.assertEqual(result.issue_count, 0, result.issues)
        coverage = result.summary["nonholdout_coverage"]
        self.assertEqual(result.summary["phase8_execution_status"], "partial_nonholdout_execution")
        self.assertEqual(coverage["execution_status"], "partial_nonholdout_execution")
        self.assertEqual(coverage["total_planned_row_count"], 43200)
        self.assertEqual(coverage["total_covered_raw_row_count"], heuristic_rows + variant_rows)
        self.assertEqual(coverage["total_pending_row_count"], 43200 - heuristic_rows - variant_rows)
        self.assertEqual(coverage["families"]["heuristics"]["planned_row_count"], 15840)
        self.assertEqual(coverage["families"]["heuristics"]["covered_raw_row_count"], heuristic_rows)
        self.assertEqual(coverage["families"]["variants"]["planned_row_count"], 27360)
        self.assertEqual(coverage["families"]["variants"]["covered_raw_row_count"], variant_rows)

    def test_rejects_raw_final_holdout_leak(self) -> None:
        with TemporaryDirectory() as directory:
            prefix = _copy_artifact_group(Path(directory))
            raw = Path(f"{prefix}_runs.csv")
            rows = _read_csv(raw)
            rows[0]["split"] = "final_holdout_locked"
            _write_csv(raw, rows)

            result = validate_results(artifact_prefixes=[prefix])

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("split must be train/validation" in issue for issue in result.issues))

    def test_rejects_over_budget_mismatch(self) -> None:
        with TemporaryDirectory() as directory:
            prefix = _copy_artifact_group(Path(directory))
            raw = Path(f"{prefix}_runs.csv")
            rows = _read_csv(raw)
            rows[0]["evaluations"] = "601"
            rows[0]["max_evaluations"] = "600"
            rows[0]["over_budget"] = "False"
            _write_csv(raw, rows)

            result = validate_results(artifact_prefixes=[prefix])

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("over_budget=False but evaluations>600 is True" in issue for issue in result.issues))

    def test_rejects_statistics_final_holdout_count(self) -> None:
        with TemporaryDirectory() as directory:
            prefix = _copy_artifact_group(Path(directory))
            stats_path = Path(f"{prefix}_statistics.json")
            with stats_path.open(encoding="utf-8") as handle:
                stats = json.load(handle)
            stats["final_holdout_rows"] = 1
            with stats_path.open("w", encoding="utf-8") as handle:
                json.dump(stats, handle, indent=2, sort_keys=True)
                handle.write("\n")

            result = validate_results(artifact_prefixes=[prefix])

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("final_holdout_rows must be 0" in issue for issue in result.issues))

    def test_rejects_duplicate_raw_key(self) -> None:
        with TemporaryDirectory() as directory:
            prefix = _copy_artifact_group(Path(directory))
            raw = Path(f"{prefix}_runs.csv")
            rows = _read_csv(raw)
            rows.append(dict(rows[0]))
            _write_csv(raw, rows)

            result = validate_results(artifact_prefixes=[prefix])

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("duplicate raw run key" in issue for issue in result.issues))

    def test_rejects_negative_exact_gap_contradiction(self) -> None:
        with TemporaryDirectory() as directory:
            prefix = _copy_artifact_group(Path(directory))
            raw = Path(f"{prefix}_runs.csv")
            rows = _read_csv(raw)
            exact = float(rows[0]["exact_cost"])
            rows[0]["best_cost"] = str(exact - 1.0)
            rows[0]["gap_to_exact_percent"] = f"{100.0 * ((exact - 1.0) - exact) / exact:.6f}"
            _write_csv(raw, rows)

            result = validate_results(artifact_prefixes=[prefix])

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(
            any("negative gap_to_exact_percent contradicts" in issue for issue in result.issues),
            result.issues,
        )


def _copy_artifact_group(
    directory: Path,
    source_prefix: Path = SOURCE_HEURISTIC_PREFIX,
    target_name: str | None = None,
) -> Path:
    target_prefix = directory / (target_name or source_prefix.name)
    for suffix in ("_runs.csv", "_by_instance.csv", "_summary.csv", "_statistics.json"):
        shutil.copyfile(Path(f"{source_prefix}{suffix}"), Path(f"{target_prefix}{suffix}"))
    return target_prefix


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    unittest.main()
