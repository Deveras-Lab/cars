#!/usr/bin/env python3
"""Build a Phase 11 current-host environment snapshot without unlocking holdout data."""

from __future__ import annotations

import argparse
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_environment_snapshot_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE11_ENVIRONMENT_SNAPSHOT.md"
DEFAULT_LOCK = ROOT / "requirements-phase11-lock.txt"
PROTOCOL_LABEL = "phase11_environment_snapshot_v1"
PHASE11_ENVIRONMENT_STATUS = "phase11_environment_snapshot_validated_holdout_locked"

SOURCE_PATHS = {
    "pyproject": "pyproject.toml",
    "requirements_report": "requirements-report.txt",
    "cargo_lock": "Cargo.lock",
    "glpk_455_container": "containers/glpk-4.55/Dockerfile",
    "phase11_container": "containers/phase11-reproducibility/Dockerfile",
    "phase11_container_readme": "containers/phase11-reproducibility/README.md",
    "environment_builder": "scripts/build_phase11_environment_snapshot.py",
    "environment_validator": "scripts/validate_phase11_environment_snapshot.py",
}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    model = build_environment_model(generated_on=args.generated_on, lock_path=Path(args.lockfile))
    lock_text = render_lockfile(model)
    model["python_lockfile"]["sha256"] = _sha256_text(lock_text)
    report = render_environment_report(model)
    model["report_sha256"] = _sha256_text(report)
    model["phase11_environment_sha256_without_self"] = _sha256_json_payload(model)
    if args.json:
        print(json.dumps(model, indent=2, sort_keys=True))
    if args.dry_run:
        return 0
    write_outputs(
        model,
        report,
        lock_text,
        protocol_path=Path(args.protocol),
        report_path=Path(args.report),
        lock_path=Path(args.lockfile),
    )
    print(f"wrote {_display(Path(args.protocol))}")
    print(f"wrote {_display(Path(args.report))}")
    print(f"wrote {_display(Path(args.lockfile))}")
    return 0


def build_environment_model(*, generated_on: str | None = None, lock_path: Path = DEFAULT_LOCK) -> dict[str, Any]:
    pip_freeze = _run_command([sys.executable, "-m", "pip", "freeze", "--all"])
    freeze_lines = _lock_lines(pip_freeze["stdout"])
    non_portable = [line for line in freeze_lines if _is_non_portable_requirement(line)]
    python_version = _run_command([sys.executable, "--version"])
    pip_version = _run_command([sys.executable, "-m", "pip", "--version"])
    pip_version["available"] = pip_version["return_code"] == 0
    pip_version["path"] = sys.executable
    model: dict[str, Any] = {
        "schema_version": "phase11_environment_snapshot_v1",
        "protocol_label": PROTOCOL_LABEL,
        "date": generated_on or date.today().isoformat(),
        "status": "executed",
        "phase": 11,
        "purpose": (
            "Record the current-host Python, OS, CPU, solver/tool, container-spec, and lockfile evidence "
            "needed to make Phase 11 reproduction more auditable while keeping the final holdout locked."
        ),
        "validation_track": {
            "primary_track": "phase11_current_host_environment_snapshot",
            "instance_class": "environment_metadata_and_dependency_lock",
            "euclidean_status": "not applicable; no benchmark instance execution occurs in this snapshot",
        },
        "work_units_kind": "research_hypothesis_rows",
        "evidence_label": "validated_compatibility",
        "phase11_environment_status": PHASE11_ENVIRONMENT_STATUS,
        "claim_scope": "current-host environment snapshot and lockfile evidence only; no final-holdout execution or approval",
        "python_runtime": {
            "executable": sys.executable,
            "version": sys.version,
            "version_command": python_version,
            "implementation": platform.python_implementation(),
            "compiler": platform.python_compiler(),
            "build": list(platform.python_build()),
        },
        "operating_system": {
            "platform": platform.platform(),
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "os_release": _os_release(),
        },
        "cpu_fingerprint": _cpu_fingerprint(),
        "tool_versions": {
            "pip": pip_version,
            "glpsol": _optional_version("glpsol", "--version"),
            "rustc": _optional_version("rustc", "--version"),
            "cargo": _optional_version("cargo", "--version"),
            "docker": _optional_version("docker", "--version"),
        },
        "python_lockfile": {
            "path": _display(lock_path),
            "generator": "python -m pip freeze --all",
            "package_count": len(freeze_lines),
            "status": "complete_current_environment_freeze",
            "non_portable_entry_count": len(non_portable),
            "non_portable_entries": non_portable,
            "pip_freeze_return_code": pip_freeze["return_code"],
            "pip_freeze_stderr_tail": _tail(pip_freeze["stderr"]),
            "lines": freeze_lines,
        },
        "container_artifacts": {
            "phase11_reproducibility_container": "containers/phase11-reproducibility/Dockerfile",
            "legacy_glpk_455_container": "containers/glpk-4.55/Dockerfile",
            "container_build_validated_by_this_snapshot": False,
            "historical_glpk_tarball_sha_verified_by_this_snapshot": False,
            "note": (
                "Container specifications are versioned evidence. This snapshot does not build images or verify "
                "the GLPK 4.55 tarball hash."
            ),
        },
        "final_holdout_policy": {
            "locked": True,
            "execution_allowed": False,
            "performance_inspection_allowed": False,
            "unlock_allowed_by_this_snapshot": False,
            "status": "locked_unexecuted_uninspected",
        },
        "anti_claims": [
            "This environment snapshot does not execute or inspect the final holdout.",
            "This environment snapshot is not final-holdout execution approval.",
            "This environment snapshot does not verify the historical GLPK 4.55 source tarball hash.",
            "This environment snapshot does not prove that the host-specific Python lock installs on every machine.",
        ],
        "artifact_checksums": _artifact_checksums(SOURCE_PATHS),
        "recommended_commands": [
            "python scripts/build_phase11_environment_snapshot.py --generated-on 2026-06-30",
            "python scripts/validate_phase11_environment_snapshot.py --json",
            "python scripts/validate_reproducibility_hygiene.py --include-csv --json",
        ],
        "outputs_after_execution": {
            "protocol": _display(DEFAULT_PROTOCOL),
            "report": _display(DEFAULT_REPORT),
            "lockfile": _display(DEFAULT_LOCK),
        },
    }
    return model


