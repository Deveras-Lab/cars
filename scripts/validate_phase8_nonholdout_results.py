#!/usr/bin/env python3
"""Validate Phase 8 non-holdout benchmark result artifacts.

This is the result-level counterpart to
``scripts/validate_phase8_benchmark_protocols.py``.  It checks that generated
train/validation artifacts obey the Phase 8 provenance contract and do not
leak final-holdout evidence or exact-gap claims where no exact reference
exists.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SPLIT_MANIFEST = ROOT / "experiments" / "configs" / "phase8_instance_split_manifest_v1.json"
DEFAULT_CONFIG_MANIFEST = ROOT / "experiments" / "configs" / "phase8_config_manifest_v1.json"
DEFAULT_RUNS_DIR = ROOT / "experiments" / "runs"
NON_HOLDOUT_SPLITS = {"train", "validation"}
FAMILY_TO_TRACK = {
    "heuristics": "historical_noneuclidean",
    "variants": "synthetic_euclidean_variant",
}
OFFICIAL_ARTIFACT_PREFIXES = {
    "heuristics": "phase8_corrected_heuristic_benchmark",
    "variants": "phase8_variant_benchmark",
}
RAW_REQUIRED_COLUMNS = {
    "protocol_label",
    "family",
    "split",
    "benchmark_track",
    "algorithm",
    "config_id",
    "config_label",
    "phase8_candidate_group",
    "semantic_profile",
    "returnable_rule",
    "name",
    "class",
    "path",
    "cities",
    "cars",
    "run",
    "seed",
    "best_cost",
    "exact_cost",
    "exact_source",
    "exact_semantic_profile",
    "gap_to_exact_percent",
    "forbidden_exact_gap_claim",
    "status",
    "failure_reason",
    "elapsed_s",
    "time_to_best_s",
    "evaluations",
    "evaluations_to_best",
    "max_evaluations",
    "over_budget",
    "budget_exhausted",
    "iterations_completed",
    "work_units_kind",
    "evidence_label",
    "analysis_scope",
    "commit_sha",
    "instance_checksum",
    "config_checksum",
    "config_spec_json",
}
BY_INSTANCE_REQUIRED_COLUMNS = {
    "protocol_label",
    "family",
    "split",
    "benchmark_track",
    "algorithm",
    "config_id",
    "semantic_profile",
    "returnable_rule",
    "name",
    "runs",
    "max_evaluations",
    "best_cost",
    "mean_cost",
    "exact_cost",
    "exact_match_runs",
    "mean_evaluations",
    "work_units_kind",
    "evidence_label",
    "analysis_scope",
    "commit_sha",
    "instance_checksum",
    "config_checksum",
    "rank_by_best_cost",
}
SUMMARY_REQUIRED_COLUMNS = {
    "protocol_label",
    "family",
    "algorithm",
    "config_id",
    "semantic_profile",
    "returnable_rule",
    "max_evaluations",
    "instances",
    "splits",
    "runs_per_instance",
    "total_runs",
    "mean_run_cost",
    "exact_match_runs",
    "mean_evaluations",
    "work_units_kind",
    "evidence_label",
    "analysis_scope",
    "commit_sha",
    "config_checksum",
}
STATS_REQUIRED_KEYS = {
    "protocol_label",
    "analysis_scope",
    "status",
    "raw_output",
    "raw_output_sha256",
    "split_manifest_sha256",
    "config_manifest_sha256",
    "row_count",
    "ok_row_count",
    "error_row_count",
    "families",
    "splits",
    "benchmark_tracks",
    "final_holdout_rows",
    "exact_gap_rows",
    "configs",
    "budgets",
    "hierarchical_bootstrap_intervals",
    "paired_sign_tests",
    "performance_profiles",
    "anytime_curves",
    "wilcoxon_status",
    "anti_claims",
    "new_row_count",
    "skipped_existing_rows",
}
PAIRWISE_REQUIRED_KEYS = {
    "family",
    "max_evaluations",
    "first_config_id",
    "second_config_id",
    "instances",
    "first_better_instances",
    "second_better_instances",
    "tie_instances",
    "mean_delta_cost_first_minus_second",
    "paired_effect_size_mean_delta_over_abs_second_mean",
    "two_sided_sign_test_p",
    "holm_adjusted_p",
    "holm_reject_0p05",
}


@dataclass(frozen=True)
class ArtifactGroup:
    prefix: Path
    raw: Path
    by_instance: Path
    summary: Path
    statistics: Path


@dataclass(frozen=True)
class Phase8NonHoldoutResult:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_results(
        artifact_prefixes=[Path(value) for value in args.artifact_prefix],
        split_manifest=Path(args.split_manifest),
        config_manifest=Path(args.config_manifest),
    )
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase8 non-holdout result validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
        if result.issue_count > args.max_printed_issues:
            remaining = result.issue_count - args.max_printed_issues
            print(f"- ... {remaining} additional issue(s) omitted")
        coverage = payload.get("nonholdout_coverage", {})
        if isinstance(coverage, dict):
            print(
                "phase8 execution coverage "
                f"{coverage.get('execution_status', 'unknown')}: "
                f"{coverage.get('total_covered_raw_row_count', 0)}/"
                f"{coverage.get('total_planned_row_count', 0)} planned raw rows covered"
            )
    return 0 if result.issue_count == 0 else 2


def validate_results(
    *,
    artifact_prefixes: list[Path] | None = None,
    split_manifest: Path = DEFAULT_SPLIT_MANIFEST,
    config_manifest: Path = DEFAULT_CONFIG_MANIFEST,
) -> Phase8NonHoldoutResult:
    issues: list[str] = []
    split_data = _read_json(split_manifest, "split_manifest", issues)
    config_data = _read_json(config_manifest, "config_manifest", issues)
    split_by_name = {
        str(row.get("instance")): row
        for row in (split_data or {}).get("instances", [])
        if isinstance(row, dict)
    }
    config_by_id = {
        str(row.get("config_id")): row
        for row in (config_data or {}).get("configurations", [])
        if isinstance(row, dict)
    }
    prefixes = _normalize_prefixes(artifact_prefixes) if artifact_prefixes else _discover_prefixes()
    if not prefixes:
        issues.append("artifacts: no Phase 8 non-holdout result artifact prefixes found")

    group_summaries = []
    for prefix in prefixes:
        group = _artifact_group(prefix)
        group_summaries.append(
            _validate_group(
                group,
                split_data=split_data,
                config_data=config_data,
                split_by_name=split_by_name,
                config_by_id=config_by_id,
                issues=issues,
            )
        )

    ok_groups = sum(1 for item in group_summaries if item.get("artifact_status") == "present")
    coverage = _build_nonholdout_coverage(group_summaries, split_data, config_data)
    summary = {
        "completion_status": "phase8_nonholdout_results_validated" if not issues else "not_ready",
        "phase8_execution_status": coverage["execution_status"],
        "phase8_gate_status": "nonholdout_results_validated_holdout_locked" if not issues else "blocked",
        "phase9_gate_status": "blocked_until_phase8_benchmark_report_and_freeze" if not issues else "blocked",
        "split_manifest": _display(split_manifest),
        "config_manifest": _display(config_manifest),
        "artifact_groups": group_summaries,
        "artifact_group_count": len(group_summaries),
        "present_artifact_group_count": ok_groups,
        "nonholdout_coverage": coverage,
        "anti_claims": [
            "This validates non-holdout train/validation results only.",
            "The final holdout remains locked.",
            "Rows without exact references must not report exact gaps.",
            "Synthetic euclidean rows are variant evidence, not historical euclidean reproduction.",
            "GLPK TIME_LIMIT or ERROR incumbents are not optimality certificates.",
        ],
    }
    return Phase8NonHoldoutResult(len(issues), issues, summary)


def _validate_group(
    group: ArtifactGroup,
    *,
    split_data: dict[str, Any] | None,
    config_data: dict[str, Any] | None,
    split_by_name: dict[str, dict[str, Any]],
    config_by_id: dict[str, dict[str, Any]],
    issues: list[str],
) -> dict[str, Any]:
    label = _display(group.prefix)
    missing = [path for path in (group.raw, group.by_instance, group.summary, group.statistics) if not path.exists()]
    if missing:
        for path in missing:
            issues.append(f"{label}: missing artifact {_display(path)}")
        return {"artifact_prefix": label, "artifact_status": "missing", "missing": [_display(path) for path in missing]}

    raw_rows = _read_csv(group.raw, f"{label}.raw", issues)
    by_instance_rows = _read_csv(group.by_instance, f"{label}.by_instance", issues)
    summary_rows = _read_csv(group.summary, f"{label}.summary", issues)
    stats = _read_json(group.statistics, f"{label}.statistics", issues)
    if stats is None:
        stats = {}

    _validate_columns(group.raw, raw_rows, RAW_REQUIRED_COLUMNS, issues)
    _validate_columns(group.by_instance, by_instance_rows, BY_INSTANCE_REQUIRED_COLUMNS, issues)
    _validate_columns(group.summary, summary_rows, SUMMARY_REQUIRED_COLUMNS, issues)
    if not raw_rows:
        issues.append(f"{label}: raw artifact has no rows")

    raw_validation = _validate_raw_rows(group, raw_rows, split_by_name, config_by_id, issues)
    _validate_by_instance_rows(label, raw_rows, by_instance_rows, issues)
    _validate_summary_rows(label, raw_rows, summary_rows, issues)
    _validate_statistics(group, raw_rows, stats, split_data, config_data, issues)

    return {
        "artifact_prefix": label,
        "artifact_status": "present",
        "raw": _display(group.raw),
        "by_instance": _display(group.by_instance),
        "summary": _display(group.summary),
        "statistics": _display(group.statistics),
        "raw_rows": len(raw_rows),
        "ok_rows": sum(1 for row in raw_rows if row.get("status") == "ok"),
        "families": sorted({row.get("family", "") for row in raw_rows if row.get("family", "")}),
        "splits": sorted({row.get("split", "") for row in raw_rows if row.get("split", "")}),
        "configs": sorted({row.get("config_id", "") for row in raw_rows if row.get("config_id", "")}),
        "budgets": sorted(raw_validation["budgets"]),
        "instances": sorted({row.get("name", "") for row in raw_rows if row.get("name", "")}),
        "exact_gap_rows": raw_validation["exact_gap_rows"],
        "final_holdout_rows": raw_validation["final_holdout_rows"],
    }


def _build_nonholdout_coverage(
    group_summaries: list[dict[str, Any]],
    split_data: dict[str, Any] | None,
    config_data: dict[str, Any] | None,
) -> dict[str, Any]:
    if split_data is None or config_data is None:
        return {
            "execution_status": "coverage_unavailable",
            "reason": "split or config manifest could not be read",
            "families": {},
            "total_planned_row_count": 0,
            "total_covered_raw_row_count": 0,
            "total_ok_row_count": 0,
            "total_pending_row_count": 0,
            "total_unexpected_extra_row_count": 0,
        }

    configurations = [
        row for row in config_data.get("configurations", [])
        if isinstance(row, dict) and row.get("config_id")
    ]
    root_budgets = _int_list(config_data.get("budget_grid"))
    root_runs = _int_or_none(config_data.get("runs_per_instance_final")) or 0
    official_groups = _official_groups_by_family(group_summaries)

    families = {}
    total_planned = 0
    total_covered = 0
    total_ok = 0
    total_pending = 0
    total_extra = 0
    for family, track in FAMILY_TO_TRACK.items():
        instance_names = _eligible_nonholdout_instance_names(split_data, family, track)
        config_ids = sorted(str(row.get("config_id")) for row in configurations)
        budget_values = sorted(
            {
                budget
                for config in configurations
                for budget in _plan_budgets(config, root_budgets)
            }
        )
        run_values = sorted({_plan_runs(config, root_runs) for config in configurations})
        plan_units_per_instance = sum(
            len(_plan_budgets(config, root_budgets)) * _plan_runs(config, root_runs)
            for config in configurations
        )
        planned = len(instance_names) * plan_units_per_instance

        group = official_groups.get(family)
        covered = _int_or_none((group or {}).get("raw_rows")) or 0
        ok_rows = _int_or_none((group or {}).get("ok_rows")) or 0
        covered_instances = sorted(str(value) for value in (group or {}).get("instances", []))
        covered_configs = sorted(str(value) for value in (group or {}).get("configs", []))
        covered_budgets = [
            value for value in (_int_or_none(value) for value in (group or {}).get("budgets", []))
            if value is not None
        ]
        covered_budgets = sorted(covered_budgets)
        pending = max(0, planned - covered)
        extra = max(0, covered - planned)

        families[family] = {
            "official_artifact_prefix": OFFICIAL_ARTIFACT_PREFIXES[family],
            "official_artifact_present": group is not None,
            "benchmark_track": track,
            "planned_instance_count": len(instance_names),
            "covered_instance_count": len(set(covered_instances)),
            "missing_instance_count": len(set(instance_names) - set(covered_instances)),
            "planned_config_count": len(config_ids),
            "covered_config_count": len(set(covered_configs)),
            "planned_budget_values": budget_values,
            "covered_budget_values": covered_budgets,
            "runs_per_instance_values": run_values,
            "planned_row_count": planned,
            "covered_raw_row_count": covered,
            "ok_row_count": ok_rows,
            "pending_row_count": pending,
            "unexpected_extra_row_count": extra,
            "coverage_fraction": covered / planned if planned else None,
        }
        total_planned += planned
        total_covered += covered
        total_ok += ok_rows
        total_pending += pending
        total_extra += extra

    execution_status = (
        "complete_nonholdout_execution"
        if total_planned > 0 and total_pending == 0 and total_extra == 0
        else "partial_nonholdout_execution"
    )
    return {
        "execution_status": execution_status,
        "required_official_artifacts": OFFICIAL_ARTIFACT_PREFIXES,
        "families": families,
        "total_planned_row_count": total_planned,
        "total_covered_raw_row_count": total_covered,
        "total_ok_row_count": total_ok,
        "total_pending_row_count": total_pending,
        "total_unexpected_extra_row_count": total_extra,
        "coverage_fraction": total_covered / total_planned if total_planned else None,
    }


def _official_groups_by_family(group_summaries: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    output = {}
    for family, official_prefix in OFFICIAL_ARTIFACT_PREFIXES.items():
        for group in group_summaries:
            if group.get("artifact_status") != "present":
                continue
            if Path(str(group.get("artifact_prefix", ""))).name == official_prefix:
                output[family] = group
                break
    return output


def _eligible_nonholdout_instance_names(
    split_data: dict[str, Any],
    family: str,
    track: str,
) -> list[str]:
    names = []
    for row in split_data.get("instances", []):
        if not isinstance(row, dict):
            continue
        if row.get("split") not in NON_HOLDOUT_SPLITS:
            continue
        if row.get("holdout_locked") is True:
            continue
        if row.get("benchmark_track") != track:
            continue
        if family not in row.get("allowed_phase8_families", []):
            continue
        name = row.get("instance")
        if name:
            names.append(str(name))
    return sorted(names)


def _plan_budgets(config: dict[str, Any], root_budgets: list[int]) -> list[int]:
    budgets = _int_list(config.get("budget_grid"))
    return budgets or root_budgets


def _plan_runs(config: dict[str, Any], root_runs: int) -> int:
    return _int_or_none(config.get("runs_per_instance_final")) or root_runs


def _validate_raw_rows(
    group: ArtifactGroup,
    rows: list[dict[str, str]],
    split_by_name: dict[str, dict[str, Any]],
    config_by_id: dict[str, dict[str, Any]],
    issues: list[str],
) -> dict[str, Any]:
    label = _display(group.prefix)
    seen_keys: set[tuple[str, ...]] = set()
    budgets: set[int] = set()
    exact_gap_rows = 0
    final_holdout_rows = 0
    for index, row in enumerate(rows, start=2):
        prefix = f"{label}.raw:{index}"
        split = row.get("split", "")
        family = row.get("family", "")
        name = row.get("name", "")
        config_id = row.get("config_id", "")
        if split == "final_holdout_locked":
            final_holdout_rows += 1
        if split not in NON_HOLDOUT_SPLITS:
            issues.append(f"{prefix}: split must be train/validation, got {split!r}")
        if family not in FAMILY_TO_TRACK:
            issues.append(f"{prefix}: family must be one of {sorted(FAMILY_TO_TRACK)}, got {family!r}")
        elif row.get("benchmark_track") != FAMILY_TO_TRACK[family]:
            issues.append(
                f"{prefix}: benchmark_track {row.get('benchmark_track')!r} does not match family {family!r}"
            )
        if row.get("semantic_profile") != "intended_corrected":
            issues.append(f"{prefix}: semantic_profile must be intended_corrected")
        if row.get("returnable_rule") != "all":
            issues.append(f"{prefix}: returnable_rule must be all")
        if row.get("work_units_kind") != "solution_cost_calls":
            issues.append(f"{prefix}: work_units_kind must be solution_cost_calls")
        if row.get("protocol_label") != "phase8_benchmark_protocols_v1":
            issues.append(f"{prefix}: protocol_label must be phase8_benchmark_protocols_v1")
        if row.get("commit_sha", "") in {"", "unknown"}:
            issues.append(f"{prefix}: commit_sha is missing or unknown")
        if not row.get("evidence_label"):
            issues.append(f"{prefix}: evidence_label is missing")
        if family == "variants" and "variant" not in row.get("evidence_label", "").lower():
            issues.append(f"{prefix}: variant row evidence_label must identify variant evidence")
        if not row.get("analysis_scope"):
            issues.append(f"{prefix}: analysis_scope is missing")

        key = _raw_key(row)
        if key in seen_keys:
            issues.append(f"{prefix}: duplicate raw run key {key}")
        seen_keys.add(key)

        budget = _int_or_none(row.get("max_evaluations"))
        evaluations = _int_or_none(row.get("evaluations"))
        if budget is None:
            issues.append(f"{prefix}: max_evaluations must be an integer")
        else:
            budgets.add(budget)
        if row.get("status") == "ok":
            _validate_ok_run_fields(prefix, row, budget, evaluations, issues)
        elif row.get("status") == "error":
            if not row.get("failure_reason"):
                issues.append(f"{prefix}: error row must carry failure_reason")
        else:
            issues.append(f"{prefix}: status must be ok or error")

        if row.get("gap_to_exact_percent", ""):
            exact_gap_rows += 1
        _validate_instance_provenance(prefix, row, split_by_name.get(name), issues)
        _validate_config_provenance(prefix, row, config_by_id.get(config_id), issues)
    return {
        "budgets": budgets,
        "exact_gap_rows": exact_gap_rows,
        "final_holdout_rows": final_holdout_rows,
    }


def _validate_ok_run_fields(
    prefix: str,
    row: dict[str, str],
    budget: int | None,
    evaluations: int | None,
    issues: list[str],
) -> None:
    for column in ("best_cost", "elapsed_s", "evaluations"):
        if row.get(column, "") == "":
            issues.append(f"{prefix}: ok row has empty {column}")
    if _float_or_none(row.get("best_cost")) is None:
        issues.append(f"{prefix}: best_cost must be numeric")
    if _float_or_none(row.get("elapsed_s")) is None:
        issues.append(f"{prefix}: elapsed_s must be numeric")
    if evaluations is None:
        issues.append(f"{prefix}: evaluations must be an integer")
    if budget is not None and evaluations is not None:
        expected = evaluations > budget
        actual = _bool_or_none(row.get("over_budget"))
        if actual is None:
            issues.append(f"{prefix}: over_budget must be True or False")
        elif actual != expected:
            issues.append(f"{prefix}: over_budget={actual} but evaluations>{budget} is {expected}")


def _validate_instance_provenance(
    prefix: str,
    row: dict[str, str],
    manifest_row: dict[str, Any] | None,
    issues: list[str],
) -> None:
    if manifest_row is None:
        issues.append(f"{prefix}: instance {row.get('name')!r} not found in split manifest")
        return
    for csv_key, manifest_key in (
        ("split", "split"),
        ("benchmark_track", "benchmark_track"),
        ("class", "class"),
        ("path", "path"),
        ("cities", "n_cities"),
        ("cars", "n_cars"),
        ("semantic_profile", "semantic_profile"),
        ("returnable_rule", "returnable_rule"),
    ):
        csv_value = row.get(csv_key, "")
        manifest_value = manifest_row.get(manifest_key)
        if str(csv_value) != str(manifest_value):
            issues.append(
                f"{prefix}: {csv_key}={csv_value!r} does not match split manifest {manifest_key}={manifest_value!r}"
            )
    if manifest_row.get("holdout_locked") is True:
        issues.append(f"{prefix}: selected instance is holdout_locked in split manifest")
    path = ROOT / str(manifest_row.get("path", ""))
    if not path.exists():
        issues.append(f"{prefix}: instance path does not exist: {_display(path)}")
    else:
        actual_checksum = _sha256_file(path)
        if row.get("instance_checksum") != actual_checksum:
            issues.append(f"{prefix}: instance_checksum does not match file SHA-256")
        if row.get("instance_checksum") != manifest_row.get("instance_sha256"):
            issues.append(f"{prefix}: instance_checksum does not match split manifest")

    exact_status = manifest_row.get("exact_reference_status")
    forbidden = _bool_or_none(row.get("forbidden_exact_gap_claim"))
    if exact_status == "available":
        if forbidden is not False:
            issues.append(f"{prefix}: available exact reference must set forbidden_exact_gap_claim=False")
        if row.get("status") == "ok":
            for column in ("exact_cost", "exact_source", "exact_semantic_profile", "gap_to_exact_percent"):
                if row.get(column, "") == "":
                    issues.append(f"{prefix}: available exact reference has empty {column}")
            if str(row.get("exact_cost", "")) != str(manifest_row.get("exact_reference_cost")):
                issues.append(f"{prefix}: exact_cost does not match split manifest")
            _validate_exact_gap(prefix, row, issues)
    elif exact_status == "unavailable":
        if forbidden is not True:
            issues.append(f"{prefix}: unavailable exact reference must set forbidden_exact_gap_claim=True")
        for column in ("exact_cost", "exact_source", "exact_semantic_profile", "gap_to_exact_percent"):
            if row.get(column, "") != "":
                issues.append(f"{prefix}: unavailable exact reference must leave {column} empty")
    else:
        issues.append(f"{prefix}: unexpected exact_reference_status {exact_status!r}")


def _validate_config_provenance(
    prefix: str,
    row: dict[str, str],
    manifest_row: dict[str, Any] | None,
    issues: list[str],
) -> None:
    if manifest_row is None:
        issues.append(f"{prefix}: config_id {row.get('config_id')!r} not found in config manifest")
        return
    for csv_key, manifest_key in (
        ("algorithm", "algorithm"),
        ("config_label", "config_label"),
        ("phase8_candidate_group", "phase8_candidate_group"),
        ("semantic_profile", "semantic_profile"),
        ("returnable_rule", "returnable_rule"),
    ):
        csv_value = row.get(csv_key, "")
        manifest_value = manifest_row.get(manifest_key)
        if str(csv_value) != str(manifest_value):
            issues.append(
                f"{prefix}: {csv_key}={csv_value!r} does not match config manifest {manifest_key}={manifest_value!r}"
            )
    expected_checksum = manifest_row.get("config_sha256")
    if row.get("config_checksum") != expected_checksum:
        issues.append(f"{prefix}: config_checksum does not match config manifest")
    try:
        spec = json.loads(row.get("config_spec_json", ""))
    except json.JSONDecodeError as exc:
        issues.append(f"{prefix}: config_spec_json invalid JSON: {exc.msg}")
        return
    if spec != manifest_row.get("config_spec"):
        issues.append(f"{prefix}: config_spec_json does not match config manifest config_spec")
    if _sha256_json(spec) != row.get("config_checksum"):
        issues.append(f"{prefix}: config_checksum does not match config_spec_json SHA-256")


def _validate_by_instance_rows(
    label: str,
    raw_rows: list[dict[str, str]],
    rows: list[dict[str, str]],
    issues: list[str],
) -> None:
    ok_rows = [row for row in raw_rows if row.get("status") == "ok"]
    expected = _group_rows(
        ok_rows,
        ("family", "split", "name", "algorithm", "config_id", "max_evaluations", "semantic_profile"),
    )
    actual = {
        (
            row.get("family", ""),
            row.get("split", ""),
            row.get("name", ""),
            row.get("algorithm", ""),
            row.get("config_id", ""),
            row.get("max_evaluations", ""),
            row.get("semantic_profile", ""),
        ): row
        for row in rows
    }
    if len(rows) != len(expected):
        issues.append(f"{label}.by_instance: expected {len(expected)} rows from raw ok rows, found {len(rows)}")
    missing = sorted(set(expected) - set(actual))
    extra = sorted(set(actual) - set(expected))
    for key in missing[:10]:
        issues.append(f"{label}.by_instance: missing grouped row {key}")
    for key in extra[:10]:
        issues.append(f"{label}.by_instance: unexpected grouped row {key}")
    for key, group in expected.items():
        row = actual.get(key)
        if row is None:
            continue
        prefix = f"{label}.by_instance:{key}"
        costs = [_float_or_none(item.get("best_cost")) for item in group]
        costs = [value for value in costs if value is not None]
        if str(row.get("runs", "")) != str(len(group)):
            issues.append(f"{prefix}: runs does not match raw count")
        if costs and not _float_close(row.get("best_cost"), min(costs)):
            issues.append(f"{prefix}: best_cost does not match raw minimum")
        if costs and not _float_close(row.get("mean_cost"), mean(costs)):
            issues.append(f"{prefix}: mean_cost does not match raw mean")
        if str(row.get("exact_match_runs", "")) != str(_exact_match_runs(group)):
            issues.append(f"{prefix}: exact_match_runs does not match raw rows")
        if row.get("rank_by_best_cost", "") == "":
            issues.append(f"{prefix}: rank_by_best_cost is missing")


def _validate_summary_rows(
    label: str,
    raw_rows: list[dict[str, str]],
    rows: list[dict[str, str]],
    issues: list[str],
) -> None:
    ok_rows = [row for row in raw_rows if row.get("status") == "ok"]
    expected = _group_rows(ok_rows, ("family", "algorithm", "config_id", "max_evaluations", "semantic_profile"))
    actual = {
        (
            row.get("family", ""),
            row.get("algorithm", ""),
            row.get("config_id", ""),
            row.get("max_evaluations", ""),
            row.get("semantic_profile", ""),
        ): row
        for row in rows
    }
    if len(rows) != len(expected):
        issues.append(f"{label}.summary: expected {len(expected)} rows from raw ok rows, found {len(rows)}")
    for key in sorted(set(expected) - set(actual))[:10]:
        issues.append(f"{label}.summary: missing grouped row {key}")
    for key in sorted(set(actual) - set(expected))[:10]:
        issues.append(f"{label}.summary: unexpected grouped row {key}")
    for key, group in expected.items():
        row = actual.get(key)
        if row is None:
            continue
        prefix = f"{label}.summary:{key}"
        costs = [_float_or_none(item.get("best_cost")) for item in group]
        costs = [value for value in costs if value is not None]
        if str(row.get("total_runs", "")) != str(len(group)):
            issues.append(f"{prefix}: total_runs does not match raw count")
        if str(row.get("instances", "")) != str(len({item.get("name", "") for item in group})):
            issues.append(f"{prefix}: instances does not match raw rows")
        if row.get("splits", "") != ";".join(sorted({item.get("split", "") for item in group})):
            issues.append(f"{prefix}: splits does not match raw rows")
        if costs and not _float_close(row.get("mean_run_cost"), mean(costs)):
            issues.append(f"{prefix}: mean_run_cost does not match raw mean")
        if str(row.get("exact_match_runs", "")) != str(_exact_match_runs(group)):
            issues.append(f"{prefix}: exact_match_runs does not match raw rows")
    total_summary_runs = sum(_int_or_none(row.get("total_runs")) or 0 for row in rows)
    if total_summary_runs != len(ok_rows):
        issues.append(f"{label}.summary: total_runs sum {total_summary_runs} does not equal ok raw rows {len(ok_rows)}")


def _validate_statistics(
    group: ArtifactGroup,
    raw_rows: list[dict[str, str]],
    stats: dict[str, Any],
    split_data: dict[str, Any] | None,
    config_data: dict[str, Any] | None,
    issues: list[str],
) -> None:
    label = _display(group.prefix)
    missing_keys = sorted(STATS_REQUIRED_KEYS - set(stats))
    if missing_keys:
        issues.append(f"{label}.statistics: missing keys: {', '.join(missing_keys)}")
    ok_rows = [row for row in raw_rows if row.get("status") == "ok"]
    _expect_stat(label, stats, "row_count", len(raw_rows), issues)
    _expect_stat(label, stats, "ok_row_count", len(ok_rows), issues)
    _expect_stat(label, stats, "error_row_count", len(raw_rows) - len(ok_rows), issues)
    _expect_stat(label, stats, "final_holdout_rows", sum(1 for row in raw_rows if row.get("split") == "final_holdout_locked"), issues)
    if stats.get("final_holdout_rows") != 0:
        issues.append(f"{label}.statistics: final_holdout_rows must be 0")
    _expect_stat(label, stats, "exact_gap_rows", sum(1 for row in ok_rows if row.get("gap_to_exact_percent", "") != ""), issues)
    _expect_stat(label, stats, "families", sorted({row.get("family", "") for row in raw_rows}), issues)
    _expect_stat(label, stats, "splits", sorted({row.get("split", "") for row in raw_rows}), issues)
    _expect_stat(label, stats, "benchmark_tracks", sorted({row.get("benchmark_track", "") for row in raw_rows}), issues)
    _expect_stat(label, stats, "configs", sorted({row.get("config_id", "") for row in raw_rows}), issues)
    budgets = sorted({int(row["max_evaluations"]) for row in raw_rows if row.get("max_evaluations", "").isdigit()})
    _expect_stat(label, stats, "budgets", budgets, issues)
    if stats.get("raw_output_sha256") != _sha256_file(group.raw):
        issues.append(f"{label}.statistics: raw_output_sha256 does not match raw artifact")
    if split_data is not None and stats.get("split_manifest_sha256") != _sha256_json(split_data):
        issues.append(f"{label}.statistics: split_manifest_sha256 does not match split manifest")
    if config_data is not None and stats.get("config_manifest_sha256") != _sha256_json(config_data):
        issues.append(f"{label}.statistics: config_manifest_sha256 does not match config manifest")
    if stats.get("analysis_scope") != "phase8_nonholdout_statistics":
        issues.append(f"{label}.statistics: analysis_scope must be phase8_nonholdout_statistics")
    if not isinstance(stats.get("anti_claims"), list) or not _contains_text(stats.get("anti_claims"), "non-holdout"):
        issues.append(f"{label}.statistics: anti_claims must state non-holdout scope")
    for key in ("hierarchical_bootstrap_intervals", "paired_sign_tests", "performance_profiles", "anytime_curves"):
        if not isinstance(stats.get(key), list):
            issues.append(f"{label}.statistics: {key} must be a list")
    if _has_exact_gap_rows(ok_rows) and not stats.get("hierarchical_bootstrap_intervals"):
        issues.append(f"{label}.statistics: exact-gap rows require hierarchical_bootstrap_intervals")
    if _has_exact_gap_rows(ok_rows) and not stats.get("anytime_curves"):
        issues.append(f"{label}.statistics: exact-gap rows require anytime_curves")
    if ok_rows and not stats.get("performance_profiles"):
        issues.append(f"{label}.statistics: ok rows require performance_profiles")
    if _has_pairable_comparison(ok_rows) and not stats.get("paired_sign_tests"):
        issues.append(f"{label}.statistics: pairable configs require paired_sign_tests")
    for index, item in enumerate(stats.get("paired_sign_tests", [])):
        if not isinstance(item, dict):
            issues.append(f"{label}.statistics.paired_sign_tests[{index}]: must be an object")
            continue
        missing_pairwise = sorted(PAIRWISE_REQUIRED_KEYS - set(item))
        if missing_pairwise:
            issues.append(
                f"{label}.statistics.paired_sign_tests[{index}]: missing keys: {', '.join(missing_pairwise)}"
            )
    if str(stats.get("wilcoxon_status", "")).strip() == "":
        issues.append(f"{label}.statistics: wilcoxon_status must be explicit")
    if _int_or_none(stats.get("new_row_count")) is None:
        issues.append(f"{label}.statistics: new_row_count must be an integer")
    if _int_or_none(stats.get("skipped_existing_rows")) is None:
        issues.append(f"{label}.statistics: skipped_existing_rows must be an integer")


def _validate_exact_gap(prefix: str, row: dict[str, str], issues: list[str]) -> None:
    best = _float_or_none(row.get("best_cost"))
    exact = _float_or_none(row.get("exact_cost"))
    gap = _float_or_none(row.get("gap_to_exact_percent"))
    if best is None or exact is None or gap is None:
        return
    if exact == 0:
        issues.append(f"{prefix}: exact_cost must not be zero")
        return
    expected = 100.0 * (best - exact) / exact
    if abs(gap - expected) > 1e-5:
        issues.append(f"{prefix}: gap_to_exact_percent does not match best_cost/exact_cost")
    if gap < -1e-9:
        issues.append(
            f"{prefix}: negative gap_to_exact_percent contradicts the same-semantics exact reference"
        )


def _validate_columns(path: Path, rows: list[dict[str, str]], required: set[str], issues: list[str]) -> None:
    if not rows:
        return
    missing = sorted(required - set(rows[0]))
    if missing:
        issues.append(f"{_display(path)}: missing required columns: {', '.join(missing)}")


def _expect_stat(label: str, stats: dict[str, Any], key: str, expected: Any, issues: list[str]) -> None:
    if key not in stats:
        return
    if stats.get(key) != expected:
        issues.append(f"{label}.statistics: {key}={stats.get(key)!r}, expected {expected!r}")


def _read_json(path: Path, label: str, issues: list[str]) -> dict[str, Any] | None:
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


def _read_csv(path: Path, label: str, issues: list[str]) -> list[dict[str, str]]:
    if not path.exists():
        issues.append(f"{label}: missing artifact {_display(path)}")
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            issues.append(f"{label}: CSV header is missing")
            return []
        return list(reader)


def _discover_prefixes() -> list[Path]:
    if not DEFAULT_RUNS_DIR.exists():
        return []
    prefixes = []
    for raw in sorted(DEFAULT_RUNS_DIR.glob("phase8_*_runs.csv")):
        prefix = raw.with_name(raw.name.removesuffix("_runs.csv"))
        if prefix.name.endswith("_plan"):
            continue
        if _artifact_group(prefix).statistics.exists():
            prefixes.append(prefix)
    return prefixes


def _normalize_prefixes(prefixes: list[Path] | None) -> list[Path]:
    output = []
    for prefix in prefixes or []:
        text = str(prefix)
        if text.endswith("_runs.csv"):
            prefix = Path(text.removesuffix("_runs.csv"))
        output.append(prefix)
    return output


def _artifact_group(prefix: Path) -> ArtifactGroup:
    return ArtifactGroup(
        prefix=prefix,
        raw=Path(f"{prefix}_runs.csv"),
        by_instance=Path(f"{prefix}_by_instance.csv"),
        summary=Path(f"{prefix}_summary.csv"),
        statistics=Path(f"{prefix}_statistics.json"),
    )


def _group_rows(rows: list[dict[str, str]], columns: tuple[str, ...]) -> dict[tuple[str, ...], list[dict[str, str]]]:
    grouped: dict[tuple[str, ...], list[dict[str, str]]] = {}
    for row in rows:
        grouped.setdefault(tuple(row.get(column, "") for column in columns), []).append(row)
    return grouped


def _raw_key(row: dict[str, str]) -> tuple[str, ...]:
    return (
        row.get("family", ""),
        row.get("split", ""),
        row.get("name", ""),
        row.get("config_id", ""),
        row.get("max_evaluations", ""),
        row.get("run", ""),
        row.get("seed", ""),
    )


def _exact_match_runs(rows: list[dict[str, str]]) -> int:
    count = 0
    for row in rows:
        best = _float_or_none(row.get("best_cost"))
        exact = _float_or_none(row.get("exact_cost"))
        if best is not None and exact is not None and best == exact:
            count += 1
    return count


def _has_exact_gap_rows(rows: list[dict[str, str]]) -> bool:
    return any(row.get("gap_to_exact_percent", "") != "" for row in rows)


def _has_pairable_comparison(rows: list[dict[str, str]]) -> bool:
    grouped = _group_rows(rows, ("family", "max_evaluations"))
    for group in grouped.values():
        by_config = {
            row.get("config_id", ""): {item.get("name", "") for item in group if item.get("config_id") == row.get("config_id", "")}
            for row in group
        }
        configs = sorted(by_config)
        for left_index, left in enumerate(configs):
            for right in configs[left_index + 1 :]:
                if by_config[left] & by_config[right]:
                    return True
    return False


def _contains_text(values: Any, needle: str) -> bool:
    return any(needle.lower() in str(value).lower() for value in values or [])


def _float_close(raw: Any, expected: float, tolerance: float = 1e-9) -> bool:
    observed = _float_or_none(raw)
    return observed is not None and abs(observed - expected) <= tolerance


def _float_or_none(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _int_or_none(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _int_list(value: Any) -> list[int]:
    if not isinstance(value, list):
        return []
    output = []
    for item in value:
        parsed = _int_or_none(item)
        if parsed is not None:
            output.append(parsed)
    return output


def _bool_or_none(value: Any) -> bool | None:
    if isinstance(value, bool):
        return value
    lowered = str(value).strip().lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    return None


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_json(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(payload).hexdigest()


def _display(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-prefix", action="append", default=[])
    parser.add_argument("--split-manifest", default=str(DEFAULT_SPLIT_MANIFEST))
    parser.add_argument("--config-manifest", default=str(DEFAULT_CONFIG_MANIFEST))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
