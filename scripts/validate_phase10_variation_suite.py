#!/usr/bin/env python3
"""Validate Phase 10 generated variation suite artifacts."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase10_variation_suite import REQUIRED_AXES, REQUIRED_SUITES, WITNESS_NAME  # noqa: E402
from graph_optimization.cars import rental_segments, solution_cost, validate_solution  # noqa: E402
from graph_optimization.exact import solve_exact_bruteforce, solve_exact_dp_with_solution  # noqa: E402
from graph_optimization.parser import read_car_file  # noqa: E402
from graph_optimization.variants import with_returnable_cities  # noqa: E402
from validate_phase9_nonholdout_freeze import validate_freeze as validate_phase9_freeze  # noqa: E402


DEFAULT_MANIFEST = ROOT / "data" / "generated" / "phase10_variations" / "phase10_variation_suite_manifest.csv"
DEFAULT_WITNESSES = ROOT / "data" / "generated" / "phase10_variations" / "phase10_exact_witnesses.json"
DEFAULT_WITNESS_CAR = ROOT / "data" / "generated" / "phase10_variations" / f"{WITNESS_NAME}.car"
DEFAULT_SCENARIO_CONFIG = ROOT / "experiments" / "configs" / "phase10_variation_scenarios_v1.json"
DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase10_generated_variation_suite_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE10_GENERATED_VARIATIONS.md"


@dataclass(frozen=True)
class Phase10SuiteValidationResult:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_phase10_suite(
        manifest_path=Path(args.manifest),
        witnesses_path=Path(args.witnesses),
        witness_car_path=Path(args.witness_car),
        scenario_config_path=Path(args.scenario_config),
        protocol_path=Path(args.protocol),
        report_path=Path(args.report),
    )
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase10 variation suite validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
        if result.issue_count > args.max_printed_issues:
            print(f"- ... {result.issue_count - args.max_printed_issues} additional issue(s) omitted")
    return 0 if result.issue_count == 0 else 2


def validate_phase10_suite(
    *,
    manifest_path: Path = DEFAULT_MANIFEST,
    witnesses_path: Path = DEFAULT_WITNESSES,
    witness_car_path: Path = DEFAULT_WITNESS_CAR,
    scenario_config_path: Path = DEFAULT_SCENARIO_CONFIG,
    protocol_path: Path = DEFAULT_PROTOCOL,
    report_path: Path = DEFAULT_REPORT,
) -> Phase10SuiteValidationResult:
    issues: list[str] = []
    phase9 = validate_phase9_freeze(check_code_snapshot=False)
    if phase9.issue_count:
        issues.append(f"phase9 selected-candidate freeze gate failed with {phase9.issue_count} issue(s)")

    manifest = _read_csv(manifest_path, "manifest", issues)
    witnesses = _read_json(witnesses_path, "witnesses", issues)
    scenario_config = _read_json(scenario_config_path, "scenario_config", issues)
    protocol = _read_json(protocol_path, "protocol", issues)
    report = _read_text(report_path, "report", issues)

    if manifest is not None:
        _validate_manifest(manifest, issues)
    if witnesses is not None:
        _validate_witnesses(witnesses, witness_car_path, issues)
    if scenario_config is not None:
        _validate_scenario_config(scenario_config, issues)
    if protocol is not None:
        _validate_protocol(protocol, issues)
    if report is not None:
        _validate_report(report, issues)

    summary = {
        "completion_status": "phase10_variation_suite_validated" if not issues else "not_ready",
        "phase10_gate_status": "generated_variation_suites_ready" if not issues else "blocked",
        "final_holdout_unlocked": False,
        "manifest": _display(manifest_path),
        "witnesses": _display(witnesses_path),
        "scenario_config": _display(scenario_config_path),
        "protocol": _display(protocol_path),
        "report": _display(report_path),
        "manifest_rows": len(manifest or []),
        "suite_count": len({row.get("suite") for row in manifest or []}),
        "axis_count": len({row.get("axis") for row in manifest or []}),
        "anti_claims": [
            "This validates Phase 10 generated variation suite metadata and tiny exact witnesses only.",
            "Historical instances remain source inputs and are not overwritten.",
            "The final holdout remains locked.",
        ],
    }
    return Phase10SuiteValidationResult(len(issues), issues, summary)


def _validate_manifest(rows: list[dict[str, str]], issues: list[str]) -> None:
    if not rows:
        issues.append("manifest: must contain rows")
        return
    suites = {row.get("suite") for row in rows}
    axes = {row.get("axis") for row in rows}
    if suites != set(REQUIRED_SUITES):
        issues.append(f"manifest.suites: expected {sorted(REQUIRED_SUITES)!r}, got {sorted(suites)!r}")
    if axes != set(REQUIRED_AXES):
        issues.append(f"manifest.axes: expected {sorted(REQUIRED_AXES)!r}, got {sorted(axes)!r}")
    required_columns = {
        "schema_version",
        "suite",
        "axis",
        "scenario",
        "scenario_source",
        "instance_path",
        "n_cities",
        "n_cars",
        "seed_base",
        "exact_policy",
        "evidence_label",
        "claim_scope",
    }
    missing_columns = required_columns - set(rows[0])
    if missing_columns:
        issues.append(f"manifest.columns: missing {sorted(missing_columns)!r}")
    for index, row in enumerate(rows, start=2):
        if row.get("schema_version") != "phase10_variation_suite_manifest_v1":
            issues.append(f"manifest line {index}: unexpected schema_version")
        instance_path = row.get("instance_path", "")
        if instance_path.startswith("data/instances/") and "generated" in instance_path:
            issues.append(f"manifest line {index}: generated path must not be under data/instances")
        if not (ROOT / instance_path).exists():
            issues.append(f"manifest line {index}: missing instance path {instance_path}")
        if row.get("suite") in {"medium", "large"} and row.get("exact_policy") == "required":
            issues.append(f"manifest line {index}: medium/large rows must not require exact anchors")
        if "final holdout" not in row.get("claim_scope", "").lower():
            issues.append(f"manifest line {index}: claim_scope must preserve final-holdout boundary")
        if int(row.get("seed_base", "0")) != 20260629:
            issues.append(f"manifest line {index}: seed_base must be 20260629")


def _validate_witnesses(witnesses: dict[str, Any], witness_car_path: Path, issues: list[str]) -> None:
    if witnesses.get("schema_version") != "phase10_exact_witnesses_v1":
        issues.append("witnesses.schema_version: expected phase10_exact_witnesses_v1")
    if not witness_car_path.exists():
        issues.append(f"witness car missing: {_display(witness_car_path)}")
        return

    parsed = read_car_file(witness_car_path, returnable_rule="all").instance
    all_variant = with_returnable_cities(parsed, [1, 2, 3, 4], name_suffix="all_returns")
    odd_variant = with_returnable_cities(parsed, [1, 3], name_suffix="paper_odd")
    all_dp = solve_exact_dp_with_solution(all_variant, max_states=100_000)
    all_bf = solve_exact_bruteforce(all_variant)
    odd_dp = solve_exact_dp_with_solution(odd_variant, max_states=100_000)
    odd_bf = solve_exact_bruteforce(odd_variant)
    if all_dp.cost != all_bf.cost:
        issues.append("witness all-return DP/bruteforce mismatch")
    if odd_dp.cost != odd_bf.cost:
        issues.append("witness paper-odd DP/bruteforce mismatch")
    if all_dp.cost != 23:
        issues.append(f"witness all-return exact cost: expected 23, got {all_dp.cost!r}")
    if odd_dp.cost != 35:
        issues.append(f"witness paper-odd exact cost: expected 35, got {odd_dp.cost!r}")
    if all_dp.solution is None or validate_solution(all_variant, all_dp.solution):
        issues.append("witness all-return solution missing or infeasible")
    elif solution_cost(all_variant, all_dp.solution) != all_dp.cost:
        issues.append("witness all-return solution cost mismatch")
    elif not _has_reused_car_type(all_dp.solution):
        issues.append("witness all-return optimum does not reuse a car type")
    if odd_dp.cost <= all_dp.cost:
        issues.append("witness return-set restriction must increase exact cost")

    reuse = witnesses.get("reuse_same_type_witness", {})
    restriction = witnesses.get("return_set_restriction_witness", {})
    if reuse.get("same_type_reused") is not True:
        issues.append("witnesses.reuse_same_type_witness.same_type_reused: expected true")
    if restriction.get("restriction_alters_optimum") is not True:
        issues.append("witnesses.return_set_restriction_witness.restriction_alters_optimum: expected true")


def _validate_scenario_config(config: dict[str, Any], issues: list[str]) -> None:
    if config.get("schema_version") != "phase10_variation_scenarios_v1":
        issues.append("scenario_config.schema_version: expected phase10_variation_scenarios_v1")
    axes = config.get("axes", {})
    if set(axes) != set(REQUIRED_AXES):
        issues.append(f"scenario_config.axes: expected {sorted(REQUIRED_AXES)!r}")
    for axis, axis_data in axes.items():
        if not axis_data.get("runner"):
            issues.append(f"scenario_config.axes.{axis}.runner: missing")
        if not axis_data.get("scenarios"):
            issues.append(f"scenario_config.axes.{axis}.scenarios: missing")


def _validate_protocol(protocol: dict[str, Any], issues: list[str]) -> None:
    if protocol.get("protocol_label") != "phase10_generated_variation_suite_v1":
        issues.append("protocol.protocol_label: expected phase10_generated_variation_suite_v1")
    if protocol.get("phase") != 10:
        issues.append("protocol.phase: expected 10")
    if protocol.get("status") != "executed":
        issues.append("protocol.status: expected executed")
    if not protocol.get("evidence_label"):
        issues.append("protocol.evidence_label: missing")
    if not protocol.get("work_units_kind"):
        issues.append("protocol.work_units_kind: missing")
    validation_track = protocol.get("validation_track", {})
    if not isinstance(validation_track, dict):
        issues.append("protocol.validation_track: must be an object")
    elif "diagnostic" not in str(validation_track.get("euclidean_status", "")).lower():
        issues.append("protocol.validation_track.euclidean_status: must preserve diagnostic boundary")
    holdout = protocol.get("final_holdout_policy", {})
    if holdout.get("locked") is not True:
        issues.append("protocol.final_holdout_policy.locked: expected true")
    for key in ("execution_allowed", "performance_inspection_allowed", "unlock_allowed_by_this_protocol"):
        if holdout.get(key) is not False:
            issues.append(f"protocol.final_holdout_policy.{key}: expected false")
    if set(protocol.get("suite_names", [])) != set(REQUIRED_SUITES):
        issues.append("protocol.suite_names: missing required suites")
    if set(protocol.get("variation_axes", [])) != set(REQUIRED_AXES):
        issues.append("protocol.variation_axes: missing required axes")
    outputs = protocol.get("outputs_after_execution", {})
    for key, path in outputs.items():
        if key != "report" and not (ROOT / str(path)).exists():
            issues.append(f"protocol.outputs_after_execution.{key}: missing {path}")
    checksums = protocol.get("artifact_checksums", {})
    for name, record in checksums.items():
        path = ROOT / str(record.get("path", ""))
        if not path.exists():
            issues.append(f"protocol.artifact_checksums.{name}: missing path {record.get('path')}")
            continue
        if _sha256_file(path) != record.get("sha256"):
            issues.append(f"protocol.artifact_checksums.{name}: sha256 mismatch")
    if protocol.get("phase10_suite_sha256_without_self") != _sha256_json_payload(
        protocol,
        self_key="phase10_suite_sha256_without_self",
    ):
        issues.append("protocol.phase10_suite_sha256_without_self: mismatch")
    forbidden = " ".join(str(value).lower() for value in protocol.get("forbidden_claims", []))
    for token in ("sbpo", "historical", "final-holdout", "exact gaps"):
        if token not in forbidden:
            issues.append(f"protocol.forbidden_claims: missing {token!r}")


def _validate_report(report: str, issues: list[str]) -> None:
    for section in (
        "Scope and Anti-Claims",
        "Suites",
        "Variation Axes",
        "Exact Witnesses",
        "Outputs",
        "Validation Evidence",
        "Next Steps",
    ):
        if f"## {section}" not in report:
            issues.append(f"report: missing section {section!r}")
    lowered = report.lower()
    for token in ("final holdout remains locked", "same type reused", "restriction alters optimum", "not sbpo"):
        if token not in lowered:
            issues.append(f"report: missing phrase {token!r}")


def _has_reused_car_type(solution: Any) -> bool:
    counts: dict[int, int] = {}
    for segment in rental_segments(solution):
        counts[segment.car] = counts.get(segment.car, 0) + 1
    return any(count >= 2 for count in counts.values())


def _read_json(path: Path, label: str, issues: list[str]) -> dict[str, Any] | None:
    if not path.exists():
        issues.append(f"{label}: missing {_display(path)}")
        return None
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        issues.append(f"{label}: invalid JSON at line {exc.lineno}: {exc.msg}")
        return None
    if not isinstance(data, dict):
        issues.append(f"{label}: expected JSON object")
        return None
    return data


def _read_text(path: Path, label: str, issues: list[str]) -> str | None:
    if not path.exists():
        issues.append(f"{label}: missing {_display(path)}")
        return None
    return path.read_text(encoding="utf-8")


def _read_csv(path: Path, label: str, issues: list[str]) -> list[dict[str, str]] | None:
    if not path.exists():
        issues.append(f"{label}: missing {_display(path)}")
        return None
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_json_payload(payload: dict[str, Any], *, self_key: str) -> str:
    clone = dict(payload)
    clone.pop(self_key, None)
    serialized = json.dumps(clone, sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    parser.add_argument("--witnesses", default=str(DEFAULT_WITNESSES))
    parser.add_argument("--witness-car", default=str(DEFAULT_WITNESS_CAR))
    parser.add_argument("--scenario-config", default=str(DEFAULT_SCENARIO_CONFIG))
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
