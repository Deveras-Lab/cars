#!/usr/bin/env python3
"""Check whether a CaRS research-cycle record is ready for execution."""

from __future__ import annotations

import argparse
import json
import shlex
from dataclasses import dataclass
from pathlib import Path
import re
import sys
from typing import Any

import validate_reproducibility_hygiene as hygiene


ROOT = Path(__file__).resolve().parents[1]
QUEUE_PATH = Path(hygiene.RESEARCH_CYCLE_QUEUE_PROTOCOL_PATH)
BASELINE_MANIFEST_PATH = Path(hygiene.BASELINE_MANIFEST_PATH)
HYPOTHESIS_REGISTRY_PATH = Path("experiments/protocols/research_hypothesis_registry_v1.json")

READY_REQUIRED_FIELDS = (
    "cycle_label",
    "date",
    "research_axis",
    "gate_followed",
    "cycle_owned_files",
    "out_of_scope_dirty_entries",
    "benchmark_framing_status",
    "benchmark_framing_report",
    "sbpo_semantics_touched",
    "variation_semantics_touched",
    "rust_or_exact_semantics_touched",
    "euclidean_use_policy",
    "primary_validation_track",
    "planned_evidence_label",
    "candidate_id",
    "hypothesis",
    "expected_mechanism",
    "failure_mode",
    "falsification_signal",
    "broader_followup_threshold",
    "baseline_manifest",
    "global_control_registry",
    "scoped_variant_comparators",
    "scoped_comparator_use_policy",
    "selected_controls",
    "control_relevance",
    "exact_reference_artifact",
    "omitted_control_justification",
    "instance_class",
    "instance_paths",
    "max_city_count",
    "exact_reference_policy",
    "scenario_or_config_path",
    "skip_exact_policy",
    "metrics_contract_report",
    "metrics_contract_protocol",
    "required_metric_families",
    "time_to_best_policy",
    "exact_gap_metric_policy",
    "statistical_comparison_policy",
    "representation",
    "operators",
    "parser_evaluator_exact_changes",
    "repair_or_infeasibility_handling",
    "seed_policy",
    "budget_and_stopping",
    "expected_outputs",
    "unit_tests",
    "regression_tests",
    "readiness_preflight_command",
    "focused_smoke_command",
    "full_python_command",
    "rust_command_or_not_required",
    "hygiene_validator_command",
    "raw_csv",
    "summary_csv",
    "pairwise_csv_when_controlled",
    "report_path",
    "roadmap_update",
    "artifact_index_update",
    "allowed_claims_if_successful",
    "exact_gap_policy",
    "euclidean_policy",
    "remaining_hypotheses",
    "commands_recorded",
    "seeds_budget_scenarios_outputs_recorded",
    "outputs_saved",
    "evidence_labels_checked",
    "pairwise_comparison_when_controlled",
    "focused_tests_run",
    "full_python_suite_run",
    "rust_tests_run_or_not_required",
    "hygiene_validator_run",
    "roadmap_and_artifact_index_updated",
    "dirty_worktree_scope_listed",
)

ANGLE_PLACEHOLDER_PATTERN = re.compile(r"<[^>]+>")
TBD_PREFIX_PATTERN = re.compile(r"^`?TBD`?(?:$|[\s;:,.])", re.IGNORECASE)

FIELD_FORBIDDEN_PHRASES = {
    "focused_smoke_command": (
        "define one move label",
        "generate the exact",
        "create docs/theory/<variation>.md",
    ),
    "seeds_budget_scenarios_outputs_recorded": (
        "execution commands still must be recorded",
        "future execution must record",
    ),
}

COMMAND_FIELDS = (
    "readiness_preflight_command",
    "focused_smoke_command",
    "full_python_command",
    "hygiene_validator_command",
)


@dataclass(frozen=True)
class ReadinessIssue:
    field: str
    message: str
    value: str = ""


