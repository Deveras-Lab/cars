from __future__ import annotations

import csv
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from validate_phase7_completion import (  # noqa: E402
    DEFAULT_BY_INSTANCE,
    DEFAULT_PAIRWISE_BY_INSTANCE,
    DEFAULT_PAIRWISE_RUNS,
    DEFAULT_PAIRWISE_SUMMARY,
    DEFAULT_PROTOCOL,
    DEFAULT_RUNS,
    DEFAULT_SOURCE_AUDIT,
    DEFAULT_SOURCE_MAPPED_BY_INSTANCE,
    DEFAULT_SOURCE_MAPPED_PAIRWISE_BY_INSTANCE,
    DEFAULT_SOURCE_MAPPED_PAIRWISE_RUNS,
    DEFAULT_SOURCE_MAPPED_PAIRWISE_SUMMARY,
    DEFAULT_SOURCE_MAPPED_PROTOCOL,
    DEFAULT_SOURCE_MAPPED_RUNS,
    DEFAULT_SOURCE_MAPPED_SUMMARY,
    DEFAULT_SOURCE_REVIEW,
    DEFAULT_SUMMARY,
    validate_completion,
)


class Phase7CompletionTests(unittest.TestCase):
    def test_current_phase7_gate_passes_with_source_mapped_profile(self) -> None:
        result = validate_completion()

        self.assertEqual(result.issue_count, 0, result.issues[:5])
        self.assertEqual(result.summary["phase7_smoke_gate_status"], "passed")
        self.assertEqual(result.summary["phase7_completion_status"], "complete")
        self.assertEqual(result.summary["phase8_gate_status"], "unblocked")
        self.assertEqual(result.summary["source_audit"]["mandatory_2018_source_status"], "identified")
        self.assertGreaterEqual(result.summary["runs"]["row_count"], 15)
        self.assertGreaterEqual(
            result.summary["source_mapped_smoke"]["runs"]["source_mapped_rows"],
            3,
        )

    def test_rejects_missing_rvnd_policy(self) -> None:
        with TemporaryDirectory() as directory:
            paths = _copy_defaults(Path(directory))
            rows = _read_rows(paths["runs"])
            for row in rows:
                if row["config_label"] == "phase7_rvnd_vns_ils_2018":
                    row["local_search_order_policy"] = "fixed_vnd_order"
                    row["parameter_signature"] = row["parameter_signature"].replace(
                        "local_search_order_policy=rvnd_seeded_shuffle",
                        "local_search_order_policy=fixed_vnd_order",
                    )
            _write_rows(paths["runs"], rows)

            result = validate_completion(**paths)

        self.assertNotEqual(result.issue_count, 0)
        self.assertTrue(any("RVND profile" in issue for issue in result.issues))

    def test_rejects_missing_alns_segment_rebuild_operator(self) -> None:
        with TemporaryDirectory() as directory:
            paths = _copy_defaults(Path(directory))
            rows = _read_rows(paths["runs"])
            for row in rows:
                if row["config_label"] == "phase7_alns_lns_segment_dp":
                    row["perturbation_operator_counts"] = ""
                    row["fixed_route_dp_calls"] = "0"
            _write_rows(paths["runs"], rows)

            result = validate_completion(**paths)

        self.assertNotEqual(result.issue_count, 0)
        self.assertTrue(any("segment_rebuild+fixed_route_dp" in issue for issue in result.issues))

    def test_rejects_stale_unidentified_source_status(self) -> None:
        with TemporaryDirectory() as directory:
            paths = _copy_defaults(Path(directory))
            protocol_text = paths["protocol"].read_text(encoding="utf-8")
            protocol_text = protocol_text.replace(
                "identified_primary_source_and_public_code_extraction_pending",
                "pending_primary_source_and_public_code_identification",
            )
            paths["protocol"].write_text(protocol_text, encoding="utf-8")

            result = validate_completion(**paths)

        self.assertNotEqual(result.issue_count, 0)
        self.assertTrue(any("identified/extraction-pending" in issue for issue in result.issues))

    def test_rejects_missing_source_mapped_2018_operators(self) -> None:
        with TemporaryDirectory() as directory:
            paths = _copy_defaults(Path(directory))
            rows = _read_rows(paths["source_mapped_runs"])
            for row in rows:
                if row["config_label"] == "phase7_rvnd_vns_ils_2018_source_mapped":
                    row["perturbation_operator_counts"] = "cars2018_city_order_swap:30"
            _write_rows(paths["source_mapped_runs"], rows)

            result = validate_completion(**paths)

        self.assertNotEqual(result.issue_count, 0)
        self.assertTrue(any("cars2018_car_count_shift" in issue for issue in result.issues))


def _copy_defaults(directory: Path) -> dict[str, Path]:
    paths = {
        "protocol": directory / "protocol.json",
        "source_review": directory / "source_review.md",
        "source_audit": directory / "source_audit.md",
        "runs": directory / "runs.csv",
        "by_instance": directory / "by_instance.csv",
        "summary": directory / "summary.csv",
        "pairwise_runs": directory / "pairwise_runs.csv",
        "pairwise_by_instance": directory / "pairwise_by_instance.csv",
        "pairwise_summary": directory / "pairwise_summary.csv",
        "source_mapped_protocol": directory / "source_mapped_protocol.json",
        "source_mapped_runs": directory / "source_mapped_runs.csv",
        "source_mapped_by_instance": directory / "source_mapped_by_instance.csv",
        "source_mapped_summary": directory / "source_mapped_summary.csv",
        "source_mapped_pairwise_runs": directory / "source_mapped_pairwise_runs.csv",
        "source_mapped_pairwise_by_instance": directory / "source_mapped_pairwise_by_instance.csv",
        "source_mapped_pairwise_summary": directory / "source_mapped_pairwise_summary.csv",
    }
    shutil.copy(DEFAULT_PROTOCOL, paths["protocol"])
    shutil.copy(DEFAULT_SOURCE_REVIEW, paths["source_review"])
    shutil.copy(DEFAULT_SOURCE_AUDIT, paths["source_audit"])
    shutil.copy(DEFAULT_RUNS, paths["runs"])
    shutil.copy(DEFAULT_BY_INSTANCE, paths["by_instance"])
    shutil.copy(DEFAULT_SUMMARY, paths["summary"])
    shutil.copy(DEFAULT_PAIRWISE_RUNS, paths["pairwise_runs"])
    shutil.copy(DEFAULT_PAIRWISE_BY_INSTANCE, paths["pairwise_by_instance"])
    shutil.copy(DEFAULT_PAIRWISE_SUMMARY, paths["pairwise_summary"])
    shutil.copy(DEFAULT_SOURCE_MAPPED_PROTOCOL, paths["source_mapped_protocol"])
    shutil.copy(DEFAULT_SOURCE_MAPPED_RUNS, paths["source_mapped_runs"])
    shutil.copy(DEFAULT_SOURCE_MAPPED_BY_INSTANCE, paths["source_mapped_by_instance"])
    shutil.copy(DEFAULT_SOURCE_MAPPED_SUMMARY, paths["source_mapped_summary"])
    shutil.copy(DEFAULT_SOURCE_MAPPED_PAIRWISE_RUNS, paths["source_mapped_pairwise_runs"])
    shutil.copy(DEFAULT_SOURCE_MAPPED_PAIRWISE_BY_INSTANCE, paths["source_mapped_pairwise_by_instance"])
    shutil.copy(DEFAULT_SOURCE_MAPPED_PAIRWISE_SUMMARY, paths["source_mapped_pairwise_summary"])
    return paths


def _read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_rows(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    unittest.main()
