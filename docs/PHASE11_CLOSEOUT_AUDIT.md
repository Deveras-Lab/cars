# Phase 11 Closeout Audit

Generated: 2026-06-30

## Scope and Anti-Claims

This closeout audit records the current validated evidence and the remaining gaps. It is not a goal-completion claim, and the final holdout remains locked, unexecuted, and uninspected.

- This closeout audit is not a goal-completion claim.
- This closeout audit is not final-holdout execution approval.
- Do not report final-holdout performance from this artifact.
- Do not claim historical euclidean reproduction; it remains SD-12 Path C.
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

## Validated Gate Matrix

| gate | status | evidence |
|---|---|---|
| `phase4_reproduction` | `phase4_reproduction_complete` | `docs/PHASE4_REPRODUCTION_REPORT.md` and Phase 4 validation artifacts |
| `phase8_nonholdout_freeze` | `phase8_nonholdout_report_and_freeze_validated` | `docs/PHASE8_NONHOLDOUT_REPORT.md` and `phase8_nonholdout_freeze_v1.json` |
| `phase9_selected_candidate_freeze` | `phase9_selected_candidate_freeze_validated` | `docs/PHASE9_NONHOLDOUT_FREEZE.md` and `phase9_nonholdout_freeze_v1.json` |
| `phase10_generated_variations` | `phase10_variation_suite_validated` | `docs/PHASE10_GENERATED_VARIATIONS.md` and generated variation manifest |
| `phase10_exact_anchor_ledger` | `phase10_exact_anchor_ledger_validated` | `docs/PHASE10_EXACT_ANCHORS.md` and exact-anchor raw ledger |
| `phase11_reproducibility_package` | `phase11_reproducibility_package_validated` | `docs/PHASE11_REPRODUCIBILITY_PACKAGE.md` and Phase 11 package protocol |
| `phase11_final_technical_report` | `phase11_final_technical_report_validated` | `docs/PHASE11_FINAL_TECHNICAL_REPORT.md` and final-report protocol |
| `phase11_environment_snapshot` | `phase11_environment_snapshot_validated` | `docs/PHASE11_ENVIRONMENT_SNAPSHOT.md`, `requirements-phase11-lock.txt`, and environment protocol |
| `phase11_container_build_certification` | `phase11_container_certification_validated` | `docs/PHASE11_CONTAINER_BUILD_CERTIFICATION.md` and container certification JSON |
| `phase11_holdout_unlock_gate` | `phase11_holdout_unlock_gate_validated` | `docs/PHASE11_HOLDOUT_UNLOCK_GATE.md` and holdout unlock gate protocol |
| `phase11_target_machine_handoff` | `phase11_target_machine_handoff_validated` | `docs/PHASE11_TARGET_MACHINE_HANDOFF.md` and target-machine handoff protocol |

## Phase 11 Objective Audit

| requirement | status | evidence | remaining gap |
|---|---|---|---|
| `phase11_reproducibility_package` | `verified` | `docs/PHASE11_REPRODUCIBILITY_PACKAGE.md`<br>`experiments/protocols/phase11_reproducibility_package_v1.json`<br>`reproducibility_package_ready_holdout_locked` | none for the package artifact; broader Phase 11 environment items are audited separately |
| `phase11_final_technical_report` | `verified` | `docs/PHASE11_FINAL_TECHNICAL_REPORT.md`<br>`experiments/protocols/phase11_final_technical_report_v1.json`<br>`final_reviewed_holdout_locked` | none for the reviewed final-report artifact; final-holdout execution remains separately locked |
| `phase11_environment_and_versions` | `verified_residual` | `docs/PHASE11_ENVIRONMENT_SNAPSHOT.md`<br>`experiments/protocols/phase11_environment_snapshot_v1.json`<br>`docs/PHASE11_CONTAINER_BUILD_CERTIFICATION.md`<br>`experiments/runs/phase11_container_build_certification.json`<br>`requirements-phase11-lock.txt`<br>`containers/phase11-reproducibility/Dockerfile`<br>`docs/PHASE11_TARGET_MACHINE_HANDOFF.md`<br>`experiments/protocols/phase11_target_machine_handoff_v1.json`<br>`containers/glpk-4.55/Dockerfile`<br>`Cargo.lock`<br>`pyproject.toml`<br>`83 locked Python package lines`<br>`phase11_container_build_certified_holdout_locked`<br>`phase11_target_machine_handoff_ready_holdout_locked` | current-host environment snapshot, CPU fingerprint, Python lock snapshot, and Phase 11 container build/run certification plus target-machine handoff are validated; external target-machine rerun certification and final-holdout unlock remain future-gated |
| `phase11_regenerate_tables_and_figures` | `verified` | `scripts/reproduce_phase11_outputs.py`<br>`scripts/validate_phase11_reproduction_manifest.py`<br>`scripts/build_phase11_reproducibility_package.py`<br>`scripts/build_phase11_final_report.py`<br>`scripts/build_phase11_holdout_unlock_gate.py`<br>`scripts/build_phase11_target_machine_handoff.py`<br>`scripts/build_phase11_closeout_audit.py` | none for declared Phase 11 Markdown table regeneration; no Phase 11 figure artifacts are declared in the current report package |
| `phase11_readme_quickstart` | `verified` | `README.md`<br>`Phase 11 Closeout Quickstart` | none for closeout quickstart; full final-holdout reproduction remains locked |
| `phase11_rq0_rq7_reporting` | `verified` | `docs/PHASE11_FINAL_TECHNICAL_REPORT.md`<br>`experiments/protocols/phase11_final_technical_report_v1.json`<br>`8 RQ answers` | none for the explicit RQ0-RQ7 answer map; final-holdout results remain locked and unreported |
| `source_provenance_inputs` | `verified_residual` | `PROJECT_SPEC_CARS.md`<br>`ESPECIFICACAO_PROJETO_CARS.md`<br>`paper/source/Tema11-1---87f1b3c3-7173-4d5b-9bf2-8fdfe3ec5a74.pdf`<br>`paper/sbc_cars_report/main_revised.pdf`<br>`paper/extracted/paper.txt`<br>`SD-13`<br>`project_local_canonical_copy_used`<br>`exact_filename_missing_local_substitute_present`<br>`exact_filename_missing_local_substitute_present` | project-local spec and local PDF/text evidence are present and used, but the exact named task fallback spec `ESPECIFICACAO_PROJETO_CARS.md` and exact requested PDF filenames `Tema11-3.pdf` and `main_revised-1.pdf` remain absent; local substitutes are not byte-identical proof for SD-13 provenance |
| `final_holdout_lock` | `verified_locked` | `experiments/configs/phase8_instance_split_manifest_v1.json`<br>`experiments/configs/phase9_nonholdout_freeze_v1.json`<br>`experiments/protocols/phase11_final_technical_report_v1.json`<br>`experiments/protocols/phase11_holdout_unlock_gate_v1.json`<br>`docs/PHASE11_HOLDOUT_UNLOCK_GATE.md`<br>`phase11_holdout_locked_no_unlock_authorization` | requires explicit authorization before any final-holdout execution |
| `phase10_capped_exact_rows` | `verified` | `docs/PHASE10_EXACT_ANCHORS.md`<br>`experiments/runs/phase10_exact_anchor_summary.json`<br>`0 capped rows` | none; no capped or missing Phase 10 tiny/small exact-anchor rows remain |

