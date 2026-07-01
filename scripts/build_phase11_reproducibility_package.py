#!/usr/bin/env python3
"""Build the Phase 11 reproducibility package and final-report preparation artifact."""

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

from validate_phase4_completion import validate_completion as validate_phase4_completion  # noqa: E402
from validate_phase8_nonholdout_freeze import validate_freeze as validate_phase8_freeze  # noqa: E402
from validate_phase9_nonholdout_freeze import validate_freeze as validate_phase9_freeze  # noqa: E402
from validate_phase10_exact_anchors import validate_phase10_exact_anchors  # noqa: E402
from validate_phase10_variation_suite import validate_phase10_suite  # noqa: E402
from validate_project_spec_provenance import validate_project_spec_provenance  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_reproducibility_package_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE11_REPRODUCIBILITY_PACKAGE.md"
PROTOCOL_LABEL = "phase11_reproducibility_package_v1"
PREFERRED_PROJECT_SPEC = "docs/PROJECT_SPEC_CARS.md"
NAMED_TASK_FALLBACK_PROJECT_SPEC = "ESPECIFICACAO_PROJETO_CARS.md"
FALLBACK_PROJECT_SPEC = "PROJECT_SPEC_CARS.md"
REQUESTED_PDF_TEMA11 = "Tema11-3.pdf"
REQUESTED_PDF_MAIN_REVISED = "main_revised-1.pdf"
LOCAL_PDF_TEMA11 = "paper/source/Tema11-1---87f1b3c3-7173-4d5b-9bf2-8fdfe3ec5a74.pdf"
LOCAL_PDF_MAIN_REVISED = "paper/sbc_cars_report/main_revised.pdf"
EXTRACTED_PAPER_TEXT = "paper/extracted/paper.txt"

REPORT_OUTLINE_SECTIONS = [
    "Executive Summary",
    "Research Context and Objectives",
    "Evidence Base",
    "Literature Synthesis",
    "Model or Algorithm Design",
    "Implementation Path",
    "Experiments and Validation",
    "Results or Current Findings",
    "Assumptions, Limitations, and Threats to Validity",
    "Reproducibility Checklist",
    "Next Steps",
]

REQUIRED_REPORT_SECTIONS = [
    "Scope and Anti-Claims",
    "Source Availability",
    "Gate Evidence Summary",
    "Claim Inventory",
    "Reproducibility Package",
    "Final Report Outline",
    "Holdout Lock",
    "Validation Evidence",
    "Remaining Work",
]

ARTIFACT_PATHS = {
    "project_spec_fallback": FALLBACK_PROJECT_SPEC,
    "reference_pdf_tema11_local": LOCAL_PDF_TEMA11,
    "reference_pdf_main_revised_local": LOCAL_PDF_MAIN_REVISED,
    "paper_extracted_text": EXTRACTED_PAPER_TEXT,
    "phase4_reproduction_report": "docs/PHASE4_REPRODUCTION_REPORT.md",
    "phase8_nonholdout_report": "docs/PHASE8_NONHOLDOUT_REPORT.md",
    "phase8_nonholdout_freeze": "experiments/configs/phase8_nonholdout_freeze_v1.json",
    "phase9_selection_closeout_report": "docs/PHASE9_SELECTION_CLOSEOUT.md",
    "phase9_nonholdout_freeze_report": "docs/PHASE9_NONHOLDOUT_FREEZE.md",
    "phase9_nonholdout_freeze": "experiments/configs/phase9_nonholdout_freeze_v1.json",
    "phase10_generated_variations_report": "docs/PHASE10_GENERATED_VARIATIONS.md",
    "phase10_variation_protocol": "experiments/protocols/phase10_generated_variation_suite_v1.json",
    "phase10_variation_manifest": "data/generated/phase10_variations/phase10_variation_suite_manifest.csv",
    "phase10_exact_anchor_report": "docs/PHASE10_EXACT_ANCHORS.md",
    "phase10_exact_anchor_protocol": "experiments/protocols/phase10_exact_anchor_execution_v1.json",
    "phase10_exact_anchor_summary": "experiments/runs/phase10_exact_anchor_summary.json",
    "phase10_exact_anchor_results": "experiments/runs/phase10_exact_anchor_results.csv",
    "next_steps_plan": "docs/NEXT_STEPS_PLAN.md",
    "goal_objective": "docs/GOAL_OBJECTIVE.md",
    "project_spec_provenance_validator": "scripts/validate_project_spec_provenance.py",
}

