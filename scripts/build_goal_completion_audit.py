#!/usr/bin/env python3
"""Build a whole-objective completion audit without unlocking the final holdout."""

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
from validate_phase5_completion import validate_completion as validate_phase5_completion  # noqa: E402
from validate_phase6_completion import validate_completion as validate_phase6_completion  # noqa: E402
from validate_phase7_completion import validate_completion as validate_phase7_completion  # noqa: E402
from validate_phase8_benchmark_protocols import validate_protocol as validate_phase8_protocol  # noqa: E402
from validate_phase8_nonholdout_freeze import validate_freeze as validate_phase8_freeze  # noqa: E402
from validate_phase9_readiness import validate_phase9_readiness  # noqa: E402
from validate_phase9_nonholdout_freeze import validate_freeze as validate_phase9_freeze  # noqa: E402
from validate_phase10_variation_suite import validate_phase10_suite  # noqa: E402
from validate_phase10_exact_anchors import validate_phase10_exact_anchors  # noqa: E402
from validate_phase11_closeout_audit import validate_phase11_closeout_audit  # noqa: E402
from validate_phase11_holdout_authorization_artifact import (  # noqa: E402
    validate_phase11_holdout_authorization_artifact,
)
from validate_phase11_holdout_unlock_gate import validate_phase11_holdout_unlock_gate  # noqa: E402
from validate_phase11_reproduction_manifest import validate_phase11_reproduction_manifest  # noqa: E402
from validate_phase11_target_machine_certification_artifact import (  # noqa: E402
    validate_phase11_target_machine_certification_artifact,
)
from validate_phase11_target_machine_handoff import validate_phase11_target_machine_handoff  # noqa: E402
from validate_project_spec_provenance import validate_project_spec_provenance  # noqa: E402
from validate_reference_pdf_provenance import validate_reference_pdf_provenance  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "goal_completion_audit_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "GOAL_COMPLETION_AUDIT.md"
PROTOCOL_LABEL = "goal_completion_audit_v1"
GOAL_COMPLETION_AUDIT_STATUS = "goal_completion_audit_validated_future_gated"
HOLDOUT_AUTHORIZATION_ARTIFACT = "experiments/configs/phase11_final_holdout_unlock_authorization.json"
HOLDOUT_AUTHORIZATION_DRAFT_ARTIFACT = "experiments/configs/phase11_final_holdout_unlock_authorization.DRAFT.json"
TARGET_MACHINE_CERTIFICATION_ARTIFACT = "experiments/runs/phase11_target_machine_certification.json"
PREFERRED_PROJECT_SPEC = "docs/PROJECT_SPEC_CARS.md"
NAMED_TASK_FALLBACK_PROJECT_SPEC = "ESPECIFICACAO_PROJETO_CARS.md"
FALLBACK_PROJECT_SPEC = "PROJECT_SPEC_CARS.md"
REQUESTED_PDF_TEMA11 = "Tema11-3.pdf"
REQUESTED_PDF_MAIN_REVISED = "main_revised-1.pdf"
LOCAL_PDF_TEMA11 = "paper/source/Tema11-1---87f1b3c3-7173-4d5b-9bf2-8fdfe3ec5a74.pdf"
LOCAL_PDF_MAIN_REVISED = "paper/sbc_cars_report/main_revised.pdf"
EXTRACTED_PAPER_TEXT = "paper/extracted/paper.txt"

REQUIRED_PHASE_IDS = {
    "phase0_formal_audit",
    "phase1_data",
    "phase2_semantic_core_oracles",
    "phase3_glpk",
    "phase4_reproduction",
    "phase5_memetic",
    "phase6_grasp_ils",
    "phase7_additional_algorithms",
    "phase8_benchmark_statistics",
    "phase9_iterative_improvement",
    "phase10_instances_variations",
    "phase11_reproducibility_report",
}
REQUIRED_PRINCIPLE_IDS = {
    "semantic_profile_separation",
    "published_values_not_certified_optima",
    "no_fabrication",
    "no_optimality_without_certificate",
    "final_holdout_non_tuning",
    "raw_results_preserved",
}
REQUIRED_REPORT_SECTIONS = [
    "Scope and Anti-Claims",
    "Source Availability",
    "Completion Blockers",
    "Mandatory Principles Audit",
    "Phase Completion Audit",
    "Source Gates",
    "Holdout and External Certification",
    "Future Evidence Readiness",
    "Recommended Commands",
    "Completion Status",
]