## Final Report Evidence

- Phase 11 package status: `reproducibility_package_ready_holdout_locked`.
- Phase 11 final report status: `final_reviewed_holdout_locked`.
- Phase 11 holdout gate status: `phase11_holdout_locked_no_unlock_authorization`.
- Phase 11 target-machine handoff status: `phase11_target_machine_handoff_ready_holdout_locked`.
- Phase 11 environment status: `phase11_environment_snapshot_validated_holdout_locked`.
- Phase 11 container certification status: `phase11_container_build_certified_holdout_locked`.
- Phase 11 container certification tag: `graphopt-phase11-repro:phase11-20260630`.
- Package claim count: `6`.
- Final report section count: `11`.
- Final report RQ answer count: `8`.
- Environment lock package count: `83`.
- Environment non-portable lock entries: `1`.
- Phase 11 reproduction runner: `scripts/reproduce_phase11_outputs.py`.
- Phase 10 exact-anchor ledger: `134` rows, `134` certified, `0` capped Phase 10 rows, `0` missing.
- Phase 10 exact-anchor error type counts: `none`.

## Holdout Lock

- Final holdout remains locked.
- Final-holdout execution allowed: `false`.
- Final-holdout performance inspection allowed: `false`.
- Holdout gate status: `phase11_holdout_locked_no_unlock_authorization`.
- This audit cannot unlock the final holdout.

## Residual Work

- No Phase 10 tiny/small exact-anchor capped-row revisit remains; the current ledger is complete.
- Before any future final-holdout run: provide an explicit authorization artifact and rebuild the holdout unlock gate.
- Before replacing the current non-unlocking gate: validate the authorization artifact with `python scripts/validate_phase11_holdout_authorization_artifact.py --json`.
- Before claiming external target-machine certification: validate the certificate artifact with `python scripts/validate_phase11_target_machine_certification_artifact.py --json`.
- Before claiming exact reference-PDF provenance: provide files named `Tema11-3.pdf` and `main_revised-1.pdf`, or document and validate byte-equivalence to the local substitutes under SD-13.
- Before any future final-holdout run: replace this non-unlocking gate with an approved unlock gate after code/config/metric/seed/split freeze.

## Validation Evidence

- `python scripts/build_phase11_container_certification.py --generated-on 2026-06-30 --tag graphopt-phase11-repro:phase11-20260630`
- `python scripts/build_phase11_holdout_unlock_gate.py --generated-on 2026-06-30`
- `python scripts/build_phase11_target_machine_handoff.py --generated-on 2026-06-30`
- `python scripts/reproduce_phase11_outputs.py --generated-on 2026-06-30`
- `python scripts/validate_phase11_reproduction_manifest.py --json`
- `python scripts/build_phase11_closeout_audit.py --generated-on 2026-06-30`
- `python scripts/validate_phase11_environment_snapshot.py --json`
- `python scripts/validate_phase11_container_certification.py --json`
- `python scripts/validate_phase11_holdout_unlock_gate.py --json`
- `python scripts/validate_phase11_target_machine_handoff.py --json`
- `python scripts/validate_phase11_closeout_audit.py --json`
- `python scripts/validate_phase11_final_report.py --json`
- `python scripts/validate_phase11_reproducibility_package.py --json`
- `python scripts/validate_reproducibility_hygiene.py --include-csv --json`

## Closeout Status

Closeout status: `phase11_closeout_validated_holdout_locked`.
Overall goal complete: `false`.
Reason: This artifact validates the current closeout audit. It does not prove the full project goal complete because final-holdout execution, external target-machine rerun certification, and exact requested reference PDF filename provenance remain unresolved.
