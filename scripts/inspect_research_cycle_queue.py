#!/usr/bin/env python3
"""Inspect the planned CaRS research-cycle queue."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shlex
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
QUEUE_PATH = "experiments/protocols/research_cycle_queue_v1.json"
RUNNER_CONFIG_FLAG_BY_ALGORITHM = {
    "grasp_vnd": "--grasp-config",
    "ils": "--ils-config",
    "memetic": "--memetic-config",
}


def load_queue(root: Path = ROOT, queue_path: str = QUEUE_PATH) -> dict[str, Any]:
    path = root / queue_path
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{queue_path} must contain a JSON object")
    cycles = data.get("queued_cycles")
    if not isinstance(cycles, list):
        raise ValueError(f"{queue_path} must contain a queued_cycles list")
    return data


def sorted_cycles(queue: dict[str, Any]) -> list[dict[str, Any]]:
    cycles = [cycle for cycle in queue.get("queued_cycles", []) if isinstance(cycle, dict)]
    return sorted(
        cycles,
        key=lambda cycle: (
            _cycle_sort_status(cycle),
            int(cycle.get("priority", 10**9)),
            str(cycle.get("cycle_label", "")),
        ),
    )


def _cycle_sort_status(cycle: dict[str, Any]) -> int:
    status = str(cycle.get("cycle_status", "")).strip().lower()
    if status.startswith("executed"):
        return 1
    return 0


def select_cycles(
    queue: dict[str, Any],
    *,
    axis: str | None = None,
    cycle_label: str | None = None,
    next_only: bool = False,
) -> list[dict[str, Any]]:
    cycles = sorted_cycles(queue)
    if axis:
        cycles = [cycle for cycle in cycles if str(cycle.get("axis", "")) == axis]
    if cycle_label:
        cycles = [cycle for cycle in cycles if str(cycle.get("cycle_label", "")) == cycle_label]
    if next_only and cycles:
        return [cycles[0]]
    return cycles


def referenced_paths(queue: dict[str, Any], cycles: list[dict[str, Any]]) -> list[str]:
    paths: list[str] = []
    baseline_manifest = str(queue.get("baseline_manifest", "")).strip()
    if baseline_manifest:
        paths.append(baseline_manifest)
    for cycle in cycles:
        for key in ("starter_record", "required_gate"):
            value = str(cycle.get(key, "")).strip()
            if value:
                paths.append(value)
    return list(dict.fromkeys(paths))


def path_status(root: Path, queue: dict[str, Any], cycles: list[dict[str, Any]]) -> dict[str, bool]:
    return {path: (root / path).exists() for path in referenced_paths(queue, cycles)}


def baseline_control_summary(root: Path, manifest_path: str | None) -> dict[str, Any]:
    path_text = str(manifest_path or "").strip()
    empty = {"path": path_text, "global_controls": [], "scoped_variant_comparators": []}
    if not path_text:
        return {"status": "missing_path", **empty}
    path = root / path_text
    if not path.exists():
        return {"status": "missing_file", **empty}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return {"status": "invalid_json", "error": str(exc), **empty}
    if not isinstance(data, dict):
        return {"status": "invalid_schema", **empty}

    registry = data.get("control_registry", {})
    if not isinstance(registry, dict):
        return {"status": "missing_control_registry", **empty}

    global_controls: list[dict[str, Any]] = []
    for control in registry.get("heuristic_controls", []):
        if not isinstance(control, dict):
            continue
        global_controls.append(
            {
                "label": control.get("label"),
                "algorithm": control.get("algorithm"),
                "config_label": control.get("config_label"),
                "role": control.get("role"),
                "status": control.get("status"),
                "runner": control.get("runner"),
                "runner_config_flag": control.get("runner_config_flag"),
                "runner_config": control.get("runner_config"),
            }
        )

    scoped_comparators: list[dict[str, Any]] = []
    for comparator in registry.get("scoped_variant_comparators", []):
        if not isinstance(comparator, dict):
            continue
        scope = comparator.get("scope", {})
        if not isinstance(scope, dict):
            scope = {}
        scoped_comparators.append(
            {
                "label": comparator.get("label"),
                "variation": comparator.get("variation"),
                "algorithm": comparator.get("algorithm"),
                "status": comparator.get("status"),
                "source_report": comparator.get("source_report"),
                "scope": {
                    "instance_class": scope.get("instance_class"),
                    "instance_count": scope.get("instance_count"),
                    "budgets": scope.get("budgets", []),
                    "comparison_basis": scope.get("comparison_basis"),
                },
            }
        )

    return {
        "status": "available",
        "path": path_text,
        "primary_validation_track": registry.get("primary_validation_track"),
        "euclidean_boundary": registry.get("euclidean_boundary"),
        "required_for_new_metaheuristic_cycle": registry.get(
            "required_for_new_metaheuristic_cycle",
            [],
        ),
        "global_controls": global_controls,
        "scoped_variant_comparators": scoped_comparators,
    }


def record_command(cycle: dict[str, Any], queue_date: str | None = None) -> str:
    label = str(cycle.get("cycle_label", "")).strip()
    axis = str(cycle.get("axis", "")).strip()
    if not label or not axis:
        return ""
    parts = [
        "python",
        "scripts/create_research_cycle_record.py",
        "--cycle-label",
        label,
        "--axis",
        axis,
    ]
    date_text = str(queue_date or "").strip()
    if date_text:
        parts.extend(["--date", date_text])
    parts.append("--dry-run")
    return " ".join(parts)


def focused_test_commands(cycle: dict[str, Any]) -> list[str]:
    commands: list[str] = []
    for test in _string_list(cycle.get("minimum_tests", [])):
        command = _test_command_from_queue_entry(test)
        if command:
            commands.append(command)
    return list(dict.fromkeys(commands))


def start_commands(cycle: dict[str, Any], queue_date: str | None = None) -> list[str]:
    commands = ["git status --short"]
    command = record_command(cycle, queue_date)
    if command:
        commands.append(command)
    starter = str(cycle.get("starter_record", "")).strip()
    gate = str(cycle.get("required_gate", "")).strip()
    if starter:
        commands.append(f"sed -n '1,220p' {starter}")
    if gate:
        commands.append(f"sed -n '1,220p' {gate}")
    commands.extend(focused_test_commands(cycle))
    commands.extend(
        [
            "python scripts/validate_reproducibility_hygiene.py --include-csv --json",
            "PYTHONPATH=src python -m unittest discover -s tests",
        ]
    )
    return commands


def control_config_arguments(
    required_controls: list[Any],
    control_summary: dict[str, Any],
) -> list[str]:
    controls = {
        str(control.get("label", "")): control
        for control in control_summary.get("global_controls", [])
        if isinstance(control, dict)
    }
    arguments: list[str] = []
    for label in required_controls:
        control = controls.get(str(label))
        if not control:
            continue
        flag = str(control.get("runner_config_flag", "")).strip()
        config = str(control.get("runner_config", "")).strip()
        if flag and config:
            arguments.append(f"{flag} {config}")
    return arguments


def build_payload(
    root: Path,
    queue: dict[str, Any],
    cycles: list[dict[str, Any]],
    *,
    candidate_algorithm: str | None = None,
    candidate_config: str | None = None,
) -> dict[str, Any]:
    paths = path_status(root, queue, cycles)
    control_summary = baseline_control_summary(
        root,
        str(queue.get("baseline_manifest", "")),
    )
    selected_cycles = []
    for cycle in cycles:
        required_controls = cycle.get("required_controls", [])
        selected_cycles.append(
            {
                "priority": cycle.get("priority"),
                "cycle_label": cycle.get("cycle_label"),
                "axis": cycle.get("axis"),
                "starter_record": cycle.get("starter_record"),
                "required_gate": cycle.get("required_gate"),
                "planned_evidence_label": cycle.get("planned_evidence_label"),
                "primary_validation_track": cycle.get("primary_validation_track"),
                "instance_policy": cycle.get("instance_policy"),
                "required_controls": required_controls,
                "control_config_arguments": control_config_arguments(
                    required_controls if isinstance(required_controls, list) else [],
                    control_summary,
                ),
                "execution_template": cycle.get("execution_template", {}),
                "orientation_contract": cycle.get("orientation_contract", {}),
                "candidate_command_hint": candidate_command_hint(cycle),
                "minimum_tests": cycle.get("minimum_tests", []),
                "focused_test_commands": focused_test_commands(cycle),
                "go_no_go": cycle.get("go_no_go"),
                "record_command": record_command(cycle, str(queue.get("date", ""))),
                "start_commands": start_commands(cycle, str(queue.get("date", ""))),
            }
        )
        if candidate_algorithm and candidate_config:
            selected_cycles[-1]["candidate_commands"] = candidate_commands(
                cycle,
                control_summary,
                candidate_algorithm=candidate_algorithm,
                candidate_config=candidate_config,
            )
    return {
        "protocol_label": queue.get("protocol_label"),
        "status": queue.get("status"),
        "evidence_label": queue.get("evidence_label"),
        "purpose": queue.get("purpose"),
        "validation_track": queue.get("validation_track", {}),
        "baseline_manifest": queue.get("baseline_manifest"),
        "baseline_control_summary": control_summary,
        "selection_rule": queue.get("queue_policy", {}).get("selection_rule", ""),
        "do_not_skip": queue.get("queue_policy", {}).get("do_not_skip", []),
        "queue_forbidden_claims": queue.get("queue_policy", {}).get("forbidden_claims", []),
        "required_phases": queue.get("required_phases", []),
        "anti_claims": queue.get("anti_claims", []),
        "selected_cycle_count": len(selected_cycles),
        "selected_cycles": selected_cycles,
        "path_status": paths,
        "missing_paths": [path for path, exists in paths.items() if not exists],
    }


def candidate_command_hint(cycle: dict[str, Any]) -> str:
    axis = str(cycle.get("axis", "")).strip()
    template = cycle.get("execution_template", {})
    template_kind = str(template.get("template_kind", "")).strip() if isinstance(template, dict) else ""
    if template_kind == "topology_return_cost_route_return_mix":
        return (
            "This topology-return-cost cycle uses scripts/run_topology_return_cost_smoke.py "
            "with explicit b600/b1200 commands in the starter record; generic "
            "--candidate-algorithm/--candidate-config templates are not defined for it."
        )
    if axis == "metaheuristics":
        return (
            "Pass --candidate-algorithm and --candidate-config to emit exact-anchored "
            "smoke and pairwise command templates for this cycle."
        )
    if axis == "local_search":
        return (
            "No candidate-command template is defined for isolated local-search cycles; "
            "use the starter record and gate to define one move label, no-new-move control, "
            "focused tests, and exact-anchored ablation outputs before integration."
        )
    if axis == "problem_variations":
        return (
            "No heuristic candidate-command template is defined before formalization; "
            "create the theory/input contract, evaluator tests, and small exact anchors "
            "before any heuristic adaptation."
        )
    return "No candidate-command template is defined for this axis."


def candidate_commands(
    cycle: dict[str, Any],
    control_summary: dict[str, Any],
    *,
    candidate_algorithm: str,
    candidate_config: str,
) -> dict[str, Any]:
    if str(cycle.get("axis", "")) != "metaheuristics":
        raise ValueError("candidate command generation is currently supported only for metaheuristic cycles")
    template = cycle.get("execution_template", {})
    if not isinstance(template, dict) or not template:
        raise ValueError("metaheuristic cycle requires an execution_template to generate candidate commands")
    template_kind = str(template.get("template_kind", "")).strip()
    if template_kind == "topology_return_cost_route_return_mix":
        return {
            "candidate_algorithm": candidate_algorithm,
            "candidate_config_label": _config_label(candidate_config),
            "template_supported": False,
            "note": (
                "Generic hard-budget candidate command generation is not defined for "
                "the topology-return-cost route-return-mix cycle; use the starter "
                "record and topology execution_template."
            ),
        }
    candidate_algorithm = _normal_candidate_algorithm(candidate_algorithm)
    candidate_config_label = _config_label(candidate_config)
    control_lookup = {
        str(control.get("label", "")): control
        for control in control_summary.get("global_controls", [])
        if isinstance(control, dict)
    }
    required_controls = _string_list(cycle.get("required_controls", []))
    if candidate_config_label in required_controls:
        raise ValueError("candidate config label must be distinct from required control labels")
    control_args = control_config_arguments(required_controls, control_summary)
    candidate_flag = RUNNER_CONFIG_FLAG_BY_ALGORITHM[candidate_algorithm]
    outputs = _execution_outputs(template)
    budgets = _int_list(template.get("budgets", []))
    smoke_instances = _string_list(template.get("smoke_instances", []))
    pairwise_template = template.get("pairwise", {})
    if not isinstance(pairwise_template, dict):
        pairwise_template = {}
    run_parts = [
        "PYTHONPATH=src",
        "python",
        str(template.get("runner", "")),
        "--instances",
        *smoke_instances,
        "--runs",
        str(template.get("runs", "")),
        *[item for budget in budgets for item in ("--budget", str(budget))],
        "--seed-base",
        str(template.get("seed_base", "")),
        "--exact-source",
        str(template.get("exact_source", "")),
        "--protocol-label",
        str(template.get("protocol_label", "")),
        "--evidence-label",
        str(template.get("evidence_label", "")),
        "--analysis-scope",
        str(template.get("analysis_scope", "")),
        "--budget-note",
        str(template.get("budget_note", "")),
        *" ".join(control_args).split(),
        candidate_flag,
        candidate_config,
        "--output",
        outputs["raw"],
        "--instance-output",
        outputs["by_instance"],
        "--summary-output",
        outputs["summary"],
    ]
    pair_specs: list[str] = []
    for control_label in required_controls:
        control = control_lookup.get(control_label)
        if not control:
            continue
        pair_label = f"{_safe_label(candidate_config_label)}_vs_{_safe_label(control_label)}"
        pair_specs.extend(
            [
                "--pair",
                (
                    f"{pair_label}:{candidate_algorithm}:{candidate_config_label}:"
                    f"{control.get('algorithm')}:{control.get('config_label')}"
                ),
            ]
        )
    pairwise_parts = [
        "PYTHONPATH=src",
        "python",
        str(template.get("pairwise_analyzer", "")),
        "--input",
        outputs["raw"],
        *pair_specs,
        "--protocol-label",
        str(pairwise_template.get("protocol_label", "")),
        "--evidence-label",
        str(pairwise_template.get("evidence_label", "")),
        "--analysis-scope",
        str(pairwise_template.get("analysis_scope", "")),
        "--output",
        outputs["pairwise_runs"],
        "--instance-output",
        outputs["pairwise_by_instance"],
        "--summary-output",
        outputs["pairwise_summary"],
    ]
    return {
        "candidate_algorithm": candidate_algorithm,
        "candidate_config_label": candidate_config_label,
        "candidate_config_argument": f"{candidate_flag} {shlex.quote(candidate_config)}",
        "smoke_instances": smoke_instances,
        "runs": template.get("runs"),
        "budgets": budgets,
        "seed_base": template.get("seed_base"),
        "exact_source": template.get("exact_source"),
        "outputs": outputs,
        "smoke_command": _shell_command(run_parts),
        "pairwise_command": _shell_command(pairwise_parts),
    }


def _shell_command(parts: list[str]) -> str:
    return " ".join(shlex.quote(str(part)) for part in parts)


def _normal_candidate_algorithm(value: str) -> str:
    normalized = value.strip().lower()
    if normalized in RUNNER_CONFIG_FLAG_BY_ALGORITHM:
        return normalized
    raise ValueError(
        "candidate algorithm must be one of: "
        + ", ".join(sorted(RUNNER_CONFIG_FLAG_BY_ALGORITHM))
    )


def _config_label(config: str) -> str:
    label = config.split(":", 1)[0].strip()
    if not label:
        raise ValueError("candidate config must start with a nonblank label")
    return label


def _safe_label(value: str) -> str:
    return "".join(character if character.isalnum() else "_" for character in value).strip("_")


def _string_list(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(item) for item in value if isinstance(item, str)]
    return []


def _int_list(value: Any) -> list[int]:
    if isinstance(value, list):
        return [int(item) for item in value if isinstance(item, int)]
    return []


def _test_command_from_queue_entry(entry: str) -> str:
    text = entry.strip()
    if not text.startswith("tests/") or not text.endswith(".py"):
        return ""
    module = text[:-3].replace("/", ".")
    return f"PYTHONPATH=src python -m unittest {module}"


def _execution_outputs(template: dict[str, Any]) -> dict[str, str]:
    outputs = template.get("outputs", {})
    if not isinstance(outputs, dict):
        return {}
    return {str(key): str(value) for key, value in outputs.items()}


def format_human(payload: dict[str, Any]) -> str:
    validation_track = payload.get("validation_track", {})
    lines = [
        f"Research cycle queue: {payload.get('protocol_label')}",
        f"Status: {payload.get('status')} | evidence: {payload.get('evidence_label')}",
        f"Primary validation: {validation_track.get('primary', 'unknown')}",
        f"Euclidean policy: {validation_track.get('euclidean_policy', 'unknown')}",
        f"Baseline manifest: {payload.get('baseline_manifest')}",
        "",
    ]
    control_summary = payload.get("baseline_control_summary", {})
    if isinstance(control_summary, dict):
        lines.append(f"Baseline controls status: {control_summary.get('status', 'unknown')}")
        lines.append("Global controls:")
        for control in control_summary.get("global_controls", []):
            runner_arg = ""
            if control.get("runner_config_flag") and control.get("runner_config"):
                runner_arg = f"; {control.get('runner_config_flag')} {control.get('runner_config')}"
            lines.append(
                "  - "
                f"{control.get('label')} ({control.get('algorithm')}; {control.get('role')}{runner_arg})"
            )
        scoped = control_summary.get("scoped_variant_comparators", [])
        if scoped:
            lines.append("Scoped variant comparators:")
            for comparator in scoped:
                scope = comparator.get("scope", {}) if isinstance(comparator, dict) else {}
                lines.append(
                    "  - "
                    f"{comparator.get('label')} -> {comparator.get('algorithm')} "
                    f"for {comparator.get('variation')} "
                    f"({comparator.get('status')}; {scope.get('instance_class')}, "
                    f"budgets={scope.get('budgets')})"
                )
        lines.append("")
    lines.extend(
        [
            "Selection rule:",
            f"- {payload.get('selection_rule')}",
            "",
        ]
    )
    no_skip_gates = payload.get("do_not_skip", [])
    if no_skip_gates:
        lines.append("Do-not-skip gates:")
        lines.extend(f"- {gate}" for gate in no_skip_gates)
        lines.append("")
    required_phases = payload.get("required_phases", [])
    if required_phases:
        lines.append("Required phases:")
        for phase in required_phases:
            if not isinstance(phase, dict):
                continue
            lines.append(f"- {phase.get('phase')}")
            for action in phase.get("required_actions", []):
                lines.append(f"  - {action}")
        lines.append("")
    forbidden = payload.get("queue_forbidden_claims", [])
    if forbidden:
        lines.append("Queue forbidden claims:")
        lines.extend(f"- {claim}" for claim in forbidden)
        lines.append("")
    missing_paths = payload.get("missing_paths", [])
    if missing_paths:
        lines.append("Missing local paths:")
        lines.extend(f"- {path}" for path in missing_paths)
        lines.append("")
    else:
        lines.extend(["Path check: ok", ""])

    for cycle in payload.get("selected_cycles", []):
        lines.extend(
            [
                f"[{cycle.get('priority')}] {cycle.get('cycle_label')} ({cycle.get('axis')})",
                f"  starter: {cycle.get('starter_record')}",
                f"  gate: {cycle.get('required_gate')}",
                f"  evidence: {cycle.get('planned_evidence_label')}",
                f"  validation: {cycle.get('primary_validation_track')}",
                f"  instance policy: {cycle.get('instance_policy')}",
                "  controls:",
            ]
        )
        controls = cycle.get("required_controls", [])
        lines.extend(f"    - {control}" for control in controls)
        control_args = cycle.get("control_config_arguments", [])
        if control_args:
            lines.extend(["  control runner args:"])
            lines.extend(f"    {argument}" for argument in control_args)
        orientation_contract = cycle.get("orientation_contract")
        if isinstance(orientation_contract, dict) and orientation_contract:
            lines.extend(["  orientation contract:"])
            for key in (
                "contract_kind",
                "first_artifact",
                "control_policy",
                "seed_policy",
                "budget_policy",
                "exact_reference_policy",
                "focused_command_hint",
            ):
                value = orientation_contract.get(key)
                if value:
                    lines.append(f"    {key}: {value}")
            outputs = orientation_contract.get("expected_outputs", {})
            if isinstance(outputs, dict) and outputs:
                lines.append("    expected_outputs:")
                for output_key, output_path in outputs.items():
                    lines.append(f"      {output_key}: {output_path}")
            evidence_policy = orientation_contract.get("evidence_label_policy", {})
            if isinstance(evidence_policy, dict) and evidence_policy:
                lines.append("    evidence_label_policy:")
                for policy_key, policy_label in evidence_policy.items():
                    lines.append(f"      {policy_key}: {policy_label}")
        lines.extend(["  minimum tests:"])
        lines.extend(f"    - {test}" for test in cycle.get("minimum_tests", []))
        record_command_text = cycle.get("record_command")
        if record_command_text:
            lines.extend(["  research-cycle record command:", f"    {record_command_text}"])
        focused_commands = cycle.get("focused_test_commands", [])
        if focused_commands:
            lines.extend(["  focused test commands:"])
            lines.extend(f"    {command}" for command in focused_commands)
        lines.extend(
            [
                f"  go/no-go: {cycle.get('go_no_go')}",
                "  start commands:",
            ]
        )
        lines.extend(f"    {command}" for command in cycle.get("start_commands", []))
        candidate_commands_payload = cycle.get("candidate_commands")
        if isinstance(candidate_commands_payload, dict):
            if candidate_commands_payload.get("template_supported") is False:
                lines.extend(
                    [
                        "  candidate command template:",
                        f"    unsupported for this cycle: {candidate_commands_payload.get('note')}",
                    ]
                )
            else:
                lines.extend(
                    [
                        "  candidate smoke command:",
                        f"    {candidate_commands_payload.get('smoke_command')}",
                        "  candidate pairwise command:",
                        f"    {candidate_commands_payload.get('pairwise_command')}",
                    ]
                )
        else:
            lines.extend(
                [
                    "  candidate command hint:",
                    f"    {cycle.get('candidate_command_hint')}",
                ]
            )
        lines.append("")

    lines.append("Anti-claims:")
    lines.extend(f"- {claim}" for claim in payload.get("anti_claims", []))
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(ROOT), help="Repository root.")
    parser.add_argument("--queue", default=QUEUE_PATH, help="Queue JSON path relative to --root.")
    parser.add_argument("--axis", help="Select only cycles for this axis.")
    parser.add_argument("--cycle-label", help="Select one cycle label.")
    parser.add_argument("--next", action="store_true", help="Select the next queued cycle after filters.")
    parser.add_argument(
        "--candidate-algorithm",
        choices=sorted(RUNNER_CONFIG_FLAG_BY_ALGORITHM),
        help="Candidate algorithm family used to emit smoke and pairwise command templates.",
    )
    parser.add_argument(
        "--candidate-config",
        help="Candidate runner config string, for example label:iterations:strength:passes:...",
    )
    parser.add_argument("--json", action="store_true", help="Emit machine-readable output.")
    parser.add_argument(
        "--allow-missing",
        action="store_true",
        help="Return success even if referenced local paths are missing.",
    )
    args = parser.parse_args(argv)

    if bool(args.candidate_algorithm) != bool(args.candidate_config):
        print("error: --candidate-algorithm and --candidate-config must be provided together", file=sys.stderr)
        return 2

    root = Path(args.root)
    try:
        queue = load_queue(root, args.queue)
        cycles = select_cycles(
            queue,
            axis=args.axis,
            cycle_label=args.cycle_label,
            next_only=args.next,
        )
        if not cycles:
            raise ValueError("no queued cycles match the selected filters")
        payload = build_payload(
            root,
            queue,
            cycles,
            candidate_algorithm=args.candidate_algorithm,
            candidate_config=args.candidate_config,
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(format_human(payload), end="")
    if payload["missing_paths"] and not args.allow_missing:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