def _has_placeholder(value: str) -> bool:
    if ANGLE_PLACEHOLDER_PATTERN.search(value):
        return True
    return bool(TBD_PREFIX_PATTERN.search(value.strip()))


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def _string_values(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        values: list[str] = []
        for item in value:
            values.extend(_string_values(item))
        return values
    return []


def _load_json(path: Path) -> Any | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _candidate_registry(root: Path) -> dict[str, Any] | None:
    data = _load_json(root / HYPOTHESIS_REGISTRY_PATH)
    return data if isinstance(data, dict) else None


def _candidate_rows(registry: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not isinstance(registry, dict):
        return []
    rows = registry.get("hypotheses", [])
    if not isinstance(rows, list):
        return []
    return [row for row in rows if isinstance(row, dict)]


def _candidate_by_id(root: Path, candidate_id: str) -> dict[str, Any] | None:
    for row in _candidate_rows(_candidate_registry(root)):
        if str(row.get("candidate_id", "")).strip() == candidate_id:
            return row
    return None


def _candidate_binding_issues(
    root: Path,
    field_values: dict[str, str],
) -> list[ReadinessIssue]:
    candidate_id = field_values.get("candidate_id", "").strip()
    axis = field_values.get("research_axis", "").strip()
    cycle_label = field_values.get("cycle_label", "").strip()
    if not candidate_id or _has_placeholder(candidate_id):
        return []
    if candidate_id == "not_applicable_infrastructure_cycle":
        if axis == "experiment_infrastructure":
            return []
        return [
            ReadinessIssue(
                "candidate_id",
                "not_applicable_infrastructure_cycle is valid only for research_axis='experiment_infrastructure'",
                candidate_id,
            )
        ]
    row = _candidate_by_id(root, candidate_id)
    if row is None:
        return [
            ReadinessIssue(
                "candidate_id",
                f"candidate_id must exist in {HYPOTHESIS_REGISTRY_PATH}",
                candidate_id,
            )
        ]
    issues: list[ReadinessIssue] = []
    candidate_axis = str(row.get("axis", "")).strip()
    if candidate_axis and candidate_axis != axis:
        issues.append(
            ReadinessIssue(
                "candidate_id",
                f"candidate_id belongs to axis {candidate_axis!r}, not {axis!r}",
                candidate_id,
            )
        )
    queued_cycle = str(row.get("queued_cycle", "")).strip()
    if queued_cycle and cycle_label and _slug(queued_cycle) != _slug(cycle_label):
        issues.append(
            ReadinessIssue(
                "candidate_id",
                f"candidate_id is queued for {queued_cycle!r}, not {cycle_label!r}",
                candidate_id,
            )
        )
    required_gate = str(row.get("required_gate", "")).strip()
    if required_gate and required_gate not in field_values.get("gate_followed", ""):
        issues.append(
            ReadinessIssue(
                "candidate_id",
                f"candidate_id requires gate {required_gate!r}",
                candidate_id,
            )
        )
    return issues


def _queued_cycles(root: Path) -> list[dict[str, Any]]:
    data = _load_json(root / QUEUE_PATH)
    if not isinstance(data, dict):
        return []
    cycles = data.get("queued_cycles")
    if not isinstance(cycles, list):
        return []
    return [cycle for cycle in cycles if isinstance(cycle, dict)]


def _resolve_queued_cycle(
    field_values: dict[str, str],
    root: Path,
) -> tuple[dict[str, Any] | None, list[ReadinessIssue]]:
    cycle_label = field_values.get("cycle_label", "").strip()
    axis = field_values.get("research_axis", "").strip()
    if not cycle_label:
        return None, []
    matches = [
        cycle
        for cycle in _queued_cycles(root)
        if _slug(str(cycle.get("cycle_label", ""))) == _slug(cycle_label)
    ]
    if not matches:
        return None, []
    if len(matches) > 1:
        return None, [
            ReadinessIssue(
                "cycle_label",
                "cycle_label resolves to multiple queued cycles after normalization",
                cycle_label,
            )
        ]

    cycle = matches[0]
    queued_axis = str(cycle.get("axis", "")).strip()
    if queued_axis and axis != queued_axis:
        return cycle, [
            ReadinessIssue(
                "research_axis",
                f"research_axis must match queued cycle axis {queued_axis!r}",
                axis,
            )
        ]
    return cycle, []


def _record_relative_path(record_path: Path, root: Path) -> str | None:
    try:
        return str(record_path.relative_to(root))
    except ValueError:
        return None


def _baseline_exact_reference(root: Path) -> tuple[str, str]:
    data = _load_json(root / BASELINE_MANIFEST_PATH)
    if not isinstance(data, dict):
        return "", ""
    registry = data.get("control_registry")
    label = ""
    if isinstance(registry, dict):
        label = str(registry.get("exact_reference_artifact", "")).strip()
    artifacts = data.get("artifacts")
    if isinstance(artifacts, list):
        for artifact in artifacts:
            if not isinstance(artifact, dict):
                continue
            if str(artifact.get("label", "")).strip() == label:
                return label, str(artifact.get("path", "")).strip()
    return label, ""


def _execution_or_orientation(cycle: dict[str, Any]) -> tuple[str, dict[str, Any] | None]:
    template = cycle.get("execution_template")
    if isinstance(template, dict):
        return "execution_template", template
    contract = cycle.get("orientation_contract")
    if isinstance(contract, dict):
        return "orientation_contract", contract
    return "", None


def _expected_outputs(container: dict[str, Any]) -> dict[str, str]:
    outputs = container.get("outputs") or container.get("expected_outputs")
    if not isinstance(outputs, dict):
        return {}
    return {str(key): str(value) for key, value in outputs.items() if isinstance(value, str) and value}


def _require_snippets(
    issues: list[ReadinessIssue],
    field_values: dict[str, str],
    field_names: tuple[str, ...],
    snippets: list[str],
    message: str,
) -> None:
    text = " ".join(field_values.get(field_name, "") for field_name in field_names)
    missing = [snippet for snippet in snippets if snippet and snippet not in text]
    if missing:
        issues.append(
            ReadinessIssue(
                " + ".join(field_names),
                message + ": " + ", ".join(missing),
                text,
            )
        )


def _extract_candidate_config(focused_command: str) -> str:
    try:
        parts = shlex.split(focused_command)
    except ValueError:
        parts = focused_command.split()
    for index, part in enumerate(parts):
        if part == "--candidate-config" and index + 1 < len(parts):
            return parts[index + 1].strip("`")
        if part.startswith("--candidate-config="):
            return part.partition("=")[2].strip("`")
    match = re.search(r"--candidate-config\s+`?([^`;\s]+)`?", focused_command)
    return match.group(1) if match else ""


def _config_label(config: str) -> str:
    return config.split(":", 1)[0].strip()


def _contract_snippets(value: Any) -> list[str]:
    text = str(value or "")
    snippets: list[str] = []
    for snippet in (
        "deterministic",
        "20260612",
        "solution_cost_calls",
        "equal",
        "exact anchors",
        "heuristic-only",
        "docs/theory/",
        "variation-specific exact",
        "tests.test_local_search",
        "no-new-move",
        "semantics match",
    ):
        if snippet.lower() in text.lower():
            snippets.append(snippet)
    return snippets or ([text] if text else [])


def _semantic_queue_issues(
    record_path: Path,
    root: Path,
    field_values: dict[str, str],
) -> list[ReadinessIssue]:
    cycle, issues = _resolve_queued_cycle(field_values, root)
    if cycle is None:
        return issues

    kind, container = _execution_or_orientation(cycle)
    if container is None:
        return issues

    queued_label = str(cycle.get("cycle_label", "")).strip()
    rel_record = _record_relative_path(record_path, root)
    starter_record = str(cycle.get("starter_record", "")).strip()
    if rel_record and starter_record and rel_record != starter_record:
        issues.append(
            ReadinessIssue(
                "cycle_label",
                "queued cycle record path must match starter_record before execution",
                f"{rel_record} != {starter_record}",
            )
        )

    gate = str(cycle.get("required_gate", "")).strip()
    if gate and gate not in field_values.get("gate_followed", ""):
        issues.append(ReadinessIssue("gate_followed", "field must match queued required_gate", gate))

    planned_label = str(container.get("evidence_label") or cycle.get("planned_evidence_label") or "").strip()
    if planned_label and field_values.get("planned_evidence_label", "").strip() != planned_label:
        issues.append(
            ReadinessIssue(
                "planned_evidence_label",
                f"field must match queued evidence label {planned_label!r}",
                field_values.get("planned_evidence_label", ""),
            )
        )
    if planned_label and planned_label not in field_values.get("evidence_labels_checked", ""):
        issues.append(
            ReadinessIssue(
                "evidence_labels_checked",
                "field must explicitly mention the planned evidence label",
                field_values.get("evidence_labels_checked", ""),
            )
        )

    _require_snippets(
        issues,
        field_values,
        ("scenario_or_config_path",),
        [str(QUEUE_PATH), kind],
        f"field must cite queued cycle {queued_label!r} {kind}",
    )

    required_controls = _string_values(cycle.get("required_controls", []))
    template_controls = _string_values(container.get("control_labels", []))
    controls = template_controls or required_controls
    if controls:
        _require_snippets(
            issues,
            field_values,
            ("selected_controls",),
            controls,
            "selected_controls must include queued required controls",
        )

    outputs = _expected_outputs(container)
    if outputs:
        _check_output_readiness(issues, field_values, outputs)

    if kind == "execution_template":
        _check_execution_template_readiness(
            issues,
            root,
            field_values,
            container,
            controls,
            planned_label,
        )
    else:
        _check_orientation_contract_readiness(issues, field_values, container, controls)
    return issues


def _check_output_readiness(
    issues: list[ReadinessIssue],
    field_values: dict[str, str],
    outputs: dict[str, str],
) -> None:
    _require_snippets(
        issues,
        field_values,
        ("expected_outputs", "raw_csv", "summary_csv", "pairwise_csv_when_controlled"),
        list(outputs.values()),
        "output fields must preserve queued output paths",
    )
    for field_name, output_key in (("raw_csv", "raw"), ("summary_csv", "summary")):
        output_path = outputs.get(output_key, "")
        if output_path:
            _require_snippets(
                issues,
                field_values,
                (field_name,),
                [output_path],
                f"{field_name} must preserve queued {output_key} output",
            )
    pairwise_outputs = [
        outputs[key]
        for key in ("pairwise_runs", "pairwise_by_instance", "pairwise_summary")
        if outputs.get(key)
    ]
    if pairwise_outputs:
        _require_snippets(
            issues,
            field_values,
            ("pairwise_csv_when_controlled",),
            pairwise_outputs,
            "pairwise_csv_when_controlled must preserve queued pairwise outputs",
        )


def _check_execution_template_readiness(
    issues: list[ReadinessIssue],
    root: Path,
    field_values: dict[str, str],
    template: dict[str, Any],
    controls: list[str],
    planned_label: str,
) -> None:
    template_kind = str(template.get("template_kind", "")).strip()
    if template_kind == "topology_return_cost_route_return_mix":
        _check_topology_execution_template_readiness(
            issues,
            field_values,
            template,
            controls,
            planned_label,
        )
        return

    focused_command = field_values.get("focused_smoke_command", "")
    outputs = _expected_outputs(template)
    smoke_instances = _string_values(template.get("smoke_instances", []))
    budgets = [str(budget) for budget in template.get("budgets", []) if isinstance(budget, int)]
    exact_source = str(template.get("exact_source", "")).strip()
    runner = str(template.get("runner", "")).strip()
    pairwise_analyzer = str(template.get("pairwise_analyzer", "")).strip()
    pairwise = template.get("pairwise", {})
    pairwise_label = ""
    pairwise_scope = ""
    if isinstance(pairwise, dict):
        pairwise_label = str(pairwise.get("evidence_label", "")).strip()
        pairwise_scope = str(pairwise.get("analysis_scope", "")).strip()
    command_snippets = [
        runner,
        pairwise_analyzer,
        *smoke_instances,
        "--runs",
        str(template.get("runs", "")).strip(),
        "--seed-base",
        str(template.get("seed_base", "")).strip(),
        "--exact-source",
        exact_source,
        "--protocol-label",
        str(template.get("protocol_label", "")).strip(),
        "--evidence-label",
        planned_label,
        "--analysis-scope",
        str(template.get("analysis_scope", "")).strip(),
        str(template.get("budget_note", "")).strip(),
        *controls,
        *outputs.values(),
    ]
    command_snippets.extend(item for budget in budgets for item in ("--budget", budget))
    if pairwise_label:
        command_snippets.extend(["--evidence-label", pairwise_label])
    if pairwise_scope:
        command_snippets.extend(["--analysis-scope", pairwise_scope])
    _require_snippets(
        issues,
        field_values,
        ("focused_smoke_command",),
        command_snippets,
        "focused_smoke_command must preserve the queued smoke and pairwise template",
    )

    if "--skip-exact" in focused_command:
        issues.append(
            ReadinessIssue(
                "focused_smoke_command",
                "focused smoke command must not include --skip-exact for exact-anchored queue smoke",
                focused_command,
            )
        )

    candidate_config = _extract_candidate_config(focused_command)
    if not candidate_config:
        issues.append(
            ReadinessIssue(
                "focused_smoke_command",
                "focused smoke command must record --candidate-config for queue-derived candidate commands",
                focused_command,
            )
        )
    else:
        candidate_label = _config_label(candidate_config)
        if candidate_label in controls:
            issues.append(
                ReadinessIssue(
                    "focused_smoke_command",
                    "candidate config label must be distinct from required control labels",
                    candidate_label,
                )
            )

    exact_label, exact_path = _baseline_exact_reference(root)
    exact_snippets = [snippet for snippet in (exact_label, exact_path, exact_source) if snippet]
    _require_snippets(
        issues,
        field_values,
        ("exact_reference_artifact", "exact_reference_policy", "exact_gap_policy"),
        exact_snippets,
        "exact reference fields must preserve the baseline and queued exact source",
    )
    if exact_source and exact_path and exact_source != exact_path:
        issues.append(
            ReadinessIssue(
                "exact_reference_artifact",
                "queued exact_source differs from baseline manifest exact reference path",
                f"{exact_source} != {exact_path}",
            )
        )

    pairwise_outputs = [
        outputs[key]
        for key in ("pairwise_runs", "pairwise_by_instance", "pairwise_summary")
        if outputs.get(key)
    ]
    if controls and pairwise_outputs:
        pairwise_state = field_values.get("pairwise_comparison_when_controlled", "").strip().lower()
        if pairwise_state in {"no", "not applicable", "n/a"} or pairwise_state.startswith("no;"):
            issues.append(
                ReadinessIssue(
                    "pairwise_comparison_when_controlled",
                    "controlled execution-ready records must include the pairwise comparison command",
                    field_values.get("pairwise_comparison_when_controlled", ""),
                )
            )


def _check_topology_execution_template_readiness(
    issues: list[ReadinessIssue],
    field_values: dict[str, str],
    template: dict[str, Any],
    controls: list[str],
    planned_label: str,
) -> None:
    focused_command = field_values.get("focused_smoke_command", "")
    outputs = _expected_outputs(template)
    instances = _string_values(template.get("instances", []))
    budgets = [str(budget) for budget in template.get("budgets", []) if isinstance(budget, int)]
    runner = str(template.get("runner", "")).strip()
    pairwise_analyzer = str(template.get("pairwise_analyzer", "")).strip()
    scenario_config = str(template.get("scenario_config", "")).strip()
    candidate_label = str(template.get("candidate_label", "")).strip()
    command_snippets = [
        runner,
        pairwise_analyzer,
        scenario_config,
        candidate_label,
        "--heuristic",
        "grasp_vnd",
        "ils",
        "ils_return_cost",
        "--heuristic-budget",
        planned_label,
    ]
    command_snippets.extend(budgets)
    _require_snippets(
        issues,
        field_values,
        ("focused_smoke_command",),
        command_snippets,
        "focused_smoke_command must preserve the topology-return-cost runner template",
    )
    _require_snippets(
        issues,
        field_values,
        ("focused_smoke_command", "instance_paths"),
        instances,
        "topology execution record must preserve queued instance paths",
    )
    _require_snippets(
        issues,
        field_values,
        ("exact_reference_artifact", "exact_reference_policy", "exact_gap_policy"),
        ["topology-return-cost", "exact"],
        "topology exact-reference fields must cite variation-specific exact anchors",
    )
    pairwise_outputs = [
        value for key, value in outputs.items()
        if "pairwise" in key and value
    ]
    if controls and pairwise_outputs:
        pairwise_state = field_values.get("pairwise_comparison_when_controlled", "").strip().lower()
        if pairwise_state in {"no", "not applicable", "n/a"} or pairwise_state.startswith("no;"):
            issues.append(
                ReadinessIssue(
                    "pairwise_comparison_when_controlled",
                    "controlled topology execution-ready records must include the planned pairwise comparison",
                    field_values.get("pairwise_comparison_when_controlled", ""),
                )
            )
    if "--skip-exact" in focused_command:
        issues.append(
            ReadinessIssue(
                "focused_smoke_command",
                "focused smoke command must not include --skip-exact for exact-anchored topology queue smoke",
                focused_command,
            )
        )


def _check_orientation_contract_readiness(
    issues: list[ReadinessIssue],
    field_values: dict[str, str],
    contract: dict[str, Any],
    controls: list[str],
) -> None:
    first_artifact = str(contract.get("first_artifact", "")).strip()
    focused_hint = str(contract.get("focused_command_hint", "")).strip()
    _require_snippets(
        issues,
        field_values,
        ("scenario_or_config_path",),
        [first_artifact],
        "scenario_or_config_path must preserve the orientation first artifact",
    )
    _require_snippets(
        issues,
        field_values,
        ("instance_paths",),
        _string_values(contract.get("smoke_instances", [])),
        "instance_paths must preserve orientation smoke instances",
    )
    _require_snippets(
        issues,
        field_values,
        ("seed_policy", "budget_and_stopping"),
        _contract_snippets(contract.get("seed_policy")) + _contract_snippets(contract.get("budget_policy")),
        "seed and budget fields must preserve orientation policies",
    )
    if focused_hint and focused_hint == field_values.get("focused_smoke_command", "").strip():
        issues.append(
            ReadinessIssue(
                "focused_smoke_command",
                "field still contains the orientation starter hint rather than exact execution commands",
                focused_hint,
            )
        )
    outputs = _expected_outputs(contract)
    pairwise_outputs = [
        outputs[key]
        for key in ("pairwise_runs", "pairwise_by_instance", "pairwise_summary")
        if outputs.get(key)
    ]
    if controls and pairwise_outputs:
        pairwise_state = field_values.get("pairwise_comparison_when_controlled", "").strip().lower()
        if pairwise_state in {"no", "not applicable", "n/a"} or pairwise_state.startswith("no;"):
            issues.append(
                ReadinessIssue(
                    "pairwise_comparison_when_controlled",
                    "controlled execution-ready records must include or justify pairwise comparison",
                    field_values.get("pairwise_comparison_when_controlled", ""),
                )
            )


def check_record(record_path: Path, *, root: Path = ROOT) -> list[ReadinessIssue]:
    """Return readiness issues for a single research-cycle record."""

    record_path = record_path.resolve()
    root = root.resolve()
    issues = [
        ReadinessIssue("structural", issue.message)
        for issue in hygiene.validate_research_cycle_record_file(record_path, root=root)
    ]
    if issues:
        return issues

    field_values = hygiene._markdown_field_values(record_path)  # type: ignore[attr-defined]
    for field in READY_REQUIRED_FIELDS:
        value = field_values.get(field, "").strip()
        if not value:
            issues.append(ReadinessIssue(field, "required execution-readiness field is blank"))
            continue
        if _has_placeholder(value):
            issues.append(ReadinessIssue(field, "field still contains a placeholder", value))

    for field, forbidden_phrases in FIELD_FORBIDDEN_PHRASES.items():
        value = field_values.get(field, "").strip()
        normalized = value.lower()
        for phrase in forbidden_phrases:
            if phrase in normalized:
                issues.append(ReadinessIssue(field, f"field still contains starter guidance phrase: {phrase}", value))

    for field in COMMAND_FIELDS:
        value = field_values.get(field, "")
        if "python " not in value and "PYTHONPATH=" not in value and "cargo " not in value:
            issues.append(ReadinessIssue(field, "field must include an executable command", value))

    if field_values.get("benchmark_framing_status", "").strip() != "original_benchmark_inspired_by_sbpo2025":
        issues.append(
            ReadinessIssue(
                "benchmark_framing_status",
                "field must preserve the active original-benchmark framing status",
                field_values.get("benchmark_framing_status", ""),
            )
        )
    framing_report = field_values.get("benchmark_framing_report", "")
    if "docs/reproducibility/original-benchmark-framing.md" not in framing_report:
        issues.append(
            ReadinessIssue(
                "benchmark_framing_report",
                "field must cite docs/reproducibility/original-benchmark-framing.md",
                framing_report,
            )
        )

    issues.extend(_candidate_binding_issues(root, field_values))
    issues.extend(_semantic_queue_issues(record_path, root, field_values))
    return issues


def _human_report(record_path: Path, issues: list[ReadinessIssue]) -> str:
    if not issues:
        return f"ready: {record_path}\n"
    lines = [f"not_ready: {record_path}", ""]
    for issue in issues:
        lines.append(f"- {issue.field}: {issue.message}")
        if issue.value:
            lines.append(f"  value: {issue.value}")
    return "\n".join(lines).rstrip() + "\n"


def _json_report(record_path: Path, issues: list[ReadinessIssue]) -> str:
    payload: dict[str, Any] = {
        "record": str(record_path),
        "status": "ready" if not issues else "not_ready",
        "issue_count": len(issues),
        "issues": [
            {"field": issue.field, "message": issue.message, "value": issue.value}
            for issue in issues
        ],
    }
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Fail if a CaRS research-cycle record is still a starter/planning "
            "record rather than an execution-ready handoff."
        )
    )
    parser.add_argument("record", type=Path, help="Research-cycle Markdown record to check.")
    parser.add_argument("--root", type=Path, default=ROOT, help="Workspace root for protocol validation.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    issues = check_record(args.record, root=args.root)
    if args.json:
        sys.stdout.write(_json_report(args.record, issues))
    else:
        sys.stdout.write(_human_report(args.record, issues))
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