CODE_SNAPSHOT_PATHS = [
    "src/graph_optimization/cars.py",
    "src/graph_optimization/exact.py",
    "src/graph_optimization/local_search.py",
    "src/graph_optimization/grasp_vnd.py",
    "src/graph_optimization/ils.py",
    "scripts/run_phase8_nonholdout_benchmark.py",
    "scripts/build_phase9_nonholdout_freeze.py",
    "scripts/build_phase10_variation_suite.py",
    "scripts/run_phase10_exact_anchors.py",
    "scripts/build_phase11_reproducibility_package.py",
    "scripts/validate_phase11_reproducibility_package.py",
]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    model = build_package_model(generated_on=args.generated_on)
    report = render_report(model)
    if args.json:
        print(json.dumps(model, indent=2, sort_keys=True))
    if args.dry_run:
        return 0
    write_outputs(model, report, protocol_path=Path(args.protocol), report_path=Path(args.report))
    print(f"wrote {_display(Path(args.protocol))}")
    print(f"wrote {_display(Path(args.report))}")
    return 0


def build_package_model(*, generated_on: str | None = None) -> dict[str, Any]:
    gate_results = _gate_results()
    failed = [name for name, gate in gate_results.items() if gate["issue_count"]]
    if failed:
        raise RuntimeError(f"Phase 11 package requires passing prior gates; failed: {', '.join(failed)}")

    phase9_freeze = _read_json(ROOT / ARTIFACT_PATHS["phase9_nonholdout_freeze"])
    exact_summary = _read_json(ROOT / ARTIFACT_PATHS["phase10_exact_anchor_summary"])
    exact_rows = _read_csv(ROOT / ARTIFACT_PATHS["phase10_exact_anchor_results"])
    source_availability = _source_availability_audit()
    model = {
        "schema_version": "phase11_reproducibility_package_v1",
        "protocol_label": PROTOCOL_LABEL,
        "date": generated_on or date.today().isoformat(),
        "status": "executed",
        "phase": 11,
        "purpose": (
            "Aggregate validated CaRS reproduction, non-holdout selection, and generated-variation evidence "
            "into a reproducibility package for final-report generation and refresh while preserving the "
            "final-holdout lock."
        ),
        "validation_track": {
            "primary_track": "phase11_reproducibility_packaging_for_noneuclidean_and_variant_evidence",
            "instance_class": "historical_noneuclidean_plus_synthetic_euclidean_and_generated_variations",
            "euclidean_status": (
                "historical euclidean excluded/unresolved under SD-12 Path C; synthetic euclidean is diagnostic "
                "variant evidence only"
            ),
        },
        "work_units_kind": "research_hypothesis_rows",
        "evidence_label": "validated_compatibility",
        "claim_scope": "final-report preparation and reproducibility packaging only; no final-holdout execution",
        "phase11_status": "reproducibility_package_ready_holdout_locked",
        "final_report_status": "outline_ready_for_final_report_generation_not_final_holdout_claim",
        "source_availability_audit": source_availability,
        "source_gates": gate_results,
        "selected_nonholdout_candidate": {
            "label": phase9_freeze["selected_candidate"]["label"],
            "algorithm": phase9_freeze["selected_candidate"]["algorithm"],
            "config": phase9_freeze["selected_candidate"]["config"],
            "selection_metric": phase9_freeze["selected_candidate"]["selection_metric"],
            "caveat": "not a uniform stochastic dominator; ALNS/GRASP caveats remain reportable",
        },
        "phase10_exact_anchor_ledger": _exact_anchor_ledger(exact_summary, exact_rows),
        "claim_inventory": _claim_inventory(phase9_freeze, exact_summary, source_availability),
        "artifact_checksums": _artifact_checksums(ARTIFACT_PATHS),
        "code_snapshot": _code_snapshot(),
        "final_report_outline": REPORT_OUTLINE_SECTIONS,
        "reproducibility_checklist": _reproducibility_checklist(),
        "final_holdout_policy": {
            "locked": True,
            "execution_allowed": False,
            "performance_inspection_allowed": False,
            "unlock_allowed_by_this_package": False,
            "status": "locked_unexecuted_uninspected",
            "requirement_before_any_future_unlock": (
                "a separate explicit unlock artifact after code, configuration, metric, seed, and split freeze"
            ),
        },
        "anti_claims": [
            "This package is not final-holdout execution approval.",
            "Do not report final-holdout performance.",
            "Do not claim historical euclidean reproduction; it remains SD-12 Path C.",
            "Do not treat synthetic euclidean or generated variation rows as SBPO historical reproduction evidence.",
            "Do not report exact gaps for capped Phase 10 exact-anchor rows.",
            "Do not describe the Phase 9 selected candidate as a uniform stochastic dominator.",
            "Local reference-PDF substitutes are not claimed byte-identical to the exact requested filenames.",
        ],
        "recommended_commands": [
            "python scripts/build_phase11_reproducibility_package.py --generated-on 2026-06-30",
            "python scripts/validate_phase11_reproducibility_package.py --json",
            "python scripts/validate_reproducibility_hygiene.py --include-csv --json",
        ],
        "required_phases": [
            {
                "name": "prior_gate_validation",
                "required": True,
                "minimum_evidence": [
                    "Phase 4 reproduction gate passes",
                    "Phase 8 non-holdout report/freeze validates",
                    "Phase 9 selected-candidate freeze validates",
                    "Phase 10 generated variation and exact-anchor ledgers validate",
                ],
            },
            {
                "name": "final_report_generation_or_refresh",
                "required": "downstream",
                "minimum_evidence": [
                    "use this package's claim inventory and report outline for final-report generation or refresh",
                    "preserve all anti-claims and capped-row limitations",
                    "do not execute or inspect final holdout",
                ],
            },
        ],
        "report": _display(DEFAULT_REPORT),
        "outputs_after_execution": {
            "protocol": _display(DEFAULT_PROTOCOL),
            "report": _display(DEFAULT_REPORT),
        },
    }
    model["phase11_package_sha256_without_self"] = _sha256_json_payload(model)
    return model


