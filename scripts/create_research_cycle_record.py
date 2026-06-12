#!/usr/bin/env python3
"""Create a fillable CaRS research-cycle record from the template contract."""

from __future__ import annotations

import argparse
from datetime import date as current_date
import json
from pathlib import Path
import re
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = "experiments/protocols/research_cycle_record_template_v1.json"
DEFAULT_BASELINE_MANIFEST_PATH = "experiments/baselines/baseline_manifest.json"
METRICS_CONTRACT_REPORT_PATH = "docs/reproducibility/experiment-metrics-contract.md"
METRICS_CONTRACT_PROTOCOL_PATH = "experiments/protocols/experiment_metrics_contract_v1.json"
QUEUE_PATH = "experiments/protocols/research_cycle_queue_v1.json"
DEFAULT_BENCHMARK_FRAMING_STATUS = "original_benchmark_inspired_by_sbpo2025"
DEFAULT_BENCHMARK_FRAMING_REPORT = "docs/reproducibility/original-benchmark-framing.md"
HYPOTHESIS_REGISTRY_PATH = "experiments/protocols/research_hypothesis_registry_v1.json"

AXIS_GATES = {
    "metaheuristics": "docs/reproducibility/metaheuristic-experiment-gate.md",
    "local_search": "docs/reproducibility/local-search-move-ablation-gate.md",
    "problem_variations": "docs/reproducibility/problem-variation-formalization-gate.md",
    "experiment_infrastructure": "docs/reproducibility/research-platform-readiness-audit.md",
}

SECTION_TITLES = {
    "cycle_header": "Cycle Header",
    "scientific_boundary": "Scientific Boundary",
    "hypothesis_and_failure_mode": "Hypothesis and Failure Mode",
    "baselines_and_controls": "Baselines and Controls",
    "validation_set": "Validation Set",
    "metrics_contract": "Metrics Contract",
    "implementation_plan": "Implementation Plan",
    "required_tests": "Required Tests",
    "result_artifacts": "Result Artifacts",
    "interpretation_boundary": "Interpretation Boundary",
    "closeout_checklist": "Closeout Checklist",
}

FIELD_LABELS = {
    "artifact_index_update": "Artifact-index update",
    "baseline_manifest": "Baseline manifest consulted",
    "benchmark_framing_report": "Benchmark framing report",
    "benchmark_framing_status": "Benchmark framing status",
    "broader_followup_threshold": "Minimum result needed to justify a broader follow-up",
    "budget_and_stopping": "Budget and stopping criterion",
    "candidate_id": "Hypothesis registry candidate id",
    "commands_recorded": "Commands recorded exactly",
    "control_relevance": "Reason each control is relevant",
    "cycle_label": "Cycle label",
    "cycle_owned_files": "Files expected to belong to this cycle",
    "date": "Date",
    "dirty_worktree_scope_listed": "Dirty worktree scope listed",
    "euclidean_policy": "How Euclidean evidence is handled",
    "euclidean_use_policy": "Euclidean rows used",
    "evidence_labels_checked": "Evidence labels checked",
    "exact_gap_policy": "How exact gaps are computed or why they are absent",
    "exact_gap_metric_policy": "Exact-gap metric policy",
    "exact_reference_artifact": "Exact reference artifact",
    "exact_reference_policy": "Exact reference policy",
    "expected_mechanism": "Expected mechanism",
    "expected_outputs": "Expected output files",
    "failure_mode": "Failure mode",
    "falsification_signal": "Diagnostic signal that would falsify or weaken the hypothesis",
    "focused_smoke_command": "Focused smoke command",
    "focused_tests_run": "Focused tests run",
    "forbidden_claims": "What this cycle cannot claim",
    "full_python_command": "Full Python command",
    "full_python_suite_run": "Full Python suite run",
    "gate_followed": "Gate followed",
    "global_control_registry": "Global control registry",
    "hygiene_validator_command": "Hygiene validator command",
    "hygiene_validator_run": "Hygiene validator run",
    "hypothesis": "Hypothesis",
    "instance_class": "Instance class",
    "instance_paths": "Instance paths",
    "max_city_count": "Maximum city count",
    "metrics_contract_protocol": "Metrics contract protocol",
    "metrics_contract_report": "Metrics contract report",
    "omitted_control_justification": "If a current control is omitted, justify why",
    "operators": "New or changed operators",
    "out_of_scope_dirty_entries": "Existing dirty worktree entries explicitly out of scope",
    "outputs_saved": "Raw and processed outputs saved",
    "pairwise_comparison_when_controlled": "Pairwise comparison included when a control is used",
    "pairwise_csv_when_controlled": "Pairwise CSV when controlled",
    "parser_evaluator_exact_changes": "Parser/evaluator/exact changes",
    "planned_evidence_label": "Evidence label planned for raw rows",
    "primary_validation_track": "Primary validation track",
    "raw_csv": "Raw CSV",
    "readiness_preflight_command": "Research-cycle readiness preflight command",
    "regression_tests": "Regression tests",
    "remaining_hypotheses": "Which claims remain hypotheses",
    "repair_or_infeasibility_handling": "Repair or infeasibility handling",
    "required_metric_families": "Required metric families",
    "report_path": "Report path",
    "representation": "Representation",
    "research_axis": "Research axis",
    "roadmap_and_artifact_index_updated": "Roadmap and artifact index updated",
    "roadmap_update": "Roadmap update",
    "rust_command_or_not_required": "Rust command if Rust/parser/exact semantics are touched",
    "rust_or_exact_semantics_touched": "Rust exact/parser semantics touched",
    "rust_tests_run_or_not_required": "Rust tests run or explicitly not required",
    "sbpo_semantics_touched": "Base SBPO-inspired semantics touched",
    "scenario_or_config_path": "Scenario/config path, if any",
    "scoped_comparator_use_policy": "Scoped comparator use policy",
    "scoped_variant_comparators": "Scoped variant comparators available",
    "seed_policy": "Randomness and seed policy",
    "seeds_budget_scenarios_outputs_recorded": "Seeds, budget, scenarios, and output paths recorded",
    "selected_controls": "Current controls selected",
    "skip_exact_policy": "Skip-exact policy, if any",
    "statistical_comparison_policy": "Statistical comparison policy",
    "summary_csv": "Summary CSV",
    "time_to_best_policy": "Time-to-best policy",
    "unit_tests": "Unit tests",
    "variation_semantics_touched": "New variation semantics touched",
}


