from __future__ import annotations

import csv
import importlib.util
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_literature_true_optima_dp.py"

spec = importlib.util.spec_from_file_location("validate_literature_true_optima_dp", SCRIPT)
assert spec is not None
validator = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = validator
spec.loader.exec_module(validator)


class LiteratureTrueOptimaPhase4Tests(unittest.TestCase):
    def test_literature_true_optima_table_has_required_values_and_provenance(self) -> None:
        path = ROOT / "data" / "published" / "literature_true_optima.csv"
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))

        expected = {
            "Mauritania10e": ("euclidean", "10", "2", "540"),
            "Colombia11e": ("euclidean", "11", "2", "620"),
            "Angola12e": ("euclidean", "12", "2", "719"),
            "Peru13e": ("euclidean", "13", "2", "672"),
            "Libia14e": ("euclidean", "14", "2", "730"),
            "Congo15e": ("euclidean", "15", "2", "756"),
            "Argentina16e": ("euclidean", "16", "2", "955"),
            "BrasilRJ14e": ("euclidean", "14", "2", "294"),
            "BrasilRN16e": ("euclidean", "16", "2", "375"),
            "Mauritania10n": ("noneuclidean", "10", "2", "571"),
            "Colombia11n": ("noneuclidean", "11", "2", "639"),
            "Angola12n": ("noneuclidean", "12", "2", "656"),
            "Peru13n": ("noneuclidean", "13", "2", "693"),
            "Libia14n": ("noneuclidean", "14", "2", "760"),
            "Congo15n": ("noneuclidean", "15", "2", "886"),
            "Argentina16n": ("noneuclidean", "16", "2", "894"),
            "BrasilRJ14n": ("noneuclidean", "14", "2", "167"),
            "BrasilRN16n": ("noneuclidean", "16", "2", "188"),
        }
        by_instance = {row["instance"]: row for row in rows}

        self.assertEqual(set(by_instance), set(expected))
        self.assertEqual(len(rows), 18)
        for instance, (instance_class, n_cities, n_cars, optimum) in expected.items():
            row = by_instance[instance]
            self.assertEqual(row["class"], instance_class)
            self.assertEqual(row["semantic_profile"], "intended_corrected")
            self.assertEqual(row["n_cities"], n_cities)
            self.assertEqual(row["n_cars"], n_cars)
            self.assertEqual(row["true_optimum"], optimum)
            self.assertIn("Goldbarg", row["source"])
            self.assertIn("Dias", row["source"])
            self.assertEqual(row["table"], "IntechOpen Table 1; RAIRO-RO Table 3")
            self.assertEqual(row["method"], "backtrack/MTZ/P2/MILS")
            self.assertEqual(row["proven"], "true")

    def test_corrected_dp_reproduces_true_optima_and_sbpo_odd_values(self) -> None:
        rows = validator.validate_rows(
            true_optima_path=ROOT / "data" / "published" / "literature_true_optima.csv",
            sbpo_path=ROOT / "data" / "published" / "sbpo2025_results.csv",
            instances_dir=ROOT / "data" / "instances" / "noneuclidean",
            max_cities=13,
            max_states=5_000_000,
        )
        expected = {
            "Mauritania10n": ("571", "612", "41"),
            "Colombia11n": ("639", "639", "0"),
            "Angola12n": ("656", "671", "15"),
            "Peru13n": ("693", "707", "14"),
        }
        by_instance = {row["instance"]: row for row in rows}

        self.assertEqual(set(by_instance), set(expected))
        for instance, (true_value, sbpo_value, delta) in expected.items():
            row = by_instance[instance]
            self.assertEqual(row["dp_unrestricted_cost"], true_value)
            self.assertEqual(row["true_optimum"], true_value)
            self.assertEqual(row["dp_paper_odd_cost"], sbpo_value)
            self.assertEqual(row["sbpo2025_value"], sbpo_value)
            self.assertEqual(row["delta_sbpo_minus_true"], delta)
            self.assertEqual(row["all_matches_true_optimum"], "true")
            self.assertEqual(row["odd_matches_sbpo2025"], "true")
            self.assertEqual(row["semantic_profile"], "intended_corrected")
            self.assertEqual(row["path_c_evidence_labels"], "matches_true_optima_unrestricted;reproduced_paper_odd_returns")
            self.assertEqual(row["status"], "ok")


if __name__ == "__main__":
    unittest.main()
