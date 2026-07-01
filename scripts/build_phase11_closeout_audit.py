#!/usr/bin/env python3
"""Build a Phase 11 closeout audit without unlocking the final holdout."""

from __future__ import annotations

import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_phase4_completion import validate_completion as validate_phase4_completion  # noqa: E402
from validate_phase8_nonholdout_freeze import validate_freeze as validate_phase8_freeze  # noqa: E402
from validate_phase9_nonholdout_freeze import validate_freeze as validate_phase9_freeze  # noqa: E402
from validate_phase10_exact_anchors import validate_phase10_exact_anchors  # noqa: E402
from validate_phase10_variation_suite import validate_phase10_suite  # noqa: E402
from validate_phase11_container_certification import validate_phase11_container_certification  # noqa: E402
from validate_phase11_environment_snapshot import validate_phase11_environment_snapshot  # noqa: E402
from validate_phase11_final_report import validate_phase11_final_report  # noqa: E402
from validate_phase11_holdout_unlock_gate import validate_phase11_holdout_unlock_gate  # noqa: E402
from validate_phase11_reproducibility_package import validate_phase11_package  # noqa: E402
from validate_phase11_target_machine_handoff import validate_phase11_target_machine_handoff  # noqa: E402
from validate_project_spec_provenance import validate_project_spec_provenance  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_closeout_audit_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE11_CLOSEOUT_AUDIT.md"
PROTOCOL_LABEL = "phase11_closeout_audit_v1"
PHASE11_CLOSEOUT_STATUS = "phase11_closeout_validated_holdout_locked"
PREFERRED_PROJECT_SPEC = "docs/PROJECT_SPEC_CARS.md"
NAMED_TASK_FALLBACK_PROJECT_SPEC = "ESPECIFICACAO_PROJETO_CARS.md"
FALLBACK_PROJECT_SPEC = "PROJECT_SPEC_CARS.md"
REQUESTED_PDF_TEMA11 = "Tema11-3.pdf"
REQUESTED_PDF_MAIN_REVISED = "main_revised-1.pdf"
LOCAL_PDF_TEMA11 = "paper/source/Tema11-1---87f1b3c3-7173-4d5b-9bf2-8fdfe3ec5a74.pdf"
LOCAL_PDF_MAIN_REVISED = "paper/sbc_cars_report/main_revised.pdf"
EXTRACTED_PAPER_TEXT = "paper/extracted/paper.txt"

REQUIRED_REPORT_SECTIONS = [
    "Scope and Anti-Claims",
    "Source Availability",
    "Validated Gate Matrix",
    "Phase 11 Objective Audit",
    "Final Report Evidence",
    "Holdout Lock",
    "Residual Work",
    "Validation Evidence",
    "Closeout Status",
]

