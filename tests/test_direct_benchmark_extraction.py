from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "inspect_direct_benchmark_extraction.py"
PROTOCOL = ROOT / "experiments" / "protocols" / "direct_benchmark_extraction_v1.json"
TEMPLATE = ROOT / "docs" / "literature" / "direct-benchmark-extraction-template.csv"
DOC = ROOT / "docs" / "literature" / "direct-benchmark-extraction-protocol.md"

spec = importlib.util.spec_from_file_location("inspect_direct_benchmark_extraction", SCRIPT)
assert spec is not None
inspector = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = inspector
spec.loader.exec_module(inspector)


class DirectBenchmarkExtractionTests(unittest.TestCase):
    def _rows(self) -> list[dict[str, str]]:
        with TEMPLATE.open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    def test_protocol_preserves_benchmark_extraction_boundary(self) -> None:
        protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
        text = DOC.read_text(encoding="utf-8")

        self.assertEqual(protocol["protocol_label"], "direct_benchmark_extraction_v1")
        self.assertEqual(protocol["review_type"], "benchmark")
        self.assertEqual(protocol["evidence_label"], "diagnostic_evidence")
        self.assertEqual(protocol["work_units_kind"], "literature_source_rows")
        self.assertEqual(protocol["source_scope"]["included_support_type"], "direct_cars_tcrp_or_variant")
        self.assertEqual(protocol["source_scope"]["excluded_support_type"], "adjacent_method_or_foundation")
        self.assertEqual(len(protocol["source_scope"]["included_source_keys"]), 21)
        self.assertIn("not_extracted", text)
        self.assertIn("not an extracted benchmark review", text)
        self.assertIn("Do not claim Euclidean reproduction is complete", "\n".join(protocol["forbidden_claims"]))

        for artifact in protocol["evidence_base"]:
            with self.subTest(artifact=artifact):
                self.assertTrue((ROOT / artifact).exists(), artifact)
                self.assertIn(artifact, text)
        self.assertTrue((ROOT / protocol["template"]).exists())
        self.assertTrue((ROOT / protocol["report"]).exists())

    def test_template_has_only_direct_rows_and_no_extracted_benchmark_fields(self) -> None:
        rows = self._rows()
        protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
        expected_keys = set(protocol["source_scope"]["included_source_keys"])

        self.assertEqual(len(rows), 21)
        self.assertEqual({row["source_key"] for row in rows}, expected_keys)
        self.assertEqual({int(row["ledger_number"]) for row in rows}, set(range(1, 22)))
        self.assertFalse(any(row["source_key"].startswith("adjacent_source_") for row in rows))

        priority_counts: dict[str, int] = {}
        for row in rows:
            priority_counts[row["extraction_priority"]] = priority_counts.get(row["extraction_priority"], 0) + 1
            with self.subTest(source=row["source_key"]):
                self.assertEqual(row["extraction_status"], "not_started")
                self.assertEqual(row["evidence_level"], "ledger_summary_only")
                self.assertTrue(row["allowed_use"])
                self.assertTrue(row["forbidden_use"])
                self.assertTrue(row["next_action"].startswith("obtain_full_text") or row["next_action"].startswith("extract_paper"))
                for field in inspector.NOT_EXTRACTED_FIELDS:
                    self.assertEqual(row[field], "not_extracted")

        self.assertEqual(priority_counts, {"P0": 1, "P1": 3, "P2": 7, "P3": 4, "P4": 6})

    def test_priority_policy_matches_template_rows(self) -> None:
        rows = self._rows()
        protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
        by_priority = {
            priority["priority"]: set(priority["source_keys"])
            for priority in protocol["priority_policy"]
        }
        template_by_priority: dict[str, set[str]] = {}
        for row in rows:
            template_by_priority.setdefault(row["extraction_priority"], set()).add(row["source_key"])

        self.assertEqual(template_by_priority, by_priority)
        self.assertEqual(by_priority["P0"], {"direct_source_21"})
        self.assertEqual(by_priority["P1"], {"direct_source_11", "direct_source_15", "direct_source_17"})
        self.assertIn("direct_source_14", by_priority["P2"])
        self.assertIn("direct_source_18", by_priority["P2"])

    def test_inspector_payload_summarizes_queue_without_missing_paths(self) -> None:
        protocol = inspector.load_protocol(ROOT)
        rows = inspector.load_template(ROOT)

        payload = inspector.build_payload(ROOT, protocol, rows, priority="P1")

        self.assertEqual(payload["missing_paths"], [])
        self.assertEqual(payload["work_units_kind"], "literature_source_rows")
        self.assertEqual(payload["selected_row_count"], 3)
        self.assertEqual(
            [row["source_key"] for row in payload["selected_rows"]],
            ["direct_source_11", "direct_source_15", "direct_source_17"],
        )
        self.assertEqual(payload["summary"]["total_template_rows"], 21)
        self.assertEqual(payload["summary"]["expected_direct_source_count"], 21)
        self.assertEqual(payload["summary"]["missing_direct_sources"], [])
        self.assertEqual(payload["summary"]["unexpected_sources"], [])
        self.assertEqual(payload["summary"]["selected_not_extracted_field_count"], 42)
        self.assertIn("extraction queue", payload["evidence_boundary"])

    def test_target_paper_row_keeps_artifact_availability_boundary(self) -> None:
        protocol = inspector.load_protocol(ROOT)
        rows = inspector.load_template(ROOT)

        payload = inspector.build_payload(ROOT, protocol, rows, source_key="direct_source_21")
        row = payload["selected_rows"][0]

        self.assertEqual(row["full_text_status"], "local_full_text_available")
        self.assertEqual(row["full_text_path"], "paper/extracted/paper.txt")
        self.assertTrue((ROOT / row["full_text_path"]).exists())
        self.assertEqual(row["not_extracted_field_count"], len(inspector.NOT_EXTRACTED_FIELDS))
        self.assertIn("do_not_claim_full_reproduction", row["forbidden_use"])

    def test_cli_list_and_json_outputs_are_stable(self) -> None:
        listed = subprocess.run(
            [sys.executable, str(SCRIPT), "--list"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertIn("protocol: direct_benchmark_extraction_v1", listed.stdout)
        self.assertIn('priority_counts: {"P0": 1, "P1": 3, "P2": 7, "P3": 4, "P4": 6}', listed.stdout)
        self.assertIn("direct_source_21 | priority=P0", listed.stdout)

        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--priority", "P2", "--json"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["selected_row_count"], 7)
        self.assertEqual(payload["summary"]["selected_priority_counts"], {"P2": 7})

    def test_cli_rejects_unknown_source_key(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--source-key", "adjacent_source_22"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(completed.returncode, 2)
        self.assertIn("unknown source key", completed.stderr)


if __name__ == "__main__":
    unittest.main()
