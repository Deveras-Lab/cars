from __future__ import annotations

import csv
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "experiments" / "protocols" / "phase5_memetic_historical_anchor_30run_v1.json"


class Phase5MemeticHistoricalAnchor30RunTests(unittest.TestCase):
    def test_protocol_and_outputs_preserve_historical_profile_contract(self) -> None:
        with PROTOCOL.open(encoding="utf-8") as handle:
            protocol = json.load(handle)

        self.assertEqual(protocol["protocol_label"], "phase5_memetic_historical_anchor_30run_v1")
        self.assertEqual(protocol["status"], "executed")
        self.assertEqual(protocol["evidence_label"], "diagnostic_evidence")
        self.assertEqual(protocol["analysis_scope"], "phase5_memetic_historical_anchor_30run")
        self.assertEqual(protocol["parameter_policy"], "profile_default_parameters")
        self.assertEqual(protocol["runs"], 30)

        defaults = protocol["parameter_defaults"]
        self.assertEqual(defaults["population_size"], 150)
        self.assertEqual(defaults["recombination_rate"], 0.4)
        self.assertEqual(defaults["elite_rate"], 0.3)
        self.assertEqual(defaults["iterations"], 100)
        self.assertEqual(defaults["local_passes"], 2)
        self.assertIsNone(defaults["max_evaluations"])

        paper_raw = _read_csv(ROOT / protocol["profiles"][0]["outputs"]["raw_runs"])
        paper_summary = _read_csv(ROOT / protocol["profiles"][0]["outputs"]["summary"])
        corrected_raw = _read_csv(ROOT / protocol["profiles"][1]["outputs"]["raw_runs"])
        corrected_summary = _read_csv(ROOT / protocol["profiles"][1]["outputs"]["summary"])

        self.assertEqual(len(paper_raw), 30)
        self.assertEqual(len(paper_summary), 1)
        self.assertEqual(len(corrected_raw), 60)
        self.assertEqual(len(corrected_summary), 2)

        for row in paper_raw + corrected_raw:
            self.assertEqual(row["protocol_label"], "phase5_memetic_historical_anchor_30run_v1")
            self.assertEqual(row["evidence_label"], "diagnostic_evidence")
            self.assertEqual(row["analysis_scope"], "phase5_memetic_historical_anchor_30run")
            self.assertEqual(row["parameter_profile"], "profile_default_parameters")
            self.assertEqual(row["population_size"], "150")
            self.assertEqual(row["recombination_rate"], "0.4")
            self.assertEqual(row["elite_rate"], "0.3")
            self.assertEqual(row["iterations"], "100")
            self.assertEqual(row["local_passes"], "2")
            self.assertEqual(row["max_evaluations"], "")
            self.assertEqual(row["budget_exhausted"], "False")
            self.assertEqual(row["work_units_kind"], "")
            self.assertEqual(row["budget_note"], "unbounded_profile_run")
            self.assertEqual(row["status"], "ok")
            self.assertNotEqual(row["exact_cost"], "")
            self.assertNotEqual(row["gap_to_exact_percent"], "")
            self.assertEqual(row["iterations_completed"], "100")
            self.assertGreater(int(row["evaluations"]), 0)

        self.assertEqual({row["algorithm_profile"] for row in paper_raw}, {"memetic_paper_faithful"})
        self.assertEqual({row["semantic_profile"] for row in paper_raw}, {"paper_odd_returns"})
        self.assertEqual({row["returnable_rule"] for row in paper_raw}, {"paper_odd"})
        self.assertEqual({row["name"] for row in paper_raw}, {"Mauritania10n"})
        self.assertEqual({row["paper_memetic_min"] for row in paper_raw}, {"612.0"})

        self.assertEqual({row["algorithm_profile"] for row in corrected_raw}, {"memetic_corrected"})
        self.assertEqual({row["semantic_profile"] for row in corrected_raw}, {"intended_corrected"})
        self.assertEqual({row["returnable_rule"] for row in corrected_raw}, {"all"})
        self.assertEqual({row["name"] for row in corrected_raw}, {"Mauritania10n", "Egito9e_synth"})
        self.assertEqual({row["class"] for row in corrected_raw}, {"noneuclidean", "synthetic_euclidean"})
        self.assertEqual({row["paper_memetic_min"] for row in corrected_raw}, {""})
        self.assertEqual({row["gap_to_paper_memetic_percent"] for row in corrected_raw}, {""})

        for row in paper_summary + corrected_summary:
            self.assertEqual(row["runs"], "30")
            self.assertEqual(row["parameter_profile"], "profile_default_parameters")
            self.assertEqual(row["max_evaluations"], "")
            self.assertEqual(row["budget_exhausted_runs"], "0")


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


if __name__ == "__main__":
    unittest.main()