def load_protocol(root: Path = ROOT) -> dict[str, Any]:
    with (root / PROTOCOL_PATH).open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{PROTOCOL_PATH} must contain a JSON object")
    return data


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "research-cycle"


def default_output_path(root: Path, cycle_label: str) -> Path:
    return root / "docs" / "reproducibility" / f"research-cycle-{slugify(cycle_label)}.md"


def build_cycle_record(
    protocol: dict[str, Any],
    *,
    cycle_label: str,
    date: str,
    research_axis: str,
    candidate_id: str | None = None,
    gate_followed: str | None = None,
    owner_session: str = "TBD",
    root: Path = ROOT,
) -> str:
    if research_axis not in AXIS_GATES:
        allowed = ", ".join(sorted(AXIS_GATES))
        raise ValueError(f"unknown research axis {research_axis!r}; expected one of: {allowed}")
    required_fields = protocol.get("required_fields")
    if not isinstance(required_fields, dict):
        raise ValueError("protocol required_fields must be an object")
    required_sections = protocol.get("required_sections")
    if not isinstance(required_sections, list) or not all(isinstance(section, str) for section in required_sections):
        raise ValueError("protocol required_sections must be a list of strings")

    gate = gate_followed or AXIS_GATES[research_axis]
    values = _default_values(protocol, cycle_label, date, research_axis, gate, owner_session, root)
    values.update(_candidate_defaults(root, candidate_id, cycle_label, research_axis, gate))

    lines = [
        f"# Research Cycle Record: {cycle_label}",
        "",
        f"Date: {date}",
        "",
        "Evidence class: `diagnostic_evidence` until result rows justify a more specific label.",
        "",
        "Machine-readable template contract:",
        "",
        "```text",
        PROTOCOL_PATH,
        "```",
        "",
    ]
    for section in required_sections:
        title = SECTION_TITLES.get(section, _title_from_slug(section))
        lines.extend([f"## {title}", ""])
        if section == "cycle_header":
            lines.append(f"- Owner/session: {owner_session}")
        field_names = _string_values(required_fields.get(section, []))
        for field_name in field_names:
            label = FIELD_LABELS.get(field_name, _title_from_slug(field_name))
            value = values.get(field_name, "TBD")
            if isinstance(value, list):
                lines.append(f"- `{field_name}` {label}:")
                for item in value:
                    lines.append(f"  - {item}")
            else:
                lines.append(f"- `{field_name}` {label}: {value}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _default_values(
    protocol: dict[str, Any],
    cycle_label: str,
    date: str,
    research_axis: str,
    gate_followed: str,
    owner_session: str,
    root: Path,
) -> dict[str, str | list[str]]:
    forbidden_claims = _string_values(protocol.get("forbidden_claims", []))
    benchmark_framing = protocol.get("benchmark_framing", {})
    if not isinstance(benchmark_framing, dict):
        benchmark_framing = {}
    framing_status = _string_value(benchmark_framing.get("status")) or DEFAULT_BENCHMARK_FRAMING_STATUS
    framing_report = _string_value(benchmark_framing.get("report")) or DEFAULT_BENCHMARK_FRAMING_REPORT
    values: dict[str, str | list[str]] = {
        "allowed_claims_if_successful": "TBD; must match evidence labels and executed commands",
        "artifact_index_update": "TBD",
        "baseline_manifest": str(protocol.get("baseline_manifest", DEFAULT_BASELINE_MANIFEST_PATH)),
        "benchmark_framing_report": (
            f"`{framing_report}`; active cycle evidence is local/original benchmark evidence, "
            "not original GLPK or Euclidean-environment equivalence"
        ),
        "benchmark_framing_status": framing_status,
        "budget_and_stopping": "TBD; record solution_cost_calls when comparing heuristics",
        "candidate_id": (
            "TBD; inspect `python scripts/inspect_research_hypotheses.py --list` and choose one candidate_id "
            "before execution"
        ),
        "commands_recorded": "no",
        "cycle_label": cycle_label,
        "cycle_owned_files": "TBD",
        "date": date,
        "dirty_worktree_scope_listed": "no",
        "euclidean_policy": "diagnostic only unless primary EUC_2D/VECTOR evidence is obtained",
        "euclidean_use_policy": "no / diagnostic-only / evidence-acquisition only",
        "evidence_labels_checked": "no",
        "exact_gap_policy": "TBD; do not report exact gaps from heuristic-only evidence",
        "exact_reference_artifact": "TBD",
        "exact_reference_policy": "keep exact references enabled where feasible",
        "focused_smoke_command": "TBD",
        "focused_tests_run": "no",
        "forbidden_claims": forbidden_claims,
        "full_python_command": "PYTHONPATH=src python -m unittest discover -s tests",
        "full_python_suite_run": "no",
        "gate_followed": gate_followed,
        "global_control_registry": "TBD; inspect `control_registry.heuristic_controls`",
        "hygiene_validator_command": "python scripts/validate_reproducibility_hygiene.py --include-csv --json",
        "hygiene_validator_run": "no",
        "instance_class": "noneuclidean",
        "instance_paths": "TBD; use non-Euclidean explicit-matrix instances first",
        "metrics_contract_protocol": f"`{METRICS_CONTRACT_PROTOCOL_PATH}`",
        "metrics_contract_report": f"`{METRICS_CONTRACT_REPORT_PATH}`",
        "out_of_scope_dirty_entries": "TBD",
        "outputs_saved": "no",
        "pairwise_comparison_when_controlled": "no",
        "planned_evidence_label": "diagnostic_evidence",
        "primary_validation_track": "non-Euclidean explicit-matrix instances",
        "raw_csv": "TBD",
        "readiness_preflight_command": (
            "python scripts/check_research_cycle_readiness.py "
            f"docs/reproducibility/research-cycle-{slugify(cycle_label)}.md"
        ),
        "remaining_hypotheses": "TBD",
        "required_metric_families": (
            "raw runs; by-instance; summary; pairwise when controlled; "
            "instance-class behavior; report"
        ),
        "report_path": f"docs/reproducibility/research-cycle-{slugify(cycle_label)}-report.md",
        "research_axis": research_axis,
        "roadmap_and_artifact_index_updated": "no",
        "roadmap_update": "TBD",
        "rust_command_or_not_required": "not required unless Rust/parser/exact semantics are touched",
        "rust_or_exact_semantics_touched": "no",
        "rust_tests_run_or_not_required": "not required",
        "sbpo_semantics_touched": "no",
        "scenario_or_config_path": "TBD",
        "scoped_comparator_use_policy": "Use only when the cycle variation and scope match",
        "scoped_variant_comparators": "TBD; inspect `control_registry.scoped_variant_comparators`",
        "seed_policy": "TBD",
        "skip_exact_policy": "TBD; if skip_exact is true, leave exact gap fields blank",
        "statistical_comparison_policy": (
            "include paired direction counts for controlled comparisons; add sign test, confidence interval, "
            "or explicit smoke-scale limitation when paired sample size allows"
        ),
        "summary_csv": "TBD",
        "time_to_best_policy": (
            "record time_to_best_s or evaluations_to_best for new stochastic runners when exposed; "
            "otherwise record an unavailable reason and do not treat missing values as zero"
        ),
        "exact_gap_metric_policy": (
            "compute gap_to_exact_percent only against enabled exact references for the same semantics; "
            "leave exact-gap fields blank for heuristic-only or skip_exact outputs"
        ),
        "variation_semantics_touched": "no",
        "owner_session": owner_session,
    }
    values.update(_baseline_manifest_defaults(protocol, root, research_axis))
    values.update(_queue_cycle_defaults(root, cycle_label, research_axis))
    return values


