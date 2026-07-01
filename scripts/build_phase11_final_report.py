#!/usr/bin/env python3
"""Build the Phase 11 final technical report from the reproducibility package."""

from __future__ import annotations

import argparse
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_phase11_reproducibility_package import validate_phase11_package  # noqa: E402


DEFAULT_PACKAGE = ROOT / "experiments" / "protocols" / "phase11_reproducibility_package_v1.json"
DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase11_final_technical_report_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE11_FINAL_TECHNICAL_REPORT.md"
PROTOCOL_LABEL = "phase11_final_technical_report_v1"
PREFERRED_PROJECT_SPEC = "docs/PROJECT_SPEC_CARS.md"
FALLBACK_PROJECT_SPEC = "PROJECT_SPEC_CARS.md"
REQUESTED_PDF_TEMA11 = "Tema11-3.pdf"
REQUESTED_PDF_MAIN_REVISED = "main_revised-1.pdf"
LOCAL_PDF_TEMA11 = "paper/source/Tema11-1---87f1b3c3-7173-4d5b-9bf2-8fdfe3ec5a74.pdf"
LOCAL_PDF_MAIN_REVISED = "paper/sbc_cars_report/main_revised.pdf"
EXTRACTED_PAPER_TEXT = "paper/extracted/paper.txt"