def render_lockfile(model: dict[str, Any]) -> str:
    lines = [
        "# Phase 11 current-host Python lock snapshot",
        f"# Generated: {model['date']}",
        "# Generator: python -m pip freeze --all",
        "# This is evidence for the current host, not final-holdout execution approval.",
        "",
    ]
    lines.extend(model["python_lockfile"]["lines"])
    lines.append("")
    return "\n".join(lines)


def render_environment_report(model: dict[str, Any]) -> str:
    lock = model["python_lockfile"]
    cpu = model["cpu_fingerprint"]
    lines = [
        "# Phase 11 Environment Snapshot",
        "",
        f"Generated: {model['date']}",
        "",
        "## Scope and Anti-Claims",
        "",
        "This report records a current-host environment snapshot for Phase 11 reproduction. The final holdout "
        "remains locked, unexecuted, and uninspected.",
        "",
    ]
    lines.extend(f"- {claim}" for claim in model["anti_claims"])
    lines.extend(
        [
            "",
            "## Interpreter, OS, and CPU Fingerprint",
            "",
            "| field | value |",
            "|---|---|",
            f"| Python executable | `{model['python_runtime']['executable']}` |",
            f"| Python implementation | `{model['python_runtime']['implementation']}` |",
            f"| Python version | `{model['python_runtime']['version_command']['stdout'].strip()}` |",
            f"| Platform | `{model['operating_system']['platform']}` |",
            f"| Machine | `{model['operating_system']['machine']}` |",
            f"| CPU model | `{cpu['model_name']}` |",
            f"| CPU count | `{cpu['os_cpu_count']}` |",
            f"| CPU fingerprint SHA-256 | `{cpu['fingerprint_sha256']}` |",
            "",
            "## Tool Versions",
            "",
            "| tool | available | version output |",
            "|---|---:|---|",
        ]
    )
    for tool, record in model["tool_versions"].items():
        version = (record.get("stdout") or record.get("stderr") or "").strip().splitlines()
        rendered_version = version[0] if version else ""
        lines.append(f"| `{tool}` | `{str(record['available']).lower()}` | `{rendered_version}` |")
    lines.extend(
        [
            "",
            "## Python Lock Snapshot",
            "",
            f"- Lockfile: `{lock['path']}`.",
            f"- Package lines: `{lock['package_count']}`.",
            f"- Non-portable host-specific entries: `{lock['non_portable_entry_count']}`.",
            f"- Lockfile SHA-256: `{lock['sha256']}`.",
            "",
            "## Container Artifacts",
            "",
            f"- Phase 11 container spec: `{model['container_artifacts']['phase11_reproducibility_container']}`.",
            f"- Legacy GLPK 4.55 container spec: `{model['container_artifacts']['legacy_glpk_455_container']}`.",
            "- Container build validated by this snapshot: `false`.",
            "- Historical GLPK tarball SHA verified by this snapshot: `false`.",
            "",
            "## Holdout Lock",
            "",
            "- Final-holdout execution allowed: `false`.",
            "- Final-holdout performance inspection allowed: `false`.",
            "- This snapshot cannot unlock the final holdout.",
            "",
            "## Validation Commands",
            "",
        ]
    )
    lines.extend(f"- `{command}`" for command in model["recommended_commands"])
    lines.extend(
        [
            "",
            f"Environment status: `{model['phase11_environment_status']}`.",
            "",
        ]
    )
    return "\n".join(lines)