def render_report(model: dict[str, Any]) -> str:
    gates = model["source_gates"]
    candidate = model["selected_nonholdout_candidate"]
    ledger = model["phase10_exact_anchor_ledger"]
    lines = [
        "# Phase 11 Reproducibility Package",
        "",
        f"Generated: {model['date']}",
        "",
        "## Scope and Anti-Claims",
        "",
        "This package prepares the final technical report from validated non-holdout and generated-variation "
        "evidence. The final holdout remains locked, unexecuted, and uninspected.",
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
            "## Gate Evidence Summary",
            "",
            "| gate | status | key evidence |",
            "|---|---|---|",
        ]
    )
    for name, gate in gates.items():
        lines.append(f"| {name} | `{gate['completion_status']}` | {gate['evidence']} |")
    lines.extend(
        [
            "",
            "## Claim Inventory",
            "",
            "| claim | status | limitation |",
            "|---|---|---|",
        ]
    )
    for claim in model["claim_inventory"]:
        lines.append(f"| `{claim['claim_id']}` | {claim['status']} | {claim['limitation']} |")
    lines.extend(
        [
            "",
            "## Reproducibility Package",
            "",
            f"- Selected non-holdout candidate: `{candidate['label']}` (`{candidate['algorithm']}`).",
            f"- Selected candidate caveat: {candidate['caveat']}.",
            f"- Phase 10 exact-anchor ledger: `{ledger['raw_rows']}` rows, `{ledger['ok_rows']}` certified, "
            f"`{ledger['error_rows']}` capped/error, `{ledger['missing_rows']}` missing.",
            f"- Phase 10 exact-anchor error type counts: {_format_error_type_counts(ledger['error_type_counts'])}.",
            f"- Complete exact-anchor suites: `{', '.join(ledger['complete_suites']) if ledger['complete_suites'] else 'none'}`.",
            "- Artifact checksums are recorded in `experiments/protocols/phase11_reproducibility_package_v1.json`.",
            f"- Worktree dirty at package time: `{model['code_snapshot']['worktree_dirty']}`.",
            "- A clean commit/tag remains required before any future final-holdout unlock artifact.",
            "",
            "## Final Report Outline",
            "",
        ]
    )
    lines.extend(f"- {section}" for section in model["final_report_outline"])
    lines.extend(
        [
            "",
            "## Holdout Lock",
            "",
            "- Final holdout remains locked.",
            "- Final-holdout execution allowed: `false`.",
            "- Final-holdout performance inspection allowed: `false`.",
            "- This package cannot unlock the final holdout.",
            "",
            "## Validation Evidence",
            "",
        ]
    )
    lines.extend(f"- `{command}`" for command in model["recommended_commands"])
    lines.extend(
        [
            "",
            "## Remaining Work",
            "",
            "- Maintain or regenerate the reviewed final technical report from this package without adding new unsupported claims.",
            _phase10_remaining_work(ledger),
            "- Create a separate holdout unlock artifact only after code/config/metric/seed/split freeze if final-holdout execution is later authorized.",
            "- Validate any future holdout authorization artifact with `python scripts/validate_phase11_holdout_authorization_artifact.py --json` before replacing the current non-unlocking gate.",
            "- Validate any future external target-machine certificate with `python scripts/validate_phase11_target_machine_certification_artifact.py --json`; the certificate must keep `final_holdout_unlocked=false` unless a separate approved holdout workflow exists.",
            f"- Before claiming exact reference-PDF provenance: provide files named `{REQUESTED_PDF_TEMA11}` and `{REQUESTED_PDF_MAIN_REVISED}`, or document and validate byte-equivalence to the local substitutes under SD-13.",
            "",
            f"Phase 11 status: `{model['phase11_status']}`.",
            "",
        ]
    )
    return "\n".join(lines)


