#!/usr/bin/env python3
"""Validate lightweight reproducibility hygiene rules for CaRS artifacts."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
from statistics import median, stdev
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

ALLOWED_EVIDENCE_LABELS = {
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
}

ALLOWED_RESULT_STATUSES = {
    "ok",
    "failed",
    "timeout",
    "skipped",
    "infeasible",
    "error",
}

ALLOWED_PROTOCOL_STATUSES = {
    "active",
    "executed",
    "planned",
    "proposed_not_executed",
}

ALLOWED_WORK_UNITS_KINDS = {
    "dp_states",
    "literature_source_rows",
    "research_hypothesis_rows",
    "solution_cost_calls",
}

BOOLEAN_RESULT_COLUMNS = {
    "budget_exhausted",
    "over_budget",
}

BOOLEAN_TEXT_VALUES = {
    "0",
    "1",
    "false",
    "true",
}

FREQUENCY_RESULT_COLUMNS = {
    "best_solution_frequency",
    "exact_match_frequency",
}

CONTINUOUS_METRIC_TOLERANCE = 1e-6

AGGREGATE_KEY_COLUMNS = [
    "protocol_label",
    "source_protocol_label",
    "source_analysis_scope",
    "max_evaluations",
    "budget_label",
    "scenario",
    "scenario_source",
    "pair_label",
    "algorithm",
    "config_label",
    "parameter_signature",
    "budget_note",
    "baseline_algorithm",
    "baseline_config_label",
    "candidate_algorithm",
    "candidate_config_label",
    "first_algorithm",
    "second_algorithm",
]

HARD_BUDGET_SUMMARY_KEY_COLUMNS = {
    "protocol_label",
    "max_evaluations",
    "algorithm",
    "config_label",
    "parameter_signature",
    "budget_note",
}

INTEGER_RESULT_COLUMNS = {
    "available_pair_count",
    "baseline_better_runs",
    "candidate_better_runs",
    "cars",
    "cities",
    "evaluations",
    "first_better_runs",
    "instances",
    "paired_runs",
    "restricted_city_count",
    "restricted_city_positions_differ_runs",
    "returnable_count",
    "run",
    "runs",
    "second_better_runs",
    "seed",
    "segment_return_signature_differ_runs",
    "segment_start_positions_differ_runs",
    "segment_start_signature_differ_runs",
    "tie_runs",
    "total_possible_pairs",
    "total_runs",
}

FLOAT_RESULT_COLUMNS = {
    "baseline_better_rate_non_tie",
    "best_solution_frequency",
    "candidate_elapsed_s",
    "candidate_gap_to_exact_percent",
    "best_cost",
    "baseline_elapsed_s",
    "baseline_gap_to_exact_percent",
    "cost",
    "delta_cost_baseline_minus_candidate",
    "delta_cost_first_minus_second",
    "delta_gap_baseline_minus_candidate",
    "delta_gap_first_minus_second",
    "elapsed_s",
    "exact_cost",
    "exact_match_frequency",
    "first_mean_available_cars_at_segment_start",
    "first_mean_restricted_segment_start_count",
    "first_mean_restricted_segment_start_ratio",
    "first_mean_solution_segment_count",
    "gap_to_exact_percent",
    "max_observed_evaluations",
    "mean_delta_available_cars_at_segment_start_first_minus_second",
    "mean_baseline_gap_to_exact_percent",
    "mean_candidate_gap_to_exact_percent",
    "mean_delta_cost_baseline_minus_candidate",
    "mean_delta_cost_first_minus_second",
    "mean_delta_gap_baseline_minus_candidate",
    "mean_delta_gap_first_minus_second",
    "mean_delta_restricted_segment_start_count_first_minus_second",
    "mean_delta_restricted_segment_start_ratio_first_minus_second",
    "mean_delta_solution_segment_count_first_minus_second",
    "mean_cost",
    "mean_elapsed_s",
    "mean_evaluations",
    "mean_gap_to_exact_percent",
    "mean_run_cost",
    "mean_run_gap_to_exact_percent",
    "mean_time_s",
    "median_cost",
    "median_delta_cost_baseline_minus_candidate",
    "median_delta_cost_first_minus_second",
    "median_delta_gap_baseline_minus_candidate",
    "median_delta_gap_first_minus_second",
    "median_evaluations",
    "median_run_gap_to_exact_percent",
    "second_mean_available_cars_at_segment_start",
    "second_mean_restricted_segment_start_count",
    "second_mean_restricted_segment_start_ratio",
    "second_mean_solution_segment_count",
    "stdev_evaluations",
    "two_sided_sign_test_p",
    "worst_run_gap_to_exact_percent",
}

NONNEGATIVE_NUMERIC_COLUMNS = (INTEGER_RESULT_COLUMNS | FLOAT_RESULT_COLUMNS) - {
    "delta_cost_baseline_minus_candidate",
    "delta_cost_first_minus_second",
    "delta_gap_baseline_minus_candidate",
    "delta_gap_first_minus_second",
    "mean_delta_cost_baseline_minus_candidate",
    "mean_delta_cost_first_minus_second",
    "mean_delta_gap_baseline_minus_candidate",
    "mean_delta_gap_first_minus_second",
    "mean_delta_available_cars_at_segment_start_first_minus_second",
    "mean_delta_restricted_segment_start_count_first_minus_second",
    "mean_delta_restricted_segment_start_ratio_first_minus_second",
    "mean_delta_solution_segment_count_first_minus_second",
    "median_delta_cost_baseline_minus_candidate",
    "median_delta_cost_first_minus_second",
    "median_delta_gap_baseline_minus_candidate",
    "median_delta_gap_first_minus_second",
}

PATH_KEYS = {
    "baseline_manifest",
    "core_protocols",
    "evidence",
    "evidence_base",
    "evidence_reports",
    "execution_report",
    "execution_reports",
    "implemented_artifacts",
    "instance_paths",
    "metrics_contract",
    "report",
    "required_gate",
    "required_inputs",
    "required_first_artifact",
    "scenario_config",
    "starter_record",
    "template",
    "related_gates",
}

PROTOCOL_OPERATION_FIELDS = {
    "confirmation_gate",
    "decision_rows",
    "recommended_command",
    "recommended_commands",
    "required_phases",
    "selected_budget_config_cells",
    "smoke_gate",
}

PROTOCOL_RUN_COUNT_FIELDS = {
    "runs_per_instance",
    "runs_per_instance_scenario_heuristic",
}

STRUCTURED_RESULT_SUFFIXES = (".csv", ".json", ".parquet")

CRITICAL_DOCS = [
    "docs/reproducibility/research-platform-protocol.md",
    "docs/reproducibility/research-platform-readiness-audit.md",
    "docs/reproducibility/reproducibility-hygiene-validator-report.md",
    "docs/reproducibility/research-cycle-record-template.md",
    "docs/reproducibility/metaheuristic-experiment-gate.md",
    "docs/reproducibility/city-car-availability-grasp-construction-gate.md",
    "docs/reproducibility/local-search-move-ablation-gate.md",
    "docs/reproducibility/problem-variation-formalization-gate.md",
    "docs/reproducibility/next-session-roadmap.md",
    "docs/reproducibility/reproducibility-artifact-index.md",
]

REQUIRED_NAV_REFERENCES = {
    "README.md": [
        "docs/reproducibility/research-platform-protocol.md",
        "docs/reproducibility/research-platform-readiness-audit.md",
        "docs/reproducibility/reproducibility-hygiene-validator-report.md",
        "docs/reproducibility/research-cycle-record-template.md",
        "docs/reproducibility/metaheuristic-experiment-gate.md",
        "docs/reproducibility/city-car-availability-grasp-construction-gate.md",
        "docs/reproducibility/local-search-move-ablation-gate.md",
        "docs/reproducibility/problem-variation-formalization-gate.md",
        "docs/reproducibility/next-session-roadmap.md",
    ],
    "docs/reproducibility/next-session-roadmap.md": [
        "docs/reproducibility/research-platform-readiness-audit.md",
        "docs/reproducibility/reproducibility-hygiene-validator-report.md",
        "docs/reproducibility/research-cycle-record-template.md",
        "docs/reproducibility/metaheuristic-experiment-gate.md",
        "docs/reproducibility/city-car-availability-grasp-construction-gate.md",
        "docs/reproducibility/local-search-move-ablation-gate.md",
        "docs/reproducibility/problem-variation-formalization-gate.md",
        "docs/reproducibility/reproducibility-artifact-index.md",
    ],
    "docs/reproducibility/reproducibility-artifact-index.md": [
        "docs/reproducibility/research-platform-protocol.md",
        "docs/reproducibility/research-platform-readiness-audit.md",
        "docs/reproducibility/reproducibility-hygiene-validator-report.md",
        "docs/reproducibility/research-cycle-record-template.md",
        "docs/reproducibility/metaheuristic-experiment-gate.md",
        "docs/reproducibility/city-car-availability-grasp-construction-gate.md",
        "docs/reproducibility/local-search-move-ablation-gate.md",
        "docs/reproducibility/problem-variation-formalization-gate.md",
        "docs/reproducibility/next-session-roadmap.md",
    ],
}

ARTIFACT_INDEX_PATH = "docs/reproducibility/reproducibility-artifact-index.md"
EVIDENCE_ANCHOR_LEDGER_PATH = "docs/reproducibility/next-session-roadmap.md"
RESEARCH_PLATFORM_READINESS_PATH = "experiments/protocols/research_platform_readiness_v1.json"
BASELINE_MANIFEST_PATH = "experiments/baselines/baseline_manifest.json"
METAHEURISTIC_EXPERIMENT_GATE_PATH = "experiments/protocols/metaheuristic_experiment_gate_v1.json"
RESEARCH_CYCLE_TEMPLATE_PROTOCOL_PATH = "experiments/protocols/research_cycle_record_template_v1.json"
RESEARCH_HYPOTHESIS_REGISTRY_PATH = "experiments/protocols/research_hypothesis_registry_v1.json"
EXPERIMENT_METRICS_CONTRACT_PROTOCOL_PATH = "experiments/protocols/experiment_metrics_contract_v1.json"
EXPERIMENT_METRICS_CONTRACT_DOC_PATH = "docs/reproducibility/experiment-metrics-contract.md"
RESEARCH_CYCLE_QUEUE_PROTOCOL_PATH = "experiments/protocols/research_cycle_queue_v1.json"
RESEARCH_CYCLE_TEMPLATE_DOC_PATH = "docs/reproducibility/research-cycle-record-template.md"
RESEARCH_CYCLE_RECORD_GLOB = "docs/reproducibility/research-cycle-*.md"

REQUIRED_READINESS_EVIDENCE_CLASSES = {
    "paper_claim",
    "validated_reproduction",
    "diagnostic_evidence",
    "new_heuristic_result",
    "new_variant_model_scaffold",
    "new_variant_exact_result",
    "new_variant_heuristic_support",
    "new_variant_heuristic_result",
    "new_variant_heuristic_result_without_exact_reference",
    "hypothesis",
}

REQUIRED_RECOMMENDED_NEXT_SESSION_AXES = {
    "experiment_infrastructure",
    "local_search",
    "metaheuristics",
    "problem_variations",
}

REQUIRED_READINESS_GATES = (
    "identify research axis",
    "inspect git status and list cycle-owned changes",
    "create or update research-cycle record",
    "state hypothesis and failure mode",
    "choose comparison controls from baseline manifest",
    "use non-Euclidean explicit-matrix instances first",
    "keep exact references enabled where feasible",
    "record seeds, budget, scenario config, and output paths",
    "apply minimum experiment metrics contract",
    "run research-cycle execution-readiness preflight",
    "write raw CSV plus summary and pairwise outputs when stochastic",
    "update roadmap and artifact index",
    "run focused tests and full Python suite",
    "run Rust tests if Rust code or exact-baseline claims are touched",
    "keep Euclidean claims diagnostic or local-semantics-only",
)

REQUIRED_RECOMMENDED_AXIS_GATES = {
    "metaheuristics": "docs/reproducibility/metaheuristic-experiment-gate.md",
    "local_search": "docs/reproducibility/local-search-move-ablation-gate.md",
    "problem_variations": "docs/reproducibility/problem-variation-formalization-gate.md",
}

REQUIRED_RESEARCH_CYCLE_AXIS_GATES = {
    **REQUIRED_RECOMMENDED_AXIS_GATES,
    "experiment_infrastructure": "docs/reproducibility/research-platform-readiness-audit.md",
}

REQUIRED_RESEARCH_CYCLE_RELATED_GATES = {
    "docs/reproducibility/metaheuristic-experiment-gate.md",
    "docs/reproducibility/local-search-move-ablation-gate.md",
    "docs/reproducibility/problem-variation-formalization-gate.md",
}

REQUIRED_RESEARCH_CYCLE_QUEUE_AXES = (
    "metaheuristics",
    "local_search",
    "problem_variations",
)

REQUIRED_RESEARCH_CYCLE_QUEUE_SKIP_GATES = {
    "research_cycle_record",
    "axis_gate",
    "non_euclidean_primary_validation",
    "focused_tests",
    "hygiene_validator",
}

REQUIRED_BASELINE_CONTROL_LABELS = {
    "ils_p2_block_default",
    "grasp_rcl2_lsp1",
    "memetic_p50_lp1",
}

REQUIRED_BASELINE_EXACT_REFERENCE = "rust_exact_noneuclidean_upto14"
REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL = "asymmetric_travel_grasp_vnd_r10_b600_b1200"
REQUIRED_SCOPED_VARIANT_COMPARATOR_EVIDENCE = {
    "new_variant_exact_result",
    "new_variant_heuristic_result",
}
REQUIRED_CONTROL_RUNNER = "scripts/run_hard_budget_sweep.py"
REQUIRED_PAIRWISE_ANALYZER = "scripts/analyze_config_pairwise.py"
REQUIRED_CONTROL_RUNNER_FLAGS = {
    "grasp_vnd": "--grasp-config",
    "ils": "--ils-config",
    "memetic": "--memetic-config",
}
REQUIRED_METAHEURISTIC_SMOKE_INSTANCES = {
    "data/instances/noneuclidean/Mauritania10n.car",
    "data/instances/noneuclidean/Colombia11n.car",
    "data/instances/noneuclidean/Angola12n.car",
}
REQUIRED_METAHEURISTIC_SMOKE_OUTPUTS = {
    "raw",
    "by_instance",
    "summary",
    "pairwise_runs",
    "pairwise_by_instance",
    "pairwise_summary",
}
REQUIRED_ORIENTATION_CONTRACT_OUTPUTS = {
    "local_search": {"raw", "by_instance", "summary", "pairwise_runs", "pairwise_by_instance", "pairwise_summary"},
    "problem_variations": {"raw", "summary"},
}
REQUIRED_ORIENTATION_CONTRACT_KINDS = {
    "local_search": "local_search_orientation",
    "problem_variations": "problem_variation_orientation",
}
REQUIRED_PROBLEM_VARIATION_EVIDENCE_POLICY = {
    "starter_or_gate": "diagnostic_evidence",
    "theory_or_scaffold": "new_variant_model_scaffold",
    "exact_anchor": "new_variant_exact_result",
    "heuristic_adaptation": "new_variant_heuristic_result",
}

READINESS_HANDOFF_GATE_TERMS = {
    "docs/reproducibility/research-platform-readiness-audit.md": {
        "identify research axis": ("identify the axis",),
        "inspect git status and list cycle-owned changes": (
            "git status --short",
            "files belong to the cycle",
        ),
        "create or update research-cycle record": (
            "create or update a research-cycle record",
            "create_research_cycle_record.py",
        ),
        "state hypothesis and failure mode": ("hypothesis and failure mode",),
        "choose comparison controls from baseline manifest": (
            "baseline manifest",
            "comparison controls",
        ),
        "use non-Euclidean explicit-matrix instances first": (
            "non-euclidean explicit-matrix instances first",
        ),
        "keep exact references enabled where feasible": ("exact references enabled where feasible",),
        "record seeds, budget, scenario config, and output paths": (
            "record seeds",
            "budget",
            "scenario config",
            "output paths",
        ),
        "apply minimum experiment metrics contract": (
            "minimum experiment metrics contract",
            "experiment-metrics-contract.md",
        ),
        "run research-cycle execution-readiness preflight": (
            "execution-readiness preflight",
            "check_research_cycle_readiness.py",
        ),
        "write raw CSV plus summary and pairwise outputs when stochastic": (
            "raw csv plus summary and pairwise outputs when stochastic",
        ),
        "update roadmap and artifact index": ("roadmap and artifact index",),
        "run focused tests and full Python suite": ("focused tests", "full python suite"),
        "run Rust tests if Rust code or exact-baseline claims are touched": (
            "rust tests",
            "parser semantics",
            "exact-baseline claims",
        ),
        "keep Euclidean claims diagnostic or local-semantics-only": (
            "euclidean claims diagnostic or local-semantics-only",
        ),
    },
    "docs/reproducibility/next-session-roadmap.md": {
        "identify research axis": ("identify the axis",),
        "inspect git status and list cycle-owned changes": (
            "git status --short",
            "files belong to the current cycle",
        ),
        "create or update research-cycle record": (
            "create or update a research-cycle record",
            "create_research_cycle_record.py",
        ),
        "state hypothesis and failure mode": ("hypothesis", "failure mode"),
        "choose comparison controls from baseline manifest": (
            "baseline manifest",
            "comparison controls",
        ),
        "use non-Euclidean explicit-matrix instances first": ("non-euclidean instances",),
        "keep exact references enabled where feasible": ("exact references enabled where feasible",),
        "record seeds, budget, scenario config, and output paths": (
            "record seeds",
            "budget",
            "scenario config",
            "output paths",
        ),
        "apply minimum experiment metrics contract": (
            "minimum experiment metrics contract",
            "experiment-metrics-contract.md",
        ),
        "run research-cycle execution-readiness preflight": (
            "execution-readiness preflight",
            "check_research_cycle_readiness.py",
        ),
        "write raw CSV plus summary and pairwise outputs when stochastic": (
            "raw",
            "summary",
            "pairwise outputs when stochastic",
        ),
        "update roadmap and artifact index": ("roadmap and artifact index",),
        "run focused tests and full Python suite": ("focused tests", "full python suite"),
        "run Rust tests if Rust code or exact-baseline claims are touched": (
            "rust tests",
            "parser semantics",
            "exact-baseline claims",
        ),
        "keep Euclidean claims diagnostic or local-semantics-only": (
            "euclidean results diagnostic or local-semantics-only",
        ),
    },
}

ARTIFACT_INDEX_COVERAGE_GLOBS = [
    "docs/reproducibility/*.md",
    "experiments/protocols/*.json",
    "src/graph_optimization/*.py",
    "scripts/*.py",
    "tests/test_*.py",
]

MARKDOWN_CLAIM_GLOBS = [
    "README.md",
    "docs/reproducibility/*.md",
    "docs/reproduction/*.md",
    "docs/theory/*.md",
]

FORBIDDEN_CLAIM_PATTERNS = [
    (
        "euclidean_reproduction_complete",
        re.compile(
            r"\b(euclidean reproduction is complete|complete euclidean reproduction|"
            r"successful euclidean reproduction)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "euclidean_costs_better_same_paper_instances",
        re.compile(
            r"\blocal euclidean costs?\b.*\bbetter solutions?\b.*\bsame paper instances?\b",
            re.IGNORECASE | re.DOTALL,
        ),
    ),
    (
        "full29_heuristic_only_exact_gap_evidence",
        re.compile(
            r"\bfull29 heuristic-only\b.*\b(exact-gap|exact gap|exact gaps|gap-to-exact)\b",
            re.IGNORECASE | re.DOTALL,
        ),
    ),
    (
        "new_variant_reproduces_sbpo_2025",
        re.compile(
            r"\b(new variant|variant result)\b.*\breproduces?\b.*\bSBPO 2025\b",
            re.IGNORECASE | re.DOTALL,
        ),
    ),
    (
        "local_memetic_is_original_unavailable_implementation",
        re.compile(
            r"\blocal memetic implementation\b.*\boriginal unavailable\b",
            re.IGNORECASE | re.DOTALL,
        ),
    ),
    (
        "global_algorithmic_dominance",
        re.compile(r"\bglobal algorithmic dominance\b", re.IGNORECASE),
    ),
]

CLAIM_NEGATION_MARKERS = {
    "not",
    "do not",
    "does not",
    "did not",
    "must not",
    "should not",
    "unresolved",
    "diagnostic",
    "anti-claim",
    "anti claims",
    "not evidence",
    "not a",
    "no ",
}

CLAIM_SKIP_HEADINGS = {
    "anti-claims",
    "anti claims",
    "known gaps",
    "limits",
    "limitations",
    "threats",
    "evidence boundaries",
    "modeling cautions",
    "do not claim",
    "do not write",
    "forbidden claims",
}


@dataclass(frozen=True)
class HygieneIssue:
    severity: str
    path: str
    message: str


@dataclass(frozen=True)
class CsvSchema:
    name: str
    required_columns: frozenset[str]


def validate_workspace(
    root: Path = ROOT,
    *,
    include_csv: bool = False,
    csv_globs: list[str] | None = None,
) -> list[HygieneIssue]:
    root = root.resolve()
    issues: list[HygieneIssue] = []
    protocols_dir = root / "experiments" / "protocols"
    for protocol_path in sorted(protocols_dir.glob("*.json")):
        issues.extend(validate_protocol_file(protocol_path, root))
    issues.extend(validate_readiness_manifest(root))
    issues.extend(validate_research_cycle_template(root))
    issues.extend(validate_research_cycle_records(root))
    issues.extend(validate_research_cycle_queue(root))
    issues.extend(validate_baseline_manifest(root))
    issues.extend(validate_control_registry_sync(root))
    issues.extend(validate_readiness_handoff_sync(root))
    issues.extend(_validate_navigation_docs(root))
    issues.extend(validate_evidence_anchor_ledger(root))
    issues.extend(validate_artifact_index_coverage(root))
    issues.extend(_validate_markdown_claim_boundaries(root))
    if include_csv:
        for csv_path in _result_csv_paths(root, csv_globs):
            issues.extend(validate_result_csv_file(csv_path, root))
    return issues


def validate_research_cycle_template(root: Path = ROOT) -> list[HygieneIssue]:
    root = root.resolve()
    protocol_path = root / RESEARCH_CYCLE_TEMPLATE_PROTOCOL_PATH
    if not protocol_path.exists():
        return [
            HygieneIssue(
                "error",
                RESEARCH_CYCLE_TEMPLATE_PROTOCOL_PATH,
                "research-cycle template protocol is missing",
            )
        ]
    return validate_research_cycle_template_file(protocol_path, root)


def validate_research_cycle_template_file(
    protocol_path: Path,
    root: Path = ROOT,
) -> list[HygieneIssue]:
    root = root.resolve()
    rel_path = _display_path(protocol_path, root)
    try:
        with protocol_path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        return [HygieneIssue("error", rel_path, f"invalid JSON: {exc}")]
    if not isinstance(data, dict):
        return [HygieneIssue("error", rel_path, "research-cycle template protocol must be a JSON object")]

    issues: list[HygieneIssue] = []
    report_path_text = str(data.get("report", ""))
    report_path = root / report_path_text
    report_exists = bool(report_path_text and report_path.exists())
    if not report_exists:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle template report is missing: {report_path_text}",
            )
        )
        markdown_section_slugs: set[str] = set()
        markdown_field_tokens: set[str] = set()
    else:
        markdown_section_slugs = _markdown_heading_slugs(report_path)
        markdown_field_tokens = _markdown_backtick_tokens(report_path)

    required_sections = set(_string_values(data.get("required_sections", [])))
    if not required_sections:
        issues.append(HygieneIssue("error", rel_path, "research-cycle template required_sections missing"))
    missing_markdown_sections = sorted(required_sections - markdown_section_slugs)
    if missing_markdown_sections:
        issues.append(
            HygieneIssue(
                "error",
                report_path_text or rel_path,
                "research-cycle template Markdown is missing sections: "
                + ", ".join(missing_markdown_sections),
            )
        )

    required_fields = data.get("required_fields", {})
    if not isinstance(required_fields, dict):
        issues.append(HygieneIssue("error", rel_path, "research-cycle template required_fields must be an object"))
        required_field_sections: set[str] = set()
    else:
        required_field_sections = {str(section) for section in required_fields}
        missing_field_sections = sorted(required_sections - required_field_sections)
        extra_field_sections = sorted(required_field_sections - required_sections)
        if missing_field_sections:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    "research-cycle template required_fields missing sections: "
                    + ", ".join(missing_field_sections),
                )
            )
        if extra_field_sections:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    "research-cycle template required_fields has unknown sections: "
                    + ", ".join(extra_field_sections),
                )
            )
        for section, fields in required_fields.items():
            field_names = _string_values(fields)
            if not field_names:
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        f"research-cycle template section {section!r} has no required fields",
                    )
                )
                continue
            if report_exists:
                missing_markdown_fields = sorted(
                    field_name for field_name in field_names if field_name not in markdown_field_tokens
                )
                if missing_markdown_fields:
                    issues.append(
                        HygieneIssue(
                            "error",
                            report_path_text,
                            "research-cycle template Markdown is missing required field tokens "
                            f"for section {section!r}: "
                            + ", ".join(missing_markdown_fields),
                        )
                    )

    gates = data.get("minimum_next_session_gates")
    if not isinstance(gates, list) or not all(isinstance(gate, str) for gate in gates):
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle template minimum_next_session_gates must be a list of strings",
            )
        )
    elif tuple(gates) != REQUIRED_READINESS_GATES:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle template minimum_next_session_gates drifted from canonical contract ("
                + _ordered_delta_text(REQUIRED_READINESS_GATES, tuple(gates))
                + ")",
            )
        )

    required_labels = set(_string_values(data.get("required_evidence_labels", [])))
    missing_labels = sorted({"diagnostic_evidence", "hypothesis"} - required_labels)
    unknown_labels = sorted(required_labels - ALLOWED_EVIDENCE_LABELS)
    if missing_labels:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle template required_evidence_labels missing labels: "
                + ", ".join(missing_labels),
            )
        )
    if unknown_labels:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle template required_evidence_labels has unknown labels: "
                + ", ".join(unknown_labels),
            )
        )

    if str(data.get("baseline_manifest", "")) != BASELINE_MANIFEST_PATH:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle template baseline_manifest must be {BASELINE_MANIFEST_PATH}",
            )
        )
    related_gates = set(_string_values(data.get("related_gates", [])))
    missing_related_gates = sorted(REQUIRED_RESEARCH_CYCLE_RELATED_GATES - related_gates)
    if missing_related_gates:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle template related_gates missing gates: "
                + ", ".join(missing_related_gates),
            )
        )
    forbidden_claims = " ".join(_string_values(data.get("forbidden_claims", []))).lower()
    for required_phrase in ("euclidean reproduction", "heuristic-only", "local memetic implementation"):
        if required_phrase not in forbidden_claims:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle template forbidden_claims must include {required_phrase!r}",
                )
            )
    return issues


def validate_research_cycle_records(root: Path = ROOT) -> list[HygieneIssue]:
    root = root.resolve()
    protocol_path = root / RESEARCH_CYCLE_TEMPLATE_PROTOCOL_PATH
    if not protocol_path.exists():
        return [
            HygieneIssue(
                "error",
                RESEARCH_CYCLE_TEMPLATE_PROTOCOL_PATH,
                "research-cycle record validation requires the template protocol",
            )
        ]
    try:
        with protocol_path.open(encoding="utf-8") as handle:
            protocol = json.load(handle)
    except json.JSONDecodeError as exc:
        return [HygieneIssue("error", RESEARCH_CYCLE_TEMPLATE_PROTOCOL_PATH, f"invalid JSON: {exc}")]
    if not isinstance(protocol, dict):
        return [
            HygieneIssue(
                "error",
                RESEARCH_CYCLE_TEMPLATE_PROTOCOL_PATH,
                "research-cycle template protocol must be a JSON object",
            )
        ]

    issues: list[HygieneIssue] = []
    for record_path in _research_cycle_record_paths(root):
        issues.extend(validate_research_cycle_record_file(record_path, root, protocol))
    return issues


def validate_research_cycle_record_file(
    record_path: Path,
    root: Path = ROOT,
    protocol: dict[str, Any] | None = None,
) -> list[HygieneIssue]:
    root = root.resolve()
    rel_path = _display_path(record_path, root)
    if protocol is None:
        protocol_path = root / RESEARCH_CYCLE_TEMPLATE_PROTOCOL_PATH
        try:
            with protocol_path.open(encoding="utf-8") as handle:
                protocol = json.load(handle)
        except json.JSONDecodeError as exc:
            return [HygieneIssue("error", RESEARCH_CYCLE_TEMPLATE_PROTOCOL_PATH, f"invalid JSON: {exc}")]
        except FileNotFoundError:
            return [
                HygieneIssue(
                    "error",
                    RESEARCH_CYCLE_TEMPLATE_PROTOCOL_PATH,
                    "research-cycle record validation requires the template protocol",
                )
            ]
    if not isinstance(protocol, dict):
        return [HygieneIssue("error", rel_path, "research-cycle template protocol must be a JSON object")]
    if not record_path.exists():
        return [HygieneIssue("error", rel_path, "research-cycle record is missing")]

    text = record_path.read_text(encoding="utf-8")
    section_slugs = _markdown_heading_slugs(record_path)
    field_tokens = _markdown_backtick_tokens(record_path)
    field_values = _markdown_field_values(record_path)
    issues: list[HygieneIssue] = []

    required_sections = set(_string_values(protocol.get("required_sections", [])))
    missing_sections = sorted(required_sections - section_slugs)
    if missing_sections:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle record is missing sections: " + ", ".join(missing_sections),
            )
        )

    required_fields = protocol.get("required_fields", {})
    if not isinstance(required_fields, dict):
        issues.append(HygieneIssue("error", rel_path, "research-cycle template required_fields must be an object"))
        required_field_tokens: set[str] = set()
    else:
        required_field_tokens = set(_string_values(required_fields))
    missing_fields = sorted(required_field_tokens - field_tokens)
    if missing_fields:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle record is missing required field tokens: " + ", ".join(missing_fields),
            )
        )

    if RESEARCH_CYCLE_TEMPLATE_PROTOCOL_PATH not in text:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle record must reference {RESEARCH_CYCLE_TEMPLATE_PROTOCOL_PATH}",
            )
        )
    for required_path in (
        EXPERIMENT_METRICS_CONTRACT_PROTOCOL_PATH,
        EXPERIMENT_METRICS_CONTRACT_DOC_PATH,
    ):
        if required_path not in text:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle record must reference {required_path}",
                )
            )

    evidence_labels = field_tokens & ALLOWED_EVIDENCE_LABELS
    planned_label = field_values.get("planned_evidence_label", "").strip()
    if planned_label and planned_label != "TBD":
        if planned_label not in ALLOWED_EVIDENCE_LABELS:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle record planned_evidence_label is unknown: {planned_label}",
                )
            )
        evidence_labels.add(planned_label)
    if not evidence_labels:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle record must include at least one approved evidence label",
            )
        )

    axis = field_values.get("research_axis", "").strip()
    if axis not in REQUIRED_RESEARCH_CYCLE_AXIS_GATES:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle record research_axis must be one of: "
                + ", ".join(sorted(REQUIRED_RESEARCH_CYCLE_AXIS_GATES)),
            )
        )
    else:
        expected_gate = REQUIRED_RESEARCH_CYCLE_AXIS_GATES[axis]
        gate = field_values.get("gate_followed", "")
        if expected_gate not in gate:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle record gate_followed for axis {axis!r} must include {expected_gate}",
                )
            )

    candidate_id = field_values.get("candidate_id", "").strip()
    if candidate_id and not candidate_id.lower().startswith("tbd"):
        if candidate_id == "not_applicable_infrastructure_cycle":
            if axis != "experiment_infrastructure":
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        "research-cycle record candidate_id not_applicable_infrastructure_cycle is valid only for "
                        "research_axis='experiment_infrastructure'",
                    )
                )
        else:
            candidate_row = _candidate_row_for_record(root, candidate_id)
            if candidate_row is None:
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        f"research-cycle record candidate_id must exist in {RESEARCH_HYPOTHESIS_REGISTRY_PATH}: "
                        + candidate_id,
                    )
                )
            else:
                candidate_axis = str(candidate_row.get("axis", "")).strip()
                if candidate_axis and candidate_axis != axis:
                    issues.append(
                        HygieneIssue(
                            "error",
                            rel_path,
                            f"research-cycle record candidate_id {candidate_id} belongs to axis {candidate_axis!r}",
                        )
                    )
                queued_cycle = str(candidate_row.get("queued_cycle", "")).strip()
                cycle_label = field_values.get("cycle_label", "").strip()
                if queued_cycle and cycle_label and _slug(queued_cycle) != _slug(cycle_label):
                    issues.append(
                        HygieneIssue(
                            "error",
                            rel_path,
                            f"research-cycle record candidate_id {candidate_id} is queued for {queued_cycle!r}",
                        )
                    )
                required_gate = str(candidate_row.get("required_gate", "")).strip()
                if required_gate and required_gate not in field_values.get("gate_followed", ""):
                    issues.append(
                        HygieneIssue(
                            "error",
                            rel_path,
                            f"research-cycle record candidate_id {candidate_id} requires gate {required_gate!r}",
                        )
                    )

    baseline_manifest = field_values.get("baseline_manifest", "")
    if BASELINE_MANIFEST_PATH not in baseline_manifest:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle record baseline_manifest must include {BASELINE_MANIFEST_PATH}",
            )
        )
    global_registry_text = field_values.get("global_control_registry", "")
    missing_global_controls = sorted(
        label for label in REQUIRED_BASELINE_CONTROL_LABELS if label not in global_registry_text
    )
    if "control_registry.heuristic_controls" not in global_registry_text or missing_global_controls:
        detail = (
            " missing controls: " + ", ".join(missing_global_controls)
            if missing_global_controls
            else ""
        )
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle record global_control_registry must cite "
                "`control_registry.heuristic_controls` and all current controls."
                + detail,
            )
        )
    exact_reference_artifact = field_values.get("exact_reference_artifact", "")
    if REQUIRED_BASELINE_EXACT_REFERENCE not in exact_reference_artifact:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle record exact_reference_artifact must include "
                + REQUIRED_BASELINE_EXACT_REFERENCE,
            )
        )
    scoped_comparator_text = " ".join(
        [
            field_values.get("scoped_variant_comparators", ""),
            field_values.get("scoped_comparator_use_policy", ""),
        ]
    )
    if (
        "control_registry.scoped_variant_comparators" not in scoped_comparator_text
        or REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL not in scoped_comparator_text
    ):
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle record scoped_variant_comparators must cite "
                "`control_registry.scoped_variant_comparators` and "
                + REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL,
            )
        )
    if "not a global cars baseline" not in scoped_comparator_text.lower():
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle record scoped comparator policy must state it is not a global CaRS baseline",
            )
        )

    instance_class = field_values.get("instance_class", "").lower()
    primary_track = field_values.get("primary_validation_track", "").lower()
    if "noneuclidean" not in instance_class and "non-euclidean" not in instance_class:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle record instance_class must keep non-Euclidean instances as the primary base",
            )
        )
    if "non-euclidean" not in primary_track and "noneuclidean" not in primary_track:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle record primary_validation_track must mention non-Euclidean validation",
            )
        )

    euclidean_policy = " ".join(
        [
            field_values.get("euclidean_use_policy", ""),
            field_values.get("euclidean_policy", ""),
        ]
    ).lower()
    if "complete" in euclidean_policy or ("diagnostic" not in euclidean_policy and "no" not in euclidean_policy):
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle record must keep Euclidean evidence as no-use, diagnostic, or evidence-acquisition only",
            )
        )

    if field_values.get("benchmark_framing_status", "").strip() != "original_benchmark_inspired_by_sbpo2025":
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle record benchmark_framing_status must be original_benchmark_inspired_by_sbpo2025",
            )
        )
    benchmark_framing_report = field_values.get("benchmark_framing_report", "")
    if "docs/reproducibility/original-benchmark-framing.md" not in benchmark_framing_report:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle record benchmark_framing_report must cite docs/reproducibility/original-benchmark-framing.md",
            )
        )

    if "validate_reproducibility_hygiene.py" not in field_values.get("hygiene_validator_command", ""):
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle record hygiene_validator_command must run validate_reproducibility_hygiene.py",
            )
        )
    if "unittest" not in field_values.get("full_python_command", ""):
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle record full_python_command must include the Python unittest suite",
            )
        )

    lower_text = text.lower()
    for required_phrase in ("euclidean reproduction", "heuristic-only", "local memetic implementation"):
        if required_phrase not in lower_text:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle record must retain anti-claim phrase {required_phrase!r}",
                )
            )
    issues.extend(_validate_queued_record_execution_template(root, rel_path, field_values))
    issues.extend(_validate_queued_record_orientation_contract(root, rel_path, field_values))
    return issues


def _validate_queued_record_execution_template(
    root: Path,
    rel_path: str,
    field_values: dict[str, str],
) -> list[HygieneIssue]:
    axis = field_values.get("research_axis", "").strip()
    cycle_label = field_values.get("cycle_label", "").strip()
    if not axis or not cycle_label:
        return []
    cycle = _queued_cycle_for_record(root, cycle_label, axis)
    if cycle is None:
        return []
    template = cycle.get("execution_template")
    if not isinstance(template, dict):
        return []

    issues: list[HygieneIssue] = []

    def require_snippets(field_names: tuple[str, ...], snippets: list[str], message: str) -> None:
        text = " ".join(field_values.get(field_name, "") for field_name in field_names)
        missing = [snippet for snippet in snippets if snippet and snippet not in text]
        if missing:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    message + ": " + ", ".join(missing),
                )
            )

    require_snippets(
        ("scenario_or_config_path",),
        [RESEARCH_CYCLE_QUEUE_PROTOCOL_PATH, "execution_template"],
        "queued research-cycle record scenario_or_config_path must cite the queue execution_template",
    )

    planned_label = field_values.get("planned_evidence_label", "").strip()
    expected_label = str(template.get("evidence_label", "")).strip()
    if expected_label and planned_label != expected_label:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"queued research-cycle record planned_evidence_label must match {expected_label!r}",
            )
        )

    template_kind = str(template.get("template_kind", "")).strip()
    is_topology_route_return_mix = template_kind == "topology_return_cost_route_return_mix"
    controls = _string_values(template.get("control_labels", [])) or _string_values(cycle.get("required_controls", []))
    require_snippets(
        ("selected_controls",),
        controls,
        "queued research-cycle record selected_controls must include queue controls",
    )
    instance_key = "instances" if is_topology_route_return_mix else "smoke_instances"
    require_snippets(
        ("instance_paths",),
        _string_values(template.get(instance_key, [])),
        "queued research-cycle record instance_paths must include queue smoke instances",
    )

    seed_budget_fields = ("seed_policy", "budget_and_stopping")
    required_seed_budget = []
    seed_base = template.get("seed_base")
    runs = template.get("runs")
    if seed_base is not None:
        required_seed_budget.append(str(seed_base))
    if runs is not None:
        required_seed_budget.append(str(runs))
    required_seed_budget.extend(str(budget) for budget in template.get("budgets", []) if isinstance(budget, int))
    budget_note = str(template.get("budget_note", "")).strip()
    if budget_note:
        required_seed_budget.append(budget_note)
    required_seed_budget.append("solution_cost_calls")
    require_snippets(
        seed_budget_fields,
        required_seed_budget,
        "queued research-cycle record seed_policy and budget_and_stopping must inherit queue seed and budget fields",
    )

    outputs = template.get("outputs", {})
    if isinstance(outputs, dict):
        output_values = [str(value) for value in outputs.values() if isinstance(value, str)]
        require_snippets(
            ("expected_outputs", "raw_csv", "summary_csv", "pairwise_csv_when_controlled"),
            output_values,
            "queued research-cycle record output fields must include queue output paths",
        )
        for field_name, output_key in (("raw_csv", "raw"), ("summary_csv", "summary")):
            output_path = str(outputs.get(output_key, "")).strip()
            if output_path:
                require_snippets(
                    (field_name,),
                    [output_path],
                    f"queued research-cycle record {field_name} must inherit queue {output_key} output",
                )
        if is_topology_route_return_mix:
            pairwise_outputs = [
                str(value).strip()
                for key, value in outputs.items()
                if "pairwise" in str(key) and str(value).strip()
            ]
        else:
            pairwise_outputs = [
                str(outputs.get(key, "")).strip()
                for key in ("pairwise_runs", "pairwise_by_instance", "pairwise_summary")
                if str(outputs.get(key, "")).strip()
            ]
        require_snippets(
            ("pairwise_csv_when_controlled",),
            pairwise_outputs,
            "queued research-cycle record pairwise_csv_when_controlled must inherit queue pairwise outputs",
        )

    exact_source = str(template.get("exact_source", "")).strip()
    if is_topology_route_return_mix:
        require_snippets(
            ("exact_reference_artifact", "exact_reference_policy", "exact_gap_policy"),
            ["topology-return-cost", "exact"],
            "queued topology research-cycle record exact fields must cite variation-specific exact anchors",
        )
        require_snippets(
            ("focused_smoke_command",),
            [
                str(template.get("runner", "")).strip(),
                str(template.get("pairwise_analyzer", "")).strip(),
                str(template.get("scenario_config", "")).strip(),
                str(template.get("candidate_label", "")).strip(),
                "--heuristic",
                "--heuristic-budget",
            ],
            "queued topology research-cycle record focused_smoke_command must cite topology runner commands",
        )
    else:
        require_snippets(
            ("exact_reference_artifact", "exact_reference_policy", "exact_gap_policy"),
            [REQUIRED_BASELINE_EXACT_REFERENCE, exact_source],
            "queued research-cycle record exact reference fields must include queue exact source",
        )
        require_snippets(
            ("focused_smoke_command",),
            ["inspect_research_cycle_queue.py", "--candidate-algorithm", "--candidate-config"],
            "queued research-cycle record focused_smoke_command must point to queue inspector candidate commands",
        )
    return issues


def _validate_queued_record_orientation_contract(
    root: Path,
    rel_path: str,
    field_values: dict[str, str],
) -> list[HygieneIssue]:
    axis = field_values.get("research_axis", "").strip()
    cycle_label = field_values.get("cycle_label", "").strip()
    if not axis or not cycle_label:
        return []
    cycle = _queued_cycle_for_record(root, cycle_label, axis)
    if cycle is None:
        return []
    contract = cycle.get("orientation_contract")
    if not isinstance(contract, dict):
        return []

    issues: list[HygieneIssue] = []

    def require_snippets(field_names: tuple[str, ...], snippets: list[str], message: str) -> None:
        text = " ".join(field_values.get(field_name, "") for field_name in field_names)
        missing = [snippet for snippet in snippets if snippet and snippet not in text]
        if missing:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    message + ": " + ", ".join(missing),
                )
            )

    require_snippets(
        ("scenario_or_config_path",),
        [
            RESEARCH_CYCLE_QUEUE_PROTOCOL_PATH,
            "orientation_contract",
            str(contract.get("first_artifact", "")).strip(),
        ],
        "queued research-cycle record scenario_or_config_path must cite the queue orientation_contract",
    )

    planned_label = field_values.get("planned_evidence_label", "").strip()
    expected_label = str(cycle.get("planned_evidence_label", "")).strip()
    if expected_label and planned_label != expected_label:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"queued research-cycle record planned_evidence_label must match {expected_label!r}",
            )
        )

    require_snippets(
        ("selected_controls", "control_relevance"),
        _string_values(cycle.get("required_controls", [])) + _record_contract_snippets(contract.get("control_policy")),
        "queued research-cycle record control fields must include orientation controls and policy",
    )
    require_snippets(
        ("instance_paths",),
        _string_values(contract.get("smoke_instances", [])),
        "queued research-cycle record instance_paths must include orientation smoke instances",
    )

    max_city_count = contract.get("max_city_count")
    if isinstance(max_city_count, int):
        require_snippets(
            ("max_city_count",),
            [str(max_city_count)],
            "queued research-cycle record max_city_count must inherit orientation max_city_count",
        )

    require_snippets(
        ("seed_policy", "budget_and_stopping"),
        _record_contract_snippets(contract.get("seed_policy"))
        + _record_contract_snippets(contract.get("budget_policy")),
        "queued research-cycle record seed_policy and budget_and_stopping must inherit orientation policy",
    )
    require_snippets(
        ("exact_reference_policy", "exact_gap_policy"),
        _record_contract_snippets(contract.get("exact_reference_policy")),
        "queued research-cycle record exact reference fields must inherit orientation exact policy",
    )
    require_snippets(
        ("focused_smoke_command",),
        _record_contract_snippets(contract.get("focused_command_hint")),
        "queued research-cycle record focused_smoke_command must inherit orientation focused hint",
    )

    evidence_policy = contract.get("evidence_label_policy", {})
    if isinstance(evidence_policy, dict) and evidence_policy:
        require_snippets(
            ("allowed_claims_if_successful", "remaining_hypotheses", "evidence_labels_checked"),
            [str(label) for label in evidence_policy.values() if str(label).strip()],
            "queued research-cycle record evidence-policy fields must include orientation evidence labels",
        )

    outputs = contract.get("expected_outputs", {})
    if isinstance(outputs, dict):
        output_values = [str(value) for value in outputs.values() if isinstance(value, str)]
        require_snippets(
            ("expected_outputs", "raw_csv", "summary_csv", "pairwise_csv_when_controlled"),
            output_values,
            "queued research-cycle record output fields must include orientation output paths",
        )
        for field_name, output_key in (("raw_csv", "raw"), ("summary_csv", "summary")):
            output_path = str(outputs.get(output_key, "")).strip()
            if output_path:
                require_snippets(
                    (field_name,),
                    [output_path],
                    f"queued research-cycle record {field_name} must inherit orientation {output_key} output",
                )
        pairwise_outputs = [
            str(outputs.get(key, "")).strip()
            for key in ("pairwise_runs", "pairwise_by_instance", "pairwise_summary")
            if str(outputs.get(key, "")).strip()
        ]
        if pairwise_outputs:
            require_snippets(
                ("pairwise_csv_when_controlled",),
                pairwise_outputs,
                "queued research-cycle record pairwise_csv_when_controlled must inherit orientation pairwise outputs",
            )
    return issues


def _record_contract_snippets(value: Any) -> list[str]:
    text = str(value or "")
    snippets: list[str] = []
    for snippet in (
        "local_search_no_new_move_control",
        "ils_p2_block_default",
        "grasp_rcl2_lsp1",
        "deterministic",
        "20260612",
        "solution_cost_calls",
        "rust_exact_noneuclidean_upto14",
        "heuristic-only",
        "docs/theory/",
        "exact anchors",
        "variation-specific exact",
        "tests.test_local_search",
        "no-new-move",
        "exact/reference rows",
        "semantics match",
    ):
        if snippet.lower() in text.lower():
            snippets.append(snippet)
    return snippets or ([text] if text else [])


def _queued_cycle_for_record(root: Path, cycle_label: str, axis: str) -> dict[str, Any] | None:
    queue_path = root / RESEARCH_CYCLE_QUEUE_PROTOCOL_PATH
    try:
        data = json.loads(queue_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    cycles = data.get("queued_cycles")
    if not isinstance(cycles, list):
        return None
    expected_slug = _slug(cycle_label)
    for cycle in cycles:
        if not isinstance(cycle, dict):
            continue
        if str(cycle.get("axis", "")).strip() != axis:
            continue
        if str(cycle.get("cycle_label", "")).strip() == cycle_label:
            return cycle
        if _slug(str(cycle.get("cycle_label", ""))) == expected_slug:
            return cycle
    return None


def _candidate_row_for_record(root: Path, candidate_id: str) -> dict[str, Any] | None:
    registry_path = root / RESEARCH_HYPOTHESIS_REGISTRY_PATH
    try:
        data = json.loads(registry_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    rows = data.get("hypotheses")
    if not isinstance(rows, list):
        return None
    for row in rows:
        if not isinstance(row, dict):
            continue
        if str(row.get("candidate_id", "")).strip() == candidate_id:
            return row
    return None


def validate_research_cycle_queue(root: Path = ROOT) -> list[HygieneIssue]:
    root = root.resolve()
    queue_path = root / RESEARCH_CYCLE_QUEUE_PROTOCOL_PATH
    if not queue_path.exists():
        return [
            HygieneIssue(
                "error",
                RESEARCH_CYCLE_QUEUE_PROTOCOL_PATH,
                "research-cycle queue protocol is missing",
            )
        ]
    return validate_research_cycle_queue_file(queue_path, root)


def validate_research_cycle_queue_file(
    queue_path: Path,
    root: Path = ROOT,
) -> list[HygieneIssue]:
    root = root.resolve()
    rel_path = _display_path(queue_path, root)
    try:
        with queue_path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        return [HygieneIssue("error", rel_path, f"invalid JSON: {exc}")]
    if not isinstance(data, dict):
        return [HygieneIssue("error", rel_path, "research-cycle queue protocol must be a JSON object")]

    issues: list[HygieneIssue] = []
    expected_scalars = {
        "protocol_label": "research_cycle_queue_v1",
        "status": "planned",
        "evidence_label": "diagnostic_evidence",
        "work_units_kind": "solution_cost_calls",
        "baseline_manifest": BASELINE_MANIFEST_PATH,
    }
    for field, expected in expected_scalars.items():
        actual = str(data.get(field, "")).strip()
        if actual != expected:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue field {field} must be {expected!r}",
                )
            )

    executable_controls = _baseline_executable_controls(root)

    validation_track = data.get("validation_track", {})
    if not isinstance(validation_track, dict):
        issues.append(HygieneIssue("error", rel_path, "research-cycle queue validation_track missing"))
        validation_track = {}
    primary_track = str(validation_track.get("primary", "")).lower()
    euclidean_policy = str(validation_track.get("euclidean_policy", "")).lower()
    if "noneuclidean" not in primary_track and "non-euclidean" not in primary_track:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle queue must keep non-Euclidean as primary validation",
            )
        )
    if "diagnostic" not in euclidean_policy or "complete" in euclidean_policy:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle queue must keep Euclidean evidence diagnostic-only",
            )
        )

    queue_policy = data.get("queue_policy", {})
    if not isinstance(queue_policy, dict):
        issues.append(HygieneIssue("error", rel_path, "research-cycle queue queue_policy missing"))
        queue_policy = {}
    do_not_skip = set(_string_values(queue_policy.get("do_not_skip", [])))
    missing_skip_gates = sorted(REQUIRED_RESEARCH_CYCLE_QUEUE_SKIP_GATES - do_not_skip)
    if missing_skip_gates:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle queue do_not_skip is missing gates: "
                + ", ".join(missing_skip_gates),
            )
        )
    queue_forbidden = " ".join(_string_values(queue_policy.get("forbidden_claims", []))).lower()
    for required_phrase in ("euclidean reproduction", "heuristic baseline", "heuristic-only", "local memetic implementation"):
        if required_phrase not in queue_forbidden:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue forbidden_claims must include {required_phrase!r}",
                )
            )

    cycles = data.get("queued_cycles", [])
    if not isinstance(cycles, list) or not cycles:
        return issues + [HygieneIssue("error", rel_path, "research-cycle queue queued_cycles missing")]
    cycle_dicts = [cycle for cycle in cycles if isinstance(cycle, dict)]
    if len(cycle_dicts) != len(cycles):
        issues.append(HygieneIssue("error", rel_path, "research-cycle queue entries must be objects"))

    axes = [str(cycle.get("axis", "")) for cycle in cycle_dicts]
    first_axis_sequence: list[str] = []
    for axis in axes:
        if axis and axis not in first_axis_sequence:
            first_axis_sequence.append(axis)
    if tuple(first_axis_sequence[: len(REQUIRED_RESEARCH_CYCLE_QUEUE_AXES)]) != REQUIRED_RESEARCH_CYCLE_QUEUE_AXES:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle queue first cycles must cover axes in order: "
                + ", ".join(REQUIRED_RESEARCH_CYCLE_QUEUE_AXES),
            )
        )
    missing_axes = sorted(set(REQUIRED_RESEARCH_CYCLE_QUEUE_AXES) - set(axes))
    if missing_axes:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle queue is missing axes: " + ", ".join(missing_axes),
            )
        )

    priorities: list[int] = []
    for index, cycle in enumerate(cycle_dicts, 1):
        label = str(cycle.get("cycle_label", "")).strip() or f"cycle #{index}"
        priority = cycle.get("priority")
        if not isinstance(priority, int):
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {label} priority must be an integer",
                )
            )
        else:
            cycle_status = str(cycle.get("cycle_status", "")).strip().lower()
            if not cycle_status.startswith("executed"):
                priorities.append(priority)

        axis = str(cycle.get("axis", "")).strip()
        if axis not in REQUIRED_RESEARCH_CYCLE_AXIS_GATES:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {label} uses unknown axis {axis!r}",
                )
            )
            expected_gate = ""
        else:
            expected_gate = REQUIRED_RESEARCH_CYCLE_AXIS_GATES[axis]

        starter_record = str(cycle.get("starter_record", "")).strip()
        if not starter_record:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {label} starter_record missing",
                )
            )
        elif not (root / starter_record).exists():
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {label} references missing starter_record {starter_record}",
                )
            )

        gate = str(cycle.get("required_gate", "")).strip()
        if expected_gate and gate != expected_gate:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {label} required_gate must be {expected_gate}",
                )
            )
        if gate and not (root / gate).exists():
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {label} references missing required_gate {gate}",
                )
            )

        planned_label = str(cycle.get("planned_evidence_label", "")).strip()
        if planned_label not in ALLOWED_EVIDENCE_LABELS:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {label} uses unknown planned_evidence_label {planned_label!r}",
                )
            )

        primary = str(cycle.get("primary_validation_track", "")).lower()
        if "noneuclidean" not in primary and "non-euclidean" not in primary:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {label} must use non-Euclidean primary validation",
                )
            )

        minimum_tests = _string_values(cycle.get("minimum_tests", []))
        tests_text = " ".join(minimum_tests).lower()
        if "unittest" not in tests_text:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {label} must require the Python unittest suite",
                )
            )
        if not _string_values(cycle.get("required_controls", [])):
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {label} must list required controls or exact-anchor controls",
                )
            )

        if axis == "metaheuristics":
            controls = set(_string_values(cycle.get("required_controls", [])))
            template = cycle.get("execution_template")
            template_kind = str(template.get("template_kind", "")).strip() if isinstance(template, dict) else ""
            if template_kind != "topology_return_cost_route_return_mix":
                missing_controls = sorted(REQUIRED_BASELINE_CONTROL_LABELS - controls)
                if missing_controls:
                    issues.append(
                        HygieneIssue(
                            "error",
                            rel_path,
                            f"research-cycle queue {label} is missing baseline controls: "
                            + ", ".join(missing_controls),
                        )
                    )
                missing_executable_controls = sorted(
                    control
                    for control in controls & REQUIRED_BASELINE_CONTROL_LABELS
                    if control not in executable_controls
                )
                if missing_executable_controls:
                    issues.append(
                        HygieneIssue(
                            "error",
                            rel_path,
                            f"research-cycle queue {label} references controls without runner specs: "
                            + ", ".join(missing_executable_controls),
                        )
                    )
            issues.extend(
                _validate_metaheuristic_execution_template(
                    cycle.get("execution_template"),
                    root,
                    rel_path,
                    label,
                    controls,
                    planned_label,
                )
            )
        if axis in REQUIRED_ORIENTATION_CONTRACT_KINDS:
            issues.extend(
                _validate_orientation_contract(
                    cycle.get("orientation_contract"),
                    root,
                    rel_path,
                    label,
                    axis,
                )
            )
    if priorities and priorities != sorted(priorities):
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "research-cycle queue priorities must be sorted ascending",
            )
        )
    return issues


def _validate_orientation_contract(
    contract: Any,
    root: Path,
    rel_path: str,
    cycle_label: str,
    axis: str,
) -> list[HygieneIssue]:
    if not isinstance(contract, dict):
        return [
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} orientation_contract must be an object",
            )
        ]
    issues: list[HygieneIssue] = []
    expected_kind = REQUIRED_ORIENTATION_CONTRACT_KINDS[axis]
    if contract.get("contract_kind") != expected_kind:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} orientation_contract contract_kind must be {expected_kind}",
            )
        )

    for field in (
        "first_artifact",
        "control_policy",
        "seed_policy",
        "budget_policy",
        "exact_reference_policy",
        "focused_command_hint",
    ):
        if not str(contract.get(field, "")).strip():
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} orientation_contract {field} is missing",
                )
            )

    max_city_count = contract.get("max_city_count")
    if not isinstance(max_city_count, int) or max_city_count < 1:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} orientation_contract max_city_count must be a positive integer",
            )
        )

    smoke_instances = _string_values(contract.get("smoke_instances", []))
    if not smoke_instances:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} orientation_contract smoke_instances missing",
            )
        )
    for instance_path in smoke_instances:
        lower_path = instance_path.lower()
        if "noneuclidean" not in lower_path and "non-euclidean" not in lower_path:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} orientation_contract smoke instance is not non-Euclidean: {instance_path}",
                )
            )
        if not (root / instance_path).exists():
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} orientation_contract references missing smoke instance {instance_path}",
                )
            )

    outputs = contract.get("expected_outputs", {})
    if not isinstance(outputs, dict):
        outputs = {}
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} orientation_contract expected_outputs must be an object",
            )
        )
    missing_outputs = sorted(REQUIRED_ORIENTATION_CONTRACT_OUTPUTS[axis] - set(outputs))
    if missing_outputs:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} orientation_contract expected_outputs missing: "
                + ", ".join(missing_outputs),
            )
        )
    for output_key, output_path in outputs.items():
        path_text = str(output_path)
        if not path_text.startswith("experiments/runs/") or not path_text.endswith(".csv"):
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} orientation_contract output {output_key} must be an experiments/runs CSV",
                )
            )

    joined_contract = " ".join(_string_values(contract)).lower()
    if axis == "local_search":
        for required_phrase in ("local_search_no_new_move_control", "solution_cost_calls", "tests.test_local_search"):
            if required_phrase.lower() not in joined_contract:
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        f"research-cycle queue {cycle_label} orientation_contract must mention {required_phrase}",
                    )
                )
    if axis == "problem_variations":
        for required_phrase in ("docs/theory/", "exact anchors", "variation-specific exact"):
            if required_phrase.lower() not in joined_contract:
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        f"research-cycle queue {cycle_label} orientation_contract must mention {required_phrase}",
                    )
                )
        evidence_policy = contract.get("evidence_label_policy", {})
        if not isinstance(evidence_policy, dict):
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} orientation_contract evidence_label_policy must be an object",
                )
            )
            evidence_policy = {}
        for key, expected_label in REQUIRED_PROBLEM_VARIATION_EVIDENCE_POLICY.items():
            if evidence_policy.get(key) != expected_label:
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        f"research-cycle queue {cycle_label} orientation_contract evidence_label_policy {key} must be {expected_label}",
                    )
                )
        forbidden_labels = {
            "paper_claim",
            "validated_reproduction",
            "new_heuristic_result",
            "new_variant_heuristic_result_without_exact_reference",
        }
        forbidden_present = sorted(
            label
            for label in _string_values(evidence_policy)
            if label in forbidden_labels
        )
        if forbidden_present:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} orientation_contract evidence_label_policy uses forbidden labels: "
                    + ", ".join(forbidden_present),
                )
            )
    return issues


def validate_control_registry_sync(root: Path = ROOT) -> list[HygieneIssue]:
    root = root.resolve()
    baseline_path = root / BASELINE_MANIFEST_PATH
    readiness_path = root / RESEARCH_PLATFORM_READINESS_PATH
    gate_path = root / METAHEURISTIC_EXPERIMENT_GATE_PATH
    required_paths = [
        (BASELINE_MANIFEST_PATH, baseline_path),
        (RESEARCH_PLATFORM_READINESS_PATH, readiness_path),
        (METAHEURISTIC_EXPERIMENT_GATE_PATH, gate_path),
    ]
    missing_paths = [label for label, path in required_paths if not path.exists()]
    if missing_paths:
        return [
            HygieneIssue(
                "error",
                "control_registry_sync",
                "control registry sync is missing required files: " + ", ".join(missing_paths),
            )
        ]

    loaded: dict[str, dict[str, Any]] = {}
    for label, path in required_paths:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            return [HygieneIssue("error", label, f"invalid JSON for control registry sync: {exc}")]
        if not isinstance(data, dict):
            return [HygieneIssue("error", label, "JSON for control registry sync must be an object")]
        loaded[label] = data

    baseline = loaded[BASELINE_MANIFEST_PATH]
    readiness = loaded[RESEARCH_PLATFORM_READINESS_PATH]
    gate = loaded[METAHEURISTIC_EXPERIMENT_GATE_PATH]
    registry = baseline.get("control_registry", {})
    baseline_controls = set(_string_values(registry.get("required_for_new_metaheuristic_cycle", [])))
    readiness_controls = _readiness_metaheuristic_controls(readiness)
    gate_controls = set(
        _string_values(
            gate.get("baseline_controls", {}).get("recommended_labels", [])
            if isinstance(gate.get("baseline_controls"), dict)
            else []
        )
    )

    issues: list[HygieneIssue] = []
    if baseline_controls != REQUIRED_BASELINE_CONTROL_LABELS:
        issues.append(
            HygieneIssue(
                "error",
                BASELINE_MANIFEST_PATH,
                "baseline manifest required controls drifted from canonical set: "
                + _set_delta_text(REQUIRED_BASELINE_CONTROL_LABELS, baseline_controls),
            )
        )
    if readiness_controls != baseline_controls:
        issues.append(
            HygieneIssue(
                "error",
                RESEARCH_PLATFORM_READINESS_PATH,
                "readiness manifest current_controls must match baseline manifest required controls ("
                + _set_delta_text(baseline_controls, readiness_controls)
                + ")",
            )
        )
    if gate_controls != baseline_controls:
        issues.append(
            HygieneIssue(
                "error",
                METAHEURISTIC_EXPERIMENT_GATE_PATH,
                "metaheuristic gate recommended_labels must match baseline manifest required controls ("
                + _set_delta_text(baseline_controls, gate_controls)
                + ")",
            )
        )
    return issues


def validate_baseline_manifest(root: Path = ROOT) -> list[HygieneIssue]:
    root = root.resolve()
    manifest_path = root / BASELINE_MANIFEST_PATH
    if not manifest_path.exists():
        return [HygieneIssue("error", BASELINE_MANIFEST_PATH, "baseline manifest is missing")]
    return validate_baseline_manifest_file(manifest_path, root)


def _baseline_executable_controls(root: Path) -> set[str]:
    manifest_path = root / BASELINE_MANIFEST_PATH
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set()
    if not isinstance(data, dict):
        return set()
    registry = data.get("control_registry", {})
    if not isinstance(registry, dict):
        return set()
    executable: set[str] = set()
    for control in registry.get("heuristic_controls", []):
        if not isinstance(control, dict):
            continue
        label = str(control.get("label", ""))
        algorithm = str(control.get("algorithm", ""))
        expected_flag = REQUIRED_CONTROL_RUNNER_FLAGS.get(algorithm)
        if (
            label
            and control.get("runner") == REQUIRED_CONTROL_RUNNER
            and expected_flag is not None
            and control.get("runner_config_flag") == expected_flag
            and str(control.get("runner_config", "")).startswith(f"{label}:")
        ):
            executable.add(label)
    return executable


def _validate_metaheuristic_execution_template(
    template: Any,
    root: Path,
    rel_path: str,
    cycle_label: str,
    required_controls: set[str],
    planned_label: str,
) -> list[HygieneIssue]:
    if not isinstance(template, dict):
        return [
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} execution_template must be an object",
            )
        ]
    if str(template.get("template_kind", "")).strip() == "topology_return_cost_route_return_mix":
        return _validate_topology_route_return_mix_template(
            template,
            root,
            rel_path,
            cycle_label,
            required_controls,
            planned_label,
        )
    issues: list[HygieneIssue] = []
    if template.get("runner") != REQUIRED_CONTROL_RUNNER:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} execution_template runner must be {REQUIRED_CONTROL_RUNNER}",
            )
        )
    if template.get("pairwise_analyzer") != REQUIRED_PAIRWISE_ANALYZER:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} execution_template pairwise_analyzer must be {REQUIRED_PAIRWISE_ANALYZER}",
            )
        )
    for path_field in ("runner", "pairwise_analyzer", "exact_source"):
        path_text = str(template.get(path_field, ""))
        if not path_text or not (root / path_text).exists():
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} execution_template references missing {path_field}: {path_text}",
                )
            )

    smoke_instances = set(_string_values(template.get("smoke_instances", [])))
    missing_instances = sorted(REQUIRED_METAHEURISTIC_SMOKE_INSTANCES - smoke_instances)
    if missing_instances:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} execution_template is missing smoke instances: "
                + ", ".join(missing_instances),
            )
        )
    for instance_path in smoke_instances:
        lower_path = instance_path.lower()
        if "noneuclidean" not in lower_path and "non-euclidean" not in lower_path:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} execution_template smoke instance is not non-Euclidean: {instance_path}",
                )
            )
        if not (root / instance_path).exists():
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} execution_template references missing smoke instance {instance_path}",
                )
            )

    if template.get("runs") != 3:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} execution_template runs must be 3",
            )
        )
    if template.get("budgets") != [600]:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} execution_template budgets must be [600]",
            )
        )
    if template.get("seed_base") != 20260612:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} execution_template seed_base must be 20260612",
            )
        )
    if template.get("exact_source") != f"experiments/runs/{REQUIRED_BASELINE_EXACT_REFERENCE}.csv":
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} execution_template exact_source must use {REQUIRED_BASELINE_EXACT_REFERENCE}",
            )
        )
    if template.get("evidence_label") != planned_label or template.get("evidence_label") != "diagnostic_evidence":
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} execution_template evidence_label must remain diagnostic_evidence",
            )
        )
    if "hard_solution_cost_call" not in str(template.get("budget_note", "")):
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} execution_template budget_note must describe solution_cost_calls",
            )
        )
    for field in ("protocol_label", "analysis_scope"):
        if not str(template.get(field, "")).strip():
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} execution_template {field} is missing",
                )
            )
    template_controls = set(_string_values(template.get("control_labels", [])))
    if template_controls != required_controls:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} execution_template control_labels must match required_controls",
            )
        )

    outputs = template.get("outputs", {})
    if not isinstance(outputs, dict):
        outputs = {}
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} execution_template outputs must be an object",
            )
        )
    missing_outputs = sorted(REQUIRED_METAHEURISTIC_SMOKE_OUTPUTS - set(outputs))
    if missing_outputs:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} execution_template outputs missing: "
                + ", ".join(missing_outputs),
            )
        )
    for output_key in REQUIRED_METAHEURISTIC_SMOKE_OUTPUTS & set(outputs):
        output_path = str(outputs.get(output_key, ""))
        if not output_path.startswith("experiments/runs/") or not output_path.endswith(".csv"):
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} execution_template output {output_key} must be an experiments/runs CSV",
                )
            )

    pairwise = template.get("pairwise", {})
    if not isinstance(pairwise, dict):
        pairwise = {}
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} execution_template pairwise must be an object",
            )
        )
    if pairwise.get("evidence_label") != "diagnostic_evidence":
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} execution_template pairwise evidence_label must remain diagnostic_evidence",
            )
        )
    for field in ("protocol_label", "analysis_scope"):
        if not str(pairwise.get(field, "")).strip():
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} execution_template pairwise {field} is missing",
                )
            )
    return issues


def _validate_topology_route_return_mix_template(
    template: dict[str, object],
    root: Path,
    rel_path: str,
    cycle_label: str,
    required_controls: set[str],
    planned_label: str,
) -> list[HygieneIssue]:
    issues: list[HygieneIssue] = []
    expected_controls = {"ils_return_cost", "ils", "grasp_vnd"}
    if required_controls != expected_controls:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} topology controls must be "
                + ", ".join(sorted(expected_controls)),
            )
        )
    if template.get("runner") != "scripts/run_topology_return_cost_smoke.py":
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} topology runner must be scripts/run_topology_return_cost_smoke.py",
            )
        )
    if template.get("pairwise_analyzer") != REQUIRED_PAIRWISE_ANALYZER:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} topology pairwise_analyzer must be {REQUIRED_PAIRWISE_ANALYZER}",
            )
        )
    for path_field in ("runner", "pairwise_analyzer", "scenario_config"):
        path_text = str(template.get(path_field, ""))
        if not path_text or not (root / path_text).exists():
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} topology template references missing {path_field}: {path_text}",
                )
            )

    instances = _string_values(template.get("instances", []))
    required_instances = {
        "data/instances/noneuclidean/Mauritania10n.car",
        "data/instances/noneuclidean/Colombia11n.car",
        "data/instances/noneuclidean/Angola12n.car",
        "data/instances/noneuclidean/Peru13n.car",
        "data/instances/noneuclidean/Libia14n.car",
        "data/instances/noneuclidean/BrasilRJ14n.car",
    }
    missing_instances = sorted(required_instances - set(instances))
    if missing_instances:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} topology template is missing instances: "
                + ", ".join(missing_instances),
            )
        )
    for instance_path in instances:
        lower_path = instance_path.lower()
        if "noneuclidean" not in lower_path and "non-euclidean" not in lower_path:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} topology instance is not non-Euclidean: {instance_path}",
                )
            )
        if not (root / instance_path).exists():
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} topology template references missing instance {instance_path}",
                )
            )

    if template.get("runs") != 10:
        issues.append(HygieneIssue("error", rel_path, f"research-cycle queue {cycle_label} topology runs must be 10"))
    if template.get("budgets") != [600, 1200]:
        issues.append(
            HygieneIssue("error", rel_path, f"research-cycle queue {cycle_label} topology budgets must be [600, 1200]")
        )
    if template.get("seed_base") != 20260612:
        issues.append(
            HygieneIssue("error", rel_path, f"research-cycle queue {cycle_label} topology seed_base must be 20260612")
        )
    if template.get("max_cities") != 14:
        issues.append(HygieneIssue("error", rel_path, f"research-cycle queue {cycle_label} topology max_cities must be 14"))
    if template.get("max_states") != 25000000:
        issues.append(
            HygieneIssue("error", rel_path, f"research-cycle queue {cycle_label} topology max_states must be 25000000")
        )
    if template.get("work_units_kind") != "solution_cost_calls":
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} topology work_units_kind must be solution_cost_calls",
            )
        )
    if planned_label != "new_variant_heuristic_result":
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} topology planned_evidence_label must be new_variant_heuristic_result",
            )
        )
    if not str(template.get("candidate_label", "")).strip():
        issues.append(HygieneIssue("error", rel_path, f"research-cycle queue {cycle_label} topology candidate_label is missing"))
    template_controls = set(_string_values(template.get("control_labels", [])))
    if template_controls != required_controls:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} topology control_labels must match required_controls",
            )
        )

    outputs = template.get("outputs", {})
    if not isinstance(outputs, dict):
        outputs = {}
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} topology outputs must be an object",
            )
        )
    required_outputs = {
        "b600_raw",
        "b600_summary",
        "b600_pairwise",
        "b600_pairwise_by_instance",
        "b600_pairwise_summary",
        "b1200_raw",
        "b1200_summary",
        "b1200_pairwise",
        "b1200_pairwise_by_instance",
        "b1200_pairwise_summary",
    }
    missing_outputs = sorted(required_outputs - set(outputs))
    if missing_outputs:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} topology outputs missing: "
                + ", ".join(missing_outputs),
            )
        )
    for output_key in required_outputs & set(outputs):
        output_path = str(outputs.get(output_key, ""))
        if not output_path.startswith("experiments/runs/") or not output_path.endswith(".csv"):
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} topology output {output_key} must be an experiments/runs CSV",
                )
            )

    pairwise = template.get("pairwise", {})
    if not isinstance(pairwise, dict):
        pairwise = {}
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} topology pairwise must be an object",
            )
        )
    if pairwise.get("evidence_label") != "new_variant_heuristic_result":
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"research-cycle queue {cycle_label} topology pairwise evidence_label must be new_variant_heuristic_result",
            )
        )
    for field in ("protocol_label_template", "analysis_scope_template"):
        if not str(pairwise.get(field, "")).strip():
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"research-cycle queue {cycle_label} topology pairwise {field} is missing",
                )
            )
    if not _string_values(pairwise.get("pairs", [])):
        issues.append(HygieneIssue("error", rel_path, f"research-cycle queue {cycle_label} topology pairwise pairs missing"))
    return issues


def validate_baseline_manifest_file(manifest_path: Path, root: Path = ROOT) -> list[HygieneIssue]:
    root = root.resolve()
    rel_path = _display_path(manifest_path, root)
    try:
        with manifest_path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        return [HygieneIssue("error", rel_path, f"invalid JSON: {exc}")]
    if not isinstance(data, dict):
        return [HygieneIssue("error", rel_path, "baseline manifest must be a JSON object")]

    issues: list[HygieneIssue] = []
    status = data.get("scientific_status", {})
    if not isinstance(status, dict):
        issues.append(HygieneIssue("error", rel_path, "baseline manifest scientific_status missing"))
        status = {}
    if status.get("noneuclidean", {}).get("status") != "primary_validation_track":
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "baseline manifest must keep non-Euclidean as primary_validation_track",
            )
        )
    if status.get("euclidean", {}).get("status") != "unresolved_instance_semantics":
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "baseline manifest must keep Euclidean as unresolved_instance_semantics",
            )
        )

    artifacts = data.get("artifacts", [])
    artifact_labels = {
        str(artifact.get("label", "")) for artifact in artifacts if isinstance(artifact, dict)
    }
    if REQUIRED_BASELINE_EXACT_REFERENCE not in artifact_labels:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"baseline manifest is missing exact reference artifact {REQUIRED_BASELINE_EXACT_REFERENCE}",
            )
        )

    registry = data.get("control_registry")
    if not isinstance(registry, dict):
        return issues + [HygieneIssue("error", rel_path, "baseline manifest control_registry missing")]
    if registry.get("primary_validation_track") != "noneuclidean_exact_known":
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "control_registry primary_validation_track must be noneuclidean_exact_known",
            )
        )
    if registry.get("exact_reference_artifact") != REQUIRED_BASELINE_EXACT_REFERENCE:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"control_registry exact_reference_artifact must be {REQUIRED_BASELINE_EXACT_REFERENCE}",
            )
        )
    if "diagnostic_only" not in str(registry.get("euclidean_boundary", "")).lower():
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "control_registry euclidean_boundary must remain diagnostic_only",
            )
        )
    required_for_cycle = set(_string_values(registry.get("required_for_new_metaheuristic_cycle", [])))
    missing_cycle_controls = sorted(REQUIRED_BASELINE_CONTROL_LABELS - required_for_cycle)
    if missing_cycle_controls:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "control_registry required_for_new_metaheuristic_cycle is missing controls: "
                + ", ".join(missing_cycle_controls),
            )
        )

    controls = {
        str(control.get("label", "")): control
        for control in registry.get("heuristic_controls", [])
        if isinstance(control, dict)
    }
    missing_controls = sorted(REQUIRED_BASELINE_CONTROL_LABELS - set(controls))
    if missing_controls:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "control_registry heuristic_controls is missing controls: " + ", ".join(missing_controls),
            )
        )
    for label in sorted(REQUIRED_BASELINE_CONTROL_LABELS & set(controls)):
        control = controls[label]
        algorithm = str(control.get("algorithm", ""))
        if control.get("primary_track") != "noneuclidean_exact_known":
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"control {label} must use primary_track noneuclidean_exact_known",
                )
            )
        if control.get("summary_status") != "available":
            issues.append(
                HygieneIssue("error", rel_path, f"control {label} summary_status must be available")
            )
        summary = control.get("summary", {})
        if not isinstance(summary, dict):
            issues.append(HygieneIssue("error", rel_path, f"control {label} summary must be an object"))
            summary = {}
        if summary.get("work_units_kind") != "solution_cost_calls":
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"control {label} summary must use solution_cost_calls",
                )
            )
        if summary.get("evidence_label") != "new_heuristic_result":
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"control {label} summary must use evidence_label new_heuristic_result",
                )
            )
        for path_field in ("source_summary_path", "source_report"):
            path_text = str(control.get(path_field, ""))
            if not path_text or not (root / path_text).exists():
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        f"control {label} references missing {path_field}: {path_text}",
                    )
                )
        expected_flag = REQUIRED_CONTROL_RUNNER_FLAGS.get(algorithm)
        runner = str(control.get("runner", ""))
        runner_flag = str(control.get("runner_config_flag", ""))
        runner_config = str(control.get("runner_config", ""))
        if runner != REQUIRED_CONTROL_RUNNER:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"control {label} runner must be {REQUIRED_CONTROL_RUNNER}",
                )
            )
        if expected_flag is None or runner_flag != expected_flag:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"control {label} runner_config_flag must match algorithm {algorithm}",
                )
            )
        if not runner_config.startswith(f"{label}:"):
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"control {label} runner_config must start with {label}:",
                )
            )
        if not (root / REQUIRED_CONTROL_RUNNER).exists():
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"control {label} references missing runner: {REQUIRED_CONTROL_RUNNER}",
                )
            )
    comparators = {
        str(comparator.get("label", "")): comparator
        for comparator in registry.get("scoped_variant_comparators", [])
        if isinstance(comparator, dict)
    }
    if REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL not in comparators:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "control_registry scoped_variant_comparators is missing "
                + REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL,
            )
        )
    else:
        comparator = comparators[REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL]
        if comparator.get("status") != "scoped_comparator_not_global_baseline":
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                    "must not be marked as a global baseline",
                )
            )
        if comparator.get("role") != "current_scoped_variant_comparator":
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                    "must use role current_scoped_variant_comparator",
                )
            )
        if comparator.get("variation") != "asymmetric_travel_costs":
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                    "must remain tied to asymmetric_travel_costs",
                )
            )
        if comparator.get("algorithm") != "grasp_vnd":
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                    "must use algorithm grasp_vnd",
                )
            )
        recommended = comparator.get("recommended_comparator", {})
        if not isinstance(recommended, dict) or recommended.get("algorithm") != "grasp_vnd":
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                    "must declare GRASP+VND as recommended_comparator",
                )
            )
        compared_against = comparator.get("compared_against", [])
        compared_labels = {
            str(item.get("config_label", ""))
            for item in compared_against
            if isinstance(item, dict)
        }
        if "ils_p2_block_default" not in compared_labels:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                    "must record comparison against ils_p2_block_default",
                )
            )
        if comparator.get("primary_track") != "noneuclidean_exact_known":
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                    "must use primary_track noneuclidean_exact_known",
                )
            )
        evidence = set(_string_values(comparator.get("evidence_labels", [])))
        missing_evidence = sorted(REQUIRED_SCOPED_VARIANT_COMPARATOR_EVIDENCE - evidence)
        if missing_evidence:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                    "is missing evidence labels: "
                    + ", ".join(missing_evidence),
                )
            )
        forbidden_evidence = evidence & {"validated_reproduction", "new_heuristic_result"}
        if forbidden_evidence:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                    "must not use global or reproduction evidence labels: "
                    + ", ".join(sorted(forbidden_evidence)),
                )
            )
        if comparator.get("summary_status") != "available":
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                    "summary_status must be available",
                )
            )
        scenario_config = str(comparator.get("scenario_config", ""))
        if not scenario_config or not (root / scenario_config).exists():
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                    f"references missing scenario_config: {scenario_config}",
                )
            )
        scope = comparator.get("scope", {})
        if not isinstance(scope, dict):
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} scope must be an object",
                )
            )
            scope = {}
        if scope.get("instance_class") != "noneuclidean":
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                    "scope.instance_class must be noneuclidean",
                )
            )
        if scope.get("instance_count") != 6:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                    "scope.instance_count must be 6",
                )
            )
        if scope.get("work_units_kind") != "solution_cost_calls":
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                    "scope.work_units_kind must be solution_cost_calls",
                )
            )
        if scope.get("comparison_basis") != "equal_cap_not_equal_consumed_evaluations":
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                    "must preserve equal-cap comparison basis",
                )
            )
        for path_field in (
            "source_report",
            "source_summary_paths",
            "source_pairwise_summary_paths",
        ):
            path_values = list(_string_values(comparator.get(path_field, [])))
            if not path_values:
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                        f"must declare {path_field}",
                    )
                )
                continue
            for path_text in path_values:
                if not (root / path_text).exists():
                    issues.append(
                        HygieneIssue(
                            "error",
                            rel_path,
                            f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                            f"references missing {path_field}: {path_text}",
                        )
                    )
        limits = " ".join(_string_values(comparator.get("limits", []))).lower()
        for required_phrase in ("not a global cars baseline", "not euclidean reproduction"):
            if required_phrase not in limits:
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        f"scoped comparator {REQUIRED_SCOPED_VARIANT_COMPARATOR_LABEL} "
                        f"limits must include {required_phrase!r}",
                    )
                )
    forbidden_claims = " ".join(_string_values(registry.get("forbidden_claims", []))).lower()
    for required_phrase in ("local memetic implementation", "euclidean", "exact-anchored"):
        if required_phrase not in forbidden_claims:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"control_registry forbidden_claims must include {required_phrase!r}",
                )
            )
    return issues


def validate_protocol_file(protocol_path: Path, root: Path = ROOT) -> list[HygieneIssue]:
    root = root.resolve()
    try:
        with protocol_path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        return [
            HygieneIssue(
                "error",
                _display_path(protocol_path, root),
                f"invalid JSON: {exc}",
            )
        ]

    issues: list[HygieneIssue] = []
    rel_path = _display_path(protocol_path, root)
    issues.extend(_validate_evidence_labels(data, rel_path))
    issues.extend(_validate_protocol_contract(data, rel_path))
    issues.extend(_validate_validation_track(data, rel_path))
    issues.extend(_validate_path_references(data, rel_path, root))
    issues.extend(_validate_skip_exact_policy(data, rel_path))
    return issues


def validate_readiness_manifest(root: Path = ROOT) -> list[HygieneIssue]:
    root = root.resolve()
    manifest_path = root / RESEARCH_PLATFORM_READINESS_PATH
    if not manifest_path.exists():
        return [
            HygieneIssue(
                "error",
                RESEARCH_PLATFORM_READINESS_PATH,
                "research platform readiness manifest is missing",
            )
        ]
    return validate_readiness_manifest_file(manifest_path, root)


def validate_readiness_manifest_file(manifest_path: Path, root: Path = ROOT) -> list[HygieneIssue]:
    root = root.resolve()
    rel_path = _display_path(manifest_path, root)
    try:
        with manifest_path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        return [HygieneIssue("error", rel_path, f"invalid JSON: {exc}")]

    if not isinstance(data, dict):
        return [HygieneIssue("error", rel_path, "readiness manifest must be a JSON object")]

    issues: list[HygieneIssue] = []
    expected_scalars = {
        "audit_label": "research_platform_readiness_v1",
        "status": "active",
        "evidence_label": "diagnostic_evidence",
        "overall_assessment": "ready_for_incremental_noneuclidean_research_not_goal_complete",
    }
    for field, expected in expected_scalars.items():
        actual = str(data.get(field, "")).strip()
        if actual != expected:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"readiness manifest field {field} must be {expected!r}",
                )
            )

    evidence_classes = set(_string_values(data.get("evidence_classes", [])))
    missing_evidence_classes = sorted(REQUIRED_READINESS_EVIDENCE_CLASSES - evidence_classes)
    if missing_evidence_classes:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "readiness manifest is missing evidence classes: "
                + ", ".join(missing_evidence_classes),
            )
        )

    tracks = {
        str(track.get("track", "")): track
        for track in data.get("scientific_tracks", [])
        if isinstance(track, dict)
    }
    if tracks.get("sbpo_noneuclidean_explicit_matrix", {}).get("status") != "primary_validation_ready":
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "readiness manifest must keep non-Euclidean track as primary_validation_ready",
            )
        )
    euclidean_track = tracks.get("sbpo_euclidean_euc2d_vector", {})
    if euclidean_track.get("status") != "historical_comparability_limited":
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "readiness manifest must keep Euclidean track as historical_comparability_limited",
            )
        )
    euclidean_limits = " ".join(_string_values(euclidean_track.get("limits", []))).lower()
    if "do not claim euclidean reproduction" not in euclidean_limits:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "readiness manifest Euclidean track must forbid reproduction claims",
            )
        )

    axes = {
        str(axis.get("axis", ""))
        for axis in data.get("research_axes", [])
        if isinstance(axis, dict)
    }
    required_axes = {"metaheuristics", "local_search", "problem_variations", "experiment_infrastructure"}
    missing_axes = sorted(required_axes - axes)
    if missing_axes:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "readiness manifest is missing research axes: " + ", ".join(missing_axes),
            )
        )

    session_axes = {
        str(session.get("axis", ""))
        for session in data.get("recommended_next_sessions", [])
        if isinstance(session, dict)
    }
    missing_session_axes = sorted(REQUIRED_RECOMMENDED_NEXT_SESSION_AXES - session_axes)
    if missing_session_axes:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "readiness manifest recommended_next_sessions is missing axes: "
                + ", ".join(missing_session_axes),
            )
        )
    sessions = [
        session for session in data.get("recommended_next_sessions", []) if isinstance(session, dict)
    ]
    for axis, gate_path in REQUIRED_RECOMMENDED_AXIS_GATES.items():
        if not any(
            str(session.get("axis", "")) == axis
            and str(session.get("required_gate", "")) == gate_path
            for session in sessions
        ):
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    "readiness manifest recommended_next_sessions must include "
                    f"{gate_path} for axis {axis}",
                )
            )

    gates = data.get("minimum_next_session_gates")
    if not isinstance(gates, list) or not all(isinstance(gate, str) for gate in gates):
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "readiness manifest minimum_next_session_gates must be a list of strings",
            )
        )
    elif tuple(gates) != REQUIRED_READINESS_GATES:
        missing_gates = [gate for gate in REQUIRED_READINESS_GATES if gate not in gates]
        extra_gates = [gate for gate in gates if gate not in REQUIRED_READINESS_GATES]
        details: list[str] = []
        if missing_gates:
            details.append("missing gates: " + "; ".join(missing_gates))
        if extra_gates:
            details.append("unexpected gates: " + "; ".join(extra_gates))
        if not details:
            details.append("gate order differs from canonical order")
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "readiness manifest minimum_next_session_gates drifted from canonical contract ("
                + " | ".join(details)
                + ")",
            )
        )

    anti_claims = " ".join(_string_values(data.get("anti_claims", []))).lower()
    for required_phrase in (
        "do not claim the broad project objective is complete",
        "do not claim euclidean reproduction is complete",
        "do not label new variant results as sbpo 2025 reproduction",
    ):
        if required_phrase not in anti_claims:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"readiness manifest anti_claims must include {required_phrase!r}",
                )
            )

    return issues


def validate_readiness_handoff_sync(root: Path = ROOT) -> list[HygieneIssue]:
    root = root.resolve()
    issues: list[HygieneIssue] = []
    expected_gates = set(REQUIRED_READINESS_GATES)
    for doc_path, gate_terms in READINESS_HANDOFF_GATE_TERMS.items():
        missing_gate_configs = sorted(expected_gates - set(gate_terms))
        if missing_gate_configs:
            issues.append(
                HygieneIssue(
                    "error",
                    doc_path,
                    "readiness handoff sync config is missing gates: "
                    + ", ".join(missing_gate_configs),
                )
            )
        path = root / doc_path
        if not path.exists():
            issues.append(HygieneIssue("error", doc_path, "readiness handoff document is missing"))
            continue
        text = _normalized_text(path.read_text(encoding="utf-8"))
        for gate in REQUIRED_READINESS_GATES:
            for term in gate_terms.get(gate, ()):
                if term.lower() not in text:
                    issues.append(
                        HygieneIssue(
                            "error",
                            doc_path,
                            f"readiness handoff for gate {gate!r} is missing term {term!r}",
                        )
                    )
    return issues


def validate_result_csv_file(csv_path: Path, root: Path = ROOT) -> list[HygieneIssue]:
    root = root.resolve()
    rel_path = _display_path(csv_path, root)
    try:
        with csv_path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            headers = set(reader.fieldnames or [])
            schema = _csv_schema_for(csv_path, headers)
            if schema is None:
                return []
            rows = list(reader)
    except csv.Error as exc:
        return [HygieneIssue("error", rel_path, f"invalid CSV: {exc}")]

    issues: list[HygieneIssue] = []
    missing = sorted(schema.required_columns - headers)
    if missing:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"{schema.name} CSV missing required columns: {', '.join(missing)}",
            )
        )
        return issues
    if not rows:
        issues.append(HygieneIssue("error", rel_path, f"{schema.name} CSV has no data rows"))
        return issues

    if "evidence_label" in headers:
        unknown_labels = sorted(
            {
                row["evidence_label"]
                for row in rows
                if row.get("evidence_label") and row["evidence_label"] not in ALLOWED_EVIDENCE_LABELS
            }
        )
        if unknown_labels:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"{schema.name} CSV uses unknown evidence labels: {', '.join(unknown_labels)}",
                )
            )
    if "work_units_kind" in headers:
        blank_work_units = _blank_value_count(rows, "work_units_kind")
        if blank_work_units:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"{schema.name} CSV has {blank_work_units} rows with blank work_units_kind",
                )
            )
        unknown_work_units = _unknown_values(rows, "work_units_kind", ALLOWED_WORK_UNITS_KINDS)
        if unknown_work_units:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"{schema.name} CSV uses unsupported work_units_kind values: "
                    f"{', '.join(unknown_work_units)}",
                )
            )
    if "analysis_scope" in headers:
        blank_analysis_scope = _blank_value_count(rows, "analysis_scope")
        if blank_analysis_scope:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"{schema.name} CSV has {blank_analysis_scope} rows with blank analysis_scope",
                )
            )
    if "status" in headers:
        blank_status = _blank_value_count(rows, "status")
        if blank_status:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"{schema.name} CSV has {blank_status} rows with blank status",
                )
            )
        unknown_statuses = _unknown_values(
            rows,
            "status",
            ALLOWED_RESULT_STATUSES,
            normalize_lower=True,
        )
        if unknown_statuses:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"{schema.name} CSV uses unsupported status values: {', '.join(unknown_statuses)}",
                )
            )
    for column in sorted(BOOLEAN_RESULT_COLUMNS & headers):
        unknown_booleans = _unknown_values(
            rows,
            column,
            BOOLEAN_TEXT_VALUES,
            normalize_lower=True,
            allow_blank=True,
        )
        if unknown_booleans:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"{schema.name} CSV uses non-boolean values in {column}: "
                    f"{', '.join(unknown_booleans)}",
                )
            )
    issues.extend(_validate_numeric_result_columns(rows, headers, schema.name, rel_path))
    issues.extend(_validate_frequency_bounds(rows, headers, schema.name, rel_path))
    issues.extend(_validate_pairwise_count_consistency(rows, headers, schema.name, rel_path))
    issues.extend(_validate_segment_diagnostic_count_bounds(rows, headers, schema.name, rel_path))
    issues.extend(_validate_csv_lineage(csv_path, schema.name, rel_path))
    issues.extend(_validate_csv_aggregate_counts(csv_path, rows, headers, schema.name, rel_path))
    return issues


def validate_markdown_claim_file(markdown_path: Path, root: Path = ROOT) -> list[HygieneIssue]:
    root = root.resolve()
    rel_path = _display_path(markdown_path, root)
    text = markdown_path.read_text(encoding="utf-8")
    issues: list[HygieneIssue] = []
    for line_number, heading, paragraph in _markdown_paragraphs(text.splitlines()):
        if _claim_context_is_allowed(heading, paragraph):
            continue
        for claim_label, pattern in FORBIDDEN_CLAIM_PATTERNS:
            if pattern.search(paragraph):
                excerpt = paragraph[:160]
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        f"possible forbidden claim {claim_label} near line {line_number}: {excerpt}",
                    )
                )
    return issues


def validate_artifact_index_coverage(root: Path = ROOT) -> list[HygieneIssue]:
    root = root.resolve()
    index_path = root / ARTIFACT_INDEX_PATH
    if not index_path.exists():
        return [HygieneIssue("error", ARTIFACT_INDEX_PATH, "artifact index is missing")]
    index_text = index_path.read_text(encoding="utf-8")
    missing = [
        _display_path(artifact_path, root)
        for artifact_path in _artifact_index_coverage_paths(root)
        if _display_path(artifact_path, root) not in index_text
    ]
    if not missing:
        return []
    preview = ", ".join(missing[:10])
    suffix = "" if len(missing) <= 10 else f", ... ({len(missing)} total)"
    return [
        HygieneIssue(
            "error",
            ARTIFACT_INDEX_PATH,
            f"artifact index is missing current artifacts: {preview}{suffix}",
        )
    ]


def validate_evidence_anchor_ledger(root: Path = ROOT) -> list[HygieneIssue]:
    root = root.resolve()
    ledger_path = root / EVIDENCE_ANCHOR_LEDGER_PATH
    if not ledger_path.exists():
        return [HygieneIssue("error", EVIDENCE_ANCHOR_LEDGER_PATH, "evidence anchor ledger is missing")]
    rows = _evidence_anchor_rows(ledger_path)
    if not rows:
        return [
            HygieneIssue(
                "error",
                EVIDENCE_ANCHOR_LEDGER_PATH,
                "evidence anchor ledger table is missing or empty",
            )
        ]

    issues: list[HygieneIssue] = []
    for line_number, topic, evidence_cell, anchor_cell in rows:
        labels = re.findall(r"`([A-Za-z][A-Za-z0-9_]*)`", evidence_cell)
        if not labels:
            issues.append(
                HygieneIssue(
                    "error",
                    EVIDENCE_ANCHOR_LEDGER_PATH,
                    f"evidence anchor row near line {line_number} for {topic!r} has no evidence label",
                )
            )
        for label in labels:
            if label not in ALLOWED_EVIDENCE_LABELS:
                issues.append(
                    HygieneIssue(
                        "error",
                        EVIDENCE_ANCHOR_LEDGER_PATH,
                        f"evidence anchor row near line {line_number} uses unknown evidence label {label!r}",
                    )
                )

        anchors = re.findall(r"`([^`]+)`", anchor_cell)
        if not anchors:
            issues.append(
                HygieneIssue(
                    "error",
                    EVIDENCE_ANCHOR_LEDGER_PATH,
                    f"evidence anchor row near line {line_number} for {topic!r} has no anchor path",
                )
            )
        for anchor in anchors:
            if _is_local_artifact_path(anchor) and not (root / anchor).exists():
                issues.append(
                    HygieneIssue(
                        "error",
                        EVIDENCE_ANCHOR_LEDGER_PATH,
                        f"evidence anchor row near line {line_number} references missing path {anchor}",
                    )
                )
    return issues


def _validate_markdown_claim_boundaries(root: Path) -> list[HygieneIssue]:
    issues: list[HygieneIssue] = []
    for markdown_path in _markdown_claim_paths(root):
        issues.extend(validate_markdown_claim_file(markdown_path, root))
    return issues


def _markdown_paragraphs(lines: list[str]) -> list[tuple[int, str, str]]:
    paragraphs: list[tuple[int, str, str]] = []
    in_code_block = False
    current: list[str] = []
    start_line = 1
    current_heading = ""
    for line_number, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("```"):
            if current:
                paragraphs.append((start_line, current_heading, " ".join(current)))
                current = []
            in_code_block = not in_code_block
            continue
        if in_code_block:
            continue
        if stripped.startswith("#"):
            if current:
                paragraphs.append((start_line, current_heading, " ".join(current)))
                current = []
            current_heading = stripped.lstrip("#").strip().lower()
            continue
        if not stripped:
            if current:
                paragraphs.append((start_line, current_heading, " ".join(current)))
                current = []
            continue
        if not current:
            start_line = line_number
        current.append(stripped)
    if current:
        paragraphs.append((start_line, current_heading, " ".join(current)))
    return paragraphs


def _evidence_anchor_rows(ledger_path: Path) -> list[tuple[int, str, str, str]]:
    lines = ledger_path.read_text(encoding="utf-8").splitlines()
    header_index: int | None = None
    for index, line in enumerate(lines):
        parts = _split_markdown_table_row(line)
        if parts == ["Topic", "Evidence class", "Anchor"]:
            header_index = index
            break
    if header_index is None:
        return []

    rows: list[tuple[int, str, str, str]] = []
    for offset, line in enumerate(lines[header_index + 1 :], header_index + 2):
        parts = _split_markdown_table_row(line)
        if parts is None:
            break
        if len(parts) != 3:
            continue
        if all(re.fullmatch(r":?-+:?", part) for part in parts):
            continue
        topic, evidence_cell, anchor_cell = parts
        rows.append((offset, topic, evidence_cell, anchor_cell))
    return rows


def _split_markdown_table_row(line: str) -> list[str] | None:
    stripped = line.strip()
    if not stripped.startswith("|") or not stripped.endswith("|"):
        return None
    return [part.strip() for part in stripped.strip("|").split("|")]


def _claim_context_is_allowed(heading: str, paragraph: str) -> bool:
    normalized_heading = heading.lower()
    if any(marker in normalized_heading for marker in CLAIM_SKIP_HEADINGS):
        return True
    normalized_paragraph = paragraph.lower()
    return any(marker in normalized_paragraph for marker in CLAIM_NEGATION_MARKERS)


def _validate_csv_lineage(csv_path: Path, schema_name: str, rel_path: str) -> list[HygieneIssue]:
    candidates = _csv_lineage_source_candidates(csv_path, schema_name)
    if not candidates:
        return []
    if any(candidate.exists() for candidate in candidates):
        return []
    candidate_text = ", ".join(candidate.name for candidate in candidates)
    return [
        HygieneIssue(
            "error",
            rel_path,
            f"{schema_name} CSV is missing an expected source CSV: {candidate_text}",
        )
    ]


def _csv_lineage_source_candidates(csv_path: Path, schema_name: str) -> list[Path]:
    name = csv_path.name
    if schema_name == "hard_budget_summary" and name.endswith("_summary.csv"):
        stem = name[: -len("_summary.csv")]
        return [csv_path.with_name(stem + "_runs.csv"), csv_path.with_name(stem + ".csv")]
    if schema_name in {"hard_budget_pairwise_summary", "generic_pairwise_summary"}:
        if name.endswith("_pairwise_summary.csv"):
            stem = name[: -len("_pairwise_summary.csv")]
            return [
                csv_path.with_name(stem + "_pairwise_runs.csv"),
                csv_path.with_name(stem + "_pairwise.csv"),
            ]
        return []
    if schema_name == "segment_diagnostic_summary" and name.endswith("_target_summary.csv"):
        stem = name[: -len("_target_summary.csv")]
        return [csv_path.with_name(stem + "_target_pairwise.csv")]
    if schema_name == "segment_diagnostic_summary" and name.endswith("_segment_summary.csv"):
        stem = name[: -len("_segment_summary.csv")]
        return [csv_path.with_name(stem + "_segment_pairwise.csv")]
    return []


def _csv_lineage_existing_source(csv_path: Path, schema_name: str) -> Path | None:
    for candidate in _csv_lineage_source_candidates(csv_path, schema_name):
        if candidate.exists():
            return candidate
    return None


def _validate_csv_aggregate_counts(
    csv_path: Path,
    rows: list[dict[str, str]],
    headers: set[str],
    schema_name: str,
    rel_path: str,
) -> list[HygieneIssue]:
    source_path = _csv_lineage_existing_source(csv_path, schema_name)
    if source_path is None:
        return []
    if schema_name == "hard_budget_summary":
        return _validate_summary_counts_from_source(
            rows,
            headers,
            source_path,
            schema_name,
            rel_path,
            expected_count_column="total_runs",
            key_column_filter=HARD_BUDGET_SUMMARY_KEY_COLUMNS,
            metric_family="hard_budget_summary",
        )
    if schema_name in {"hard_budget_pairwise_summary", "generic_pairwise_summary"}:
        return _validate_summary_counts_from_source(
            rows,
            headers,
            source_path,
            schema_name,
            rel_path,
            expected_count_column="paired_runs",
            key_column_filter=None,
            metric_family="pairwise_summary",
        )
    if schema_name == "segment_diagnostic_summary":
        return _validate_segment_diagnostic_summary_from_source(
            rows,
            headers,
            source_path,
            schema_name,
            rel_path,
        )
    return []


def _validate_segment_diagnostic_summary_from_source(
    rows: list[dict[str, str]],
    headers: set[str],
    source_path: Path,
    schema_name: str,
    rel_path: str,
) -> list[HygieneIssue]:
    try:
        with source_path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            source_headers = set(reader.fieldnames or [])
            source_rows = list(reader)
    except csv.Error as exc:
        return [HygieneIssue("error", rel_path, f"source CSV {source_path.name} is invalid: {exc}")]

    key_columns = [
        "analysis_scope",
        "protocol_label",
        "pair_label",
        "budget_label",
        "scenario",
        "scenario_source",
        "name",
    ]
    required_summary_columns = set(key_columns) | {"runs"}
    required_source_columns = set(key_columns)
    missing_summary_columns = sorted(required_summary_columns - headers)
    missing_source_columns = sorted(required_source_columns - source_headers)
    if missing_summary_columns:
        return [
            HygieneIssue(
                "error",
                rel_path,
                f"{schema_name} CSV missing columns for segment aggregate checks: "
                f"{', '.join(missing_summary_columns)}",
            )
        ]
    if missing_source_columns:
        return [
            HygieneIssue(
                "error",
                rel_path,
                f"{schema_name} source CSV {source_path.name} missing columns for segment aggregate checks: "
                f"{', '.join(missing_source_columns)}",
            )
        ]

    source_groups = _aggregate_source_groups(source_rows, key_columns)
    mismatch_count = 0
    metric_mismatch_count = 0
    for row in rows:
        source_group = source_groups.get(_row_key(row, key_columns))
        expected_runs = _parse_optional_int(row.get("runs"))
        if source_group is None or expected_runs is None or expected_runs != source_group["count"]:
            mismatch_count += 1
            continue
        if _direct_metric_mismatch_count(
            row,
            source_group["rows"],
            headers,
            source_headers,
            "segment_diagnostic_summary",
        ):
            metric_mismatch_count += 1
    issues: list[HygieneIssue] = []
    if mismatch_count:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"{schema_name} CSV has {mismatch_count} rows whose segment aggregate counts do not match "
                f"{source_path.name}",
            )
        )
    if metric_mismatch_count:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"{schema_name} CSV has {metric_mismatch_count} rows whose segment direct metrics do not match "
                f"{source_path.name}",
            )
        )
    return issues


def _validate_summary_counts_from_source(
    rows: list[dict[str, str]],
    headers: set[str],
    source_path: Path,
    schema_name: str,
    rel_path: str,
    *,
    expected_count_column: str,
    key_column_filter: set[str] | None,
    metric_family: str,
) -> list[HygieneIssue]:
    try:
        with source_path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            source_headers = set(reader.fieldnames or [])
            source_rows = list(reader)
    except csv.Error as exc:
        return [HygieneIssue("error", rel_path, f"source CSV {source_path.name} is invalid: {exc}")]

    key_columns = [
        column
        for column in AGGREGATE_KEY_COLUMNS
        if column in headers
        and column in source_headers
        and (key_column_filter is None or column in key_column_filter)
    ]
    required_source_columns = set(key_columns) | {"name"}
    missing_source_columns = sorted(required_source_columns - source_headers)
    if missing_source_columns:
        return [
            HygieneIssue(
                "error",
                rel_path,
                f"{schema_name} source CSV {source_path.name} missing columns for aggregate checks: "
                f"{', '.join(missing_source_columns)}",
            )
        ]

    source_groups = _aggregate_source_groups(source_rows, key_columns)
    mismatch_count = 0
    metric_mismatch_count = 0
    for row in rows:
        source_group = source_groups.get(_row_key(row, key_columns))
        expected_count = _parse_optional_int(row.get(expected_count_column))
        expected_instances = _parse_optional_int(row.get("instances"))
        if source_group is None or expected_count is None:
            mismatch_count += 1
            continue
        if expected_count != source_group["count"]:
            mismatch_count += 1
            continue
        if expected_instances is not None and expected_instances != len(source_group["names"]):
            mismatch_count += 1
            continue
        if _direct_metric_mismatch_count(row, source_group["rows"], headers, source_headers, metric_family):
            metric_mismatch_count += 1
    issues: list[HygieneIssue] = []
    if mismatch_count:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"{schema_name} CSV has {mismatch_count} rows whose aggregate counts do not match "
                f"{source_path.name}",
            )
        )
    if metric_mismatch_count:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"{schema_name} CSV has {metric_mismatch_count} rows whose direct metrics do not match "
                f"{source_path.name}",
            )
        )
    return issues


def _direct_metric_mismatch_count(
    summary_row: dict[str, str],
    source_rows: list[dict[str, str]],
    summary_headers: set[str],
    source_headers: set[str],
    metric_family: str,
) -> int:
    expected_metrics: dict[str, int] = {}
    expected_continuous_metrics: dict[str, float] = {}
    if metric_family == "hard_budget_summary":
        if "run_level_exact_matches" in summary_headers and "gap_to_exact_percent" in source_headers:
            expected_metrics["run_level_exact_matches"] = sum(
                1 for row in source_rows if _parse_optional_float(row.get("gap_to_exact_percent")) == 0.0
            )
        if "exact_best_instances" in summary_headers and {"gap_to_exact_percent", "name"} <= source_headers:
            expected_metrics["exact_best_instances"] = len(
                {
                    row.get("name", "")
                    for row in source_rows
                    if _parse_optional_float(row.get("gap_to_exact_percent")) == 0.0
                }
            )
        if "budget_exhausted_runs" in summary_headers and "budget_exhausted" in source_headers:
            expected_metrics["budget_exhausted_runs"] = sum(
                1 for row in source_rows if _is_truthy_text(row.get("budget_exhausted"))
            )
        if "over_budget_runs" in summary_headers and "over_budget" in source_headers:
            expected_metrics["over_budget_runs"] = sum(
                1 for row in source_rows if _is_truthy_text(row.get("over_budget"))
            )
        cost_source_column = _first_present_column(source_headers, ["best_cost", "cost"])
        if cost_source_column is not None:
            _add_mean_metric(
                expected_continuous_metrics,
                "mean_run_cost",
                source_rows,
                cost_source_column,
                summary_headers,
            )
            _add_median_metric(
                expected_continuous_metrics,
                "median_cost",
                source_rows,
                cost_source_column,
                summary_headers,
            )
        if "gap_to_exact_percent" in source_headers:
            _add_mean_metric(
                expected_continuous_metrics,
                "mean_run_gap_to_exact_percent",
                source_rows,
                "gap_to_exact_percent",
                summary_headers,
            )
            _add_median_metric(
                expected_continuous_metrics,
                "median_run_gap_to_exact_percent",
                source_rows,
                "gap_to_exact_percent",
                summary_headers,
            )
            _add_max_metric(
                expected_continuous_metrics,
                "worst_run_gap_to_exact_percent",
                source_rows,
                "gap_to_exact_percent",
                summary_headers,
            )
        if "elapsed_s" in source_headers:
            _add_mean_metric(
                expected_continuous_metrics,
                "mean_time_s",
                source_rows,
                "elapsed_s",
                summary_headers,
            )
        if "evaluations" in source_headers:
            _add_mean_metric(
                expected_continuous_metrics,
                "mean_evaluations",
                source_rows,
                "evaluations",
                summary_headers,
            )
            _add_median_metric(
                expected_continuous_metrics,
                "median_evaluations",
                source_rows,
                "evaluations",
                summary_headers,
            )
            _add_stdev_metric(
                expected_continuous_metrics,
                "stdev_evaluations",
                source_rows,
                "evaluations",
                summary_headers,
            )
            _add_max_metric(
                expected_continuous_metrics,
                "max_observed_evaluations",
                source_rows,
                "evaluations",
                summary_headers,
            )
    elif metric_family == "pairwise_summary":
        if {"baseline_better_runs", "candidate_better_runs", "tie_runs"} <= summary_headers and (
            "relation_for_baseline" in source_headers
        ):
            expected_metrics["baseline_better_runs"] = sum(
                1 for row in source_rows if row.get("relation_for_baseline") == "better"
            )
            expected_metrics["candidate_better_runs"] = sum(
                1 for row in source_rows if row.get("relation_for_baseline") == "worse"
            )
            expected_metrics["tie_runs"] = sum(
                1 for row in source_rows if row.get("relation_for_baseline") == "tie"
            )
        if {"first_better_runs", "second_better_runs", "tie_runs"} <= summary_headers and (
            "relation_for_first" in source_headers
        ):
            expected_metrics["first_better_runs"] = sum(
                1 for row in source_rows if row.get("relation_for_first") == "better"
            )
            expected_metrics["second_better_runs"] = sum(
                1 for row in source_rows if row.get("relation_for_first") == "worse"
            )
            expected_metrics["tie_runs"] = sum(
                1 for row in source_rows if row.get("relation_for_first") == "tie"
            )
        exact_metric_pairs = [
            ("baseline_exact_match_runs", "baseline_exact_match"),
            ("candidate_exact_match_runs", "candidate_exact_match"),
            ("first_exact_match_runs", "first_exact_match"),
            ("second_exact_match_runs", "second_exact_match"),
        ]
        for summary_column, source_column in exact_metric_pairs:
            if summary_column in summary_headers and source_column in source_headers:
                expected_metrics[summary_column] = sum(
                    1 for row in source_rows if _is_truthy_text(row.get(source_column))
                )
        continuous_metric_pairs = [
            ("mean_delta_cost_baseline_minus_candidate", "delta_cost_baseline_minus_candidate", "mean"),
            ("median_delta_cost_baseline_minus_candidate", "delta_cost_baseline_minus_candidate", "median"),
            ("mean_delta_gap_baseline_minus_candidate", "delta_gap_baseline_minus_candidate", "mean"),
            ("median_delta_gap_baseline_minus_candidate", "delta_gap_baseline_minus_candidate", "median"),
            ("mean_baseline_gap_to_exact_percent", "baseline_gap_to_exact_percent", "mean"),
            ("mean_candidate_gap_to_exact_percent", "candidate_gap_to_exact_percent", "mean"),
            ("mean_delta_cost_first_minus_second", "delta_cost_first_minus_second", "mean"),
            ("median_delta_cost_first_minus_second", "delta_cost_first_minus_second", "median"),
            ("mean_delta_gap_first_minus_second", "delta_gap_first_minus_second", "mean"),
            ("median_delta_gap_first_minus_second", "delta_gap_first_minus_second", "median"),
        ]
        for summary_column, source_column, reducer in continuous_metric_pairs:
            if source_column not in source_headers:
                continue
            if reducer == "mean":
                _add_mean_metric(
                    expected_continuous_metrics,
                    summary_column,
                    source_rows,
                    source_column,
                    summary_headers,
                )
            elif reducer == "median":
                _add_median_metric(
                    expected_continuous_metrics,
                    summary_column,
                    source_rows,
                    source_column,
                    summary_headers,
                )
    elif metric_family == "segment_diagnostic_summary":
        if "relation_for_first" in source_headers:
            relation_count_pairs = [
                ("first_better_runs", "better"),
                ("second_better_runs", "worse"),
                ("tie_runs", "tie"),
            ]
            for summary_column, relation in relation_count_pairs:
                if summary_column in summary_headers:
                    expected_metrics[summary_column] = sum(
                        1 for row in source_rows if row.get("relation_for_first") == relation
                    )
        differing_pairs = [
            (
                "restricted_city_positions_differ_runs",
                "first_restricted_city_positions",
                "second_restricted_city_positions",
            ),
            (
                "segment_start_positions_differ_runs",
                "first_segment_start_positions",
                "second_segment_start_positions",
            ),
            (
                "segment_start_signature_differ_runs",
                "first_segment_start_signature",
                "second_segment_start_signature",
            ),
            (
                "segment_return_signature_differ_runs",
                "first_segment_return_signature",
                "second_segment_return_signature",
            ),
        ]
        for summary_column, first_column, second_column in differing_pairs:
            if summary_column in summary_headers and {first_column, second_column} <= source_headers:
                expected_metrics[summary_column] = _differing_text_count(
                    source_rows,
                    first_column,
                    second_column,
                )
        continuous_metric_pairs = [
            ("mean_delta_cost_first_minus_second", "delta_cost_first_minus_second", "mean"),
            ("median_delta_cost_first_minus_second", "delta_cost_first_minus_second", "median"),
            ("mean_delta_gap_first_minus_second", "delta_gap_first_minus_second", "mean"),
            ("median_delta_gap_first_minus_second", "delta_gap_first_minus_second", "median"),
            ("first_mean_solution_segment_count", "first_solution_segment_count", "mean"),
            ("second_mean_solution_segment_count", "second_solution_segment_count", "mean"),
            (
                "mean_delta_solution_segment_count_first_minus_second",
                "delta_solution_segment_count_first_minus_second",
                "mean",
            ),
            (
                "first_mean_restricted_segment_start_count",
                "first_restricted_segment_start_count",
                "mean",
            ),
            (
                "second_mean_restricted_segment_start_count",
                "second_restricted_segment_start_count",
                "mean",
            ),
            (
                "mean_delta_restricted_segment_start_count_first_minus_second",
                "delta_restricted_segment_start_count_first_minus_second",
                "mean",
            ),
            (
                "first_mean_restricted_segment_start_ratio",
                "first_restricted_segment_start_ratio",
                "mean",
            ),
            (
                "second_mean_restricted_segment_start_ratio",
                "second_restricted_segment_start_ratio",
                "mean",
            ),
            (
                "mean_delta_restricted_segment_start_ratio_first_minus_second",
                "delta_restricted_segment_start_ratio_first_minus_second",
                "mean",
            ),
            (
                "first_mean_available_cars_at_segment_start",
                "first_mean_available_cars_at_segment_start",
                "mean",
            ),
            (
                "second_mean_available_cars_at_segment_start",
                "second_mean_available_cars_at_segment_start",
                "mean",
            ),
            (
                "mean_delta_available_cars_at_segment_start_first_minus_second",
                "delta_mean_available_cars_at_segment_start_first_minus_second",
                "mean",
            ),
        ]
        for summary_column, source_column, reducer in continuous_metric_pairs:
            if source_column not in source_headers:
                continue
            if reducer == "mean":
                _add_mean_metric(
                    expected_continuous_metrics,
                    summary_column,
                    source_rows,
                    source_column,
                    summary_headers,
                )
            elif reducer == "median":
                _add_median_metric(
                    expected_continuous_metrics,
                    summary_column,
                    source_rows,
                    source_column,
                    summary_headers,
                )
    mismatches = 0
    for column, expected_value in expected_metrics.items():
        reported_value = _parse_optional_int(summary_row.get(column))
        if reported_value is None or reported_value != expected_value:
            mismatches += 1
    for column, expected_value in expected_continuous_metrics.items():
        reported_value = _parse_optional_float(summary_row.get(column))
        if reported_value is None or not _float_close(reported_value, expected_value):
            mismatches += 1
    return mismatches


def _first_present_column(headers: set[str], candidates: list[str]) -> str | None:
    for candidate in candidates:
        if candidate in headers:
            return candidate
    return None


def _differing_text_count(rows: list[dict[str, str]], first_column: str, second_column: str) -> int:
    return sum(1 for row in rows if row.get(first_column, "") != row.get(second_column, ""))


def _add_mean_metric(
    metrics: dict[str, float],
    summary_column: str,
    source_rows: list[dict[str, str]],
    source_column: str,
    summary_headers: set[str],
) -> None:
    values = _finite_float_values(source_rows, source_column)
    if summary_column in summary_headers and values:
        metrics[summary_column] = sum(values) / len(values)


def _add_median_metric(
    metrics: dict[str, float],
    summary_column: str,
    source_rows: list[dict[str, str]],
    source_column: str,
    summary_headers: set[str],
) -> None:
    values = _finite_float_values(source_rows, source_column)
    if summary_column in summary_headers and values:
        metrics[summary_column] = median(values)


def _add_stdev_metric(
    metrics: dict[str, float],
    summary_column: str,
    source_rows: list[dict[str, str]],
    source_column: str,
    summary_headers: set[str],
) -> None:
    values = _finite_float_values(source_rows, source_column)
    if summary_column in summary_headers and len(values) >= 2:
        metrics[summary_column] = stdev(values)


def _add_max_metric(
    metrics: dict[str, float],
    summary_column: str,
    source_rows: list[dict[str, str]],
    source_column: str,
    summary_headers: set[str],
) -> None:
    values = _finite_float_values(source_rows, source_column)
    if summary_column in summary_headers and values:
        metrics[summary_column] = max(values)


def _finite_float_values(rows: list[dict[str, str]], column: str) -> list[float]:
    values: list[float] = []
    for row in rows:
        value = _parse_optional_float(row.get(column))
        if value is not None:
            values.append(value)
    return values


def _float_close(left: float, right: float) -> bool:
    return math.isclose(
        left,
        right,
        rel_tol=CONTINUOUS_METRIC_TOLERANCE,
        abs_tol=CONTINUOUS_METRIC_TOLERANCE,
    )


def _is_truthy_text(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes"}


def _parse_optional_float(value: str | None) -> float | None:
    value = (value or "").strip()
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _aggregate_source_groups(
    source_rows: list[dict[str, str]],
    key_columns: list[str],
) -> dict[tuple[str, ...], dict[str, Any]]:
    groups: dict[tuple[str, ...], dict[str, Any]] = {}
    for row in source_rows:
        key = _row_key(row, key_columns)
        group = groups.setdefault(key, {"count": 0, "names": set(), "rows": []})
        group["count"] += 1
        group["names"].add(row.get("name", ""))
        group["rows"].append(row)
    return groups


def _row_key(row: dict[str, str], key_columns: list[str]) -> tuple[str, ...]:
    return tuple(row.get(column, "") for column in key_columns)


def _validate_numeric_result_columns(
    rows: list[dict[str, str]],
    headers: set[str],
    schema_name: str,
    rel_path: str,
) -> list[HygieneIssue]:
    issues: list[HygieneIssue] = []
    for column in sorted(INTEGER_RESULT_COLUMNS & headers):
        invalid_values = _invalid_numeric_values(rows, column, int)
        if invalid_values:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"{schema_name} CSV has non-integer values in {column}: "
                    f"{', '.join(invalid_values)}",
                )
            )
            continue
        negative_values = _negative_numeric_values(rows, column, int)
        if negative_values:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"{schema_name} CSV has negative values in {column}: "
                    f"{', '.join(negative_values)}",
                )
            )
    for column in sorted(FLOAT_RESULT_COLUMNS & headers):
        invalid_values = _invalid_numeric_values(rows, column, float)
        if invalid_values:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"{schema_name} CSV has non-finite numeric values in {column}: "
                    f"{', '.join(invalid_values)}",
                )
            )
            continue
        if column in NONNEGATIVE_NUMERIC_COLUMNS:
            negative_values = _negative_numeric_values(rows, column, float)
            if negative_values:
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        f"{schema_name} CSV has negative values in {column}: "
                        f"{', '.join(negative_values)}",
                    )
                )
    return issues


def _validate_pairwise_count_consistency(
    rows: list[dict[str, str]],
    headers: set[str],
    schema_name: str,
    rel_path: str,
) -> list[HygieneIssue]:
    issues: list[HygieneIssue] = []
    pairwise_specs = [
        ("paired_runs", "baseline_better_runs", "candidate_better_runs", "tie_runs"),
        ("paired_runs", "first_better_runs", "second_better_runs", "tie_runs"),
    ]
    for total_column, first_column, second_column, tie_column in pairwise_specs:
        if {total_column, first_column, second_column, tie_column} <= headers:
            mismatch_count = _count_sum_mismatches(
                rows,
                total_column,
                first_column,
                second_column,
                tie_column,
            )
            if mismatch_count:
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        f"{schema_name} CSV has {mismatch_count} rows where "
                        f"{total_column} != {first_column} + {second_column} + {tie_column}",
                    )
                )
    return issues


def _validate_frequency_bounds(
    rows: list[dict[str, str]],
    headers: set[str],
    schema_name: str,
    rel_path: str,
) -> list[HygieneIssue]:
    issues: list[HygieneIssue] = []
    for column in sorted(FREQUENCY_RESULT_COLUMNS & headers):
        out_of_bounds: set[str] = set()
        for row in rows:
            value = _parse_optional_float(row.get(column))
            if value is None:
                continue
            if value < 0.0 or value > 1.0:
                out_of_bounds.add(str(row.get(column)))
        if out_of_bounds:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"{schema_name} CSV has frequency values outside [0, 1] in {column}: "
                    f"{', '.join(sorted(out_of_bounds))}",
                )
            )
    return issues


def _validate_segment_diagnostic_count_bounds(
    rows: list[dict[str, str]],
    headers: set[str],
    schema_name: str,
    rel_path: str,
) -> list[HygieneIssue]:
    required = {
        "runs",
        "segment_start_signature_differ_runs",
        "segment_return_signature_differ_runs",
    }
    if not required <= headers:
        return []
    out_of_bounds = 0
    for row in rows:
        runs = _parse_optional_int(row.get("runs"))
        start_diff = _parse_optional_int(row.get("segment_start_signature_differ_runs"))
        return_diff = _parse_optional_int(row.get("segment_return_signature_differ_runs"))
        if None in (runs, start_diff, return_diff):
            continue
        if start_diff > runs or return_diff > runs:
            out_of_bounds += 1
    if not out_of_bounds:
        return []
    return [
        HygieneIssue(
            "error",
            rel_path,
            f"{schema_name} CSV has {out_of_bounds} rows with segment diagnostic counts above runs",
        )
    ]


def _blank_value_count(rows: list[dict[str, str]], column: str) -> int:
    return sum(1 for row in rows if not (row.get(column) or "").strip())


def _invalid_numeric_values(
    rows: list[dict[str, str]],
    column: str,
    parser: type[int] | type[float],
) -> list[str]:
    invalid: set[str] = set()
    for row in rows:
        raw_value = (row.get(column) or "").strip()
        if not raw_value:
            continue
        try:
            parsed = parser(raw_value)
        except ValueError:
            invalid.add(raw_value)
            continue
        if isinstance(parsed, float) and not math.isfinite(parsed):
            invalid.add(raw_value)
    return sorted(invalid)


def _negative_numeric_values(
    rows: list[dict[str, str]],
    column: str,
    parser: type[int] | type[float],
) -> list[str]:
    negative: set[str] = set()
    for row in rows:
        raw_value = (row.get(column) or "").strip()
        if not raw_value:
            continue
        try:
            parsed = parser(raw_value)
        except ValueError:
            continue
        if isinstance(parsed, float) and not math.isfinite(parsed):
            continue
        if parsed < 0:
            negative.add(raw_value)
    return sorted(negative)


def _count_sum_mismatches(
    rows: list[dict[str, str]],
    total_column: str,
    first_column: str,
    second_column: str,
    tie_column: str,
) -> int:
    mismatches = 0
    for row in rows:
        total = _parse_optional_int(row.get(total_column))
        first = _parse_optional_int(row.get(first_column))
        second = _parse_optional_int(row.get(second_column))
        ties = _parse_optional_int(row.get(tie_column))
        if None in (total, first, second, ties):
            continue
        if total != first + second + ties:
            mismatches += 1
    return mismatches


def _parse_optional_int(value: str | None) -> int | None:
    value = (value or "").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _unknown_values(
    rows: list[dict[str, str]],
    column: str,
    allowed_values: set[str],
    *,
    normalize_lower: bool = False,
    allow_blank: bool = False,
) -> list[str]:
    unknown: set[str] = set()
    for row in rows:
        raw_value = (row.get(column) or "").strip()
        if not raw_value:
            if allow_blank:
                continue
            continue
        checked_value = raw_value.lower() if normalize_lower else raw_value
        if checked_value not in allowed_values:
            unknown.add(raw_value)
    return sorted(unknown)


def _validate_evidence_labels(data: Any, rel_path: str) -> list[HygieneIssue]:
    issues: list[HygieneIssue] = []
    for key_path, value in _walk(data):
        key = key_path[-1] if key_path else ""
        if key == "evidence_label_policy":
            continue
        if "evidence_label" not in key:
            continue
        values = value if isinstance(value, list) else [value]
        for label in values:
            if not isinstance(label, str):
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        f"{'.'.join(key_path)} must be a string evidence label",
                    )
                )
                continue
            if label not in ALLOWED_EVIDENCE_LABELS:
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        f"{'.'.join(key_path)} uses unknown evidence label {label!r}",
                    )
                )
    return issues


def _validate_protocol_contract(data: Any, rel_path: str) -> list[HygieneIssue]:
    if not isinstance(data, dict) or "protocol_label" not in data:
        return []

    issues: list[HygieneIssue] = []
    for required in ("protocol_label", "date", "status", "validation_track", "work_units_kind"):
        if not _has_nonblank_top_level_value(data, required):
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    f"protocol contract is missing required field {required}",
                )
            )

    status = str(data.get("status", "")).strip()
    if status and status not in ALLOWED_PROTOCOL_STATUSES:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"protocol contract uses unknown status {status!r}",
            )
        )

    work_units_kind = str(data.get("work_units_kind", "")).strip()
    if work_units_kind and work_units_kind not in ALLOWED_WORK_UNITS_KINDS:
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                f"protocol contract uses unknown work_units_kind {work_units_kind!r}",
            )
        )

    if not _has_evidence_label_field(data):
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "protocol contract must include at least one evidence-label field",
            )
        )

    if not any(field in data for field in PROTOCOL_OPERATION_FIELDS):
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "protocol contract must include a recommended command, required phase, or decision grid",
            )
        )

    has_repeated_runs = _protocol_has_repeated_runs(data)
    if has_repeated_runs and not _has_seed_policy(data):
        issues.append(
            HygieneIssue(
                "error",
                rel_path,
                "repeated-run protocol contract must include seed_base or seed_policy",
            )
        )

    if status in {"executed", "proposed_not_executed"} and has_repeated_runs:
        outputs = _protocol_output_paths(data)
        if not outputs:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    "repeated-run execution protocol must declare outputs_after_execution",
                )
            )
        elif not any(path.endswith(STRUCTURED_RESULT_SUFFIXES) for path in outputs):
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    "repeated-run execution protocol must declare structured result outputs",
                )
            )

    return issues


def _validate_validation_track(data: Any, rel_path: str) -> list[HygieneIssue]:
    issues: list[HygieneIssue] = []
    tracks = [
        value
        for key_path, value in _walk(data)
        if key_path and key_path[-1] == "validation_track" and isinstance(value, dict)
    ]
    for track in tracks:
        instance_class = str(track.get("instance_class", "")).lower()
        primary_track = str(track.get("primary_track", "")).lower()
        if instance_class == "noneuclidean" or "noneuclidean" in primary_track:
            euclidean_status = str(track.get("euclidean_status", "")).lower()
            if not euclidean_status:
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        "non-Euclidean validation track must state euclidean_status",
                    )
                )
            elif not any(term in euclidean_status for term in ("excluded", "unresolved", "diagnostic")):
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        "euclidean_status must preserve excluded/unresolved/diagnostic boundary",
                    )
                )
    return issues


def _validate_path_references(data: Any, rel_path: str, root: Path) -> list[HygieneIssue]:
    issues: list[HygieneIssue] = []
    for key_path, value in _walk(data):
        if not key_path:
            continue
        key = key_path[-1]
        if key not in PATH_KEYS:
            continue
        for path_text in _path_values(value):
            if not _is_local_artifact_path(path_text):
                continue
            if not (root / path_text).exists():
                issues.append(
                    HygieneIssue(
                        "error",
                        rel_path,
                        f"{'.'.join(key_path)} references missing path {path_text}",
                    )
                )
    if str(data.get("status", "")).lower() == "executed":
        for key_path, value in _walk(data):
            if key_path and key_path[-1] == "outputs_after_execution":
                for path_text in _path_values(value):
                    if _is_local_artifact_path(path_text) and not (root / path_text).exists():
                        issues.append(
                            HygieneIssue(
                                "error",
                                rel_path,
                                f"executed protocol output is missing: {path_text}",
                            )
                        )
    return issues


def _validate_skip_exact_policy(data: Any, rel_path: str) -> list[HygieneIssue]:
    issues: list[HygieneIssue] = []
    for key_path, value in _walk(data):
        if not key_path or key_path[-1] != "exact_reference_policy" or not isinstance(value, dict):
            continue
        if not value.get("skip_exact"):
            continue
        forbidden_claims = " ".join(str(claim).lower() for claim in value.get("forbidden_claims", []))
        if "exact" not in forbidden_claims and "gap" not in forbidden_claims:
            issues.append(
                HygieneIssue(
                    "error",
                    rel_path,
                    "skip_exact policy must include forbidden claims about exact/gap reporting",
                )
            )
    return issues


def _validate_navigation_docs(root: Path) -> list[HygieneIssue]:
    issues: list[HygieneIssue] = []
    for critical in CRITICAL_DOCS:
        if not (root / critical).exists():
            issues.append(HygieneIssue("error", critical, "critical document is missing"))
    for navigation_path_text, required_references in REQUIRED_NAV_REFERENCES.items():
        navigation_path = root / navigation_path_text
        if not navigation_path.exists():
            issues.append(HygieneIssue("error", navigation_path_text, "navigation document is missing"))
            continue
        text = navigation_path.read_text(encoding="utf-8")
        for required in required_references:
            if required not in text:
                issues.append(
                    HygieneIssue(
                        "error",
                        _display_path(navigation_path, root),
                        f"missing critical artifact reference {required}",
                    )
                )
    return issues


def _csv_schema_for(csv_path: Path, headers: set[str]) -> CsvSchema | None:
    variant_raw = {
        "name",
        "class",
        "path",
        "scenario",
        "scenario_source",
        "cities",
        "cars",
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
    }
    if "availability_signature" in headers and variant_raw <= headers:
        return CsvSchema(
            "city_car_availability_raw",
            frozenset(variant_raw | {"restricted_city_count", "available_pair_count"}),
        )
    if "returnable_cities" in headers and variant_raw <= headers:
        return CsvSchema(
            "return_set_variation_raw",
            frozenset(variant_raw | {"returnable_count", "returnable_cities"}),
        )
    if {
        "protocol_label",
        "algorithm",
        "config_label",
        "best_cost",
        "gap_to_exact_percent",
        "budget_exhausted",
        "work_units_kind",
        "evidence_label",
        "status",
    } <= headers:
        return CsvSchema(
            "hard_budget_raw",
            frozenset(
                {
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
                }
            ),
        )
    if {"instance_class", "algorithm", "config_label"} <= headers:
        return CsvSchema(
            "instance_class_behavior",
            frozenset(
                {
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
                }
            ),
        )
    if {"protocol_label", "algorithm", "config_label", "instances", "total_runs"} <= headers:
        return CsvSchema(
            "hard_budget_summary",
            frozenset(
                {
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
                }
            ),
        )
    if {"baseline_algorithm", "candidate_algorithm", "paired_runs"} <= headers:
        return CsvSchema(
            "hard_budget_pairwise_summary",
            frozenset(
                {
                    "protocol_label",
                    "baseline_algorithm",
                    "candidate_algorithm",
                    "paired_runs",
                    "baseline_better_runs",
                    "candidate_better_runs",
                    "tie_runs",
                    "mean_delta_gap_baseline_minus_candidate",
                    "work_units_kind",
                    "evidence_label",
                    "analysis_scope",
                }
            ),
        )
    if {"segment_start_signature_differ_runs", "mean_delta_solution_segment_count_first_minus_second"} <= headers:
        return CsvSchema(
            "segment_diagnostic_summary",
            frozenset(
                {
                    "analysis_scope",
                    "protocol_label",
                    "pair_label",
                    "scenario",
                    "runs",
                    "mean_delta_solution_segment_count_first_minus_second",
                    "segment_start_signature_differ_runs",
                    "segment_return_signature_differ_runs",
                    "work_units_kind",
                    "evidence_label",
                    "status",
                }
            ),
        )
    if {"first_algorithm", "second_algorithm", "paired_runs"} <= headers:
        return CsvSchema(
            "generic_pairwise_summary",
            frozenset(
                {
                    "first_algorithm",
                    "second_algorithm",
                    "paired_runs",
                    "first_better_runs",
                    "second_better_runs",
                    "tie_runs",
                    "mean_delta_cost_first_minus_second",
                    "work_units_kind",
                    "evidence_label",
                }
            ),
        )
    return None


def _result_csv_paths(root: Path, csv_globs: list[str] | None) -> list[Path]:
    patterns = csv_globs or ["experiments/runs/*.csv"]
    paths: list[Path] = []
    for pattern in patterns:
        paths.extend(sorted(root.glob(pattern)))
    return sorted(set(paths))


def _markdown_claim_paths(root: Path) -> list[Path]:
    paths: list[Path] = []
    for pattern in MARKDOWN_CLAIM_GLOBS:
        paths.extend(sorted(root.glob(pattern)))
    return sorted({path for path in paths if path.is_file()})


def _artifact_index_coverage_paths(root: Path) -> list[Path]:
    paths: list[Path] = []
    for pattern in ARTIFACT_INDEX_COVERAGE_GLOBS:
        paths.extend(sorted(root.glob(pattern)))
    return sorted({path for path in paths if path.is_file()})


def _recognized_result_csv_count(root: Path, csv_globs: list[str] | None) -> int:
    count = 0
    for csv_path in _result_csv_paths(root, csv_globs):
        try:
            with csv_path.open(newline="", encoding="utf-8") as handle:
                reader = csv.reader(handle)
                headers = set(next(reader, []))
        except csv.Error:
            continue
        if _csv_schema_for(csv_path, headers) is not None:
            count += 1
    return count


def _checked_markdown_claim_file_count(root: Path) -> int:
    return len(_markdown_claim_paths(root))


def _checked_artifact_index_path_count(root: Path) -> int:
    return len(_artifact_index_coverage_paths(root))


def _checked_evidence_anchor_row_count(root: Path) -> int:
    ledger_path = root / EVIDENCE_ANCHOR_LEDGER_PATH
    if not ledger_path.exists():
        return 0
    return len(_evidence_anchor_rows(ledger_path))


def _checked_protocol_contract_count(root: Path) -> int:
    count = 0
    for protocol_path in (root / "experiments" / "protocols").glob("*.json"):
        try:
            data = json.loads(protocol_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and "protocol_label" in data:
            count += 1
    return count


def _checked_readiness_manifest_count(root: Path) -> int:
    return int((root / RESEARCH_PLATFORM_READINESS_PATH).exists())


def _checked_baseline_manifest_count(root: Path) -> int:
    return int((root / BASELINE_MANIFEST_PATH).exists())


def _checked_readiness_handoff_doc_count(root: Path) -> int:
    return sum(1 for doc_path in READINESS_HANDOFF_GATE_TERMS if (root / doc_path).exists())


def _checked_research_cycle_record_count(root: Path) -> int:
    return len(_research_cycle_record_paths(root))


def _checked_research_cycle_queue_count(root: Path) -> int:
    return int((root / RESEARCH_CYCLE_QUEUE_PROTOCOL_PATH).exists())


def _has_nonblank_top_level_value(data: dict[str, Any], key: str) -> bool:
    value = data.get(key)
    if isinstance(value, str):
        return bool(value.strip())
    return value is not None


def _has_evidence_label_field(data: Any) -> bool:
    return any(
        key_path and key_path[-1] != "evidence_label_policy" and "evidence_label" in key_path[-1]
        for key_path, _value in _walk(data)
    )


def _protocol_has_repeated_runs(data: Any) -> bool:
    for key_path, value in _walk(data):
        if not key_path or key_path[-1] not in PROTOCOL_RUN_COUNT_FIELDS:
            continue
        if isinstance(value, int) and value > 1:
            return True
        if isinstance(value, str):
            parsed = _parse_optional_int(value)
            if parsed is not None and parsed > 1:
                return True
    return False


def _has_seed_policy(data: dict[str, Any]) -> bool:
    return _has_nonblank_top_level_value(data, "seed_base") or _has_nonblank_top_level_value(data, "seed_policy")


def _protocol_output_paths(data: dict[str, Any]) -> list[str]:
    if "outputs_after_execution" not in data:
        return []
    return [value for value in _string_values(data["outputs_after_execution"]) if _is_local_artifact_path(value)]


def _readiness_metaheuristic_controls(readiness: dict[str, Any]) -> set[str]:
    for axis in readiness.get("research_axes", []):
        if isinstance(axis, dict) and axis.get("axis") == "metaheuristics":
            return set(_string_values(axis.get("current_controls", [])))
    return set()


def _set_delta_text(expected: set[str], actual: set[str]) -> str:
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    details: list[str] = []
    if missing:
        details.append("missing: " + ", ".join(missing))
    if extra:
        details.append("extra: " + ", ".join(extra))
    return "; ".join(details) if details else "same members but unexpected mismatch"


def _ordered_delta_text(expected: tuple[str, ...], actual: tuple[str, ...]) -> str:
    missing = [value for value in expected if value not in actual]
    extra = [value for value in actual if value not in expected]
    details: list[str] = []
    if missing:
        details.append("missing: " + "; ".join(missing))
    if extra:
        details.append("extra: " + "; ".join(extra))
    if not details and expected != actual:
        details.append("gate order differs from canonical order")
    return " | ".join(details) if details else "same gates but unexpected mismatch"


def _markdown_heading_slugs(markdown_path: Path) -> set[str]:
    slugs: set[str] = set()
    for line in markdown_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped.startswith("#"):
            continue
        heading = stripped.lstrip("#").strip()
        if heading:
            slugs.add(_slug(heading))
    return slugs


def _markdown_backtick_tokens(markdown_path: Path) -> set[str]:
    return set(re.findall(r"`([a-z][a-z0-9_]+)`", markdown_path.read_text(encoding="utf-8")))


def _markdown_field_values(markdown_path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in markdown_path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\s*-\s+`([a-z][a-z0-9_]+)`[^:]*:\s*(.*)$", line)
        if match:
            values[match.group(1)] = match.group(2).strip()
    return values


def _research_cycle_record_paths(root: Path) -> list[Path]:
    template_path = (root / RESEARCH_CYCLE_TEMPLATE_DOC_PATH).resolve()
    return [
        path
        for path in sorted(root.glob(RESEARCH_CYCLE_RECORD_GLOB))
        if path.resolve() != template_path
    ]


def _slug(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return slug


def _string_values(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        output: list[str] = []
        for item in value:
            output.extend(_string_values(item))
        return output
    if isinstance(value, dict):
        output: list[str] = []
        for item in value.values():
            output.extend(_string_values(item))
        return output
    return []


def _walk(value: Any, prefix: tuple[str, ...] = ()) -> list[tuple[tuple[str, ...], Any]]:
    output = [(prefix, value)]
    if isinstance(value, dict):
        for key, item in value.items():
            output.extend(_walk(item, (*prefix, str(key))))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            output.extend(_walk(item, (*prefix, str(index))))
    return output


def _path_values(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        output: list[str] = []
        for item in value:
            output.extend(_path_values(item))
        return output
    if isinstance(value, dict):
        output = []
        for item in value.values():
            output.extend(_path_values(item))
        return output
    return []


def _is_local_artifact_path(value: str) -> bool:
    prefixes = ("data/", "docs/", "experiments/", "scripts/", "src/", "tests/")
    return value.startswith(prefixes)


def _normalized_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).lower()


def _display_path(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT), help="Repository root.")
    parser.add_argument(
        "--include-csv",
        action="store_true",
        help="Also validate recognized result CSV schemas under experiments/runs.",
    )
    parser.add_argument(
        "--csv-glob",
        action="append",
        help="CSV glob relative to --root. May be repeated. Defaults to experiments/runs/*.csv.",
    )
    parser.add_argument("--json", action="store_true", help="Emit machine-readable validation output.")
    args = parser.parse_args()

    root = Path(args.root)
    issues = validate_workspace(root, include_csv=args.include_csv, csv_globs=args.csv_glob)
    errors = [issue for issue in issues if issue.severity == "error"]
    checked_result_csvs = _recognized_result_csv_count(root, args.csv_glob) if args.include_csv else 0
    checked_markdown_files = _checked_markdown_claim_file_count(root)
    checked_artifact_index_paths = _checked_artifact_index_path_count(root)
    checked_evidence_anchor_rows = _checked_evidence_anchor_row_count(root)
    checked_protocol_contracts = _checked_protocol_contract_count(root)
    checked_readiness_manifests = _checked_readiness_manifest_count(root)
    checked_baseline_manifests = _checked_baseline_manifest_count(root)
    checked_readiness_handoff_docs = _checked_readiness_handoff_doc_count(root)
    checked_research_cycle_records = _checked_research_cycle_record_count(root)
    checked_research_cycle_queues = _checked_research_cycle_queue_count(root)
    if args.json:
        print(
            json.dumps(
                {
                    "status": "ok" if not errors else "failed",
                    "errors": [issue.__dict__ for issue in errors],
                    "error_count": len(errors),
                    "checked_artifact_index_paths": checked_artifact_index_paths,
                    "checked_evidence_anchor_rows": checked_evidence_anchor_rows,
                    "checked_protocol_contracts": checked_protocol_contracts,
                    "checked_protocols": len(list((root / "experiments" / "protocols").glob("*.json"))),
                    "checked_baseline_manifests": checked_baseline_manifests,
                    "checked_readiness_handoff_docs": checked_readiness_handoff_docs,
                    "checked_readiness_manifests": checked_readiness_manifests,
                    "checked_research_cycle_queues": checked_research_cycle_queues,
                    "checked_research_cycle_records": checked_research_cycle_records,
                    "checked_markdown_files": checked_markdown_files,
                    "checked_result_csvs": checked_result_csvs,
                },
                indent=2,
                sort_keys=True,
            )
        )
    else:
        if errors:
            for issue in errors:
                print(f"{issue.severity}: {issue.path}: {issue.message}")
        print(f"checked protocols: {len(list((root / 'experiments' / 'protocols').glob('*.json')))}")
        print(f"checked protocol contracts: {checked_protocol_contracts}")
        print(f"checked baseline manifests: {checked_baseline_manifests}")
        print(f"checked readiness manifests: {checked_readiness_manifests}")
        print(f"checked readiness handoff docs: {checked_readiness_handoff_docs}")
        print(f"checked research-cycle queues: {checked_research_cycle_queues}")
        print(f"checked research-cycle records: {checked_research_cycle_records}")
        print(f"checked evidence-anchor rows: {checked_evidence_anchor_rows}")
        print(f"checked markdown files: {checked_markdown_files}")
        print(f"checked artifact-index paths: {checked_artifact_index_paths}")
        if args.include_csv:
            print(f"checked result CSVs: {checked_result_csvs}")
        print(f"errors: {len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
