from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase11_container_certification import CERTIFICATION_STATUS, render_report  # noqa: E402
from validate_phase11_container_certification import validate_phase11_container_certification  # noqa: E402


CERTIFICATION = ROOT / "experiments" / "runs" / "phase11_container_build_certification.json"
REPORT = ROOT / "docs" / "PHASE11_CONTAINER_BUILD_CERTIFICATION.md"


class Phase11ContainerCertificationTests(unittest.TestCase):
    def test_current_container_certification_artifacts_pass_if_present(self) -> None:
        if not CERTIFICATION.exists():
            self.skipTest("Phase 11 container certification has not been generated yet")

        result = validate_phase11_container_certification()

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertEqual(result.summary["phase11_container_certification_status"], CERTIFICATION_STATUS)
        self.assertFalse(result.summary["final_holdout_unlocked"])

    def test_rendered_report_records_holdout_lock(self) -> None:
        if not CERTIFICATION.exists():
            self.skipTest("Phase 11 container certification has not been generated yet")
        certification = json.loads(CERTIFICATION.read_text(encoding="utf-8"))

        report = render_report(certification)

        self.assertIn("Phase 11 Container Build Certification", report)
        self.assertIn(CERTIFICATION_STATUS, report)
        self.assertIn("Final-holdout execution allowed: `false`", report)

    def test_validator_rejects_holdout_overclaim(self) -> None:
        if not CERTIFICATION.exists():
            self.skipTest("Phase 11 container certification has not been generated yet")
        with TemporaryDirectory() as directory:
            certification_path = Path(directory) / "certification.json"
            report_path = Path(directory) / "report.md"
            shutil.copyfile(CERTIFICATION, certification_path)
            shutil.copyfile(REPORT, report_path)
            data = json.loads(certification_path.read_text(encoding="utf-8"))
            data["final_holdout_policy"]["execution_allowed"] = True
            data["phase11_container_certification_sha256_without_self"] = "invalidated"
            certification_path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_phase11_container_certification(certification_path, report_path)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("execution_allowed" in issue for issue in result.issues))


if __name__ == "__main__":
    unittest.main()
