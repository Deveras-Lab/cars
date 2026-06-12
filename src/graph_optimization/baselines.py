"""Baseline manifest helpers for reproducible CaRS research cycles."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from .results import BenchmarkRow, read_results, summarize_results


PAPER_RESULT_FILES = {
    "euclidean": "data/processed/paper_results_euclidean.csv",
    "noneuclidean": "data/processed/paper_results_noneuclidean.csv",
}

EXACT_RESULT_FILES = {
    "rust_exact_noneuclidean_upto14": "experiments/runs/rust_exact_noneuclidean_upto14.csv",
    "rust_exact_euclidean_upto14": "experiments/runs/rust_exact_euclidean_upto14.csv",
}

COMPARISON_FILES = {
    "rust_memetic_p50_i10_r30": "experiments/runs/comparison_rust_memetic_p50_i10_r30.csv",
    "python_memetic_p50_i10_r30": "experiments/runs/comparison_memetic_p50_i10_r30.csv",
}

CONTROL_SUMMARY_PATH = "experiments/runs/ils_block_reinsert_confirm_v1_summary.csv"

ASYMMETRIC_TRAVEL_R10_B600_B1200_REPORT = (
    "docs/reproducibility/asymmetric-travel-confirm-r10-b600-b1200-report.md"
)
ASYMMETRIC_TRAVEL_SCENARIO_CONFIG = "experiments/configs/asymmetric_travel_smoke_scenarios_v1.json"
ASYMMETRIC_TRAVEL_R10_SUMMARY_PATHS = [
    "experiments/runs/asymmetric_travel_confirm_b600_r10_summary.csv",
    "experiments/runs/asymmetric_travel_confirm_b1200_r10_summary.csv",
]
ASYMMETRIC_TRAVEL_R10_PAIRWISE_SUMMARY_PATHS = [
    "experiments/runs/asymmetric_travel_confirm_b600_r10_pairwise_summary.csv",
    "experiments/runs/asymmetric_travel_confirm_b1200_r10_pairwise_summary.csv",
]

TOPOLOGY_RETURN_COST_BUDGET_SENSITIVITY_REPORT = (
    "docs/reproducibility/topology-dependent-return-costs-ils-return-cost-budget-sensitivity-report.md"
)
TOPOLOGY_RETURN_COST_SCENARIO_CONFIG = "experiments/configs/topology_return_cost_smoke_scenarios_v1.json"
TOPOLOGY_RETURN_COST_SUMMARY_PATHS = [
    "experiments/runs/topology_return_cost_ils_return_cost_confirm_b600_summary.csv",
    "experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200_summary.csv",
]
TOPOLOGY_RETURN_COST_PAIRWISE_SUMMARY_PATHS = [
    "experiments/runs/topology_return_cost_ils_return_cost_confirm_b600_pairwise_summary.csv",
    "experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200_pairwise_summary.csv",
]

CURRENT_HEURISTIC_CONTROLS = [
    {
        "label": "ils_p2_block_default",
        "algorithm": "ils",
        "config_label": "ils_p2_block_default",
        "runner": "scripts/run_hard_budget_sweep.py",
        "runner_config_flag": "--ils-config",
        "runner_config": "ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert",
        "role": "current_best_hard_budget_heuristic_control",
        "source_report": "docs/reproducibility/ils-block-reinsert-confirmation-report.md",
        "status": "current_control",
    },
    {
        "label": "grasp_rcl2_lsp1",
        "algorithm": "grasp_vnd",
        "config_label": "grasp_rcl2_lsp1",
        "runner": "scripts/run_hard_budget_sweep.py",
        "runner_config_flag": "--grasp-config",
        "runner_config": "grasp_rcl2_lsp1:100:2:1",
        "role": "historical_grasp_vnd_control",
        "source_report": "docs/reproducibility/equal-budget-pairwise-analysis-report.md",
        "status": "current_control",
    },
    {
        "label": "memetic_p50_lp1",
        "algorithm": "memetic",
        "config_label": "memetic_p50_lp1",
        "runner": "scripts/run_hard_budget_sweep.py",
        "runner_config_flag": "--memetic-config",
        "runner_config": "memetic_p50_lp1:50:100:1",
        "role": "local_memetic_comparator_not_original_sbpo_implementation",
        "source_report": "docs/reproducibility/equal-budget-pairwise-analysis-report.md",
        "status": "local_comparator",
    },
]

CONTROL_SUMMARY_FIELDS = [
    "protocol_label",
    "max_evaluations",
    "instances",
    "runs_per_instance",
    "total_runs",
    "exact_best_instances",
    "run_level_exact_matches",
    "mean_run_gap_to_exact_percent",
    "median_run_gap_to_exact_percent",
    "worst_run_gap_to_exact_percent",
    "mean_evaluations",
    "work_units_kind",
    "evidence_label",
    "analysis_scope",
    "budget_note",
    "parameter_signature",
]


def build_baseline_manifest(root: str | Path) -> dict[str, Any]:
    """Build a deterministic manifest of available paper/local baselines."""

    root = Path(root)
    paper_rows: dict[str, BenchmarkRow] = {}
    paper_tables = {}
    all_paper_rows: list[BenchmarkRow] = []

    for class_name, relative_path in PAPER_RESULT_FILES.items():
        rows = read_results(root / relative_path)
        all_paper_rows.extend(rows)
        paper_rows.update({row.name: row for row in rows})
        paper_tables[class_name] = {
            "path": relative_path,
            "summary": summarize_results(rows),
        }

    paper_tables["combined"] = {
        "summary": summarize_results(all_paper_rows),
    }

    artifacts: list[dict[str, Any]] = []
    for label, relative_path in EXACT_RESULT_FILES.items():
        path = root / relative_path
        if path.exists():
            artifacts.append(_summarize_exact_csv(label, relative_path, path, paper_rows))

    for label, relative_path in COMPARISON_FILES.items():
        path = root / relative_path
        if path.exists():
            artifacts.append(_summarize_comparison_csv(label, relative_path, path))

    return {
        "schema_version": 1,
        "purpose": "Canonical baseline index for CaRS research extensions.",
        "scientific_status": {
            "noneuclidean": {
                "status": "primary_validation_track",
                "reason": "Explicit FULL_MATRIX instances match the local objective on checked exact cases.",
            },
            "euclidean": {
                "status": "unresolved_instance_semantics",
                "reason": "The original EUC_2D/VECTOR conversion is not yet established.",
            },
        },
        "validation_policy": [
            "Use non-Euclidean explicit-matrix instances as the primary validation track.",
            "Treat Euclidean improvements below paper values as evidence to investigate, not reproduction success.",
            "Compare new heuristics against paper tables, local exact DP where available, and current memetic outputs.",
            "Record seeds, run parameters, input files, raw outputs, and interpretation limits for every experiment.",
        ],
        "paper_tables": paper_tables,
        "artifacts": artifacts,
        "control_registry": _build_control_registry(root),
        "recommended_first_research_cycle": {
            "axis": "local_search_then_ils_or_grasp_vnd",
            "validation_instances": [
                "data/instances/noneuclidean/Mauritania10n.car",
                "data/instances/noneuclidean/Colombia11n.car",
                "data/instances/noneuclidean/Angola12n.car",
                "data/instances/noneuclidean/Peru13n.car",
                "data/instances/noneuclidean/Libia14n.car",
                "data/instances/noneuclidean/BrasilRJ14n.car",
            ],
            "minimum_tests": [
                "unit tests for move feasibility and objective preservation",
                "regression tests against known exact non-Euclidean costs",
                "smoke benchmark with fixed seeds and structured CSV output",
            ],
        },
    }


def _build_control_registry(root: Path) -> dict[str, Any]:
    summary_path = root / CONTROL_SUMMARY_PATH
    summary_rows = _read_csv(summary_path) if summary_path.exists() else []
    controls = []
    for control in CURRENT_HEURISTIC_CONTROLS:
        row = _find_summary_row(
            summary_rows,
            algorithm=control["algorithm"],
            config_label=control["config_label"],
        )
        controls.append(
            {
                **control,
                "primary_track": "noneuclidean_exact_known",
                "source_summary_path": CONTROL_SUMMARY_PATH,
                "summary_status": "available" if row else "missing_summary_row",
                "summary": _selected_summary_fields(row) if row else {},
            }
        )

    return {
        "purpose": "Machine-readable current control selection for future CaRS research cycles.",
        "primary_validation_track": "noneuclidean_exact_known",
        "exact_reference_artifact": "rust_exact_noneuclidean_upto14",
        "euclidean_boundary": "diagnostic_only_until_EUC_2D_VECTOR_semantics_are_resolved",
        "required_for_new_metaheuristic_cycle": [
            "ils_p2_block_default",
            "grasp_rcl2_lsp1",
            "memetic_p50_lp1",
        ],
        "heuristic_controls": controls,
        "selection_policy": [
            "Use at least one current control in the same run set for any new metaheuristic smoke.",
            "Use exact-known non-Euclidean instances before heuristic-only larger-instance expansion.",
            "Use hard solution_cost_calls budgets for budget-normalized heuristic comparisons.",
            "Keep scoped variant comparators separate from global local-benchmark controls.",
            "Keep local memetic rows labeled as a local comparator, not the unavailable SBPO implementation.",
        ],
        "scoped_variant_comparators": _build_scoped_variant_comparators(root),
        "forbidden_claims": [
            "Do not claim the local memetic implementation is the unavailable original SBPO 2025 memetic implementation.",
            "Do not use Euclidean rows for baseline promotion while EUC_2D/VECTOR semantics remain unresolved.",
            "Do not promote a candidate baseline without exact-anchored paired evidence against relevant controls.",
            "Do not treat scoped variant comparators as global CaRS baselines.",
        ],
    }


def _build_scoped_variant_comparators(root: Path) -> list[dict[str, Any]]:
    asymmetric_source_paths = [
        ASYMMETRIC_TRAVEL_R10_B600_B1200_REPORT,
        ASYMMETRIC_TRAVEL_SCENARIO_CONFIG,
        *ASYMMETRIC_TRAVEL_R10_SUMMARY_PATHS,
        *ASYMMETRIC_TRAVEL_R10_PAIRWISE_SUMMARY_PATHS,
    ]
    asymmetric_available = all((root / path).exists() for path in asymmetric_source_paths)
    topology_source_paths = [
        TOPOLOGY_RETURN_COST_BUDGET_SENSITIVITY_REPORT,
        TOPOLOGY_RETURN_COST_SCENARIO_CONFIG,
        *TOPOLOGY_RETURN_COST_SUMMARY_PATHS,
        *TOPOLOGY_RETURN_COST_PAIRWISE_SUMMARY_PATHS,
    ]
    topology_available = all((root / path).exists() for path in topology_source_paths)
    return [
        {
            "label": "asymmetric_travel_grasp_vnd_r10_b600_b1200",
            "variation": "asymmetric_travel_costs",
            "algorithm": "grasp_vnd",
            "config_label": "grasp_rcl2_lsp1",
            "role": "current_scoped_variant_comparator",
            "status": "scoped_comparator_not_global_baseline",
            "primary_track": "noneuclidean_exact_known",
            "recommended_comparator": {
                "algorithm": "grasp_vnd",
                "config_label": "grasp_rcl2_lsp1",
            },
            "compared_against": [
                {
                    "algorithm": "ils",
                    "config_label": "ils_p2_block_default",
                }
            ],
            "scenario_config": ASYMMETRIC_TRAVEL_SCENARIO_CONFIG,
            "scope": {
                "instance_class": "noneuclidean",
                "instance_count": 6,
                "max_cities": 14,
                "budgets": [600, 1200],
                "runs_per_instance_scenario_heuristic": 10,
                "work_units_kind": "solution_cost_calls",
                "comparison_basis": "equal_cap_not_equal_consumed_evaluations",
                "scenarios": [
                    "paper_matrix",
                    "penalize_car1_city2_to_city1",
                    "penalize_first_witness_arcs",
                ],
                "comparison": "GRASP+VND versus current ILS configuration",
            },
            "evidence_labels": [
                "new_variant_exact_result",
                "new_variant_heuristic_result",
            ],
            "source_report": ASYMMETRIC_TRAVEL_R10_B600_B1200_REPORT,
            "source_summary_paths": ASYMMETRIC_TRAVEL_R10_SUMMARY_PATHS,
            "source_pairwise_summary_paths": ASYMMETRIC_TRAVEL_R10_PAIRWISE_SUMMARY_PATHS,
            "summary_status": "available" if asymmetric_available else "missing_source_artifact",
            "interpretation": (
                "GRASP+VND is the stronger comparator than the current ILS configuration "
                "within the six-instance exact-known non-Euclidean asymmetric-travel protocol "
                "at budgets 600 and 1200 by mean exact gap and paired direction."
            ),
            "limits": [
                "not an SBPO 2025 reproduction result",
                "not Euclidean reproduction",
                "not a global CaRS baseline",
                "equal evaluation cap, not equal consumed evaluations",
                "witness-derived scenario is targeted diagnostic evidence",
            ],
        },
        {
            "label": "topology_return_cost_ils_return_cost_b600_b1200",
            "variation": "topology_dependent_return_costs",
            "algorithm": "ils_return_cost",
            "config_label": "alns_return_cost_regret",
            "role": "current_scoped_variant_candidate",
            "status": "scoped_comparator_not_global_baseline",
            "primary_track": "noneuclidean_exact_known",
            "recommended_comparator": {
                "algorithm": "ils_return_cost",
                "config_label": "alns_return_cost_regret",
            },
            "compared_against": [
                {
                    "algorithm": "ils",
                    "config_label": "generic_ils_same_runner_settings",
                },
                {
                    "algorithm": "grasp_vnd",
                    "config_label": "grasp_rcl2_lsp1_topology_runner",
                },
            ],
            "scenario_config": TOPOLOGY_RETURN_COST_SCENARIO_CONFIG,
            "scope": {
                "instance_class": "noneuclidean",
                "instance_count": 6,
                "max_cities": 14,
                "budgets": [600, 1200],
                "runs_per_instance_scenario_heuristic": 10,
                "work_units_kind": "solution_cost_calls",
                "comparison_basis": "equal_cap_not_equal_consumed_evaluations",
                "scenarios": [
                    "base_return_table",
                    "penalize_car1_city1_to_city2_return",
                    "penalize_smoke_witness_returns",
                ],
                "comparison": "ILS return-cost candidate versus generic ILS and GRASP+VND within the topology-dependent return-cost variation",
            },
            "evidence_labels": [
                "new_variant_exact_result",
                "new_variant_heuristic_result",
            ],
            "source_report": TOPOLOGY_RETURN_COST_BUDGET_SENSITIVITY_REPORT,
            "source_summary_paths": TOPOLOGY_RETURN_COST_SUMMARY_PATHS,
            "source_pairwise_summary_paths": TOPOLOGY_RETURN_COST_PAIRWISE_SUMMARY_PATHS,
            "summary_status": "available" if topology_available else "missing_source_artifact",
            "interpretation": (
                "ILS return-cost remains clearly favorable against generic ILS in the "
                "six-instance topology-dependent return-cost protocol at budgets 600 and "
                "1200. Against GRASP+VND, mean exact gap favors ILS return-cost, but "
                "budget-1200 exact-match frequency and paired sign-test evidence are mixed."
            ),
            "limits": [
                "not an SBPO 2025 reproduction result",
                "not Euclidean reproduction",
                "not a global CaRS baseline",
                "equal evaluation cap, not equal consumed evaluations",
                "witness-return scenario is targeted diagnostic evidence",
                "ILS return-cost reuses the existing ILS ALNS return-cost perturbation",
            ],
        }
    ]


def write_baseline_manifest(root: str | Path, output: str | Path) -> Path:
    """Write the baseline manifest as pretty deterministic JSON."""

    root = Path(root)
    output_path = root / output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    manifest = build_baseline_manifest(root)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return output_path


def _summarize_exact_csv(
    label: str,
    relative_path: str,
    path: Path,
    paper_rows: dict[str, BenchmarkRow],
) -> dict[str, Any]:
    rows = _read_csv(path)
    ok_rows = [row for row in rows if row.get("status") == "ok"]
    class_counts = _class_counts(row["name"] for row in rows)

    return {
        "label": label,
        "type": "local_exact_dp",
        "path": relative_path,
        "row_count": len(rows),
        "ok_count": len(ok_rows),
        "class_counts": class_counts,
        "matches_paper_glpk": _count_exact_relation(ok_rows, paper_rows, "glpk_min", "eq"),
        "below_paper_glpk": _count_exact_relation(ok_rows, paper_rows, "glpk_min", "lt"),
        "above_paper_glpk": _count_exact_relation(ok_rows, paper_rows, "glpk_min", "gt"),
        "matches_paper_memetic": _count_exact_relation(ok_rows, paper_rows, "memetic_min", "eq"),
        "below_paper_memetic": _count_exact_relation(ok_rows, paper_rows, "memetic_min", "lt"),
        "interpretation": _exact_interpretation(class_counts),
    }


def _summarize_comparison_csv(label: str, relative_path: str, path: Path) -> dict[str, Any]:
    rows = _read_csv(path)
    settings = sorted(
        {
            (
                row.get("runs", ""),
                row.get("population", ""),
                row.get("iterations", ""),
            )
            for row in rows
        }
    )
    return {
        "label": label,
        "type": "heuristic_vs_paper_comparison",
        "path": relative_path,
        "row_count": len(rows),
        "class_counts": _class_counts(row["name"] for row in rows),
        "settings": [
            {"runs": runs, "population": population, "iterations": iterations}
            for runs, population, iterations in settings
        ],
        "observed_best_le_paper_memetic": sum(
            1 for row in rows if float(row["observed_minus_paper"]) <= 0
        ),
        "observed_best_le_paper_glpk": sum(
            1 for row in rows if float(row["observed_minus_glpk"]) <= 0
        ),
        "euclidean_below_paper_memetic": sum(
            1
            for row in rows
            if _class_from_name(row["name"]) == "euclidean"
            and float(row["observed_minus_paper"]) < 0
        ),
        "noneuclidean_below_paper_memetic": sum(
            1
            for row in rows
            if _class_from_name(row["name"]) == "noneuclidean"
            and float(row["observed_minus_paper"]) < 0
        ),
        "interpretation": (
            "Reduced memetic baseline for comparison. Euclidean rows remain "
            "semantics-sensitive and are not reproduction evidence."
        ),
    }


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _find_summary_row(
    rows: list[dict[str, str]],
    *,
    algorithm: str,
    config_label: str,
) -> dict[str, str] | None:
    for row in rows:
        if row.get("algorithm") == algorithm and row.get("config_label") == config_label:
            return row
    return None


def _selected_summary_fields(row: dict[str, str]) -> dict[str, str]:
    return {field: row[field] for field in CONTROL_SUMMARY_FIELDS if field in row}


def _class_counts(names: Any) -> dict[str, int]:
    counts = {"euclidean": 0, "noneuclidean": 0, "unknown": 0}
    for name in names:
        counts[_class_from_name(name)] += 1
    return counts


def _class_from_name(name: str) -> str:
    if name.endswith("e"):
        return "euclidean"
    if name.endswith("n"):
        return "noneuclidean"
    return "unknown"


def _count_exact_relation(
    rows: list[dict[str, str]],
    paper_rows: dict[str, BenchmarkRow],
    paper_field: str,
    relation: str,
) -> int:
    count = 0
    for row in rows:
        paper_row = paper_rows.get(row["name"])
        if paper_row is None:
            continue
        observed = float(row["cost"])
        expected = float(getattr(paper_row, paper_field))
        if relation == "eq" and observed == expected:
            count += 1
        elif relation == "lt" and observed < expected:
            count += 1
        elif relation == "gt" and observed > expected:
            count += 1
    return count


def _exact_interpretation(class_counts: dict[str, int]) -> str:
    if class_counts["noneuclidean"] and not class_counts["euclidean"]:
        return (
            "Strong validation evidence for the explicit-matrix track when exact "
            "costs match paper zero-gap rows or paper memetic minima."
        )
    if class_counts["euclidean"] and not class_counts["noneuclidean"]:
        return (
            "Diagnostic evidence only. Lower exact costs indicate unresolved "
            "EUC_2D/VECTOR semantics, not successful reproduction."
        )
    return "Mixed-class artifact; interpret class-specific rows separately."
