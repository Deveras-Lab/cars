#!/usr/bin/env python3
"""Build and certify the Phase 11 reproducibility container on the current host."""

from __future__ import annotations

import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CERTIFICATION = ROOT / "experiments" / "runs" / "phase11_container_build_certification.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE11_CONTAINER_BUILD_CERTIFICATION.md"
DEFAULT_TAG = "graphopt-phase11-repro:phase11-local"
CERTIFICATION_STATUS = "phase11_container_build_certified_holdout_locked"

ARTIFACT_PATHS = {
    "phase11_container_dockerfile": "containers/phase11-reproducibility/Dockerfile",
    "phase11_container_readme": "containers/phase11-reproducibility/README.md",
    "phase11_environment_protocol": "experiments/protocols/phase11_environment_snapshot_v1.json",
    "phase11_environment_report": "docs/PHASE11_ENVIRONMENT_SNAPSHOT.md",
    "phase11_python_lock": "requirements-phase11-lock.txt",
    "certification_builder": "scripts/build_phase11_container_certification.py",
    "certification_validator": "scripts/validate_phase11_container_certification.py",
}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    certification = build_certification(
        generated_on=args.generated_on,
        tag=args.tag,
        skip_build=args.skip_build,
    )
    report = render_report(certification)
    certification["report_sha256"] = _sha256_text(report)
    certification["phase11_container_certification_sha256_without_self"] = _sha256_json_payload(certification)
    if args.json:
        print(json.dumps(certification, indent=2, sort_keys=True))
    if args.dry_run:
        return 0 if certification["status"] == CERTIFICATION_STATUS else 2
    write_outputs(certification, report, certification_path=Path(args.certification), report_path=Path(args.report))
    print(f"wrote {_display(Path(args.certification))}")
    print(f"wrote {_display(Path(args.report))}")
    print(f"phase11 container certification status: {certification['status']}")
    return 0 if certification["status"] == CERTIFICATION_STATUS else 2


def build_certification(*, generated_on: str | None = None, tag: str = DEFAULT_TAG, skip_build: bool = False) -> dict[str, Any]:
    environment = _read_json(ROOT / "experiments" / "protocols" / "phase11_environment_snapshot_v1.json")
    build_command = [
        "docker",
        "build",
        "-f",
        "containers/phase11-reproducibility/Dockerfile",
        "-t",
        tag,
        ".",
    ]
    build_result = _run_command(build_command) if not skip_build else _skipped_command(build_command)
    run_command = ["docker", "run", "--rm", tag]
    run_result = _run_command(run_command) if build_result["return_code"] == 0 else _not_run_command(run_command)
    inspect_result = _run_command(["docker", "image", "inspect", tag]) if build_result["return_code"] == 0 else _not_run_command(["docker", "image", "inspect", tag])
    base_inspect = _run_command(["docker", "image", "inspect", "python:3.14-slim"])
    run_payload = _parse_json(run_result["stdout"]) if run_result["return_code"] == 0 else None
    image_records = _parse_json(inspect_result["stdout"]) if inspect_result["return_code"] == 0 else []
    image_record = image_records[0] if isinstance(image_records, list) and image_records else {}
    ok = (
        build_result["return_code"] == 0
        and run_result["return_code"] == 0
        and isinstance(run_payload, dict)
        and run_payload.get("status") == "ok"
    )
    return {
        "schema_version": "phase11_container_build_certification_v1",
        "date": generated_on or date.today().isoformat(),
        "phase": 11,
        "status": CERTIFICATION_STATUS if ok else "phase11_container_build_not_certified",
        "purpose": "Certify that the Phase 11 reproducibility container builds locally and validates the environment snapshot.",
        "tag": tag,
        "build_policy": {
            "offline_default_path": True,
            "upgrade_pip": False,
            "install_phase11_lock": False,
            "lock_install_tested": False,
            "lock_install_note": (
                "The complete current-host lock is recorded separately and contains "
                f"{environment['python_lockfile']['non_portable_entry_count']} non-portable entry."
            ),
        },
        "final_holdout_policy": {
            "locked": True,
            "execution_allowed": False,
            "performance_inspection_allowed": False,
            "unlock_allowed_by_this_certification": False,
            "status": "locked_unexecuted_uninspected",
        },
        "environment_snapshot": {
            "status": environment["phase11_environment_status"],
            "lock_package_count": environment["python_lockfile"]["package_count"],
            "non_portable_lock_entry_count": environment["python_lockfile"]["non_portable_entry_count"],
            "protocol": "experiments/protocols/phase11_environment_snapshot_v1.json",
        },
        "docker_image": {
            "id": image_record.get("Id"),
            "repo_tags": image_record.get("RepoTags", []),
            "repo_digests": image_record.get("RepoDigests", []),
            "created": image_record.get("Created"),
            "architecture": image_record.get("Architecture"),
            "os": image_record.get("Os"),
            "size": image_record.get("Size"),
        },
        "base_image": {
            "tag": "python:3.14-slim",
            "inspect_return_code": base_inspect["return_code"],
            "stdout_sha256": _sha256_text(base_inspect["stdout"]),
        },
        "commands": {
            "build": build_result,
            "run_validator": run_result,
            "inspect_image": inspect_result,
        },
        "run_validator_payload": run_payload,
        "anti_claims": [
            "This certification does not execute or inspect the final holdout.",
            "This certification does not authorize final-holdout execution.",
            "This certification does not prove the complete host-specific lock installs in the container.",
            "This certification does not verify historical GLPK 4.55 source tarball provenance.",
        ],
        "artifact_checksums": _artifact_checksums(ARTIFACT_PATHS),
        "outputs_after_execution": {
            "certification": _display(DEFAULT_CERTIFICATION),
            "report": _display(DEFAULT_REPORT),
        },
    }