def _candidate_defaults(
    root: Path,
    candidate_id: str | None,
    cycle_label: str,
    research_axis: str,
    gate_followed: str,
) -> dict[str, str | list[str]]:
    if research_axis == "experiment_infrastructure" and not candidate_id:
        return {"candidate_id": "not_applicable_infrastructure_cycle"}

    registry = _load_hypothesis_registry(root)
    if candidate_id:
        if registry is None:
            raise ValueError(f"candidate_id requires readable {HYPOTHESIS_REGISTRY_PATH}")
        row = _candidate_by_id(registry, candidate_id)
        if row is None:
            available = ", ".join(_candidate_ids(registry))
            raise ValueError(f"unknown candidate_id {candidate_id!r}; available: {available}")
        _validate_candidate_binding(row, candidate_id, cycle_label, research_axis, gate_followed)
        return _candidate_row_defaults(row)

    if registry is None:
        return {}
    candidates = _matching_candidate_rows(registry, cycle_label, research_axis)
    if not candidates:
        return {}
    ids = _backtick_join([str(row.get("candidate_id", "")) for row in candidates if row.get("candidate_id")])
    if len(candidates) == 1:
        command = str(candidates[0].get("next_command", "")).strip()
        command_hint = f"; inspect `{command}`" if command else ""
        return {"candidate_id": f"TBD; choose candidate_id {ids}{command_hint}"}
    queue_label = _queue_label_from_cycle(cycle_label)
    command = (
        f"python scripts/inspect_research_hypotheses.py --queued-cycle {queue_label}"
        if any(str(row.get("queued_cycle", "")).strip() for row in candidates)
        else f"python scripts/inspect_research_hypotheses.py --axis {research_axis}"
    )
    return {"candidate_id": f"TBD; choose one candidate_id from {ids}; inspect `{command}`"}


