from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class GLPKLegacyContainerTests(unittest.TestCase):
    def test_dockerfile_pins_glpk_455(self) -> None:
        dockerfile = ROOT / "containers" / "glpk-4.55" / "Dockerfile"
        text = dockerfile.read_text(encoding="utf-8")

        self.assertIn("ARG GLPK_VERSION=4.55", text)
        self.assertIn("ENTRYPOINT [\"glpsol\"]", text)
        self.assertIn("GLPK_SHA256", text)

    def test_legacy_runner_dry_run_builds_expected_docker_command(self) -> None:
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            tmp_path = Path(tmp)
            data_path = tmp_path / "toy.dat"
            log_path = tmp_path / "toy.log"
            data_path.write_text("data; end;\n", encoding="utf-8")

            completed = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "run_glpk_legacy.py"),
                    "--model",
                    "models/glpk/paper_literal.mod",
                    "--data",
                    str(data_path.relative_to(ROOT)),
                    "--log",
                    str(log_path.relative_to(ROOT)),
                    "--summary",
                    str((tmp_path / "toy.json").relative_to(ROOT)),
                    "--semantic-profile",
                    "paper_literal",
                    "--dry-run",
                    "--print-command",
                ],
                check=True,
                capture_output=True,
                text=True,
            )

        self.assertIn("docker run", completed.stdout)
        self.assertIn("cars-glpk:4.55", completed.stdout)
        self.assertIn("/workspace/models/glpk/paper_literal.mod", completed.stdout)
        self.assertFalse((tmp_path / "toy.json").exists())

    def test_build_script_help_documents_checksum_argument(self) -> None:
        completed = subprocess.run(
            [str(ROOT / "scripts" / "build_glpk_455_container.sh"), "--help"],
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertIn("--sha256", completed.stdout)
        self.assertIn("GLPK 4.55", completed.stdout)


if __name__ == "__main__":
    unittest.main()