ARTIFACT_PATHS = {
    "readme": "README.md",
    "goal_objective": "docs/GOAL_OBJECTIVE.md",
    "project_spec_fallback": FALLBACK_PROJECT_SPEC,
    "reference_pdf_tema11_local": LOCAL_PDF_TEMA11,
    "reference_pdf_main_revised_local": LOCAL_PDF_MAIN_REVISED,
    "paper_extracted_text": EXTRACTED_PAPER_TEXT,
    "next_steps_plan": "docs/NEXT_STEPS_PLAN.md",
    "phase4_reproduction_report": "docs/PHASE4_REPRODUCTION_REPORT.md",
    "phase8_nonholdout_report": "docs/PHASE8_NONHOLDOUT_REPORT.md",
    "phase8_nonholdout_freeze": "experiments/configs/phase8_nonholdout_freeze_v1.json",
    "phase9_nonholdout_freeze_report": "docs/PHASE9_NONHOLDOUT_FREEZE.md",
    "phase9_nonholdout_freeze": "experiments/configs/phase9_nonholdout_freeze_v1.json",
    "phase10_generated_variations_report": "docs/PHASE10_GENERATED_VARIATIONS.md",
    "phase10_variation_protocol": "experiments/protocols/phase10_generated_variation_suite_v1.json",
    "phase10_exact_anchor_report": "docs/PHASE10_EXACT_ANCHORS.md",
    "phase10_exact_anchor_protocol": "experiments/protocols/phase10_exact_anchor_execution_v1.json",
    "phase10_exact_anchor_summary": "experiments/runs/phase10_exact_anchor_summary.json",
    "phase10_exact_anchor_results": "experiments/runs/phase10_exact_anchor_results.csv",
    "phase11_package_protocol": "experiments/protocols/phase11_reproducibility_package_v1.json",
    "phase11_package_report": "docs/PHASE11_REPRODUCIBILITY_PACKAGE.md",
    "phase11_final_report_protocol": "experiments/protocols/phase11_final_technical_report_v1.json",
    "phase11_final_report": "docs/PHASE11_FINAL_TECHNICAL_REPORT.md",
    "phase11_holdout_gate_protocol": "experiments/protocols/phase11_holdout_unlock_gate_v1.json",
    "phase11_holdout_gate_report": "docs/PHASE11_HOLDOUT_UNLOCK_GATE.md",
    "phase11_holdout_gate_builder": "scripts/build_phase11_holdout_unlock_gate.py",
    "phase11_holdout_gate_validator": "scripts/validate_phase11_holdout_unlock_gate.py",
    "phase11_holdout_authorization_artifact_validator": "scripts/validate_phase11_holdout_authorization_artifact.py",
    "phase11_target_handoff_protocol": "experiments/protocols/phase11_target_machine_handoff_v1.json",
    "phase11_target_handoff_report": "docs/PHASE11_TARGET_MACHINE_HANDOFF.md",
    "phase11_target_handoff_builder": "scripts/build_phase11_target_machine_handoff.py",
    "phase11_target_handoff_validator": "scripts/validate_phase11_target_machine_handoff.py",
    "phase11_target_machine_certification_artifact_validator": "scripts/validate_phase11_target_machine_certification_artifact.py",
    "phase11_environment_snapshot_protocol": "experiments/protocols/phase11_environment_snapshot_v1.json",
    "phase11_environment_snapshot_report": "docs/PHASE11_ENVIRONMENT_SNAPSHOT.md",
    "phase11_container_certification": "experiments/runs/phase11_container_build_certification.json",
    "phase11_container_certification_report": "docs/PHASE11_CONTAINER_BUILD_CERTIFICATION.md",
    "phase11_python_lock": "requirements-phase11-lock.txt",
    "phase11_environment_builder": "scripts/build_phase11_environment_snapshot.py",
    "phase11_environment_validator": "scripts/validate_phase11_environment_snapshot.py",
    "phase11_container_certification_builder": "scripts/build_phase11_container_certification.py",
    "phase11_container_certification_validator": "scripts/validate_phase11_container_certification.py",
    "glpk_455_container": "containers/glpk-4.55/Dockerfile",
    "phase11_reproducibility_container": "containers/phase11-reproducibility/Dockerfile",
    "phase11_reproducibility_container_readme": "containers/phase11-reproducibility/README.md",
    "cargo_lock": "Cargo.lock",
    "python_project": "pyproject.toml",
    "report_requirements": "requirements-report.txt",
    "closeout_builder": "scripts/build_phase11_closeout_audit.py",
    "closeout_validator": "scripts/validate_phase11_closeout_audit.py",
    "project_spec_provenance_validator": "scripts/validate_project_spec_provenance.py",
    "phase11_reproduction_runner": "scripts/reproduce_phase11_outputs.py",
    "phase11_reproduction_manifest_validator": "scripts/validate_phase11_reproduction_manifest.py",
}

REQUIRED_REQUIREMENT_IDS = {
    "phase11_reproducibility_package",
    "phase11_final_technical_report",
    "phase11_environment_and_versions",
    "phase11_regenerate_tables_and_figures",
    "phase11_readme_quickstart",
    "phase11_rq0_rq7_reporting",
    "source_provenance_inputs",
    "final_holdout_lock",
    "phase10_capped_exact_rows",
}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    model = build_closeout_model(generated_on=args.generated_on)
    report = render_closeout_report(model)
    model["report_sha256"] = _sha256_text(report)
    model["phase11_closeout_sha256_without_self"] = _sha256_json_payload(model)
    if args.json:
        print(json.dumps(model, indent=2, sort_keys=True))
    if args.dry_run:
        return 0
    write_outputs(model, report, protocol_path=Path(args.protocol), report_path=Path(args.report))
    print(f"wrote {_display(Path(args.protocol))}")
    print(f"wrote {_display(Path(args.report))}")
    return 0


