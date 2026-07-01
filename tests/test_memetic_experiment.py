from __future__ import annotations

import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import INTENDED_CORRECTED, PAPER_ODD_RETURNS  # noqa: E402
from graph_optimization.memetic import MEMETIC_CORRECTED, MEMETIC_PAPER_FAITHFUL  # noqa: E402
from graph_optimization.memetic_experiment import (  # noqa: E402
    MemeticExperimentConfig,
    instance_paths_from_exact_source,
    run_memetic_experiment,
    write_memetic_experiment,
)


class MemeticExperimentTests(unittest.TestCase):
    def test_run_minimal_experiment_preserves_protocol_metadata(self) -> None:
        config = MemeticExperimentConfig(
            runs=1,
            population_size=6,
            iterations=1,
            seed_base=456,
            protocol_label="unit_memetic_protocol",
            analysis_scope="unit_test",
        )
        rows, summaries = run_memetic_experiment(
            ROOT,
            ["data/instances/noneuclidean/Mauritania10n.car"],
            config,
        )

        self.assertEqual(len(rows), 1)
        self.assertEqual(len(summaries), 1)
        self.assertEqual(rows[0]["protocol_label"], "unit_memetic_protocol")
        self.assertEqual(rows[0]["algorithm_profile"], MEMETIC_PAPER_FAITHFUL)
        self.assertEqual(rows[0]["semantic_profile"], PAPER_ODD_RETURNS)
        self.assertEqual(rows[0]["returnable_rule"], "paper_odd")
        self.assertEqual(rows[0]["parameter_profile"], "explicit_parameter_override")
        self.assertEqual(rows[0]["exact_semantic_profile"], PAPER_ODD_RETURNS)
        self.assertEqual(rows[0]["seed"], 456)
        self.assertEqual(rows[0]["evidence_label"], "baseline_reference")
        self.assertEqual(rows[0]["analysis_scope"], "unit_test")
        self.assertGreater(rows[0]["evaluations"], 0)
        self.assertEqual(summaries[0]["runs"], 1)
        self.assertEqual(summaries[0]["algorithm_profile"], MEMETIC_PAPER_FAITHFUL)
        self.assertEqual(summaries[0]["semantic_profile"], PAPER_ODD_RETURNS)
        self.assertEqual(summaries[0]["returnable_rule"], "paper_odd")
        self.assertEqual(summaries[0]["parameter_profile"], "explicit_parameter_override")
        self.assertEqual(summaries[0]["exact_cost"], 612.0)
        self.assertGreater(summaries[0]["mean_evaluations"], 0)

    def test_corrected_profile_does_not_gap_against_paper_exact_source(self) -> None:
        config = MemeticExperimentConfig(
            runs=1,
            population_size=6,
            iterations=1,
            seed_base=456,
            memetic_profile_label=MEMETIC_CORRECTED,
        )
        rows, summaries = run_memetic_experiment(
            ROOT,
            ["data/instances/noneuclidean/Mauritania10n.car"],
            config,
        )

        self.assertEqual(rows[0]["algorithm_profile"], MEMETIC_CORRECTED)
        self.assertEqual(rows[0]["semantic_profile"], INTENDED_CORRECTED)
        self.assertEqual(rows[0]["returnable_rule"], "all")
        self.assertEqual(rows[0]["exact_semantic_profile"], PAPER_ODD_RETURNS)
        self.assertEqual(rows[0]["exact_cost"], "")
        self.assertEqual(rows[0]["gap_to_exact_percent"], "")
        self.assertEqual(rows[0]["paper_memetic_min"], "")
        self.assertEqual(rows[0]["gap_to_paper_memetic_percent"], "")
        self.assertEqual(summaries[0]["exact_cost"], "")
        self.assertEqual(summaries[0]["gap_to_exact_percent"], "")
        self.assertEqual(summaries[0]["paper_memetic_min"], "")
        self.assertEqual(summaries[0]["gap_to_paper_memetic_percent"], "")

    def test_memetic_experiment_writes_budget_audit_columns(self) -> None:
        config = MemeticExperimentConfig(
            runs=1,
            population_size=6,
            iterations=100,
            seed_base=456,
            max_evaluations=20,
            budget_note="phase5_memetic_solution_cost_budget_probe",
        )
        rows, summaries = run_memetic_experiment(
            ROOT,
            ["data/instances/noneuclidean/Mauritania10n.car"],
            config,
        )

        self.assertEqual(rows[0]["max_evaluations"], 20)
        self.assertLessEqual(rows[0]["evaluations"], 20)
        self.assertEqual(rows[0]["budget_exhausted"], True)
        self.assertEqual(rows[0]["work_units_kind"], "solution_cost_calls")
        self.assertEqual(rows[0]["budget_note"], "phase5_memetic_solution_cost_budget_probe")
        self.assertLess(rows[0]["iterations_completed"], 100)
        self.assertEqual(summaries[0]["max_evaluations"], 20)
        self.assertEqual(summaries[0]["budget_exhausted_runs"], 1)
        self.assertEqual(summaries[0]["work_units_kind"], "solution_cost_calls")

    def test_corrected_profile_uses_phase5_reference_for_noneuclidean(self) -> None:
        config = MemeticExperimentConfig(
            runs=1,
            population_size=6,
            iterations=1,
            seed_base=456,
            memetic_profile_label=MEMETIC_CORRECTED,
            exact_source="data/processed/phase5_corrected_reference_optima.csv",
            exact_semantic_profile=INTENDED_CORRECTED,
        )
        rows, summaries = run_memetic_experiment(
            ROOT,
            ["data/instances/noneuclidean/Mauritania10n.car"],
            config,
        )

        self.assertEqual(rows[0]["semantic_profile"], INTENDED_CORRECTED)
        self.assertEqual(rows[0]["returnable_rule"], "all")
        self.assertEqual(rows[0]["exact_cost"], 571.0)
        self.assertNotEqual(rows[0]["gap_to_exact_percent"], "")
        self.assertEqual(rows[0]["paper_memetic_min"], "")
        self.assertEqual(rows[0]["gap_to_paper_memetic_percent"], "")
        self.assertEqual(summaries[0]["exact_cost"], 571.0)
        self.assertEqual(summaries[0]["paper_memetic_min"], "")

    def test_corrected_profile_uses_phase5_reference_for_synthetic_euclidean(self) -> None:
        config = MemeticExperimentConfig(
            runs=1,
            population_size=6,
            iterations=1,
            seed_base=456,
            memetic_profile_label=MEMETIC_CORRECTED,
            exact_source="data/processed/phase5_corrected_reference_optima.csv",
            exact_semantic_profile=INTENDED_CORRECTED,
        )
        rows, summaries = run_memetic_experiment(
            ROOT,
            ["data/synthetic/euclidean/Mauritania10e_synth.car"],
            config,
        )

        self.assertEqual(rows[0]["class"], "synthetic_euclidean")
        self.assertEqual(rows[0]["semantic_profile"], INTENDED_CORRECTED)
        self.assertEqual(rows[0]["returnable_rule"], "all")
        self.assertEqual(rows[0]["exact_cost"], 371.0)
        self.assertNotEqual(rows[0]["gap_to_exact_percent"], "")
        self.assertEqual(summaries[0]["class"], "synthetic_euclidean")
        self.assertEqual(summaries[0]["exact_cost"], 371.0)

    def test_instance_path_inference_supports_phase5_synthetic_reference(self) -> None:
        paths = instance_paths_from_exact_source(
            ROOT,
            exact_source="data/processed/phase5_corrected_reference_optima.csv",
            max_cities=9,
            instance_class="synthetic_euclidean",
        )

        self.assertEqual(paths, ["data/synthetic/euclidean/Egito9e_synth.car"])

    def test_writer_creates_raw_and_summary_outputs(self) -> None:
        config = MemeticExperimentConfig(runs=1, population_size=6, iterations=1)
        with TemporaryDirectory() as directory:
            raw_path = Path(directory) / "runs.csv"
            summary_path = Path(directory) / "summary.csv"
            _, _, raw_count, summary_count = write_memetic_experiment(
                ROOT,
                raw_path,
                summary_path,
                config,
                instance_paths=["data/instances/noneuclidean/Mauritania10n.car"],
            )

            self.assertEqual(raw_count, 1)
            self.assertEqual(summary_count, 1)
            with raw_path.open(newline="", encoding="utf-8") as handle:
                raw_rows = list(csv.DictReader(handle))
            with summary_path.open(newline="", encoding="utf-8") as handle:
                summary_rows = list(csv.DictReader(handle))

            self.assertEqual(len(raw_rows), 1)
            self.assertEqual(len(summary_rows), 1)

    def test_script_default_protocol_label_follows_selected_profile(self) -> None:
        with TemporaryDirectory() as directory:
            raw_path = Path(directory) / "runs.csv"
            summary_path = Path(directory) / "summary.csv"
            subprocess.run(
                [
                    sys.executable,
                    "scripts/run_memetic_exact_subset.py",
                    "--memetic-profile",
                    MEMETIC_CORRECTED,
                    "--exact-source",
                    "data/processed/phase5_corrected_reference_optima.csv",
                    "--exact-semantic-profile",
                    INTENDED_CORRECTED,
                    "--evidence-label",
                    "diagnostic_evidence",
                    "--analysis-scope",
                    "phase5_profile_default_smoke",
                    "--instances",
                    "data/instances/noneuclidean/Mauritania10n.car",
                    "--runs",
                    "1",
                    "--population",
                    "6",
                    "--iterations",
                    "1",
                    "--output",
                    str(raw_path),
                    "--summary-output",
                    str(summary_path),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )
            with raw_path.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))

        self.assertEqual(rows[0]["protocol_label"], "memetic_corrected_exact_subset")
        self.assertEqual(rows[0]["algorithm_profile"], MEMETIC_CORRECTED)
        self.assertEqual(rows[0]["evidence_label"], "diagnostic_evidence")
        self.assertEqual(rows[0]["analysis_scope"], "phase5_profile_default_smoke")

    def test_script_infers_synthetic_euclidean_instances_from_phase5_reference(self) -> None:
        with TemporaryDirectory() as directory:
            raw_path = Path(directory) / "runs.csv"
            summary_path = Path(directory) / "summary.csv"
            subprocess.run(
                [
                    sys.executable,
                    "scripts/run_memetic_exact_subset.py",
                    "--memetic-profile",
                    MEMETIC_CORRECTED,
                    "--instance-class",
                    "synthetic_euclidean",
                    "--exact-source",
                    "data/processed/phase5_corrected_reference_optima.csv",
                    "--exact-semantic-profile",
                    INTENDED_CORRECTED,
                    "--max-cities",
                    "9",
                    "--runs",
                    "1",
                    "--population",
                    "6",
                    "--iterations",
                    "1",
                    "--output",
                    str(raw_path),
                    "--summary-output",
                    str(summary_path),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )
            with raw_path.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "Egito9e_synth")
        self.assertEqual(rows[0]["class"], "synthetic_euclidean")
        self.assertEqual(rows[0]["path"], "data/synthetic/euclidean/Egito9e_synth.car")
        self.assertEqual(rows[0]["semantic_profile"], INTENDED_CORRECTED)
        self.assertEqual(rows[0]["returnable_rule"], "all")
        self.assertEqual(rows[0]["exact_cost"], "347.0")


if __name__ == "__main__":
    unittest.main()
