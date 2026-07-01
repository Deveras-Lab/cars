#!/usr/bin/env python3
"""Build the Phase 8 non-holdout benchmark report and freeze snapshot.

The generated freeze is intentionally *not* a final-holdout unlock.  It
records the current non-holdout evidence, code/config/metric/seed checksums,
and claim boundaries so Phase 9 can start from a reproducible snapshot while
the final holdout remains locked.
"""

from __future__ import annotations

import argparse
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_phase8_benchmark_protocols import validate_protocol  # noqa: E402
from validate_phase8_nonholdout_results import validate_results  # noqa: E402


DEFAULT_REPORT = ROOT / "docs" / "PHASE8_NONHOLDOUT_REPORT.md"
DEFAULT_FREEZE = ROOT / "experiments" / "configs" / "phase8_nonholdout_freeze_v1.json"
DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase8_benchmark_protocols_v1.json"
DEFAULT_SPLIT_MANIFEST = ROOT / "experiments" / "configs" / "phase8_instance_split_manifest_v1.json"
DEFAULT_CONFIG_MANIFEST = ROOT / "experiments" / "configs" / "phase8_config_manifest_v1.json"
OFFICIAL_PREFIXES = {
    "heuristics": ROOT / "experiments" / "runs" / "phase8_corrected_heuristic_benchmark",
    "variants": ROOT / "experiments" / "runs" / "phase8_variant_benchmark",
}
CODE_SNAPSHOT_PATHS = [
    "src/graph_optimization/cars.py",
    "src/graph_optimization/exact.py",
    "src/graph_optimization/fixed_route.py",
    "src/graph_optimization/local_search.py",
    "src/graph_optimization/memetic.py",
    "src/graph_optimization/grasp_vnd.py",
    "src/graph_optimization/ils.py",
    "scripts/run_phase8_nonholdout_benchmark.py",
    "scripts/validate_phase8_benchmark_protocols.py",
    "scripts/validate_phase8_nonholdout_results.py",
    "scripts/build_phase8_nonholdout_report.py",
    "scripts/validate_phase8_nonholdout_freeze.py",
]
REQUIRED_REPORT_SECTIONS = [
    "Scope and Anti-Claims",
    "Coverage",
    "Freeze Snapshot",
    "Historical Non-Euclidean Findings",
    "Synthetic Euclidean Variant Findings",
    "Phase 9 Implications",
    "Validation Evidence",
    "Limitations",
]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    model = build_freeze_model(generated_on=args.generated_on)
    report = render_report(model)
    if args.json:
        print(json.dumps(model, indent=2, sort_keys=True))
    if args.dry_run:
        return 0
    write_outputs(model, report, report_path=Path(args.report), freeze_path=Path(args.freeze_output))
    print(f"wrote {_display(Path(args.report))}")
    print(f"wrote {_display(Path(args.freeze_output))}")
    return 0