def _candidate_row_defaults(row: dict[str, Any]) -> dict[str, str | list[str]]:
    candidate_id = str(row.get("candidate_id", "")).strip()
    local_hypothesis = _string_value(row.get("local_hypothesis"))
    representation = _string_value(row.get("representation_or_move"))
    minimum_evidence = _string_values(row.get("minimum_local_evidence", []))
    forbidden_claims = _string_values(row.get("forbidden_claims", []))
    required_controls = _string_values(row.get("required_controls", []))
    defaults: dict[str, str | list[str]] = {
        "candidate_id": candidate_id,
        "hypothesis": local_hypothesis or "TBD",
        "expected_mechanism": (
            f"Candidate mechanism from `{HYPOTHESIS_REGISTRY_PATH}`: {representation}"
            if representation else "TBD"
        ),
        "failure_mode": _string_value(row.get("failure_mode")) or "TBD",
        "falsification_signal": (
            "TBD; define concrete paired, exact-gap, feasibility, or budget signal before execution"
        ),
        "broader_followup_threshold": (
            "Broader follow-up requires: " + "; ".join(minimum_evidence)
            if minimum_evidence else "TBD"
        ),
        "representation": representation or "TBD",
        "control_relevance": (
            f"Candidate `{candidate_id}` requires controls: {_backtick_join(required_controls)}"
            if required_controls else "TBD"
        ),
    }
    if required_controls:
        defaults["selected_controls"] = (
            f"{_backtick_join(required_controls)} from candidate `{candidate_id}` in `{HYPOTHESIS_REGISTRY_PATH}`"
        )
    if forbidden_claims:
        defaults["forbidden_claims"] = [
            "Do not claim the broad project objective is complete from one cycle record.",
            "Do not claim the active workspace is a full reproduction of the original SBPO 2025 benchmark.",
            "Do not claim Euclidean reproduction is complete.",
            "Do not claim local Euclidean costs below paper values are improvements on the same paper instances.",
            "Do not claim local GNU GLPK 5.0 is the original GLPK environment.",
            "Do not report exact gaps from heuristic-only evidence.",
            "Do not promote a heuristic baseline from a smoke-only cycle.",
            "Do not label new variant results as SBPO 2025 reproduction.",
            "Do not claim the local memetic implementation is the unavailable original SBPO 2025 memetic implementation.",
            *forbidden_claims,
        ]
    return defaults


def _load_hypothesis_registry(root: Path) -> dict[str, Any] | None:
    path = root / HYPOTHESIS_REGISTRY_PATH
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _candidate_rows(registry: dict[str, Any]) -> list[dict[str, Any]]:
    rows = registry.get("hypotheses", [])
    if not isinstance(rows, list):
        return []
    return [row for row in rows if isinstance(row, dict)]


