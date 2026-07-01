from __future__ import annotations

import csv
import importlib.util
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_phase5_reference_optima.py"

spec = importlib.util.spec_from_file_location("build_phase5_reference_optima", SCRIPT)
assert spec is not None
builder = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = builder
spec.loader.exec_module(builder)


class Phase5ReferenceOptimaTests(unittest.TestCase):
    def test_generated_reference_file_contains_only_phase5_corrected_tracks(self) -> None:
        path = ROOT / "data" / "processed" / "phase5_corrected_reference_optima.csv"
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 26)
        self.assertEqual(
            {row["benchmark_track"] for row in rows},
            {"historical_noneuclidean", "synthetic_euclidean"},
        )
        self.assertTrue(all(row["semantic_profile"] == "intended_corrected" for row in rows))
        self.assertTrue(all(row["returnable_rule"] == "all" for row in rows))
        self.assertTrue(all(row["proven"] == "true" for row in rows))
        self.assertTrue(all(row["status"] == "ok" for row in rows))
        self.assertFalse(any(row["class"] == "euclidean" for row in rows))

        by_name = {row["name"]: row for row in rows}
        self.assertEqual(by_name["Mauritania10n"]["cost"], "571")
        self.assertEqual(by_name["Mauritania10n"]["reference_kind"], "literature_true_optimum")
        self.assertEqual(by_name["Mauritania10n"]["path"], "data/instances/noneuclidean/Mauritania10n.car")
        self.assertNotIn("BrasilRJ14n", by_name)
        self.assertNotIn("Libia14n", by_name)
        self.assertEqual(by_name["Mauritania10e_synth"]["cost"], "371")
        self.assertEqual(by_name["Mauritania10e_synth"]["reference_kind"], "synthetic_corrected_exact_dp")
        self.assertEqual(
            by_name["Mauritania10e_synth"]["path"],
            "data/synthetic/euclidean/Mauritania10e_synth.car",
        )
        self.assertEqual(by_name["Cazaquistao15e_synth"]["cost"], "419")
        self.assertEqual(by_name["Cazaquistao15e_synth"]["n_cities"], "15")
        self.assertEqual(by_name["Cazaquistao15e_synth"]["reference_kind"], "synthetic_corrected_exact_dp")

    def test_builder_reproduces_committed_reference_rows(self) -> None:
        expected_path = ROOT / "data" / "processed" / "phase5_corrected_reference_optima.csv"
        with expected_path.open(newline="", encoding="utf-8") as handle:
            expected = list(csv.DictReader(handle))

        observed = builder.build_rows(root=ROOT)

        self.assertEqual(observed, expected)


if __name__ == "__main__":
    unittest.main()