def build_freeze_model(*, generated_on: str | None = None) -> dict[str, Any]:
    protocol_result = validate_protocol()
    result = validate_results()
    if protocol_result.issue_count:
        raise RuntimeError(f"Phase 8 protocol validation failed: {protocol_result.issues[:5]}")
    if result.issue_count:
        raise RuntimeError(f"Phase 8 non-holdout result validation failed: {result.issues[:5]}")

    coverage = result.summary["nonholdout_coverage"]
    if coverage.get("execution_status") != "complete_nonholdout_execution":
        raise RuntimeError("Phase 8 non-holdout execution must be complete before freezing the analysis snapshot")

    protocol = _read_json(DEFAULT_PROTOCOL)
    split_manifest = _read_json(DEFAULT_SPLIT_MANIFEST)
    config_manifest = _read_json(DEFAULT_CONFIG_MANIFEST)
    family_summaries = {
        family: _family_summary(family, prefix)
        for family, prefix in OFFICIAL_PREFIXES.items()
    }
    freeze = {
        "schema_version": "phase8_nonholdout_freeze_v1",
        "generated_on": generated_on or date.today().isoformat(),
        "purpose": (
            "Freeze Phase 8 non-holdout benchmark evidence, claim boundaries, "
            "and reproducibility inputs for Phase 9. This artifact does not unlock final holdout execution."
        ),
        "status": "nonholdout_analysis_frozen_holdout_locked",
        "final_holdout_unlocked": False,
        "final_holdout_execution_allowed": False,
        "final_holdout_performance_inspection_allowed": False,
        "phase9_gate_status": "ready_for_train_validation_improvement_cycle",
        "validation_summary": {
            "protocol_gate_status": protocol_result.summary["phase8_gate_status"],
            "nonholdout_gate_status": result.summary["phase8_gate_status"],
            "phase8_execution_status": result.summary["phase8_execution_status"],
            "total_planned_rows": coverage["total_planned_row_count"],
            "total_covered_rows": coverage["total_covered_raw_row_count"],
            "total_ok_rows": coverage["total_ok_row_count"],
            "total_pending_rows": coverage["total_pending_row_count"],
            "final_holdout_rows": 0,
        },
        "artifact_checksums": _artifact_checksums(),
        "code_snapshot": _code_snapshot(),
        "config_freeze": _config_freeze(config_manifest),
        "metric_freeze": _metric_freeze(protocol),
        "seed_freeze": _seed_freeze(protocol, config_manifest),
        "claim_boundaries": [
            "Non-holdout train/validation evidence only.",
            "Final holdout remains locked and uninspected.",
            "Historical euclidean reproduction remains closed under SD-12 Path C.",
            "Synthetic euclidean rows are variant evidence, not historical euclidean reproduction.",
            "Rows without exact references must not report exact gaps.",
            "GLPK TIME_LIMIT or ERROR incumbents are not optimality certificates.",
            "This snapshot is not a final algorithm-selection claim for the locked holdout.",
        ],
        "family_summaries": family_summaries,
        "phase9_implications": _phase9_implications(family_summaries),
        "required_report_sections": REQUIRED_REPORT_SECTIONS,
    }
    freeze["freeze_sha256_without_self"] = _sha256_json_payload(freeze)
    return freeze


def render_report(model: dict[str, Any]) -> str:
    coverage = model["validation_summary"]
    heuristics = model["family_summaries"]["heuristics"]
    variants = model["family_summaries"]["variants"]
    lines = [
        "# Phase 8 Non-Holdout Benchmark Report",
        "",
        f"Generated: {model['generated_on']}",
        "",
        "## Scope and Anti-Claims",
        "",
        "This report summarizes Phase 8 train/validation evidence only. The final holdout remains locked, "
        "unexecuted, and uninspected.",
        "",
    ]
    for claim in model["claim_boundaries"]:
        lines.append(f"- {claim}")
    lines.extend(
        [
            "",
            "## Coverage",
            "",
            f"- Execution status: `{coverage['phase8_execution_status']}`.",
            f"- Planned/covered/ok rows: `{coverage['total_planned_rows']}` / "
            f"`{coverage['total_covered_rows']}` / `{coverage['total_ok_rows']}`.",
            f"- Pending rows: `{coverage['total_pending_rows']}`.",
            "- Official artifacts: `phase8_corrected_heuristic_benchmark_*` and "
            "`phase8_variant_benchmark_*`.",
            "- Validation split only: train and validation rows are present; final holdout rows are `0`.",
            "",
            "## Freeze Snapshot",
            "",
            f"- Freeze status: `{model['status']}`.",
            f"- Phase 9 gate status: `{model['phase9_gate_status']}`.",
            f"- Git HEAD: `{model['code_snapshot']['git_head']}`.",
            f"- Worktree dirty at snapshot time: `{model['code_snapshot']['worktree_dirty']}`.",
            "- Clean commit/tag is still required before any final-holdout execution approval.",
            f"- Config manifest SHA-256: `{model['artifact_checksums']['phase8_config_manifest']['sha256']}`.",
            f"- Split manifest SHA-256: `{model['artifact_checksums']['phase8_instance_split_manifest']['sha256']}`.",
            f"- Protocol SHA-256: `{model['artifact_checksums']['phase8_benchmark_protocols']['sha256']}`.",
            "",
            "## Historical Non-Euclidean Findings",
            "",
            _family_scope_sentence(heuristics),
            "",
            _render_rank_table(heuristics),
            "",
            "Interpretation: the exact-gap table is restricted to the four DP/literature-anchored "
            "non-euclidean instances. Performance-profile columns use all historical non-holdout "
            "instances in the track.",
            "",
            "## Synthetic Euclidean Variant Findings",
            "",
            _family_scope_sentence(variants),
            "",
            _render_rank_table(variants),
            "",
            "Interpretation: this is a seeded synthetic FULL_MATRIX variant derived from the resolved "
            "euclidean rule. It is not evidence for the lost historical euclidean cost matrices.",
            "",
            "## Phase 9 Implications",
            "",
        ]
    )
    for item in model["phase9_implications"]:
        lines.append(f"- {item}")
    lines.extend(
        [
            "",
            "## Validation Evidence",
            "",
            "- `python scripts/validate_phase8_benchmark_protocols.py --json`",
            "- `python scripts/validate_phase8_nonholdout_results.py --json`",
            "- `python scripts/validate_phase8_nonholdout_freeze.py --json`",
            "",
            "## Limitations",
            "",
            "- The historical non-euclidean exact-gap subset is small; claims over the full historical "
            "track should use paired cost comparisons and performance profiles, not exact gaps.",
            "- Wilcoxon is recorded as not computed without SciPy in the current statistics artifacts; "
            "paired exact sign tests, Holm correction, and paired mean-delta effect sizes are available.",
            "- Source-mapped RVND-VNS-ILS 2018 evidence remains diagnostic and negative under these local "
            "settings; it is not a proof that the original method is weak.",
            "- Final-holdout execution remains blocked until a later explicit unlock artifact confirms "
            "code/config/metric/seed freeze after Phase 9 selection.",
            "",
        ]
    )
    return "\n".join(lines)


