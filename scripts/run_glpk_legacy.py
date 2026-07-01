#!/usr/bin/env python3
"""Run a MathProg model through the legacy GLPK 4.55 Docker image."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shlex
import subprocess
import sys
from time import perf_counter


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_IMAGE = "cars-glpk:4.55"
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.glpk import parse_glpk_log  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    model = _resolve(args.model)
    data = _resolve(args.data)
    log = _resolve(args.log)
    summary = _resolve(args.summary) if args.summary is not None else None
    workspace = _resolve(args.workspace)

    _require_inside(workspace, model, "model")
    _require_inside(workspace, data, "data")
    _require_inside(workspace, log, "log")
    if summary is not None:
        _require_inside(workspace, summary, "summary")

    command = _docker_command(
        image=args.image,
        workspace=workspace,
        model=model,
        data=data,
        time_limit_s=args.time_limit_s,
    )
    if args.print_command:
        print(" ".join(shlex.quote(part) for part in command))
    if args.dry_run:
        return 0

    log.parent.mkdir(parents=True, exist_ok=True)
    started = perf_counter()
    with log.open("w", encoding="utf-8") as log_handle:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        assert process.stdout is not None
        for line in process.stdout:
            log_handle.write(line)
            log_handle.flush()
        return_code = process.wait()
    elapsed = perf_counter() - started
    log_text = log.read_text(encoding="utf-8")
    parsed = parse_glpk_log(log_text, return_code=return_code)
    if summary is not None:
        summary.parent.mkdir(parents=True, exist_ok=True)
        summary.write_text(
            json.dumps(
                {
                    "schema_version": "glpk_legacy_summary_v1",
                    "semantic_profile": args.semantic_profile,
                    "model_path": _display(model),
                    "data_path": _display(data),
                    "model_sha256": _sha256_file(model),
                    "data_sha256": _sha256_file(data),
                    "solver_version": parsed.solver_version,
                    "status": parsed.status,
                    "objective": parsed.objective,
                    "best_bound": parsed.best_bound,
                    "gap_percent": parsed.gap_percent,
                    "nodes": parsed.nodes,
                    "wall_time_s": elapsed,
                    "time_limit_s": args.time_limit_s,
                    "return_code": return_code,
                    "log_path": _display(log),
                    "log_sha256": _sha256_file(log),
                    "image": args.image,
                    "command_argv": command,
                },
                indent=2,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )
    print(f"legacy_glpk_return_code={return_code}")
    print(f"legacy_glpk_wall_time_s={elapsed:.6f}")
    print(f"legacy_glpk_log={_display(log)}")
    print(f"legacy_glpk_status={parsed.status}")
    if parsed.objective is not None:
        print(f"legacy_glpk_objective={parsed.objective:.12g}")
    if summary is not None:
        print(f"legacy_glpk_summary={_display(summary)}")
    return return_code


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, help="MathProg model path")
    parser.add_argument("--data", required=True, help="MathProg data path")
    parser.add_argument("--log", required=True, help="Output log path")
    parser.add_argument("--summary", help="Optional JSON summary path")
    parser.add_argument(
        "--semantic-profile",
        default="unknown",
        help="Semantic profile recorded in the optional JSON summary",
    )
    parser.add_argument("--image", default=DEFAULT_IMAGE, help="Docker image tag")
    parser.add_argument("--workspace", default=str(ROOT), help="Workspace mounted at /workspace")
    parser.add_argument("--time-limit-s", type=int)
    parser.add_argument("--print-command", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args(argv)


def _docker_command(
    *,
    image: str,
    workspace: Path,
    model: Path,
    data: Path,
    time_limit_s: int | None,
) -> list[str]:
    command = [
        "docker",
        "run",
        "--rm",
        "-v",
        f"{workspace}:/workspace:ro",
        "-w",
        "/workspace",
        image,
        "--math",
        _container_path(workspace, model),
        "--data",
        _container_path(workspace, data),
    ]
    if time_limit_s is not None:
        if time_limit_s < 1:
            raise ValueError("time-limit-s must be positive")
        command.extend(["--tmlim", str(time_limit_s)])
    return command


def _container_path(workspace: Path, path: Path) -> str:
    return "/workspace/" + path.relative_to(workspace).as_posix()


def _resolve(path: str) -> Path:
    value = Path(path)
    if not value.is_absolute():
        value = ROOT / value
    return value.resolve()


def _require_inside(workspace: Path, path: Path, label: str) -> None:
    try:
        path.relative_to(workspace)
    except ValueError as error:
        raise SystemExit(f"{label} path must be inside workspace: {path}") from error


def _sha256_file(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _display(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
