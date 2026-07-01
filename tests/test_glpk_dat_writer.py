from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from scripts.write_glpk_dat import (  # noqa: E402
    CORRECTED,
    PAPER_LITERAL_FAMILY,
    load_normalized_instance,
    mathprog_data,
)


class GLPKDatWriterTests(unittest.TestCase):
    def test_loads_normalized_instance_and_writes_corrected_data_with_provenance(self) -> None:
        instance_path = ROOT / "data" / "normalized" / "euclidean" / "Mauritania10e.json"
        instance, payload = load_normalized_instance(instance_path)

        data = mathprog_data(
            instance,
            root=1,
            model_family=CORRECTED,
            source_path=instance_path,
            normalized_payload=payload,
        )

        self.assertIn("# semantic_profile: intended_corrected", data)
        self.assertIn("# source_semantic_profile: intended_corrected", data)
        self.assertIn("# source_json_sha256:", data)
        self.assertIn("param avail :", data)
        self.assertIn("param returnable :=", data)
        self.assertIn("param d :=", data)
        self.assertIn("param gamma :=", data)

    def test_corrected_data_rejects_nonreturnable_root(self) -> None:
        instance_path = ROOT / "data" / "normalized" / "euclidean" / "Mauritania10e.json"
        instance, _payload = load_normalized_instance(instance_path)

        with self.assertRaisesRegex(ValueError, "root must be returnable"):
            mathprog_data(instance, root=2, model_family=CORRECTED)

    def test_paper_literal_diagnostic_profiles_emit_switches(self) -> None:
        instance_path = ROOT / "data" / "normalized" / "euclidean" / "Mauritania10e.json"
        instance, _payload = load_normalized_instance(instance_path)

        data = mathprog_data(
            instance,
            root=1,
            model_family=PAPER_LITERAL_FAMILY,
            diagnostic_profile="paper_gamma_reversed",
        )

        self.assertIn("# semantic_profile: paper_gamma_reversed", data)
        self.assertIn("param enforce_odd_returns := 0;", data)
        self.assertIn("param gamma_reversed := 1;", data)
        self.assertIn("param allow_single_car := 0;", data)
        self.assertNotIn("param avail :", data)

    def test_cli_writes_data_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output_path = Path(tmp) / "Mauritania10e_root1.dat"
            completed = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "write_glpk_dat.py"),
                    "--instance",
                    str(ROOT / "data" / "normalized" / "euclidean" / "Mauritania10e.json"),
                    "--output",
                    str(output_path),
                    "--root",
                    "1",
                    "--model-family",
                    "corrected",
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("wrote", completed.stdout)
            self.assertIn("# semantic_profile: intended_corrected", output_path.read_text(encoding="utf-8"))

    def test_missing_normalized_field_fails_clearly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_path = Path(tmp) / "bad.json"
            bad_path.write_text(json.dumps({"schema_version": 1}), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "missing required normalized field 'instance_id'"):
                load_normalized_instance(bad_path)


if __name__ == "__main__":
    unittest.main()