def write_outputs(
    model: dict[str, Any],
    report: str,
    *,
    report_path: Path = DEFAULT_REPORT,
    freeze_path: Path = DEFAULT_FREEZE,
) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    freeze_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")
    with freeze_path.open("w", encoding="utf-8") as handle:
        json.dump(model, handle, indent=2, sort_keys=True)
        handle.write("\n")


def _family_summary(family: str, prefix: Path) -> dict[str, Any]:
    stats = _read_json(Path(f"{prefix}_statistics.json"))
    summary_rows = _read_csv(Path(f"{prefix}_summary.csv"))
    max_budget = max(int(value) for value in stats["budgets"])
    rank_rows = _rank_rows(stats, summary_rows, max_budget=max_budget)
    return {
        "family": family,
        "analysis_scope": stats["analysis_scope"],
        "benchmark_tracks": stats["benchmark_tracks"],
        "row_count": stats["row_count"],
        "ok_row_count": stats["ok_row_count"],
        "exact_gap_rows": stats["exact_gap_rows"],
        "splits": stats["splits"],
        "budgets": stats["budgets"],
        "configs": stats["configs"],
        "raw_output": stats["raw_output"],
        "raw_output_sha256": stats["raw_output_sha256"],
        "max_budget_reported": max_budget,
        "wilcoxon_status": stats["wilcoxon_status"],
        "rank_rows_at_max_budget": rank_rows,
        "best_exact_gap_config_at_max_budget": rank_rows[0]["config_id"] if rank_rows else None,
        "best_exact_gap_mean_at_max_budget": rank_rows[0]["mean_gap_to_exact_percent"] if rank_rows else None,
        "top_pairwise_tests_at_max_budget": _top_pairwise_tests(stats, rank_rows[0]["config_id"], max_budget)
        if rank_rows
        else [],
    }


def _rank_rows(stats: dict[str, Any], summary_rows: list[dict[str, str]], *, max_budget: int) -> list[dict[str, Any]]:
    profile_by_config = {
        row["config_id"]: row
        for row in stats["performance_profiles"]
        if int(row["max_evaluations"]) == max_budget
    }
    summary_by_config = {
        row["config_id"]: row
        for row in summary_rows
        if int(row["max_evaluations"]) == max_budget
    }
    rows = []
    for interval in stats["hierarchical_bootstrap_intervals"]:
        if int(interval["max_evaluations"]) != max_budget:
            continue
        config_id = interval["config_id"]
        profile = profile_by_config.get(config_id, {})
        summary = summary_by_config.get(config_id, {})
        rows.append(
            {
                "config_id": config_id,
                "mean_gap_to_exact_percent": float(interval["mean_gap_to_exact_percent"]),
                "ci95_low": float(interval["ci95_low"]),
                "ci95_high": float(interval["ci95_high"]),
                "exact_reference_instances": int(interval["instances"]),
                "performance_profile_points": int(profile.get("instances", 0) or 0),
                "tau_1_00": _float_or_none(profile.get("tau_1_00")),
                "tau_1_05": _float_or_none(profile.get("tau_1_05")),
                "tau_1_10": _float_or_none(profile.get("tau_1_10")),
                "all_track_instances": int(summary.get("instances", 0) or 0),
                "total_runs": int(summary.get("total_runs", 0) or 0),
                "budget_exhausted_runs": int(summary.get("budget_exhausted_runs", 0) or 0),
            }
        )
    rows.sort(key=lambda row: (row["mean_gap_to_exact_percent"], -float(row["tau_1_05"] or 0.0), row["config_id"]))
    for index, row in enumerate(rows, start=1):
        row["rank_by_exact_subset_mean_gap"] = index
    return rows