def _candidate_ids(registry: dict[str, Any]) -> list[str]:
    return sorted(str(row.get("candidate_id", "")) for row in _candidate_rows(registry) if row.get("candidate_id"))


def _candidate_by_id(registry: dict[str, Any], candidate_id: str) -> dict[str, Any] | None:
    for row in _candidate_rows(registry):
        if str(row.get("candidate_id", "")).strip() == candidate_id:
            return row
    return None


def _matching_candidate_rows(
    registry: dict[str, Any],
    cycle_label: str,
    research_axis: str,
) -> list[dict[str, Any]]:
    normalized_cycle = slugify(cycle_label)
    queued_matches = [
        row for row in _candidate_rows(registry)
        if slugify(str(row.get("queued_cycle", ""))) == normalized_cycle
    ]
    if queued_matches:
        return queued_matches
    return [row for row in _candidate_rows(registry) if str(row.get("axis", "")) == research_axis]


def _validate_candidate_binding(
    row: dict[str, Any],
    candidate_id: str,
    cycle_label: str,
    research_axis: str,
    gate_followed: str,
) -> None:
    axis = str(row.get("axis", "")).strip()
    if axis and axis != research_axis:
        raise ValueError(f"candidate_id {candidate_id!r} belongs to axis {axis!r}, not {research_axis!r}")
    queued_cycle = str(row.get("queued_cycle", "")).strip()
    if queued_cycle and slugify(queued_cycle) != slugify(cycle_label):
        raise ValueError(
            f"candidate_id {candidate_id!r} is queued for {queued_cycle!r}, not cycle {cycle_label!r}"
        )
    required_gate = str(row.get("required_gate", "")).strip()
    if required_gate and required_gate != gate_followed:
        raise ValueError(
            f"candidate_id {candidate_id!r} requires gate {required_gate!r}, not {gate_followed!r}"
        )


def _queue_label_from_cycle(cycle_label: str) -> str:
    return slugify(cycle_label).replace("-", "_")


def _baseline_manifest_defaults(
    protocol: dict[str, Any],
    root: Path,
    research_axis: str,
) -> dict[str, str]:
    baseline_manifest = str(protocol.get("baseline_manifest", DEFAULT_BASELINE_MANIFEST_PATH))
    manifest_path = root / baseline_manifest
    try:
        with manifest_path.open(encoding="utf-8") as handle:
            manifest = json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"baseline_manifest": baseline_manifest}
    if not isinstance(manifest, dict):
        return {"baseline_manifest": baseline_manifest}
    registry = manifest.get("control_registry")
    if not isinstance(registry, dict):
        return {"baseline_manifest": baseline_manifest}

    required_controls = _string_values(registry.get("required_for_new_metaheuristic_cycle", []))
    heuristic_controls = [item for item in registry.get("heuristic_controls", []) if isinstance(item, dict)]
    scoped_comparators = [
        item for item in registry.get("scoped_variant_comparators", []) if isinstance(item, dict)
    ]
    exact_reference = _string_value(registry.get("exact_reference_artifact")) or "TBD"

    return {
        "baseline_manifest": baseline_manifest,
        "exact_reference_artifact": f"`{exact_reference}` from `control_registry.exact_reference_artifact`",
        "global_control_registry": _global_control_registry_text(heuristic_controls, required_controls),
        "scoped_variant_comparators": _scoped_variant_comparator_text(scoped_comparators),
        "scoped_comparator_use_policy": _scoped_comparator_policy_text(registry, scoped_comparators),
        "selected_controls": _selected_controls_text(research_axis, required_controls),
    }


