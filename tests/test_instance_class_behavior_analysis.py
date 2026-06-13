from __future__ import annotations

import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from scripts import validate_reproducibility_hygiene as hygiene


ROOT = Path(__file__).resolve().parents[1]


class InstanceClassBehaviorAnalysisTests(unittest.TestCase):
    def test_script_writes_class_behavior_rows(self) -> None:
        with TemporaryDirectory() as directory:
            input_path = Path(directory) / "runs.csv"
            output_path = Path(directory) / "instance_class_behavior.csv"
            _write_rows(
                input_path,
                [
                    _row("Toy10n", "a", 0, 100, exact_cost=100, gap=0, elapsed_s="0.100", evaluations=50),
                    _row("Toy10n", "a", 1, 110, exact_cost=100, gap=10, elapsed_s="0.300", evaluations=70),
                    _row("Toy11n", "a", 0, 90, cities=11, exact_cost=90, gap=0),
                    _row("Toy10n", "b", 0, 105, exact_cost=100, gap=5),
                ],
            )

            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/analyze_instance_class_behavior.py",
                    "--input",
                    str(input_path),
                    "--output",
                    str(output_path),
                    "--protocol-label",
                    "class_behavior_test",
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("wrote 3 instance-class behavior rows", completed.stdout)
            rows = _read_rows(output_path)
            hygiene_issues = hygiene.validate_result_csv_file(output_path, Path(output_path).parent)

        toy10_a = _find_row(rows, config_label="a", city_count_band="10")
        self.assertEqual(toy10_a["instance_class"], "noneuclidean")
        self.assertEqual(toy10_a["scenario_label"], "base")
        self.assertEqual(toy10_a["instances"], "1")
        self.assertEqual(toy10_a["runs"], "2")
        self.assertEqual(toy10_a["mean_cost"], "105.000000")
        self.assertEqual(toy10_a["median_cost"], "105.000000")
        self.assertEqual(toy10_a["mean_gap_to_exact_percent"], "5.000000")
        self.assertEqual(toy10_a["mean_elapsed_s"], "0.200000")
        self.assertEqual(toy10_a["mean_evaluations"], "60.000000")
        self.assertEqual(toy10_a["exact_match_frequency"], "0.500000")
        self.assertEqual(toy10_a["best_solution_frequency"], "0.500000")
        self.assertEqual(hygiene_issues, [])

    def test_blank_exact_reference_leaves_exact_metrics_blank(self) -> None:
        with TemporaryDirectory() as directory:
            input_path = Path(directory) / "runs.csv"
            output_path = Path(directory) / "instance_class_behavior.csv"
            _write_rows(input_path, [_row("Toy10n", "a", 0, 100, exact_cost="", gap="")])

            subprocess.run(
                [
                    sys.executable,
                    "scripts/analyze_instance_class_behavior.py",
                    "--input",
                    str(input_path),
                    "--output",
                    str(output_path),
                    "--protocol-label",
                    "class_behavior_test",
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )
            rows = _read_rows(output_path)

        self.assertEqual(rows[0]["mean_gap_to_exact_percent"], "")
        self.assertEqual(rows[0]["exact_match_frequency"], "")
        self.assertEqual(rows[0]["best_solution_frequency"], "1.000000")

    def test_mixed_budget_inside_group_fails(self) -> None:
        with TemporaryDirectory() as directory:
            input_path = Path(directory) / "runs.csv"
            output_path = Path(directory) / "instance_class_behavior.csv"
            first = _row("Toy10n", "a", 0, 100, max_evaluations=600)
            second = _row("Toy10n", "a", 1, 95, max_evaluations=1200)
            _write_rows(input_path, [first, second])

            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/analyze_instance_class_behavior.py",
                    "--input",
                    str(input_path),
                    "--output",
                    str(output_path),
                    "--protocol-label",
                    "class_behavior_test",
                ],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )

        self.assertEqual(completed.returncode, 2)
        self.assertIn("mixed max_evaluations values", completed.stderr)

    def test_max_evaluations_filter_allows_budget_specific_output(self) -> None:
        with TemporaryDirectory() as directory:
            input_path = Path(directory) / "runs.csv"
            output_path = Path(directory) / "instance_class_behavior.csv"
            _write_rows(
                input_path,
                [
                    _row("Toy10n", "a", 0, 100, max_evaluations=600),
                    _row("Toy10n", "a", 1, 95, max_evaluations=1200),
                ],
            )

            subprocess.run(
                [
                    sys.executable,
                    "scripts/analyze_instance_class_behavior.py",
                    "--input",
                    str(input_path),
                    "--output",
                    str(output_path),
                    "--protocol-label",
                    "class_behavior_test",
                    "--max-evaluations",
                    "1200",
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )
            rows = _read_rows(output_path)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["mean_cost"], "95.000000")
        self.assertEqual(rows[0]["runs"], "1")

    def test_missing_cost_column_fails(self) -> None:
        with TemporaryDirectory() as directory:
            input_path = Path(directory) / "runs.csv"
            output_path = Path(directory) / "instance_class_behavior.csv"
            row = _row("Toy10n", "a", 0, 100)
            del row["best_cost"]
            _write_rows(input_path, [row])

            completed = subprocess.run(
                [
                    sys.executable,
                    "scripts/analyze_instance_class_behavior.py",
                    "--input",
                    str(input_path),
                    "--output",
                    str(output_path),
                    "--protocol-label",
                    "class_behavior_test",
                ],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )

        self.assertEqual(completed.returncode, 2)
        self.assertIn("best_cost or cost", completed.stderr)


def _write_rows(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _find_row(rows: list[dict[str, str]], **filters: str) -> dict[str, str]:
    for row in rows:
        if all(row[key] == value for key, value in filters.items()):
            return row
    raise AssertionError(f"missing row with filters {filters}")


def _row(
    name: str,
    config_label: str,
    run: int,
    cost: float,
    *,
    cities: int = 10,
    cars: int = 2,
    exact_cost: float | str = 100,
    gap: float | str = 0,
    elapsed_s: str = "0.010",
    evaluations: int = 10,
    max_evaluations: int = 600,
) -> dict[str, object]:
    return {
        "protocol_label": "source_protocol",
        "algorithm": "local_search",
        "config_label": config_label,
        "name": name,
        "class": "noneuclidean",
        "cities": cities,
        "cars": cars,
        "run": run,
        "seed": 20260612 + run,
        "best_cost": cost,
        "exact_cost": exact_cost,
        "gap_to_exact_percent": gap,
        "elapsed_s": elapsed_s,
        "evaluations": evaluations,
        "max_evaluations": max_evaluations,
        "work_units_kind": "solution_cost_calls",
        "evidence_label": "diagnostic_evidence",
        "analysis_scope": "unit_test_scope",
        "status": "ok",
    }


if __name__ == "__main__":
    unittest.main()