ARTIFACT_PATHS = {
    "readme": "README.md",
    "goal_objective": "docs/GOAL_OBJECTIVE.md",
    "project_spec_fallback": FALLBACK_PROJECT_SPEC,
    "reference_pdf_tema11_local": LOCAL_PDF_TEMA11,
    "reference_pdf_main_revised_local": LOCAL_PDF_MAIN_REVISED,
    "paper_extracted_text": EXTRACTED_PAPER_TEXT,
    "implementation_plan": "docs/IMPLEMENTATION_PLAN.md",
    "model_audit": "docs/MODEL_AUDIT.md",
    "semantic_decisions": "docs/SEMANTIC_DECISIONS.md",
    "sd12_resolution": "docs/SD12_EUCLIDEAN_RESOLUTION.md",
    "synthetic_euclidean_report": "docs/SYNTHETIC_EUCLIDEAN_VARIANT.md",
    "phase4_report": "docs/PHASE4_REPRODUCTION_REPORT.md",
    "phase7_source_review": "docs/PHASE7_SOURCE_REVIEW.md",
    "phase7_2018_source_audit": "docs/PHASE7_RVND_VNS_ILS_2018_SOURCE_AUDIT.md",
    "phase8_protocol_report": "docs/PHASE8_BENCHMARK_PROTOCOLS.md",
    "phase8_nonholdout_report": "docs/PHASE8_NONHOLDOUT_REPORT.md",
    "phase9_improvement_report": "docs/PHASE9_ITERATIVE_IMPROVEMENT.md",
    "phase9_freeze_report": "docs/PHASE9_NONHOLDOUT_FREEZE.md",
    "phase10_variation_report": "docs/PHASE10_GENERATED_VARIATIONS.md",
    "phase10_exact_anchor_report": "docs/PHASE10_EXACT_ANCHORS.md",
    "phase11_package_report": "docs/PHASE11_REPRODUCIBILITY_PACKAGE.md",
    "phase11_final_report": "docs/PHASE11_FINAL_TECHNICAL_REPORT.md",
    "phase11_environment_report": "docs/PHASE11_ENVIRONMENT_SNAPSHOT.md",
    "phase11_container_report": "docs/PHASE11_CONTAINER_BUILD_CERTIFICATION.md",
    "phase11_holdout_gate_report": "docs/PHASE11_HOLDOUT_UNLOCK_GATE.md",
    "phase11_target_handoff_report": "docs/PHASE11_TARGET_MACHINE_HANDOFF.md",
    "phase11_closeout_report": "docs/PHASE11_CLOSEOUT_AUDIT.md",
    "parser": "src/graph_optimization/parser.py",
    "semantic_core": "src/graph_optimization/cars.py",
    "exact_oracles": "src/graph_optimization/exact.py",
    "memetic": "src/graph_optimization/memetic.py",
    "grasp_vnd": "src/graph_optimization/grasp_vnd.py",
    "ils": "src/graph_optimization/ils.py",
    "variants": "src/graph_optimization/variants.py",
    "raw_zip": "data/raw/Instancias-CaRS.zip",
    "download_manifest": "data/manifests/downloads.csv",
    "historical_instance_manifest": "data/manifests/historical_58_instances.csv",
    "instance_inventory": "data/processed/instance_inventory.csv",
    "instance_profile": "data/processed/instance_profile.csv",
    "published_results": "data/published/sbpo2025_results.csv",
    "literature_true_optima": "data/published/literature_true_optima.csv",
    "phase5_reference_optima": "data/processed/phase5_corrected_reference_optima.csv",
    "paper_literal_model": "models/glpk/paper_literal.mod",
    "corrected_glpk_model": "models/glpk/corrected_position_segment.mod",
    "phase8_split_manifest": "experiments/configs/phase8_instance_split_manifest_v1.json",
    "phase8_config_manifest": "experiments/configs/phase8_config_manifest_v1.json",
    "phase9_freeze": "experiments/configs/phase9_nonholdout_freeze_v1.json",
    "phase10_variation_protocol": "experiments/protocols/phase10_generated_variation_suite_v1.json",
    "phase10_exact_protocol": "experiments/protocols/phase10_exact_anchor_execution_v1.json",
    "phase10_exact_summary": "experiments/runs/phase10_exact_anchor_summary.json",
    "phase10_exact_results": "experiments/runs/phase10_exact_anchor_results.csv",
    "phase11_package_protocol": "experiments/protocols/phase11_reproducibility_package_v1.json",
    "phase11_final_protocol": "experiments/protocols/phase11_final_technical_report_v1.json",
    "phase11_environment_protocol": "experiments/protocols/phase11_environment_snapshot_v1.json",
    "phase11_container_certification": "experiments/runs/phase11_container_build_certification.json",
    "phase11_holdout_gate_protocol": "experiments/protocols/phase11_holdout_unlock_gate_v1.json",
    "phase11_target_handoff_protocol": "experiments/protocols/phase11_target_machine_handoff_v1.json",
    "phase11_closeout_protocol": "experiments/protocols/phase11_closeout_audit_v1.json",
    "phase11_reproduction_manifest": "experiments/runs/phase11_reproduction_manifest.json",
    "phase11_python_lock": "requirements-phase11-lock.txt",
    "phase11_container_dockerfile": "containers/phase11-reproducibility/Dockerfile",
    "fetcher": "scripts/fetch_carslib.py",
    "normalizer": "scripts/normalize_instances.py",
    "inventory_builder": "scripts/build_instance_inventory.py",
    "profile_builder": "scripts/build_instance_profile.py",
    "phase11_reproduction_runner": "scripts/reproduce_phase11_outputs.py",
    "holdout_authorization_validator": "scripts/validate_phase11_holdout_authorization_artifact.py",
    "target_machine_certificate_validator": "scripts/validate_phase11_target_machine_certification_artifact.py",
    "project_spec_provenance_validator": "scripts/validate_project_spec_provenance.py",
    "reference_pdf_provenance_validator": "scripts/validate_reference_pdf_provenance.py",
    "future_artifact_template_builder": "scripts/build_phase11_future_artifact_templates.py",
    "holdout_authorization_template": "docs/templates/phase11_final_holdout_unlock_authorization.template.json",
    "target_machine_certificate_template": "docs/templates/phase11_target_machine_certification.template.json",
    "goal_audit_builder": "scripts/build_goal_completion_audit.py",
    "goal_audit_validator": "scripts/validate_goal_completion_audit.py",
    "goal_audit_tests": "tests/test_goal_completion_audit.py",
    "project_spec_provenance_tests": "tests/test_project_spec_provenance_validator.py",
    "reference_pdf_provenance_tests": "tests/test_reference_pdf_provenance_validator.py",
}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    model = build_goal_audit_model(generated_on=args.generated_on)
    report = render_goal_audit_report(model)
    model["report_sha256"] = _sha256_text(report)
    model["goal_completion_audit_sha256_without_self"] = _sha256_json_payload(model)
    if args.json:
        print(json.dumps(model, indent=2, sort_keys=True))
    if args.dry_run:
        return 0
    write_outputs(model, report, protocol_path=Path(args.protocol), report_path=Path(args.report))
    print(f"wrote {_display(Path(args.protocol))}")
    print(f"wrote {_display(Path(args.report))}")
    return 0


