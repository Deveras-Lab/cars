from __future__ import annotations

import csv
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "experiments" / "protocols" / "phase5_memetic_budget_probe_v1.json"


class Phase5MemeticBudgetProbeTests(unittest.TestCase):
    def test_protocol_and_outputs_preserve_budgeted_profile_semantics(self) -> None:
        with PROTOCOL.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["protocol_label"], "phase5_memetic_budget_probe_v1")
        self.assertEqual(protocol["evidence_label"], "diagnostic_evidence")
        self.assertEqual(protocol["analysis_scope"], "phase5_memetic_budget_probe")
        self.assertEqual(protocol["work_units_kind"], "solution_cost_calls")
        self.assertEqual(protocol["max_evaluations"], 1200)
        self.assertEqual(protocol["runs"], 3)

        paper_raw = _read_csv(ROOT / protocol["profiles"][0]["outputs"]["raw_runs"])
        paper_summary = _read_csv(ROOT / protocol["profiles"][0]["outputs"]["summary"])
        corrected_raw = _read_csv(ROOT / protocol["profiles"][1]["outputs"]["raw_runs"])
        corrected_summary = _read_csv(ROOT / protocol["profiles"][1]["outputs"]["summary"])

        self.assertEqual(len(paper_raw), 12)
        self.assertEqual(len(paper_summary), 4)
        self.assertEqual(len(corrected_raw), 18)
        self.assertEqual(len(corrected_summary), 6)

        for row in paper_raw + corrected_raw:
            self.assertEqual(row["protocol_label"], "phase5_memetic_budget_probe_v1")
            self.assertEqual(row["evidence_label"], "diagnostic_evidence")
            self.assertEqual(row["analysis_scope"], "phase5_memetic_budget_probe")
            self.assertEqual(row["parameter_profile"], "explicit_parameter_override")
            self.assertEqual(row["population_size"], "20")
            self.assertEqual(row["recombination_rate"], "0.4")
            self.assertEqual(row["elite_rate"], "0.3")
            self.assertEqual(row["iterations"], "100")
            self.assertEqual(row["local_passes"], "1")
            self.assertEqual(row["max_evaluations"], "1200")
            self.assertLessEqual(int(row["evaluations"]), 1200)
            self.assertEqual(row["budget_exhausted"], "True")
            self.assertEqual(row["work_units_kind"], "solution_cost_calls")
            self.assertEqual(row["budget_note"], "phase5_memetic_solution_cost_budget_probe")
            self.assertEqual(row["status"], "ok")
            self.assertNotEqual(row["exact_cost"], "")
            self.assertNotEqual(row["gap_to_exact_percent"], "")

        self.assertEqual({row["algorithm_profile"] for row in paper_raw}, {"memetic_paper_faithful"})
        self.assertEqual({row["semantic_profile"] for row in paper_raw}, {"paper_odd_returns"})
        self.assertEqual({row["returnable_rule"] for row in paper_raw}, {"paper_odd"})
        self.assertEqual({row["exact_semantic_profile"] for row in paper_raw}, {"paper_odd_returns"})
        self.assertTrue(all(row["paper_memetic_min"] for row in paper_raw))

        self.assertEqual({row["algorithm_profile"] for row in corrected_raw}, {"memetic_corrected"})
        self.assertEqual({row["semantic_profile"] for row in corrected_raw}, {"intended_corrected"})
        self.assertEqual({row["returnable_rule"] for row in corrected_raw}, {"all"})
        self.assertEqual({row["exact_semantic_profile"] for row in corrected_raw}, {"intended_corrected"})
        self.assertEqual({row["paper_memetic_min"] for row in corrected_raw}, {""})
        self.assertEqual({row["gap_to_paper_memetic_percent"] for row in corrected_raw}, {""})
        self.assertEqual({row["class"] for row in corrected_raw}, {"noneuclidean", "synthetic_euclidean"})

        for row in paper_summary + corrected_summary:
            self.assertEqual(row["runs"], "3")
            self.assertEqual(row["max_evaluations"], "1200")
            self.assertEqual(row["budget_exhausted_runs"], "3")
            self.assertEqual(row["work_units_kind"], "solution_cost_calls")
            self.assertEqual(row["budget_note"], "phase5_memetic_solution_cost_budget_probe")


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


if __name__ == "__main__":
    unittest.main()
