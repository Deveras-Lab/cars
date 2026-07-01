from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_glpk_legacy.py"

spec = importlib.util.spec_from_file_location("run_glpk_legacy", SCRIPT)
assert spec is not None
legacy = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = legacy
spec.loader.exec_module(legacy)


class LegacyGLPKRunnerTests(unittest.TestCase):
    def test_docker_output_is_streamed_to_log_file(self) -> None:
        with TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            model = workspace / "model.mod"
            data = workspace / "data.dat"
            log = workspace / "legacy.log"
            summary = workspace / "summary.json"
            model.write_text("# model\n", encoding="utf-8")
            data.write_text("data;\n", encoding="utf-8")
            original_popen = legacy.subprocess.Popen

            class FakeStdout:
                def __iter__(self):
                    yield "GLPSOL: GLPK LP/MIP Solver, v4.55\n"
                    self_outer.assertTrue(log.exists())
                    self_outer.assertIn("GLPSOL", log.read_text(encoding="utf-8"))
                    yield "INTEGER OPTIMAL SOLUTION FOUND\n"
                    yield "objective 42\n"

            class FakeProcess:
                stdout = FakeStdout()

                def wait(self) -> int:
                    return 0

            self_outer = self

            def fake_popen(*args, **kwargs):
                self.assertNotIn("capture_output", kwargs)
                self.assertIs(kwargs.get("stderr"), legacy.subprocess.STDOUT)
                return FakeProcess()

            legacy.subprocess.Popen = fake_popen
            try:
                exit_code = legacy.main(
                    [
                        "--workspace",
                        str(workspace),
                        "--model",
                        str(model),
                        "--data",
                        str(data),
                        "--log",
                        str(log),
                        "--summary",
                        str(summary),
                        "--semantic-profile",
                        "paper_literal",
                    ]
                )
            finally:
                legacy.subprocess.Popen = original_popen
            payload = json.loads(summary.read_text(encoding="utf-8"))
            log_text = log.read_text(encoding="utf-8")

        self.assertEqual(exit_code, 0)
        self.assertEqual(payload["status"], "OPTIMAL")
        self.assertEqual(payload["objective"], 42)
        self.assertIn("objective 42", log_text)


if __name__ == "__main__":
    unittest.main()
