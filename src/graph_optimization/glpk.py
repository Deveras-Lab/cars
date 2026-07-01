"""GLPK/MathProg execution helpers with explicit solver provenance."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import subprocess
from time import perf_counter


@dataclass(frozen=True)
class GLPKRunResult:
    semantic_profile: str
    model_path: str
    data_path: str
    solver_version: str
    status: str
    objective: float | None
    best_bound: float | None
    gap_percent: float | None
    nodes: int | None
    wall_time_s: float
    return_code: int
    log_path: str


@dataclass(frozen=True)
class GLPKParsedLog:
    solver_version: str
    status: str
    objective: float | None
    best_bound: float | None
    gap_percent: float | None
    nodes: int | None


def run_glpk_mathprog(
    *,
    model_path: str | Path,
    data_path: str | Path,
    semantic_profile: str,
    log_path: str | Path,
    glpsol: str = "glpsol",
    time_limit_s: int | None = None,
) -> GLPKRunResult:
    """Run a MathProg model and capture a compact provenance record."""

    model_path = Path(model_path)
    data_path = Path(data_path)
    log_path = Path(log_path)
    command = [glpsol, "--math", str(model_path), "--data", str(data_path)]
    if time_limit_s is not None:
        if time_limit_s < 1:
            raise ValueError("time_limit_s must be positive")
        command.extend(["--tmlim", str(time_limit_s)])

    log_path.parent.mkdir(parents=True, exist_ok=True)
    started = perf_counter()
    with log_path.open("w", encoding="utf-8") as log_handle:
        completed = subprocess.run(
            command,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
    wall_time_s = perf_counter() - started
    log_text = log_path.read_text(encoding="utf-8")
    parsed = parse_glpk_log(
        log_text,
        return_code=completed.returncode,
        solver_version=glpk_version(glpsol),
    )

    return GLPKRunResult(
        semantic_profile=semantic_profile,
        model_path=str(model_path),
        data_path=str(data_path),
        solver_version=parsed.solver_version,
        status=parsed.status,
        objective=parsed.objective,
        best_bound=parsed.best_bound,
        gap_percent=parsed.gap_percent,
        nodes=parsed.nodes,
        wall_time_s=wall_time_s,
        return_code=completed.returncode,
        log_path=str(log_path),
    )


def parse_glpk_log(
    log_text: str,
    *,
    return_code: int = 0,
    solver_version: str | None = None,
) -> GLPKParsedLog:
    """Parse a GLPK log into the common solver-result fields."""

    return GLPKParsedLog(
        solver_version=solver_version or _parse_solver_version(log_text),
        status=_parse_status(log_text, return_code),
        objective=_parse_objective(log_text),
        best_bound=_parse_best_bound(log_text),
        gap_percent=_parse_gap_percent(log_text),
        nodes=_parse_nodes(log_text),
    )


def glpk_version(glpsol: str = "glpsol") -> str:
    completed = subprocess.run([glpsol, "--version"], capture_output=True, text=True, check=True)
    return completed.stdout.splitlines()[0].strip()


def _parse_solver_version(log_text: str) -> str:
    for line in log_text.splitlines():
        if line.startswith("GLPSOL:") or line.startswith("GLPSOL--"):
            return line.strip()
    return "UNKNOWN"


def _parse_status(log_text: str, return_code: int) -> str:
    if "TIME LIMIT EXCEEDED" in log_text:
        return "TIME_LIMIT"
    if "INTEGER OPTIMAL SOLUTION FOUND" in log_text or "OPTIMAL SOLUTION FOUND" in log_text:
        return "OPTIMAL"
    if "PROBLEM HAS NO INTEGER FEASIBLE SOLUTION" in log_text:
        return "INFEASIBLE"
    if "PROBLEM HAS NO FEASIBLE SOLUTION" in log_text:
        return "INFEASIBLE"
    if return_code != 0:
        return "ERROR"
    return "UNKNOWN"


def _parse_objective(log_text: str) -> float | None:
    match = re.search(r"^objective\s+([-+0-9.eE]+)", log_text, re.MULTILINE)
    if match:
        return float(match.group(1))
    matches = re.findall(r"mip\s+=\s+([-+0-9.eE]+)", log_text)
    if matches:
        return float(matches[-1])
    return None


def _parse_best_bound(log_text: str) -> float | None:
    best_bound: float | None = None
    for line in log_text.splitlines():
        mip_empty = re.search(r"mip\s+=\s+([-+0-9.eE]+)\s+>=\s+tree is empty", line)
        if mip_empty:
            best_bound = float(mip_empty.group(1))
            continue
        mip_bound = re.search(r"mip\s+=\s+[-+0-9.eE]+\s+>=\s+([-+0-9.eE]+)", line)
        if mip_bound:
            best_bound = float(mip_bound.group(1))
            continue
        incumbent_bound = re.search(r">>>>>\s+[-+0-9.eE]+\s+>=\s+([-+0-9.eE]+)", line)
        if incumbent_bound:
            best_bound = float(incumbent_bound.group(1))
    return best_bound


def _parse_gap_percent(log_text: str) -> float | None:
    matches = re.findall(r"gap\s*=\s*([0-9.]+)%", log_text)
    if matches:
        return float(matches[-1])
    progress_matches = []
    for line in log_text.splitlines():
        match = re.search(
            r"(?:mip\s+=|>>>>>)\s+[-+0-9.eE]+\s+>=\s+(?:[-+0-9.eE]+|tree is empty)\s+(?:<\s*)?([0-9.]+)%",
            line,
        )
        if match:
            progress_matches.append(match.group(1))
    if progress_matches:
        return float(progress_matches[-1])
    if "INTEGER OPTIMAL SOLUTION FOUND" in log_text:
        return 0.0
    return None


def _parse_nodes(log_text: str) -> int | None:
    """Return GLPK's final printed MIP tree node counter when present."""

    matches = re.findall(r"\((\d+);\s*(\d+)\)", log_text)
    if not matches:
        return None
    _active, total = matches[-1]
    return int(total)