def build_goal_audit_model(*, generated_on: str | None = None) -> dict[str, Any]:
    source_gates = _gate_results()
    failed = [name for name, gate in source_gates.items() if gate["issue_count"]]
    if failed:
        raise RuntimeError(f"Goal completion audit requires passing source gates; failed: {', '.join(failed)}")

    closeout = _read_json(ROOT / ARTIFACT_PATHS["phase11_closeout_protocol"])
    holdout_gate = _read_json(ROOT / ARTIFACT_PATHS["phase11_holdout_gate_protocol"])
    target_handoff = _read_json(ROOT / ARTIFACT_PATHS["phase11_target_handoff_protocol"])
    reproduction_manifest = _read_json(ROOT / ARTIFACT_PATHS["phase11_reproduction_manifest"])
    exact_summary = _read_json(ROOT / ARTIFACT_PATHS["phase10_exact_summary"])
    source_availability = _source_availability_audit()
    blockers = _completion_blockers(source_availability)
    future_evidence_readiness = _future_evidence_readiness()
    phase_audit = _phase_audit(source_gates, closeout, holdout_gate, target_handoff, exact_summary)
    principles = _principles_audit(holdout_gate)
    model: dict[str, Any] = {
        "schema_version": "goal_completion_audit_v1",
        "protocol_label": PROTOCOL_LABEL,
        "date": generated_on or date.today().isoformat(),
        "status": "executed",
        "goal_completion_audit_status": GOAL_COMPLETION_AUDIT_STATUS,
        "purpose": (
            "Map the canonical CaRS reproduction and extension objective to current validated evidence, "
            "future-gated items, and explicit anti-claims without executing or inspecting the final holdout."
        ),
        "validation_track": {
            "primary_track": "whole_goal_completion_audit_from_validated_phase_gates",
            "instance_class": "historical_noneuclidean_plus_synthetic_euclidean_and_generated_variations",
            "holdout_status": "locked_unexecuted_uninspected",
        },
        "work_units_kind": "research_hypothesis_rows",
        "evidence_label": "validated_compatibility",
        "canonical_goal": "docs/GOAL_OBJECTIVE.md",
        "claim_scope": "whole-objective audit only; no final-holdout execution, inspection, or performance claim",
        "source_availability_audit": source_availability,
        "source_gates": source_gates,
        "mandatory_principles_audit": principles,
        "phase_audit": phase_audit,
        "principle_status_counts": _status_counts(principles),
        "phase_status_counts": _status_counts(phase_audit),
        "completion_blockers": blockers,
        "future_evidence_readiness": future_evidence_readiness,
        "completion_claim": {
            "overall_goal_complete": False,
            "reason": (
                "The reproducibility closeout is validated, but the full project goal is not complete because "
                "final-holdout execution requires an explicit authorization artifact and external target-machine "
                "rerun certification remains absent, and exact requested reference PDF filenames remain "
                "unresolved under SD-13."
            ),
            "blocking_artifacts": [item["path"] for item in blockers],
        },
        "final_holdout_policy": {
            "locked": True,
            "execution_allowed": False,
            "performance_inspection_allowed": False,
            "unlock_allowed_by_this_audit": False,
            "unlock_authorized": False,
            "status": holdout_gate["final_holdout_policy"]["status"],
            "gate_status": holdout_gate["phase11_holdout_gate_status"],
        },
        "external_target_machine_policy": {
            "external_target_machine_certified": False,
            "external_target_machine_rerun_performed": False,
            "certificate_path": TARGET_MACHINE_CERTIFICATION_ARTIFACT,
            "handoff_status": target_handoff["phase11_target_handoff_status"],
        },
        "phase11_closeout": {
            "phase11_closeout_status": closeout["phase11_closeout_status"],
            "overall_goal_complete": closeout["completion_claim"]["overall_goal_complete"],
            "source_gate_count": len(closeout.get("source_gates", {})),
        },
        "phase11_reproduction_manifest": {
            "artifact_checksum_count": len(reproduction_manifest.get("artifact_checksums", {})),
            "command_result_count": len(reproduction_manifest.get("command_results", [])),
            "final_holdout_policy": reproduction_manifest.get("final_holdout_policy", {}),
        },
        "phase10_exact_anchor_ledger": {
            "raw_rows": exact_summary["raw_rows"],
            "ok_rows": exact_summary["ok_rows"],
            "error_rows": exact_summary["error_rows"],
            "missing_rows": exact_summary["missing_rows"],
            "status": exact_summary["phase10_exact_anchor_status"],
        },
        "anti_claims": [
            "This is not a final-holdout performance claim.",
            "This audit does not authorize, execute, inspect, or unlock the final holdout.",
            "This audit does not claim the full project goal is complete.",
            "Historical euclidean reproduction remains excluded under SD-12 Path C.",
            "The project-local spec copy is not claimed byte-identical to absent requested spec paths.",
            "Local reference-PDF substitutes are not claimed byte-identical to the exact requested filenames.",
            "Published article values are not treated as certified optima unless backed by solver OPTIMAL status or exact proof.",
            "External target-machine certification is not claimed from a local handoff artifact.",
        ],
        "artifact_checksums": _artifact_checksums(ARTIFACT_PATHS),
        "recommended_commands": [
            "python scripts/build_goal_completion_audit.py --generated-on 2026-06-30",
            "python scripts/validate_goal_completion_audit.py --json",
            "python scripts/validate_phase11_closeout_audit.py --json",
            "python scripts/validate_phase11_holdout_unlock_gate.py --json",
            "python scripts/validate_phase11_target_machine_handoff.py --json",
            "python scripts/validate_phase11_reproduction_manifest.py --json",
            "python scripts/validate_phase11_holdout_authorization_artifact.py --json",
            "python scripts/validate_phase11_target_machine_certification_artifact.py --json",
            "python scripts/validate_project_spec_provenance.py --json",
            "python scripts/validate_reference_pdf_provenance.py --json",
            "python scripts/validate_reproducibility_hygiene.py --include-csv --json",
        ],
        "outputs_after_execution": {
            "protocol": _display(DEFAULT_PROTOCOL),
            "report": _display(DEFAULT_REPORT),
        },
        "report": _display(DEFAULT_REPORT),
    }
    return model


