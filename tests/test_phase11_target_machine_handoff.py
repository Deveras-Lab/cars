from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase11_target_machine_handoff import build_target_handoff_model, render_target_handoff_report  # noqa: E402
from validate_phase11_target_machine_handoff import validate_phase11_target_machine_handoff  # noqa: E402


PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_target_machine_handoff_v1.json"
REPORT = ROOT / "docs" / "PHASE11_TARGET_MACHINE_HANDOFF.md"


class Phase11TargetMachineHandoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.model = build_target_handoff_model(generated_on="2026-06-30")
        cls.report = render_target_handoff_report(cls.model)

    def test_current_target_handoff_artifacts_pass_if_present(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Phase 11 target-machine handoff has not been generated yet")

        result = validate_phase11_target_machine_handoff()

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertEqual(result.summary["phase11_target_handoff_status"], "phase11_target_machine_handoff_ready_holdout_locked")
        self.assertFalse(result.summary["external_target_machine_certified"])
        self.assertFalse(result.summary["final_holdout_unlocked"])

    def test_model_records_handoff_not_external_certification(self) -> None:
        model = self.model

        self.assertEqual(model["phase11_target_handoff_status"], "phase11_target_machine_handoff_ready_holdout_locked")
        self.assertTrue(model["current_host_prerequisites_passed"])
        self.assertFalse(model["target_machine_execution"]["external_target_machine_rerun_performed"])
        self.assertFalse(model["target_machine_execution"]["external_target_machine_certified"])
        self.assertTrue(model["final_holdout_policy"]["locked"])
        self.assertFalse(model["final_holdout_policy"]["execution_allowed"])
        self.assertFalse(model["final_holdout_policy"]["performance_inspection_allowed"])
        self.assertFalse(model["completion_claim"]["overall_goal_complete"])
        self.assertGreaterEqual(model["reproduction_runner_plan"]["command_count"], 15)

    def test_model_documents_external_certificate_contract_without_consuming_it(self) -> None:
        contract = self.model["target_machine_certificate_contract"]

        self.assertEqual(contract["schema_version"], "phase11_target_machine_certification_v1")
        self.assertEqual(contract["artifact_path"], "experiments/runs/phase11_target_machine_certification.json")
        self.assertEqual(contract["validator"], "scripts/validate_phase11_target_machine_certification_artifact.py")
        self.assertIn("validate_phase11_target_machine_certification_artifact.py", contract["validation_command"])
        self.assertFalse(contract["consumed_by_this_handoff"])
        self.assertIn("all_phase11_commands_reran", contract["required_true_fields"])
        self.assertIn("all_phase11_validators_passed", contract["required_true_fields"])
        self.assertIn("final_holdout_unlocked", contract["required_false_fields"])

    def test_model_includes_expected_target_commands(self) -> None:
        commands = "\n".join(self.model["target_machine_commands"])

        self.assertIn("python scripts/build_phase11_environment_snapshot.py --generated-on 2026-06-30", commands)
        self.assertIn("python scripts/build_phase11_container_certification.py --generated-on 2026-06-30", commands)
        self.assertIn("python scripts/build_phase11_target_machine_handoff.py --generated-on 2026-06-30", commands)
        self.assertIn("python scripts/reproduce_phase11_outputs.py --generated-on 2026-06-30", commands)
        self.assertIn("python scripts/validate_phase11_target_machine_handoff.py --json", commands)

    def test_report_contains_required_boundaries(self) -> None:
        report = self.report

        self.assertIn("target-machine reproducibility handoff", report)
        self.assertIn("not an external-machine certification", report)
        self.assertIn("Current-host prerequisites passed: `true`", report)
        self.assertIn("External target-machine certified: `false`", report)
        self.assertIn("## External Certification Contract", report)
        self.assertIn("phase11_target_machine_certification_v1", report)
        self.assertIn("validate_phase11_target_machine_certification_artifact.py", report)
        self.assertIn("Final holdout remains locked", report)
        self.assertIn("phase11_target_machine_handoff_ready_holdout_locked", report)
        self.assertIn("Overall goal complete: `false`", report)

    def test_validator_rejects_external_certification_overclaim(self) -> None:
        if not PROTOCOL.exists():
            self.skipTest("Phase 11 target-machine handoff has not been generated yet")
        with TemporaryDirectory() as directory:
            protocol = Path(directory) / "protocol.json"
            report = Path(directory) / "report.md"
            shutil.copyfile(PROTOCOL, protocol)
            shutil.copyfile(REPORT, report)
            data = json.loads(protocol.read_text(encoding="utf-8"))
            data["target_machine_execution"]["external_target_machine_certified"] = True
            data["target_machine_certificate_contract"]["consumed_by_this_handoff"] = True
            data["final_holdout_policy"]["execution_allowed"] = True
            data["completion_claim"]["overall_goal_complete"] = True
            data["phase11_target_handoff_sha256_without_self"] = "invalidated"
            protocol.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result = validate_phase11_target_machine_handoff(protocol, report)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("external_target_machine_certified" in issue for issue in result.issues))
        self.assertTrue(any("consumed_by_this_handoff" in issue for issue in result.issues))
        self.assertTrue(any("overall_goal_complete" in issue for issue in result.issues))


if __name__ == "__main__":
    unittest.main()
