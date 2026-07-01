#!/usr/bin/env python3
"""Validate the Phase 8 benchmark protocol and readiness manifests."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase8_benchmark_protocols_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE8_BENCHMARK_PROTOCOLS.md"
DEFAULT_SPLIT_MANIFEST = ROOT / "experiments" / "configs" / "phase8_instance_split_manifest_v1.json"
DEFAULT_CONFIG_MANIFEST = ROOT / "experiments" / "configs" / "phase8_config_manifest_v1.json"
DEFAULT_NONHOLDOUT_RUNNER = ROOT / "scripts" / "run_phase8_nonholdout_benchmark.py"

REQUIRED_FAMILIES = {
    "reproduction",
    "corrected_exact",
    "heuristics",
    "sota",
    "variants",
    "final_holdout",
}
REQUIRED_GLOBAL_COLUMNS = {
    "protocol_label",
    "algorithm",
    "config_label",
    "semantic_profile",
    "evidence_label",
    "analysis_scope",
    "commit_sha",
    "instance_checksum",
    "config_checksum",
    "status",
    "seed",
    "run",
    "work_units_kind",
}
REQUIRED_STATISTICAL_METHODS = {
    "hierarchical_bootstrap_intervals",
    "paired_sign_test",
    "wilcoxon_signed_rank_when_assumptions_allow",
    "holm_multiple_comparison_correction",
    "paired_effect_size",
    "performance_profiles",
    "anytime_curves",
}
FINAL_FAMILIES_REQUIRING_30_RUNS = {"heuristics", "sota", "variants", "final_holdout"}
REQUIRED_CONFIG_GROUPS = {
    "memetic_corrected",
    "grasp_vnd",
    "ils_block",
    "ils_regret",
    "gvns_rvnd_hybrid",
    "phase7_rvnd_vns_ils_2018",
    "phase7_rvnd_vns_ils_2018_source_mapped",
    "phase7_alns_lns_segment_dp",
}


@dataclass(frozen=True)
class Phase8ProtocolResult:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_protocol(
        Path(args.protocol),
        Path(args.report),
        Path(args.split_manifest),
        Path(args.config_manifest),
    )
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase8 protocol/readiness validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
        if result.issue_count > args.max_printed_issues:
            print(f"- ... {result.issue_count - args.max_printed_issues} additional issue(s) omitted")
    return 0 if result.issue_count == 0 else 2


def validate_protocol(
    protocol: Path = DEFAULT_PROTOCOL,
    report: Path = DEFAULT_REPORT,
    split_manifest: Path = DEFAULT_SPLIT_MANIFEST,
    config_manifest: Path = DEFAULT_CONFIG_MANIFEST,
) -> Phase8ProtocolResult:
    issues: list[str] = []
    data = _read_protocol(protocol, issues)
    if data is None:
        return Phase8ProtocolResult(
            len(issues),
            issues,
            {
                "phase8_gate_status": "not_ready",
                "protocol": _display(protocol),
                "report": _display(report),
                "split_manifest": _display(split_manifest),
                "config_manifest": _display(config_manifest),
            },
        )

    split_data = _read_optional_json(split_manifest, "split_manifest", issues)
    config_data = _read_optional_json(config_manifest, "config_manifest", issues)
    families = _families_by_name(data, issues)
    family_names = set(families)
    missing_families = sorted(REQUIRED_FAMILIES - family_names)
    extra_families = sorted(family_names - REQUIRED_FAMILIES)
    if missing_families:
        issues.append(f"benchmark_families: missing required families: {', '.join(missing_families)}")
    if extra_families:
        issues.append(f"benchmark_families: unexpected families: {', '.join(extra_families)}")

    _validate_top_level(data, issues)
    _validate_row_contract(data, issues)
    _validate_statistical_plan(data, issues)
    _validate_families(families, issues)
    _validate_final_holdout(data, families.get("final_holdout"), issues)
    _validate_report(report, issues)
    runner_summary = _validate_nonholdout_runner(DEFAULT_NONHOLDOUT_RUNNER, data, issues)
    split_summary = _validate_split_manifest(split_data, split_manifest, issues)
    config_summary = _validate_config_manifest(config_data, config_manifest, families.get("heuristics", {}), issues)

    passed = not issues
    summary = {
        "completion_status": "phase8_readiness_manifests_ready" if passed else "not_ready",
        "phase8_gate_status": "readiness_manifests_ready_holdout_locked" if passed else "blocked",
        "phase9_gate_status": "blocked_until_phase8_benchmark_execution" if passed else "blocked",
        "protocol": _display(protocol),
        "report": _display(report),
        "nonholdout_runner": runner_summary,
        "split_manifest": split_summary,
        "config_manifest": config_summary,
        "required_families": sorted(REQUIRED_FAMILIES),
        "families": sorted(family_names),
        "holdout_locked": bool(data.get("final_holdout", {}).get("locked")),
        "minimum_runs_per_instance_final": data.get("statistical_plan", {}).get(
            "minimum_runs_per_instance_final"
        ),
        "anti_claims": [
            "This validates the Phase 8 protocol and readiness manifests, not benchmark results.",
            "The final holdout remains locked.",
            "GLPK TIME_LIMIT or ERROR incumbents are not optimality certificates.",
            "Historical euclidean reproduction remains closed under SD-12 Path C.",
        ],
    }
    return Phase8ProtocolResult(len(issues), issues, summary)


def _read_protocol(path: Path, issues: list[str]) -> dict[str, Any] | None:
    if not path.exists():
        issues.append(f"protocol: missing artifact {_display(path)}")
        return None
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        issues.append(f"protocol: invalid JSON at line {exc.lineno}: {exc.msg}")
        return None
    if not isinstance(data, dict):
        issues.append("protocol: root must be a JSON object")
        return None
    return data


def _read_optional_json(path: Path, label: str, issues: list[str]) -> dict[str, Any] | None:
    if not path.exists():
        issues.append(f"{label}: missing artifact {_display(path)}")
        return None
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        issues.append(f"{label}: invalid JSON at line {exc.lineno}: {exc.msg}")
        return None
    if not isinstance(data, dict):
        issues.append(f"{label}: root must be a JSON object")
        return None
    return data


def _validate_top_level(data: dict[str, Any], issues: list[str]) -> None:
    if data.get("protocol_label") != "phase8_benchmark_protocols_v1":
        issues.append("protocol_label: expected phase8_benchmark_protocols_v1")
    if data.get("status") not in {"planned", "active"}:
        issues.append("status: Phase 8 protocol/readiness artifacts must be planned or active, not executed")
    if data.get("work_units_kind") != "solution_cost_calls":
        issues.append("work_units_kind: expected solution_cost_calls at protocol level")
    if not data.get("seed_base"):
        issues.append("seed_base: missing deterministic seed base")
    seed_policy = str(data.get("seed_policy", "")).lower()
    if "paired" not in seed_policy or "same" not in seed_policy:
        issues.append("seed_policy: must require same paired seeds")
    track = data.get("validation_track", {})
    if not isinstance(track, dict):
        issues.append("validation_track: must be an object")
        return
    if track.get("instance_class") != "noneuclidean":
        issues.append("validation_track.instance_class: expected noneuclidean primary track")
    euclidean_status = str(track.get("euclidean_status", "")).lower()
    if "path c" not in euclidean_status or "synthetic" not in euclidean_status:
        issues.append("validation_track.euclidean_status: must preserve SD-12 Path C and synthetic-variant split")
    semantic_policy = str(track.get("semantic_profile_policy", "")).lower()
    for token in ("semantic_profile", "evidence_label", "commit sha", "checksum"):
        if token not in semantic_policy:
            issues.append(f"validation_track.semantic_profile_policy: missing {token!r}")


def _validate_row_contract(data: dict[str, Any], issues: list[str]) -> None:
    contract = data.get("global_row_contract", {})
    if not isinstance(contract, dict):
        issues.append("global_row_contract: must be an object")
        return
    columns = set(_string_values(contract.get("required_columns", [])))
    missing = sorted(REQUIRED_GLOBAL_COLUMNS - columns)
    if missing:
        issues.append(f"global_row_contract.required_columns: missing {', '.join(missing)}")
    if contract.get("provenance_required") is not True:
        issues.append("global_row_contract.provenance_required: expected true")
    if contract.get("append_only_outputs") is not True:
        issues.append("global_row_contract.append_only_outputs: expected true")


def _validate_statistical_plan(data: dict[str, Any], issues: list[str]) -> None:
    plan = data.get("statistical_plan", {})
    if not isinstance(plan, dict):
        issues.append("statistical_plan: must be an object")
        return
    if _as_int(plan.get("minimum_runs_per_instance_final")) < 30:
        issues.append("statistical_plan.minimum_runs_per_instance_final: must be at least 30")
    paired_policy = str(plan.get("paired_seed_policy", "")).lower()
    if "same" not in paired_policy or "seed" not in paired_policy:
        issues.append("statistical_plan.paired_seed_policy: must require same paired seeds")
    methods = set(_string_values(plan.get("required_methods", [])))
    missing_methods = sorted(REQUIRED_STATISTICAL_METHODS - methods)
    if missing_methods:
        issues.append(f"statistical_plan.required_methods: missing {', '.join(missing_methods)}")
    blocking_rule = str(plan.get("blocking_rule", "")).lower()
    for token in ("final_holdout", "frozen"):
        if token not in blocking_rule:
            issues.append(f"statistical_plan.blocking_rule: missing {token!r}")


def _validate_families(families: dict[str, dict[str, Any]], issues: list[str]) -> None:
    for name, family in families.items():
        label = f"benchmark_families[{name}]"
        if not family.get("evidence_label"):
            issues.append(f"{label}.evidence_label: missing")
        if not family.get("analysis_scope"):
            issues.append(f"{label}.analysis_scope: missing")
        if not family.get("claim_scope"):
            issues.append(f"{label}.claim_scope: missing")
        if family.get("row_provenance_required") is not True:
            issues.append(f"{label}.row_provenance_required: expected true")
        semantic_profiles = _string_values(family.get("semantic_profiles", []))
        if not semantic_profiles:
            issues.append(f"{label}.semantic_profiles: missing")
        exact_policy = family.get("exact_reference_policy", {})
        if not isinstance(exact_policy, dict):
            issues.append(f"{label}.exact_reference_policy: must be an object")
        elif "forbidden_claims" not in exact_policy:
            issues.append(f"{label}.exact_reference_policy.forbidden_claims: missing")
        if name in FINAL_FAMILIES_REQUIRING_30_RUNS:
            if _as_int(family.get("minimum_runs_per_instance")) < 30:
                issues.append(f"{label}.minimum_runs_per_instance: must be at least 30")

    reproduction = families.get("reproduction", {})
    reproduction_text = json.dumps(reproduction, sort_keys=True).lower()
    if "path c" not in reproduction_text or "time_limit" not in reproduction_text:
        issues.append("benchmark_families[reproduction]: must preserve Path C and TIME_LIMIT anti-claim")

    variants = families.get("variants", {})
    variants_text = json.dumps(variants, sort_keys=True).lower()
    if "synthetic_euclidean" not in variants_text or "variant" not in variants_text:
        issues.append("benchmark_families[variants]: must label synthetic euclidean as variant evidence")


def _validate_final_holdout(
    data: dict[str, Any],
    family: dict[str, Any] | None,
    issues: list[str],
) -> None:
    holdout = data.get("final_holdout", {})
    if not isinstance(holdout, dict):
        issues.append("final_holdout: must be an object")
        return
    if holdout.get("locked") is not True:
        issues.append("final_holdout.locked: expected true")
    if holdout.get("lock_status") != "locked_until_code_config_metrics_frozen":
        issues.append("final_holdout.lock_status: expected locked_until_code_config_metrics_frozen")
    if _as_int(holdout.get("minimum_runs_per_instance")) < 30:
        issues.append("final_holdout.minimum_runs_per_instance: must be at least 30")
    unlock = set(_string_values(holdout.get("unlock_preconditions", [])))
    required_unlock = {
        "code_frozen",
        "algorithm_configurations_frozen",
        "primary_and_secondary_metrics_frozen",
        "seed_policy_frozen",
        "instance_split_manifest_created",
        "phase8_protocol_validator_passes",
        "reproducibility_hygiene_passes",
    }
    missing_unlock = sorted(required_unlock - unlock)
    if missing_unlock:
        issues.append(f"final_holdout.unlock_preconditions: missing {', '.join(missing_unlock)}")
    forbidden = " ".join(_string_values(holdout.get("forbidden_before_unlock", []))).lower()
    for token in ("running final_holdout", "inspecting final_holdout", "changing algorithm parameters"):
        if token not in forbidden:
            issues.append(f"final_holdout.forbidden_before_unlock: missing {token!r}")
    if family is None:
        return
    if family.get("status") != "locked_until_code_config_metrics_frozen":
        issues.append("benchmark_families[final_holdout].status: expected locked_until_code_config_metrics_frozen")


def _validate_split_manifest(
    data: dict[str, Any] | None,
    path: Path,
    issues: list[str],
) -> dict[str, Any]:
    if data is None:
        return {"exists": False, "path": _display(path)}
    label = "split_manifest"
    if data.get("protocol_label") != "phase8_instance_split_manifest_v1":
        issues.append(f"{label}.protocol_label: expected phase8_instance_split_manifest_v1")
    final_holdout = data.get("final_holdout", {})
    if not isinstance(final_holdout, dict) or final_holdout.get("locked") is not True:
        issues.append(f"{label}.final_holdout.locked: expected true")
    if final_holdout.get("execution_allowed_before_unlock") is not False:
        issues.append(f"{label}.final_holdout.execution_allowed_before_unlock: expected false")
    if final_holdout.get("performance_inspection_allowed_before_unlock") is not False:
        issues.append(f"{label}.final_holdout.performance_inspection_allowed_before_unlock: expected false")
    if _as_int(final_holdout.get("minimum_runs_per_instance_after_unlock")) < 30:
        issues.append(f"{label}.final_holdout.minimum_runs_per_instance_after_unlock: must be at least 30")

    rows = data.get("instances", [])
    if not isinstance(rows, list) or not rows:
        issues.append(f"{label}.instances: must be a non-empty list")
        return {"exists": True, "path": _display(path), "row_count": 0}
    seen: set[str] = set()
    by_track: dict[str, int] = {}
    by_split: dict[str, int] = {}
    exact_available = 0
    final_holdout_count = 0
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            issues.append(f"{label}.instances[{index}]: must be an object")
            continue
        name = str(row.get("instance", "")).strip()
        if not name:
            issues.append(f"{label}.instances[{index}].instance: missing")
            continue
        if name in seen:
            issues.append(f"{label}.instances[{index}].instance: duplicate {name!r}")
        seen.add(name)
        track = str(row.get("benchmark_track", "")).strip()
        split = str(row.get("split", "")).strip()
        by_track[track] = by_track.get(track, 0) + 1
        by_split[split] = by_split.get(split, 0) + 1
        if track == "historical_euclidean":
            issues.append(f"{label}.instances[{index}]: historical euclidean rows must remain excluded")
        if track not in {"historical_noneuclidean", "synthetic_euclidean_variant"}:
            issues.append(f"{label}.instances[{index}].benchmark_track: unexpected {track!r}")
        if split not in {"train", "validation", "final_holdout_locked"}:
            issues.append(f"{label}.instances[{index}].split: unexpected {split!r}")
        if split == "final_holdout_locked":
            final_holdout_count += 1
            if row.get("holdout_locked") is not True:
                issues.append(f"{label}.instances[{index}].holdout_locked: expected true for final holdout")
        elif row.get("holdout_locked") is True:
            issues.append(f"{label}.instances[{index}].holdout_locked: true only allowed for final holdout")
        if row.get("semantic_profile") != "intended_corrected":
            issues.append(f"{label}.instances[{index}].semantic_profile: expected intended_corrected")
        if row.get("returnable_rule") != "all":
            issues.append(f"{label}.instances[{index}].returnable_rule: expected all")
        exact_status = row.get("exact_reference_status")
        if exact_status == "available":
            exact_available += 1
            if row.get("forbidden_exact_gap_claim") is not False:
                issues.append(f"{label}.instances[{index}].forbidden_exact_gap_claim: expected false with exact reference")
        elif exact_status == "unavailable":
            if row.get("forbidden_exact_gap_claim") is not True:
                issues.append(f"{label}.instances[{index}].forbidden_exact_gap_claim: expected true without exact reference")
        else:
            issues.append(f"{label}.instances[{index}].exact_reference_status: unexpected {exact_status!r}")
        local_path = ROOT / str(row.get("path", ""))
        if not local_path.exists():
            issues.append(f"{label}.instances[{index}].path: missing {row.get('path')!r}")
        else:
            actual_sha = _sha256_file(local_path)
            if row.get("instance_sha256") != actual_sha:
                issues.append(f"{label}.instances[{index}].instance_sha256: checksum mismatch for {name}")

    if "historical_noneuclidean" not in by_track:
        issues.append(f"{label}: missing historical_noneuclidean track")
    if "synthetic_euclidean_variant" not in by_track:
        issues.append(f"{label}: missing synthetic_euclidean_variant track")
    if final_holdout_count == 0:
        issues.append(f"{label}: final_holdout_locked split must be non-empty")
    if exact_available < 26:
        issues.append(f"{label}: expected at least 26 exact-reference rows, found {exact_available}")
    return {
        "exists": True,
        "path": _display(path),
        "row_count": len(rows),
        "by_track": dict(sorted(by_track.items())),
        "by_split": dict(sorted(by_split.items())),
        "exact_available_rows": exact_available,
        "final_holdout_locked_rows": final_holdout_count,
    }


def _validate_config_manifest(
    data: dict[str, Any] | None,
    path: Path,
    heuristic_family: dict[str, Any],
    issues: list[str],
) -> dict[str, Any]:
    if data is None:
        return {"exists": False, "path": _display(path)}
    label = "config_manifest"
    if data.get("protocol_label") != "phase8_config_manifest_v1":
        issues.append(f"{label}.protocol_label: expected phase8_config_manifest_v1")
    if _as_int(data.get("runs_per_instance_final")) < 30:
        issues.append(f"{label}.runs_per_instance_final: must be at least 30")
    if data.get("work_units_kind") != "solution_cost_calls":
        issues.append(f"{label}.work_units_kind: expected solution_cost_calls")
    holdout_policy = data.get("final_holdout_policy", {})
    if not isinstance(holdout_policy, dict) or holdout_policy.get("locked") is not True:
        issues.append(f"{label}.final_holdout_policy.locked: expected true")
    if holdout_policy.get("configs_frozen_for_final_holdout") is not False:
        issues.append(f"{label}.final_holdout_policy.configs_frozen_for_final_holdout: expected false until final freeze")

    rows = data.get("configurations", [])
    if not isinstance(rows, list) or not rows:
        issues.append(f"{label}.configurations: must be a non-empty list")
        return {"exists": True, "path": _display(path), "row_count": 0}
    groups: set[str] = set()
    seen_ids: set[str] = set()
    sha_values: set[str] = set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            issues.append(f"{label}.configurations[{index}]: must be an object")
            continue
        config_id = str(row.get("config_id", "")).strip()
        if not config_id:
            issues.append(f"{label}.configurations[{index}].config_id: missing")
        elif config_id in seen_ids:
            issues.append(f"{label}.configurations[{index}].config_id: duplicate {config_id!r}")
        seen_ids.add(config_id)
        group = str(row.get("phase8_candidate_group", "")).strip()
        groups.add(group)
        if row.get("semantic_profile") != "intended_corrected":
            issues.append(f"{label}.configurations[{index}].semantic_profile: expected intended_corrected")
        if row.get("returnable_rule") != "all":
            issues.append(f"{label}.configurations[{index}].returnable_rule: expected all")
        if _as_int(row.get("runs_per_instance_final")) < 30:
            issues.append(f"{label}.configurations[{index}].runs_per_instance_final: must be at least 30")
        if row.get("frozen_for_final_holdout") is not False:
            issues.append(f"{label}.configurations[{index}].frozen_for_final_holdout: expected false until final freeze")
        spec = row.get("config_spec")
        if not isinstance(spec, dict) or not spec:
            issues.append(f"{label}.configurations[{index}].config_spec: must be a non-empty object")
            continue
        actual_sha = _sha256_json(spec)
        declared_sha = str(row.get("config_sha256", ""))
        if declared_sha != actual_sha:
            issues.append(f"{label}.configurations[{index}].config_sha256: checksum mismatch for {config_id}")
        if declared_sha in sha_values:
            issues.append(f"{label}.configurations[{index}].config_sha256: duplicate checksum {declared_sha}")
        sha_values.add(declared_sha)
        for source in _string_values(row.get("source_protocols", [])):
            if not (ROOT / source).exists():
                issues.append(f"{label}.configurations[{index}].source_protocols: missing {source}")
    required_groups = set(_string_values(heuristic_family.get("candidate_config_groups", []))) or REQUIRED_CONFIG_GROUPS
    missing_groups = sorted(required_groups - groups)
    if missing_groups:
        issues.append(f"{label}.configurations: missing candidate groups {', '.join(missing_groups)}")
    return {
        "exists": True,
        "path": _display(path),
        "row_count": len(rows),
        "candidate_groups": sorted(groups),
        "config_freeze_status": data.get("configuration_freeze_status"),
    }


def _validate_report(path: Path, issues: list[str]) -> None:
    if not path.exists():
        issues.append(f"report: missing artifact {_display(path)}")
        return
    text = path.read_text(encoding="utf-8")
    for phrase in (
        "Phase 8 Benchmark Protocols",
        "phase8_benchmark_protocols_v1",
        "final holdout",
        "30 seeds",
        "TIME_LIMIT",
        "Path C",
        "run_phase8_nonholdout_benchmark.py",
    ):
        if phrase not in text:
            issues.append(f"report: missing phrase {phrase!r}")


def _validate_nonholdout_runner(path: Path, data: dict[str, Any], issues: list[str]) -> dict[str, Any]:
    if not path.exists():
        issues.append(f"nonholdout_runner: missing artifact {_display(path)}")
        return {"exists": False, "path": _display(path)}
    text = path.read_text(encoding="utf-8")
    for phrase in (
        "final holdout is locked",
        "commit_sha",
        "instance_checksum",
        "config_checksum",
        "skipped_existing_rows",
        "_append_csv",
        "hierarchical_bootstrap_intervals",
        "paired_sign_tests",
        "performance_profiles",
        "anytime_curves",
    ):
        if phrase not in text:
            issues.append(f"nonholdout_runner: missing phrase {phrase!r}")
    planned = data.get("planned_outputs", {})
    if not isinstance(planned, dict):
        issues.append("planned_outputs: must be an object")
        planned = {}
    required_outputs = {
        "heuristics_plan",
        "heuristics_raw",
        "heuristics_by_instance",
        "heuristics_summary",
        "heuristics_statistics",
        "variants_plan",
        "variants_raw",
        "variants_by_instance",
        "variants_summary",
        "variants_statistics",
    }
    missing_outputs = sorted(required_outputs - set(planned))
    if missing_outputs:
        issues.append(f"planned_outputs: missing {', '.join(missing_outputs)}")
    return {"exists": True, "path": _display(path)}


def _families_by_name(data: dict[str, Any], issues: list[str]) -> dict[str, dict[str, Any]]:
    raw = data.get("benchmark_families", [])
    if not isinstance(raw, list):
        issues.append("benchmark_families: must be a list")
        return {}
    families: dict[str, dict[str, Any]] = {}
    for index, value in enumerate(raw):
        if not isinstance(value, dict):
            issues.append(f"benchmark_families[{index}]: must be an object")
            continue
        name = str(value.get("family", "")).strip()
        if not name:
            issues.append(f"benchmark_families[{index}].family: missing")
            continue
        if name in families:
            issues.append(f"benchmark_families[{index}].family: duplicate {name!r}")
            continue
        families[name] = value
    return families


def _string_values(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, str)]
    return []


def _as_int(value: Any) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value.strip())
        except ValueError:
            return 0
    return 0


def _display(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_json(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(payload).hexdigest()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--split-manifest", default=str(DEFAULT_SPLIT_MANIFEST))
    parser.add_argument("--config-manifest", default=str(DEFAULT_CONFIG_MANIFEST))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