def _queue_cycle_defaults(
    root: Path,
    cycle_label: str,
    research_axis: str,
) -> dict[str, str]:
    cycle = _queued_cycle(root, cycle_label, research_axis)
    if cycle is None:
        return {}

    label = _string_value(cycle.get("cycle_label")) or cycle_label
    values: dict[str, str] = {}
    for field, key in (
        ("gate_followed", "required_gate"),
        ("planned_evidence_label", "planned_evidence_label"),
        ("primary_validation_track", "primary_validation_track"),
    ):
        value = _string_value(cycle.get(key))
        if value:
            values[field] = value

    required_controls = _string_values(cycle.get("required_controls", []))
    if required_controls:
        values["selected_controls"] = (
            f"{_backtick_join(required_controls)} from queued cycle `{label}` in `{QUEUE_PATH}`"
        )

    values.update(_orientation_contract_defaults(cycle, label))

    template = cycle.get("execution_template")
    if not isinstance(template, dict):
        return values

    smoke_instances = _string_values(template.get("smoke_instances", []))
    outputs = template.get("outputs", {})
    output_paths = {str(key): str(value) for key, value in outputs.items()} if isinstance(outputs, dict) else {}
    budgets = [str(item) for item in template.get("budgets", []) if isinstance(item, int)]
    runs = template.get("runs")
    seed_base = template.get("seed_base")
    exact_source = _string_value(template.get("exact_source"))
    evidence_label = _string_value(template.get("evidence_label"))
    budget_note = _string_value(template.get("budget_note"))
    template_controls = _string_values(template.get("control_labels", []))

    if template_controls:
        values["selected_controls"] = (
            f"{_backtick_join(template_controls)} from queued cycle `{label}` execution_template in `{QUEUE_PATH}`"
        )

    if smoke_instances:
        values["instance_paths"] = _comma_join_backticked(smoke_instances)
        max_city_count = _max_city_count_from_paths(smoke_instances)
        if max_city_count is not None:
            values["max_city_count"] = str(max_city_count)
    if exact_source:
        exact_label = Path(exact_source).stem
        values["exact_reference_artifact"] = (
            f"`{exact_label}` from `control_registry.exact_reference_artifact`; "
            f"queue execution_template exact_source `{exact_source}`"
        )
        values["exact_reference_policy"] = (
            f"keep exact references enabled; queue execution_template exact_source is `{exact_source}`"
        )
        values["exact_gap_policy"] = (
            f"compute exact gaps only against enabled non-Euclidean references from `{exact_source}`; "
            "do not report exact gaps from heuristic-only evidence"
        )
    if evidence_label:
        values["planned_evidence_label"] = evidence_label
    if seed_base:
        values["seed_policy"] = f"fixed seed base `{seed_base}` from `{QUEUE_PATH}` execution_template"
    budget_parts = []
    if budgets:
        budget_parts.append("hard `solution_cost_calls` budget(s): " + ", ".join(budgets))
    if isinstance(runs, int):
        budget_parts.append(f"runs per instance: {runs}")
    if budget_note:
        budget_parts.append(f"budget_note: `{budget_note}`")
    if budget_parts:
        values["budget_and_stopping"] = "; ".join(budget_parts)
        values["seeds_budget_scenarios_outputs_recorded"] = (
            "planned seeds, budget, smoke instances, and output paths are inherited from the queue "
            "execution_template; execution commands still must be recorded"
        )
    if output_paths:
        values["expected_outputs"] = _queue_expected_outputs_text(output_paths)
        if output_paths.get("raw"):
            values["raw_csv"] = f"planned `{output_paths['raw']}`"
        if output_paths.get("summary"):
            values["summary_csv"] = f"planned `{output_paths['summary']}`"
        pairwise_paths = [
            output_paths[key]
            for key in ("pairwise_runs", "pairwise_by_instance", "pairwise_summary")
            if output_paths.get(key)
        ]
        if pairwise_paths:
            values["pairwise_csv_when_controlled"] = "planned " + _comma_join_backticked(pairwise_paths)

    values["scenario_or_config_path"] = (
        f"`{QUEUE_PATH}` queued cycle `{label}` execution_template"
    )
    values["focused_smoke_command"] = (
        "generate the exact smoke and pairwise commands with "
        f"`python scripts/inspect_research_cycle_queue.py --cycle-label {label} "
        "--candidate-algorithm <ils|grasp_vnd|memetic> --candidate-config <candidate-config>`"
    )
    return values