def build_closeout_model(*, generated_on: str | None = None) -> dict[str, Any]:
    gates = _gate_results()
    failed_gates = [name for name, gate in gates.items() if gate["issue_count"]]
    if failed_gates:
        raise RuntimeError(f"Closeout audit requires passing source gates; failed: {', '.join(failed_gates)}")

    package = _read_json(ROOT / ARTIFACT_PATHS["phase11_package_protocol"])
    final_report = _read_json(ROOT / ARTIFACT_PATHS["phase11_final_report_protocol"])
    holdout_gate = _read_json(ROOT / ARTIFACT_PATHS["phase11_holdout_gate_protocol"])
    target_handoff = _read_json(ROOT / ARTIFACT_PATHS["phase11_target_handoff_protocol"])
    environment = _read_json(ROOT / ARTIFACT_PATHS["phase11_environment_snapshot_protocol"])
    container_certification = _read_json(ROOT / ARTIFACT_PATHS["phase11_container_certification"])
    exact_summary = _read_json(ROOT / ARTIFACT_PATHS["phase10_exact_anchor_summary"])
    source_availability = _source_availability_audit()
    objective_audit = _objective_requirement_audit(
        package,
        final_report,
        holdout_gate,
        target_handoff,
        environment,
        container_certification,
        exact_summary,
        source_availability,
    )
    status_counts = _status_counts(objective_audit)
    model: dict[str, Any] = {
        "schema_version": "phase11_closeout_audit_v1",
        "protocol_label": PROTOCOL_LABEL,
        "date": generated_on or date.today().isoformat(),
        "status": "executed",
        "phase": 11,
        "purpose": (
            "Record a current-state closeout audit over the validated CaRS reproduction, non-holdout "
            "benchmark, generated-variation, reproducibility-package, and final-report evidence while "
            "keeping remaining objective gaps explicit."
        ),
        "validation_track": {
            "primary_track": "phase11_closeout_audit_from_validated_package_and_final_report",
            "instance_class": "historical_noneuclidean_plus_synthetic_euclidean_and_generated_variations",
            "euclidean_status": (
                "historical euclidean excluded/unresolved under SD-12 Path C; synthetic euclidean remains "
                "diagnostic variant evidence only"
            ),
        },
        "work_units_kind": "research_hypothesis_rows",
        "evidence_label": "validated_compatibility",
        "claim_scope": "closeout audit and residual-work ledger only; no final-holdout execution or performance claim",
        "phase11_closeout_status": PHASE11_CLOSEOUT_STATUS,
        "source_availability_audit": source_availability,
        "source_gates": gates,
        "objective_requirement_audit": objective_audit,
        "objective_status_counts": status_counts,
        "completion_claim": {
            "overall_goal_complete": False,
            "reason": (
                "This artifact validates the current closeout audit. It does not prove the full project goal "
                "complete because final-holdout execution, external target-machine rerun certification, and "
                "exact requested reference PDF filename provenance remain unresolved."
            ),
        },
        "phase11_artifacts": {
            "package_status": package["phase11_status"],
            "final_report_status": final_report["final_report_status"],
            "holdout_gate_status": holdout_gate["phase11_holdout_gate_status"],
            "target_handoff_status": target_handoff["phase11_target_handoff_status"],
            "environment_status": environment["phase11_environment_status"],
            "container_certification_status": container_certification["status"],
            "container_certification_tag": container_certification["tag"],
            "package_claim_count": len(package.get("claim_inventory", [])),
            "final_report_section_count": len(final_report.get("report_sections", [])),
            "final_report_rq_answer_count": len(final_report.get("research_question_answers", [])),
            "environment_lock_package_count": environment["python_lockfile"]["package_count"],
            "environment_non_portable_lock_entry_count": environment["python_lockfile"]["non_portable_entry_count"],
            "reproduction_runner": "scripts/reproduce_phase11_outputs.py",
        },
        "phase10_exact_anchor_ledger": {
            "raw_rows": exact_summary["raw_rows"],
            "ok_rows": exact_summary["ok_rows"],
            "error_rows": exact_summary["error_rows"],
            "missing_rows": exact_summary["missing_rows"],
            "status": exact_summary["phase10_exact_anchor_status"],
            "error_type_counts": exact_summary.get("error_type_counts", {}),
        },
        "final_holdout_policy": {
            "locked": True,
            "execution_allowed": False,
            "performance_inspection_allowed": False,
            "unlock_allowed_by_this_audit": False,
            "status": "locked_unexecuted_uninspected",
        },
        "residual_work": _residual_work(exact_summary),
        "anti_claims": [
            "This closeout audit is not a goal-completion claim.",
            "This closeout audit is not final-holdout execution approval.",
            "Do not report final-holdout performance from this artifact.",
            "Do not claim historical euclidean reproduction; it remains SD-12 Path C.",
            "Do not report exact gaps for capped Phase 10 exact-anchor rows.",
            "Do not describe the Phase 9 selected candidate as a uniform stochastic dominator.",
            "Local reference-PDF substitutes are not claimed byte-identical to the exact requested filenames.",
        ],
        "artifact_checksums": _artifact_checksums(ARTIFACT_PATHS),
        "recommended_commands": [
            "python scripts/build_phase11_container_certification.py --generated-on 2026-06-30 --tag graphopt-phase11-repro:phase11-20260630",
            "python scripts/build_phase11_holdout_unlock_gate.py --generated-on 2026-06-30",
            "python scripts/build_phase11_target_machine_handoff.py --generated-on 2026-06-30",
            "python scripts/reproduce_phase11_outputs.py --generated-on 2026-06-30",
            "python scripts/validate_phase11_reproduction_manifest.py --json",
            "python scripts/build_phase11_closeout_audit.py --generated-on 2026-06-30",
            "python scripts/validate_phase11_environment_snapshot.py --json",
            "python scripts/validate_phase11_container_certification.py --json",
            "python scripts/validate_phase11_holdout_unlock_gate.py --json",
            "python scripts/validate_phase11_target_machine_handoff.py --json",
            "python scripts/validate_phase11_closeout_audit.py --json",
            "python scripts/validate_phase11_final_report.py --json",
            "python scripts/validate_phase11_reproducibility_package.py --json",
            "python scripts/validate_reproducibility_hygiene.py --include-csv --json",
        ],
        "required_phases": [
            {
                "name": "closeout_audit_validation",
                "required": True,
                "minimum_evidence": [
                    "Phase 4/8/9/10 gates validate",
                    "Phase 11 reproducibility package validates",
                    "Phase 11 final technical report validates",
                    "Phase 11 environment snapshot validates",
                    "Phase 11 container build certification validates",
                    "Phase 11 holdout unlock gate validates as locked and unauthorized",
                    "Phase 11 target-machine handoff validates",
                    "Phase 11 reproduction manifest validates after runner execution",
                    "holdout lock and anti-claims are preserved",
                    "residual Phase 11 objective gaps are explicitly recorded",
                ],
            }
        ],
        "report": _display(DEFAULT_REPORT),
        "outputs_after_execution": {
            "protocol": _display(DEFAULT_PROTOCOL),
            "report": _display(DEFAULT_REPORT),
        },
    }
    return model


