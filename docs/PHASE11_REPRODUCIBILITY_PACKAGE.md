# Phase 11 Reproducibility Package

Generated: 2026-06-30

## Scope and Anti-Claims

This package prepares the final technical report from validated non-holdout and generated-variation evidence. The final holdout remains locked, unexecuted, and uninspected.

- This package is not final-holdout execution approval.
- Do not report final-holdout performance.
- Do not claim historical euclidean reproduction; it remains SD-12 Path C.
- Do not treat synthetic euclidean or generated variation rows as SBPO historical reproduction evidence.
- Do not report exact gaps for capped Phase 10 exact-anchor rows.
- Do not describe the Phase 9 selected candidate as a uniform stochastic dominator.
- Local reference-PDF substitutes are not claimed byte-identical to the exact requested filenames.

## Source Availability

| source | status | requested/path | evidence | note |
|---|---|---|---|---|
| `preferred_project_spec` | `missing_allowed_by_fallback` | `docs/PROJECT_SPEC_CARS.md` | `exists=false`<br>`fallback=PROJECT_SPEC_CARS.md`<br>`named_fallback=ESPECIFICACAO_PROJETO_CARS.md`<br>`named_fallback_exists=false` | preferred docs path is absent; the project-local spec copy is used while the named task fallback path is also absent |
| `named_task_fallback_project_spec` | `missing_project_local_copy_used` | `ESPECIFICACAO_PROJETO_CARS.md` | `exists=false`<br>`project_local=PROJECT_SPEC_CARS.md`<br>`project_local_exists=true` | exact named task fallback is absent; project-local spec copy remains present and used |
| `fallback_project_spec` | `present_used` | `PROJECT_SPEC_CARS.md` | `exists=true`<br>`source_mode=project_local_canonical_copy_used`<br>`provenance_residuals=3` | project-local fallback specification used by audits and reports |
| `requested_pdf_tema11_3` | `exact_filename_missing_local_substitute_present` | `Tema11-3.pdf` | `local_substitute=paper/source/Tema11-1---87f1b3c3-7173-4d5b-9bf2-8fdfe3ec5a74.pdf`<br>`local_substitute_exists=true`<br>`exact_name_matches=0`<br>`SD-13` | exact requested filename is absent; local Tema11 source PDF is documented as a substitute |
| `requested_pdf_main_revised_1` | `exact_filename_missing_local_substitute_present` | `main_revised-1.pdf` | `local_substitute=paper/sbc_cars_report/main_revised.pdf`<br>`local_substitute_exists=true`<br>`exact_name_matches=0`<br>`SD-13` | exact requested filename is absent; local main_revised PDF is documented as a substitute |
| `extracted_paper_text` | `present_used` | `paper/extracted/paper.txt` | `exists=true` | extracted paper text used for model-audit and table-extraction evidence |

## Gate Evidence Summary

| gate | status | key evidence |
|---|---|---|
| phase4_reproduction | `phase4_reproduction_complete` | `docs/PHASE4_REPRODUCTION_REPORT.md` and Phase 4 validation artifacts |
| phase8_nonholdout_freeze | `phase8_nonholdout_report_and_freeze_validated` | `docs/PHASE8_NONHOLDOUT_REPORT.md` and `phase8_nonholdout_freeze_v1.json` |
| phase9_selected_candidate_freeze | `phase9_selected_candidate_freeze_validated` | `docs/PHASE9_NONHOLDOUT_FREEZE.md` and `phase9_nonholdout_freeze_v1.json` |
| phase10_generated_variations | `phase10_variation_suite_validated` | `docs/PHASE10_GENERATED_VARIATIONS.md` and generated variation manifest |
| phase10_exact_anchor_ledger | `phase10_exact_anchor_ledger_validated` | `docs/PHASE10_EXACT_ANCHORS.md` and exact-anchor raw ledger |

## Claim Inventory

| claim | status | limitation |
|---|---|---|
| `historical_noneuclidean_reproduction` | supported | historical euclidean is excluded under SD-12 Path C |
| `historical_euclidean_path_c` | limitation_documented | lost per-edge random multipliers make historical euclidean optima unrecoverable from `.car` files |
| `phase8_nonholdout_benchmark` | supported_nonholdout_only | train/validation evidence only; no final-holdout claim |
| `phase9_selected_candidate` | selected_nonholdout_candidate | phase9_ils_regret_i60_nonworsening is not a uniform stochastic dominator |
| `phase10_generated_variation_exact_anchors` | complete_tiny_small_exact_anchor_ledger | all required tiny/small generated-variation exact-anchor rows are certified |
| `source_provenance_inputs` | residual_provenance_gap | project-local spec and local PDF/text evidence are present and used, but the exact named task fallback spec `ESPECIFICACAO_PROJETO_CARS.md` and exact requested PDF filenames Tema11-3.pdf and main_revised-1.pdf remain absent |

## Reproducibility Package

- Selected non-holdout candidate: `phase9_ils_regret_i60_nonworsening` (`ils`).
- Selected candidate caveat: not a uniform stochastic dominator; ALNS/GRASP caveats remain reportable.
- Phase 10 exact-anchor ledger: `134` rows, `134` certified, `0` capped/error, `0` missing.
- Phase 10 exact-anchor error type counts: `none`.
- Complete exact-anchor suites: `small_certified, tiny_exact`.
- Artifact checksums are recorded in `experiments/protocols/phase11_reproducibility_package_v1.json`.
- Worktree dirty at package time: `True`.
- A clean commit/tag remains required before any future final-holdout unlock artifact.

## Final Report Outline

- Executive Summary
- Research Context and Objectives
- Evidence Base
- Literature Synthesis
- Model or Algorithm Design
- Implementation Path
- Experiments and Validation
- Results or Current Findings
- Assumptions, Limitations, and Threats to Validity
- Reproducibility Checklist
- Next Steps

## Holdout Lock

- Final holdout remains locked.
- Final-holdout execution allowed: `false`.
- Final-holdout performance inspection allowed: `false`.
- This package cannot unlock the final holdout.

## Validation Evidence

- `python scripts/build_phase11_reproducibility_package.py --generated-on 2026-06-30`
- `python scripts/validate_phase11_reproducibility_package.py --json`
- `python scripts/validate_reproducibility_hygiene.py --include-csv --json`

## Remaining Work

- Maintain or regenerate the reviewed final technical report from this package without adding new unsupported claims.
- Maintain the completed Phase 10 exact-anchor ledger; no capped Phase 10 revisit is currently pending.
- Create a separate holdout unlock artifact only after code/config/metric/seed/split freeze if final-holdout execution is later authorized.
- Validate any future holdout authorization artifact with `python scripts/validate_phase11_holdout_authorization_artifact.py --json` before replacing the current non-unlocking gate.
- Validate any future external target-machine certificate with `python scripts/validate_phase11_target_machine_certification_artifact.py --json`; the certificate must keep `final_holdout_unlocked=false` unless a separate approved holdout workflow exists.
- Before claiming exact reference-PDF provenance: provide files named `Tema11-3.pdf` and `main_revised-1.pdf`, or document and validate byte-equivalence to the local substitutes under SD-13.

Phase 11 status: `reproducibility_package_ready_holdout_locked`.
