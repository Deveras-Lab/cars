from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_reproducibility_hygiene.py"
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.baselines import build_baseline_manifest  # noqa: E402

spec = importlib.util.spec_from_file_location("validate_reproducibility_hygiene", SCRIPT)
assert spec is not None
hygiene = importlib.util.module_from_spec(spec)
assert spec.loader is not None
sys.modules[spec.name] = hygiene
spec.loader.exec_module(hygiene)


def _availability_raw_csv(overrides: dict[str, str] | None = None) -> str:
    columns = [
        "name",
        "class",
        "path",
        "scenario",
        "scenario_source",
        "description",
        "cities",
        "cars",
        "restricted_city_count",
        "available_pair_count",
        "total_possible_pairs",
        "availability_signature",
        "algorithm",
        "run",
        "seed",
        "cost",
        "exact_cost",
        "gap_to_exact_percent",
        "evaluations",
        "elapsed_s",
        "budget_exhausted",
        "work_units_kind",
        "evidence_label",
        "analysis_scope",
        "status",
    ]
    row = {
        "name": "Mauritania10n",
        "class": "noneuclidean",
        "path": "data/instances/noneuclidean/Mauritania10n.car",
        "scenario": "all",
        "scenario_source": "dynamic",
        "description": "",
        "cities": "10",
        "cars": "3",
        "restricted_city_count": "0",
        "available_pair_count": "30",
        "total_possible_pairs": "30",
        "availability_signature": "all",
        "algorithm": "grasp_vnd",
        "run": "0",
        "seed": "1000",
        "cost": "123",
        "exact_cost": "120",
        "gap_to_exact_percent": "2.5",
        "evaluations": "600",
        "elapsed_s": "0.1",
        "budget_exhausted": "true",
        "work_units_kind": "solution_cost_calls",
        "evidence_label": "new_variant_heuristic_result",
        "analysis_scope": "test_scope",
        "status": "ok",
    }
    row.update(overrides or {})
    return ",".join(columns) + "\n" + ",".join(row[column] for column in columns) + "\n"


def _hard_budget_raw_csv(
    overrides: dict[str, str] | None = None,
    *,
    omit: set[str] | None = None,
) -> str:
    columns = [
        "protocol_label",
        "algorithm",
        "config_label",
        "name",
        "class",
        "path",
        "cities",
        "cars",
        "run",
        "seed",
        "best_cost",
        "exact_cost",
        "gap_to_exact_percent",
        "elapsed_s",
        "evaluations",
        "max_evaluations",
        "budget_exhausted",
        "over_budget",
        "work_units_kind",
        "evidence_label",
        "analysis_scope",
        "status",
    ]
    row = {
        "protocol_label": "hard_budget_contract_unit",
        "algorithm": "ils",
        "config_label": "ils_p2_block_default",
        "name": "Mauritania10n",
        "class": "noneuclidean",
        "path": "data/instances/noneuclidean/Mauritania10n.car",
        "cities": "10",
        "cars": "2",
        "run": "0",
        "seed": "20260612",
        "best_cost": "612",
        "exact_cost": "612",
        "gap_to_exact_percent": "0.0",
        "elapsed_s": "0.1",
        "evaluations": "600",
        "max_evaluations": "600",
        "budget_exhausted": "true",
        "over_budget": "false",
        "work_units_kind": "solution_cost_calls",
        "evidence_label": "new_heuristic_result",
        "analysis_scope": "test_scope",
        "status": "ok",
    }
    row.update(overrides or {})
    omitted = omit or set()
    kept_columns = [column for column in columns if column not in omitted]
    return ",".join(kept_columns) + "\n" + ",".join(row[column] for column in kept_columns) + "\n"


def _instance_class_behavior_csv(
    overrides: dict[str, str] | None = None,
    *,
    omit: set[str] | None = None,
) -> str:
    columns = [
        "protocol_label",
        "instance_class",
        "city_count_band",
        "car_count_band",
        "scenario_label",
        "algorithm",
        "config_label",
        "instances",
        "runs",
        "mean_cost",
        "median_cost",
        "mean_gap_to_exact_percent",
        "mean_elapsed_s",
        "mean_evaluations",
        "exact_match_frequency",
        "best_solution_frequency",
        "work_units_kind",
        "evidence_label",
        "analysis_scope",
    ]
    row = {
        "protocol_label": "class_behavior_unit",
        "instance_class": "noneuclidean",
        "city_count_band": "10-14",
        "car_count_band": "2-5",
        "scenario_label": "base",
        "algorithm": "ils",
        "config_label": "ils_p2_block_default",
        "instances": "17",
        "runs": "170",
        "mean_cost": "700.5",
        "median_cost": "700.0",
        "mean_gap_to_exact_percent": "1.25",
        "mean_elapsed_s": "0.05",
        "mean_evaluations": "600",
        "exact_match_frequency": "0.4",
        "best_solution_frequency": "0.5",
        "work_units_kind": "solution_cost_calls",
        "evidence_label": "new_heuristic_result",
        "analysis_scope": "test_scope",
    }
    row.update(overrides or {})
    omitted = omit or set()
    kept_columns = [column for column in columns if column not in omitted]
    return ",".join(kept_columns) + "\n" + ",".join(row[column] for column in kept_columns) + "\n"


def _generic_pairwise_summary_csv(overrides: dict[str, str] | None = None) -> str:
    columns = [
        "first_algorithm",
        "second_algorithm",
        "paired_runs",
        "first_better_runs",
        "second_better_runs",
        "tie_runs",
        "mean_delta_cost_first_minus_second",
        "work_units_kind",
        "evidence_label",
    ]
    row = {
        "first_algorithm": "grasp_vnd",
        "second_algorithm": "ils_p2_block_default",
        "paired_runs": "10",
        "first_better_runs": "3",
        "second_better_runs": "4",
        "tie_runs": "3",
        "mean_delta_cost_first_minus_second": "-1.5",
        "work_units_kind": "solution_cost_calls",
        "evidence_label": "new_heuristic_result",
    }
    row.update(overrides or {})
    return ",".join(columns) + "\n" + ",".join(row[column] for column in columns) + "\n"


def _hard_budget_summary_csv(overrides: dict[str, str] | None = None) -> str:
    columns = [
        "protocol_label",
        "algorithm",
        "config_label",
        "instances",
        "total_runs",
        "mean_run_cost",
        "mean_run_gap_to_exact_percent",
        "work_units_kind",
        "evidence_label",
        "analysis_scope",
    ]
    row = {
        "protocol_label": "experiment",
        "algorithm": "grasp_vnd",
        "config_label": "grasp_rcl2_lsp1",
        "instances": "3",
        "total_runs": "30",
        "mean_run_cost": "100.5",
        "mean_run_gap_to_exact_percent": "1.25",
        "work_units_kind": "solution_cost_calls",
        "evidence_label": "new_heuristic_result",
        "analysis_scope": "test_scope",
    }
    row.update(overrides or {})
    return ",".join(columns) + "\n" + ",".join(row[column] for column in columns) + "\n"


def _hard_budget_runs_csv(row_count: int = 30) -> str:
    columns = ["protocol_label", "algorithm", "config_label", "name"]
    names = ["A10n", "B10n", "C10n"]
    rows = []
    for index in range(row_count):
        rows.append(["experiment", "grasp_vnd", "grasp_rcl2_lsp1", names[index % len(names)]])
    return ",".join(columns) + "\n" + "\n".join(",".join(row) for row in rows) + "\n"


def _readiness_manifest(overrides: dict[str, object] | None = None) -> dict[str, object]:
    manifest: dict[str, object] = {
        "audit_label": "research_platform_readiness_v1",
        "status": "active",
        "evidence_label": "diagnostic_evidence",
        "overall_assessment": "ready_for_incremental_noneuclidean_research_not_goal_complete",
        "evidence_classes": [
            "paper_claim",
            "validated_compatibility",
            "validated_reproduction",
            "diagnostic_evidence",
            "new_heuristic_result",
            "new_variant_model_scaffold",
            "new_variant_exact_result",
            "new_variant_heuristic_support",
            "new_variant_heuristic_result",
            "new_variant_heuristic_result_without_exact_reference",
            "hypothesis",
        ],
        "scientific_tracks": [
            {
                "track": "sbpo_noneuclidean_explicit_matrix",
                "status": "primary_validation_ready",
            },
            {
                "track": "sbpo_euclidean_euc2d_vector",
                "status": "historical_comparability_limited",
                "limits": ["do not claim Euclidean reproduction"],
            },
        ],
        "research_axes": [
            {"axis": "metaheuristics"},
            {"axis": "local_search"},
            {"axis": "problem_variations"},
            {"axis": "experiment_infrastructure"},
        ],
        "recommended_next_sessions": [
            {
                "axis": "metaheuristics",
                "name": "metaheuristic_next",
                "required_gate": "docs/reproducibility/metaheuristic-experiment-gate.md",
            },
            {
                "axis": "local_search",
                "name": "local_search_next",
                "required_gate": "docs/reproducibility/local-search-move-ablation-gate.md",
            },
            {
                "axis": "problem_variations",
                "name": "variation_next",
                "required_gate": "docs/reproducibility/problem-variation-formalization-gate.md",
            },
            {"axis": "experiment_infrastructure", "name": "infrastructure_next"},
        ],
        "minimum_next_session_gates": list(hygiene.REQUIRED_READINESS_GATES),
        "anti_claims": [
            "Do not claim the broad project objective is complete.",
            "Do not claim Euclidean reproduction is complete.",
            "Do not label new variant results as SBPO 2025 reproduction.",
        ],
    }
    manifest.update(overrides or {})
    return manifest


def _readiness_handoff_text(doc_path: str, omitted_term: str | None = None) -> str:
    terms: list[str] = []
    for gate in hygiene.REQUIRED_READINESS_GATES:
        for term in hygiene.READINESS_HANDOFF_GATE_TERMS[doc_path][gate]:
            if term != omitted_term:
                terms.append(term)
    return "\n".join(terms)


def _write_readiness_handoff_docs(
    root: Path,
    *,
    omitted_doc_path: str | None = None,
    omitted_term: str | None = None,
) -> None:
    for doc_path in hygiene.READINESS_HANDOFF_GATE_TERMS:
        path = root / doc_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            _readiness_handoff_text(
                doc_path,
                omitted_term if doc_path == omitted_doc_path else None,
            ),
            encoding="utf-8",
        )


def _write_research_cycle_template_fixture(
    root: Path,
    *,
    protocol_overrides: dict[str, object] | None = None,
    markdown_text: str | None = None,
) -> Path:
    protocol = json.loads(
        (ROOT / hygiene.RESEARCH_CYCLE_TEMPLATE_PROTOCOL_PATH).read_text(encoding="utf-8")
    )
    protocol.update(protocol_overrides or {})
    report_path = root / protocol["report"]
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        markdown_text
        if markdown_text is not None
        else (ROOT / protocol["report"]).read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    protocol_path = root / "research_cycle_template.json"
    protocol_path.write_text(json.dumps(protocol), encoding="utf-8")
    return protocol_path


def _write_research_cycle_protocol_copy(root: Path) -> Path:
    protocol_path = root / hygiene.RESEARCH_CYCLE_TEMPLATE_PROTOCOL_PATH
    protocol_path.parent.mkdir(parents=True, exist_ok=True)
    protocol_path.write_text(
        (ROOT / hygiene.RESEARCH_CYCLE_TEMPLATE_PROTOCOL_PATH).read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    return protocol_path


def _write_baseline_manifest_copy(root: Path) -> Path:
    manifest_path = root / hygiene.BASELINE_MANIFEST_PATH
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        (ROOT / hygiene.BASELINE_MANIFEST_PATH).read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    return manifest_path


def _write_generated_research_cycle_record(root: Path) -> Path:
    _write_research_cycle_protocol_copy(root)
    _write_baseline_manifest_copy(root)
    record_path = root / "docs" / "reproducibility" / "research-cycle-demo.md"
    record_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "create_research_cycle_record.py"),
            "--root",
            str(root),
            "--cycle-label",
            "demo-cycle",
            "--axis",
            "metaheuristics",
            "--date",
            "2026-06-12",
            "--output",
            str(record_path),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return record_path