def _orientation_contract_defaults(cycle: dict[str, Any], label: str) -> dict[str, str]:
    contract = cycle.get("orientation_contract")
    if not isinstance(contract, dict):
        return {}

    values: dict[str, str] = {}
    required_controls = _string_values(cycle.get("required_controls", []))
    control_policy = _string_value(contract.get("control_policy"))
    if required_controls:
        values["selected_controls"] = (
            f"{_backtick_join(required_controls)} from queued cycle `{label}` orientation_contract in "
            f"`{QUEUE_PATH}`"
        )
        if control_policy:
            values["control_relevance"] = control_policy

    smoke_instances = _string_values(contract.get("smoke_instances", []))
    if smoke_instances:
        values["instance_paths"] = _comma_join_backticked(smoke_instances)
        max_city_count = contract.get("max_city_count")
        if isinstance(max_city_count, int):
            values["max_city_count"] = str(max_city_count)
        else:
            derived_max_city_count = _max_city_count_from_paths(smoke_instances)
            if derived_max_city_count is not None:
                values["max_city_count"] = str(derived_max_city_count)

    seed_policy = _string_value(contract.get("seed_policy"))
    if seed_policy:
        values["seed_policy"] = seed_policy
    budget_policy = _string_value(contract.get("budget_policy"))
    if budget_policy:
        values["budget_and_stopping"] = budget_policy
    exact_reference_policy = _string_value(contract.get("exact_reference_policy"))
    if exact_reference_policy:
        values["exact_reference_policy"] = exact_reference_policy
        values["exact_gap_policy"] = (
            exact_reference_policy + "; do not report exact gaps from heuristic-only evidence"
        )

    outputs = contract.get("expected_outputs", {})
    output_paths = {str(key): str(value) for key, value in outputs.items()} if isinstance(outputs, dict) else {}
    if output_paths:
        values["expected_outputs"] = _queue_expected_outputs_text(output_paths)
        if output_paths.get("raw"):
            values["raw_csv"] = f"planned `{output_paths['raw']}`"
        if output_paths.get("summary"):
            values["summary_csv"] = f"planned `{output_paths['summary']}`"
        pairwise_paths = [
            output_paths[key]
            for key in ("pairwise_runs", "pairwise_by_instance", "pairwise_summary")
            if output_paths.get(key)
        ]
        if pairwise_paths:
            values["pairwise_csv_when_controlled"] = "planned " + _comma_join_backticked(pairwise_paths)

    first_artifact = _string_value(contract.get("first_artifact"))
    focused_hint = _string_value(contract.get("focused_command_hint"))
    if first_artifact:
        values["scenario_or_config_path"] = (
            f"`{QUEUE_PATH}` queued cycle `{label}` orientation_contract; first artifact: {first_artifact}"
        )
    else:
        values["scenario_or_config_path"] = f"`{QUEUE_PATH}` queued cycle `{label}` orientation_contract"
    if focused_hint:
        values["focused_smoke_command"] = focused_hint
    evidence_policy = contract.get("evidence_label_policy", {})
    if isinstance(evidence_policy, dict) and evidence_policy:
        policy_text = "; ".join(f"{key}=`{value}`" for key, value in evidence_policy.items())
        values["allowed_claims_if_successful"] = (
            "only claims supported by the orientation_contract evidence_label_policy: " + policy_text
        )
        values["remaining_hypotheses"] = (
            "transfer beyond the explicitly labeled variation scaffold, exact-anchor, or heuristic-adaptation "
            "rows remains a hypothesis; evidence_label_policy: " + policy_text
        )
    values["seeds_budget_scenarios_outputs_recorded"] = (
        "planned seeds, budget policy, smoke instances, and output paths are inherited from the queue "
        "orientation_contract; execution commands still must be recorded"
    )
    return values


def _queued_cycle(
    root: Path,
    cycle_label: str,
    research_axis: str,
) -> dict[str, Any] | None:
    queue_path = root / QUEUE_PATH
    try:
        with queue_path.open(encoding="utf-8") as handle:
            queue = json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError):
        return None
    if not isinstance(queue, dict):
        return None
    cycles = queue.get("queued_cycles")
    if not isinstance(cycles, list):
        return None
    wanted_label = slugify(cycle_label)
    for cycle in cycles:
        if not isinstance(cycle, dict):
            continue
        if slugify(str(cycle.get("cycle_label", ""))) != wanted_label:
            continue
        if str(cycle.get("axis", "")) != research_axis:
            return None
        return cycle
    return None


def _max_city_count_from_paths(paths: list[str]) -> int | None:
    counts: list[int] = []
    for path in paths:
        match = re.search(r"(\d+)[a-z]*\.car$", path, flags=re.IGNORECASE)
        if match:
            counts.append(int(match.group(1)))
    return max(counts) if counts else None


def _queue_expected_outputs_text(output_paths: dict[str, str]) -> str:
    labels = [
        ("raw", "raw"),
        ("by_instance", "by-instance"),
        ("summary", "summary"),
        ("pairwise_runs", "pairwise runs"),
        ("pairwise_by_instance", "pairwise by-instance"),
        ("pairwise_summary", "pairwise summary"),
    ]
    parts = [f"{label}: `{output_paths[key]}`" for key, label in labels if output_paths.get(key)]
    return "; ".join(parts) if parts else "TBD"


def _global_control_registry_text(
    heuristic_controls: list[dict[str, Any]],
    required_controls: list[str],
) -> str:
    items: list[str] = []
    for control in heuristic_controls:
        label = _string_value(control.get("label")) or _string_value(control.get("config_label"))
        if not label:
            continue
        role = _string_value(control.get("role")) or "role unspecified"
        status = _string_value(control.get("status")) or "status unspecified"
        required_marker = "required current control" if label in required_controls else "available control"
        items.append(f"`{label}` ({role}; {status}; {required_marker})")
    if not items:
        return "TBD; inspect `control_registry.heuristic_controls`"
    return "`control_registry.heuristic_controls`: " + "; ".join(items)