def write_outputs(model: dict[str, Any], report: str, *, protocol_path: Path, report_path: Path) -> None:
    protocol_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with protocol_path.open("w", encoding="utf-8") as handle:
        json.dump(model, handle, indent=2, sort_keys=True)
        handle.write("\n")
    report_path.write_text(report, encoding="utf-8")


def _gate_results() -> dict[str, dict[str, Any]]:
    phase4 = validate_phase4_completion(skip_environment=True, strict_ledger=False)
    phase8 = validate_phase8_freeze(check_code_snapshot=False)
    phase9 = validate_phase9_freeze(check_code_snapshot=False)
    phase10_suite = validate_phase10_suite()
    phase10_exact = validate_phase10_exact_anchors()
    return {
        "phase4_reproduction": {
            "issue_count": phase4.issue_count,
            "completion_status": phase4.summary.get("completion_status"),
            "gate_status": phase4.summary.get("phase4_gate_status"),
            "evidence": "`docs/PHASE4_REPRODUCTION_REPORT.md` and Phase 4 validation artifacts",
        },
        "phase8_nonholdout_freeze": {
            "issue_count": phase8.issue_count,
            "completion_status": phase8.summary.get("completion_status"),
            "gate_status": phase8.summary.get("phase8_gate_status"),
            "evidence": "`docs/PHASE8_NONHOLDOUT_REPORT.md` and `phase8_nonholdout_freeze_v1.json`",
        },
        "phase9_selected_candidate_freeze": {
            "issue_count": phase9.issue_count,
            "completion_status": phase9.summary.get("completion_status"),
            "gate_status": phase9.summary.get("phase9_gate_status"),
            "evidence": "`docs/PHASE9_NONHOLDOUT_FREEZE.md` and `phase9_nonholdout_freeze_v1.json`",
        },
        "phase10_generated_variations": {
            "issue_count": phase10_suite.issue_count,
            "completion_status": phase10_suite.summary.get("completion_status"),
            "gate_status": phase10_suite.summary.get("phase10_gate_status"),
            "evidence": "`docs/PHASE10_GENERATED_VARIATIONS.md` and generated variation manifest",
        },
        "phase10_exact_anchor_ledger": {
            "issue_count": phase10_exact.issue_count,
            "completion_status": phase10_exact.summary.get("completion_status"),
            "gate_status": phase10_exact.summary.get("phase10_exact_anchor_status"),
            "evidence": "`docs/PHASE10_EXACT_ANCHORS.md` and exact-anchor raw ledger",
        },
    }