def render_closeout_report(model: dict[str, Any]) -> str:
    lines = [
        "# Phase 11 Closeout Audit",
        "",
        f"Generated: {model['date']}",
        "",
        "## Scope and Anti-Claims",
        "",
        "This closeout audit records the current validated evidence and the remaining gaps. It is not a "
        "goal-completion claim, and the final holdout remains locked, unexecuted, and uninspected.",
        "",
    ]
    lines.extend(f"- {claim}" for claim in model["anti_claims"])
    lines.extend(
        [
            "",
            "## Source Availability",
            "",
            "| source | status | requested/path | evidence | note |",
            "|---|---|---|---|---|",
        ]
    )
    for name, record in model["source_availability_audit"].items():
        lines.append(
            f"| `{name}` | `{record['status']}` | `{record['requested_path']}` | "
            f"{_source_evidence_cell(record)} | {record['note']} |"
        )
    lines.extend(
        [
            "",
            "## Validated Gate Matrix",
            "",
            "| gate | status | evidence |",
            "|---|---|---|",
        ]
    )
    for name, gate in model["source_gates"].items():
        lines.append(f"| `{name}` | `{gate['completion_status']}` | {gate['evidence']} |")
    lines.extend(
        [
            "",
            "## Phase 11 Objective Audit",
            "",
            "| requirement | status | evidence | remaining gap |",
            "|---|---|---|---|",
        ]
    )
    for item in model["objective_requirement_audit"]:
        evidence = "<br>".join(f"`{entry}`" for entry in item["evidence"])
        lines.append(f"| `{item['requirement_id']}` | `{item['status']}` | {evidence} | {item['remaining_gap']} |")
    lines.extend(
        [
            "",
            "## Final Report Evidence",
            "",
            f"- Phase 11 package status: `{model['phase11_artifacts']['package_status']}`.",
            f"- Phase 11 final report status: `{model['phase11_artifacts']['final_report_status']}`.",
            f"- Phase 11 holdout gate status: `{model['phase11_artifacts']['holdout_gate_status']}`.",
            f"- Phase 11 target-machine handoff status: `{model['phase11_artifacts']['target_handoff_status']}`.",
            f"- Phase 11 environment status: `{model['phase11_artifacts']['environment_status']}`.",
            f"- Phase 11 container certification status: `{model['phase11_artifacts']['container_certification_status']}`.",
            f"- Phase 11 container certification tag: `{model['phase11_artifacts']['container_certification_tag']}`.",
            f"- Package claim count: `{model['phase11_artifacts']['package_claim_count']}`.",
            f"- Final report section count: `{model['phase11_artifacts']['final_report_section_count']}`.",
            f"- Final report RQ answer count: `{model['phase11_artifacts']['final_report_rq_answer_count']}`.",
            f"- Environment lock package count: `{model['phase11_artifacts']['environment_lock_package_count']}`.",
            f"- Environment non-portable lock entries: `{model['phase11_artifacts']['environment_non_portable_lock_entry_count']}`.",
            f"- Phase 11 reproduction runner: `{model['phase11_artifacts']['reproduction_runner']}`.",
            f"- Phase 10 exact-anchor ledger: `{model['phase10_exact_anchor_ledger']['raw_rows']}` rows, "
            f"`{model['phase10_exact_anchor_ledger']['ok_rows']}` certified, "
            f"`{model['phase10_exact_anchor_ledger']['error_rows']}` capped Phase 10 rows, "
            f"`{model['phase10_exact_anchor_ledger']['missing_rows']}` missing.",
            f"- Phase 10 exact-anchor error type counts: "
            f"{_format_error_type_counts(model['phase10_exact_anchor_ledger']['error_type_counts'])}.",
            "",
            "## Holdout Lock",
            "",
            "- Final holdout remains locked.",
            "- Final-holdout execution allowed: `false`.",
            "- Final-holdout performance inspection allowed: `false`.",
            f"- Holdout gate status: `{model['phase11_artifacts']['holdout_gate_status']}`.",
            "- This audit cannot unlock the final holdout.",
            "",
            "## Residual Work",
            "",
        ]
    )
    lines.extend(f"- {item}" for item in model["residual_work"])
    lines.extend(
        [
            "",
            "## Validation Evidence",
            "",
        ]
    )
    lines.extend(f"- `{command}`" for command in model["recommended_commands"])
    lines.extend(
        [
            "",
            "## Closeout Status",
            "",
            f"Closeout status: `{model['phase11_closeout_status']}`.",
            f"Overall goal complete: `{str(model['completion_claim']['overall_goal_complete']).lower()}`.",
            f"Reason: {model['completion_claim']['reason']}",
            "",
        ]
    )
    return "\n".join(lines)