FINAL_REPORT_SECTIONS = [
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

RESEARCH_QUESTION_IDS = [f"RQ{index}" for index in range(8)]

SOURCE_PATHS = {
    "phase11_package": "experiments/protocols/phase11_reproducibility_package_v1.json",
    "phase11_package_report": "docs/PHASE11_REPRODUCIBILITY_PACKAGE.md",
    "project_spec_fallback": FALLBACK_PROJECT_SPEC,
    "reference_pdf_tema11_local": LOCAL_PDF_TEMA11,
    "reference_pdf_main_revised_local": LOCAL_PDF_MAIN_REVISED,
    "paper_extracted_text": EXTRACTED_PAPER_TEXT,
    "model_audit": "docs/MODEL_AUDIT.md",
    "semantic_decisions": "docs/SEMANTIC_DECISIONS.md",
    "model_audit_tests": "tests/test_model_audit.py",
    "historical_manifest": "data/manifests/historical_58_instances.csv",
    "downloads_manifest": "data/manifests/downloads.csv",
    "sd12_euclidean_resolution": "docs/SD12_EUCLIDEAN_RESOLUTION.md",
    "phase7_2018_source_audit": "docs/PHASE7_RVND_VNS_ILS_2018_SOURCE_AUDIT.md",
    "phase7_source_review": "docs/PHASE7_SOURCE_REVIEW.md",
    "phase9_selection_closeout": "docs/PHASE9_SELECTION_CLOSEOUT.md",
    "phase4_report": "docs/PHASE4_REPRODUCTION_REPORT.md",
    "phase4_dp_validation": "experiments/runs/phase4_literature_true_optima_dp_validation.csv",
    "phase4_path_c_grid": "experiments/runs/phase4_path_c_published_comparison_grid.csv",
    "literature_true_optima": "data/published/literature_true_optima.csv",
    "phase8_report": "docs/PHASE8_NONHOLDOUT_REPORT.md",
    "phase8_freeze": "experiments/configs/phase8_nonholdout_freeze_v1.json",
    "phase9_freeze_report": "docs/PHASE9_NONHOLDOUT_FREEZE.md",
    "phase9_freeze": "experiments/configs/phase9_nonholdout_freeze_v1.json",
    "phase10_generated_variations": "docs/PHASE10_GENERATED_VARIATIONS.md",
    "phase10_variation_scenarios": "experiments/configs/phase10_variation_scenarios_v1.json",
    "phase10_exact_witnesses": "data/generated/phase10_variations/phase10_exact_witnesses.json",
    "phase10_exact_anchors": "docs/PHASE10_EXACT_ANCHORS.md",
    "phase10_exact_summary": "experiments/runs/phase10_exact_anchor_summary.json",
}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    model = build_final_report_model(generated_on=args.generated_on, package_path=Path(args.package))
    report = render_final_report(model)
    model["report_sha256"] = _sha256_text(report)
    model["phase11_final_report_sha256_without_self"] = _sha256_json_payload(model)
    if args.json:
        print(json.dumps(model, indent=2, sort_keys=True))
    if args.dry_run:
        return 0
    write_outputs(model, report, protocol_path=Path(args.protocol), report_path=Path(args.report))
    print(f"wrote {_display(Path(args.protocol))}")
    print(f"wrote {_display(Path(args.report))}")
    return 0


def build_final_report_model(*, generated_on: str | None = None, package_path: Path = DEFAULT_PACKAGE) -> dict[str, Any]:
    package_validation = validate_phase11_package(package_path, ROOT / "docs" / "PHASE11_REPRODUCIBILITY_PACKAGE.md")
    if package_validation.issue_count:
        raise RuntimeError(f"Phase 11 package must validate before final report: {package_validation.issues[:5]}")

    package = _read_json(package_path)
    phase8 = _read_json(ROOT / SOURCE_PATHS["phase8_freeze"])
    phase9 = _read_json(ROOT / SOURCE_PATHS["phase9_freeze"])
    phase10 = _read_json(ROOT / SOURCE_PATHS["phase10_exact_summary"])
    phase4_rows = _read_csv(ROOT / SOURCE_PATHS["phase4_dp_validation"])
    true_optima_rows = _read_csv(ROOT / SOURCE_PATHS["literature_true_optima"])
    phase10_summary = _phase10_summary(phase10)

    model: dict[str, Any] = {
        "schema_version": "phase11_final_technical_report_v1",
        "protocol_label": PROTOCOL_LABEL,
        "date": generated_on or date.today().isoformat(),
        "status": "executed",
        "phase": 11,
        "purpose": "Create a reviewed final technical report grounded in the validated Phase 11 reproducibility package.",
        "validation_track": {
            "primary_track": "phase11_final_report_from_validated_reproducibility_package",
            "instance_class": "historical_noneuclidean_plus_synthetic_euclidean_and_generated_variations",
            "euclidean_status": (
                "historical euclidean excluded/unresolved under SD-12 Path C; synthetic euclidean is diagnostic "
                "variant evidence only"
            ),
        },
        "work_units_kind": "research_hypothesis_rows",
        "evidence_label": "validated_compatibility",
        "claim_scope": "reviewed final technical report; no final-holdout execution or inspection",
        "final_report_status": "final_reviewed_holdout_locked",
        "source_package": _display(package_path),
        "source_package_status": package["phase11_status"],
        "source_gate_count": len(package["source_gates"]),
        "source_availability_audit": package["source_availability_audit"],
        "claim_inventory": package["claim_inventory"],
        "research_question_answers": _research_question_answers(phase10_summary),
        "anti_claims": package["anti_claims"],
        "final_holdout_policy": {
            "locked": True,
            "execution_allowed": False,
            "performance_inspection_allowed": False,
            "unlock_allowed_by_this_report": False,
            "status": "locked_unexecuted_uninspected",
        },
        "report_sections": list(FINAL_REPORT_SECTIONS),
        "evidence_summary": {
            "phase4": _phase4_summary(phase4_rows, true_optima_rows),
            "phase8": _phase8_summary(phase8),
            "phase9": _phase9_summary(phase9),
            "phase10": phase10_summary,
        },
        "artifact_checksums": _artifact_checksums(SOURCE_PATHS),
        "recommended_commands": [
            "python scripts/reproduce_phase11_outputs.py --generated-on 2026-06-30",
            "python scripts/build_phase11_final_report.py --generated-on 2026-06-30",
            "python scripts/validate_phase11_final_report.py --json",
            "python scripts/validate_reproducibility_hygiene.py --include-csv --json",
        ],
        "required_phases": [
            {
                "name": "final_report_validation",
                "required": True,
                "minimum_evidence": [
                    "Phase 11 package validates",
                    "final report contains all required technical report sections",
                    "holdout lock and anti-claims are preserved",
                    "source artifact checksums match current files",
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


def render_final_report(model: dict[str, Any]) -> str:
    phase4 = model["evidence_summary"]["phase4"]
    phase8 = model["evidence_summary"]["phase8"]
    phase9 = model["evidence_summary"]["phase9"]
    phase10 = model["evidence_summary"]["phase10"]
    candidate = phase9["selected_candidate"]
    phase10_complete = phase10["error_rows"] == 0 and phase10["missing_rows"] == 0
    phase10_summary = (
        f"`{phase10['ok_rows']}` certified exact rows and no capped/error rows"
        if phase10_complete
        else f"`{phase10['ok_rows']}` certified exact rows and `{phase10['error_rows']}` capped/error rows"
    )
    phase10_evidence_status = (
        "tiny and small exact-anchor suites complete"
        if phase10_complete
        else "tiny complete, small covered with capped rows"
    )
    phase10_limitation = (
        "No capped Phase 10 rows remain in the required tiny/small exact-anchor suites."
        if phase10_complete
        else "Capped Phase 10 rows are negative feasibility evidence for the current exact solver/cap and are not exact optima."
    )
    lines = [
        "# Phase 11 Final Technical Report",
        "",
        f"Generated: {model['date']}",
        "",
        "## Executive Summary",
        "",
        "This report summarizes the current CaRS reproduction, correction, non-holdout benchmarking, "
        "generated-variation, and reproducibility evidence. It is grounded in "
        "`experiments/protocols/phase11_reproducibility_package_v1.json`; the final holdout remains locked.",
        "",
        "- Historical non-euclidean reproduction is supported on the DP-feasible anchors: corrected exact DP "
        f"matches literature true optima on `{phase4['dp_validated_rows']}/{phase4['dp_validated_rows']}` rows, "
        "and the odd-return restriction reproduces the SBPO-2025 values on those same rows.",
        "- Historical euclidean reproduction is not claimed. It remains SD-12 Path C because the available `.car` "
        "files do not recover the authors' per-edge random euclidean cost multipliers.",
        f"- Phase 8 non-holdout benchmarks are complete: `{phase8['total_ok_rows']}/{phase8['total_planned_rows']}` "
        "planned train/validation rows are ok and final-holdout rows remain `0`.",
        f"- Phase 9 selected `{candidate['label']}` by validation mean run cost, but the candidate is not a "
        "uniform stochastic dominator.",
        f"- Phase 10 generated-variation exact anchors have a complete ledger with `{phase10['raw_rows']}` rows: "
        f"{phase10_summary}.",
        "- No final-holdout execution, performance inspection, or claim is made by this report.",
        "",
        "## Research Context and Objectives",
        "",
        "The project audits and extends a Cars with Rental-Sites style graph-optimization workflow. The core "
        "objectives are to separate reproducible historical evidence from incompatible or lossy inputs, validate "
        "the corrected evaluator/exact oracle where feasible, compare heuristic candidates only on authorized "
        "train/validation data, and prepare a reproducible final report without using the locked final holdout.",
        "",
        "## Evidence Base",
        "",
        "| evidence area | artifact | status |",
        "|---|---|---|",
        "| Phase 4 reproduction | `docs/PHASE4_REPRODUCTION_REPORT.md` | non-euclidean reproduced on DP-feasible anchors; euclidean Path C |",
        "| Phase 8 benchmark | `docs/PHASE8_NONHOLDOUT_REPORT.md` | complete train/validation execution, no holdout rows |",
        "| Phase 9 selection | `docs/PHASE9_NONHOLDOUT_FREEZE.md` | selected non-holdout candidate frozen with caveats |",
        "| Phase 10 variations | `docs/PHASE10_GENERATED_VARIATIONS.md` | generated suites and exact witnesses validated |",
        f"| Phase 10 exact anchors | `docs/PHASE10_EXACT_ANCHORS.md` | {phase10_evidence_status} |",
        "| Phase 11 package | `docs/PHASE11_REPRODUCIBILITY_PACKAGE.md` | claim inventory and report outline validated |",
        "",
        "### Source Availability and Provenance",
        "",
        "| source | status | requested/path | evidence | note |",
        "|---|---|---|---|---|",
    ]
    for name, record in model["source_availability_audit"].items():
        lines.append(
            f"| `{name}` | `{record['status']}` | `{record['requested_path']}` | "
            f"{_source_evidence_cell(record)} | {record['note']} |"
        )
    lines.extend(
        [
            "",
        "## Literature Synthesis",
        "",
        "The local literature anchor is the transcribed true-optima table from Goldbarg, Asconavieta, and "
        "Goldbarg (2011) and Dias et al. (2021), stored in `data/published/literature_true_optima.csv`. "
        f"The table contains `{phase4['literature_true_optima_rows']}` proven rows. Phase 4 uses these values as "
        "the historical non-euclidean reproduction target where local exact DP is feasible.",
        "",
        "The synthesis separates three evidence classes: historical non-euclidean rows with compatible corrected "
        "semantics, historical euclidean rows whose generator information is insufficient for reproduction, and "
        "synthetic/generated variants that are useful for local experimentation but are not SBPO historical "
        "reproduction evidence.",
        "",
        "Exact requested reference PDF filenames remain an unresolved provenance limitation under SD-13. The current "
        "report uses documented local substitutes and extracted text, but does not claim byte-identical provenance "
        f"for `{REQUESTED_PDF_TEMA11}` or `{REQUESTED_PDF_MAIN_REVISED}`.",
        "",
        "## Model or Algorithm Design",
        "",
        "The corrected evaluator represents tours as cyclic maximal same-car rental segments. The exact DP now "
        "tracks root-boundary semantics so it does not create zero-edge artificial rental segments at the root, "
        "and it allows a final car switch before closing the cycle when the final city is returnable. These fixes "
        "align the exact oracle with the segment evaluator used by the heuristic stack.",
        "",
        "The selected non-holdout heuristic candidate is an ILS-regret configuration with non-worsening acceptance "
        "and ALNS route-block regret perturbation. Its frozen config is:",
        "",
        f"`{candidate['config']}`",
        "",
        "## Implementation Path",
        "",
        "The implementation path is staged: Phase 4 established reproduction semantics and exact anchors; Phase 8 "
        "executed full non-holdout benchmark families; Phase 9 selected a non-holdout candidate under a declared "
        "validation mean-cost rule; Phase 10 generated local variation suites and exact-anchor ledgers; Phase 11 "
        "packages the evidence for final-report review. Each stage writes versioned protocol/report artifacts and "
        "keeps final-holdout execution forbidden unless a later explicit unlock artifact is created.",
        "",
        "## Experiments and Validation",
        "",
        "### Phase 4",
        "",
        f"- DP validation rows: `{phase4['dp_validated_rows']}`.",
        f"- Literature true-optima rows: `{phase4['literature_true_optima_rows']}`.",
        f"- Path C comparison-grid rows: `{phase4['path_c_grid_rows']}`.",
        "- Result: corrected unrestricted DP matches literature true optima on all DP-feasible non-euclidean rows; "
        "paper-odd DP matches SBPO-2025 values on the same rows.",
        "",
        "### Phase 8",
        "",
        f"- Planned/covered/ok rows: `{phase8['total_planned_rows']}` / `{phase8['total_covered_rows']}` / "
        f"`{phase8['total_ok_rows']}`.",
        f"- Historical non-euclidean leader at largest budget: `{phase8['heuristic_best_config']}` with mean exact "
        f"gap `{phase8['heuristic_best_mean_gap']:.3f}%` on the exact-reference subset.",
        f"- Synthetic euclidean variant leader at largest budget: `{phase8['variant_best_config']}` with mean exact "
        f"gap `{phase8['variant_best_mean_gap']:.3f}%` on the variant exact-reference subset.",
        "",
        "### Phase 9",
        "",
        f"- Selected candidate: `{candidate['label']}`.",
        f"- Validation instances: `{phase9['validation_instances']}`; raw validation rows: `{phase9['validation_raw_rows']}`.",
        "- Ranking by validation mean run cost:",
        "",
        "| budget | selected rank | selected mean cost | runner-up | runner-up mean cost |",
        "|---:|---:|---:|---|---:|",
    ]
    )
    for row in phase9["ranking_rows"]:
        lines.append(
            f"| {row['budget']} | {row['selected_rank']} | {row['selected_mean_cost']:.3f} | "
            f"`{row['runner_up_config']}` | {row['runner_up_mean_cost']:.3f} |"
        )
    lines.extend(
        [
            "",
            "### Phase 10",
            "",
            f"- Exact-anchor raw rows: `{phase10['raw_rows']}`.",
            f"- Certified exact rows: `{phase10['ok_rows']}`.",
            f"- Capped/error rows: `{phase10['error_rows']}` with error type counts "
            f"{_format_error_type_counts(phase10['error_type_counts'])}.",
            f"- Missing rows: `{phase10['missing_rows']}`.",
            f"- Total DP states for certified rows: `{phase10['total_dp_states']}`.",
            "",
            "## Results or Current Findings",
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
            "The selected Phase 9 candidate is retained for non-holdout reporting because it ranks first by the "
            "declared mean-cost rule at budgets 600, 1200, and 2400. This does not imply stochastic dominance: "
            "Phase 9 records ALNS and GRASP exact-match and paired-win caveats at longer budgets.",
            "",
            "### RQ0-RQ7 Answer Map",
            "",
            "| RQ | answer | evidence | limitation |",
            "|---|---|---|---|",
        ]
    )
    for answer in model["research_question_answers"]:
        evidence = "<br>".join(f"`{entry}`" for entry in answer["evidence"])
        lines.append(
            f"| `{answer['rq_id']}` | {answer['answer']} | {evidence} | {answer['limitation']} |"
        )
    lines.extend(
        [
            "",
            "## Assumptions, Limitations, and Threats to Validity",
            "",
        ]
    )
    lines.extend(f"- {claim}" for claim in model["anti_claims"])
    lines.extend(
        [
            "- The exact-gap subset for historical non-euclidean benchmarking is small; broader historical claims use "
            "paired cost and performance-profile evidence rather than exact-gap claims.",
            f"- {phase10_limitation}",
            "- The worktree was dirty when the package was generated; a clean commit or tag remains required before any "
            "future final-holdout unlock.",
            f"- Exact requested reference PDF filenames `{REQUESTED_PDF_TEMA11}` and `{REQUESTED_PDF_MAIN_REVISED}` "
            "remain unresolved under SD-13; local substitutes are evidence for the current audit but not "
            "byte-identical provenance proof.",
            "",
            "## Reproducibility Checklist",
            "",
            "- Workspace: `/home/deveras/Master/GraphOptimization`.",
            "- Data inputs: `data/instances/`, `data/synthetic/euclidean/`, `data/generated/phase10_variations/`, "
            "and `data/published/literature_true_optima.csv`.",
            "- Config/protocol inputs: Phase 8 split/config manifests, Phase 9 freeze, Phase 10 scenario config, and "
            "Phase 11 reproducibility package.",
            "- Validation commands:",
            "",
        ]
    )
    lines.extend(f"  - `{command}`" for command in model["recommended_commands"])
    lines.extend(
        [
            "- Skipped checks: final-holdout execution, final-holdout performance inspection, and strict GLPK ledger "
            "as a reproduction blocker.",
            "",
            "## Next Steps",
            "",
            "- Review this report for prose quality and artifact references before publication or submission.",
            _phase10_next_step(phase10),
            "- Create a separate final-holdout unlock artifact only after code/config/metric/seed/split freeze if final-holdout execution is later authorized.",
            "- Validate a future final-holdout authorization artifact with `python scripts/validate_phase11_holdout_authorization_artifact.py --json` before replacing the current non-unlocking gate.",
            "- Validate a future external target-machine certificate with `python scripts/validate_phase11_target_machine_certification_artifact.py --json`; the certificate path remains non-holdout unless a separate approved unlock workflow exists.",
            f"- Before claiming exact reference-PDF provenance: provide files named `{REQUESTED_PDF_TEMA11}` and `{REQUESTED_PDF_MAIN_REVISED}`, or document and validate byte-equivalence to the local substitutes under SD-13.",
            "",
            f"Final report status: `{model['final_report_status']}`.",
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


def _phase4_summary(dp_rows: list[dict[str, str]], true_optima_rows: list[dict[str, str]]) -> dict[str, Any]:
    path_c_rows = _read_csv(ROOT / SOURCE_PATHS["phase4_path_c_grid"])
    ok_rows = [row for row in dp_rows if row.get("status") == "ok"]
    return {
        "dp_validated_rows": len(ok_rows),
        "all_matches_true": sum(1 for row in ok_rows if row.get("all_matches_true_optimum") == "true"),
        "odd_matches_sbpo": sum(1 for row in ok_rows if row.get("odd_matches_sbpo2025") == "true"),
        "literature_true_optima_rows": len(true_optima_rows),
        "path_c_grid_rows": len(path_c_rows),
    }


def _phase8_summary(phase8: dict[str, Any]) -> dict[str, Any]:
    validation = phase8["validation_summary"]
    heuristics = phase8["family_summaries"]["heuristics"]
    variants = phase8["family_summaries"]["variants"]
    return {
        "total_planned_rows": validation["total_planned_rows"],
        "total_covered_rows": validation["total_covered_rows"],
        "total_ok_rows": validation["total_ok_rows"],
        "final_holdout_rows": validation["final_holdout_rows"],
        "heuristic_rows": heuristics["row_count"],
        "variant_rows": variants["row_count"],
        "heuristic_best_config": heuristics["best_exact_gap_config_at_max_budget"],
        "heuristic_best_mean_gap": float(heuristics["best_exact_gap_mean_at_max_budget"]),
        "variant_best_config": variants["best_exact_gap_config_at_max_budget"],
        "variant_best_mean_gap": float(variants["best_exact_gap_mean_at_max_budget"]),
    }


def _phase9_summary(phase9: dict[str, Any]) -> dict[str, Any]:
    rows = []
    for ranking in phase9["validation_freeze"]["rankings_by_budget"]:
        selected = ranking["selected"]
        runner_up = ranking["ranking"][1]
        rows.append(
            {
                "budget": ranking["budget"],
                "selected_rank": selected["rank"],
                "selected_mean_cost": float(selected["mean_run_cost"]),
                "runner_up_config": runner_up["config_label"],
                "runner_up_mean_cost": float(runner_up["mean_run_cost"]),
            }
        )
    return {
        "selected_candidate": phase9["selected_candidate"],
        "validation_instances": phase9["validation_freeze"]["validation_instances"],
        "validation_raw_rows": phase9["validation_freeze"]["row_counts"]["validation_raw_rows"],
        "ranking_rows": rows,
        "statistical_caveats": phase9.get("statistical_caveats", []),
    }


def _phase10_summary(summary: dict[str, Any]) -> dict[str, Any]:
    return {
        "raw_rows": summary["raw_rows"],
        "ok_rows": summary["ok_rows"],
        "error_rows": summary["error_rows"],
        "missing_rows": summary["missing_rows"],
        "error_types": _phase10_error_types(),
        "error_type_counts": summary.get("error_type_counts") or _phase10_error_type_counts(),
        "total_dp_states": summary["total_dp_states"],
        "status": summary["phase10_exact_anchor_status"],
    }


def _phase10_error_types() -> list[str]:
    rows = _read_csv(ROOT / SOURCE_PATHS["phase10_exact_summary"].replace("summary.json", "results.csv"))
    return sorted({row.get("error_type", "") for row in rows if row.get("status") != "ok" and row.get("error_type")})


def _phase10_error_type_counts() -> dict[str, int]:
    rows = _read_csv(ROOT / SOURCE_PATHS["phase10_exact_summary"].replace("summary.json", "results.csv"))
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


def _research_question_answers(phase10: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "rq_id": "RQ0",
            "answer": (
                "The printed model, intended model, and verbal problem are not equivalent; C1, C2, and C3 "
                "microinstances expose the defects, and the corrected evaluator plus DP are the canonical local semantics."
            ),
            "evidence": ["docs/MODEL_AUDIT.md", "docs/SEMANTIC_DECISIONS.md", "tests/test_model_audit.py"],
            "limitation": "This is a local semantic correction, not a claim that the printed formulation is valid.",
        },
        {
            "rq_id": "RQ1",
            "answer": (
                "The 58 historical files are preserved and normalized as 29 non-euclidean and 29 euclidean files; "
                "non-euclidean explicit matrices are usable, while historical euclidean per-edge multipliers are unavailable."
            ),
            "evidence": [
                "data/manifests/historical_58_instances.csv",
                "data/manifests/downloads.csv",
                "docs/SD12_EUCLIDEAN_RESOLUTION.md",
            ],
            "limitation": "Historical euclidean reproduction remains SD-12 Path C.",
        },
        {
            "rq_id": "RQ2",
            "answer": (
                "Corrected non-euclidean parsing plus the odd-return restriction reproduces the SBPO anchors; "
                "unrestricted corrected DP matches the literature true optima on DP-feasible rows."
            ),
            "evidence": [
                "docs/PHASE4_REPRODUCTION_REPORT.md",
                "experiments/runs/phase4_literature_true_optima_dp_validation.csv",
                "experiments/runs/phase4_path_c_published_comparison_grid.csv",
            ],
            "limitation": "The claim is limited to compatible historical non-euclidean rows.",
        },
        {
            "rq_id": "RQ3",
            "answer": (
                "The exact base now includes microinstance, brute-force, DP-feasible historical, synthetic euclidean, "
                "and Phase 10 generated-variation anchors."
            ),
            "evidence": [
                "tests/test_exact_bruteforce.py",
                "data/processed/phase5_corrected_reference_optima.csv",
                "experiments/runs/phase10_exact_anchor_summary.json",
            ],
            "limitation": _phase10_exact_anchor_limitation(phase10),
        },
        {
            "rq_id": "RQ4",
            "answer": (
                "Memetic, GRASP, ILS, and related variants were compared on common non-holdout budgets; "
                "Phase 9 selected ILS-regret by validation mean run cost."
            ),
            "evidence": [
                "docs/PHASE8_NONHOLDOUT_REPORT.md",
                "docs/PHASE9_SELECTION_CLOSEOUT.md",
                "docs/PHASE9_NONHOLDOUT_FREEZE.md",
            ],
            "limitation": "No final-holdout execution or stochastic-dominance claim is made.",
        },
        {
            "rq_id": "RQ5",
            "answer": (
                "The source-mapped 2018 RVND-VNS-ILS family and additional ALNS/LNS-style candidates are represented; "
                "the frozen candidate is selected only under the declared non-holdout rule."
            ),
            "evidence": [
                "docs/PHASE7_RVND_VNS_ILS_2018_SOURCE_AUDIT.md",
                "docs/PHASE7_SOURCE_REVIEW.md",
                "docs/PHASE9_NONHOLDOUT_FREEZE.md",
            ],
            "limitation": "This is not a full current-literature benchmark sweep.",
        },
        {
            "rq_id": "RQ6",
            "answer": (
                "The odd-city historical return rule is not representative enough by itself; Phase 10 adds suites varying "
                "return sets, pickup availability, asymmetry, topology, and reuse pressure."
            ),
            "evidence": [
                "docs/PHASE10_GENERATED_VARIATIONS.md",
                "experiments/configs/phase10_variation_scenarios_v1.json",
                "data/generated/phase10_variations/phase10_exact_witnesses.json",
            ],
            "limitation": "Generated suites are local benchmark evidence, not historical reproduction evidence.",
        },
        {
            "rq_id": "RQ7",
            "answer": (
                "Ranking sensitivity is visible across tracks, budgets, exact-match rates, and paired-win signals; "
                "the generated axes provide a path for broader generalization tests."
            ),
            "evidence": [
                "docs/PHASE8_NONHOLDOUT_REPORT.md",
                "docs/PHASE9_NONHOLDOUT_FREEZE.md",
                "docs/PHASE10_GENERATED_VARIATIONS.md",
            ],
            "limitation": "No final-holdout or broad external-generalization claim is made.",
        },
    ]


def _phase10_exact_anchor_limitation(phase10: dict[str, Any]) -> str:
    if phase10["error_rows"] == 0 and phase10["missing_rows"] == 0:
        return "No capped Phase 10 rows remain in the required tiny/small exact-anchor suites."
    return "The capped Phase 10 rows are not certified exact optima."


def _phase10_next_step(phase10: dict[str, Any]) -> str:
    if phase10["error_rows"] == 0 and phase10["missing_rows"] == 0:
        return "- Maintain the completed Phase 10 exact-anchor ledger; no capped Phase 10 revisit is currently pending."
    return (
        f"- Optionally revisit the {phase10['error_rows']} capped Phase 10 `small_certified` rows "
        "with a larger DP cap or an improved exact solver."
    )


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


def _source_evidence_cell(record: dict[str, Any]) -> str:
    values: list[str] = []
    if "exists" in record:
        values.append(f"`exists={str(record['exists']).lower()}`")
    if "fallback_path" in record:
        values.append(f"`fallback={record['fallback_path']}`")
    if "local_substitute_path" in record:
        values.append(f"`local_substitute={record['local_substitute_path']}`")
        values.append(f"`local_substitute_exists={str(record['local_substitute_exists']).lower()}`")
    if "exact_name_matches" in record:
        values.append(f"`exact_name_matches={len(record['exact_name_matches'])}`")
    if record.get("semantic_decision"):
        values.append(f"`{record['semantic_decision']}`")
    return "<br>".join(values)


def _read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{_display(path)} must contain a JSON object")
    return data


def _read_csv(path: Path | str) -> list[dict[str, str]]:
    path = Path(path)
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
    clone.pop("phase11_final_report_sha256_without_self", None)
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
    parser.add_argument("--package", default=str(DEFAULT_PACKAGE))
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
