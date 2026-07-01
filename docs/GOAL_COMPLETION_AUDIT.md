# Goal Completion Audit

Generated: 2026-06-30

## Scope and Anti-Claims

This audit maps the canonical CaRS objective to current evidence. It is not a final-holdout performance claim, and the final holdout remains locked, unexecuted, and uninspected.

- This is not a final-holdout performance claim.
- This audit does not authorize, execute, inspect, or unlock the final holdout.
- This audit does not claim the full project goal is complete.
- Historical euclidean reproduction remains excluded under SD-12 Path C.
- The project-local spec copy is not claimed byte-identical to absent requested spec paths.
- Local reference-PDF substitutes are not claimed byte-identical to the exact requested filenames.
- Published article values are not treated as certified optima unless backed by solver OPTIMAL status or exact proof.
- External target-machine certification is not claimed from a local handoff artifact.

## Source Availability

| source | status | requested/path | evidence | note |
|---|---|---|---|---|
| `preferred_project_spec` | `missing_allowed_by_fallback` | `docs/PROJECT_SPEC_CARS.md` | `exists=false`<br>`fallback=PROJECT_SPEC_CARS.md`<br>`named_fallback=ESPECIFICACAO_PROJETO_CARS.md`<br>`named_fallback_exists=false` | preferred docs path is absent; the project-local spec copy is used while the named task fallback path is also absent |
| `named_task_fallback_project_spec` | `missing_project_local_copy_used` | `ESPECIFICACAO_PROJETO_CARS.md` | `exists=false`<br>`project_local=PROJECT_SPEC_CARS.md`<br>`project_local_exists=true` | exact named task fallback is absent; project-local spec copy remains present and used |
| `fallback_project_spec` | `present_used` | `PROJECT_SPEC_CARS.md` | `exists=true`<br>`source_mode=project_local_canonical_copy_used`<br>`provenance_residuals=3` | project-local fallback specification used by audits and reports |
| `requested_pdf_tema11_3` | `exact_filename_missing_local_substitute_present` | `Tema11-3.pdf` | `local_substitute=paper/source/Tema11-1---87f1b3c3-7173-4d5b-9bf2-8fdfe3ec5a74.pdf`<br>`local_substitute_exists=true`<br>`exact_name_matches=0`<br>`SD-13` | exact requested filename is absent; local Tema11 source PDF is documented as a substitute |
| `requested_pdf_main_revised_1` | `exact_filename_missing_local_substitute_present` | `main_revised-1.pdf` | `local_substitute=paper/sbc_cars_report/main_revised.pdf`<br>`local_substitute_exists=true`<br>`exact_name_matches=0`<br>`SD-13` | exact requested filename is absent; local main_revised PDF is documented as a substitute |
| `extracted_paper_text` | `present_used` | `paper/extracted/paper.txt` | `exists=true` | extracted paper text used for model-audit and table-extraction evidence |

## Completion Blockers

| blocker | status | path | reason |
|---|---|---|---|
| `final_holdout_authorization_missing` | `missing` | `experiments/configs/phase11_final_holdout_unlock_authorization.json` | explicit canonical authorization is required before any final-holdout execution or inspection; draft artifact(s) `experiments/configs/phase11_final_holdout_unlock_authorization.DRAFT.json` are ignored for completion |
| `external_target_machine_certification_missing` | `missing` | `experiments/runs/phase11_target_machine_certification.json` | external rerun certification is required before claiming target-machine reproducibility |
| `requested_pdf_tema11_3_exact_filename_missing` | `missing_exact_filename` | `Tema11-3.pdf` | exact requested reference PDF filename is absent; local substitute `paper/source/Tema11-1---87f1b3c3-7173-4d5b-9bf2-8fdfe3ec5a74.pdf` remains SD-13 provenance-limited |
| `requested_pdf_main_revised_1_exact_filename_missing` | `missing_exact_filename` | `main_revised-1.pdf` | exact requested reference PDF filename is absent; local substitute `paper/sbc_cars_report/main_revised.pdf` remains SD-13 provenance-limited |

## Mandatory Principles Audit