def _exact_anchor_ledger(summary: dict[str, Any], rows: list[dict[str, str]]) -> dict[str, Any]:
    error_types = sorted({row.get("error_type", "") for row in rows if row.get("status") != "ok" and row.get("error_type")})
    error_type_counts = summary.get("error_type_counts") or _error_type_counts(rows)
    suite_counts: dict[str, dict[str, int]] = {}
    for row in rows:
        suite = row.get("suite", "")
        status = row.get("status", "")
        suite_counts.setdefault(suite, {})
        suite_counts[suite][status] = suite_counts[suite].get(status, 0) + 1
    return {
        "raw_rows": summary.get("raw_rows"),
        "ok_rows": summary.get("ok_rows"),
        "error_rows": summary.get("error_rows"),
        "missing_rows": summary.get("missing_rows"),
        "complete_suites": summary.get("complete_suites", []),
        "status": summary.get("phase10_exact_anchor_status"),
        "small_certified_status": summary.get("small_certified_status"),
        "error_types": error_types,
        "error_type_counts": error_type_counts,
        "suite_status_counts": suite_counts,
        "total_dp_states": summary.get("total_dp_states"),
    }


def _error_type_counts(rows: list[dict[str, str]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        if row.get("status") == "ok":
            continue
        error_type = row.get("error_type", "")
        if not error_type:
            continue
        counts[error_type] = counts.get(error_type, 0) + 1
    return counts


def _format_error_type_counts(counts: dict[str, int]) -> str:
    if not counts:
        return "`none`"
    parts = [
        f"`{error_type}`={count}"
        for error_type, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    ]
    return ", ".join(parts)


def _claim_inventory(
    phase9_freeze: dict[str, Any],
    exact_summary: dict[str, Any],
    source_availability: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    phase10_complete = exact_summary.get("error_rows") == 0 and exact_summary.get("missing_rows") == 0
    return [
        {
            "claim_id": "historical_noneuclidean_reproduction",
            "status": "supported",
            "evidence": ["docs/PHASE4_REPRODUCTION_REPORT.md", "data/published/literature_true_optima.csv"],
            "limitation": "historical euclidean is excluded under SD-12 Path C",
        },
        {
            "claim_id": "historical_euclidean_path_c",
            "status": "limitation_documented",
            "evidence": ["docs/SD12_EUCLIDEAN_RESOLUTION.md", "docs/SYNTHETIC_EUCLIDEAN_VARIANT.md"],
            "limitation": "lost per-edge random multipliers make historical euclidean optima unrecoverable from `.car` files",
        },
        {
            "claim_id": "phase8_nonholdout_benchmark",
            "status": "supported_nonholdout_only",
            "evidence": ["docs/PHASE8_NONHOLDOUT_REPORT.md", "experiments/configs/phase8_nonholdout_freeze_v1.json"],
            "limitation": "train/validation evidence only; no final-holdout claim",
        },
        {
            "claim_id": "phase9_selected_candidate",
            "status": "selected_nonholdout_candidate",
            "evidence": ["docs/PHASE9_NONHOLDOUT_FREEZE.md", "experiments/configs/phase9_nonholdout_freeze_v1.json"],
            "limitation": phase9_freeze["selected_candidate"]["label"] + " is not a uniform stochastic dominator",
        },
        {
            "claim_id": "phase10_generated_variation_exact_anchors",
            "status": "complete_tiny_small_exact_anchor_ledger" if phase10_complete else "partial_certification_with_complete_ledger",
            "evidence": ["docs/PHASE10_EXACT_ANCHORS.md", "experiments/runs/phase10_exact_anchor_summary.json"],
            "limitation": (
                "all required tiny/small generated-variation exact-anchor rows are certified"
                if phase10_complete
                else f"{exact_summary.get('error_rows')} capped rows are not exact-gap anchors"
            ),
        },
        {
            "claim_id": "source_provenance_inputs",
            "status": "residual_provenance_gap",
            "evidence": [
                FALLBACK_PROJECT_SPEC,
                NAMED_TASK_FALLBACK_PROJECT_SPEC,
                LOCAL_PDF_TEMA11,
                LOCAL_PDF_MAIN_REVISED,
                EXTRACTED_PAPER_TEXT,
                "SD-13",
                source_availability["fallback_project_spec"]["source_mode"],
            ],
            "limitation": (
                "project-local spec and local PDF/text evidence are present and used, but the exact named task "
                f"fallback spec `{NAMED_TASK_FALLBACK_PROJECT_SPEC}` and exact requested PDF filenames "
                f"{source_availability['requested_pdf_tema11_3']['requested_path']} and "
                f"{source_availability['requested_pdf_main_revised_1']['requested_path']} remain absent"
            ),
        },
    ]


def _phase10_remaining_work(ledger: dict[str, Any]) -> str:
    if ledger["error_rows"] == 0 and ledger["missing_rows"] == 0:
        return "- Maintain the completed Phase 10 exact-anchor ledger; no capped Phase 10 revisit is currently pending."
    return "- Optionally revisit capped Phase 10 `small_certified` rows with a larger cap or improved exact solver."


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


def _code_snapshot() -> dict[str, Any]:
    return {
        "git_head": _git(["rev-parse", "HEAD"]),
        "worktree_dirty": bool(_git(["status", "--porcelain"])),
        "source_files": {
            relative: {
                "path": relative,
                "exists": (ROOT / relative).exists(),
                "sha256": _sha256_file(ROOT / relative) if (ROOT / relative).exists() else None,
            }
            for relative in CODE_SNAPSHOT_PATHS
        },
    }


def _reproducibility_checklist() -> dict[str, Any]:
    return {
        "workspace": _display(ROOT),
        "data_inputs": [
            "data/instances/",
            "data/synthetic/euclidean/",
            "data/generated/phase10_variations/",
            "data/published/literature_true_optima.csv",
        ],
        "config_and_protocol_inputs": [
            "experiments/configs/phase8_instance_split_manifest_v1.json",
            "experiments/configs/phase8_config_manifest_v1.json",
            "experiments/configs/phase9_nonholdout_freeze_v1.json",
            "experiments/configs/phase10_variation_scenarios_v1.json",
        ],
        "result_inputs": [
            "experiments/runs/phase8_corrected_heuristic_benchmark_*",
            "experiments/runs/phase8_variant_benchmark_*",
            "experiments/runs/phase9_selection_closeout_validation_*",
            "experiments/runs/phase10_exact_anchor_*",
        ],
        "validation_commands": [
            "python scripts/validate_phase4_completion.py --skip-environment --json",
            "python scripts/validate_phase8_nonholdout_freeze.py --skip-code-snapshot --json",
            "python scripts/validate_phase9_nonholdout_freeze.py --skip-code-snapshot --json",
            "python scripts/validate_phase10_variation_suite.py --json",
            "python scripts/validate_phase10_exact_anchors.py --json",
            "python scripts/validate_phase11_reproducibility_package.py --json",
        ],
        "skipped_checks": [
            "final-holdout execution",
            "final-holdout performance inspection",
            "strict GLPK ledger as a reproduction blocker",
        ],
    }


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
    clone.pop("phase11_package_sha256_without_self", None)
    serialized = json.dumps(clone, sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


def _sha256_text(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def _git(args: list[str]) -> str:
    try:
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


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