def _scoped_variant_comparator_text(scoped_comparators: list[dict[str, Any]]) -> str:
    items: list[str] = []
    for comparator in scoped_comparators:
        label = _string_value(comparator.get("label")) or _string_value(comparator.get("config_label"))
        if not label:
            continue
        variation = _string_value(comparator.get("variation")) or "variation unspecified"
        status = _string_value(comparator.get("status")) or "status unspecified"
        limits = _string_values(comparator.get("limits", []))
        global_limit = next((limit for limit in limits if "global CaRS baseline" in limit), "not a global CaRS baseline")
        items.append(f"`{label}` ({variation}; {status}; {global_limit})")
    if not items:
        return "none listed in `control_registry.scoped_variant_comparators`"
    return "`control_registry.scoped_variant_comparators`: " + "; ".join(items)


def _scoped_comparator_policy_text(
    registry: dict[str, Any],
    scoped_comparators: list[dict[str, Any]],
) -> str:
    policies = [
        policy
        for policy in _string_values(registry.get("selection_policy", []))
        if "scoped" in policy.lower() or "global" in policy.lower()
    ]
    limits: list[str] = []
    for comparator in scoped_comparators:
        limits.extend(limit for limit in _string_values(comparator.get("limits", [])) if "global CaRS baseline" in limit)
    parts = policies + limits
    if not any("global CaRS baseline" in part for part in parts):
        parts.append("not a global CaRS baseline")
    parts.append("Use only when the cycle variation and scope match; never treat as a global CaRS baseline.")
    return " ".join(parts)


def _selected_controls_text(research_axis: str, required_controls: list[str]) -> str:
    control_list = _backtick_join(required_controls)
    if research_axis == "metaheuristics":
        return f"`required_for_new_metaheuristic_cycle`: {control_list}"
    if research_axis == "local_search":
        return (
            "TBD; use isolated local-search controls first, then compare against relevant global controls "
            f"when integrated with a heuristic: {control_list}"
        )
    if research_axis == "problem_variations":
        return (
            "TBD; use exact/reference rows until the variation has anchors, then select only controls whose "
            f"semantics match the variation: {control_list}"
        )
    if research_axis == "experiment_infrastructure":
        return f"none; infrastructure cycle audits registry wiring without comparing heuristics: {control_list}"
    return "TBD"


def _title_from_slug(value: str) -> str:
    return value.replace("_", " ").replace("-", " ").title()


def _string_values(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        output: list[str] = []
        for item in value:
            output.extend(_string_values(item))
        return output
    return []


def _string_value(value: Any) -> str:
    return value if isinstance(value, str) else ""


def _backtick_join(values: list[str]) -> str:
    if not values:
        return "TBD"
    return ", ".join(f"`{value}`" for value in values)


def _comma_join_backticked(values: list[str]) -> str:
    return ", ".join(f"`{value}`" for value in values)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT), help="Repository root.")
    parser.add_argument("--cycle-label", required=True, help="Short label for the research cycle.")
    parser.add_argument(
        "--axis",
        required=True,
        choices=sorted(AXIS_GATES),
        help="Research axis for the cycle.",
    )
    parser.add_argument("--date", default=current_date.today().isoformat(), help="Record date in YYYY-MM-DD form.")
    parser.add_argument("--candidate-id", help="Bind the record to one hypothesis registry candidate_id.")
    parser.add_argument("--owner-session", default="TBD", help="Owner/session note for the record.")
    parser.add_argument("--gate-followed", help="Override the default gate for the selected axis.")
    parser.add_argument("--output", help="Output Markdown path. Defaults to docs/reproducibility/research-cycle-<label>.md.")
    parser.add_argument("--force", action="store_true", help="Overwrite an existing output file.")
    parser.add_argument("--dry-run", action="store_true", help="Print the generated record without writing a file.")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    protocol = load_protocol(root)
    try:
        record = build_cycle_record(
            protocol,
            cycle_label=args.cycle_label,
            date=args.date,
            research_axis=args.axis,
            candidate_id=args.candidate_id,
            gate_followed=args.gate_followed,
            owner_session=args.owner_session,
            root=root,
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.dry_run:
        print(record, end="")
        return 0

    output_path = Path(args.output) if args.output else default_output_path(root, args.cycle_label)
    if not output_path.is_absolute():
        output_path = root / output_path
    if output_path.exists() and not args.force:
        raise SystemExit(f"refusing to overwrite existing file without --force: {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(record, encoding="utf-8")
    print(output_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
