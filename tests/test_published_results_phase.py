from __future__ import annotations

import csv
import importlib.util
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_published_results.py"

spec = importlib.util.spec_from_file_location("build_published_results", SCRIPT)
assert spec is not None
published = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = published
spec.loader.exec_module(published)


class PublishedResultsPhaseTests(unittest.TestCase):
    def test_builder_creates_reviewed_58_row_table(self) -> None:
        manifest_rows = published._read_manifest(ROOT / "data" / "manifests" / "historical_58_instances.csv")
        rows = published.build_published_rows(
            input_paths={
                "euclidean": ROOT / "data" / "processed" / "paper_results_euclidean.csv",
                "noneuclidean": ROOT / "data" / "processed" / "paper_results_noneuclidean.csv",
            },
            manifest_rows=manifest_rows,
        )

        self.assertEqual(len(rows), 58)
        self.assertEqual({row["class"] for row in rows}, {"euclidean", "noneuclidean"})
        self.assertEqual(
            {row["semantic_profile"] for row in rows},
            {"unknown_published_historical"},
        )
        self.assertEqual(
            {row["optimality_label"] for row in rows},
            {"not_certified_status_missing"},
        )
        self.assertEqual(rows[0]["instance_id"], "Mauritania10e")
        self.assertEqual(rows[-1]["instance_id"], "Russia17n")

    def test_cli_writes_expected_schema(self) -> None:
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "sbpo2025_results.csv"
            exit_code = published.main(["--output", str(output)])
            self.assertEqual(exit_code, 0)
            with output.open(newline="", encoding="utf-8") as handle:
                reader = csv.DictReader(handle)
                rows = list(reader)

        self.assertEqual(reader.fieldnames, published.OUTPUT_COLUMNS)
        self.assertEqual(len(rows), 58)
        self.assertTrue(all(row["evidence_label"] == "published_historical_table" for row in rows))

    def test_missing_manifest_instance_fails_clearly(self) -> None:
        manifest_rows = published._read_manifest(ROOT / "data" / "manifests" / "historical_58_instances.csv")
        manifest_rows.pop("Mauritania10e")

        with self.assertRaisesRegex(ValueError, "Mauritania10e is absent"):
            published.build_published_rows(
                input_paths={
                    "euclidean": ROOT / "data" / "processed" / "paper_results_euclidean.csv",
                    "noneuclidean": ROOT / "data" / "processed" / "paper_results_noneuclidean.csv",
                },
                manifest_rows=manifest_rows,
            )


if __name__ == "__main__":
    unittest.main()