| principle | status | evidence | note |
|---|---|---|---|
| `semantic_profile_separation` | `verified` | `docs/SEMANTIC_DECISIONS.md`<br>`docs/PHASE4_REPRODUCTION_REPORT.md` | historical and corrected semantics are separated and labeled |
| `published_values_not_certified_optima` | `verified` | `docs/MODEL_AUDIT.md`<br>`data/published/literature_true_optima.csv` | article values are not promoted to certified optima without exact or solver proof |
| `no_fabrication` | `verified` | `docs/SD12_EUCLIDEAN_RESOLUTION.md`<br>`docs/SYNTHETIC_EUCLIDEAN_VARIANT.md` | historical euclidean reproduction is explicitly not claimed from lossy files |
| `no_optimality_without_certificate` | `verified` | `src/graph_optimization/exact.py`<br>`docs/PHASE10_EXACT_ANCHORS.md` | exact claims are tied to DP/bruteforce/OPTIMAL evidence |
| `final_holdout_non_tuning` | `verified_locked` | `experiments/configs/phase8_instance_split_manifest_v1.json`<br>`experiments/configs/phase9_nonholdout_freeze_v1.json`<br>`phase11_holdout_locked_no_unlock_authorization` | final holdout remains locked and unavailable for tuning |
| `raw_results_preserved` | `verified` | `data/raw/Instancias-CaRS.zip`<br>`experiments/runs`<br>`docs/reproducibility/reproducibility-artifact-index.md` | raw inputs, run outputs, and artifact index are preserved separately from generated reports |

## Phase Completion Audit

| phase | status | evidence | remaining gap |
|---|---|---|---|
| `phase0_formal_audit` | `verified` | `docs/MODEL_AUDIT.md`<br>`docs/SEMANTIC_DECISIONS.md`<br>`tests/test_cars.py` | none for documented model defects and semantic decisions |
| `phase1_data` | `verified` | `scripts/fetch_carslib.py`<br>`scripts/normalize_instances.py`<br>`data/raw/Instancias-CaRS.zip`<br>`data/manifests/historical_58_instances.csv`<br>`data/processed/instance_profile.csv`<br>`tests/test_data_phase.py` | none for current archived raw/normalized historical instance inventory |
| `phase2_semantic_core_oracles` | `verified` | `src/graph_optimization/cars.py`<br>`src/graph_optimization/exact.py`<br>`tests/test_exact.py`<br>`tests/test_exact_bruteforce.py` | none for current evaluator/bruteforce/DP oracle contract |
| `phase3_glpk` | `verified_with_limitation` | `models/glpk/paper_literal.mod`<br>`models/glpk/corrected_position_segment.mod`<br>`scripts/run_glpk_profile_sweep.py`<br>`scripts/validate_phase4_completion.py` | strict all-cell GLPK optimality remains nonblocking; Phase 4 reproduction is anchored by exact DP and labeled GLPK incumbent/gap evidence |
| `phase4_reproduction` | `verified` | `docs/PHASE4_REPRODUCTION_REPORT.md`<br>`data/published/sbpo2025_results.csv`<br>`data/published/literature_true_optima.csv`<br>`phase4_reproduction_complete` | none for SD-12 Path C noneuclidean reproduction claim; historical euclidean is not claimed |
| `phase5_memetic` | `verified` | `src/graph_optimization/memetic.py`<br>`experiments/protocols/phase5_memetic_historical_anchor_30run_v1.json`<br>`phase5_memetic_complete` | none for local implementation and diagnostic anchors; original authors' code remains unavailable |
| `phase6_grasp_ils` | `verified` | `src/graph_optimization/grasp_vnd.py`<br>`src/graph_optimization/ils.py`<br>`experiments/protocols/phase6_grasp_ils_telemetry_smoke_v1.json`<br>`phase6_grasp_ils_smoke_complete` | none for telemetry smoke and implementation gate; no final-holdout performance is claimed |
| `phase7_additional_algorithms` | `verified` | `docs/PHASE7_SOURCE_REVIEW.md`<br>`docs/PHASE7_RVND_VNS_ILS_2018_SOURCE_AUDIT.md`<br>`experiments/protocols/phase7_rvnd_vns_ils_2018_source_mapped_smoke_v1.json`<br>`phase7_additional_algorithms_complete` | none for source-mapped smoke gate; no performance-promotion claim is made |
| `phase8_benchmark_statistics` | `verified_locked` | `docs/PHASE8_BENCHMARK_PROTOCOLS.md`<br>`docs/PHASE8_NONHOLDOUT_REPORT.md`<br>`experiments/configs/phase8_instance_split_manifest_v1.json`<br>`phase8_nonholdout_report_and_freeze_validated` | final_holdout split remains locked and excluded from non-holdout statistics |
| `phase9_iterative_improvement` | `verified_locked` | `docs/PHASE9_ITERATIVE_IMPROVEMENT.md`<br>`docs/PHASE9_NONHOLDOUT_FREEZE.md`<br>`experiments/configs/phase9_nonholdout_freeze_v1.json`<br>`phase9_selected_candidate_freeze_validated` | selected candidate is frozen without final-holdout inspection |
| `phase10_instances_variations` | `verified` | `docs/PHASE10_GENERATED_VARIATIONS.md`<br>`docs/PHASE10_EXACT_ANCHORS.md`<br>`experiments/runs/phase10_exact_anchor_results.csv`<br>`134 exact-anchor rows certified` | none for current tiny/small exact anchors and generated variation suite |
| `phase11_reproducibility_report` | `future_gated` | `docs/PHASE11_REPRODUCIBILITY_PACKAGE.md`<br>`docs/PHASE11_FINAL_TECHNICAL_REPORT.md`<br>`docs/PHASE11_CLOSEOUT_AUDIT.md`<br>`phase11_closeout_validated_holdout_locked`<br>`phase11_holdout_locked_no_unlock_authorization`<br>`phase11_target_machine_handoff_ready_holdout_locked` | requires explicit final-holdout authorization and external target-machine certification before a full-goal completion claim |