def write_outputs(model: dict[str, Any], report: str, *, protocol_path: Path, report_path: Path) -> None:
    protocol_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")
    with protocol_path.open("w", encoding="utf-8") as handle:
        json.dump(model, handle, indent=2, sort_keys=True)
        handle.write("\n")


def _gate_results() -> dict[str, dict[str, Any]]:
    phase4 = validate_phase4_completion(skip_environment=True, strict_ledger=False)
    phase8 = validate_phase8_freeze(check_code_snapshot=False)
    phase9 = validate_phase9_freeze(check_code_snapshot=False)
    phase10_suite = validate_phase10_suite()
    phase10_exact = validate_phase10_exact_anchors()
    phase11_package = validate_phase11_package()
    phase11_final = validate_phase11_final_report(validate_package_prerequisite=False)
    phase11_environment = validate_phase11_environment_snapshot()
    phase11_container = validate_phase11_container_certification()
    phase11_holdout_gate = validate_phase11_holdout_unlock_gate(validate_prerequisites=False)
    phase11_target_handoff = validate_phase11_target_machine_handoff(validate_prerequisites=False)
    return {
        "phase4_reproduction": _gate_record(
            phase4,
            "phase4_gate_status",
            "`docs/PHASE4_REPRODUCTION_REPORT.md` and Phase 4 validation artifacts",
        ),
        "phase8_nonholdout_freeze": _gate_record(
            phase8,
            "phase8_gate_status",
            "`docs/PHASE8_NONHOLDOUT_REPORT.md` and `phase8_nonholdout_freeze_v1.json`",
        ),
        "phase9_selected_candidate_freeze": _gate_record(
            phase9,
            "phase9_gate_status",
            "`docs/PHASE9_NONHOLDOUT_FREEZE.md` and `phase9_nonholdout_freeze_v1.json`",
        ),
        "phase10_generated_variations": _gate_record(
            phase10_suite,
            "phase10_gate_status",
            "`docs/PHASE10_GENERATED_VARIATIONS.md` and generated variation manifest",
        ),
        "phase10_exact_anchor_ledger": _gate_record(
            phase10_exact,
            "phase10_exact_anchor_status",
            "`docs/PHASE10_EXACT_ANCHORS.md` and exact-anchor raw ledger",
        ),
        "phase11_reproducibility_package": _gate_record(
            phase11_package,
            "phase11_gate_status",
            "`docs/PHASE11_REPRODUCIBILITY_PACKAGE.md` and Phase 11 package protocol",
        ),
        "phase11_final_technical_report": _gate_record(
            phase11_final,
            "phase11_final_report_status",
            "`docs/PHASE11_FINAL_TECHNICAL_REPORT.md` and final-report protocol",
        ),
        "phase11_environment_snapshot": _gate_record(
            phase11_environment,
            "phase11_environment_status",
            "`docs/PHASE11_ENVIRONMENT_SNAPSHOT.md`, `requirements-phase11-lock.txt`, and environment protocol",
        ),
        "phase11_container_build_certification": _gate_record(
            phase11_container,
            "phase11_container_certification_status",
            "`docs/PHASE11_CONTAINER_BUILD_CERTIFICATION.md` and container certification JSON",
        ),
        "phase11_holdout_unlock_gate": _gate_record(
            phase11_holdout_gate,
            "phase11_holdout_gate_status",
            "`docs/PHASE11_HOLDOUT_UNLOCK_GATE.md` and holdout unlock gate protocol",
        ),
        "phase11_target_machine_handoff": _gate_record(
            phase11_target_handoff,
            "phase11_target_handoff_status",
            "`docs/PHASE11_TARGET_MACHINE_HANDOFF.md` and target-machine handoff protocol",
        ),
    }


def _gate_record(result: Any, gate_status_key: str, evidence: str) -> dict[str, Any]:
    return {
        "issue_count": result.issue_count,
        "completion_status": result.summary.get("completion_status"),
        "gate_status": result.summary.get(gate_status_key),
        "evidence": evidence,
    }


def _format_error_type_counts(counts: dict[str, int]) -> str:
    if not counts:
        return "`none`"
    parts = [
        f"`{error_type}`={count}"
        for error_type, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    ]
    return ", ".join(parts)


