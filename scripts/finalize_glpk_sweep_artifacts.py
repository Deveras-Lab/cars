#!/usr/bin/env python3
"""Finalize Phase 4 GLPK sweep artifacts after both canonical tracks complete."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shlex
import subprocess
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from report_glpk_sweep_status import TRACKS, summarize_sweep  # noqa: E402


PROFILES = "paper_literal,paper_odd_returns,paper_gamma_reversed,paper_single_car_allowed"
TRACK_ORDER = ("historical", "modern")
TRACK_FINALIZATION = {
    "historical": {
        "solver_track": "glpk_4_55_legacy",
        "comparison": ROOT / "experiments/runs/raw/phase4_historical_glpk455_10000_comparison.csv",
        "gate_report": ROOT / "experiments/runs/raw/phase4_historical_glpk455_10000_gate_report.json",
        "strict_allowed_flags": None,
    },
    "modern": {
        "solver_track": "glpk_5_0_modern",
        "comparison": ROOT / "experiments/runs/raw/phase4_modern_glpk50_10000_comparison.csv",
        "gate_report": ROOT / "experiments/runs/raw/phase4_modern_glpk50_10000_gate_report.json",
        "strict_allowed_flags": "published_status_missing,solver_track_mismatch,solver_version_mismatch",
    },
}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    status_payload = _status_payload()
    commands = _finalization_commands()
    if args.status_json:
        Path(args.status_json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.status_json).write_text(json.dumps(status_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.dry_run:
        _print_commands(commands)
        return 0
    incomplete = [
        summary
        for summary in status_payload["tracks"]
        if summary["operational_status"] != "complete"
    ]
    if incomplete and not args.force:
        for summary in incomplete:
            print(
                f"{summary['label']} is not complete: "
                f"{summary['strict_terminal_task_count']}/{summary['task_count']} strict-terminal tasks",
                file=sys.stderr,
            )
        print("refusing to finalize incomplete GLPK sweeps; use --force only for diagnostics", file=sys.stderr)
        return 3
    executed: list[dict[str, Any]] = []
    for command in commands:
        result = subprocess.run(command, cwd=ROOT, check=False)
        executed.append({"argv": command, "return_code": result.returncode})
        if result.returncode != 0 and not args.continue_on_error:
            _write_execution_report(args.execution_report_json, status_payload, executed)
            return result.returncode
    _write_execution_report(args.execution_report_json, status_payload, executed)
    return 0 if all(row["return_code"] == 0 for row in executed) else 2


def _status_payload() -> dict[str, Any]:
    tracks = [summarize_sweep(**TRACKS[name]) for name in TRACK_ORDER]
    return {
        "schema_version": "glpk_sweep_finalization_status_v1",
        "tracks": tracks,
        "all_tracks_operationally_complete": all(
            summary["operational_status"] == "complete" for summary in tracks
        ),
    }


def _finalization_commands() -> list[list[str]]:
    commands: list[list[str]] = []
    for name in TRACK_ORDER:
        spec = TRACKS[name]
        final = TRACK_FINALIZATION[name]
        commands.append(
            [
                "python",
                "scripts/validate_glpk_run_manifest.py",
                "--plan",
                _rel(spec["plan"]),
                "--events",
                _rel(spec["events"]),
                "--runs",
                _rel(spec["runs"]),
                "--strict-gate",
                "--expected-solver-track",
                final["solver_track"],
                "--expected-time-limit-s",
                "10000",
                "--expected-task-count",
                "232",
                "--expected-instances",
                "58",
                "--expected-profiles",
                PROFILES,
                "--json",
            ]
        )
        compare_command = [
            "python",
            "scripts/compare_published_results.py",
            "--published",
            "data/published/sbpo2025_results.csv",
            "--runs",
            _rel(spec["runs"]),
            "--profiles",
            PROFILES,
            "--strict-gate",
            "--manifest-plan",
            _rel(spec["plan"]),
            "--manifest-events",
            _rel(spec["events"]),
            "--strict-solver-track",
            final["solver_track"],
            "--strict-time-limit-s",
            "10000",
            "--strict-expected-instances",
            "58",
            "--strict-expected-profiles",
            PROFILES,
            "--output",
            _rel(final["comparison"]),
            "--gate-report-json",
            _rel(final["gate_report"]),
        ]
        if final["strict_allowed_flags"]:
            compare_command.extend(["--strict-allowed-flags", final["strict_allowed_flags"]])
        commands.append(compare_command)
    commands.extend(
        [
            ["python", "scripts/validate_phase4_completion.py", "--skip-readiness", "--json"],
            ["python", "scripts/validate_glpk_reproduction_protocol.py", "--json"],
            ["python", "scripts/validate_reproducibility_hygiene.py", "--include-csv", "--json"],
        ]
    )
    return commands


def _write_execution_report(
    path_raw: str | None,
    status_payload: dict[str, Any],
    executed: list[dict[str, Any]],
) -> None:
    if not path_raw:
        return
    path = Path(path_raw)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "glpk_sweep_finalization_execution_v1",
        "status": "passed" if executed and all(row["return_code"] == 0 for row in executed) else "failed",
        "status_before_execution": status_payload,
        "executed_commands": executed,
    }
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _print_commands(commands: list[list[str]]) -> None:
    for command in commands:
        print(" ".join(shlex.quote(part) for part in command))


def _rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Print finalization commands without running them")
    parser.add_argument("--force", action="store_true", help="Run even if the status reporter says a track is incomplete")
    parser.add_argument("--continue-on-error", action="store_true", help="Run all finalization commands even after a failure")
    parser.add_argument("--status-json", help="Optional path for the pre-finalization status JSON")
    parser.add_argument("--execution-report-json", help="Optional path for command execution results")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
