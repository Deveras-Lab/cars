from __future__ import annotations

import contextlib
import importlib.util
import io
from pathlib import Path
import sys
from unittest import mock
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "finalize_glpk_sweep_artifacts.py"

spec = importlib.util.spec_from_file_location("finalize_glpk_sweep_artifacts", SCRIPT)
assert spec is not None
finalizer = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = finalizer
spec.loader.exec_module(finalizer)


class GLPKSweepFinalizerTests(unittest.TestCase):
    def test_dry_run_prints_manifest_and_comparison_commands(self) -> None:
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            rc = finalizer.main(["--dry-run"])

        text = stdout.getvalue()
        self.assertEqual(rc, 0)
        self.assertIn("scripts/validate_glpk_run_manifest.py", text)
        self.assertIn("scripts/compare_published_results.py", text)
        self.assertIn("phase4_historical_glpk455_10000_gate_report.json", text)
        self.assertIn("phase4_modern_glpk50_10000_gate_report.json", text)
        self.assertIn("solver_track_mismatch,solver_version_mismatch", text)

    def test_refuses_incomplete_status_without_force(self) -> None:
        status = {
            "tracks": [
                {
                    "label": "modern_glpk50_10000",
                    "operational_status": "in_progress",
                    "strict_terminal_task_count": 205,
                    "task_count": 232,
                }
            ]
        }
        stderr = io.StringIO()
        with (
            mock.patch.object(finalizer, "_status_payload", return_value=status),
            mock.patch.object(finalizer, "_finalization_commands", return_value=[["python", "--version"]]),
            contextlib.redirect_stderr(stderr),
        ):
            rc = finalizer.main([])

        self.assertEqual(rc, 3)
        self.assertIn("refusing to finalize incomplete GLPK sweeps", stderr.getvalue())

    def test_force_runs_configured_commands(self) -> None:
        status = {
            "tracks": [
                {
                    "label": "modern_glpk50_10000",
                    "operational_status": "in_progress",
                    "strict_terminal_task_count": 205,
                    "task_count": 232,
                }
            ]
        }
        completed = mock.Mock(returncode=0)
        with (
            mock.patch.object(finalizer, "_status_payload", return_value=status),
            mock.patch.object(finalizer, "_finalization_commands", return_value=[["python", "--version"]]),
            mock.patch.object(finalizer.subprocess, "run", return_value=completed) as run,
        ):
            rc = finalizer.main(["--force"])

        self.assertEqual(rc, 0)
        run.assert_called_once_with(["python", "--version"], cwd=ROOT, check=False)


if __name__ == "__main__":
    unittest.main()
