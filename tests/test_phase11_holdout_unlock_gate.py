from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase11_holdout_unlock_gate import (  # noqa: E402
    AUTHORIZATION_DRAFT_ARTIFACT,
    build_holdout_gate_model,
    render_holdout_gate_report,
)
from validate_phase11_holdout_unlock_gate import validate_phase11_holdout_unlock_gate  # noqa: E402


PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_holdout_unlock_gate_v1.json"
REPORT = ROOT / "docs" / "PHASE11_HOLDOUT_UNLOCK_GATE.md"


class Phase11HoldoutUnlockGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.model = build_holdout_gate_model(generated_on="2026-06-30")
        cls.report = render_holdout_gate_report(cls.model)

    def test_current_holdout_gate_artifacts_pass_if_present(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Phase 11 holdout unlock gate has not been generated yet")

        result = validate_phase11_holdout_unlock_gate()

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertEqual(result.summary["phase11_holdout_gate_status"], "phase11_holdout_locked_no_unlock_authorization")
        self.assertFalse(result.summary["final_holdout_unlocked"])
        self.assertFalse(result.summary["unlock_authorized"])

    def test_model_denies_unlock_without_authorization(self) -> None:
        model = self.model

        self.assertEqual(model["phase11_holdout_gate_status"], "phase11_holdout_locked_no_unlock_authorization")
        self.assertTrue(model["technical_prerequisites_passed"])
        self.assertFalse(model["authorization_prerequisite"]["passed"])
        self.assertFalse(model["authorization_prerequisite"]["exists"])
        self.assertEqual(model["unlock_decision"]["decision"], "deny_unlock")
        self.assertFalse(model["unlock_decision"]["authorized"])
        self.assertTrue(model["final_holdout_policy"]["locked"])
        self.assertFalse(model["final_holdout_policy"]["execution_allowed"])
        self.assertFalse(model["final_holdout_policy"]["performance_inspection_allowed"])
        self.assertFalse(model["final_holdout_policy"]["unlock_allowed_by_this_gate"])
        self.assertFalse(model["completion_claim"]["overall_goal_complete"])
        self.assertTrue(model["authorization_prerequisite"]["absence_required_for_non_unlocking_gate"])
        self.assertFalse(model["authorization_prerequisite"]["recognized_by_this_gate"])
        self.assertEqual(
            model["authorization_prerequisite"]["draft_artifact_count"],
            1 if (ROOT / AUTHORIZATION_DRAFT_ARTIFACT).exists() else 0,
        )
        for draft in model["authorization_prerequisite"]["draft_artifacts_ignored"]:
            self.assertEqual(draft["path"], AUTHORIZATION_DRAFT_ARTIFACT)
            self.assertFalse(draft["recognized_by_this_gate"])
            self.assertFalse(draft["valid_for_unlock"])

    def test_model_documents_future_authorization_contract_without_consuming_it(self) -> None:
        contract = self.model["future_authorization_contract"]

        self.assertEqual(contract["schema_version"], "phase11_final_holdout_unlock_authorization_v1")
        self.assertEqual(
            contract["artifact_path"],
            "experiments/configs/phase11_final_holdout_unlock_authorization.json",
        )
        self.assertEqual(contract["validator"], "scripts/validate_phase11_holdout_authorization_artifact.py")
        self.assertIn("validate_phase11_holdout_authorization_artifact.py", contract["validation_command"])
        self.assertFalse(contract["consumed_by_this_gate"])
        self.assertIn("authorize_final_holdout_execution", contract["required_fields"])
        self.assertIn("authorize_final_holdout_execution", contract["required_true_fields"])
        self.assertIn("changes_allowed_after_authorization", contract["required_false_fields"])

    def test_model_records_split_lock_and_technical_prerequisites(self) -> None:
        model = self.model
        prerequisites = model["technical_prerequisites"]

        self.assertGreaterEqual(model["split_lock_summary"]["final_holdout_instance_count"], 1)
        self.assertEqual(model["split_lock_summary"]["status"], "final_holdout_manifest_locked")
        self.assertTrue(model["split_lock_summary"]["passed"])
        self.assertIn("phase8_split_lock_manifest", prerequisites)
        self.assertIn("phase11_container_build_certification", prerequisites)
        self.assertTrue(all(record["passed"] for record in prerequisites.values()))

    def test_report_contains_gate_scope_and_lock_evidence(self) -> None:
        report = self.report

        self.assertIn("## Technical Prerequisites", report)
        self.assertIn("Technical prerequisites passed: `true`", report)
        self.assertIn("Unlock authorization: `false`", report)
        self.assertIn("Draft authorization artifacts ignored", report)
        self.assertIn("## Future Authorization Contract", report)
        self.assertIn("phase11_final_holdout_unlock_authorization_v1", report)
        self.assertIn("validate_phase11_holdout_authorization_artifact.py", report)
        self.assertIn("Final holdout remains locked", report)
        self.assertIn("Final-holdout execution allowed: `false`", report)
        self.assertIn("Final-holdout performance inspection allowed: `false`", report)
        self.assertIn("phase11_holdout_locked_no_unlock_authorization", report)
        self.assertIn("Overall goal complete: `false`", report)

    def test_validator_rejects_unlock_overclaim(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Phase 11 holdout unlock gate has not been generated yet")
        with TemporaryDirectory() as directory:
            protocol = Path(directory) / "protocol.json"
            report = Path(directory) / "report.md"
            shutil.copyfile(PROTOCOL, protocol)
            shutil.copyfile(REPORT, report)
            data = json.loads(protocol.read_text(encoding="utf-8"))
            data["unlock_decision"]["authorized"] = True
            data["unlock_decision"]["decision"] = "allow_unlock"
            data["authorization_prerequisite"]["passed"] = True
            data["final_holdout_policy"]["execution_allowed"] = True
            data["future_authorization_contract"]["consumed_by_this_gate"] = True
            data["phase11_holdout_gate_sha256_without_self"] = "invalidated"
            protocol.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_phase11_holdout_unlock_gate(protocol, report)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("unlock_decision.authorized" in issue for issue in result.issues))
        self.assertTrue(any("execution_allowed" in issue for issue in result.issues))
        self.assertTrue(any("consumed_by_this_gate" in issue for issue in result.issues))


if __name__ == "__main__":
    unittest.main()
