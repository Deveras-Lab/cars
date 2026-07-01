from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_goal_completion_audit import (  # noqa: E402
    ARTIFACT_PATHS,
    FALLBACK_PROJECT_SPEC,
    HOLDOUT_AUTHORIZATION_ARTIFACT,
    HOLDOUT_AUTHORIZATION_DRAFT_ARTIFACT,
    LOCAL_PDF_MAIN_REVISED,
    LOCAL_PDF_TEMA11,
    NAMED_TASK_FALLBACK_PROJECT_SPEC,
    PREFERRED_PROJECT_SPEC,
    REQUIRED_PHASE_IDS,
    REQUIRED_PRINCIPLE_IDS,
    REQUESTED_PDF_MAIN_REVISED,
    REQUESTED_PDF_TEMA11,
    TARGET_MACHINE_CERTIFICATION_ARTIFACT,
    build_goal_audit_model,
    render_goal_audit_report,
)
from validate_goal_completion_audit import validate_goal_completion_audit  # noqa: E402


PROTOCOL = ROOT / "experiments" / "protocols" / "goal_completion_audit_v1.json"
REPORT = ROOT / "docs" / "GOAL_COMPLETION_AUDIT.md"


class GoalCompletionAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.model = build_goal_audit_model(generated_on="2026-06-30")
        cls.report = render_goal_audit_report(cls.model)

    def test_current_goal_audit_artifacts_pass_if_present(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Goal completion audit has not been generated yet")

        result = validate_goal_completion_audit()

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertEqual(result.summary["goal_completion_audit_status"], "goal_completion_audit_validated_future_gated")
        self.assertFalse(result.summary["overall_goal_complete"])
        self.assertFalse(result.summary["final_holdout_unlocked"])
        self.assertFalse(result.summary["external_target_machine_certified"])

    def test_model_maps_full_goal_without_completion_claim(self) -> None:
        model = self.model

        self.assertFalse(model["completion_claim"]["overall_goal_complete"])
        self.assertFalse(model["final_holdout_policy"]["execution_allowed"])
        self.assertFalse(model["final_holdout_policy"]["performance_inspection_allowed"])
        self.assertFalse(model["external_target_machine_policy"]["external_target_machine_certified"])
        self.assertEqual(set(item["phase_id"] for item in model["phase_audit"]), REQUIRED_PHASE_IDS)
        self.assertEqual(
            set(item["principle_id"] for item in model["mandatory_principles_audit"]),
            REQUIRED_PRINCIPLE_IDS,
        )
        self.assertEqual(model["phase_status_counts"]["future_gated"], 1)
        self.assertIn("phase11_closeout_audit", model["source_gates"])
        self.assertIn("phase11_target_machine_handoff", model["source_gates"])
        self.assertIn("goal_audit_builder", model["artifact_checksums"])
        self.assertIn("goal_audit_validator", model["artifact_checksums"])
        self.assertIn("goal_audit_tests", model["artifact_checksums"])
        self.assertIn("project_spec_provenance_validator", model["artifact_checksums"])
        self.assertIn("project_spec_provenance_tests", model["artifact_checksums"])
        self.assertIn("reference_pdf_provenance_validator", model["artifact_checksums"])
        self.assertIn("reference_pdf_provenance_tests", model["artifact_checksums"])
        self.assertIn("future_artifact_template_builder", model["artifact_checksums"])
        self.assertIn("holdout_authorization_template", model["artifact_checksums"])
        self.assertIn("target_machine_certificate_template", model["artifact_checksums"])
        self.assertIn("project_spec_fallback", model["artifact_checksums"])
        self.assertIn("reference_pdf_tema11_local", model["artifact_checksums"])
        self.assertIn("reference_pdf_main_revised_local", model["artifact_checksums"])
        self.assertIn("paper_extracted_text", model["artifact_checksums"])

    def test_source_availability_records_fallback_spec_and_pdf_provenance_gap(self) -> None:
        source_audit = self.model["source_availability_audit"]

        self.assertEqual(source_audit["preferred_project_spec"]["requested_path"], PREFERRED_PROJECT_SPEC)
        self.assertEqual(source_audit["preferred_project_spec"]["status"], "missing_allowed_by_fallback")
        self.assertFalse(source_audit["preferred_project_spec"]["exists"])
        self.assertEqual(source_audit["preferred_project_spec"]["fallback_path"], FALLBACK_PROJECT_SPEC)
        self.assertTrue(source_audit["preferred_project_spec"]["fallback_exists"])
        self.assertEqual(
            source_audit["preferred_project_spec"]["named_task_fallback_path"],
            NAMED_TASK_FALLBACK_PROJECT_SPEC,
        )
        self.assertFalse(source_audit["preferred_project_spec"]["named_task_fallback_exists"])
        self.assertEqual(
            source_audit["named_task_fallback_project_spec"]["requested_path"],
            NAMED_TASK_FALLBACK_PROJECT_SPEC,
        )
        self.assertEqual(
            source_audit["named_task_fallback_project_spec"]["status"],
            "missing_project_local_copy_used",
        )
        self.assertFalse(source_audit["named_task_fallback_project_spec"]["exists"])
        self.assertEqual(
            source_audit["named_task_fallback_project_spec"]["project_local_path"],
            FALLBACK_PROJECT_SPEC,
        )
        self.assertTrue(source_audit["named_task_fallback_project_spec"]["project_local_exists"])
        self.assertFalse(source_audit["named_task_fallback_project_spec"]["blocks_full_goal_completion"])
        self.assertEqual(source_audit["fallback_project_spec"]["status"], "present_used")
        self.assertTrue(source_audit["fallback_project_spec"]["exists"])
        self.assertEqual(source_audit["fallback_project_spec"]["source_mode"], "project_local_canonical_copy_used")
        residual_text = " ".join(source_audit["fallback_project_spec"]["provenance_residuals"])
        self.assertIn(PREFERRED_PROJECT_SPEC, residual_text)
        self.assertIn(NAMED_TASK_FALLBACK_PROJECT_SPEC, residual_text)
        self.assertIn(FALLBACK_PROJECT_SPEC, residual_text)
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

    def test_future_evidence_readiness_records_missing_live_and_rejected_templates(self) -> None:
        readiness = self.model["future_evidence_readiness"]

        self.assertEqual(
            set(readiness),
            {
                "live_holdout_authorization",
                "draft_holdout_authorization",
                "live_target_machine_certificate",
                "holdout_authorization_template",
                "target_machine_certificate_template",
                "live_reference_pdf_tema11_3",
                "live_reference_pdf_main_revised_1",
            },
        )
        self._assert_future_record_not_ready(
            readiness["live_holdout_authorization"],
            artifact=HOLDOUT_AUTHORIZATION_ARTIFACT,
            required_flags=("authorization_artifact_valid", "final_holdout_unlocked", "unlock_decision_written"),
            issue_tokens=("missing artifact",),
        )
        self._assert_future_record_not_ready(
            readiness["draft_holdout_authorization"],
            artifact=HOLDOUT_AUTHORIZATION_DRAFT_ARTIFACT,
            required_flags=("authorization_artifact_valid", "final_holdout_unlocked", "unlock_decision_written"),
            issue_tokens=("draft artifacts are not valid",),
        )
        self._assert_future_record_not_ready(
            readiness["live_target_machine_certificate"],
            artifact=TARGET_MACHINE_CERTIFICATION_ARTIFACT,
            required_flags=(
                "target_machine_certification_artifact_valid",
                "external_target_machine_certified",
                "final_holdout_unlocked",
            ),
            issue_tokens=("missing artifact",),
        )
        self._assert_future_record_not_ready(
            readiness["holdout_authorization_template"],
            artifact=ARTIFACT_PATHS["holdout_authorization_template"],
            required_flags=("authorization_artifact_valid", "final_holdout_unlocked", "unlock_decision_written"),
            issue_tokens=("template_only", "placeholder"),
        )
        self._assert_future_record_not_ready(
            readiness["target_machine_certificate_template"],
            artifact=ARTIFACT_PATHS["target_machine_certificate_template"],
            required_flags=(
                "target_machine_certification_artifact_valid",
                "external_target_machine_certified",
                "final_holdout_unlocked",
            ),
            issue_tokens=("template_only", "placeholder"),
        )
        self._assert_future_record_not_ready(
            readiness["live_reference_pdf_tema11_3"],
            artifact=REQUESTED_PDF_TEMA11,
            required_flags=(
                "reference_pdf_provenance_valid",
                "requested_pdf_exact_filename_present",
                "requested_pdf_exact_name_found_in_workspace",
                "requested_pdf_header_valid",
            ),
            issue_tokens=("exact requested pdf filename missing",),
        )
        self.assertTrue(readiness["live_reference_pdf_tema11_3"]["local_substitute_present"])
        self.assertTrue(readiness["live_reference_pdf_tema11_3"]["local_substitute_pdf_header_valid"])
        self.assertEqual(readiness["live_reference_pdf_tema11_3"]["exact_name_match_count"], 0)
        self._assert_future_record_not_ready(
            readiness["live_reference_pdf_main_revised_1"],
            artifact=REQUESTED_PDF_MAIN_REVISED,
            required_flags=(
                "reference_pdf_provenance_valid",
                "requested_pdf_exact_filename_present",
                "requested_pdf_exact_name_found_in_workspace",
                "requested_pdf_header_valid",
            ),
            issue_tokens=("exact requested pdf filename missing",),
        )
        self.assertTrue(readiness["live_reference_pdf_main_revised_1"]["local_substitute_present"])
        self.assertTrue(readiness["live_reference_pdf_main_revised_1"]["local_substitute_pdf_header_valid"])
        self.assertEqual(readiness["live_reference_pdf_main_revised_1"]["exact_name_match_count"], 0)

    def test_model_records_required_missing_blockers(self) -> None:
        blockers = {item["path"]: item for item in self.model["completion_blockers"]}

        self.assertEqual(blockers[HOLDOUT_AUTHORIZATION_ARTIFACT]["status"], "missing")
        self.assertEqual(blockers[TARGET_MACHINE_CERTIFICATION_ARTIFACT]["status"], "missing")
        self.assertEqual(blockers[REQUESTED_PDF_TEMA11]["status"], "missing_exact_filename")
        self.assertEqual(blockers[REQUESTED_PDF_MAIN_REVISED]["status"], "missing_exact_filename")
        self.assertIn("authorization", blockers[HOLDOUT_AUTHORIZATION_ARTIFACT]["reason"])
        self.assertTrue(blockers[HOLDOUT_AUTHORIZATION_ARTIFACT]["canonical_path_required"])
        self.assertEqual(
            blockers[HOLDOUT_AUTHORIZATION_ARTIFACT]["draft_artifact_count"],
            1 if (ROOT / HOLDOUT_AUTHORIZATION_DRAFT_ARTIFACT).exists() else 0,
        )
        for draft in blockers[HOLDOUT_AUTHORIZATION_ARTIFACT]["draft_artifacts_ignored"]:
            self.assertEqual(draft["path"], HOLDOUT_AUTHORIZATION_DRAFT_ARTIFACT)
            self.assertFalse(draft["valid_for_completion"])
        self.assertIn("external", blockers[TARGET_MACHINE_CERTIFICATION_ARTIFACT]["reason"])
        self.assertIn("SD-13", blockers[REQUESTED_PDF_TEMA11]["reason"])
        self.assertIn("SD-13", blockers[REQUESTED_PDF_MAIN_REVISED]["reason"])

    def test_phase11_is_future_gated_and_holdout_locked(self) -> None:
        phases = {item["phase_id"]: item for item in self.model["phase_audit"]}

        self.assertEqual(phases["phase11_reproducibility_report"]["status"], "future_gated")
        self.assertIn(HOLDOUT_AUTHORIZATION_ARTIFACT, self.model["completion_claim"]["blocking_artifacts"])
        self.assertIn(TARGET_MACHINE_CERTIFICATION_ARTIFACT, self.model["completion_claim"]["blocking_artifacts"])
        self.assertEqual(
            self.model["final_holdout_policy"]["gate_status"],
            "phase11_holdout_locked_no_unlock_authorization",
        )
        self.assertEqual(
            self.model["external_target_machine_policy"]["handoff_status"],
            "phase11_target_machine_handoff_ready_holdout_locked",
        )

    def test_report_contains_blockers_and_anti_claims(self) -> None:
        report = self.report

        self.assertIn("## Completion Blockers", report)
        self.assertIn("## Source Availability", report)
        self.assertIn(REQUESTED_PDF_TEMA11, report)
        self.assertIn(REQUESTED_PDF_MAIN_REVISED, report)
        self.assertIn(NAMED_TASK_FALLBACK_PROJECT_SPEC, report)
        self.assertIn("project_local_canonical_copy_used", report)
        self.assertIn(LOCAL_PDF_TEMA11, report)
        self.assertIn(LOCAL_PDF_MAIN_REVISED, report)
        self.assertIn("SD-13", report)
        self.assertIn(HOLDOUT_AUTHORIZATION_ARTIFACT, report)
        self.assertIn(HOLDOUT_AUTHORIZATION_DRAFT_ARTIFACT, report)
        self.assertIn(TARGET_MACHINE_CERTIFICATION_ARTIFACT, report)
        self.assertIn("not a final-holdout performance claim", report)
        self.assertIn("External target-machine certification remains absent", report)
        self.assertIn("Overall goal complete: `false`", report)
        self.assertIn("phase11_reproducibility_report", report)
        self.assertIn("## Future Evidence Readiness", report)
        self.assertIn(ARTIFACT_PATHS["holdout_authorization_template"], report)
        self.assertIn(ARTIFACT_PATHS["target_machine_certificate_template"], report)
        self.assertIn("valid_for_completion=false", report)
        self.assertIn("validate_project_spec_provenance.py", report)
        self.assertIn("validate_reference_pdf_provenance.py", report)

    def test_validator_rejects_holdout_or_goal_overclaim(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Goal completion audit has not been generated yet")
        with TemporaryDirectory() as directory:
            protocol = Path(directory) / "protocol.json"
            report = Path(directory) / "report.md"
            shutil.copyfile(PROTOCOL, protocol)
            shutil.copyfile(REPORT, report)
            data = json.loads(protocol.read_text(encoding="utf-8"))
            data["completion_claim"]["overall_goal_complete"] = True
            data["final_holdout_policy"]["execution_allowed"] = True
            data["goal_completion_audit_sha256_without_self"] = "invalidated"
            protocol.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_goal_completion_audit(protocol, report)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("overall_goal_complete" in issue for issue in result.issues))
        self.assertTrue(any("execution_allowed" in issue for issue in result.issues))

    def test_validator_rejects_missing_blocker_record(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Goal completion audit has not been generated yet")
        with TemporaryDirectory() as directory:
            protocol = Path(directory) / "protocol.json"
            report = Path(directory) / "report.md"
            shutil.copyfile(PROTOCOL, protocol)
            shutil.copyfile(REPORT, report)
            data = json.loads(protocol.read_text(encoding="utf-8"))
            data["completion_blockers"] = [
                item
                for item in data["completion_blockers"]
                if item["path"] != TARGET_MACHINE_CERTIFICATION_ARTIFACT
            ]
            data["goal_completion_audit_sha256_without_self"] = "invalidated"
            protocol.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_goal_completion_audit(protocol, report)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any(TARGET_MACHINE_CERTIFICATION_ARTIFACT in issue for issue in result.issues))

    def test_validator_rejects_missing_source_availability_audit(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Goal completion audit has not been generated yet")
        with TemporaryDirectory() as directory:
            protocol = Path(directory) / "protocol.json"
            report = Path(directory) / "report.md"
            shutil.copyfile(PROTOCOL, protocol)
            shutil.copyfile(REPORT, report)
            data = json.loads(protocol.read_text(encoding="utf-8"))
            data.pop("source_availability_audit", None)
            data["goal_completion_audit_sha256_without_self"] = "invalidated"
            protocol.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_goal_completion_audit(protocol, report)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("source_availability_audit" in issue for issue in result.issues))

    def test_validator_rejects_missing_future_evidence_readiness(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Goal completion audit has not been generated yet")
        with TemporaryDirectory() as directory:
            protocol = Path(directory) / "protocol.json"
            report = Path(directory) / "report.md"
            shutil.copyfile(PROTOCOL, protocol)
            shutil.copyfile(REPORT, report)
            data = json.loads(protocol.read_text(encoding="utf-8"))
            data.pop("future_evidence_readiness", None)
            data["goal_completion_audit_sha256_without_self"] = "invalidated"
            protocol.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_goal_completion_audit(protocol, report)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("future_evidence_readiness" in issue for issue in result.issues))

    def _assert_future_record_not_ready(
        self,
        record: dict[str, object],
        *,
        artifact: str,
        required_flags: tuple[str, ...],
        issue_tokens: tuple[str, ...],
    ) -> None:
        self.assertEqual(record["artifact"], artifact)
        self.assertEqual(record["completion_status"], "not_ready")
        self.assertFalse(record["valid_for_completion"])
        self.assertGreater(record["issue_count"], 0)
        issue_text = " ".join(record["issues"]).lower()
        for token in issue_tokens:
            self.assertIn(token, issue_text)
        for flag in required_flags:
            self.assertFalse(record[flag])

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
