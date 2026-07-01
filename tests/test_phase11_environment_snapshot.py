from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase11_environment_snapshot import (  # noqa: E402
    build_environment_model,
    render_environment_report,
    render_lockfile,
)
from validate_phase11_environment_snapshot import validate_phase11_environment_snapshot  # noqa: E402


PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_environment_snapshot_v1.json"
REPORT = ROOT / "docs" / "PHASE11_ENVIRONMENT_SNAPSHOT.md"
LOCKFILE = ROOT / "requirements-phase11-lock.txt"


class Phase11EnvironmentSnapshotTests(unittest.TestCase):
    def test_model_records_lock_snapshot_and_holdout_lock(self) -> None:
        model = build_environment_model(generated_on="2026-06-29")
        lock_text = render_lockfile(model)

        self.assertEqual(model["phase11_environment_status"], "phase11_environment_snapshot_validated_holdout_locked")
        self.assertFalse(model["final_holdout_policy"]["execution_allowed"])
        self.assertFalse(model["final_holdout_policy"]["performance_inspection_allowed"])
        self.assertGreaterEqual(model["python_lockfile"]["package_count"], 1)
        self.assertIn("python -m pip freeze --all", lock_text)

    def test_rendered_report_contains_environment_evidence_and_anti_claims(self) -> None:
        model = build_environment_model(generated_on="2026-06-29")
        model["python_lockfile"]["sha256"] = "placeholder"
        report = render_environment_report(model)

        self.assertIn("## Interpreter, OS, and CPU Fingerprint", report)
        self.assertIn("## Python Lock Snapshot", report)
        self.assertIn("## Container Artifacts", report)
        self.assertIn("final holdout remains locked", report.lower())
        self.assertIn("phase11_environment_snapshot_validated_holdout_locked", report)

    def test_current_environment_snapshot_artifacts_pass_if_present(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Phase 11 environment snapshot has not been generated yet")

        result = validate_phase11_environment_snapshot()

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertEqual(result.summary["phase11_environment_status"], "phase11_environment_snapshot_validated_holdout_locked")
        self.assertFalse(result.summary["final_holdout_unlocked"])
        self.assertGreaterEqual(result.summary["lock_package_count"], 1)

    def test_validator_rejects_lockfile_tampering(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Phase 11 environment snapshot has not been generated yet")
        with TemporaryDirectory() as directory:
            protocol = Path(directory) / "protocol.json"
            report = Path(directory) / "report.md"
            lockfile = Path(directory) / "requirements-phase11-lock.txt"
            shutil.copyfile(PROTOCOL, protocol)
            shutil.copyfile(REPORT, report)
            shutil.copyfile(LOCKFILE, lockfile)
            data = json.loads(protocol.read_text(encoding="utf-8"))
            data["outputs_after_execution"]["protocol"] = str(protocol)
            data["outputs_after_execution"]["report"] = str(report)
            data["outputs_after_execution"]["lockfile"] = str(lockfile)
            data["phase11_environment_sha256_without_self"] = "invalidated"
            protocol.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            with lockfile.open("a", encoding="utf-8") as handle:
                handle.write("tampered-package==0\n")

            result = validate_phase11_environment_snapshot(protocol, report, lockfile)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("python_lockfile.sha256" in issue for issue in result.issues))


if __name__ == "__main__":
    unittest.main()