def _objective_requirement_audit(
    package: dict[str, Any],
    final_report: dict[str, Any],
    holdout_gate: dict[str, Any],
    target_handoff: dict[str, Any],
    environment: dict[str, Any],
    container_certification: dict[str, Any],
    exact_summary: dict[str, Any],
    source_availability: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    readme_status = _readme_quickstart_status()
    runner_exists = (ROOT / ARTIFACT_PATHS["phase11_reproduction_runner"]).exists()
    manifest_validator_exists = (ROOT / ARTIFACT_PATHS["phase11_reproduction_manifest_validator"]).exists()
    reproduction_tools_ready = runner_exists and manifest_validator_exists
    rq_answers = final_report.get("research_question_answers", [])
    rq_ids = [item.get("rq_id") for item in rq_answers if isinstance(item, dict)]
    expected_rq_ids = [f"RQ{index}" for index in range(8)]
    rq_complete = rq_ids == expected_rq_ids
    phase10_complete = exact_summary["error_rows"] == 0 and exact_summary["missing_rows"] == 0
    return [
        {
            "requirement_id": "phase11_reproducibility_package",
            "status": "verified",
            "evidence": [
                "docs/PHASE11_REPRODUCIBILITY_PACKAGE.md",
                "experiments/protocols/phase11_reproducibility_package_v1.json",
                package["phase11_status"],
            ],
            "remaining_gap": "none for the package artifact; broader Phase 11 environment items are audited separately",
        },
        {
            "requirement_id": "phase11_final_technical_report",
            "status": "verified",
            "evidence": [
                "docs/PHASE11_FINAL_TECHNICAL_REPORT.md",
                "experiments/protocols/phase11_final_technical_report_v1.json",
                final_report["final_report_status"],
            ],
            "remaining_gap": "none for the reviewed final-report artifact; final-holdout execution remains separately locked",
        },
        {
            "requirement_id": "phase11_environment_and_versions",
            "status": "verified_residual",
            "evidence": [
                "docs/PHASE11_ENVIRONMENT_SNAPSHOT.md",
                "experiments/protocols/phase11_environment_snapshot_v1.json",
                "docs/PHASE11_CONTAINER_BUILD_CERTIFICATION.md",
                "experiments/runs/phase11_container_build_certification.json",
                "requirements-phase11-lock.txt",
                "containers/phase11-reproducibility/Dockerfile",
                "docs/PHASE11_TARGET_MACHINE_HANDOFF.md",
                "experiments/protocols/phase11_target_machine_handoff_v1.json",
                "containers/glpk-4.55/Dockerfile",
                "Cargo.lock",
                "pyproject.toml",
                f"{environment['python_lockfile']['package_count']} locked Python package lines",
                container_certification["status"],
                target_handoff["phase11_target_handoff_status"],
            ],
            "remaining_gap": (
                "current-host environment snapshot, CPU fingerprint, Python lock snapshot, and Phase 11 container "
                "build/run certification plus target-machine handoff are validated; external target-machine rerun "
                "certification and final-holdout unlock remain future-gated"
            ),
        },
        {
            "requirement_id": "phase11_regenerate_tables_and_figures",
            "status": "verified" if reproduction_tools_ready else "partial",
            "evidence": [
                "scripts/reproduce_phase11_outputs.py",
                "scripts/validate_phase11_reproduction_manifest.py",
                "scripts/build_phase11_reproducibility_package.py",
                "scripts/build_phase11_final_report.py",
                "scripts/build_phase11_holdout_unlock_gate.py",
                "scripts/build_phase11_target_machine_handoff.py",
                "scripts/build_phase11_closeout_audit.py",
            ],
            "remaining_gap": (
                "none for declared Phase 11 Markdown table regeneration; no Phase 11 figure artifacts are declared "
                "in the current report package"
                if reproduction_tools_ready
                else "no validated all-in-one Phase 11 regeneration runner and manifest validator are present"
            ),
        },
        {
            "requirement_id": "phase11_readme_quickstart",
            "status": readme_status["status"],
            "evidence": readme_status["evidence"],
            "remaining_gap": readme_status["remaining_gap"],
        },
        {
            "requirement_id": "phase11_rq0_rq7_reporting",
            "status": "verified" if rq_complete else "partial",
            "evidence": [
                "docs/PHASE11_FINAL_TECHNICAL_REPORT.md",
                "experiments/protocols/phase11_final_technical_report_v1.json",
                f"{len(rq_answers)} RQ answers",
            ],
            "remaining_gap": (
                "none for the explicit RQ0-RQ7 answer map; final-holdout results remain locked and unreported"
                if rq_complete
                else "the final report covers the evidence themes but does not yet include an explicit RQ0-RQ7 answer map"
            ),
        },
        {
            "requirement_id": "source_provenance_inputs",
            "status": "verified_residual",
            "evidence": [
                FALLBACK_PROJECT_SPEC,
                NAMED_TASK_FALLBACK_PROJECT_SPEC,
                LOCAL_PDF_TEMA11,
                LOCAL_PDF_MAIN_REVISED,
                EXTRACTED_PAPER_TEXT,
                "SD-13",
                source_availability["fallback_project_spec"]["source_mode"],
                source_availability["requested_pdf_tema11_3"]["status"],
                source_availability["requested_pdf_main_revised_1"]["status"],
            ],
            "remaining_gap": (
                "project-local spec and local PDF/text evidence are present and used, but the exact named task "
                f"fallback spec `{NAMED_TASK_FALLBACK_PROJECT_SPEC}` and exact requested PDF filenames "
                f"`{REQUESTED_PDF_TEMA11}` and `{REQUESTED_PDF_MAIN_REVISED}` remain absent; local substitutes "
                "are not byte-identical proof for SD-13 provenance"
            ),
        },
        {
            "requirement_id": "final_holdout_lock",
            "status": "verified_locked",
            "evidence": [
                "experiments/configs/phase8_instance_split_manifest_v1.json",
                "experiments/configs/phase9_nonholdout_freeze_v1.json",
                "experiments/protocols/phase11_final_technical_report_v1.json",
                "experiments/protocols/phase11_holdout_unlock_gate_v1.json",
                "docs/PHASE11_HOLDOUT_UNLOCK_GATE.md",
                holdout_gate["phase11_holdout_gate_status"],
            ],
            "remaining_gap": "requires explicit authorization before any final-holdout execution",
        },
        {
            "requirement_id": "phase10_capped_exact_rows",
            "status": "verified" if phase10_complete else "verified_residual",
            "evidence": [
                "docs/PHASE10_EXACT_ANCHORS.md",
                "experiments/runs/phase10_exact_anchor_summary.json",
                f"{exact_summary['error_rows']} capped rows",
            ],
            "remaining_gap": (
                "none; no capped or missing Phase 10 tiny/small exact-anchor rows remain"
                if phase10_complete
                else "optional exact-solver/cap revisit only; capped rows are not exact-gap anchors"
            ),
        },
    ]


def _residual_work(exact_summary: dict[str, Any]) -> list[str]:
    items: list[str] = []
    if exact_summary["error_rows"] or exact_summary["missing_rows"]:
        items.append(
            f"Optional: revisit the {exact_summary['error_rows']} capped Phase 10 small_certified rows "
            "with a larger exact-DP cap or improved exact solver."
        )
    else:
        items.append("No Phase 10 tiny/small exact-anchor capped-row revisit remains; the current ledger is complete.")
    items.extend(
        [
            "Before any future final-holdout run: provide an explicit authorization artifact and rebuild the holdout unlock gate.",
            "Before replacing the current non-unlocking gate: validate the authorization artifact with `python scripts/validate_phase11_holdout_authorization_artifact.py --json`.",
            "Before claiming external target-machine certification: validate the certificate artifact with `python scripts/validate_phase11_target_machine_certification_artifact.py --json`.",
            f"Before claiming exact reference-PDF provenance: provide files named `{REQUESTED_PDF_TEMA11}` and `{REQUESTED_PDF_MAIN_REVISED}`, or document and validate byte-equivalence to the local substitutes under SD-13.",
            "Before any future final-holdout run: replace this non-unlocking gate with an approved unlock gate after code/config/metric/seed/split freeze.",
        ]
    )
    return items


def _readme_quickstart_status() -> dict[str, Any]:
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    required_tokens = [
        "Phase 11 Closeout Quickstart",
        "python scripts/build_phase11_container_certification.py --generated-on 2026-06-30 --tag graphopt-phase11-repro:phase11-20260630",
        "python scripts/build_phase11_holdout_unlock_gate.py --generated-on 2026-06-30",
        "python scripts/build_phase11_target_machine_handoff.py --generated-on 2026-06-30",
        "python scripts/reproduce_phase11_outputs.py --generated-on 2026-06-30",
        "python scripts/validate_phase11_reproduction_manifest.py --json",
        "python scripts/validate_phase11_holdout_unlock_gate.py --json",
        "python scripts/validate_phase11_target_machine_handoff.py --json",
        "python scripts/validate_phase11_closeout_audit.py --json",
        "python scripts/validate_reproducibility_hygiene.py --include-csv --json",
        "python scripts/validate_phase11_holdout_authorization_artifact.py --json",
        "python scripts/validate_phase11_target_machine_certification_artifact.py --json",
    ]
    if all(token in text for token in required_tokens):
        return {
            "status": "verified",
            "evidence": ["README.md", "Phase 11 Closeout Quickstart"],
            "remaining_gap": "none for closeout quickstart; full final-holdout reproduction remains locked",
        }
    return {
        "status": "partial",
        "evidence": ["README.md"],
        "remaining_gap": "README has general quick checks but no validated Phase 11 closeout quickstart section",
    }


def _status_counts(items: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in items:
        status = str(item["status"])
        counts[status] = counts.get(status, 0) + 1
    return counts


def _artifact_checksums(paths: dict[str, str]) -> dict[str, dict[str, Any]]:
    checksums: dict[str, dict[str, Any]] = {}
    for name, relative in paths.items():
        path = ROOT / relative
        checksums[name] = {
            "path": relative,
            "exists": path.exists(),
            "sha256": _sha256_file(path) if path.exists() else None,
        }
    return checksums


def _source_availability_audit() -> dict[str, dict[str, Any]]:
    spec_provenance = validate_project_spec_provenance().summary
    return {
        "preferred_project_spec": {
            "requested_path": PREFERRED_PROJECT_SPEC,
            "status": "missing_allowed_by_fallback",
            "exists": (ROOT / PREFERRED_PROJECT_SPEC).exists(),
            "used_for_current_audit": False,
            "fallback_path": FALLBACK_PROJECT_SPEC,
            "fallback_exists": (ROOT / FALLBACK_PROJECT_SPEC).exists(),
            "named_task_fallback_path": NAMED_TASK_FALLBACK_PROJECT_SPEC,
            "named_task_fallback_exists": (ROOT / NAMED_TASK_FALLBACK_PROJECT_SPEC).exists(),
            "provenance_risk": False,
            "blocks_full_goal_completion": False,
            "note": (
                "preferred docs path is absent; the project-local spec copy is used while the named task "
                "fallback path is also absent"
            ),
        },
        "named_task_fallback_project_spec": {
            "requested_path": NAMED_TASK_FALLBACK_PROJECT_SPEC,
            "status": "missing_project_local_copy_used",
            "exists": (ROOT / NAMED_TASK_FALLBACK_PROJECT_SPEC).exists(),
            "used_for_current_audit": False,
            "project_local_path": FALLBACK_PROJECT_SPEC,
            "project_local_exists": (ROOT / FALLBACK_PROJECT_SPEC).exists(),
            "provenance_risk": True,
            "blocks_full_goal_completion": False,
            "note": "exact named task fallback is absent; project-local spec copy remains present and used",
        },
        "fallback_project_spec": {
            "requested_path": FALLBACK_PROJECT_SPEC,
            "status": "present_used",
            "exists": (ROOT / FALLBACK_PROJECT_SPEC).exists(),
            "used_for_current_audit": True,
            "sha256": _sha256_file(ROOT / FALLBACK_PROJECT_SPEC) if (ROOT / FALLBACK_PROJECT_SPEC).exists() else None,
            "source_mode": spec_provenance["source_mode"],
            "provenance_residuals": spec_provenance["provenance_residuals"],
            "provenance_risk": False,
            "blocks_full_goal_completion": False,
            "note": "project-local fallback specification used by audits and reports",
        },
        "requested_pdf_tema11_3": _reference_pdf_record(
            requested_filename=REQUESTED_PDF_TEMA11,
            local_substitute=LOCAL_PDF_TEMA11,
            note="exact requested filename is absent; local Tema11 source PDF is documented as a substitute",
        ),
        "requested_pdf_main_revised_1": _reference_pdf_record(
            requested_filename=REQUESTED_PDF_MAIN_REVISED,
            local_substitute=LOCAL_PDF_MAIN_REVISED,
            note="exact requested filename is absent; local main_revised PDF is documented as a substitute",
        ),
        "extracted_paper_text": {
            "requested_path": EXTRACTED_PAPER_TEXT,
            "status": "present_used",
            "exists": (ROOT / EXTRACTED_PAPER_TEXT).exists(),
            "used_for_current_audit": True,
            "sha256": _sha256_file(ROOT / EXTRACTED_PAPER_TEXT) if (ROOT / EXTRACTED_PAPER_TEXT).exists() else None,
            "provenance_risk": False,
            "blocks_full_goal_completion": False,
            "note": "extracted paper text used for model-audit and table-extraction evidence",
        },
    }


def _reference_pdf_record(*, requested_filename: str, local_substitute: str, note: str) -> dict[str, Any]:
    exact_matches = _find_paths_named(requested_filename)
    local_path = ROOT / local_substitute
    return {
        "requested_path": requested_filename,
        "status": "present_exact_filename" if exact_matches else "exact_filename_missing_local_substitute_present",
        "exact_name_matches": [_display(path) for path in exact_matches],
        "local_substitute_path": local_substitute,
        "local_substitute_exists": local_path.exists(),
        "local_substitute_sha256": _sha256_file(local_path) if local_path.exists() else None,
        "used_for_current_audit": local_path.exists(),
        "provenance_risk": not bool(exact_matches),
        "blocks_full_goal_completion": not bool(exact_matches),
        "semantic_decision": "SD-13",
        "note": note,
    }


def _source_evidence_cell(record: dict[str, Any]) -> str:
    values: list[str] = []
    if "exists" in record:
        values.append(f"`exists={str(record['exists']).lower()}`")
    if "fallback_path" in record:
        values.append(f"`fallback={record['fallback_path']}`")
    if "named_task_fallback_path" in record:
        values.append(f"`named_fallback={record['named_task_fallback_path']}`")
        values.append(f"`named_fallback_exists={str(record['named_task_fallback_exists']).lower()}`")
    if "project_local_path" in record:
        values.append(f"`project_local={record['project_local_path']}`")
        values.append(f"`project_local_exists={str(record['project_local_exists']).lower()}`")
    if "source_mode" in record:
        values.append(f"`source_mode={record['source_mode']}`")
    if "provenance_residuals" in record:
        values.append(f"`provenance_residuals={len(record['provenance_residuals'])}`")
    if "local_substitute_path" in record:
        values.append(f"`local_substitute={record['local_substitute_path']}`")
        values.append(f"`local_substitute_exists={str(record['local_substitute_exists']).lower()}`")
    if "exact_name_matches" in record:
        values.append(f"`exact_name_matches={len(record['exact_name_matches'])}`")
    if record.get("semantic_decision"):
        values.append(f"`{record['semantic_decision']}`")
    return "<br>".join(values)


def _find_paths_named(filename: str) -> list[Path]:
    ignored_parts = {".git", ".venv", "__pycache__"}
    matches = []
    for path in ROOT.rglob(filename):
        if any(part in ignored_parts for part in path.parts):
            continue
        matches.append(path)
    return sorted(matches)


def _read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{_display(path)} must contain a JSON object")
    return data


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_json_payload(payload: dict[str, Any]) -> str:
    clone = dict(payload)
    clone.pop("phase11_closeout_sha256_without_self", None)
    serialized = json.dumps(clone, sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


def _sha256_text(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generated-on", default=None)
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