def write_outputs(
    model: dict[str, Any],
    report: str,
    lock_text: str,
    *,
    protocol_path: Path,
    report_path: Path,
    lock_path: Path,
) -> None:
    protocol_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text(lock_text, encoding="utf-8")
    report_path.write_text(report, encoding="utf-8")
    with protocol_path.open("w", encoding="utf-8") as handle:
        json.dump(model, handle, indent=2, sort_keys=True)
        handle.write("\n")


def _cpu_fingerprint() -> dict[str, Any]:
    cpuinfo = _read_cpuinfo()
    model_name = cpuinfo.get("model name") or cpuinfo.get("Processor") or platform.processor() or "unknown"
    vendor_id = cpuinfo.get("vendor_id") or cpuinfo.get("CPU implementer") or "unknown"
    flags = cpuinfo.get("flags") or cpuinfo.get("Features") or ""
    payload = {
        "machine": platform.machine(),
        "processor": platform.processor(),
        "model_name": model_name,
        "vendor_id": vendor_id,
        "os_cpu_count": os.cpu_count(),
        "flags_sha256": _sha256_text(flags),
    }
    payload["fingerprint_sha256"] = _sha256_text(json.dumps(payload, sort_keys=True, separators=(",", ":")))
    return payload


def _read_cpuinfo() -> dict[str, str]:
    path = Path("/proc/cpuinfo")
    if not path.exists():
        return {}
    record: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            if record:
                break
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        record[key.strip()] = value.strip()
    return record


def _os_release() -> dict[str, str]:
    path = Path("/etc/os-release")
    if not path.exists():
        return {}
    data: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        data[key] = value.strip().strip('"')
    return data


def _optional_version(executable: str, *args: str) -> dict[str, Any]:
    resolved = shutil.which(executable)
    if not resolved:
        return {"available": False, "path": None, "argv": [executable, *args], "return_code": None, "stdout": "", "stderr": ""}
    result = _run_command([resolved, *args])
    result["available"] = result["return_code"] == 0
    result["path"] = resolved
    return result


def _run_command(argv: list[str]) -> dict[str, Any]:
    completed = subprocess.run(argv, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    return {
        "argv": argv,
        "return_code": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


def _lock_lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip() and not line.startswith("#")]


def _is_non_portable_requirement(line: str) -> bool:
    return bool(re.search(r"\s@\s(?:file|git)\+?://", line)) or " @ file:///" in line


def _artifact_checksums(paths: dict[str, str]) -> dict[str, dict[str, Any]]:
    checksums: dict[str, dict[str, Any]] = {}
    for name, relative in paths.items():
        path = ROOT / relative
        checksums[name] = {
            "path": relative,
            "exists": path.exists(),
            "sha256": _sha256_file(path) if path.exists() else None,
        }
    return checksums


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_json_payload(payload: dict[str, Any]) -> str:
    clone = dict(payload)
    clone.pop("phase11_environment_sha256_without_self", None)
    serialized = json.dumps(clone, sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


def _sha256_text(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def _tail(text: str, *, limit: int = 4000) -> str:
    if len(text) <= limit:
        return text
    return text[-limit:]


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generated-on", default=None)
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--lockfile", default=str(DEFAULT_LOCK))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