def render_goal_audit_report(model: dict[str, Any]) -> str:
    lines = [
        "# Goal Completion Audit",
        "",
        f"Generated: {model['date']}",
        "",
        "## Scope and Anti-Claims",
        "",
        "This audit maps the canonical CaRS objective to current evidence. It is not a final-holdout "
        "performance claim, and the final holdout remains locked, unexecuted, and uninspected.",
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
        evidence = _source_evidence_cell(record)
        lines.append(
            f"| `{name}` | `{record['status']}` | `{record['requested_path']}` | "
            f"{evidence} | {record['note']} |"
        )
    lines.extend(
        [
            "",
            "## Completion Blockers",
            "",
            "| blocker | status | path | reason |",
            "|---|---|---|---|",
        ]
    )
    for blocker in model["completion_blockers"]:
        lines.append(
            f"| `{blocker['blocker_id']}` | `{blocker['status']}` | "
            f"`{blocker['path']}` | {blocker['reason']} |"
        )
    lines.extend(
        [
            "",
            "## Mandatory Principles Audit",
            "",
            "| principle | status | evidence | note |",
            "|---|---|---|---|",
        ]
    )
    for item in model["mandatory_principles_audit"]:
        evidence = "<br>".join(f"`{entry}`" for entry in item["evidence"])
        lines.append(f"| `{item['principle_id']}` | `{item['status']}` | {evidence} | {item['note']} |")
    lines.extend(
        [
            "",
            "## Phase Completion Audit",
            "",
            "| phase | status | evidence | remaining gap |",
            "|---|---|---|---|",
        ]
    )
    for item in model["phase_audit"]:
        evidence = "<br>".join(f"`{entry}`" for entry in item["evidence"])
        lines.append(f"| `{item['phase_id']}` | `{item['status']}` | {evidence} | {item['remaining_gap']} |")
    lines.extend(
        [
            "",
            "## Source Gates",
            "",
            "| gate | completion | status | evidence |",
            "|---|---|---|---|",
        ]
    )
    for name, gate in model["source_gates"].items():
        lines.append(
            f"| `{name}` | `{gate['completion_status']}` | `{gate['gate_status']}` | {gate['evidence']} |"
        )
    lines.extend(
        [
            "",
            "## Holdout and External Certification",
            "",
            f"- Holdout gate status: `{model['final_holdout_policy']['gate_status']}`.",
            "- Final-holdout execution allowed: `false`.",
            "- Final-holdout performance inspection allowed: `false`.",
            f"- External target-machine handoff status: `{model['external_target_machine_policy']['handoff_status']}`.",
            "- External target-machine certification remains absent.",
            f"- Missing authorization artifact: `{HOLDOUT_AUTHORIZATION_ARTIFACT}`.",
            f"- Missing target-machine certificate: `{TARGET_MACHINE_CERTIFICATION_ARTIFACT}`.",
            f"- Phase 11 closeout status: `{model['phase11_closeout']['phase11_closeout_status']}`.",
            f"- Phase 11 reproduction manifest checksum artifacts: "
            f"`{model['phase11_reproduction_manifest']['artifact_checksum_count']}`.",
            "",
            "## Future Evidence Readiness",
            "",
            "| evidence | role | artifact | completion | issues | valid for completion | safety flags |",
            "|---|---|---|---|---:|---|---|",
        ]
    )
    for name, record in model["future_evidence_readiness"].items():
        lines.append(
            f"| `{name}` | `{record['evidence_role']}` | `{record['artifact']}` | "
            f"`{record['completion_status']}` | `{record['issue_count']}` | "
            f"`{str(record['valid_for_completion']).lower()}` | {_future_safety_flags(record)} |"
        )
    lines.extend(
        [
            "",
            "## Recommended Commands",
            "",
        ]
    )
    lines.extend(f"- `{command}`" for command in model["recommended_commands"])
    lines.extend(
        [
            "",
            "## Completion Status",
            "",
            f"Goal audit status: `{model['goal_completion_audit_status']}`.",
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
    phase5 = validate_phase5_completion()
    phase6 = validate_phase6_completion()
    phase7 = validate_phase7_completion()
    phase8_protocol = validate_phase8_protocol()
    phase8_freeze = validate_phase8_freeze(check_code_snapshot=False)
    phase9_readiness = validate_phase9_readiness()
    phase9_freeze = validate_phase9_freeze(check_code_snapshot=False)
    phase10_suite = validate_phase10_suite()
    phase10_exact = validate_phase10_exact_anchors()
    phase11_manifest = validate_phase11_reproduction_manifest()
    phase11_closeout = validate_phase11_closeout_audit()
    phase11_holdout_gate = validate_phase11_holdout_unlock_gate(validate_prerequisites=False)
    phase11_target_handoff = validate_phase11_target_machine_handoff(validate_prerequisites=False)
    return {
        "phase4_reproduction": _gate_record(
            phase4,
            "phase4_gate_status",
            "`docs/PHASE4_REPRODUCTION_REPORT.md` and Phase 4 validator",
        ),
        "phase5_memetic": _gate_record(phase5, "phase5_gate_status", "`scripts/validate_phase5_completion.py`"),
        "phase6_grasp_ils": _gate_record(phase6, "phase6_gate_status", "`scripts/validate_phase6_completion.py`"),
        "phase7_additional_algorithms": _gate_record(
            phase7,
            "phase7_smoke_gate_status",
            "`scripts/validate_phase7_completion.py`",
        ),
        "phase8_benchmark_protocols": _gate_record(
            phase8_protocol,
            "phase8_gate_status",
            "`docs/PHASE8_BENCHMARK_PROTOCOLS.md` and Phase 8 manifests",
        ),
        "phase8_nonholdout_freeze": _gate_record(
            phase8_freeze,
            "phase8_gate_status",
            "`docs/PHASE8_NONHOLDOUT_REPORT.md` and non-holdout freeze",
        ),
        "phase9_train_validation_readiness": _gate_record(
            phase9_readiness,
            "phase9_gate_status",
            "`docs/PHASE9_ITERATIVE_IMPROVEMENT.md` and train/validation analysis",
        ),
        "phase9_selected_candidate_freeze": _gate_record(
            phase9_freeze,
            "phase9_gate_status",
            "`docs/PHASE9_NONHOLDOUT_FREEZE.md` and selected-candidate freeze",
        ),
        "phase10_generated_variations": _gate_record(
            phase10_suite,
            "phase10_gate_status",
            "`docs/PHASE10_GENERATED_VARIATIONS.md` and variation manifest",
        ),
        "phase10_exact_anchor_ledger": _gate_record(
            phase10_exact,
            "phase10_exact_anchor_status",
            "`docs/PHASE10_EXACT_ANCHORS.md` and exact-anchor ledger",
        ),
        "phase11_reproduction_manifest": _gate_record(
            phase11_manifest,
            "completion_status",
            "`experiments/runs/phase11_reproduction_manifest.json`",
        ),
        "phase11_closeout_audit": _gate_record(
            phase11_closeout,
            "phase11_closeout_status",
            "`docs/PHASE11_CLOSEOUT_AUDIT.md` and closeout protocol",
        ),
        "phase11_holdout_unlock_gate": _gate_record(
            phase11_holdout_gate,
            "phase11_holdout_gate_status",
            "`docs/PHASE11_HOLDOUT_UNLOCK_GATE.md` and non-unlocking gate",
        ),
        "phase11_target_machine_handoff": _gate_record(
            phase11_target_handoff,
            "phase11_target_handoff_status",
            "`docs/PHASE11_TARGET_MACHINE_HANDOFF.md` and handoff protocol",
        ),
    }


def _phase_audit(
    gates: dict[str, dict[str, Any]],
    closeout: dict[str, Any],
    holdout_gate: dict[str, Any],
    target_handoff: dict[str, Any],
    exact_summary: dict[str, Any],
) -> list[dict[str, Any]]:
    return [
        {
            "phase_id": "phase0_formal_audit",
            "title": "formal model audit",
            "status": "verified",
            "evidence": ["docs/MODEL_AUDIT.md", "docs/SEMANTIC_DECISIONS.md", "tests/test_cars.py"],
            "remaining_gap": "none for documented model defects and semantic decisions",
        },
        {
            "phase_id": "phase1_data",
            "title": "data acquisition and normalization",
            "status": "verified",
            "evidence": [
                "scripts/fetch_carslib.py",
                "scripts/normalize_instances.py",
                "data/raw/Instancias-CaRS.zip",
                "data/manifests/historical_58_instances.csv",
                "data/processed/instance_profile.csv",
                "tests/test_data_phase.py",
            ],
            "remaining_gap": "none for current archived raw/normalized historical instance inventory",
        },
        {
            "phase_id": "phase2_semantic_core_oracles",
            "title": "semantic core and exact oracles",
            "status": "verified",
            "evidence": [
                "src/graph_optimization/cars.py",
                "src/graph_optimization/exact.py",
                "tests/test_exact.py",
                "tests/test_exact_bruteforce.py",
            ],
            "remaining_gap": "none for current evaluator/bruteforce/DP oracle contract",
        },
        {
            "phase_id": "phase3_glpk",
            "title": "GLPK profiles and corrected formulation",
            "status": "verified_with_limitation",
            "evidence": [
                "models/glpk/paper_literal.mod",
                "models/glpk/corrected_position_segment.mod",
                "scripts/run_glpk_profile_sweep.py",
                "scripts/validate_phase4_completion.py",
            ],
            "remaining_gap": (
                "strict all-cell GLPK optimality remains nonblocking; Phase 4 reproduction is anchored by exact DP "
                "and labeled GLPK incumbent/gap evidence"
            ),
        },
        {
            "phase_id": "phase4_reproduction",
            "title": "published-results reproduction",
            "status": "verified",
            "evidence": [
                "docs/PHASE4_REPRODUCTION_REPORT.md",
                "data/published/sbpo2025_results.csv",
                "data/published/literature_true_optima.csv",
                gates["phase4_reproduction"]["completion_status"],
            ],
            "remaining_gap": "none for SD-12 Path C noneuclidean reproduction claim; historical euclidean is not claimed",
        },
        {
            "phase_id": "phase5_memetic",
            "title": "memetic algorithms",
            "status": "verified",
            "evidence": [
                "src/graph_optimization/memetic.py",
                "experiments/protocols/phase5_memetic_historical_anchor_30run_v1.json",
                gates["phase5_memetic"]["completion_status"],
            ],
            "remaining_gap": "none for local implementation and diagnostic anchors; original authors' code remains unavailable",
        },
        {
            "phase_id": "phase6_grasp_ils",
            "title": "GRASP/ILS variants",
            "status": "verified",
            "evidence": [
                "src/graph_optimization/grasp_vnd.py",
                "src/graph_optimization/ils.py",
                "experiments/protocols/phase6_grasp_ils_telemetry_smoke_v1.json",
                gates["phase6_grasp_ils"]["completion_status"],
            ],
            "remaining_gap": "none for telemetry smoke and implementation gate; no final-holdout performance is claimed",
        },
        {
            "phase_id": "phase7_additional_algorithms",
            "title": "additional methods and source mapping",
            "status": "verified",
            "evidence": [
                "docs/PHASE7_SOURCE_REVIEW.md",
                "docs/PHASE7_RVND_VNS_ILS_2018_SOURCE_AUDIT.md",
                "experiments/protocols/phase7_rvnd_vns_ils_2018_source_mapped_smoke_v1.json",
                gates["phase7_additional_algorithms"]["completion_status"],
            ],
            "remaining_gap": "none for source-mapped smoke gate; no performance-promotion claim is made",
        },
        {
            "phase_id": "phase8_benchmark_statistics",
            "title": "benchmark protocols and non-holdout statistics",
            "status": "verified_locked",
            "evidence": [
                "docs/PHASE8_BENCHMARK_PROTOCOLS.md",
                "docs/PHASE8_NONHOLDOUT_REPORT.md",
                "experiments/configs/phase8_instance_split_manifest_v1.json",
                gates["phase8_nonholdout_freeze"]["completion_status"],
            ],
            "remaining_gap": "final_holdout split remains locked and excluded from non-holdout statistics",
        },
        {
            "phase_id": "phase9_iterative_improvement",
            "title": "train/validation improvement cycle",
            "status": "verified_locked",
            "evidence": [
                "docs/PHASE9_ITERATIVE_IMPROVEMENT.md",
                "docs/PHASE9_NONHOLDOUT_FREEZE.md",
                "experiments/configs/phase9_nonholdout_freeze_v1.json",
                gates["phase9_selected_candidate_freeze"]["completion_status"],
            ],
            "remaining_gap": "selected candidate is frozen without final-holdout inspection",
        },
        {
            "phase_id": "phase10_instances_variations",
            "title": "generated instances and variations",
            "status": "verified",
            "evidence": [
                "docs/PHASE10_GENERATED_VARIATIONS.md",
                "docs/PHASE10_EXACT_ANCHORS.md",
                "experiments/runs/phase10_exact_anchor_results.csv",
                f"{exact_summary['ok_rows']} exact-anchor rows certified",
            ],
            "remaining_gap": "none for current tiny/small exact anchors and generated variation suite",
        },
        {
            "phase_id": "phase11_reproducibility_report",
            "title": "reproducibility package and final report",
            "status": "future_gated",
            "evidence": [
                "docs/PHASE11_REPRODUCIBILITY_PACKAGE.md",
                "docs/PHASE11_FINAL_TECHNICAL_REPORT.md",
                "docs/PHASE11_CLOSEOUT_AUDIT.md",
                closeout["phase11_closeout_status"],
                holdout_gate["phase11_holdout_gate_status"],
                target_handoff["phase11_target_handoff_status"],
            ],
            "remaining_gap": (
                "requires explicit final-holdout authorization and external target-machine certification before "
                "a full-goal completion claim"
            ),
        },
    ]


def _principles_audit(holdout_gate: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "principle_id": "semantic_profile_separation",
            "status": "verified",
            "evidence": ["docs/SEMANTIC_DECISIONS.md", "docs/PHASE4_REPRODUCTION_REPORT.md"],
            "note": "historical and corrected semantics are separated and labeled",
        },
        {
            "principle_id": "published_values_not_certified_optima",
            "status": "verified",
            "evidence": ["docs/MODEL_AUDIT.md", "data/published/literature_true_optima.csv"],
            "note": "article values are not promoted to certified optima without exact or solver proof",
        },
        {
            "principle_id": "no_fabrication",
            "status": "verified",
            "evidence": ["docs/SD12_EUCLIDEAN_RESOLUTION.md", "docs/SYNTHETIC_EUCLIDEAN_VARIANT.md"],
            "note": "historical euclidean reproduction is explicitly not claimed from lossy files",
        },
        {
            "principle_id": "no_optimality_without_certificate",
            "status": "verified",
            "evidence": ["src/graph_optimization/exact.py", "docs/PHASE10_EXACT_ANCHORS.md"],
            "note": "exact claims are tied to DP/bruteforce/OPTIMAL evidence",
        },
        {
            "principle_id": "final_holdout_non_tuning",
            "status": "verified_locked",
            "evidence": [
                "experiments/configs/phase8_instance_split_manifest_v1.json",
                "experiments/configs/phase9_nonholdout_freeze_v1.json",
                holdout_gate["phase11_holdout_gate_status"],
            ],
            "note": "final holdout remains locked and unavailable for tuning",
        },
        {
            "principle_id": "raw_results_preserved",
            "status": "verified",
            "evidence": ["data/raw/Instancias-CaRS.zip", "experiments/runs", "docs/reproducibility/reproducibility-artifact-index.md"],
            "note": "raw inputs, run outputs, and artifact index are preserved separately from generated reports",
        },
    ]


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


def _completion_blockers(source_availability: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    draft_authorization_artifacts = _draft_holdout_authorization_artifacts()
    blockers = [
        {
            "blocker_id": "final_holdout_authorization_missing",
            "path": HOLDOUT_AUTHORIZATION_ARTIFACT,
            "status": "missing" if not (ROOT / HOLDOUT_AUTHORIZATION_ARTIFACT).exists() else "present_requires_revalidation",
            "reason": _holdout_authorization_blocker_reason(draft_authorization_artifacts),
            "canonical_path_required": True,
            "draft_artifact_count": len(draft_authorization_artifacts),
            "draft_artifacts_ignored": draft_authorization_artifacts,
        },
        {
            "blocker_id": "external_target_machine_certification_missing",
            "path": TARGET_MACHINE_CERTIFICATION_ARTIFACT,
            "status": "missing" if not (ROOT / TARGET_MACHINE_CERTIFICATION_ARTIFACT).exists() else "present_requires_revalidation",
            "reason": "external rerun certification is required before claiming target-machine reproducibility",
        },
    ]
    for key in ("requested_pdf_tema11_3", "requested_pdf_main_revised_1"):
        record = source_availability[key]
        if record["blocks_full_goal_completion"]:
            blockers.append(
                {
                    "blocker_id": f"{key}_exact_filename_missing",
                    "path": record["requested_path"],
                    "status": "missing_exact_filename",
                    "reason": (
                        "exact requested reference PDF filename is absent; local substitute "
                        f"`{record['local_substitute_path']}` remains SD-13 provenance-limited"
                    ),
                }
            )
    return blockers


def _future_evidence_readiness() -> dict[str, dict[str, Any]]:
    return {
        "live_holdout_authorization": _future_evidence_record(
            validate_phase11_holdout_authorization_artifact(ROOT / HOLDOUT_AUTHORIZATION_ARTIFACT),
            evidence_role="live_missing_artifact",
            expected_reason="missing_authorization_artifact",
            validator="scripts/validate_phase11_holdout_authorization_artifact.py",
        ),
        "draft_holdout_authorization": _future_evidence_record(
            validate_phase11_holdout_authorization_artifact(ROOT / HOLDOUT_AUTHORIZATION_DRAFT_ARTIFACT),
            evidence_role="draft_artifact_negative_control",
            expected_reason="draft_authorization_not_valid_for_completion",
            validator="scripts/validate_phase11_holdout_authorization_artifact.py",
        ),
        "live_target_machine_certificate": _future_evidence_record(
            validate_phase11_target_machine_certification_artifact(ROOT / TARGET_MACHINE_CERTIFICATION_ARTIFACT),
            evidence_role="live_missing_artifact",
            expected_reason="missing_target_machine_certificate",
            validator="scripts/validate_phase11_target_machine_certification_artifact.py",
        ),
        "holdout_authorization_template": _future_evidence_record(
            validate_phase11_holdout_authorization_artifact(
                ROOT / ARTIFACT_PATHS["holdout_authorization_template"]
            ),
            evidence_role="safe_template_negative_control",
            expected_reason="template_rejected",
            validator="scripts/validate_phase11_holdout_authorization_artifact.py",
        ),
        "target_machine_certificate_template": _future_evidence_record(
            validate_phase11_target_machine_certification_artifact(
                ROOT / ARTIFACT_PATHS["target_machine_certificate_template"]
            ),
            evidence_role="safe_template_negative_control",
            expected_reason="template_rejected",
            validator="scripts/validate_phase11_target_machine_certification_artifact.py",
        ),
        "live_reference_pdf_tema11_3": _future_evidence_record(
            validate_reference_pdf_provenance(
                requested_path=REQUESTED_PDF_TEMA11,
                local_substitute_path=LOCAL_PDF_TEMA11,
                label="requested_pdf_tema11_3",
            ),
            evidence_role="live_missing_artifact",
            expected_reason="exact_requested_pdf_filename_missing",
            validator="scripts/validate_reference_pdf_provenance.py",
        ),
        "live_reference_pdf_main_revised_1": _future_evidence_record(
            validate_reference_pdf_provenance(
                requested_path=REQUESTED_PDF_MAIN_REVISED,
                local_substitute_path=LOCAL_PDF_MAIN_REVISED,
                label="requested_pdf_main_revised_1",
            ),
            evidence_role="live_missing_artifact",
            expected_reason="exact_requested_pdf_filename_missing",
            validator="scripts/validate_reference_pdf_provenance.py",
        ),
    }


def _holdout_authorization_blocker_reason(draft_artifacts: list[dict[str, Any]]) -> str:
    base = "explicit canonical authorization is required before any final-holdout execution or inspection"
    if not draft_artifacts:
        return base
    paths = ", ".join(f"`{item['path']}`" for item in draft_artifacts)
    return f"{base}; draft artifact(s) {paths} are ignored for completion"


def _draft_holdout_authorization_artifacts() -> list[dict[str, Any]]:
    path = ROOT / HOLDOUT_AUTHORIZATION_DRAFT_ARTIFACT
    if not path.exists():
        return []
    return [
        {
            "path": HOLDOUT_AUTHORIZATION_DRAFT_ARTIFACT,
            "exists": True,
            "sha256": _sha256_file(path),
            "valid_for_completion": False,
            "reason": "draft filename is not the canonical authorization artifact path",
        }
    ]


def _future_evidence_record(
    result: Any,
    *,
    evidence_role: str,
    expected_reason: str,
    validator: str,
) -> dict[str, Any]:
    summary = dict(result.summary)
    return {
        "artifact": summary.get("artifact"),
        "validator": validator,
        "evidence_role": evidence_role,
        "expected_status": "not_ready",
        "expected_reason": expected_reason,
        "completion_status": summary.get("completion_status"),
        "issue_count": result.issue_count,
        "issues": list(result.issues),
        "valid_for_completion": False,
        "authorization_artifact_valid": summary.get("authorization_artifact_valid"),
        "target_machine_certification_artifact_valid": summary.get(
            "target_machine_certification_artifact_valid"
        ),
        "final_holdout_unlocked": summary.get("final_holdout_unlocked"),
        "unlock_decision_written": summary.get("unlock_decision_written"),
        "external_target_machine_certified": summary.get("external_target_machine_certified"),
        "reference_pdf_provenance_valid": summary.get("reference_pdf_provenance_valid"),
        "requested_pdf_exact_filename_present": summary.get("requested_pdf_exact_filename_present"),
        "requested_pdf_exact_name_found_in_workspace": summary.get("requested_pdf_exact_name_found_in_workspace"),
        "exact_name_match_count": summary.get("exact_name_match_count"),
        "requested_pdf_header_valid": summary.get("requested_pdf_header_valid"),
        "local_substitute_present": summary.get("local_substitute_present"),
        "local_substitute_pdf_header_valid": summary.get("local_substitute_pdf_header_valid"),
        "byte_equivalent_to_local_substitute": summary.get("byte_equivalent_to_local_substitute"),
    }


def _future_safety_flags(record: dict[str, Any]) -> str:
    flag_names = (
        "valid_for_completion",
        "authorization_artifact_valid",
        "target_machine_certification_artifact_valid",
        "final_holdout_unlocked",
        "unlock_decision_written",
        "external_target_machine_certified",
        "reference_pdf_provenance_valid",
        "requested_pdf_exact_filename_present",
        "requested_pdf_exact_name_found_in_workspace",
        "exact_name_match_count",
        "requested_pdf_header_valid",
        "local_substitute_present",
        "local_substitute_pdf_header_valid",
        "byte_equivalent_to_local_substitute",
    )
    flags = [
        f"`{name}={str(record[name]).lower()}`"
        for name in flag_names
        if record.get(name) is not None
    ]
    return "<br>".join(flags)


def _gate_record(result: Any, gate_status_key: str, evidence: str) -> dict[str, Any]:
    return {
        "issue_count": result.issue_count,
        "completion_status": result.summary.get("completion_status"),
        "gate_status": result.summary.get(gate_status_key),
        "evidence": evidence,
    }


def _artifact_checksums(paths: dict[str, str]) -> dict[str, dict[str, Any]]:
    records: dict[str, dict[str, Any]] = {}
    for name, relative in sorted(paths.items()):
        path = ROOT / relative
        records[name] = {
            "path": relative,
            "exists": path.exists(),
            "sha256": _sha256_file(path) if path.exists() else None,
        }
    return records


def _status_counts(items: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in items:
        status = str(item["status"])
        counts[status] = counts.get(status, 0) + 1
    return counts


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
        raise TypeError(f"{_display(path)} must contain a JSON object")
    return data


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_text(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def _sha256_json_payload(payload: dict[str, Any]) -> str:
    clone = dict(payload)
    clone.pop("goal_completion_audit_sha256_without_self", None)
    serialized = json.dumps(clone, sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generated-on")
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
