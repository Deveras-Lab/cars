from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase11_reproducibility_package import (  # noqa: E402
    FALLBACK_PROJECT_SPEC,
    LOCAL_PDF_MAIN_REVISED,
    LOCAL_PDF_TEMA11,
    NAMED_TASK_FALLBACK_PROJECT_SPEC,
    PREFERRED_PROJECT_SPEC,
    REQUESTED_PDF_MAIN_REVISED,
    REQUESTED_PDF_TEMA11,
    build_package_model,
    render_report,
)
from validate_phase11_reproducibility_package import validate_phase11_package  # noqa: E402


PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_reproducibility_package_v1.json"
REPORT = ROOT / "docs" / "PHASE11_REPRODUCIBILITY_PACKAGE.md"


class Phase11ReproducibilityPackageTests(unittest.TestCase):
    def test_current_phase11_artifacts_pass_if_present(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Phase 11 reproducibility package has not been generated yet")

        result = validate_phase11_package()

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertEqual(result.summary["phase11_gate_status"], "reproducibility_package_ready_holdout_locked")
        self.assertFalse(result.summary["final_holdout_unlocked"])
        self.assertGreaterEqual(result.summary["claim_count"], 5)

    def test_model_records_prior_gates_and_holdout_lock(self) -> None:
        model = build_package_model(generated_on="2026-06-30")

        self.assertEqual(model["phase11_status"], "reproducibility_package_ready_holdout_locked")
        self.assertFalse(model["final_holdout_policy"]["execution_allowed"])
        self.assertFalse(model["final_holdout_policy"]["performance_inspection_allowed"])
        self.assertEqual(model["selected_nonholdout_candidate"]["label"], "phase9_ils_regret_i60_nonworsening")
        self.assertEqual(model["phase10_exact_anchor_ledger"]["raw_rows"], 134)
        self.assertEqual(model["phase10_exact_anchor_ledger"]["ok_rows"], 134)
        self.assertEqual(model["phase10_exact_anchor_ledger"]["error_rows"], 0)
        self.assertTrue(all(gate["issue_count"] == 0 for gate in model["source_gates"].values()))
        self.assertIn("source_provenance_inputs", {claim["claim_id"] for claim in model["claim_inventory"]})
        self.assertIn("project_spec_fallback", model["artifact_checksums"])
        self.assertIn("project_spec_provenance_validator", model["artifact_checksums"])
        self.assertIn("reference_pdf_tema11_local", model["artifact_checksums"])

    def test_model_records_source_availability_residual(self) -> None:
        model = build_package_model(generated_on="2026-06-30")
        source_audit = model["source_availability_audit"]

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

    def test_report_contains_required_claim_boundaries(self) -> None:
        model = build_package_model(generated_on="2026-06-30")
        report = render_report(model)

        self.assertIn("## Final Report Outline", report)
        self.assertIn("historical_euclidean_path_c", report)
        self.assertIn("phase10_generated_variation_exact_anchors", report)
        self.assertIn("source_provenance_inputs", report)
        self.assertIn("## Source Availability", report)
        self.assertIn(NAMED_TASK_FALLBACK_PROJECT_SPEC, report)
        self.assertIn("project_local_canonical_copy_used", report)
        self.assertIn(REQUESTED_PDF_TEMA11, report)
        self.assertIn(REQUESTED_PDF_MAIN_REVISED, report)
        self.assertIn("SD-13", report)
        self.assertIn("final holdout remains locked", report.lower())
        self.assertIn("uniform stochastic dominator", report)
        self.assertIn("Maintain or regenerate the reviewed final technical report", report)
        self.assertNotIn("Draft the final technical report", report)

    def test_validator_rejects_holdout_unlock(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Phase 11 reproducibility package has not been generated yet")
        with TemporaryDirectory() as directory:
            protocol = Path(directory) / "protocol.json"
            report = Path(directory) / "report.md"
            shutil.copyfile(PROTOCOL, protocol)
            shutil.copyfile(REPORT, report)
            data = json.loads(protocol.read_text(encoding="utf-8"))
            data["final_holdout_policy"]["execution_allowed"] = True
            protocol.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_phase11_package(protocol, report)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("execution_allowed" in issue for issue in result.issues))

    def test_validator_rejects_missing_claim(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Phase 11 reproducibility package has not been generated yet")
        with TemporaryDirectory() as directory:
            protocol = Path(directory) / "protocol.json"
            report = Path(directory) / "report.md"
            shutil.copyfile(PROTOCOL, protocol)
            shutil.copyfile(REPORT, report)
            data = json.loads(protocol.read_text(encoding="utf-8"))
            data["claim_inventory"] = [
                claim
                for claim in data["claim_inventory"]
                if claim["claim_id"] != "historical_euclidean_path_c"
            ]
            data["phase11_package_sha256_without_self"] = "invalidated"
            protocol.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_phase11_package(protocol, report)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("historical_euclidean_path_c" in issue for issue in result.issues))

    def test_validator_rejects_missing_source_availability_audit(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Phase 11 reproducibility package has not been generated yet")
        with TemporaryDirectory() as directory:
            protocol = Path(directory) / "protocol.json"
            report = Path(directory) / "report.md"
            shutil.copyfile(PROTOCOL, protocol)
            shutil.copyfile(REPORT, report)
            data = json.loads(protocol.read_text(encoding="utf-8"))
            data.pop("source_availability_audit", None)
            data["phase11_package_sha256_without_self"] = "invalidated"
            protocol.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_phase11_package(protocol, report)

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
