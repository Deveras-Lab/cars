#!/usr/bin/env python3
"""Run Phase 8 train/validation benchmarks from locked manifests.

This runner intentionally refuses final-holdout execution. It is the Phase 8
non-holdout execution layer: it reads the split and config checksum manifests,
executes selected heuristic configs under equal solution-cost-call budgets, and
writes raw, by-instance, summary, and statistics artifacts with provenance.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from hashlib import sha256
import json
from math import comb
from pathlib import Path
import random
from statistics import mean, median
import subprocess
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.grasp_vnd import GRASPVNDConfig, run_grasp_vnd  # noqa: E402
from graph_optimization.ils import (  # noqa: E402
    ILSConfig,
    ils_acceptance_for_mode,
    ils_neighborhoods_for_profile,
    ils_perturbation_profile_for_mode,
    ils_randomizes_neighborhood_order_for_profile,
    run_ils,
)
from graph_optimization.memetic import MemeticConfig, run_memetic  # noqa: E402
from graph_optimization.parser import read_car_file  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase8_benchmark_protocols_v1.json"
DEFAULT_SPLIT_MANIFEST = ROOT / "experiments" / "configs" / "phase8_instance_split_manifest_v1.json"
DEFAULT_CONFIG_MANIFEST = ROOT / "experiments" / "configs" / "phase8_config_manifest_v1.json"
DEFAULT_OUTPUTS = {
    "heuristics": {
        "raw": ROOT / "experiments" / "runs" / "phase8_corrected_heuristic_benchmark_runs.csv",
        "instance": ROOT / "experiments" / "runs" / "phase8_corrected_heuristic_benchmark_by_instance.csv",
        "summary": ROOT / "experiments" / "runs" / "phase8_corrected_heuristic_benchmark_summary.csv",
        "statistics": ROOT / "experiments" / "runs" / "phase8_corrected_heuristic_benchmark_statistics.json",
        "plan": ROOT / "experiments" / "runs" / "phase8_corrected_heuristic_benchmark_plan.csv",
    },
    "variants": {
        "raw": ROOT / "experiments" / "runs" / "phase8_variant_benchmark_runs.csv",
        "instance": ROOT / "experiments" / "runs" / "phase8_variant_benchmark_by_instance.csv",
        "summary": ROOT / "experiments" / "runs" / "phase8_variant_benchmark_summary.csv",
        "statistics": ROOT / "experiments" / "runs" / "phase8_variant_benchmark_statistics.json",
        "plan": ROOT / "experiments" / "runs" / "phase8_variant_benchmark_plan.csv",
    },
}
NON_HOLDOUT_SPLITS = {"train", "validation"}
FAMILY_TO_TRACK = {
    "heuristics": "historical_noneuclidean",
    "variants": "synthetic_euclidean_variant",
}


@dataclass(frozen=True)
class RunPlanRow:
    family: str
    split: str
    benchmark_track: str
    instance: dict[str, Any]
    config: dict[str, Any]
    budget: int
    run: int
    seed: int


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    evidence_label = args.evidence_label or _default_evidence_label(args.family)
    analysis_scope = args.analysis_scope or _default_analysis_scope(args.family)
    protocol = _read_json(Path(args.protocol))
    split_manifest = _read_json(Path(args.split_manifest))
    config_manifest = _read_json(Path(args.config_manifest))
    outputs = _selected_outputs(args)
    plan = build_run_plan(
        protocol,
        split_manifest,
        config_manifest,
        family=args.family,
        splits=args.split,
        budgets=args.budget,
        runs=args.runs,
        config_ids=args.config_id,
        instance_names=args.instance,
        limit_instances=args.limit_instances,
        limit_configs=args.limit_configs,
        limit_budgets=args.limit_budgets,
    )
    if outputs["plan"] is not None:
        existing_raw_rows = _read_csv_if_exists(outputs["raw"])
        existing_keys = {_raw_run_key(row) for row in existing_raw_rows}
        _write_csv(outputs["plan"], [_plan_csv_row(row, existing_keys) for row in plan])
    else:
        existing_raw_rows = _read_csv_if_exists(outputs["raw"])
        existing_keys = {_raw_run_key(row) for row in existing_raw_rows}
    if args.dry_run:
        print(f"phase8 dry-run plan rows: {len(plan)}")
        print(f"instances: {len({row.instance['instance'] for row in plan})}")
        print(f"configs: {len({row.config['config_id'] for row in plan})}")
        print(f"budgets: {','.join(str(value) for value in sorted({row.budget for row in plan}))}")
        print(f"already in raw: {sum(1 for row in plan if _plan_run_key(row) in existing_keys)}")
        return 0

    pending_plan = [row for row in plan if _plan_run_key(row) not in existing_keys]
    raw_rows = execute_run_plan(
        pending_plan,
        protocol_label=protocol["protocol_label"],
        evidence_label=evidence_label,
        analysis_scope=analysis_scope,
        commit_sha=_commit_sha(),
        max_run_wall_time_s=args.max_run_wall_time_s,
    ) if pending_plan else []
    _append_csv(outputs["raw"], raw_rows)
    all_raw_rows = existing_raw_rows + raw_rows
    if not all_raw_rows:
        raise ValueError("no Phase 8 raw rows available after execution")
    by_instance_rows = summarize_by_instance(all_raw_rows)
    summary_rows = summarize_by_config(all_raw_rows)
    _write_csv(outputs["instance"], by_instance_rows)
    _write_csv(outputs["summary"], summary_rows)
    statistics = build_statistics_report(
        all_raw_rows,
        protocol=protocol,
        split_manifest=split_manifest,
        config_manifest=config_manifest,
        raw_output=outputs["raw"],
        bootstrap_samples=args.bootstrap_samples,
        bootstrap_seed=args.bootstrap_seed,
    )
    statistics["new_row_count"] = len(raw_rows)
    statistics["skipped_existing_rows"] = len(plan) - len(pending_plan)
    _write_json(outputs["statistics"], statistics)
    print(f"appended {len(raw_rows)} rows to {_display(outputs['raw'])}")
    print(f"skipped {len(plan) - len(pending_plan)} existing raw rows")
    print(f"wrote {len(by_instance_rows)} by-instance rows to {_display(outputs['instance'])}")
    print(f"wrote {len(summary_rows)} summary rows to {_display(outputs['summary'])}")
    print(f"wrote statistics to {_display(outputs['statistics'])}")
    return 0


def build_run_plan(
    protocol: dict[str, Any],
    split_manifest: dict[str, Any],
    config_manifest: dict[str, Any],
    *,
    family: str,
    splits: list[str],
    budgets: list[int],
    runs: int,
    config_ids: list[str],
    instance_names: list[str],
    limit_instances: int | None,
    limit_configs: int | None,
    limit_budgets: int | None,
) -> list[RunPlanRow]:
    if family not in FAMILY_TO_TRACK:
        raise ValueError("Phase 8 non-holdout runner supports --family heuristics or variants")
    if runs < 1:
        raise ValueError("--runs must be >= 1")
    if not splits:
        splits = ["train", "validation"]
    forbidden_splits = sorted(set(splits) - NON_HOLDOUT_SPLITS)
    if forbidden_splits:
        raise ValueError(
            "final holdout is locked; non-holdout runner accepts only train/validation splits, got "
            + ", ".join(forbidden_splits)
        )
    selected_budgets = budgets or list(config_manifest.get("budget_grid", []))
    if not selected_budgets:
        raise ValueError("no budgets selected")
    if limit_budgets is not None:
        selected_budgets = selected_budgets[:limit_budgets]
    for budget in selected_budgets:
        if budget < 1:
            raise ValueError("budgets must be >= 1")

    track = FAMILY_TO_TRACK[family]
    selected_instances = [
        row
        for row in split_manifest.get("instances", [])
        if row.get("benchmark_track") == track
        and row.get("split") in set(splits)
        and family in set(row.get("allowed_phase8_families", []))
        and row.get("holdout_locked") is not True
    ]
    if instance_names:
        requested = set(instance_names)
        selected_instances = [row for row in selected_instances if row.get("instance") in requested]
    selected_instances.sort(key=lambda row: (row["split"], row["n_cities"], row["instance"]))
    if limit_instances is not None:
        selected_instances = selected_instances[:limit_instances]
    if not selected_instances:
        raise ValueError("no eligible non-holdout instances selected")

    candidate_groups = _candidate_groups_for_family(protocol, family)
    selected_configs = [
        row
        for row in config_manifest.get("configurations", [])
        if row.get("phase8_candidate_group") in candidate_groups
    ]
    if config_ids:
        requested_configs = set(config_ids)
        selected_configs = [row for row in selected_configs if row.get("config_id") in requested_configs]
    selected_configs.sort(key=lambda row: row["config_id"])
    if limit_configs is not None:
        selected_configs = selected_configs[:limit_configs]
    if not selected_configs:
        raise ValueError("no eligible configs selected")

    seed_base = int(protocol.get("seed_base") or config_manifest.get("seed_base") or 0)
    plan: list[RunPlanRow] = []
    for budget in selected_budgets:
        for instance in selected_instances:
            _assert_instance_checksum(instance)
            for config in selected_configs:
                _assert_config_checksum(config)
                for run in range(runs):
                    plan.append(
                        RunPlanRow(
                            family=family,
                            split=instance["split"],
                            benchmark_track=track,
                            instance=instance,
                            config=config,
                            budget=budget,
                            run=run,
                            seed=_seed(seed_base, family, instance["instance"], config["config_id"], budget, run),
                        )
                    )
    return plan


def execute_run_plan(
    plan: list[RunPlanRow],
    *,
    protocol_label: str,
    evidence_label: str,
    analysis_scope: str,
    commit_sha: str,
    max_run_wall_time_s: float | None = None,
) -> list[dict[str, Any]]:
    rows = []
    for item in plan:
        instance_record = item.instance
        config_record = item.config
        parsed = read_car_file(ROOT / instance_record["path"], returnable_rule=instance_record["returnable_rule"])
        instance = parsed.instance
        exact_cost = instance_record.get("exact_reference_cost")
        try:
            result = _run_config(
                instance,
                config_record,
                item.budget,
                item.seed,
                max_run_wall_time_s=max_run_wall_time_s,
            )
            status = "ok"
            failure_reason = ""
            best_cost = result["best_cost"]
            elapsed_s = result["elapsed_s"]
            evaluations = result["evaluations"]
        except Exception as exc:
            status = "error"
            failure_reason = f"{type(exc).__name__}: {exc}"
            best_cost = ""
            elapsed_s = ""
            evaluations = ""
            result = {}
        gap = "" if exact_cost is None or best_cost == "" else _gap(float(best_cost), float(exact_cost))
        rows.append(
            {
                "protocol_label": protocol_label,
                "family": item.family,
                "split": item.split,
                "benchmark_track": item.benchmark_track,
                "algorithm": config_record["algorithm"],
                "config_id": config_record["config_id"],
                "config_label": config_record["config_label"],
                "phase8_candidate_group": config_record["phase8_candidate_group"],
                "semantic_profile": config_record["semantic_profile"],
                "returnable_rule": config_record["returnable_rule"],
                "name": instance_record["instance"],
                "class": instance_record["class"],
                "path": instance_record["path"],
                "cities": instance_record["n_cities"],
                "cars": instance_record["n_cars"],
                "run": item.run,
                "seed": item.seed,
                "best_cost": best_cost,
                "exact_cost": "" if exact_cost is None else exact_cost,
                "exact_source": "" if exact_cost is None else instance_record.get("exact_reference_source", ""),
                "exact_semantic_profile": "" if exact_cost is None else instance_record["semantic_profile"],
                "gap_to_exact_percent": "" if gap == "" else f"{gap:.6f}",
                "forbidden_exact_gap_claim": instance_record["forbidden_exact_gap_claim"],
                "status": status,
                "failure_reason": failure_reason,
                "elapsed_s": "" if elapsed_s == "" else f"{float(elapsed_s):.6f}",
                "time_to_best_s": _format_float(result.get("time_to_best_s", "")),
                "evaluations": evaluations,
                "evaluations_to_best": result.get("evaluations_to_best", ""),
                "max_evaluations": item.budget,
                "over_budget": "" if evaluations == "" else int(evaluations) > item.budget,
                "budget_exhausted": result.get("budget_exhausted", ""),
                "iterations_completed": result.get("iterations_completed", ""),
                "work_units_kind": "solution_cost_calls",
                "evidence_label": evidence_label,
                "analysis_scope": analysis_scope,
                "commit_sha": commit_sha,
                "instance_checksum": instance_record["instance_sha256"],
                "config_checksum": config_record["config_sha256"],
                "config_spec_json": json.dumps(
                    config_record["config_spec"],
                    ensure_ascii=True,
                    sort_keys=True,
                    separators=(",", ":"),
                ),
            }
        )
    if not rows:
        raise ValueError("no Phase 8 rows produced")
    return rows


def summarize_by_instance(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str, str, str, int, str], list[dict[str, Any]]] = {}
    for row in _ok_rows(rows):
        grouped.setdefault(
            (
                row["family"],
                row["split"],
                row["name"],
                row["algorithm"],
                row["config_id"],
                int(row["max_evaluations"]),
                row["semantic_profile"],
            ),
            [],
        ).append(row)
    output = []
    for (_family, _split, _name, _algorithm, _config_id, _budget, _semantic), group in sorted(grouped.items()):
        first = group[0]
        costs = [float(row["best_cost"]) for row in group]
        gaps = _present_floats(group, "gap_to_exact_percent")
        output.append(
            {
                "protocol_label": first["protocol_label"],
                "family": first["family"],
                "split": first["split"],
                "benchmark_track": first["benchmark_track"],
                "algorithm": first["algorithm"],
                "config_id": first["config_id"],
                "config_label": first["config_label"],
                "phase8_candidate_group": first["phase8_candidate_group"],
                "semantic_profile": first["semantic_profile"],
                "returnable_rule": first["returnable_rule"],
                "name": first["name"],
                "class": first["class"],
                "path": first["path"],
                "cities": first["cities"],
                "cars": first["cars"],
                "runs": len(group),
                "max_evaluations": first["max_evaluations"],
                "best_cost": min(costs),
                "mean_cost": mean(costs),
                "median_cost": median(costs),
                "exact_cost": first["exact_cost"],
                "best_gap_to_exact_percent": "" if not gaps else min(gaps),
                "mean_gap_to_exact_percent": "" if not gaps else mean(gaps),
                "median_gap_to_exact_percent": "" if not gaps else median(gaps),
                "exact_match_runs": _exact_match_runs(group),
                "mean_elapsed_s": mean(float(row["elapsed_s"]) for row in group),
                "mean_evaluations": mean(float(row["evaluations"]) for row in group),
                "budget_exhausted_runs": _count_truthy(group, "budget_exhausted"),
                "work_units_kind": first["work_units_kind"],
                "evidence_label": first["evidence_label"],
                "analysis_scope": first["analysis_scope"],
                "commit_sha": first["commit_sha"],
                "instance_checksum": first["instance_checksum"],
                "config_checksum": first["config_checksum"],
            }
        )
    _add_instance_ranks(output)
    return output


def summarize_by_config(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str, int, str], list[dict[str, Any]]] = {}
    for row in _ok_rows(rows):
        grouped.setdefault(
            (
                row["family"],
                row["algorithm"],
                row["config_id"],
                int(row["max_evaluations"]),
                row["semantic_profile"],
            ),
            [],
        ).append(row)
    output = []
    for (_family, _algorithm, _config_id, _budget, _semantic), group in sorted(grouped.items()):
        first = group[0]
        costs = [float(row["best_cost"]) for row in group]
        gaps = _present_floats(group, "gap_to_exact_percent")
        output.append(
            {
                "protocol_label": first["protocol_label"],
                "family": first["family"],
                "algorithm": first["algorithm"],
                "config_id": first["config_id"],
                "config_label": first["config_label"],
                "phase8_candidate_group": first["phase8_candidate_group"],
                "semantic_profile": first["semantic_profile"],
                "returnable_rule": first["returnable_rule"],
                "max_evaluations": first["max_evaluations"],
                "instances": len({row["name"] for row in group}),
                "splits": ";".join(sorted({row["split"] for row in group})),
                "runs_per_instance": _runs_per_instance(group),
                "total_runs": len(group),
                "mean_run_cost": mean(costs),
                "mean_run_gap_to_exact_percent": "" if not gaps else mean(gaps),
                "median_run_gap_to_exact_percent": "" if not gaps else median(gaps),
                "exact_match_runs": _exact_match_runs(group),
                "mean_elapsed_s": mean(float(row["elapsed_s"]) for row in group),
                "mean_evaluations": mean(float(row["evaluations"]) for row in group),
                "budget_exhausted_runs": _count_truthy(group, "budget_exhausted"),
                "work_units_kind": first["work_units_kind"],
                "evidence_label": first["evidence_label"],
                "analysis_scope": first["analysis_scope"],
                "commit_sha": first["commit_sha"],
                "config_checksum": first["config_checksum"],
            }
        )
    return output


def build_statistics_report(
    rows: list[dict[str, Any]],
    *,
    protocol: dict[str, Any],
    split_manifest: dict[str, Any],
    config_manifest: dict[str, Any],
    raw_output: Path,
    bootstrap_samples: int,
    bootstrap_seed: int,
) -> dict[str, Any]:
    ok_rows = _ok_rows(rows)
    pairwise = _pairwise_tests(ok_rows)
    _apply_holm(pairwise)
    return {
        "protocol_label": protocol["protocol_label"],
        "analysis_scope": "phase8_nonholdout_statistics",
        "status": "ok" if ok_rows else "empty",
        "raw_output": _display(raw_output),
        "raw_output_sha256": _sha256_file(raw_output) if raw_output.exists() else "",
        "split_manifest_sha256": _sha256_json(split_manifest),
        "config_manifest_sha256": _sha256_json(config_manifest),
        "row_count": len(rows),
        "ok_row_count": len(ok_rows),
        "error_row_count": len(rows) - len(ok_rows),
        "families": sorted({row["family"] for row in rows}),
        "splits": sorted({row["split"] for row in rows}),
        "benchmark_tracks": sorted({row["benchmark_track"] for row in rows}),
        "final_holdout_rows": sum(1 for row in rows if row["split"] == "final_holdout_locked"),
        "exact_gap_rows": sum(1 for row in ok_rows if row["gap_to_exact_percent"] != ""),
        "configs": sorted({row["config_id"] for row in rows}),
        "budgets": sorted({int(row["max_evaluations"]) for row in rows}),
        "hierarchical_bootstrap_intervals": _bootstrap_gap_intervals(
            ok_rows,
            samples=bootstrap_samples,
            seed=bootstrap_seed,
        ),
        "paired_sign_tests": pairwise,
        "performance_profiles": _performance_profiles(ok_rows),
        "anytime_curves": _anytime_curves(ok_rows),
        "wilcoxon_status": (
            "not_computed_without_scipy; paired exact sign tests, Holm correction, "
            "and paired mean-delta effect sizes are reported"
        ),
        "anti_claims": [
            "This is non-holdout train/validation evidence, not final-holdout evidence.",
            "Rows without exact references do not report exact gaps.",
            "Synthetic euclidean rows are variant evidence, not historical euclidean reproduction.",
        ],
    }


def _run_config(
    instance: Any,
    config_record: dict[str, Any],
    budget: int,
    seed: int,
    *,
    max_run_wall_time_s: float | None = None,
) -> dict[str, Any]:
    spec = config_record["config_spec"]
    algorithm = config_record["algorithm"]
    if algorithm == "memetic":
        result = run_memetic(
            instance,
            seed=seed,
            config=MemeticConfig(
                population_size=int(spec["population_size"]),
                recombination_rate=float(spec.get("recombination_rate", 0.4)),
                elite_rate=float(spec.get("elite_rate", 0.3)),
                iterations=int(spec["iterations"]),
                local_passes=int(spec["local_passes"]),
                max_evaluations=budget,
                max_wall_time_s=max_run_wall_time_s,
            ),
        )
        return {
            "best_cost": result.cost,
            "elapsed_s": result.elapsed_s,
            "time_to_best_s": result.elapsed_s,
            "evaluations": result.evaluations,
            "evaluations_to_best": result.evaluations,
            "iterations_completed": result.iterations_completed,
            "budget_exhausted": result.budget_exhausted,
        }
    if algorithm == "grasp_vnd":
        result = run_grasp_vnd(
            instance,
            seed=seed,
            config=GRASPVNDConfig(
                iterations=int(spec["iterations"]),
                rcl_size=int(spec["rcl_size"]),
                local_search_passes=int(spec["local_passes"]),
                max_evaluations=budget,
                max_wall_time_s=max_run_wall_time_s,
            ),
        )
        return {
            "best_cost": result.cost,
            "elapsed_s": result.elapsed_s,
            "time_to_best_s": result.best_elapsed_s,
            "evaluations": result.evaluations,
            "evaluations_to_best": "",
            "iterations_completed": result.iterations_completed,
            "budget_exhausted": result.budget_exhausted,
        }
    if algorithm in {"ils", "rvnd_vns_ils", "alns_lns"}:
        acceptance, threshold = _parse_acceptance(str(spec.get("acceptance", "improvement")))
        neighborhood_profile = str(spec.get("neighborhood_profile", "default"))
        result = run_ils(
            instance,
            seed=seed,
            config=ILSConfig(
                iterations=int(spec["iterations"]),
                perturbation_strength=int(spec["perturbation_size"]),
                local_search_passes=int(spec["local_passes"]),
                neighborhoods=ils_neighborhoods_for_profile(neighborhood_profile),
                max_evaluations=budget,
                initialization=str(spec.get("initialization", "random")),
                rcl_size=int(spec.get("rcl_size", 2)),
                acceptance=acceptance,
                acceptance_threshold_percent=threshold,
                perturbation_profile=ils_perturbation_profile_for_mode(
                    str(spec.get("perturbation_profile", "default"))
                ),
                max_wall_time_s=max_run_wall_time_s,
                randomize_neighborhood_order=ils_randomizes_neighborhood_order_for_profile(
                    neighborhood_profile
                ),
            ),
        )
        return {
            "best_cost": result.cost,
            "elapsed_s": result.elapsed_s,
            "time_to_best_s": result.best_elapsed_s,
            "evaluations": result.evaluations,
            "evaluations_to_best": "",
            "iterations_completed": result.iterations_completed,
            "budget_exhausted": result.budget_exhausted,
        }
    raise ValueError(f"unsupported Phase 8 algorithm {algorithm!r}")


def _candidate_groups_for_family(protocol: dict[str, Any], family: str) -> set[str]:
    families = {
        row.get("family"): row
        for row in protocol.get("benchmark_families", [])
        if isinstance(row, dict)
    }
    if family == "heuristics":
        return set(families.get("heuristics", {}).get("candidate_config_groups", []))
    if family == "variants":
        return set(families.get("heuristics", {}).get("candidate_config_groups", []))
    return set()


def _parse_acceptance(raw: str) -> tuple[str, float]:
    if ":" not in raw:
        return ils_acceptance_for_mode(raw), 0.0
    mode, value = raw.split(":", 1)
    return ils_acceptance_for_mode(mode), float(value)


def _selected_outputs(args: argparse.Namespace) -> dict[str, Path | None]:
    defaults = DEFAULT_OUTPUTS[args.family]
    return {
        "raw": Path(args.raw_output) if args.raw_output else defaults["raw"],
        "instance": Path(args.instance_output) if args.instance_output else defaults["instance"],
        "summary": Path(args.summary_output) if args.summary_output else defaults["summary"],
        "statistics": Path(args.statistics_output) if args.statistics_output else defaults["statistics"],
        "plan": Path(args.plan_output) if args.plan_output else defaults["plan"],
    }


def _default_evidence_label(family: str) -> str:
    if family == "variants":
        return "new_variant_heuristic_result"
    return "new_heuristic_result"


def _default_analysis_scope(family: str) -> str:
    if family == "variants":
        return "phase8_variant_benchmark"
    return "phase8_corrected_heuristic_benchmark"


def _pairwise_tests(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault((row["family"], int(row["max_evaluations"])), []).append(row)
    output = []
    for (family, budget), group in sorted(grouped.items()):
        config_ids = sorted({row["config_id"] for row in group})
        for left_index, first_config in enumerate(config_ids):
            for second_config in config_ids[left_index + 1 :]:
                first_by_instance = _mean_cost_by_instance(group, first_config)
                second_by_instance = _mean_cost_by_instance(group, second_config)
                names = sorted(set(first_by_instance) & set(second_by_instance))
                deltas = [first_by_instance[name] - second_by_instance[name] for name in names]
                first_better = sum(1 for value in deltas if value < 0)
                second_better = sum(1 for value in deltas if value > 0)
                ties = sum(1 for value in deltas if value == 0)
                non_ties = first_better + second_better
                output.append(
                    {
                        "family": family,
                        "max_evaluations": budget,
                        "first_config_id": first_config,
                        "second_config_id": second_config,
                        "instances": len(names),
                        "first_better_instances": first_better,
                        "second_better_instances": second_better,
                        "tie_instances": ties,
                        "mean_delta_cost_first_minus_second": "" if not deltas else mean(deltas),
                        "paired_effect_size_mean_delta_over_abs_second_mean": _effect_size(
                            first_by_instance,
                            second_by_instance,
                            names,
                        ),
                        "two_sided_sign_test_p": "" if non_ties == 0 else _two_sided_sign_test_p(first_better, second_better),
                        "holm_adjusted_p": "",
                        "holm_reject_0p05": "",
                    }
                )
    return output


def _mean_cost_by_instance(rows: list[dict[str, Any]], config_id: str) -> dict[str, float]:
    grouped: dict[str, list[float]] = {}
    for row in rows:
        if row["config_id"] == config_id:
            grouped.setdefault(row["name"], []).append(float(row["best_cost"]))
    return {name: mean(values) for name, values in grouped.items()}


def _effect_size(first: dict[str, float], second: dict[str, float], names: list[str]) -> float | str:
    if not names:
        return ""
    denominator = mean(abs(second[name]) for name in names)
    if denominator == 0:
        return ""
    return mean(first[name] - second[name] for name in names) / denominator


def _bootstrap_gap_intervals(rows: list[dict[str, Any]], *, samples: int, seed: int) -> list[dict[str, Any]]:
    if samples < 1:
        return []
    grouped: dict[tuple[str, int], dict[str, list[float]]] = {}
    for row in rows:
        gap = _float_or_none(row.get("gap_to_exact_percent"))
        if gap is None:
            continue
        grouped.setdefault((row["config_id"], int(row["max_evaluations"])), {}).setdefault(row["name"], []).append(gap)
    output = []
    rng = random.Random(seed)
    for (config_id, budget), by_instance in sorted(grouped.items()):
        instance_names = sorted(by_instance)
        if not instance_names:
            continue
        boot_means = []
        for _ in range(samples):
            sampled_values = []
            for _instance_index in range(len(instance_names)):
                instance_name = rng.choice(instance_names)
                sampled_values.append(rng.choice(by_instance[instance_name]))
            boot_means.append(mean(sampled_values))
        boot_means.sort()
        output.append(
            {
                "config_id": config_id,
                "max_evaluations": budget,
                "instances": len(instance_names),
                "bootstrap_samples": samples,
                "mean_gap_to_exact_percent": mean(
                    value for values in by_instance.values() for value in values
                ),
                "ci95_low": boot_means[int(0.025 * (samples - 1))],
                "ci95_high": boot_means[int(0.975 * (samples - 1))],
            }
        )
    return output


def _performance_profiles(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_budget_instance: dict[tuple[str, int, str], list[dict[str, Any]]] = {}
    for row in rows:
        by_budget_instance.setdefault((row["family"], int(row["max_evaluations"]), row["name"]), []).append(row)
    ratios: dict[tuple[str, int, str], list[float]] = {}
    for (family, budget, _name), group in by_budget_instance.items():
        best = min(float(row["best_cost"]) for row in group)
        if best <= 0:
            continue
        for row in group:
            ratios.setdefault((family, budget, row["config_id"]), []).append(float(row["best_cost"]) / best)
    output = []
    for (family, budget, config_id), values in sorted(ratios.items()):
        output.append(
            {
                "family": family,
                "max_evaluations": budget,
                "config_id": config_id,
                "instances": len(values),
                "tau_1_00": _profile_fraction(values, 1.0),
                "tau_1_01": _profile_fraction(values, 1.01),
                "tau_1_05": _profile_fraction(values, 1.05),
                "tau_1_10": _profile_fraction(values, 1.10),
            }
        )
    return output


def _anytime_curves(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, int], list[float]] = {}
    for row in rows:
        gap = _float_or_none(row.get("gap_to_exact_percent"))
        if gap is None:
            continue
        grouped.setdefault((row["family"], row["config_id"], int(row["max_evaluations"])), []).append(gap)
    output = []
    for (family, config_id, budget), gaps in sorted(grouped.items()):
        output.append(
            {
                "family": family,
                "config_id": config_id,
                "max_evaluations": budget,
                "mean_gap_to_exact_percent": mean(gaps),
                "median_gap_to_exact_percent": median(gaps),
                "points": len(gaps),
            }
        )
    return output


def _add_instance_ranks(rows: list[dict[str, Any]]) -> None:
    grouped: dict[tuple[str, str, int, str], list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(
            (row["family"], row["name"], int(row["max_evaluations"]), row["semantic_profile"]),
            [],
        ).append(row)
    for group in grouped.values():
        costs = sorted({float(row["best_cost"]) for row in group})
        for row in group:
            row["rank_by_best_cost"] = costs.index(float(row["best_cost"])) + 1


def _plan_csv_row(row: RunPlanRow, existing_keys: set[tuple[str, ...]]) -> dict[str, Any]:
    return {
        "family": row.family,
        "split": row.split,
        "benchmark_track": row.benchmark_track,
        "instance": row.instance["instance"],
        "instance_checksum": row.instance["instance_sha256"],
        "config_id": row.config["config_id"],
        "config_checksum": row.config["config_sha256"],
        "budget": row.budget,
        "run": row.run,
        "seed": row.seed,
        "already_in_raw": _plan_run_key(row) in existing_keys,
    }


def _plan_run_key(row: RunPlanRow) -> tuple[str, ...]:
    return (
        row.family,
        row.split,
        row.instance["instance"],
        row.config["config_id"],
        str(row.budget),
        str(row.run),
        str(row.seed),
    )


def _raw_run_key(row: dict[str, Any]) -> tuple[str, ...]:
    return (
        str(row.get("family", "")),
        str(row.get("split", "")),
        str(row.get("name", "")),
        str(row.get("config_id", "")),
        str(row.get("max_evaluations", "")),
        str(row.get("run", "")),
        str(row.get("seed", "")),
    )


def _assert_instance_checksum(row: dict[str, Any]) -> None:
    path = ROOT / row["path"]
    if row.get("instance_sha256") != _sha256_file(path):
        raise ValueError(f"instance checksum mismatch for {row.get('instance')}")


def _assert_config_checksum(row: dict[str, Any]) -> None:
    if row.get("config_sha256") != _sha256_json(row.get("config_spec", {})):
        raise ValueError(f"config checksum mismatch for {row.get('config_id')}")


def _seed(seed_base: int, family: str, instance: str, config_id: str, budget: int, run: int) -> int:
    digest = sha256(f"{seed_base}:{family}:{instance}:{config_id}:{budget}:{run}".encode("utf-8")).hexdigest()
    return int(digest[:12], 16)


def _ok_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row for row in rows if row.get("status") == "ok"]


def _present_floats(rows: list[dict[str, Any]], key: str) -> list[float]:
    values = [_float_or_none(row.get(key)) for row in rows]
    return [value for value in values if value is not None]


def _float_or_none(value: Any) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def _gap(observed: float, reference: float) -> float:
    return 100.0 * (observed - reference) / reference


def _exact_match_runs(rows: list[dict[str, Any]]) -> int:
    count = 0
    for row in rows:
        exact = _float_or_none(row.get("exact_cost"))
        if exact is not None and float(row["best_cost"]) == exact:
            count += 1
    return count


def _count_truthy(rows: list[dict[str, Any]], key: str) -> int:
    return sum(1 for row in rows if str(row.get(key, "")).lower() == "true")


def _runs_per_instance(rows: list[dict[str, Any]]) -> str:
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["name"]] = counts.get(row["name"], 0) + 1
    return ";".join(str(value) for value in sorted(set(counts.values())))


def _two_sided_sign_test_p(left_wins: int, right_wins: int) -> float:
    trials = left_wins + right_wins
    smaller = min(left_wins, right_wins)
    return min(1.0, 2.0 * sum(comb(trials, k) for k in range(smaller + 1)) / (2**trials))


def _apply_holm(rows: list[dict[str, Any]]) -> None:
    indexed = [
        (index, float(row["two_sided_sign_test_p"]))
        for index, row in enumerate(rows)
        if row["two_sided_sign_test_p"] != ""
    ]
    indexed.sort(key=lambda item: item[1])
    adjusted_so_far = 0.0
    m = len(indexed)
    for rank, (index, p_value) in enumerate(indexed):
        adjusted = min(1.0, (m - rank) * p_value)
        adjusted_so_far = max(adjusted_so_far, adjusted)
        rows[index]["holm_adjusted_p"] = adjusted_so_far
        rows[index]["holm_reject_0p05"] = adjusted_so_far <= 0.05


def _profile_fraction(values: list[float], threshold: float) -> float:
    tolerance = 1e-12
    return sum(1 for value in values if value <= threshold + tolerance) / len(values)


def _format_float(value: Any) -> str:
    if value == "" or value is None:
        return ""
    return f"{float(value):.6f}"


def _read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def _read_csv_if_exists(path: Path) -> list[dict[str, str]]:
    if not path.exists() or path.stat().st_size == 0:
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"no rows to write: {_display(path)}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _append_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0])
    if path.exists() and path.stat().st_size > 0:
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.reader(handle)
            existing_header = next(reader, [])
        if existing_header != fieldnames:
            raise ValueError(
                f"refusing to append raw rows with schema drift: {_display(path)}"
            )
        with path.open("a", newline="", encoding="utf-8") as handle:
            csv.DictWriter(handle, fieldnames=fieldnames).writerows(rows)
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_json(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(payload).hexdigest()


def _commit_sha() -> str:
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return completed.stdout.strip() or "unknown"


def _display(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--split-manifest", default=str(DEFAULT_SPLIT_MANIFEST))
    parser.add_argument("--config-manifest", default=str(DEFAULT_CONFIG_MANIFEST))
    parser.add_argument("--family", choices=sorted(FAMILY_TO_TRACK), default="heuristics")
    parser.add_argument("--split", action="append", default=[])
    parser.add_argument("--budget", action="append", type=int, default=[])
    parser.add_argument("--runs", type=int, default=30)
    parser.add_argument("--config-id", action="append", default=[])
    parser.add_argument("--instance", action="append", default=[])
    parser.add_argument("--limit-instances", type=int)
    parser.add_argument("--limit-configs", type=int)
    parser.add_argument("--limit-budgets", type=int)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--raw-output")
    parser.add_argument("--instance-output")
    parser.add_argument("--summary-output")
    parser.add_argument("--statistics-output")
    parser.add_argument("--plan-output")
    parser.add_argument("--evidence-label")
    parser.add_argument("--analysis-scope")
    parser.add_argument("--bootstrap-samples", type=int, default=200)
    parser.add_argument("--bootstrap-seed", type=int, default=20260627)
    parser.add_argument(
        "--max-run-wall-time-s",
        type=float,
        help="Optional per-run wall-clock cap, recorded through elapsed_s and budget_exhausted.",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