## Source Gates

| gate | completion | status | evidence |
|---|---|---|---|
| `phase4_reproduction` | `phase4_reproduction_complete` | `passed` | `docs/PHASE4_REPRODUCTION_REPORT.md` and Phase 4 validator |
| `phase5_memetic` | `phase5_memetic_complete` | `passed` | `scripts/validate_phase5_completion.py` |
| `phase6_grasp_ils` | `phase6_grasp_ils_smoke_complete` | `passed` | `scripts/validate_phase6_completion.py` |
| `phase7_additional_algorithms` | `phase7_additional_algorithms_complete` | `passed` | `scripts/validate_phase7_completion.py` |
| `phase8_benchmark_protocols` | `phase8_readiness_manifests_ready` | `readiness_manifests_ready_holdout_locked` | `docs/PHASE8_BENCHMARK_PROTOCOLS.md` and Phase 8 manifests |
| `phase8_nonholdout_freeze` | `phase8_nonholdout_report_and_freeze_validated` | `nonholdout_report_freeze_validated_holdout_locked` | `docs/PHASE8_NONHOLDOUT_REPORT.md` and non-holdout freeze |
| `phase9_train_validation_readiness` | `phase9_train_validation_readiness_validated` | `ready_for_cycle_1_train_tuning` | `docs/PHASE9_ITERATIVE_IMPROVEMENT.md` and train/validation analysis |
| `phase9_selected_candidate_freeze` | `phase9_selected_candidate_freeze_validated` | `selected_nonholdout_candidate_frozen_holdout_locked` | `docs/PHASE9_NONHOLDOUT_FREEZE.md` and selected-candidate freeze |
| `phase10_generated_variations` | `phase10_variation_suite_validated` | `generated_variation_suites_ready` | `docs/PHASE10_GENERATED_VARIATIONS.md` and variation manifest |
| `phase10_exact_anchor_ledger` | `phase10_exact_anchor_ledger_validated` | `tiny_and_small_exact_anchors_complete` | `docs/PHASE10_EXACT_ANCHORS.md` and exact-anchor ledger |
| `phase11_reproduction_manifest` | `phase11_reproduction_manifest_validated` | `phase11_reproduction_manifest_validated` | `experiments/runs/phase11_reproduction_manifest.json` |
| `phase11_closeout_audit` | `phase11_closeout_audit_validated` | `phase11_closeout_validated_holdout_locked` | `docs/PHASE11_CLOSEOUT_AUDIT.md` and closeout protocol |
| `phase11_holdout_unlock_gate` | `phase11_holdout_unlock_gate_validated` | `phase11_holdout_locked_no_unlock_authorization` | `docs/PHASE11_HOLDOUT_UNLOCK_GATE.md` and non-unlocking gate |
| `phase11_target_machine_handoff` | `phase11_target_machine_handoff_validated` | `phase11_target_machine_handoff_ready_holdout_locked` | `docs/PHASE11_TARGET_MACHINE_HANDOFF.md` and handoff protocol |

## Holdout and External Certification

