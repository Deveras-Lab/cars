from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase11_final_report import (  # noqa: E402
    FALLBACK_PROJECT_SPEC,
    LOCAL_PDF_MAIN_REVISED,
    LOCAL_PDF_TEMA11,
    PREFERRED_PROJECT_SPEC,
    RESEARCH_QUESTION_IDS,
    REQUESTED_PDF_MAIN_REVISED,
    REQUESTED_PDF_TEMA11,
    build_final_report_model,
    render_final_report,
)
from validate_phase11_final_report import validate_phase11_final_report  # noqa: E402


PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_final_technical_report_v1.json"
REPORT = ROOT / "docs" / "PHASE11_FINAL_TECHNICAL_REPORT.md"


class Phase11FinalReportTests(unittest.TestCase):
    def test_current_final_report_artifacts_pass_if_present(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Phase 11 final technical report has not been generated yet")

        result = validate_phase11_final_report()

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertEqual(result.summary["phase11_final_report_status"], "final_reviewed_holdout_locked")
        self.assertFalse(result.summary["final_holdout_unlocked"])
        self.assertEqual(result.summary["section_count"], 11)
        self.assertEqual(result.summary["research_question_count"], 8)

    def test_model_records_report_claim_boundaries(self) -> None:
        model = build_final_report_model(generated_on="2026-06-30")

        self.assertEqual(model["final_report_status"], "final_reviewed_holdout_locked")
        self.assertFalse(model["final_holdout_policy"]["execution_allowed"])
        self.assertFalse(model["final_holdout_policy"]["performance_inspection_allowed"])
        self.assertEqual(model["evidence_summary"]["phase10"]["raw_rows"], 134)
        self.assertEqual(model["evidence_summary"]["phase10"]["ok_rows"], 134)
        self.assertEqual(model["evidence_summary"]["phase10"]["error_rows"], 0)
        self.assertEqual([item["rq_id"] for item in model["research_question_answers"]], RESEARCH_QUESTION_IDS)
        self.assertIn("source_availability_audit", model)
        self.assertIn("source_provenance_inputs", {claim["claim_id"] for claim in model["claim_inventory"]})
        self.assertIn("project_spec_fallback", model["artifact_checksums"])

    def test_model_carries_package_source_availability_residual(self) -> None:
        model = build_final_report_model(generated_on="2026-06-30")
        source_audit = model["source_availability_audit"]

        self.assertEqual(source_audit["preferred_project_spec"]["requested_path"], PREFERRED_PROJECT_SPEC)
        self.assertEqual(source_audit["preferred_project_spec"]["status"], "missing_allowed_by_fallback")
        self.assertFalse(source_audit["preferred_project_spec"]["exists"])
        self.assertEqual(source_audit["preferred_project_spec"]["fallback_path"], FALLBACK_PROJECT_SPEC)
        self.assertTrue(source_audit["preferred_project_spec"]["fallback_exists"])
        self._assert_pdf_source_gap(
            source_audit["requested_pdf_tema11_3"],
            requested=REQUESTED_PDF_TEMA11,
            local_substitute=LOCAL_PDF_TEMA11,
        )
        self._assert_pdf_source_gap(
            source_audit["requested_pdf_main_revised_1"],
            requested=REQUESTED_PDF_MAIN_REVISED,
            local_substitute=LOCAL_PDF_MAIN_REVISED,
        )

    def test_rendered_report_contains_required_sections_and_anti_claims(self) -> None:
        model = build_final_report_model(generated_on="2026-06-30")
        report = render_final_report(model)

        self.assertIn("## Executive Summary", report)
        self.assertIn("## Reproducibility Checklist", report)
        self.assertIn("Historical euclidean reproduction is not claimed", report)
        self.assertIn("### Source Availability and Provenance", report)
        self.assertIn(REQUESTED_PDF_TEMA11, report)
        self.assertIn(REQUESTED_PDF_MAIN_REVISED, report)
        self.assertIn("SD-13", report)
        self.assertIn("### RQ0-RQ7 Answer Map", report)
        self.assertIn("`RQ0`", report)
        self.assertIn("`RQ7`", report)
        self.assertIn("not a uniform stochastic dominator", report)
        self.assertIn("Final report status: `final_reviewed_holdout_locked`", report)

    def test_validator_rejects_holdout_unlock(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Phase 11 final technical report has not been generated yet")
        with TemporaryDirectory() as directory:
            protocol = Path(directory) / "protocol.json"
            report = Path(directory) / "report.md"
            shutil.copyfile(PROTOCOL, protocol)
            shutil.copyfile(REPORT, report)
            data = json.loads(protocol.read_text(encoding="utf-8"))
            data["final_holdout_policy"]["performance_inspection_allowed"] = True
            protocol.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_phase11_final_report(protocol, report)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("performance_inspection_allowed" in issue for issue in result.issues))

    def test_validator_rejects_missing_source_availability_audit(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Phase 11 final technical report has not been generated yet")
        with TemporaryDirectory() as directory:
            protocol = Path(directory) / "protocol.json"
            report = Path(directory) / "report.md"
            shutil.copyfile(PROTOCOL, protocol)
            shutil.copyfile(REPORT, report)
            data = json.loads(protocol.read_text(encoding="utf-8"))
            data.pop("source_availability_audit", None)
            data["phase11_final_report_sha256_without_self"] = "invalidated"
            protocol.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_phase11_final_report(protocol, report)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("source_availability_audit" in issue for issue in result.issues))

    def _assert_pdf_source_gap(
        self,
        record: dict[str, object],
        *,
        requested: str,
        local_substitute: str,
    ) -> None:
        self.assertEqual(record["requested_path"], requested)
        self.assertEqual(record["status"], "exact_filename_missing_local_substitute_present")
        self.assertEqual(record["exact_name_matches"], [])
        self.assertEqual(record["local_substitute_path"], local_substitute)
        self.assertTrue(record["local_substitute_exists"])
        self.assertTrue(record["provenance_risk"])
        self.assertTrue(record["blocks_full_goal_completion"])
        self.assertEqual(record["semantic_decision"], "SD-13")


if __name__ == "__main__":
    unittest.main()
