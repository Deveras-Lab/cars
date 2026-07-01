from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_phase8_benchmark_protocols import (  # noqa: E402
    DEFAULT_CONFIG_MANIFEST,
    DEFAULT_PROTOCOL,
    DEFAULT_REPORT,
    DEFAULT_SPLIT_MANIFEST,
    validate_protocol,
)


class Phase8BenchmarkProtocolTests(unittest.TestCase):
    def test_current_phase8_protocol_skeleton_passes(self) -> None:
        result = validate_protocol()

        self.assertEqual(result.issue_count, 0, result.issues[:5])
        self.assertEqual(result.summary["completion_status"], "phase8_readiness_manifests_ready")
        self.assertEqual(result.summary["phase8_gate_status"], "readiness_manifests_ready_holdout_locked")
        self.assertEqual(result.summary["phase9_gate_status"], "blocked_until_phase8_benchmark_execution")
        self.assertTrue(result.summary["holdout_locked"])
        self.assertTrue(result.summary["nonholdout_runner"]["exists"])
        self.assertGreaterEqual(result.summary["split_manifest"]["exact_available_rows"], 26)
        self.assertGreaterEqual(result.summary["config_manifest"]["row_count"], 8)

    def test_rejects_missing_required_family(self) -> None:
        with TemporaryDirectory() as directory:
            protocol, report, split_manifest, config_manifest = _copy_defaults(Path(directory))
            data = _read_json(protocol)
            data["benchmark_families"] = [
                family for family in data["benchmark_families"] if family["family"] != "sota"
            ]
            _write_json(protocol, data)

            result = validate_protocol(protocol, report, split_manifest, config_manifest)

        self.assertNotEqual(result.issue_count, 0)
        self.assertTrue(any("sota" in issue for issue in result.issues))

    def test_rejects_unlocked_final_holdout(self) -> None:
        with TemporaryDirectory() as directory:
            protocol, report, split_manifest, config_manifest = _copy_defaults(Path(directory))
            data = _read_json(protocol)
            data["final_holdout"]["locked"] = False
            _write_json(protocol, data)

            result = validate_protocol(protocol, report, split_manifest, config_manifest)

        self.assertNotEqual(result.issue_count, 0)
        self.assertTrue(any("final_holdout.locked" in issue for issue in result.issues))

    def test_rejects_final_benchmark_under_30_runs(self) -> None:
        with TemporaryDirectory() as directory:
            protocol, report, split_manifest, config_manifest = _copy_defaults(Path(directory))
            data = _read_json(protocol)
            for family in data["benchmark_families"]:
                if family["family"] == "heuristics":
                    family["minimum_runs_per_instance"] = 29
            _write_json(protocol, data)

            result = validate_protocol(protocol, report, split_manifest, config_manifest)

        self.assertNotEqual(result.issue_count, 0)
        self.assertTrue(any("heuristics" in issue and "at least 30" in issue for issue in result.issues))

    def test_rejects_missing_semantic_profile_provenance(self) -> None:
        with TemporaryDirectory() as directory:
            protocol, report, split_manifest, config_manifest = _copy_defaults(Path(directory))
            data = _read_json(protocol)
            data["global_row_contract"]["required_columns"].remove("semantic_profile")
            _write_json(protocol, data)

            result = validate_protocol(protocol, report, split_manifest, config_manifest)

        self.assertNotEqual(result.issue_count, 0)
        self.assertTrue(any("semantic_profile" in issue for issue in result.issues))

    def test_rejects_tampered_instance_checksum(self) -> None:
        with TemporaryDirectory() as directory:
            protocol, report, split_manifest, config_manifest = _copy_defaults(Path(directory))
            data = _read_json(split_manifest)
            data["instances"][0]["instance_sha256"] = "0" * 64
            _write_json(split_manifest, data)

            result = validate_protocol(protocol, report, split_manifest, config_manifest)

        self.assertNotEqual(result.issue_count, 0)
        self.assertTrue(any("instance_sha256" in issue for issue in result.issues))

    def test_rejects_tampered_config_checksum(self) -> None:
        with TemporaryDirectory() as directory:
            protocol, report, split_manifest, config_manifest = _copy_defaults(Path(directory))
            data = _read_json(config_manifest)
            data["configurations"][0]["config_sha256"] = "0" * 64
            _write_json(config_manifest, data)

            result = validate_protocol(protocol, report, split_manifest, config_manifest)

        self.assertNotEqual(result.issue_count, 0)
        self.assertTrue(any("config_sha256" in issue for issue in result.issues))

def _copy_defaults(directory: Path) -> tuple[Path, Path, Path, Path]:
    protocol = directory / "protocol.json"
    report = directory / "report.md"
    split_manifest = directory / "split_manifest.json"
    config_manifest = directory / "config_manifest.json"
    shutil.copy(DEFAULT_PROTOCOL, protocol)
    shutil.copy(DEFAULT_REPORT, report)
    shutil.copy(DEFAULT_SPLIT_MANIFEST, split_manifest)
    shutil.copy(DEFAULT_CONFIG_MANIFEST, config_manifest)
    return protocol, report, split_manifest, config_manifest


def _read_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def _write_json(path: Path, data: dict) -> None:
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
        handle.write("\n")


if __name__ == "__main__":
    unittest.main()