- Holdout gate status: `phase11_holdout_locked_no_unlock_authorization`.
- Final-holdout execution allowed: `false`.
- Final-holdout performance inspection allowed: `false`.
- External target-machine handoff status: `phase11_target_machine_handoff_ready_holdout_locked`.
- External target-machine certification remains absent.
- Missing authorization artifact: `experiments/configs/phase11_final_holdout_unlock_authorization.json`.
- Missing target-machine certificate: `experiments/runs/phase11_target_machine_certification.json`.
- Phase 11 closeout status: `phase11_closeout_validated_holdout_locked`.
- Phase 11 reproduction manifest checksum artifacts: `23`.

## Future Evidence Readiness

| evidence | role | artifact | completion | issues | valid for completion | safety flags |
|---|---|---|---|---:|---|---|
| `live_holdout_authorization` | `live_missing_artifact` | `experiments/configs/phase11_final_holdout_unlock_authorization.json` | `not_ready` | `1` | `false` | `valid_for_completion=false`<br>`authorization_artifact_valid=false`<br>`final_holdout_unlocked=false`<br>`unlock_decision_written=false` |
| `draft_holdout_authorization` | `draft_artifact_negative_control` | `experiments/configs/phase11_final_holdout_unlock_authorization.DRAFT.json` | `not_ready` | `1` | `false` | `valid_for_completion=false`<br>`authorization_artifact_valid=false`<br>`final_holdout_unlocked=false`<br>`unlock_decision_written=false` |
| `live_target_machine_certificate` | `live_missing_artifact` | `experiments/runs/phase11_target_machine_certification.json` | `not_ready` | `1` | `false` | `valid_for_completion=false`<br>`target_machine_certification_artifact_valid=false`<br>`final_holdout_unlocked=false`<br>`external_target_machine_certified=false` |
| `holdout_authorization_template` | `safe_template_negative_control` | `docs/templates/phase11_final_holdout_unlock_authorization.template.json` | `not_ready` | `7` | `false` | `valid_for_completion=false`<br>`authorization_artifact_valid=false`<br>`final_holdout_unlocked=false`<br>`unlock_decision_written=false` |
| `target_machine_certificate_template` | `safe_template_negative_control` | `docs/templates/phase11_target_machine_certification.template.json` | `not_ready` | `11` | `false` | `valid_for_completion=false`<br>`target_machine_certification_artifact_valid=false`<br>`final_holdout_unlocked=false`<br>`external_target_machine_certified=false` |
| `live_reference_pdf_tema11_3` | `live_missing_artifact` | `Tema11-3.pdf` | `not_ready` | `1` | `false` | `valid_for_completion=false`<br>`reference_pdf_provenance_valid=false`<br>`requested_pdf_exact_filename_present=false`<br>`requested_pdf_exact_name_found_in_workspace=false`<br>`exact_name_match_count=0`<br>`requested_pdf_header_valid=false`<br>`local_substitute_present=true`<br>`local_substitute_pdf_header_valid=true`<br>`byte_equivalent_to_local_substitute=false` |
| `live_reference_pdf_main_revised_1` | `live_missing_artifact` | `main_revised-1.pdf` | `not_ready` | `1` | `false` | `valid_for_completion=false`<br>`reference_pdf_provenance_valid=false`<br>`requested_pdf_exact_filename_present=false`<br>`requested_pdf_exact_name_found_in_workspace=false`<br>`exact_name_match_count=0`<br>`requested_pdf_header_valid=false`<br>`local_substitute_present=true`<br>`local_substitute_pdf_header_valid=true`<br>`byte_equivalent_to_local_substitute=false` |

## Recommended Commands

- `python scripts/build_goal_completion_audit.py --generated-on 2026-06-30`
- `python scripts/validate_goal_completion_audit.py --json`
- `python scripts/validate_phase11_closeout_audit.py --json`
- `python scripts/validate_phase11_holdout_unlock_gate.py --json`
- `python scripts/validate_phase11_target_machine_handoff.py --json`
- `python scripts/validate_phase11_reproduction_manifest.py --json`
- `python scripts/validate_phase11_holdout_authorization_artifact.py --json`
- `python scripts/validate_phase11_target_machine_certification_artifact.py --json`
- `python scripts/validate_project_spec_provenance.py --json`
- `python scripts/validate_reference_pdf_provenance.py --json`
- `python scripts/validate_reproducibility_hygiene.py --include-csv --json`

## Completion Status

Goal audit status: `goal_completion_audit_validated_future_gated`.
Overall goal complete: `false`.
Reason: The reproducibility closeout is validated, but the full project goal is not complete because final-holdout execution requires an explicit authorization artifact and external target-machine rerun certification remains absent, and exact requested reference PDF filenames remain unresolved under SD-13.
