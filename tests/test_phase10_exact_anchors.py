from __future__ import annotations

import csv
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from run_phase10_exact_anchors import (  # noqa: E402
    FIELDNAMES,
    _warm_start_solution_for_variant,
    execute_manifest_row,
    run_phase10_exact_anchors,
    select_manifest_rows,
    variant_for_manifest_row,
)
from validate_phase10_exact_anchors import validate_phase10_exact_anchors  # noqa: E402


class Phase10ExactAnchorTests(unittest.TestCase):
    def test_selects_tiny_exact_required_rows(self) -> None:
        with (ROOT / "data/generated/phase10_variations/phase10_variation_suite_manifest.csv").open(
            newline="",
            encoding="utf-8",
        ) as handle:
            rows = list(csv.DictReader(handle))

        selected = select_manifest_rows(rows, suites=("tiny_exact",))

        self.assertEqual(len(selected), 46)
        self.assertEqual({row["suite"] for row in selected}, {"tiny_exact"})
        self.assertEqual({row["exact_policy"] for row in selected}, {"required"})

    def test_selects_single_scenario_for_instance(self) -> None:
        with (ROOT / "data/generated/phase10_variations/phase10_variation_suite_manifest.csv").open(
            newline="",
            encoding="utf-8",
        ) as handle:
            rows = list(csv.DictReader(handle))

        selected = select_manifest_rows(
            rows,
            suites=("small_certified",),
            axes=("return_set_variation",),
            scenarios=("paper_odd",),
            instances=("Cazaquistao15e_synth",),
        )

        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["suite"], "small_certified")
        self.assertEqual(selected[0]["axis"], "return_set_variation")
        self.assertEqual(selected[0]["scenario"], "paper_odd")
        self.assertEqual(selected[0]["instance_path"], "data/synthetic/euclidean/Cazaquistao15e_synth.car")

    def test_reuse_manifest_rows_apply_expected_return_sets(self) -> None:
        with (ROOT / "data/generated/phase10_variations/phase10_variation_suite_manifest.csv").open(
            newline="",
            encoding="utf-8",
        ) as handle:
            rows = list(csv.DictReader(handle))
        all_row = next(row for row in rows if row["axis"] == "reuse_incentive" and row["scenario"] == "all_return_reuse_optimum")
        odd_row = next(row for row in rows if row["axis"] == "reuse_incentive" and row["scenario"] == "paper_odd_restricts_reuse")

        all_variant, _ = variant_for_manifest_row(all_row)
        odd_variant, _ = variant_for_manifest_row(odd_row)

        self.assertEqual(all_variant.returnable_cities, frozenset({1, 2, 3, 4}))
        self.assertEqual(odd_variant.returnable_cities, frozenset({1, 3}))

    def test_execute_one_witness_row_records_exact_cost(self) -> None:
        with (ROOT / "data/generated/phase10_variations/phase10_variation_suite_manifest.csv").open(
            newline="",
            encoding="utf-8",
        ) as handle:
            rows = list(csv.DictReader(handle))
        row = next(row for row in rows if row["axis"] == "reuse_incentive" and row["scenario"] == "all_return_reuse_optimum")

        result = execute_manifest_row(
            row,
            analysis_scope="test_phase10_exact_anchor",
            commit_sha="test",
            per_row_timeout_s=0,
        )

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["exact_cost"], "23")
        self.assertEqual(result["same_type_reused"], "true")
        self.assertEqual(result["final_holdout_unlocked"], "false")

    def test_warm_start_reuses_feasible_existing_anchor_solution(self) -> None:
        with (ROOT / "data/generated/phase10_variations/phase10_variation_suite_manifest.csv").open(
            newline="",
            encoding="utf-8",
        ) as handle:
            rows = list(csv.DictReader(handle))
        by_scenario = {
            row["scenario"]: row
            for row in rows
            if row["suite"] == "tiny_exact"
            and row["axis"] == "reuse_incentive"
        }
        restricted_row = execute_manifest_row(
            by_scenario["paper_odd_restricts_reuse"],
            analysis_scope="test_phase10_exact_anchor",
            commit_sha="test",
            max_states_override=100_000,
        )
        all_variant, _ = variant_for_manifest_row(by_scenario["all_return_reuse_optimum"])

        warm_start = _warm_start_solution_for_variant(
            all_variant,
            instance_path=by_scenario["all_return_reuse_optimum"]["instance_path"],
            rows=[restricted_row],
        )

        self.assertIsNotNone(warm_start)
        assert warm_start is not None
        self.assertEqual(tuple(warm_start.tour), tuple(json_loads_ints(restricted_row["solution_tour_json"])))
        self.assertEqual(tuple(warm_start.cars), tuple(json_loads_ints(restricted_row["solution_cars_json"])))

    def test_retry_error_rows_recomputes_only_failed_selected_rows(self) -> None:
        with (ROOT / "data/generated/phase10_variations/phase10_variation_suite_manifest.csv").open(
            newline="",
            encoding="utf-8",
        ) as handle:
            rows = list(csv.DictReader(handle))
        selected = select_manifest_rows(rows, suites=("tiny_exact",), axes=("reuse_incentive",))
        self.assertEqual(len(selected), 2)
        by_scenario = {row["scenario"]: row for row in selected}

        existing_ok = execute_manifest_row(
            by_scenario["all_return_reuse_optimum"],
            analysis_scope="test_phase10_exact_anchor",
            commit_sha="test",
            max_states_override=100_000,
        )
        existing_error = execute_manifest_row(
            by_scenario["paper_odd_restricts_reuse"],
            analysis_scope="test_phase10_exact_anchor",
            commit_sha="test",
            max_states_override=0,
        )
        self.assertEqual(existing_ok["status"], "ok")
        self.assertEqual(existing_error["status"], "error")

        with TemporaryDirectory() as directory:
            tmp = Path(directory)
            raw = tmp / "raw.csv"
            with raw.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
                writer.writeheader()
                writer.writerows([existing_ok, existing_error])

            result = run_phase10_exact_anchors(
                suites=("tiny_exact",),
                axes=("reuse_incentive",),
                raw_path=raw,
                summary_path=tmp / "summary.json",
                protocol_path=tmp / "protocol.json",
                report_path=tmp / "report.md",
                generated_on="2026-06-30",
                retry_error_rows=True,
                limit_rows=1,
                max_states_override=100_000,
            )

        rerun_by_scenario = {row["scenario"]: row for row in result.raw_rows}
        self.assertEqual(len(result.raw_rows), 2)
        self.assertEqual(result.summary["selected_manifest_rows"], 1)
        self.assertEqual(rerun_by_scenario["all_return_reuse_optimum"]["status"], "ok")
        self.assertEqual(rerun_by_scenario["paper_odd_restricts_reuse"]["status"], "ok")
        self.assertEqual(rerun_by_scenario["paper_odd_restricts_reuse"]["max_states"], "100000")

    def test_current_phase10_exact_anchor_artifacts_pass_if_present(self) -> None:
        raw = ROOT / "experiments/runs/phase10_exact_anchor_results.csv"
        if not raw.exists():
            self.skipTest("phase10 exact-anchor artifacts have not been generated yet")

        result = validate_phase10_exact_anchors()

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertFalse(result.summary["final_holdout_unlocked"])
        self.assertGreater(result.summary["ok_rows"], 0)

    def test_validator_rejects_duplicate_raw_row(self) -> None:
        raw = ROOT / "experiments/runs/phase10_exact_anchor_results.csv"
        if not raw.exists():
            self.skipTest("phase10 exact-anchor artifacts have not been generated yet")
        with TemporaryDirectory() as directory:
            tmp = Path(directory)
            raw_copy = tmp / "raw.csv"
            summary = tmp / "summary.json"
            protocol = tmp / "protocol.json"
            report = tmp / "report.md"
            shutil.copyfile(raw, raw_copy)
            shutil.copyfile(ROOT / "experiments/runs/phase10_exact_anchor_summary.json", summary)
            shutil.copyfile(ROOT / "experiments/protocols/phase10_exact_anchor_execution_v1.json", protocol)
            shutil.copyfile(ROOT / "docs/PHASE10_EXACT_ANCHORS.md", report)
            lines = raw_copy.read_text(encoding="utf-8").splitlines()
            raw_copy.write_text("\n".join(lines + [lines[-1]]) + "\n", encoding="utf-8")

            result = validate_phase10_exact_anchors(
                raw_path=raw_copy,
                summary_path=summary,
                protocol_path=protocol,
                report_path=report,
            )

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("duplicate" in issue for issue in result.issues))


def json_loads_ints(payload: str) -> tuple[int, ...]:
    import json

    return tuple(int(value) for value in json.loads(payload))


if __name__ == "__main__":
    unittest.main()
