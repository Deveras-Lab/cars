from __future__ import annotations

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_reference_pdf_provenance import (  # noqa: E402
    LOCAL_PDF_MAIN_REVISED,
    LOCAL_PDF_TEMA11,
    REQUESTED_PDF_MAIN_REVISED,
    REQUESTED_PDF_TEMA11,
    validate_all_reference_pdf_provenance,
    validate_reference_pdf_provenance,
)


class ReferencePdfProvenanceValidatorTests(unittest.TestCase):
    def test_current_requested_pdf_names_are_not_ready(self) -> None:
        result = validate_all_reference_pdf_provenance()

        self.assertGreater(result.issue_count, 0)
        self.assertFalse(result.summary["reference_pdf_provenance_valid"])
        self.assertFalse(result.summary["valid_for_completion"])
        self.assertIn("requested_pdf_tema11_3", result.summary["records"])
        self.assertIn("requested_pdf_main_revised_1", result.summary["records"])
        issue_text = " ".join(result.issues)
        self.assertIn(REQUESTED_PDF_TEMA11, issue_text)
        self.assertIn(REQUESTED_PDF_MAIN_REVISED, issue_text)
        self.assertFalse(
            result.summary["records"]["requested_pdf_tema11_3"]["requested_pdf_exact_name_found_in_workspace"]
        )
        self.assertEqual(result.summary["records"]["requested_pdf_tema11_3"]["exact_name_match_count"], 0)
        self.assertFalse(
            result.summary["records"]["requested_pdf_main_revised_1"]["requested_pdf_exact_name_found_in_workspace"]
        )
        self.assertEqual(result.summary["records"]["requested_pdf_main_revised_1"]["exact_name_match_count"], 0)

    def test_current_local_substitutes_are_present_pdfs(self) -> None:
        result = validate_all_reference_pdf_provenance()
        records = result.summary["records"]

        self.assertTrue(records["requested_pdf_tema11_3"]["local_substitute_present"])
        self.assertTrue(records["requested_pdf_tema11_3"]["local_substitute_pdf_header_valid"])
        self.assertEqual(records["requested_pdf_tema11_3"]["local_substitute_path"], LOCAL_PDF_TEMA11)
        self.assertTrue(records["requested_pdf_main_revised_1"]["local_substitute_present"])
        self.assertTrue(records["requested_pdf_main_revised_1"]["local_substitute_pdf_header_valid"])
        self.assertEqual(records["requested_pdf_main_revised_1"]["local_substitute_path"], LOCAL_PDF_MAIN_REVISED)

    def test_single_reference_accepts_exact_pdf_file(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            exact = root / "requested.pdf"
            substitute = root / "substitute.pdf"
            exact.write_bytes(b"%PDF-1.7\nexact\n")
            substitute.write_bytes(exact.read_bytes())

            result = validate_reference_pdf_provenance(
                requested_path=exact,
                local_substitute_path=substitute,
                label="fixture_pdf",
            )

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertTrue(result.summary["reference_pdf_provenance_valid"])
        self.assertTrue(result.summary["requested_pdf_exact_filename_present"])
        self.assertTrue(result.summary["byte_equivalent_to_local_substitute"])

    def test_single_reference_records_workspace_exact_name_match(self) -> None:
        with TemporaryDirectory(dir=ROOT) as directory:
            root = Path(directory)
            exact = root / "FixtureExact.pdf"
            substitute = root / "FixtureSubstitute.pdf"
            exact.write_bytes(b"%PDF-1.7\nexact\n")
            substitute.write_bytes(exact.read_bytes())

            result = validate_reference_pdf_provenance(
                requested_path=exact.relative_to(ROOT),
                local_substitute_path=substitute.relative_to(ROOT),
                label="fixture_pdf",
            )

        self.assertEqual(result.issue_count, 0, result.issues)
        self.assertTrue(result.summary["requested_pdf_exact_name_found_in_workspace"])
        self.assertEqual(result.summary["exact_name_match_count"], 1)
        self.assertTrue(
            any(path.endswith("FixtureExact.pdf") for path in result.summary["exact_name_matches"])
        )

    def test_single_reference_rejects_non_pdf_exact_file(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            exact = root / "requested.pdf"
            substitute = root / "substitute.pdf"
            exact.write_bytes(b"not a pdf\n")
            substitute.write_bytes(b"%PDF-1.7\nsubstitute\n")

            result = validate_reference_pdf_provenance(
                requested_path=exact,
                local_substitute_path=substitute,
                label="fixture_pdf",
            )

        self.assertGreater(result.issue_count, 0)
        self.assertFalse(result.summary["reference_pdf_provenance_valid"])
        self.assertTrue(any("does not start with %PDF-" in issue for issue in result.issues))


if __name__ == "__main__":
    unittest.main()
