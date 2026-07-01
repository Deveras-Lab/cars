from __future__ import annotations

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_project_spec_provenance import (  # noqa: E402
    NAMED_TASK_FALLBACK_PROJECT_SPEC,
    PREFERRED_PROJECT_SPEC,
    PROJECT_LOCAL_SPEC,
    validate_project_spec_provenance,
)


class ProjectSpecProvenanceValidatorTests(unittest.TestCase):
    def test_current_project_local_spec_is_usable_with_residuals(self) -> None:
        result = validate_project_spec_provenance()

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertTrue(result.summary["project_spec_source_available"])
        self.assertTrue(result.summary["valid_for_current_audit"])
        self.assertFalse(result.summary["project_spec_provenance_complete"])
        self.assertFalse(result.summary["preferred_project_spec_present"])
        self.assertEqual(result.summary["preferred_project_spec_path"], PREFERRED_PROJECT_SPEC)
        self.assertFalse(result.summary["named_task_fallback_project_spec_present"])
        self.assertEqual(
            result.summary["named_task_fallback_project_spec_path"],
            NAMED_TASK_FALLBACK_PROJECT_SPEC,
        )
        self.assertTrue(result.summary["project_local_spec_present"])
        self.assertEqual(result.summary["project_local_spec_path"], PROJECT_LOCAL_SPEC)
        self.assertEqual(result.summary["source_mode"], "project_local_canonical_copy_used")
        residual_text = " ".join(result.summary["provenance_residuals"])
        self.assertIn(PREFERRED_PROJECT_SPEC, residual_text)
        self.assertIn(NAMED_TASK_FALLBACK_PROJECT_SPEC, residual_text)
        self.assertIn(PROJECT_LOCAL_SPEC, residual_text)

    def test_complete_fixture_has_no_residuals(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            preferred = root / "docs" / "PROJECT_SPEC_CARS.md"
            named_fallback = root / "ESPECIFICACAO_PROJETO_CARS.md"
            local_spec = root / "PROJECT_SPEC_CARS.md"
            preferred.parent.mkdir()
            preferred.write_text("# Spec\n", encoding="utf-8")
            named_fallback.write_text("# Spec\n", encoding="utf-8")
            local_spec.write_text("# Spec\n", encoding="utf-8")

            result = validate_project_spec_provenance(
                preferred_path=preferred,
                named_fallback_path=named_fallback,
                project_local_path=local_spec,
            )

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertTrue(result.summary["project_spec_provenance_complete"])
        self.assertTrue(result.summary["preferred_project_spec_present"])
        self.assertTrue(result.summary["named_task_fallback_project_spec_present"])
        self.assertTrue(result.summary["project_local_spec_present"])
        self.assertEqual(result.summary["provenance_residuals"], [])

    def test_missing_project_local_spec_fails_current_audit_validity(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            missing = root / "missing.md"

            result = validate_project_spec_provenance(
                preferred_path=root / "docs" / "PROJECT_SPEC_CARS.md",
                named_fallback_path=root / "ESPECIFICACAO_PROJETO_CARS.md",
                project_local_path=missing,
            )

        self.assertGreater(result.issue_count, 0)
        self.assertFalse(result.summary["project_spec_source_available"])
        self.assertFalse(result.summary["valid_for_current_audit"])
        self.assertTrue(any("missing project-local specification" in issue for issue in result.issues))


if __name__ == "__main__":
    unittest.main()
