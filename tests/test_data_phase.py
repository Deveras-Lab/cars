from __future__ import annotations

import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class DataPhaseScriptsTests(unittest.TestCase):
    def test_fetch_carslib_offline_manifest_uses_existing_zip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            manifest = tmp_path / "downloads.csv"
            raw_dir = tmp_path / "raw"
            completed = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "fetch_carslib.py"),
                    "--offline",
                    "--existing-zip",
                    str(ROOT / "data" / "raw" / "Instancias-CaRS.zip"),
                    "--raw-dir",
                    str(raw_dir),
                    "--manifest",
                    str(manifest),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            self.assertIn("wrote", completed.stdout)
            with manifest.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertGreaterEqual(len(rows), 3)
            self.assertEqual(rows[0]["artifact_id"], "Instancias-CaRS.zip")
            self.assertEqual(rows[0]["status"], "ok")
            self.assertTrue((raw_dir / "Instancias-CaRS.zip").exists())

    def test_normalize_instances_writes_historical_58_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            output_dir = tmp_path / "normalized"
            manifest = tmp_path / "historical_58_instances.csv"
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "normalize_instances.py"),
                    "--output-dir",
                    str(output_dir),
                    "--manifest",
                    str(manifest),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            with manifest.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 58)
            self.assertEqual(sum(1 for row in rows if row["class"] == "euclidean"), 29)
            self.assertEqual(sum(1 for row in rows if row["class"] == "noneuclidean"), 29)
            sample = json.loads((output_dir / "euclidean" / "Mauritania10e.json").read_text(encoding="utf-8"))
            self.assertEqual(sample["schema_version"], 1)
            self.assertEqual(sample["semantic_profile"], "intended_corrected")
            self.assertEqual(sample["historical_return_profile"], "original_1_based_odd_city_ids")
            self.assertEqual(sample["return_allowed"][:4], [True, False, True, False])

    def test_instance_profile_summarizes_historical_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            output_dir = tmp_path / "normalized"
            manifest = tmp_path / "historical_58_instances.csv"
            profile = tmp_path / "instance_profile.csv"
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "normalize_instances.py"),
                    "--output-dir",
                    str(output_dir),
                    "--manifest",
                    str(manifest),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "build_instance_profile.py"),
                    "--manifest",
                    str(manifest),
                    "--output",
                    str(profile),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            with profile.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 58)
            self.assertIn("travel_symmetric", rows[0])
            self.assertIn("reuse_potential_proxy", rows[0])


if __name__ == "__main__":
    unittest.main()
