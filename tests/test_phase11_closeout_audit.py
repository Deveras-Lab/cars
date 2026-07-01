from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase11_closeout_audit import (  # noqa: E402
    FALLBACK_PROJECT_SPEC,
    LOCAL_PDF_MAIN_REVISED,
    LOCAL_PDF_TEMA11,
    NAMED_TASK_FALLBACK_PROJECT_SPEC,
    PREFERRED_PROJECT_SPEC,
    REQUESTED_PDF_MAIN_REVISED,
    REQUESTED_PDF_TEMA11,
    build_closeout_model,
    render_closeout_report,
)
from validate_phase11_closeout_audit import validate_phase11_closeout_audit  # noqa: E402


PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_closeout_audit_v1.json"
REPORT = ROOT / "docs" / "PHASE11_CLOSEOUT_AUDIT.md"


class Phase11CloseoutAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.model = build_closeout_model(generated_on="2026-06-29")
        cls.report = render_closeout_report(cls.model)

    def test_current_closeout_artifacts_pass_if_present(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Phase 11 closeout audit has not been generated yet")

        result = validate_phase11_closeout_audit()

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertEqual(result.summary["phase11_closeout_status"], "phase11_closeout_validated_holdout_locked")
        self.assertFalse(result.summary["final_holdout_unlocked"])
        self.assertFalse(result.summary["overall_goal_complete"])

    def test_model_records_audit_scope_without_goal_completion_claim(self) -> None:
        model = self.model

        self.assertEqual(model["phase11_closeout_status"], "phase11_closeout_validated_holdout_locked")
        self.assertFalse(model["completion_claim"]["overall_goal_complete"])
        self.assertFalse(model["final_holdout_policy"]["execution_allowed"])
        self.assertFalse(model["final_holdout_policy"]["performance_inspection_allowed"])
        self.assertGreaterEqual(len(model["source_gates"]), 11)
        self.assertIn("phase11_holdout_unlock_gate", model["source_gates"])
        self.assertIn("phase11_target_machine_handoff", model["source_gates"])
        self.assertGreaterEqual(model["objective_status_counts"].get("verified_residual", 0), 1)
        self.assertEqual(model["phase11_artifacts"]["reproduction_runner"], "scripts/reproduce_phase11_outputs.py")
        self.assertEqual(
            model["phase11_artifacts"]["holdout_gate_status"],
            "phase11_holdout_locked_no_unlock_authorization",
        )
        self.assertEqual(
            model["phase11_artifacts"]["target_handoff_status"],
            "phase11_target_machine_handoff_ready_holdout_locked",
        )
        self.assertEqual(
            model["phase11_artifacts"]["environment_status"],
            "phase11_environment_snapshot_validated_holdout_locked",
        )
        self.assertEqual(
            model["phase11_artifacts"]["container_certification_status"],
            "phase11_container_build_certified_holdout_locked",
        )
        self.assertIn("phase11_holdout_authorization_artifact_validator", model["artifact_checksums"])
        self.assertIn("phase11_target_machine_certification_artifact_validator", model["artifact_checksums"])
        self.assertIn("project_spec_fallback", model["artifact_checksums"])
        self.assertIn("project_spec_provenance_validator", model["artifact_checksums"])
        self.assertIn("reference_pdf_tema11_local", model["artifact_checksums"])
        self.assertIn("reference_pdf_main_revised_local", model["artifact_checksums"])
        self.assertIn("paper_extracted_text", model["artifact_checksums"])

    def test_model_records_source_availability_residual(self) -> None:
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
        self.assertEqual(source_audit["fallback_project_spec"]["status"], "present_used")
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

    def test_model_verifies_rq_map_and_reproduction_runner(self) -> None:
        items = {item["requirement_id"]: item for item in self.model["objective_requirement_audit"]}

        self.assertEqual(items["phase11_rq0_rq7_reporting"]["status"], "verified")
        self.assertEqual(items["phase11_regenerate_tables_and_figures"]["status"], "verified")
        self.assertEqual(items["phase11_environment_and_versions"]["status"], "verified_residual")
        self.assertEqual(items["source_provenance_inputs"]["status"], "verified_residual")
        self.assertIn("SD-13", items["source_provenance_inputs"]["evidence"])
        self.assertIn(NAMED_TASK_FALLBACK_PROJECT_SPEC, items["source_provenance_inputs"]["evidence"])
        self.assertIn("project_local_canonical_copy_used", items["source_provenance_inputs"]["evidence"])
        self.assertIn(NAMED_TASK_FALLBACK_PROJECT_SPEC, items["source_provenance_inputs"]["remaining_gap"])
        self.assertIn(REQUESTED_PDF_TEMA11, items["source_provenance_inputs"]["remaining_gap"])
        self.assertEqual(items["phase10_capped_exact_rows"]["status"], "verified")
        self.assertIn("no capped or missing", items["phase10_capped_exact_rows"]["remaining_gap"])
        self.assertIn("experiments/protocols/phase11_holdout_unlock_gate_v1.json", items["final_holdout_lock"]["evidence"])

    def test_model_detects_phase11_readme_quickstart(self) -> None:
        readme_items = [
            item
            for item in self.model["objective_requirement_audit"]
            if item["requirement_id"] == "phase11_readme_quickstart"
        ]

        self.assertEqual(len(readme_items), 1)
        self.assertEqual(readme_items[0]["status"], "verified")

    def test_report_contains_required_sections_and_residual_work(self) -> None:
        report = self.report

        self.assertIn("## Source Availability", report)
        self.assertIn(NAMED_TASK_FALLBACK_PROJECT_SPEC, report)
        self.assertIn("project_local_canonical_copy_used", report)
        self.assertIn(REQUESTED_PDF_TEMA11, report)
        self.assertIn(REQUESTED_PDF_MAIN_REVISED, report)
        self.assertIn(LOCAL_PDF_TEMA11, report)
        self.assertIn(LOCAL_PDF_MAIN_REVISED, report)
        self.assertIn("SD-13", report)
        self.assertIn("## Phase 11 Objective Audit", report)
        self.assertIn("not a goal-completion claim", report)
        self.assertIn("explicit RQ0-RQ7 answer map", report)
        self.assertIn("Phase 11 holdout gate status", report)
        self.assertIn("Phase 11 target-machine handoff status", report)
        self.assertIn("phase11_target_machine_handoff_ready_holdout_locked", report)
        self.assertIn("phase11_holdout_locked_no_unlock_authorization", report)
        self.assertIn("Phase 11 environment status", report)
        self.assertIn("Phase 11 container certification status", report)
        self.assertIn("Environment lock package count", report)
        self.assertIn("scripts/reproduce_phase11_outputs.py", report)
        self.assertIn("capped Phase 10 rows", report)
        self.assertIn("Overall goal complete: `false`", report)

    def test_validator_rejects_holdout_or_goal_overclaim(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Phase 11 closeout audit has not been generated yet")
        with TemporaryDirectory() as directory:
            protocol = Path(directory) / "protocol.json"
            report = Path(directory) / "report.md"
            shutil.copyfile(PROTOCOL, protocol)
            shutil.copyfile(REPORT, report)
            data = json.loads(protocol.read_text(encoding="utf-8"))
            data["completion_claim"]["overall_goal_complete"] = True
            data["final_holdout_policy"]["execution_allowed"] = True
            data["phase11_closeout_sha256_without_self"] = "invalidated"
            protocol.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_phase11_closeout_audit(protocol, report)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("overall_goal_complete" in issue for issue in result.issues))
        self.assertTrue(any("execution_allowed" in issue for issue in result.issues))

    def test_validator_rejects_missing_source_availability_audit(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Phase 11 closeout audit has not been generated yet")
        with TemporaryDirectory() as directory:
            protocol = Path(directory) / "protocol.json"
            report = Path(directory) / "report.md"
            shutil.copyfile(PROTOCOL, protocol)
            shutil.copyfile(REPORT, report)
            data = json.loads(protocol.read_text(encoding="utf-8"))
            data.pop("source_availability_audit", None)
            data["phase11_closeout_sha256_without_self"] = "invalidated"
            protocol.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_phase11_closeout_audit(protocol, report)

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
