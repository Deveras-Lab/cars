from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase11_future_artifact_templates import build_template_payloads  # noqa: E402
from validate_phase11_holdout_authorization_artifact import (  # noqa: E402
    HOLDOUT_GATE_PROTOCOL,
    HOLDOUT_MANIFEST,
    validate_phase11_holdout_authorization_artifact,
)
from validate_phase11_target_machine_certification_artifact import (  # noqa: E402
    REPRODUCTION_MANIFEST,
    TARGET_HANDOFF_PROTOCOL,
    validate_phase11_target_machine_certification_artifact,
)


class Phase11FutureArtifactValidatorTests(unittest.TestCase):
    def test_holdout_authorization_validator_accepts_well_formed_artifact(self) -> None:
        with TemporaryDirectory() as directory:
            artifact = Path(directory) / "authorization.json"
            self._write_json(artifact, self._valid_holdout_authorization())

            result = validate_phase11_holdout_authorization_artifact(artifact)

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertTrue(result.summary["authorization_artifact_valid"])
        self.assertFalse(result.summary["final_holdout_unlocked"])
        self.assertFalse(result.summary["unlock_decision_written"])

    def test_holdout_authorization_validator_reports_missing_current_artifact(self) -> None:
        with TemporaryDirectory() as directory:
            result = validate_phase11_holdout_authorization_artifact(Path(directory) / "missing.json")

        self.assertGreater(result.issue_count, 0)
        self.assertFalse(result.summary["authorization_artifact_valid"])
        self.assertTrue(any("missing artifact" in issue for issue in result.issues))

    def test_holdout_authorization_validator_rejects_unsafe_or_stale_artifact(self) -> None:
        with TemporaryDirectory() as directory:
            artifact = Path(directory) / "authorization.json"
            payload = self._valid_holdout_authorization()
            payload["changes_allowed_after_authorization"] = True
            payload["holdout_manifest_sha256"] = "0" * 64
            self._write_json(artifact, payload)

            result = validate_phase11_holdout_authorization_artifact(artifact)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("changes_allowed_after_authorization" in issue for issue in result.issues))
        self.assertTrue(any("holdout_manifest_sha256" in issue for issue in result.issues))

    def test_holdout_authorization_validator_rejects_template_placeholders(self) -> None:
        with TemporaryDirectory() as directory:
            artifact = Path(directory) / "authorization-template.json"
            template = build_template_payloads()["holdout_authorization"]
            self.assertEqual(template["holdout_manifest_sha256"], "REPLACE_WITH_CURRENT_HOLDOUT_MANIFEST_SHA256")
            self.assertEqual(
                template["phase11_gate_protocol_sha256"],
                "REPLACE_WITH_CURRENT_PHASE11_GATE_PROTOCOL_SHA256",
            )
            self._write_json(artifact, template)

            result = validate_phase11_holdout_authorization_artifact(artifact)

        self.assertGreater(result.issue_count, 0)
        self.assertFalse(result.summary["authorization_artifact_valid"])
        self.assertTrue(any("template_only" in issue for issue in result.issues))
        self.assertTrue(any("placeholder" in issue for issue in result.issues))
        self.assertFalse(any("sha256 mismatch" in issue for issue in result.issues))
        self.assertFalse(any("expected ISO-8601" in issue for issue in result.issues))

    def test_holdout_authorization_validator_rejects_draft_artifact_path(self) -> None:
        with TemporaryDirectory() as directory:
            artifact = Path(directory) / "authorization.DRAFT.json"
            self._write_json(artifact, self._valid_holdout_authorization())

            result = validate_phase11_holdout_authorization_artifact(artifact)

        self.assertGreater(result.issue_count, 0)
        self.assertFalse(result.summary["authorization_artifact_valid"])
        self.assertTrue(any("draft artifacts are not valid" in issue for issue in result.issues))
        self.assertFalse(any("sha256 mismatch" in issue for issue in result.issues))

    def test_target_machine_certificate_validator_accepts_well_formed_artifact(self) -> None:
        with TemporaryDirectory() as directory:
            artifact = Path(directory) / "certificate.json"
            self._write_json(artifact, self._valid_target_certificate())

            result = validate_phase11_target_machine_certification_artifact(artifact)

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertTrue(result.summary["target_machine_certification_artifact_valid"])
        self.assertTrue(result.summary["external_target_machine_certified"])
        self.assertFalse(result.summary["final_holdout_unlocked"])

    def test_target_machine_certificate_validator_reports_missing_current_artifact(self) -> None:
        with TemporaryDirectory() as directory:
            result = validate_phase11_target_machine_certification_artifact(Path(directory) / "missing.json")

        self.assertGreater(result.issue_count, 0)
        self.assertFalse(result.summary["target_machine_certification_artifact_valid"])
        self.assertTrue(any("missing artifact" in issue for issue in result.issues))

    def test_target_machine_certificate_validator_rejects_holdout_unlock_or_stale_manifest(self) -> None:
        with TemporaryDirectory() as directory:
            artifact = Path(directory) / "certificate.json"
            payload = self._valid_target_certificate()
            payload["final_holdout_unlocked"] = True
            payload["phase11_reproduction_manifest_sha256"] = "0" * 64
            self._write_json(artifact, payload)

            result = validate_phase11_target_machine_certification_artifact(artifact)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("final_holdout_unlocked" in issue for issue in result.issues))
        self.assertTrue(any("phase11_reproduction_manifest_sha256" in issue for issue in result.issues))

    def test_target_machine_certificate_validator_rejects_template_placeholders(self) -> None:
        with TemporaryDirectory() as directory:
            artifact = Path(directory) / "target-certificate-template.json"
            template = build_template_payloads()["target_machine_certificate"]
            self.assertEqual(
                template["phase11_handoff_protocol_sha256"],
                "REPLACE_WITH_CURRENT_PHASE11_HANDOFF_PROTOCOL_SHA256",
            )
            self.assertEqual(
                template["phase11_reproduction_manifest_sha256"],
                "REPLACE_WITH_CURRENT_PHASE11_REPRODUCTION_MANIFEST_SHA256",
            )
            self._write_json(artifact, template)

            result = validate_phase11_target_machine_certification_artifact(artifact)

        self.assertGreater(result.issue_count, 0)
        self.assertFalse(result.summary["target_machine_certification_artifact_valid"])
        self.assertTrue(any("template_only" in issue for issue in result.issues))
        self.assertTrue(any("placeholder" in issue for issue in result.issues))
        self.assertFalse(any("sha256 mismatch" in issue for issue in result.issues))
        self.assertFalse(any("expected ISO-8601" in issue for issue in result.issues))

    def test_target_machine_certificate_validator_requires_notes(self) -> None:
        with TemporaryDirectory() as directory:
            artifact = Path(directory) / "certificate.json"
            payload = self._valid_target_certificate()
            payload.pop("notes")
            self._write_json(artifact, payload)

            result = validate_phase11_target_machine_certification_artifact(artifact)

        self.assertGreater(result.issue_count, 0)
        self.assertTrue(any("notes" in issue for issue in result.issues))

    def _valid_holdout_authorization(self) -> dict[str, object]:
        return {
            "schema_version": "phase11_final_holdout_unlock_authorization_v1",
            "authorization_id": "auth-test-001",
            "authorized_by": "independent reviewer",
            "authorized_on_utc": "2026-06-30T12:00:00Z",
            "scope": "phase11_final_holdout_evaluation_only",
            "purpose": "Authorize one final-holdout evaluation after all freezes are attested.",
            "holdout_manifest_path": HOLDOUT_MANIFEST,
            "holdout_manifest_sha256": self._sha256(HOLDOUT_MANIFEST),
            "phase11_gate_protocol_path": HOLDOUT_GATE_PROTOCOL,
            "phase11_gate_protocol_sha256": self._sha256(HOLDOUT_GATE_PROTOCOL),
            "authorize_final_holdout_execution": True,
            "authorize_performance_inspection_after_execution": True,
            "code_config_metric_seed_split_freeze_attested": True,
            "technical_prerequisites_attested": True,
            "non_tuning_acknowledgement": True,
            "changes_allowed_after_authorization": False,
            "one_time_use": True,
        }

    def _valid_target_certificate(self) -> dict[str, object]:
        return {
            "schema_version": "phase11_target_machine_certification_v1",
            "certificate_id": "target-cert-test-001",
            "certified_by": "external target-machine operator",
            "certified_on_utc": "2026-06-30T12:00:00Z",
            "target_machine_label": "independent-target",
            "target_machine_os": "linux",
            "target_machine_cpu": "recorded externally",
            "repository_commit": "recorded-commit",
            "phase11_handoff_protocol_path": TARGET_HANDOFF_PROTOCOL,
            "phase11_handoff_protocol_sha256": self._sha256(TARGET_HANDOFF_PROTOCOL),
            "phase11_reproduction_manifest_path": REPRODUCTION_MANIFEST,
            "phase11_reproduction_manifest_sha256": self._sha256(REPRODUCTION_MANIFEST),
            "all_phase11_commands_reran": True,
            "all_phase11_validators_passed": True,
            "final_holdout_unlocked": False,
            "external_target_machine_certified": True,
            "notes": "Test fixture.",
        }

    def _write_json(self, path: Path, payload: dict[str, object]) -> None:
        path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    def _sha256(self, relative: str) -> str:
        digest = sha256()
        with (ROOT / relative).open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()


if __name__ == "__main__":
    unittest.main()