def render_report(certification: dict[str, Any]) -> str:
    lines = [
        "# Phase 11 Container Build Certification",
        "",
        f"Generated: {certification['date']}",
        "",
        "## Scope and Anti-Claims",
        "",
        "This report records a current-host Docker build and container-run validation for the Phase 11 "
        "reproducibility container. The final holdout remains locked, unexecuted, and uninspected.",
        "",
    ]
    lines.extend(f"- {claim}" for claim in certification["anti_claims"])
    lines.extend(
        [
            "",
            "## Build Result",
            "",
            f"- Certification status: `{certification['status']}`.",
            f"- Image tag: `{certification['tag']}`.",
            f"- Build return code: `{certification['commands']['build']['return_code']}`.",
            f"- Container validator return code: `{certification['commands']['run_validator']['return_code']}`.",
            f"- Environment snapshot status: `{certification['environment_snapshot']['status']}`.",
            f"- Lock package count: `{certification['environment_snapshot']['lock_package_count']}`.",
            f"- Non-portable lock entries: `{certification['environment_snapshot']['non_portable_lock_entry_count']}`.",
            "",
            "## Image Metadata",
            "",
            f"- Image id: `{certification['docker_image']['id']}`.",
            f"- Architecture: `{certification['docker_image']['architecture']}`.",
            f"- OS: `{certification['docker_image']['os']}`.",
            f"- Size: `{certification['docker_image']['size']}`.",
            "",
            "## Holdout Lock",
            "",
            "- Final-holdout execution allowed: `false`.",
            "- Final-holdout performance inspection allowed: `false`.",
            "- This certification cannot unlock the final holdout.",
            "",
        ]
    )
    return "\n".join(lines)


def write_outputs(certification: dict[str, Any], report: str, *, certification_path: Path, report_path: Path) -> None:
    certification_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")
    with certification_path.open("w", encoding="utf-8") as handle:
        json.dump(certification, handle, indent=2, sort_keys=True)
        handle.write("\n")


def _run_command(argv: list[str]) -> dict[str, Any]:
    completed = subprocess.run(argv, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    return {
        "argv": argv,
        "display": " ".join(argv),
        "return_code": completed.returncode,
        "stdout_tail": _tail(completed.stdout),
        "stderr_tail": _tail(completed.stderr),
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }


def _skipped_command(argv: list[str]) -> dict[str, Any]:
    return {
        "argv": argv,
        "display": " ".join(argv),
        "return_code": 0,
        "stdout_tail": "skipped by --skip-build\n",
        "stderr_tail": "",
        "stdout": "skipped by --skip-build\n",
        "stderr": "",
    }


def _not_run_command(argv: list[str]) -> dict[str, Any]:
    return {
        "argv": argv,
        "display": " ".join(argv),
        "return_code": None,
        "stdout_tail": "",
        "stderr_tail": "not run because prerequisite command failed\n",
        "stdout": "",
        "stderr": "not run because prerequisite command failed\n",
    }


def _parse_json(text: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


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


def _read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{_display(path)} must contain a JSON object")
    return data


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_json_payload(payload: dict[str, Any]) -> str:
    clone = dict(payload)
    clone.pop("phase11_container_certification_sha256_without_self", None)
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
    parser.add_argument("--tag", default=DEFAULT_TAG)
    parser.add_argument("--certification", default=str(DEFAULT_CERTIFICATION))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--skip-build", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