def _top_pairwise_tests(stats: dict[str, Any], best_config: str, max_budget: int) -> list[dict[str, Any]]:
    output = []
    for row in stats["paired_sign_tests"]:
        if int(row["max_evaluations"]) != max_budget:
            continue
        if best_config not in {row["first_config_id"], row["second_config_id"]}:
            continue
        best_is_first = row["first_config_id"] == best_config
        output.append(
            {
                "other_config_id": row["second_config_id"] if best_is_first else row["first_config_id"],
                "best_better_instances": row["first_better_instances"] if best_is_first else row["second_better_instances"],
                "other_better_instances": row["second_better_instances"] if best_is_first else row["first_better_instances"],
                "tie_instances": row["tie_instances"],
                "mean_delta_best_minus_other": row["mean_delta_cost_first_minus_second"]
                if best_is_first
                else -row["mean_delta_cost_first_minus_second"],
                "holm_adjusted_p": row["holm_adjusted_p"],
                "holm_reject_0p05": row["holm_reject_0p05"],
            }
        )
    output.sort(key=lambda row: (not bool(row["holm_reject_0p05"]), row["holm_adjusted_p"], row["other_config_id"]))
    return output


def _phase9_implications(family_summaries: dict[str, dict[str, Any]]) -> list[str]:
    heuristics_best = family_summaries["heuristics"]["best_exact_gap_config_at_max_budget"]
    variants_best = family_summaries["variants"]["best_exact_gap_config_at_max_budget"]
    return [
        f"Historical non-euclidean exact-subset leader at the largest budget: `{heuristics_best}`.",
        f"Synthetic euclidean variant exact-subset leader at the largest budget: `{variants_best}`.",
        "The GRASP/ILS top-2 aspiration is not yet uniformly achieved across both non-holdout tracks; Phase 9 remains an improvement and ablation phase, not a holdout-reporting phase.",
        "Use train for tuning and validation for selection; keep final_holdout_locked rows out of all Phase 9 performance inspection.",
        "Preserve the current Phase 8 raw outputs as append-only baseline evidence.",
    ]


def _artifact_checksums() -> dict[str, dict[str, str]]:
    artifacts = {
        "phase8_benchmark_protocols": DEFAULT_PROTOCOL,
        "phase8_instance_split_manifest": DEFAULT_SPLIT_MANIFEST,
        "phase8_config_manifest": DEFAULT_CONFIG_MANIFEST,
        "phase8_corrected_heuristic_benchmark_runs": Path(f"{OFFICIAL_PREFIXES['heuristics']}_runs.csv"),
        "phase8_corrected_heuristic_benchmark_by_instance": Path(f"{OFFICIAL_PREFIXES['heuristics']}_by_instance.csv"),
        "phase8_corrected_heuristic_benchmark_summary": Path(f"{OFFICIAL_PREFIXES['heuristics']}_summary.csv"),
        "phase8_corrected_heuristic_benchmark_statistics": Path(f"{OFFICIAL_PREFIXES['heuristics']}_statistics.json"),
        "phase8_variant_benchmark_runs": Path(f"{OFFICIAL_PREFIXES['variants']}_runs.csv"),
        "phase8_variant_benchmark_by_instance": Path(f"{OFFICIAL_PREFIXES['variants']}_by_instance.csv"),
        "phase8_variant_benchmark_summary": Path(f"{OFFICIAL_PREFIXES['variants']}_summary.csv"),
        "phase8_variant_benchmark_statistics": Path(f"{OFFICIAL_PREFIXES['variants']}_statistics.json"),
    }
    return {
        name: {"path": _display(path), "sha256": _sha256_file(path)}
        for name, path in artifacts.items()
    }


