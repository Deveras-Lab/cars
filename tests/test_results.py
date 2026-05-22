from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.results import read_results, summarize_results


class ResultsTests(unittest.TestCase):
    def test_extracted_table_counts(self) -> None:
        euclidean = read_results(ROOT / "data" / "processed" / "paper_results_euclidean.csv")
        noneuclidean = read_results(ROOT / "data" / "processed" / "paper_results_noneuclidean.csv")

        self.assertEqual(len(euclidean), 29)
        self.assertEqual(len(noneuclidean), 29)
        self.assertEqual(len(euclidean) + len(noneuclidean), 58)

    def test_summary_matches_extracted_tables(self) -> None:
        rows = []
        rows.extend(read_results(ROOT / "data" / "processed" / "paper_results_euclidean.csv"))
        rows.extend(read_results(ROOT / "data" / "processed" / "paper_results_noneuclidean.csv"))

        summary = summarize_results(rows)

        self.assertEqual(summary["count"], 58)
        self.assertEqual(summary["glpk_gap_zero"], 36)
        self.assertEqual(summary["memetic_better"], 17)


if __name__ == "__main__":
    unittest.main()