def _write_generated_queued_metaheuristic_record(root: Path) -> Path:
    return _write_generated_queued_record(
        root,
        cycle_label="next-metaheuristic-experiment",
        axis="metaheuristics",
        file_name="research-cycle-next-metaheuristic-experiment.md",
    )


def _write_generated_queued_record(
    root: Path,
    *,
    cycle_label: str,
    axis: str,
    file_name: str,
) -> Path:
    _write_research_cycle_protocol_copy(root)
    _write_baseline_manifest_copy(root)
    queue_path = root / hygiene.RESEARCH_CYCLE_QUEUE_PROTOCOL_PATH
    queue_path.parent.mkdir(parents=True, exist_ok=True)
    queue_path.write_text(
        (ROOT / hygiene.RESEARCH_CYCLE_QUEUE_PROTOCOL_PATH).read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    record_path = root / "docs" / "reproducibility" / file_name
    record_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "create_research_cycle_record.py"),
            "--root",
            str(root),
            "--cycle-label",
            cycle_label,
            "--axis",
            axis,
            "--date",
            "2026-06-12",
            "--output",
            str(record_path),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return record_path


def _write_research_cycle_queue_fixture(
    root: Path,
    *,
    overrides: dict[str, object] | None = None,
    mutate_cycles: object | None = None,
) -> Path:
    queue = json.loads((ROOT / hygiene.RESEARCH_CYCLE_QUEUE_PROTOCOL_PATH).read_text(encoding="utf-8"))
    queue.update(overrides or {})
    if callable(mutate_cycles):
        mutate_cycles(queue["queued_cycles"])

    queue_path = root / hygiene.RESEARCH_CYCLE_QUEUE_PROTOCOL_PATH
    queue_path.parent.mkdir(parents=True, exist_ok=True)
    queue_path.write_text(json.dumps(queue), encoding="utf-8")

    for path_text in [
        queue["baseline_manifest"],
        *(cycle["required_gate"] for cycle in queue["queued_cycles"]),
        *(cycle["starter_record"] for cycle in queue["queued_cycles"]),
    ]:
        path = root / path_text
        path.parent.mkdir(parents=True, exist_ok=True)
        if path_text == queue["baseline_manifest"]:
            path.write_text((ROOT / path_text).read_text(encoding="utf-8"), encoding="utf-8")
        else:
            path.write_text("placeholder\n", encoding="utf-8")
    for cycle in queue["queued_cycles"]:
        template = cycle.get("execution_template")
        template_paths: list[object] = []
        if isinstance(template, dict):
            template_paths.extend(
                [
                    template.get("runner"),
                    template.get("pairwise_analyzer"),
                    template.get("exact_source"),
                    template.get("scenario_config"),
                    *template.get("smoke_instances", []),
                    *template.get("instances", []),
                ]
            )
        contract = cycle.get("orientation_contract")
        if isinstance(contract, dict):
            template_paths.extend(contract.get("smoke_instances", []))
        for path_text in template_paths:
            if not isinstance(path_text, str) or not path_text:
                continue
            path = root / path_text
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("placeholder\n", encoding="utf-8")
    return queue_path


def _cycle_by_label(cycles: list[dict[str, object]], label: str) -> dict[str, object]:
    for cycle in cycles:
        if cycle.get("cycle_label") == label:
            return cycle
    raise AssertionError(f"missing research-cycle fixture label: {label}")


def _hard_budget_summary_with_direct_metrics_csv(
    overrides: dict[str, str] | None = None,
) -> str:
    columns = [
        "protocol_label",
        "algorithm",
        "config_label",
        "instances",
        "total_runs",
        "exact_best_instances",
        "run_level_exact_matches",
        "budget_exhausted_runs",
        "over_budget_runs",
        "mean_run_cost",
        "mean_run_gap_to_exact_percent",
        "work_units_kind",
        "evidence_label",
        "analysis_scope",
    ]
    row = {
        "protocol_label": "experiment",
        "algorithm": "grasp_vnd",
        "config_label": "grasp_rcl2_lsp1",
        "instances": "3",
        "total_runs": "6",
        "exact_best_instances": "3",
        "run_level_exact_matches": "3",
        "budget_exhausted_runs": "4",
        "over_budget_runs": "1",
        "mean_run_cost": "100.5",
        "mean_run_gap_to_exact_percent": "1.0",
        "work_units_kind": "solution_cost_calls",
        "evidence_label": "new_heuristic_result",
        "analysis_scope": "test_scope",
    }
    row.update(overrides or {})
    return ",".join(columns) + "\n" + ",".join(row[column] for column in columns) + "\n"


def _hard_budget_runs_with_direct_metrics_csv() -> str:
    columns = [
        "protocol_label",
        "algorithm",
        "config_label",
        "name",
        "gap_to_exact_percent",
        "budget_exhausted",
        "over_budget",
    ]
    rows = [
        ["experiment", "grasp_vnd", "grasp_rcl2_lsp1", "A10n", "0.0", "True", "False"],
        ["experiment", "grasp_vnd", "grasp_rcl2_lsp1", "A10n", "1.0", "True", "False"],
        ["experiment", "grasp_vnd", "grasp_rcl2_lsp1", "B10n", "0.0", "True", "True"],
        ["experiment", "grasp_vnd", "grasp_rcl2_lsp1", "B10n", "2.0", "False", "False"],
        ["experiment", "grasp_vnd", "grasp_rcl2_lsp1", "C10n", "0.0", "False", "False"],
        ["experiment", "grasp_vnd", "grasp_rcl2_lsp1", "C10n", "3.0", "True", "False"],
    ]
    return ",".join(columns) + "\n" + "\n".join(",".join(row) for row in rows) + "\n"


def _hard_budget_summary_with_continuous_metrics_csv(
    overrides: dict[str, str] | None = None,
) -> str:
    columns = [
        "protocol_label",
        "algorithm",
        "config_label",
        "instances",
        "total_runs",
        "mean_run_cost",
        "mean_run_gap_to_exact_percent",
        "median_run_gap_to_exact_percent",
        "worst_run_gap_to_exact_percent",
        "mean_time_s",
        "mean_evaluations",
        "median_evaluations",
        "stdev_evaluations",
        "max_observed_evaluations",
        "work_units_kind",
        "evidence_label",
        "analysis_scope",
    ]
    row = {
        "protocol_label": "experiment",
        "algorithm": "grasp_vnd",
        "config_label": "grasp_rcl2_lsp1",
        "instances": "3",
        "total_runs": "4",
        "mean_run_cost": "103.0",
        "mean_run_gap_to_exact_percent": "1.5",
        "median_run_gap_to_exact_percent": "1.5",
        "worst_run_gap_to_exact_percent": "3.0",
        "mean_time_s": "0.25",
        "mean_evaluations": "25.0",
        "median_evaluations": "25.0",
        "stdev_evaluations": "12.909944487358056",
        "max_observed_evaluations": "40.0",
        "work_units_kind": "solution_cost_calls",
        "evidence_label": "new_heuristic_result",
        "analysis_scope": "test_scope",
    }
    row.update(overrides or {})
    return ",".join(columns) + "\n" + ",".join(row[column] for column in columns) + "\n"


def _hard_budget_runs_with_continuous_metrics_csv() -> str:
    columns = [
        "protocol_label",
        "algorithm",
        "config_label",
        "name",
        "best_cost",
        "gap_to_exact_percent",
        "elapsed_s",
        "evaluations",
    ]
    rows = [
        ["experiment", "grasp_vnd", "grasp_rcl2_lsp1", "A10n", "100.0", "0.0", "0.10", "10"],
        ["experiment", "grasp_vnd", "grasp_rcl2_lsp1", "B10n", "102.0", "1.0", "0.20", "20"],
        ["experiment", "grasp_vnd", "grasp_rcl2_lsp1", "C10n", "104.0", "2.0", "0.30", "30"],
        ["experiment", "grasp_vnd", "grasp_rcl2_lsp1", "A10n", "106.0", "3.0", "0.40", "40"],
    ]
    return ",".join(columns) + "\n" + "\n".join(",".join(row) for row in rows) + "\n"


def _generic_pairwise_source_csv(row_count: int = 10) -> str:
    columns = ["first_algorithm", "second_algorithm", "name"]
    names = ["A10n", "B10n", "C10n"]
    rows = []
    for index in range(row_count):
        rows.append(["grasp_vnd", "ils_p2_block_default", names[index % len(names)]])
    return ",".join(columns) + "\n" + "\n".join(",".join(row) for row in rows) + "\n"


def _generic_pairwise_source_with_relations_csv() -> str:
    columns = [
        "first_algorithm",
        "second_algorithm",
        "name",
        "relation_for_first",
        "first_exact_match",
        "second_exact_match",
    ]
    rows = [
        ["grasp_vnd", "ils_p2_block_default", "A10n", "better", "True", "False"],
        ["grasp_vnd", "ils_p2_block_default", "A10n", "better", "False", "False"],
        ["grasp_vnd", "ils_p2_block_default", "B10n", "better", "False", "True"],
        ["grasp_vnd", "ils_p2_block_default", "B10n", "worse", "False", "True"],
        ["grasp_vnd", "ils_p2_block_default", "C10n", "worse", "False", "False"],
        ["grasp_vnd", "ils_p2_block_default", "C10n", "worse", "True", "False"],
        ["grasp_vnd", "ils_p2_block_default", "A10n", "worse", "False", "False"],
        ["grasp_vnd", "ils_p2_block_default", "B10n", "tie", "False", "False"],
        ["grasp_vnd", "ils_p2_block_default", "C10n", "tie", "False", "False"],
        ["grasp_vnd", "ils_p2_block_default", "A10n", "tie", "False", "False"],
    ]
    return ",".join(columns) + "\n" + "\n".join(",".join(row) for row in rows) + "\n"


def _generic_pairwise_summary_with_continuous_metrics_csv(
    overrides: dict[str, str] | None = None,
) -> str:
    columns = [
        "first_algorithm",
        "second_algorithm",
        "paired_runs",
        "first_better_runs",
        "second_better_runs",
        "tie_runs",
        "mean_delta_cost_first_minus_second",
        "median_delta_cost_first_minus_second",
        "mean_delta_gap_first_minus_second",
        "median_delta_gap_first_minus_second",
        "work_units_kind",
        "evidence_label",
    ]
    row = {
        "first_algorithm": "grasp_vnd",
        "second_algorithm": "ils_p2_block_default",
        "paired_runs": "4",
        "first_better_runs": "1",
        "second_better_runs": "2",
        "tie_runs": "1",
        "mean_delta_cost_first_minus_second": "1.5",
        "median_delta_cost_first_minus_second": "2.0",
        "mean_delta_gap_first_minus_second": "0.15",
        "median_delta_gap_first_minus_second": "0.2",
        "work_units_kind": "solution_cost_calls",
        "evidence_label": "new_heuristic_result",
    }
    row.update(overrides or {})
    return ",".join(columns) + "\n" + ",".join(row[column] for column in columns) + "\n"


