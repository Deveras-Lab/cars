from __future__ import annotations

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from reproduce_phase11_outputs import build_command_plan, build_manifest_payload  # noqa: E402
from validate_phase11_reproduction_manifest import validate_phase11_reproduction_manifest  # noqa: E402


class Phase11ReproductionCommandTests(unittest.TestCase):
    def test_command_plan_rebuilds_and_validates_phase11_outputs(self) -> None:
        plan = build_command_plan(generated_on="2026-06-29")
        displays = [command["display"] for command in plan]

        self.assertIn(
            "python scripts/build_phase11_reproducibility_package.py --generated-on 2026-06-29",
            displays,
        )
        self.assertIn("python scripts/build_phase11_final_report.py --generated-on 2026-06-29", displays)
        self.assertIn("python scripts/build_phase11_environment_snapshot.py --generated-on 2026-06-29", displays)
        self.assertIn("python scripts/validate_phase11_container_certification.py --json", displays)
        self.assertIn("python scripts/build_phase11_holdout_unlock_gate.py --generated-on 2026-06-29", displays)
        self.assertIn("python scripts/build_phase11_target_machine_handoff.py --generated-on 2026-06-29", displays)
        self.assertIn("python scripts/build_phase11_future_artifact_templates.py", displays)
        self.assertIn(
            "python scripts/validate_phase11_holdout_authorization_artifact.py "
            "--artifact docs/templates/phase11_final_holdout_unlock_authorization.template.json --json",
            displays,
        )
        self.assertIn(
            "python scripts/validate_phase11_target_machine_certification_artifact.py "
            "--artifact docs/templates/phase11_target_machine_certification.template.json --json",
            displays,
        )
        self.assertIn("python scripts/build_phase11_closeout_audit.py --generated-on 2026-06-29", displays)
        self.assertIn("python scripts/validate_phase11_reproducibility_package.py --json", displays)
        self.assertIn("python scripts/validate_phase11_final_report.py --json", displays)
        self.assertIn("python scripts/validate_phase11_environment_snapshot.py --json", displays)
        self.assertIn("python scripts/validate_phase11_holdout_unlock_gate.py --json", displays)
        self.assertIn("python scripts/validate_phase11_target_machine_handoff.py --json", displays)
        self.assertIn("python scripts/validate_phase11_closeout_audit.py --json", displays)
        self.assertIn("python scripts/validate_reproducibility_hygiene.py --include-csv --json", displays)

    def test_command_plan_can_skip_hygiene_for_focused_rebuilds(self) -> None:
        plan = build_command_plan(generated_on="2026-06-29", include_hygiene=False)
        displays = [command["display"] for command in plan]

        self.assertNotIn("python scripts/validate_reproducibility_hygiene.py --include-csv --json", displays)

    def test_manifest_records_holdout_lock_and_declared_outputs(self) -> None:
        plan = build_command_plan(generated_on="2026-06-29", include_hygiene=False)
        manifest = build_manifest_payload(
            generated_on="2026-06-29",
            command_plan=plan,
            command_results=[],
            status="dry_run",
        )

        self.assertEqual(manifest["schema_version"], "phase11_reproduction_manifest_v1")
        self.assertTrue(manifest["final_holdout_policy"]["locked"])
        self.assertFalse(manifest["final_holdout_policy"]["execution_allowed"])
        self.assertFalse(manifest["final_holdout_policy"]["performance_inspection_allowed"])
        self.assertIn("docs/PHASE11_FINAL_TECHNICAL_REPORT.md", manifest["markdown_table_outputs"])
        self.assertIn("docs/PHASE11_ENVIRONMENT_SNAPSHOT.md", manifest["markdown_table_outputs"])
        self.assertIn("docs/PHASE11_HOLDOUT_UNLOCK_GATE.md", manifest["markdown_table_outputs"])
        self.assertIn("docs/PHASE11_TARGET_MACHINE_HANDOFF.md", manifest["markdown_table_outputs"])
        self.assertIn("requirements-phase11-lock.txt", manifest["regenerated_artifacts"])
        self.assertIn("docs/PHASE11_CONTAINER_BUILD_CERTIFICATION.md", manifest["validated_certification_artifacts"])
        self.assertIn("docs/PHASE11_HOLDOUT_UNLOCK_GATE.md", manifest["validated_holdout_gate_artifacts"])
        self.assertIn("docs/PHASE11_TARGET_MACHINE_HANDOFF.md", manifest["validated_target_handoff_artifacts"])
        self.assertIn(
            "docs/templates/phase11_final_holdout_unlock_authorization.template.json",
            manifest["validated_future_template_negative_controls"],
        )
        self.assertIn(
            "docs/templates/phase11_target_machine_certification.template.json",
            manifest["validated_future_template_negative_controls"],
        )
        self.assertIn(
            "docs/templates/phase11_final_holdout_unlock_authorization.template.json",
            manifest["regenerated_artifacts"],
        )
        self.assertIn(
            "docs/templates/phase11_target_machine_certification.template.json",
            manifest["regenerated_artifacts"],
        )
        self.assertEqual(manifest["figure_outputs"], [])
        self.assertIn("No Phase 11 figure artifacts are declared", manifest["figure_output_note"])
        self.assertIn("phase11_reproduction_manifest_validator", manifest["artifact_checksums"])
        self.assertIn("phase11_future_artifact_template_builder", manifest["artifact_checksums"])
        self.assertIn("phase11_holdout_authorization_artifact_validator", manifest["artifact_checksums"])
        self.assertIn("phase11_holdout_authorization_template", manifest["artifact_checksums"])
        self.assertIn("phase11_target_machine_certification_artifact_validator", manifest["artifact_checksums"])
        self.assertIn("phase11_target_machine_certification_template", manifest["artifact_checksums"])
        negative_control = {
            command["label"]: command["expected_return_code"]
            for command in manifest["command_plan"]
            if "negative_control" in command["label"]
        }
        self.assertEqual(
            negative_control,
            {
                "validate_holdout_authorization_template_negative_control": 2,
                "validate_target_machine_certification_template_negative_control": 2,
            },
        )

    def test_validator_accepts_fresh_manifest_payload(self) -> None:
        with TemporaryDirectory() as tmpdir:
            manifest_path = Path(tmpdir) / "phase11_reproduction_manifest.json"
            self._write_manifest(manifest_path, self._valid_manifest_payload(manifest_path))

            result = validate_phase11_reproduction_manifest(manifest_path)

        self.assertEqual(result.issue_count, 0, result.issues)

    def test_validator_rejects_checksum_mismatch(self) -> None:
        with TemporaryDirectory() as tmpdir:
            manifest_path = Path(tmpdir) / "phase11_reproduction_manifest.json"
            payload = self._valid_manifest_payload(manifest_path)
            payload["artifact_checksums"]["readme"]["sha256"] = "0" * 64
            self._write_manifest(manifest_path, payload)

            result = validate_phase11_reproduction_manifest(manifest_path)

        self.assertTrue(any("artifact_checksums.readme: sha256 mismatch" in issue for issue in result.issues))

    def test_validator_rejects_holdout_unlock_overclaim(self) -> None:
        with TemporaryDirectory() as tmpdir:
            manifest_path = Path(tmpdir) / "phase11_reproduction_manifest.json"
            payload = self._valid_manifest_payload(manifest_path)
            payload["final_holdout_policy"]["locked"] = False
            payload["final_holdout_policy"]["performance_inspection_allowed"] = True
            self._write_manifest(manifest_path, payload)

            result = validate_phase11_reproduction_manifest(manifest_path)

        self.assertTrue(any("final_holdout_policy.locked" in issue for issue in result.issues))
        self.assertTrue(any("performance_inspection_allowed" in issue for issue in result.issues))

    def _valid_manifest_payload(self, manifest_path: Path) -> dict[str, object]:
        plan = build_command_plan(generated_on="2026-06-29", include_hygiene=False)
        command_results = [
            {
                "label": command["label"],
                "display": command["display"],
                "expected_return_code": command["expected_return_code"],
                "return_code": command["expected_return_code"],
                "return_code_matched": True,
                "stdout_tail": "",
                "stderr_tail": "",
            }
            for command in plan
        ]
        return build_manifest_payload(
            generated_on="2026-06-29",
            manifest_path=manifest_path,
            command_plan=plan,
            command_results=command_results,
            status="ok",
        )

    def _write_manifest(self, manifest_path: Path, payload: dict[str, object]) -> None:
        with manifest_path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)
            handle.write("\n")


if __name__ == "__main__":
    unittest.main()