def _code_snapshot() -> dict[str, Any]:
    status = _git(["status", "--short"])
    source_files = {}
    for relative in CODE_SNAPSHOT_PATHS:
        path = ROOT / relative
        source_files[relative] = {
            "exists": path.exists(),
            "sha256": _sha256_file(path) if path.exists() else None,
        }
    return {
        "git_head": _git(["rev-parse", "HEAD"]).strip(),
        "worktree_dirty": bool(status.strip()),
        "worktree_status_sha256": sha256(status.encode("utf-8")).hexdigest(),
        "worktree_status_line_count": len([line for line in status.splitlines() if line.strip()]),
        "snapshot_policy": (
            "Checksum snapshot for Phase 9 reproducibility. A clean commit/tag remains required "
            "before any final-holdout execution approval."
        ),
        "source_files": source_files,
    }


def _config_freeze(config_manifest: dict[str, Any]) -> dict[str, Any]:
    configs = config_manifest["configurations"]
    return {
        "status": "phase8_nonholdout_candidate_configs_snapshotted",
        "final_holdout_configs_frozen": False,
        "configuration_manifest_status": config_manifest["configuration_freeze_status"],
        "config_count": len(configs),
        "config_ids": sorted(row["config_id"] for row in configs),
        "config_sha256_by_id": {
            row["config_id"]: row["config_sha256"]
            for row in sorted(configs, key=lambda item: item["config_id"])
        },
    }


def _metric_freeze(protocol: dict[str, Any]) -> dict[str, Any]:
    plan = protocol["statistical_plan"]
    return {
        "status": "phase8_metrics_snapshotted_for_phase9",
        "primary_metric": plan["primary_metric"],
        "secondary_metrics": plan["secondary_metrics"],
        "required_methods": plan["required_methods"],
        "blocking_rule": plan["blocking_rule"],
    }


def _seed_freeze(protocol: dict[str, Any], config_manifest: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "phase8_seed_policy_snapshotted_for_phase9",
        "seed_base": protocol["seed_base"],
        "seed_policy": protocol["seed_policy"],
        "paired_seed_policy": protocol["statistical_plan"]["paired_seed_policy"],
        "runs_per_instance_final": config_manifest["runs_per_instance_final"],
        "budget_grid": config_manifest["budget_grid"],
    }


def _family_scope_sentence(summary: dict[str, Any]) -> str:
    track = ", ".join(summary["benchmark_tracks"])
    return (
        f"Track `{track}` has `{summary['row_count']}` rows, `{summary['ok_row_count']}` ok rows, "
        f"`{summary['exact_gap_rows']}` exact-gap rows, and budgets `{summary['budgets']}`."
    )


def _render_rank_table(summary: dict[str, Any]) -> str:
    header = (
        "| Rank | Config | Mean gap % | 95% CI | Exact refs | Track runs | tau<=1.05 | tau<=1.10 |\n"
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |"
    )
    lines = [header]
    for row in summary["rank_rows_at_max_budget"]:
        lines.append(
            "| {rank} | `{config}` | {mean:.3f} | [{low:.3f}, {high:.3f}] | {exact} | {runs} | {tau105:.3f} | {tau110:.3f} |".format(
                rank=row["rank_by_exact_subset_mean_gap"],
                config=row["config_id"],
                mean=row["mean_gap_to_exact_percent"],
                low=row["ci95_low"],
                high=row["ci95_high"],
                exact=row["exact_reference_instances"],
                runs=row["total_runs"],
                tau105=row["tau_1_05"] if row["tau_1_05"] is not None else 0.0,
                tau110=row["tau_1_10"] if row["tau_1_10"] is not None else 0.0,
            )
        )
    return "\n".join(lines)


def _read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{_display(path)} must contain a JSON object")
    return data


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_json_payload(payload: dict[str, Any]) -> str:
    clone = dict(payload)
    clone.pop("freeze_sha256_without_self", None)
    serialized = json.dumps(clone, sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


def _git(args: list[str]) -> str:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=ROOT,
            check=True,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return result.stdout


def _float_or_none(value: Any) -> float | None:
    if value in {None, ""}:
        return None
    return float(value)


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--freeze-output", default=str(DEFAULT_FREEZE))
    parser.add_argument("--generated-on", default=None)
    parser.add_argument("--json", action="store_true", help="Print the freeze model JSON to stdout.")
    parser.add_argument("--dry-run", action="store_true", help="Build the model without writing files.")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