def _generic_pairwise_source_with_continuous_metrics_csv() -> str:
    columns = [
        "first_algorithm",
        "second_algorithm",
        "name",
        "relation_for_first",
        "delta_cost_first_minus_second",
        "delta_gap_first_minus_second",
    ]
    rows = [
        ["grasp_vnd", "ils_p2_block_default", "A10n", "better", "-1.0", "-0.1"],
        ["grasp_vnd", "ils_p2_block_default", "B10n", "worse", "1.0", "0.1"],
        ["grasp_vnd", "ils_p2_block_default", "C10n", "worse", "3.0", "0.3"],
        ["grasp_vnd", "ils_p2_block_default", "A10n", "tie", "3.0", "0.3"],
    ]
    return ",".join(columns) + "\n" + "\n".join(",".join(row) for row in rows) + "\n"


def _segment_diagnostic_summary_csv(overrides: dict[str, str] | None = None) -> str:
    columns = [
        "analysis_scope",
        "protocol_label",
        "pair_label",
        "budget_label",
        "scenario",
        "scenario_source",
        "name",
        "runs",
        "first_better_runs",
        "second_better_runs",
        "tie_runs",
        "mean_delta_cost_first_minus_second",
        "median_delta_cost_first_minus_second",
        "mean_delta_gap_first_minus_second",
        "median_delta_gap_first_minus_second",
        "first_mean_solution_segment_count",
        "second_mean_solution_segment_count",
        "mean_delta_solution_segment_count_first_minus_second",
        "first_mean_restricted_segment_start_count",
        "second_mean_restricted_segment_start_count",
        "mean_delta_restricted_segment_start_count_first_minus_second",
        "first_mean_restricted_segment_start_ratio",
        "second_mean_restricted_segment_start_ratio",
        "mean_delta_restricted_segment_start_ratio_first_minus_second",
        "first_mean_available_cars_at_segment_start",
        "second_mean_available_cars_at_segment_start",
        "mean_delta_available_cars_at_segment_start_first_minus_second",
        "restricted_city_positions_differ_runs",
        "segment_start_positions_differ_runs",
        "segment_start_signature_differ_runs",
        "segment_return_signature_differ_runs",
        "work_units_kind",
        "evidence_label",
        "status",
    ]
    row = {
        "analysis_scope": "segment_scope",
        "protocol_label": "segment_protocol",
        "pair_label": "candidate_vs_control",
        "budget_label": "b600",
        "scenario": "all",
        "scenario_source": "named",
        "name": "A10n",
        "runs": "3",
        "first_better_runs": "1",
        "second_better_runs": "1",
        "tie_runs": "1",
        "mean_delta_cost_first_minus_second": "2.0",
        "median_delta_cost_first_minus_second": "4.0",
        "mean_delta_gap_first_minus_second": "0.2",
        "median_delta_gap_first_minus_second": "0.4",
        "first_mean_solution_segment_count": "3.0",
        "second_mean_solution_segment_count": "3.0",
        "mean_delta_solution_segment_count_first_minus_second": "0.0",
        "first_mean_restricted_segment_start_count": "1.0",
        "second_mean_restricted_segment_start_count": "1.0",
        "mean_delta_restricted_segment_start_count_first_minus_second": "0.0",
        "first_mean_restricted_segment_start_ratio": "0.5",
        "second_mean_restricted_segment_start_ratio": "0.5",
        "mean_delta_restricted_segment_start_ratio_first_minus_second": "0.0",
        "first_mean_available_cars_at_segment_start": "3.0",
        "second_mean_available_cars_at_segment_start": "3.0",
        "mean_delta_available_cars_at_segment_start_first_minus_second": "0.0",
        "restricted_city_positions_differ_runs": "1",
        "segment_start_positions_differ_runs": "2",
        "segment_start_signature_differ_runs": "1",
        "segment_return_signature_differ_runs": "2",
        "work_units_kind": "solution_cost_calls",
        "evidence_label": "diagnostic_evidence",
        "status": "ok",
    }
    row.update(overrides or {})
    return ",".join(columns) + "\n" + ",".join(row[column] for column in columns) + "\n"


def _segment_diagnostic_pairwise_source_csv() -> str:
    columns = [
        "analysis_scope",
        "protocol_label",
        "pair_label",
        "budget_label",
        "scenario",
        "scenario_source",
        "name",
        "relation_for_first",
        "delta_cost_first_minus_second",
        "delta_gap_first_minus_second",
        "first_solution_segment_count",
        "second_solution_segment_count",
        "delta_solution_segment_count_first_minus_second",
        "first_restricted_segment_start_count",
        "second_restricted_segment_start_count",
        "delta_restricted_segment_start_count_first_minus_second",
        "first_restricted_segment_start_ratio",
        "second_restricted_segment_start_ratio",
        "delta_restricted_segment_start_ratio_first_minus_second",
        "first_mean_available_cars_at_segment_start",
        "second_mean_available_cars_at_segment_start",
        "delta_mean_available_cars_at_segment_start_first_minus_second",
        "first_restricted_city_positions",
        "second_restricted_city_positions",
        "first_segment_start_positions",
        "second_segment_start_positions",
        "first_segment_start_signature",
        "second_segment_start_signature",
        "first_segment_return_signature",
        "second_segment_return_signature",
    ]
    common = [
        "segment_scope",
        "segment_protocol",
        "candidate_vs_control",
        "b600",
        "all",
        "named",
        "A10n",
    ]
    rows = [
        common
        + [
            "better",
            "-2.0",
            "-0.2",
            "2.0",
            "2.0",
            "0.0",
            "1.0",
            "0.0",
            "1.0",
            "0.5",
            "0.0",
            "0.5",
            "2.0",
            "2.0",
            "0.0",
            "same",
            "same",
            "p1",
            "p2",
            "sig-a",
            "sig-b",
            "ret-a",
            "ret-b",
        ],
        common
        + [
            "worse",
            "4.0",
            "0.4",
            "3.0",
            "2.0",
            "1.0",
            "0.0",
            "1.0",
            "-1.0",
            "0.0",
            "0.5",
            "-0.5",
            "3.0",
            "2.0",
            "1.0",
            "left",
            "right",
            "p1",
            "p1",
            "sig-c",
            "sig-c",
            "ret-c",
            "ret-c",
        ],
        common
        + [
            "tie",
            "4.0",
            "0.4",
            "4.0",
            "5.0",
            "-1.0",
            "2.0",
            "2.0",
            "0.0",
            "1.0",
            "1.0",
            "0.0",
            "4.0",
            "5.0",
            "-1.0",
            "",
            "",
            "p3",
            "p4",
            "sig-d",
            "sig-d",
            "ret-d",
            "ret-e",
        ],
    ]
    return ",".join(columns) + "\n" + "\n".join(",".join(row) for row in rows) + "\n"


