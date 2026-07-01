from __future__ import annotations

import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from run_phase8_nonholdout_benchmark import (  # noqa: E402
    DEFAULT_CONFIG_MANIFEST,
    DEFAULT_PROTOCOL,
    DEFAULT_SPLIT_MANIFEST,
    build_run_plan,
    main,
)


class Phase8NonHoldoutBenchmarkTests(unittest.TestCase):
    def test_build_plan_excludes_holdout_and_carries_checksums(self) -> None:
        protocol = _read_json(DEFAULT_PROTOCOL)
        split_manifest = _read_json(DEFAULT_SPLIT_MANIFEST)
        config_manifest = _read_json(DEFAULT_CONFIG_MANIFEST)

        plan = build_run_plan(
            protocol,
            split_manifest,
            config_manifest,
            family="heuristics",
            splits=["train"],
            budgets=[80],
            runs=2,
            config_ids=["phase8_grasp_vnd_control"],
            instance_names=["Mauritania10n"],
            limit_instances=None,
            limit_configs=None,
            limit_budgets=None,
        )

        self.assertEqual(len(plan), 2)
        self.assertTrue(all(row.split == "train" for row in plan))
        self.assertTrue(all(row.instance["holdout_locked"] is False for row in plan))
        self.assertTrue(all(row.instance["instance_sha256"] for row in plan))
        self.assertTrue(all(row.config["config_sha256"] for row in plan))
        self.assertEqual(len({row.seed for row in plan}), 2)

    def test_rejects_final_holdout_split(self) -> None:
        protocol = _read_json(DEFAULT_PROTOCOL)
        split_manifest = _read_json(DEFAULT_SPLIT_MANIFEST)
        config_manifest = _read_json(DEFAULT_CONFIG_MANIFEST)

        with self.assertRaisesRegex(ValueError, "final holdout is locked"):
            build_run_plan(
                protocol,
                split_manifest,
                config_manifest,
                family="heuristics",
                splits=["final_holdout_locked"],
                budgets=[80],
                runs=1,
                config_ids=["phase8_grasp_vnd_control"],
                instance_names=[],
                limit_instances=1,
                limit_configs=1,
                limit_budgets=None,
            )

    def test_main_writes_nonholdout_smoke_outputs_with_provenance(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "runs.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            statistics = Path(directory) / "statistics.json"
            plan = Path(directory) / "plan.csv"

            exit_code = main(
                [
                    "--family",
                    "heuristics",
                    "--split",
                    "train",
                    "--instance",
                    "Mauritania10n",
                    "--config-id",
                    "phase8_grasp_vnd_control",
                    "--budget",
                    "80",
                    "--runs",
                    "1",
                    "--raw-output",
                    str(raw),
                    "--instance-output",
                    str(by_instance),
                    "--summary-output",
                    str(summary),
                    "--statistics-output",
                    str(statistics),
                    "--plan-output",
                    str(plan),
                    "--bootstrap-samples",
                    "20",
                    "--max-run-wall-time-s",
                    "30",
                ]
            )

            raw_rows = _read_csv(raw)
            by_instance_rows = _read_csv(by_instance)
            summary_rows = _read_csv(summary)
            stats = _read_json(statistics)
            plan_rows = _read_csv(plan)

        self.assertEqual(exit_code, 0)
        self.assertEqual(len(raw_rows), 1)
        self.assertEqual(len(by_instance_rows), 1)
        self.assertEqual(len(summary_rows), 1)
        self.assertEqual(len(plan_rows), 1)
        row = raw_rows[0]
        self.assertEqual(row["split"], "train")
        self.assertEqual(row["status"], "ok")
        self.assertEqual(row["family"], "heuristics")
        self.assertEqual(row["semantic_profile"], "intended_corrected")
        self.assertEqual(row["returnable_rule"], "all")
        self.assertEqual(row["work_units_kind"], "solution_cost_calls")
        self.assertIn(row["over_budget"], {"False", "True"})
        self.assertNotEqual(row["commit_sha"], "")
        self.assertNotEqual(row["instance_checksum"], "")
        self.assertNotEqual(row["config_checksum"], "")
        self.assertNotEqual(row["gap_to_exact_percent"], "")
        self.assertEqual(stats["final_holdout_rows"], 0)
        self.assertEqual(stats["exact_gap_rows"], 1)
        self.assertTrue(stats["hierarchical_bootstrap_intervals"])
        self.assertTrue(stats["performance_profiles"])
        self.assertEqual(stats["new_row_count"], 1)
        self.assertEqual(stats["skipped_existing_rows"], 0)

    def test_main_uses_variant_provenance_defaults_for_variant_family(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "variant_runs.csv"
            by_instance = Path(directory) / "variant_by_instance.csv"
            summary = Path(directory) / "variant_summary.csv"
            statistics = Path(directory) / "variant_statistics.json"
            plan = Path(directory) / "variant_plan.csv"

            exit_code = main(
                [
                    "--family",
                    "variants",
                    "--split",
                    "train",
                    "--instance",
                    "Mauritania10e_synth",
                    "--config-id",
                    "phase8_grasp_vnd_control",
                    "--budget",
                    "80",
                    "--runs",
                    "1",
                    "--raw-output",
                    str(raw),
                    "--instance-output",
                    str(by_instance),
                    "--summary-output",
                    str(summary),
                    "--statistics-output",
                    str(statistics),
                    "--plan-output",
                    str(plan),
                    "--bootstrap-samples",
                    "20",
                ]
            )

            raw_rows = _read_csv(raw)
            by_instance_rows = _read_csv(by_instance)
            summary_rows = _read_csv(summary)

        self.assertEqual(exit_code, 0)
        self.assertEqual(raw_rows[0]["family"], "variants")
        self.assertEqual(raw_rows[0]["evidence_label"], "new_variant_heuristic_result")
        self.assertEqual(raw_rows[0]["analysis_scope"], "phase8_variant_benchmark")
        self.assertEqual(by_instance_rows[0]["evidence_label"], "new_variant_heuristic_result")
        self.assertEqual(summary_rows[0]["analysis_scope"], "phase8_variant_benchmark")

    def test_main_appends_only_new_raw_rows_on_resume(self) -> None:
        with TemporaryDirectory() as directory:
            raw = Path(directory) / "runs.csv"
            by_instance = Path(directory) / "by_instance.csv"
            summary = Path(directory) / "summary.csv"
            statistics = Path(directory) / "statistics.json"
            plan = Path(directory) / "plan.csv"
            base_args = [
                "--family",
                "heuristics",
                "--split",
                "train",
                "--instance",
                "Mauritania10n",
                "--config-id",
                "phase8_grasp_vnd_control",
                "--budget",
                "80",
                "--raw-output",
                str(raw),
                "--instance-output",
                str(by_instance),
                "--summary-output",
                str(summary),
                "--statistics-output",
                str(statistics),
                "--plan-output",
                str(plan),
                "--bootstrap-samples",
                "20",
            ]

            self.assertEqual(main([*base_args, "--runs", "1"]), 0)
            first_raw_rows = _read_csv(raw)
            first_stats = _read_json(statistics)

            self.assertEqual(main([*base_args, "--runs", "1"]), 0)
            repeated_raw_rows = _read_csv(raw)
            repeated_stats = _read_json(statistics)
            repeated_plan_rows = _read_csv(plan)

            self.assertEqual(main([*base_args, "--runs", "2"]), 0)
            extended_raw_rows = _read_csv(raw)
            extended_stats = _read_json(statistics)

        self.assertEqual(len(first_raw_rows), 1)
        self.assertEqual(first_stats["new_row_count"], 1)
        self.assertEqual(first_stats["skipped_existing_rows"], 0)
        self.assertEqual(len(repeated_raw_rows), 1)
        self.assertEqual(repeated_stats["new_row_count"], 0)
        self.assertEqual(repeated_stats["skipped_existing_rows"], 1)
        self.assertEqual(repeated_plan_rows[0]["already_in_raw"], "True")
        self.assertEqual(len(extended_raw_rows), 2)
        self.assertEqual(extended_stats["new_row_count"], 1)
        self.assertEqual(extended_stats["skipped_existing_rows"], 1)
        self.assertEqual({row["run"] for row in extended_raw_rows}, {"0", "1"})


def _read_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


if __name__ == "__main__":
    unittest.main()