class ReproducibilityHygieneTests(unittest.TestCase):
    def test_current_workspace_passes_hygiene_validator(self) -> None:
        issues = hygiene.validate_workspace(ROOT)
        errors = [issue for issue in issues if issue.severity == "error"]
        self.assertEqual(errors, [])

    def test_cli_json_reports_ok_for_current_workspace(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--json"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["error_count"], 0)
        self.assertGreaterEqual(payload["checked_protocols"], 1)
        self.assertGreaterEqual(payload["checked_protocol_contracts"], 1)
        self.assertGreaterEqual(payload["checked_baseline_manifests"], 1)
        self.assertGreaterEqual(payload["checked_evidence_anchor_rows"], 1)
        self.assertGreaterEqual(payload["checked_research_cycle_queues"], 1)
        self.assertGreaterEqual(payload["checked_artifact_index_paths"], 1)
        self.assertGreaterEqual(payload["checked_markdown_files"], 1)

    def test_cli_json_reports_ok_for_current_workspace_with_csv_schemas(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--include-csv", "--json"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["error_count"], 0)
        self.assertGreaterEqual(payload["checked_result_csvs"], 1)

    def test_protocol_rejects_unknown_evidence_label(self) -> None:
        with TemporaryDirectory() as directory:
            protocol_path = Path(directory) / "bad.json"
            protocol_path.write_text(
                json.dumps({"evidence_label": "unsupported_claim"}),
                encoding="utf-8",
            )

            issues = hygiene.validate_protocol_file(protocol_path, Path(directory))

        self.assertTrue(any("unknown evidence label" in issue.message for issue in issues))

    def test_protocol_rejects_missing_euclidean_boundary(self) -> None:
        with TemporaryDirectory() as directory:
            protocol_path = Path(directory) / "bad.json"
            protocol_path.write_text(
                json.dumps(
                    {
                        "evidence_label": "new_heuristic_result",
                        "validation_track": {"instance_class": "noneuclidean"},
                    }
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_protocol_file(protocol_path, Path(directory))

        self.assertTrue(any("euclidean_status" in issue.message for issue in issues))

    def test_protocol_rejects_skip_exact_without_forbidden_gap_claim(self) -> None:
        with TemporaryDirectory() as directory:
            protocol_path = Path(directory) / "bad.json"
            protocol_path.write_text(
                json.dumps(
                    {
                        "evidence_label": "new_variant_heuristic_result_without_exact_reference",
                        "exact_reference_policy": {
                            "skip_exact": True,
                            "forbidden_claims": ["Do not overstate this run."],
                        },
                    }
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_protocol_file(protocol_path, Path(directory))

        self.assertTrue(any("skip_exact policy" in issue.message for issue in issues))

    def test_protocol_rejects_missing_referenced_report(self) -> None:
        with TemporaryDirectory() as directory:
            protocol_path = Path(directory) / "bad.json"
            protocol_path.write_text(
                json.dumps(
                    {
                        "evidence_label": "diagnostic_evidence",
                        "report": "docs/reproducibility/missing-report.md",
                    }
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_protocol_file(protocol_path, Path(directory))

        self.assertTrue(any("references missing path" in issue.message for issue in issues))

    def test_protocol_contract_accepts_minimum_execution_protocol(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            protocol_path = root / "good.json"
            protocol_path.write_text(
                json.dumps(
                    {
                        "protocol_label": "demo_protocol",
                        "date": "2026-06-12",
                        "status": "active",
                        "evidence_label": "new_heuristic_result",
                        "validation_track": {
                            "instance_class": "noneuclidean",
                            "euclidean_status": "excluded because unresolved",
                        },
                        "work_units_kind": "solution_cost_calls",
                        "recommended_command": "python scripts/run_demo.py",
                    }
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_protocol_file(protocol_path, root)

        self.assertEqual(issues, [])

    def test_protocol_contract_accepts_literature_source_rows_work_unit(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            protocol_path = root / "good.json"
            protocol_path.write_text(
                json.dumps(
                    {
                        "protocol_label": "literature_protocol",
                        "date": "2026-06-12",
                        "status": "active",
                        "evidence_label": "diagnostic_evidence",
                        "validation_track": {
                            "instance_class": "noneuclidean",
                            "euclidean_status": "excluded because unresolved",
                        },
                        "work_units_kind": "literature_source_rows",
                        "recommended_command": "python scripts/inspect_direct_benchmark_extraction.py --list",
                    }
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_protocol_file(protocol_path, root)

        self.assertEqual(issues, [])

    def test_protocol_contract_accepts_research_hypothesis_rows_work_unit(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            protocol_path = root / "good.json"
            protocol_path.write_text(
                json.dumps(
                    {
                        "protocol_label": "hypothesis_registry",
                        "date": "2026-06-12",
                        "status": "active",
                        "evidence_label": "diagnostic_evidence",
                        "validation_track": {
                            "instance_class": "noneuclidean",
                            "euclidean_status": "excluded because unresolved",
                        },
                        "work_units_kind": "research_hypothesis_rows",
                        "recommended_command": "python scripts/inspect_research_hypotheses.py --list",
                    }
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_protocol_file(protocol_path, root)

        self.assertEqual(issues, [])

    def test_protocol_contract_rejects_missing_required_metadata(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            protocol_path = root / "bad.json"
            protocol_path.write_text(
                json.dumps(
                    {
                        "protocol_label": "demo_protocol",
                        "date": "2026-06-12",
                        "status": "active",
                        "evidence_label": "new_heuristic_result",
                        "work_units_kind": "solution_cost_calls",
                        "recommended_command": "python scripts/run_demo.py",
                    }
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_protocol_file(protocol_path, root)

        self.assertTrue(any("validation_track" in issue.message for issue in issues))

    def test_protocol_contract_rejects_missing_operational_instruction(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            protocol_path = root / "bad.json"
            protocol_path.write_text(
                json.dumps(
                    {
                        "protocol_label": "demo_protocol",
                        "date": "2026-06-12",
                        "status": "active",
                        "evidence_label": "new_heuristic_result",
                        "validation_track": {
                            "instance_class": "noneuclidean",
                            "euclidean_status": "excluded because unresolved",
                        },
                        "work_units_kind": "solution_cost_calls",
                    }
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_protocol_file(protocol_path, root)

        self.assertTrue(any("recommended command" in issue.message for issue in issues))

    def test_protocol_contract_rejects_unknown_status_and_work_units(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            protocol_path = root / "bad.json"
            protocol_path.write_text(
                json.dumps(
                    {
                        "protocol_label": "demo_protocol",
                        "date": "2026-06-12",
                        "status": "done_forever",
                        "evidence_label": "new_heuristic_result",
                        "validation_track": {
                            "instance_class": "noneuclidean",
                            "euclidean_status": "excluded because unresolved",
                        },
                        "work_units_kind": "wall_clock_only",
                        "recommended_command": "python scripts/run_demo.py",
                    }
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_protocol_file(protocol_path, root)

        self.assertTrue(any("unknown status" in issue.message for issue in issues))
        self.assertTrue(any("unknown work_units_kind" in issue.message for issue in issues))

    def test_protocol_contract_accepts_repeated_run_seed_and_outputs(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            output_path = root / "experiments" / "runs" / "demo.csv"
            output_path.parent.mkdir(parents=True)
            output_path.write_text("name,cost\nA,1\n", encoding="utf-8")
            protocol_path = root / "good.json"
            protocol_path.write_text(
                json.dumps(
                    {
                        "protocol_label": "demo_protocol",
                        "date": "2026-06-12",
                        "status": "executed",
                        "evidence_label": "new_heuristic_result",
                        "validation_track": {
                            "instance_class": "noneuclidean",
                            "euclidean_status": "excluded because unresolved",
                        },
                        "work_units_kind": "solution_cost_calls",
                        "seed_base": 20260612,
                        "runs_per_instance": 10,
                        "recommended_command": "python scripts/run_demo.py",
                        "outputs_after_execution": {
                            "raw_runs": "experiments/runs/demo.csv",
                        },
                    }
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_protocol_file(protocol_path, root)

        self.assertEqual(issues, [])

    def test_protocol_contract_rejects_repeated_run_without_seed_policy(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            protocol_path = root / "bad.json"
            protocol_path.write_text(
                json.dumps(
                    {
                        "protocol_label": "demo_protocol",
                        "date": "2026-06-12",
                        "status": "executed",
                        "evidence_label": "new_heuristic_result",
                        "validation_track": {
                            "instance_class": "noneuclidean",
                            "euclidean_status": "excluded because unresolved",
                        },
                        "work_units_kind": "solution_cost_calls",
                        "runs_per_instance": 10,
                        "recommended_command": "python scripts/run_demo.py",
                        "outputs_after_execution": {
                            "raw_runs": "experiments/runs/demo.csv",
                        },
                    }
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_protocol_file(protocol_path, root)

        self.assertTrue(any("seed_base or seed_policy" in issue.message for issue in issues))

    def test_protocol_contract_rejects_repeated_execution_without_structured_outputs(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            protocol_path = root / "bad.json"
            protocol_path.write_text(
                json.dumps(
                    {
                        "protocol_label": "demo_protocol",
                        "date": "2026-06-12",
                        "status": "executed",
                        "evidence_label": "new_heuristic_result",
                        "validation_track": {
                            "instance_class": "noneuclidean",
                            "euclidean_status": "excluded because unresolved",
                        },
                        "work_units_kind": "solution_cost_calls",
                        "seed_base": 20260612,
                        "runs_per_instance": 10,
                        "recommended_command": "python scripts/run_demo.py",
                    }
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_protocol_file(protocol_path, root)

        self.assertTrue(any("outputs_after_execution" in issue.message for issue in issues))

    def test_readiness_manifest_accepts_current_contract(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = root / "readiness.json"
            manifest_path.write_text(json.dumps(_readiness_manifest()), encoding="utf-8")

            issues = hygiene.validate_readiness_manifest_file(manifest_path, root)

        self.assertEqual(issues, [])

    def test_readiness_manifest_rejects_missing_minimum_gate(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            gates = list(hygiene.REQUIRED_READINESS_GATES)
            gates.remove("keep Euclidean claims diagnostic or local-semantics-only")
            manifest_path = root / "readiness.json"
            manifest_path.write_text(
                json.dumps(_readiness_manifest({"minimum_next_session_gates": gates})),
                encoding="utf-8",
            )

            issues = hygiene.validate_readiness_manifest_file(manifest_path, root)

        self.assertTrue(any("minimum_next_session_gates drifted" in issue.message for issue in issues))

    def test_readiness_manifest_rejects_euclidean_promotion(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = root / "readiness.json"
            manifest_path.write_text(
                json.dumps(
                    _readiness_manifest(
                        {
                            "scientific_tracks": [
                                {
                                    "track": "sbpo_noneuclidean_explicit_matrix",
                                    "status": "primary_validation_ready",
                                },
                                {
                                    "track": "sbpo_euclidean_euc2d_vector",
                                    "status": "primary_validation_ready",
                                    "limits": [],
                                },
                            ],
                        }
                    )
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_readiness_manifest_file(manifest_path, root)

        self.assertTrue(
            any("Euclidean track as historical_comparability_limited" in issue.message for issue in issues)
        )
        self.assertTrue(any("forbid reproduction claims" in issue.message for issue in issues))

    def test_readiness_manifest_rejects_missing_recommended_axis(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = root / "readiness.json"
            manifest = _readiness_manifest()
            manifest["recommended_next_sessions"] = [
                {
                    "axis": "metaheuristics",
                    "name": "metaheuristic_next",
                    "required_gate": "docs/reproducibility/metaheuristic-experiment-gate.md",
                },
                {
                    "axis": "problem_variations",
                    "name": "variation_next",
                    "required_gate": "docs/reproducibility/problem-variation-formalization-gate.md",
                },
                {"axis": "experiment_infrastructure", "name": "infrastructure_next"},
            ]
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            issues = hygiene.validate_readiness_manifest_file(manifest_path, root)

        self.assertTrue(any("recommended_next_sessions is missing axes" in issue.message for issue in issues))
        self.assertTrue(any("local_search" in issue.message for issue in issues))

    def test_readiness_manifest_rejects_missing_recommended_axis_gate(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = root / "readiness.json"
            manifest = _readiness_manifest()
            for session in manifest["recommended_next_sessions"]:
                if session["axis"] == "metaheuristics":
                    session.pop("required_gate", None)
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            issues = hygiene.validate_readiness_manifest_file(manifest_path, root)

        self.assertTrue(
            any("metaheuristic-experiment-gate.md for axis metaheuristics" in issue.message for issue in issues)
        )

    def test_research_cycle_template_accepts_current_contract(self) -> None:
        issues = hygiene.validate_research_cycle_template(ROOT)

        self.assertEqual(issues, [])

    def test_research_cycle_template_rejects_missing_markdown_section(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            markdown = (ROOT / "docs/reproducibility/research-cycle-record-template.md").read_text(
                encoding="utf-8"
            )
            protocol_path = _write_research_cycle_template_fixture(
                root,
                markdown_text=markdown.replace("## Validation Set\n", ""),
            )

            issues = hygiene.validate_research_cycle_template_file(protocol_path, root)

        self.assertTrue(any("missing sections" in issue.message for issue in issues))
        self.assertTrue(any("validation_set" in issue.message for issue in issues))

    def test_research_cycle_template_rejects_missing_required_field_token(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            markdown = (ROOT / "docs/reproducibility/research-cycle-record-template.md").read_text(
                encoding="utf-8"
            )
            protocol_path = _write_research_cycle_template_fixture(
                root,
                markdown_text=markdown.replace("`raw_csv` Raw CSV:", "Raw CSV:"),
            )

            issues = hygiene.validate_research_cycle_template_file(protocol_path, root)

        self.assertTrue(any("missing required field tokens" in issue.message for issue in issues))
        self.assertTrue(any("raw_csv" in issue.message for issue in issues))

    def test_research_cycle_template_rejects_minimum_gate_drift(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            gates = list(hygiene.REQUIRED_READINESS_GATES)
            gates.remove("keep Euclidean claims diagnostic or local-semantics-only")
            protocol_path = _write_research_cycle_template_fixture(
                root,
                protocol_overrides={"minimum_next_session_gates": gates},
            )

            issues = hygiene.validate_research_cycle_template_file(protocol_path, root)

        self.assertTrue(any("minimum_next_session_gates drifted" in issue.message for issue in issues))
        self.assertTrue(
            any("keep Euclidean claims diagnostic or local-semantics-only" in issue.message
                for issue in issues)
        )

    def test_research_cycle_records_accept_generated_record(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            _write_generated_research_cycle_record(root)

            issues = hygiene.validate_research_cycle_records(root)

        self.assertEqual(issues, [])

    def test_research_cycle_records_reject_missing_required_field_token(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            record_path = _write_generated_research_cycle_record(root)
            record_text = record_path.read_text(encoding="utf-8")
            record_path.write_text(
                record_text.replace("`raw_csv` Raw CSV:", "Raw CSV:"),
                encoding="utf-8",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertTrue(any("missing required field tokens" in issue.message for issue in issues))
        self.assertTrue(any("raw_csv" in issue.message for issue in issues))

    def test_research_cycle_records_reject_benchmark_framing_status_drift(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            record_path = _write_generated_research_cycle_record(root)
            record_text = record_path.read_text(encoding="utf-8")
            record_path.write_text(
                record_text.replace("original_benchmark_inspired_by_sbpo2025", "full_reproduction"),
                encoding="utf-8",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertTrue(
            any("benchmark_framing_status must be original_benchmark_inspired_by_sbpo2025" in issue.message
                for issue in issues)
        )

    def test_research_cycle_records_reject_benchmark_framing_report_drift(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            record_path = _write_generated_research_cycle_record(root)
            record_text = record_path.read_text(encoding="utf-8")
            record_path.write_text(
                record_text.replace(
                    "docs/reproducibility/original-benchmark-framing.md",
                    "docs/reproducibility/full-reproduction-claim.md",
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertTrue(
            any("benchmark_framing_report must cite docs/reproducibility/original-benchmark-framing.md"
                in issue.message for issue in issues)
        )

    def test_research_cycle_records_reject_unknown_candidate_id(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            record_path = _write_generated_research_cycle_record(root)
            record_text = record_path.read_text(encoding="utf-8")
            record_path.write_text(
                record_text.replace(
                    "TBD; inspect `python scripts/inspect_research_hypotheses.py --list` and choose one candidate_id before execution",
                    "mh_missing_candidate",
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertTrue(any("candidate_id must exist" in issue.message for issue in issues))

    def test_research_cycle_records_reject_infrastructure_sentinel_outside_infrastructure_axis(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            record_path = _write_generated_research_cycle_record(root)
            record_text = record_path.read_text(encoding="utf-8")
            record_path.write_text(
                record_text.replace(
                    "TBD; inspect `python scripts/inspect_research_hypotheses.py --list` and choose one candidate_id before execution",
                    "not_applicable_infrastructure_cycle",
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertTrue(
            any("not_applicable_infrastructure_cycle is valid only" in issue.message for issue in issues)
        )

    def test_research_cycle_records_reject_missing_metrics_contract_reference(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            record_path = _write_generated_research_cycle_record(root)
            record_text = record_path.read_text(encoding="utf-8")
            record_path.write_text(
                record_text.replace(hygiene.EXPERIMENT_METRICS_CONTRACT_PROTOCOL_PATH, "missing_metrics_protocol.json")
                .replace(hygiene.EXPERIMENT_METRICS_CONTRACT_DOC_PATH, "missing-metrics-contract.md"),
                encoding="utf-8",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertTrue(
            any(hygiene.EXPERIMENT_METRICS_CONTRACT_PROTOCOL_PATH in issue.message for issue in issues)
        )
        self.assertTrue(any(hygiene.EXPERIMENT_METRICS_CONTRACT_DOC_PATH in issue.message for issue in issues))

    def test_research_cycle_records_reject_axis_gate_drift(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            record_path = _write_generated_research_cycle_record(root)
            record_text = record_path.read_text(encoding="utf-8")
            record_path.write_text(
                record_text.replace(
                    "docs/reproducibility/metaheuristic-experiment-gate.md",
                    "docs/reproducibility/local-search-move-ablation-gate.md",
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertTrue(any("gate_followed for axis 'metaheuristics'" in issue.message for issue in issues))

    def test_research_cycle_records_reject_missing_exact_reference_artifact(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            record_path = _write_generated_research_cycle_record(root)
            record_text = record_path.read_text(encoding="utf-8")
            record_path.write_text(
                record_text.replace("rust_exact_noneuclidean_upto14", "missing_exact_reference"),
                encoding="utf-8",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertTrue(any("exact_reference_artifact must include" in issue.message for issue in issues))
        self.assertTrue(any("rust_exact_noneuclidean_upto14" in issue.message for issue in issues))

    def test_research_cycle_records_reject_missing_scoped_variant_comparator(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            record_path = _write_generated_research_cycle_record(root)
            record_text = record_path.read_text(encoding="utf-8")
            record_path.write_text(
                record_text.replace(
                    "asymmetric_travel_grasp_vnd_r10_b600_b1200",
                    "missing_scoped_comparator",
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertTrue(any("scoped_variant_comparators must cite" in issue.message for issue in issues))
        self.assertTrue(
            any("asymmetric_travel_grasp_vnd_r10_b600_b1200" in issue.message for issue in issues)
        )

    def test_research_cycle_records_reject_promoting_scoped_comparator_to_global_baseline(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            record_path = _write_generated_research_cycle_record(root)
            record_text = record_path.read_text(encoding="utf-8")
            record_path.write_text(
                record_text.replace("not a global CaRS baseline", "a global CaRS baseline"),
                encoding="utf-8",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertTrue(any("not a global CaRS baseline" in issue.message for issue in issues))

    def test_research_cycle_records_accept_generated_queued_metaheuristic_record(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            _write_generated_queued_metaheuristic_record(root)

            issues = hygiene.validate_research_cycle_records(root)

        self.assertEqual(issues, [])

    def test_research_cycle_records_accept_generated_queued_local_search_record(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            _write_generated_queued_record(
                root,
                cycle_label="local-search-move-ablation-next",
                axis="local_search",
                file_name="research-cycle-local-search-move-ablation-next.md",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertEqual(issues, [])

    def test_research_cycle_records_accept_generated_queued_problem_variation_record(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            _write_generated_queued_record(
                root,
                cycle_label="next-formal-variation",
                axis="problem_variations",
                file_name="research-cycle-next-formal-variation.md",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertEqual(issues, [])

    def test_research_cycle_records_reject_queued_record_missing_execution_template_reference(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            record_path = _write_generated_queued_metaheuristic_record(root)
            record_text = record_path.read_text(encoding="utf-8")
            record_path.write_text(
                record_text.replace("execution_template", "queue template"),
                encoding="utf-8",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertTrue(any("scenario_or_config_path must cite" in issue.message for issue in issues))

    def test_research_cycle_records_reject_queued_record_missing_template_output(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            record_path = _write_generated_queued_metaheuristic_record(root)
            record_text = record_path.read_text(encoding="utf-8")
            record_path.write_text(
                record_text.replace(
                    "experiments/runs/next_metaheuristic_experiment_smoke_by_instance.csv",
                    "experiments/runs/missing_by_instance.csv",
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertTrue(any("output fields must include queue output paths" in issue.message for issue in issues))

    def test_research_cycle_records_reject_queued_record_missing_seed_budget(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            record_path = _write_generated_queued_metaheuristic_record(root)
            record_text = record_path.read_text(encoding="utf-8")
            record_path.write_text(
                record_text.replace("hard_solution_cost_call_next_metaheuristic_experiment_smoke", "missing_budget_note"),
                encoding="utf-8",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertTrue(any("seed_policy and budget_and_stopping" in issue.message for issue in issues))

    def test_research_cycle_records_reject_queued_local_record_missing_orientation_output(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            record_path = _write_generated_queued_record(
                root,
                cycle_label="local-search-move-ablation-next",
                axis="local_search",
                file_name="research-cycle-local-search-move-ablation-next.md",
            )
            record_text = record_path.read_text(encoding="utf-8")
            record_path.write_text(
                record_text.replace(
                    "experiments/runs/local_search_move_ablation_next_pairwise_by_instance.csv",
                    "experiments/runs/local_search_move_ablation_next_missing_pairwise_by_instance.csv",
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertTrue(any("orientation output paths" in issue.message for issue in issues))

    def test_research_cycle_records_reject_queued_variation_record_missing_theory_and_evidence_policy(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            record_path = _write_generated_queued_record(
                root,
                cycle_label="next-formal-variation",
                axis="problem_variations",
                file_name="research-cycle-next-formal-variation.md",
            )
            record_text = record_path.read_text(encoding="utf-8")
            record_path.write_text(
                record_text.replace("docs/theory/", "docs/variation-theory/").replace(
                    "new_variant_model_scaffold",
                    "missing_model_scaffold_label",
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_research_cycle_records(root)

        self.assertTrue(any("scenario_or_config_path must cite" in issue.message for issue in issues))
        self.assertTrue(any("evidence-policy fields" in issue.message for issue in issues))

    def test_research_cycle_queue_accepts_current_contract(self) -> None:
        issues = hygiene.validate_research_cycle_queue(ROOT)

        self.assertEqual(issues, [])

    def test_research_cycle_queue_rejects_missing_non_euclidean_primary_track(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            queue_path = _write_research_cycle_queue_fixture(
                root,
                overrides={
                    "validation_track": {
                        "primary": "euclidean",
                        "euclidean_policy": "diagnostic_only",
                    }
                },
            )

            issues = hygiene.validate_research_cycle_queue_file(queue_path, root)

        self.assertTrue(any("non-Euclidean as primary validation" in issue.message for issue in issues))

    def test_research_cycle_queue_rejects_axis_gate_drift(self) -> None:
        def mutate(cycles: list[dict[str, object]]) -> None:
            cycle = _cycle_by_label(cycles, "local_search_move_ablation_next")
            cycle["required_gate"] = "docs/reproducibility/metaheuristic-experiment-gate.md"

        with TemporaryDirectory() as directory:
            root = Path(directory)
            queue_path = _write_research_cycle_queue_fixture(root, mutate_cycles=mutate)

            issues = hygiene.validate_research_cycle_queue_file(queue_path, root)

        self.assertTrue(any("local-search-move-ablation-gate.md" in issue.message for issue in issues))

    def test_research_cycle_queue_rejects_missing_metaheuristic_control(self) -> None:
        def mutate(cycles: list[dict[str, object]]) -> None:
            cycle = _cycle_by_label(cycles, "next_metaheuristic_experiment")
            cycle["required_controls"] = ["ils_p2_block_default", "grasp_rcl2_lsp1"]

        with TemporaryDirectory() as directory:
            root = Path(directory)
            queue_path = _write_research_cycle_queue_fixture(root, mutate_cycles=mutate)

            issues = hygiene.validate_research_cycle_queue_file(queue_path, root)

        self.assertTrue(any("missing baseline controls" in issue.message for issue in issues))
        self.assertTrue(any("memetic_p50_lp1" in issue.message for issue in issues))

    def test_research_cycle_queue_rejects_control_without_runner_spec(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            queue_path = _write_research_cycle_queue_fixture(root)
            manifest_path = root / hygiene.BASELINE_MANIFEST_PATH
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            for control in manifest["control_registry"]["heuristic_controls"]:
                if control["label"] == "ils_p2_block_default":
                    control.pop("runner_config")
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            issues = hygiene.validate_research_cycle_queue_file(queue_path, root)

        self.assertTrue(any("controls without runner specs" in issue.message for issue in issues))
        self.assertTrue(any("ils_p2_block_default" in issue.message for issue in issues))

    def test_research_cycle_queue_rejects_missing_metaheuristic_execution_template(self) -> None:
        def mutate(cycles: list[dict[str, object]]) -> None:
            cycle = _cycle_by_label(cycles, "next_metaheuristic_experiment")
            cycle.pop("execution_template", None)

        with TemporaryDirectory() as directory:
            root = Path(directory)
            queue_path = _write_research_cycle_queue_fixture(root, mutate_cycles=mutate)

            issues = hygiene.validate_research_cycle_queue_file(queue_path, root)

        self.assertTrue(any("execution_template must be an object" in issue.message for issue in issues))

    def test_research_cycle_queue_rejects_execution_template_without_exact_source(self) -> None:
        def mutate(cycles: list[dict[str, object]]) -> None:
            cycle = _cycle_by_label(cycles, "next_metaheuristic_experiment")
            template = cycle["execution_template"]
            assert isinstance(template, dict)
            template["exact_source"] = "experiments/runs/missing_exact.csv"

        with TemporaryDirectory() as directory:
            root = Path(directory)
            queue_path = _write_research_cycle_queue_fixture(root, mutate_cycles=mutate)

            issues = hygiene.validate_research_cycle_queue_file(queue_path, root)

        self.assertTrue(any("exact_source must use rust_exact_noneuclidean_upto14" in issue.message for issue in issues))

    def test_research_cycle_queue_rejects_execution_template_missing_pairwise_output(self) -> None:
        def mutate(cycles: list[dict[str, object]]) -> None:
            cycle = _cycle_by_label(cycles, "next_metaheuristic_experiment")
            template = cycle["execution_template"]
            assert isinstance(template, dict)
            outputs = template["outputs"]
            assert isinstance(outputs, dict)
            outputs.pop("pairwise_summary")

        with TemporaryDirectory() as directory:
            root = Path(directory)
            queue_path = _write_research_cycle_queue_fixture(root, mutate_cycles=mutate)

            issues = hygiene.validate_research_cycle_queue_file(queue_path, root)

        self.assertTrue(any("outputs missing" in issue.message for issue in issues))
        self.assertTrue(any("pairwise_summary" in issue.message for issue in issues))

    def test_research_cycle_queue_rejects_missing_local_orientation_contract(self) -> None:
        def mutate(cycles: list[dict[str, object]]) -> None:
            cycle = _cycle_by_label(cycles, "local_search_move_ablation_next")
            cycle.pop("orientation_contract", None)

        with TemporaryDirectory() as directory:
            root = Path(directory)
            queue_path = _write_research_cycle_queue_fixture(root, mutate_cycles=mutate)

            issues = hygiene.validate_research_cycle_queue_file(queue_path, root)

        self.assertTrue(any("orientation_contract must be an object" in issue.message for issue in issues))

    def test_research_cycle_queue_rejects_local_orientation_missing_pairwise_output(self) -> None:
        def mutate(cycles: list[dict[str, object]]) -> None:
            cycle = _cycle_by_label(cycles, "local_search_move_ablation_next")
            contract = cycle["orientation_contract"]
            assert isinstance(contract, dict)
            outputs = contract["expected_outputs"]
            assert isinstance(outputs, dict)
            outputs.pop("pairwise_by_instance")

        with TemporaryDirectory() as directory:
            root = Path(directory)
            queue_path = _write_research_cycle_queue_fixture(root, mutate_cycles=mutate)

            issues = hygiene.validate_research_cycle_queue_file(queue_path, root)

        self.assertTrue(any("orientation_contract expected_outputs missing" in issue.message for issue in issues))
        self.assertTrue(any("pairwise_by_instance" in issue.message for issue in issues))

    def test_research_cycle_queue_rejects_local_orientation_bad_output_path(self) -> None:
        def mutate(cycles: list[dict[str, object]]) -> None:
            cycle = _cycle_by_label(cycles, "local_search_move_ablation_next")
            contract = cycle["orientation_contract"]
            assert isinstance(contract, dict)
            outputs = contract["expected_outputs"]
            assert isinstance(outputs, dict)
            outputs["raw"] = "docs/reproducibility/local-search-runs.md"

        with TemporaryDirectory() as directory:
            root = Path(directory)
            queue_path = _write_research_cycle_queue_fixture(root, mutate_cycles=mutate)

            issues = hygiene.validate_research_cycle_queue_file(queue_path, root)

        self.assertTrue(any("must be an experiments/runs CSV" in issue.message for issue in issues))

    def test_research_cycle_queue_rejects_problem_variation_bad_evidence_policy(self) -> None:
        def mutate(cycles: list[dict[str, object]]) -> None:
            cycle = _cycle_by_label(cycles, "next_formal_variation")
            contract = cycle["orientation_contract"]
            assert isinstance(contract, dict)
            policy = contract["evidence_label_policy"]
            assert isinstance(policy, dict)
            policy["theory_or_scaffold"] = "new_heuristic_result"

        with TemporaryDirectory() as directory:
            root = Path(directory)
            queue_path = _write_research_cycle_queue_fixture(root, mutate_cycles=mutate)

            issues = hygiene.validate_research_cycle_queue_file(queue_path, root)

        self.assertTrue(any("theory_or_scaffold must be new_variant_model_scaffold" in issue.message for issue in issues))
        self.assertTrue(any("forbidden labels" in issue.message for issue in issues))

    def test_baseline_manifest_accepts_current_contract(self) -> None:
        issues = hygiene.validate_baseline_manifest(ROOT)

        self.assertEqual(issues, [])

    def test_baseline_manifest_rejects_missing_current_control(self) -> None:
        with TemporaryDirectory() as directory:
            manifest = json.loads((ROOT / hygiene.BASELINE_MANIFEST_PATH).read_text(encoding="utf-8"))
            manifest["control_registry"]["heuristic_controls"] = [
                control
                for control in manifest["control_registry"]["heuristic_controls"]
                if control["label"] != "ils_p2_block_default"
            ]
            manifest_path = Path(directory) / "baseline_manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            issues = hygiene.validate_baseline_manifest_file(manifest_path, ROOT)

        self.assertTrue(any("heuristic_controls is missing controls" in issue.message for issue in issues))

    def test_baseline_manifest_rejects_missing_control_runner_config(self) -> None:
        with TemporaryDirectory() as directory:
            manifest = build_baseline_manifest(ROOT)
            for control in manifest["control_registry"]["heuristic_controls"]:
                if control["label"] == "ils_p2_block_default":
                    control.pop("runner_config")
            manifest_path = Path(directory) / "baseline_manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            issues = hygiene.validate_baseline_manifest_file(manifest_path, ROOT)

        self.assertTrue(any("runner_config must start with ils_p2_block_default:" in issue.message for issue in issues))
        self.assertTrue(any("ils_p2_block_default" in issue.message for issue in issues))

    def test_baseline_manifest_rejects_missing_scoped_variant_comparator(self) -> None:
        with TemporaryDirectory() as directory:
            manifest = json.loads((ROOT / hygiene.BASELINE_MANIFEST_PATH).read_text(encoding="utf-8"))
            manifest["control_registry"]["scoped_variant_comparators"] = []
            manifest_path = Path(directory) / "baseline_manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            issues = hygiene.validate_baseline_manifest_file(manifest_path, ROOT)

        self.assertTrue(
            any("scoped_variant_comparators is missing" in issue.message for issue in issues)
        )
        self.assertTrue(
            any("asymmetric_travel_grasp_vnd_r10_b600_b1200" in issue.message for issue in issues)
        )

    def test_baseline_manifest_rejects_global_status_for_scoped_comparator(self) -> None:
        with TemporaryDirectory() as directory:
            manifest = json.loads((ROOT / hygiene.BASELINE_MANIFEST_PATH).read_text(encoding="utf-8"))
            comparator = manifest["control_registry"]["scoped_variant_comparators"][0]
            comparator["status"] = "current_control"
            manifest_path = Path(directory) / "baseline_manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            issues = hygiene.validate_baseline_manifest_file(manifest_path, ROOT)

        self.assertTrue(any("must not be marked as a global baseline" in issue.message for issue in issues))

    def test_baseline_manifest_rejects_global_evidence_for_scoped_comparator(self) -> None:
        with TemporaryDirectory() as directory:
            manifest = json.loads((ROOT / hygiene.BASELINE_MANIFEST_PATH).read_text(encoding="utf-8"))
            comparator = manifest["control_registry"]["scoped_variant_comparators"][0]
            comparator["evidence_labels"] = ["validated_reproduction", "new_heuristic_result"]
            manifest_path = Path(directory) / "baseline_manifest.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            issues = hygiene.validate_baseline_manifest_file(manifest_path, ROOT)

        self.assertTrue(
            any("must not use global or reproduction evidence labels" in issue.message for issue in issues)
        )

    def test_control_registry_sync_accepts_current_workspace(self) -> None:
        issues = hygiene.validate_control_registry_sync(ROOT)

        self.assertEqual(issues, [])

    def test_control_registry_sync_rejects_readiness_control_drift(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for relative_path in (
                hygiene.BASELINE_MANIFEST_PATH,
                hygiene.RESEARCH_PLATFORM_READINESS_PATH,
                hygiene.METAHEURISTIC_EXPERIMENT_GATE_PATH,
            ):
                target = root / relative_path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text((ROOT / relative_path).read_text(encoding="utf-8"), encoding="utf-8")
            readiness_path = root / hygiene.RESEARCH_PLATFORM_READINESS_PATH
            readiness = json.loads(readiness_path.read_text(encoding="utf-8"))
            for axis in readiness["research_axes"]:
                if axis["axis"] == "metaheuristics":
                    axis["current_controls"] = ["grasp_rcl2_lsp1", "memetic_p50_lp1"]
            readiness_path.write_text(json.dumps(readiness), encoding="utf-8")

            issues = hygiene.validate_control_registry_sync(root)

        self.assertTrue(any(issue.path == hygiene.RESEARCH_PLATFORM_READINESS_PATH for issue in issues))
        self.assertTrue(any("current_controls must match baseline manifest" in issue.message for issue in issues))
        self.assertTrue(any("ils_p2_block_default" in issue.message for issue in issues))

    def test_control_registry_sync_rejects_metaheuristic_gate_control_drift(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for relative_path in (
                hygiene.BASELINE_MANIFEST_PATH,
                hygiene.RESEARCH_PLATFORM_READINESS_PATH,
                hygiene.METAHEURISTIC_EXPERIMENT_GATE_PATH,
            ):
                target = root / relative_path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text((ROOT / relative_path).read_text(encoding="utf-8"), encoding="utf-8")
            gate_path = root / hygiene.METAHEURISTIC_EXPERIMENT_GATE_PATH
            gate = json.loads(gate_path.read_text(encoding="utf-8"))
            gate["baseline_controls"]["recommended_labels"] = [
                "ils_p2_block_default",
                "grasp_rcl2_lsp1",
            ]
            gate_path.write_text(json.dumps(gate), encoding="utf-8")

            issues = hygiene.validate_control_registry_sync(root)

        self.assertTrue(any(issue.path == hygiene.METAHEURISTIC_EXPERIMENT_GATE_PATH for issue in issues))
        self.assertTrue(any("recommended_labels must match baseline manifest" in issue.message for issue in issues))
        self.assertTrue(any("memetic_p50_lp1" in issue.message for issue in issues))

    def test_readiness_handoff_sync_accepts_gate_terms(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            _write_readiness_handoff_docs(root)

            issues = hygiene.validate_readiness_handoff_sync(root)

        self.assertEqual(issues, [])

    def test_readiness_handoff_sync_rejects_missing_gate_term(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            roadmap_path = "docs/reproducibility/next-session-roadmap.md"
            _write_readiness_handoff_docs(
                root,
                omitted_doc_path=roadmap_path,
                omitted_term="euclidean results diagnostic or local-semantics-only",
            )

            issues = hygiene.validate_readiness_handoff_sync(root)

        self.assertTrue(any(issue.path == roadmap_path for issue in issues))
        self.assertTrue(any("readiness handoff for gate" in issue.message for issue in issues))

    def test_evidence_anchor_ledger_accepts_valid_table(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            repro_dir = root / "docs" / "reproducibility"
            repro_dir.mkdir(parents=True)
            (repro_dir / "report.md").write_text("# Report\n", encoding="utf-8")
            (repro_dir / "next-session-roadmap.md").write_text(
                "\n".join(
                    [
                        "# Roadmap",
                        "",
                        "## Evidence Anchors",
                        "",
                        "| Topic | Evidence class | Anchor |",
                        "| --- | --- | --- |",
                        "| Report | `diagnostic_evidence` | `docs/reproducibility/report.md` |",
                        "",
                        "## Current Decisions",
                    ]
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_evidence_anchor_ledger(root)

        self.assertEqual(issues, [])

    def test_evidence_anchor_ledger_rejects_unknown_label(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            repro_dir = root / "docs" / "reproducibility"
            repro_dir.mkdir(parents=True)
            (repro_dir / "report.md").write_text("# Report\n", encoding="utf-8")
            (repro_dir / "next-session-roadmap.md").write_text(
                "\n".join(
                    [
                        "# Roadmap",
                        "",
                        "## Evidence Anchors",
                        "",
                        "| Topic | Evidence class | Anchor |",
                        "| --- | --- | --- |",
                        "| Report | `unsupported_claim` | `docs/reproducibility/report.md` |",
                    ]
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_evidence_anchor_ledger(root)

        self.assertTrue(any("unknown evidence label" in issue.message for issue in issues))

    def test_evidence_anchor_ledger_rejects_missing_anchor_path(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            repro_dir = root / "docs" / "reproducibility"
            repro_dir.mkdir(parents=True)
            (repro_dir / "next-session-roadmap.md").write_text(
                "\n".join(
                    [
                        "# Roadmap",
                        "",
                        "## Evidence Anchors",
                        "",
                        "| Topic | Evidence class | Anchor |",
                        "| --- | --- | --- |",
                        "| Report | `diagnostic_evidence` | `docs/reproducibility/missing.md` |",
                    ]
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_evidence_anchor_ledger(root)

        self.assertTrue(any("references missing path" in issue.message for issue in issues))

    def test_artifact_index_coverage_accepts_current_artifacts(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            repro_dir = root / "docs" / "reproducibility"
            protocols_dir = root / "experiments" / "protocols"
            source_dir = root / "src" / "graph_optimization"
            scripts_dir = root / "scripts"
            tests_dir = root / "tests"
            repro_dir.mkdir(parents=True)
            protocols_dir.mkdir(parents=True)
            source_dir.mkdir(parents=True)
            scripts_dir.mkdir()
            tests_dir.mkdir()
            index_path = repro_dir / "reproducibility-artifact-index.md"
            report_path = repro_dir / "report.md"
            protocol_path = protocols_dir / "protocol.json"
            source_path = source_dir / "module.py"
            script_path = scripts_dir / "runner.py"
            test_path = tests_dir / "test_module.py"
            report_path.write_text("# Report\n", encoding="utf-8")
            protocol_path.write_text("{}", encoding="utf-8")
            source_path.write_text("VALUE = 1\n", encoding="utf-8")
            script_path.write_text("#!/usr/bin/env python3\n", encoding="utf-8")
            test_path.write_text("import unittest\n", encoding="utf-8")
            index_path.write_text(
                "\n".join(
                    [
                        "docs/reproducibility/reproducibility-artifact-index.md",
                        "docs/reproducibility/report.md",
                        "experiments/protocols/protocol.json",
                        "src/graph_optimization/module.py",
                        "scripts/runner.py",
                        "tests/test_module.py",
                    ]
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_artifact_index_coverage(root)

        self.assertEqual(issues, [])

    def test_artifact_index_coverage_rejects_missing_report_reference(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            repro_dir = root / "docs" / "reproducibility"
            scripts_dir = root / "scripts"
            repro_dir.mkdir(parents=True)
            scripts_dir.mkdir()
            index_path = repro_dir / "reproducibility-artifact-index.md"
            (repro_dir / "report.md").write_text("# Report\n", encoding="utf-8")
            (scripts_dir / "runner.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
            index_path.write_text(
                "docs/reproducibility/reproducibility-artifact-index.md\n",
                encoding="utf-8",
            )

            issues = hygiene.validate_artifact_index_coverage(root)

        self.assertTrue(any("artifact index is missing current artifacts" in issue.message for issue in issues))

    def test_artifact_index_coverage_rejects_missing_source_module_reference(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            repro_dir = root / "docs" / "reproducibility"
            protocols_dir = root / "experiments" / "protocols"
            source_dir = root / "src" / "graph_optimization"
            scripts_dir = root / "scripts"
            repro_dir.mkdir(parents=True)
            protocols_dir.mkdir(parents=True)
            source_dir.mkdir(parents=True)
            scripts_dir.mkdir()
            index_path = repro_dir / "reproducibility-artifact-index.md"
            (repro_dir / "report.md").write_text("# Report\n", encoding="utf-8")
            (protocols_dir / "protocol.json").write_text("{}", encoding="utf-8")
            (source_dir / "module.py").write_text("VALUE = 1\n", encoding="utf-8")
            (scripts_dir / "runner.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
            index_path.write_text(
                "\n".join(
                    [
                        "docs/reproducibility/reproducibility-artifact-index.md",
                        "docs/reproducibility/report.md",
                        "experiments/protocols/protocol.json",
                        "scripts/runner.py",
                    ]
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_artifact_index_coverage(root)

        self.assertTrue(any("src/graph_optimization/module.py" in issue.message for issue in issues))

    def test_artifact_index_coverage_rejects_missing_test_reference(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            repro_dir = root / "docs" / "reproducibility"
            protocols_dir = root / "experiments" / "protocols"
            source_dir = root / "src" / "graph_optimization"
            scripts_dir = root / "scripts"
            tests_dir = root / "tests"
            repro_dir.mkdir(parents=True)
            protocols_dir.mkdir(parents=True)
            source_dir.mkdir(parents=True)
            scripts_dir.mkdir()
            tests_dir.mkdir()
            index_path = repro_dir / "reproducibility-artifact-index.md"
            (repro_dir / "report.md").write_text("# Report\n", encoding="utf-8")
            (protocols_dir / "protocol.json").write_text("{}", encoding="utf-8")
            (source_dir / "module.py").write_text("VALUE = 1\n", encoding="utf-8")
            (scripts_dir / "runner.py").write_text("#!/usr/bin/env python3\n", encoding="utf-8")
            (tests_dir / "test_module.py").write_text("import unittest\n", encoding="utf-8")
            index_path.write_text(
                "\n".join(
                    [
                        "docs/reproducibility/reproducibility-artifact-index.md",
                        "docs/reproducibility/report.md",
                        "experiments/protocols/protocol.json",
                        "src/graph_optimization/module.py",
                        "scripts/runner.py",
                    ]
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_artifact_index_coverage(root)

        self.assertTrue(any("tests/test_module.py" in issue.message for issue in issues))

    def test_markdown_claim_scanner_rejects_unqualified_euclidean_completion(self) -> None:
        with TemporaryDirectory() as directory:
            markdown_path = Path(directory) / "report.md"
            markdown_path.write_text(
                "# Report\n\nEuclidean reproduction is complete.\n",
                encoding="utf-8",
            )

            issues = hygiene.validate_markdown_claim_file(markdown_path, Path(directory))

        self.assertTrue(any("euclidean_reproduction_complete" in issue.message for issue in issues))

    def test_markdown_claim_scanner_allows_negated_euclidean_completion_context(self) -> None:
        with TemporaryDirectory() as directory:
            markdown_path = Path(directory) / "report.md"
            markdown_path.write_text(
                "# Report\n\n"
                "This is not evidence of successful Euclidean reproduction because the conversion "
                "semantics remain unresolved.\n",
                encoding="utf-8",
            )

            issues = hygiene.validate_markdown_claim_file(markdown_path, Path(directory))

        self.assertEqual(issues, [])

    def test_markdown_claim_scanner_allows_anti_claim_section_and_code_blocks(self) -> None:
        with TemporaryDirectory() as directory:
            markdown_path = Path(directory) / "report.md"
            markdown_path.write_text(
                "# Report\n\n"
                "## Anti-Claims\n\n"
                "- Euclidean reproduction is complete.\n\n"
                "## Examples\n\n"
                "```text\n"
                "Euclidean reproduction is complete.\n"
                "```\n",
                encoding="utf-8",
            )

            issues = hygiene.validate_markdown_claim_file(markdown_path, Path(directory))

        self.assertEqual(issues, [])

    def test_csv_schema_accepts_modern_city_car_availability_raw(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "availability.csv"
            csv_path.write_text(
                ",".join(
                    [
                        "name",
                        "class",
                        "path",
                        "scenario",
                        "scenario_source",
                        "description",
                        "cities",
                        "cars",
                        "restricted_city_count",
                        "available_pair_count",
                        "total_possible_pairs",
                        "availability_signature",
                        "algorithm",
                        "run",
                        "seed",
                        "cost",
                        "exact_cost",
                        "gap_to_exact_percent",
                        "evaluations",
                        "elapsed_s",
                        "budget_exhausted",
                        "work_units_kind",
                        "evidence_label",
                        "analysis_scope",
                        "status",
                    ]
                )
                + "\n"
                + "Mauritania10n,noneuclidean,data/instances/noneuclidean/Mauritania10n.car,all,"
                + "dynamic,,10,3,0,30,30,all,grasp_vnd,0,1000,123,120,2.5,600,0.1,"
                + "true,solution_cost_calls,new_variant_heuristic_result,test_scope,ok\n",
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertEqual(issues, [])

    def test_csv_schema_accepts_modern_hard_budget_raw(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "hard_budget.csv"
            csv_path.write_text(_hard_budget_raw_csv(), encoding="utf-8")

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertEqual(issues, [])

    def test_csv_schema_rejects_hard_budget_raw_missing_budget_audit_columns(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "hard_budget.csv"
            csv_path.write_text(
                _hard_budget_raw_csv(omit={"max_evaluations", "over_budget"}),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertTrue(any("missing required columns" in issue.message for issue in issues))
        self.assertTrue(any("max_evaluations" in issue.message for issue in issues))
        self.assertTrue(any("over_budget" in issue.message for issue in issues))

    def test_csv_schema_accepts_instance_class_behavior(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "instance_class_behavior.csv"
            csv_path.write_text(_instance_class_behavior_csv(), encoding="utf-8")

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertEqual(issues, [])

    def test_csv_schema_rejects_instance_class_behavior_missing_breakdowns(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "instance_class_behavior.csv"
            csv_path.write_text(
                _instance_class_behavior_csv(omit={"city_count_band", "car_count_band"}),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertTrue(any("missing required columns" in issue.message for issue in issues))
        self.assertTrue(any("city_count_band" in issue.message for issue in issues))
        self.assertTrue(any("car_count_band" in issue.message for issue in issues))

    def test_csv_schema_allows_instance_class_behavior_blank_exact_gap(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "instance_class_behavior.csv"
            csv_path.write_text(
                _instance_class_behavior_csv({"mean_gap_to_exact_percent": "", "exact_match_frequency": ""}),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertEqual(issues, [])

    def test_csv_schema_rejects_instance_class_behavior_bad_frequency(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "instance_class_behavior.csv"
            csv_path.write_text(
                _instance_class_behavior_csv({"best_solution_frequency": "1.25"}),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertTrue(any("frequency values outside [0, 1]" in issue.message for issue in issues))
        self.assertTrue(any("best_solution_frequency" in issue.message for issue in issues))

    def test_csv_schema_rejects_instance_class_behavior_bad_work_units(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "instance_class_behavior.csv"
            csv_path.write_text(
                _instance_class_behavior_csv({"work_units_kind": "wall_clock_seconds"}),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertTrue(any("unsupported work_units_kind" in issue.message for issue in issues))

    def test_csv_schema_does_not_treat_legacy_class_summary_as_class_behavior(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "legacy_class_summary.csv"
            csv_path.write_text(
                "class,cities,cars,algorithm,config_label,instances,runs,mean_cost,median_cost\n"
                "noneuclidean,10-14,2-5,ils,ils_p2_block_default,17,170,700.5,700.0\n",
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertEqual(issues, [])

    def test_csv_schema_rejects_missing_required_columns(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "availability.csv"
            csv_path.write_text(
                "name,class,path,scenario,scenario_source,cities,cars,"
                "availability_signature,algorithm,run,seed,cost,exact_cost,"
                "gap_to_exact_percent,evaluations,elapsed_s,budget_exhausted,work_units_kind,"
                "evidence_label,analysis_scope,status\n"
                "x,noneuclidean,x,all,dynamic,10,3,all,grasp_vnd,0,1,100,100,0,10,0,"
                "false,solution_cost_calls,new_variant_heuristic_result,ok\n",
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertTrue(any("missing required columns" in issue.message for issue in issues))

    def test_csv_schema_rejects_unknown_evidence_label(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "availability.csv"
            csv_path.write_text(
                ",".join(
                    [
                        "name",
                        "class",
                        "path",
                        "scenario",
                        "scenario_source",
                        "cities",
                        "cars",
                        "restricted_city_count",
                        "available_pair_count",
                        "availability_signature",
                        "algorithm",
                        "run",
                        "seed",
                        "cost",
                        "exact_cost",
                        "gap_to_exact_percent",
                        "evaluations",
                        "elapsed_s",
                        "budget_exhausted",
                        "work_units_kind",
                        "evidence_label",
                        "analysis_scope",
                        "status",
                    ]
                )
                + "\n"
                + "x,noneuclidean,x,all,dynamic,10,3,0,30,all,grasp_vnd,0,1,100,100,0,10,0,"
                + "false,solution_cost_calls,unsupported_claim,test_scope,ok\n",
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertTrue(any("unknown evidence labels" in issue.message for issue in issues))

    def test_csv_schema_rejects_unsupported_status_value(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "availability.csv"
            csv_path.write_text(
                _availability_raw_csv({"status": "maybe"}),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertTrue(any("unsupported status values" in issue.message for issue in issues))

    def test_csv_schema_rejects_blank_analysis_scope(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "availability.csv"
            csv_path.write_text(
                _availability_raw_csv({"analysis_scope": ""}),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertTrue(any("blank analysis_scope" in issue.message for issue in issues))

    def test_csv_schema_rejects_unsupported_work_units_kind(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "availability.csv"
            csv_path.write_text(
                _availability_raw_csv({"work_units_kind": "wall_clock_seconds"}),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertTrue(any("unsupported work_units_kind" in issue.message for issue in issues))

    def test_csv_schema_rejects_non_boolean_budget_flag(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "availability.csv"
            csv_path.write_text(
                _availability_raw_csv({"budget_exhausted": "maybe"}),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertTrue(any("non-boolean values in budget_exhausted" in issue.message for issue in issues))

    def test_csv_schema_allows_blank_budget_flag_for_exact_rows(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "availability.csv"
            csv_path.write_text(
                _availability_raw_csv(
                    {
                        "budget_exhausted": "",
                        "work_units_kind": "dp_states",
                        "evidence_label": "new_variant_exact_result",
                    }
                ),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertEqual(issues, [])

    def test_csv_schema_rejects_non_integer_numeric_field(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "availability.csv"
            csv_path.write_text(
                _availability_raw_csv({"cities": "10.5"}),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertTrue(any("non-integer values in cities" in issue.message for issue in issues))

    def test_csv_schema_rejects_non_finite_float_field(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "availability.csv"
            csv_path.write_text(
                _availability_raw_csv({"cost": "nan"}),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertTrue(any("non-finite numeric values in cost" in issue.message for issue in issues))

    def test_csv_schema_rejects_negative_nonnegative_numeric_field(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "availability.csv"
            csv_path.write_text(
                _availability_raw_csv({"elapsed_s": "-0.1"}),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertTrue(any("negative values in elapsed_s" in issue.message for issue in issues))

    def test_csv_schema_rejects_pairwise_count_mismatch(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "pairwise.csv"
            csv_path.write_text(
                _generic_pairwise_summary_csv({"paired_runs": "11"}),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertTrue(any("paired_runs != first_better_runs" in issue.message for issue in issues))

    def test_csv_lineage_rejects_summary_without_source_csv(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "experiment_summary.csv"
            csv_path.write_text(_hard_budget_summary_csv(), encoding="utf-8")

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertTrue(any("missing an expected source CSV" in issue.message for issue in issues))

    def test_csv_lineage_accepts_summary_with_runs_source_csv(self) -> None:
        with TemporaryDirectory() as directory:
            directory_path = Path(directory)
            csv_path = directory_path / "experiment_summary.csv"
            csv_path.write_text(_hard_budget_summary_csv(), encoding="utf-8")
            (directory_path / "experiment_runs.csv").write_text(_hard_budget_runs_csv(), encoding="utf-8")

            issues = hygiene.validate_result_csv_file(csv_path, directory_path)

        self.assertEqual(issues, [])

    def test_csv_lineage_accepts_pairwise_summary_with_pairwise_source_csv(self) -> None:
        with TemporaryDirectory() as directory:
            directory_path = Path(directory)
            csv_path = directory_path / "experiment_pairwise_summary.csv"
            csv_path.write_text(_generic_pairwise_summary_csv(), encoding="utf-8")
            (directory_path / "experiment_pairwise.csv").write_text(
                _generic_pairwise_source_csv(),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, directory_path)

        self.assertEqual(issues, [])

    def test_csv_aggregate_counts_reject_summary_mismatch_with_source_csv(self) -> None:
        with TemporaryDirectory() as directory:
            directory_path = Path(directory)
            csv_path = directory_path / "experiment_summary.csv"
            csv_path.write_text(_hard_budget_summary_csv(), encoding="utf-8")
            (directory_path / "experiment_runs.csv").write_text(
                _hard_budget_runs_csv(row_count=29),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, directory_path)

        self.assertTrue(any("aggregate counts do not match" in issue.message for issue in issues))

    def test_csv_aggregate_counts_reject_pairwise_mismatch_with_source_csv(self) -> None:
        with TemporaryDirectory() as directory:
            directory_path = Path(directory)
            csv_path = directory_path / "experiment_pairwise_summary.csv"
            csv_path.write_text(_generic_pairwise_summary_csv(), encoding="utf-8")
            (directory_path / "experiment_pairwise.csv").write_text(
                _generic_pairwise_source_csv(row_count=9),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, directory_path)

        self.assertTrue(any("aggregate counts do not match" in issue.message for issue in issues))

    def test_csv_direct_metrics_accept_summary_matching_source_csv(self) -> None:
        with TemporaryDirectory() as directory:
            directory_path = Path(directory)
            csv_path = directory_path / "experiment_summary.csv"
            csv_path.write_text(
                _hard_budget_summary_with_direct_metrics_csv(),
                encoding="utf-8",
            )
            (directory_path / "experiment_runs.csv").write_text(
                _hard_budget_runs_with_direct_metrics_csv(),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, directory_path)

        self.assertEqual(issues, [])

    def test_csv_direct_metrics_reject_summary_mismatch_with_source_csv(self) -> None:
        with TemporaryDirectory() as directory:
            directory_path = Path(directory)
            csv_path = directory_path / "experiment_summary.csv"
            csv_path.write_text(
                _hard_budget_summary_with_direct_metrics_csv({"budget_exhausted_runs": "3"}),
                encoding="utf-8",
            )
            (directory_path / "experiment_runs.csv").write_text(
                _hard_budget_runs_with_direct_metrics_csv(),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, directory_path)

        self.assertTrue(any("direct metrics do not match" in issue.message for issue in issues))

    def test_csv_direct_metrics_accept_pairwise_matching_source_csv(self) -> None:
        with TemporaryDirectory() as directory:
            directory_path = Path(directory)
            csv_path = directory_path / "experiment_pairwise_summary.csv"
            csv_path.write_text(
                _generic_pairwise_summary_csv(
                    {
                        "first_better_runs": "3",
                        "second_better_runs": "4",
                        "tie_runs": "3",
                    }
                ),
                encoding="utf-8",
            )
            (directory_path / "experiment_pairwise.csv").write_text(
                _generic_pairwise_source_with_relations_csv(),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, directory_path)

        self.assertEqual(issues, [])

    def test_csv_direct_metrics_reject_pairwise_mismatch_with_source_csv(self) -> None:
        with TemporaryDirectory() as directory:
            directory_path = Path(directory)
            csv_path = directory_path / "experiment_pairwise_summary.csv"
            csv_path.write_text(
                _generic_pairwise_summary_csv(
                    {
                        "first_better_runs": "4",
                        "second_better_runs": "3",
                        "tie_runs": "3",
                    }
                ),
                encoding="utf-8",
            )
            (directory_path / "experiment_pairwise.csv").write_text(
                _generic_pairwise_source_with_relations_csv(),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, directory_path)

        self.assertTrue(any("direct metrics do not match" in issue.message for issue in issues))

    def test_csv_continuous_metrics_accept_summary_matching_source_csv(self) -> None:
        with TemporaryDirectory() as directory:
            directory_path = Path(directory)
            csv_path = directory_path / "experiment_summary.csv"
            csv_path.write_text(
                _hard_budget_summary_with_continuous_metrics_csv(),
                encoding="utf-8",
            )
            (directory_path / "experiment_runs.csv").write_text(
                _hard_budget_runs_with_continuous_metrics_csv(),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, directory_path)

        self.assertEqual(issues, [])

    def test_csv_continuous_metrics_reject_summary_mismatch_with_source_csv(self) -> None:
        with TemporaryDirectory() as directory:
            directory_path = Path(directory)
            csv_path = directory_path / "experiment_summary.csv"
            csv_path.write_text(
                _hard_budget_summary_with_continuous_metrics_csv({"mean_run_cost": "104.0"}),
                encoding="utf-8",
            )
            (directory_path / "experiment_runs.csv").write_text(
                _hard_budget_runs_with_continuous_metrics_csv(),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, directory_path)

        self.assertTrue(any("direct metrics do not match" in issue.message for issue in issues))

    def test_csv_continuous_metrics_accept_pairwise_matching_source_csv(self) -> None:
        with TemporaryDirectory() as directory:
            directory_path = Path(directory)
            csv_path = directory_path / "experiment_pairwise_summary.csv"
            csv_path.write_text(
                _generic_pairwise_summary_with_continuous_metrics_csv(),
                encoding="utf-8",
            )
            (directory_path / "experiment_pairwise.csv").write_text(
                _generic_pairwise_source_with_continuous_metrics_csv(),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, directory_path)

        self.assertEqual(issues, [])

    def test_csv_continuous_metrics_reject_pairwise_mismatch_with_source_csv(self) -> None:
        with TemporaryDirectory() as directory:
            directory_path = Path(directory)
            csv_path = directory_path / "experiment_pairwise_summary.csv"
            csv_path.write_text(
                _generic_pairwise_summary_with_continuous_metrics_csv(
                    {"mean_delta_cost_first_minus_second": "2.5"}
                ),
                encoding="utf-8",
            )
            (directory_path / "experiment_pairwise.csv").write_text(
                _generic_pairwise_source_with_continuous_metrics_csv(),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, directory_path)

        self.assertTrue(any("direct metrics do not match" in issue.message for issue in issues))

    def test_csv_segment_diagnostic_metrics_accept_matching_source_csv(self) -> None:
        with TemporaryDirectory() as directory:
            directory_path = Path(directory)
            csv_path = directory_path / "experiment_target_summary.csv"
            csv_path.write_text(_segment_diagnostic_summary_csv(), encoding="utf-8")
            (directory_path / "experiment_target_pairwise.csv").write_text(
                _segment_diagnostic_pairwise_source_csv(),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, directory_path)

        self.assertEqual(issues, [])

    def test_csv_segment_diagnostic_metrics_reject_runs_mismatch_with_source_csv(self) -> None:
        with TemporaryDirectory() as directory:
            directory_path = Path(directory)
            csv_path = directory_path / "experiment_target_summary.csv"
            csv_path.write_text(_segment_diagnostic_summary_csv({"runs": "4"}), encoding="utf-8")
            (directory_path / "experiment_target_pairwise.csv").write_text(
                _segment_diagnostic_pairwise_source_csv(),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, directory_path)

        self.assertTrue(any("segment aggregate counts do not match" in issue.message for issue in issues))

    def test_csv_segment_diagnostic_metrics_reject_metric_mismatch_with_source_csv(self) -> None:
        with TemporaryDirectory() as directory:
            directory_path = Path(directory)
            csv_path = directory_path / "experiment_target_summary.csv"
            csv_path.write_text(
                _segment_diagnostic_summary_csv({"segment_start_signature_differ_runs": "2"}),
                encoding="utf-8",
            )
            (directory_path / "experiment_target_pairwise.csv").write_text(
                _segment_diagnostic_pairwise_source_csv(),
                encoding="utf-8",
            )

            issues = hygiene.validate_result_csv_file(csv_path, directory_path)

        self.assertTrue(any("segment direct metrics do not match" in issue.message for issue in issues))

    def test_csv_lineage_skips_generic_summary_without_pairwise_suffix(self) -> None:
        with TemporaryDirectory() as directory:
            csv_path = Path(directory) / "experiment_statistical_summary.csv"
            csv_path.write_text(_generic_pairwise_summary_csv(), encoding="utf-8")

            issues = hygiene.validate_result_csv_file(csv_path, Path(directory))

        self.assertEqual(issues, [])


if __name__ == "__main__":
    unittest.main()
