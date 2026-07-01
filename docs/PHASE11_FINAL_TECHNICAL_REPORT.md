# Phase 11 Final Technical Report

Generated: 2026-06-30

## Executive Summary

This report summarizes the current CaRS reproduction, correction, non-holdout benchmarking, generated-variation, and reproducibility evidence. It is grounded in `experiments/protocols/phase11_reproducibility_package_v1.json`; the final holdout remains locked.

- Historical non-euclidean reproduction is supported on the DP-feasible anchors: corrected exact DP matches literature true optima on `4/4` rows, and the odd-return restriction reproduces the SBPO-2025 values on those same rows.
- Historical euclidean reproduction is not claimed. It remains SD-12 Path C because the available `.car` files do not recover the authors' per-edge random euclidean cost multipliers.
- Phase 8 non-holdout benchmarks are complete: `43200/43200` planned train/validation rows are ok and final-holdout rows remain `0`.
- Phase 9 selected `phase9_ils_regret_i60_nonworsening` by validation mean run cost, but the candidate is not a uniform stochastic dominator.
- Phase 10 generated-variation exact anchors have a complete ledger with `134` rows: `134` certified exact rows and no capped/error rows.
- No final-holdout execution, performance inspection, or claim is made by this report.

## Research Context and Objectives

The project audits and extends a Cars with Rental-Sites style graph-optimization workflow. The core objectives are to separate reproducible historical evidence from incompatible or lossy inputs, validate the corrected evaluator/exact oracle where feasible, compare heuristic candidates only on authorized train/validation data, and prepare a reproducible final report without using the locked final holdout.

## Evidence Base

| evidence area | artifact | status |
|---|---|---|
| Phase 4 reproduction | `docs/PHASE4_REPRODUCTION_REPORT.md` | non-euclidean reproduced on DP-feasible anchors; euclidean Path C |
| Phase 8 benchmark | `docs/PHASE8_NONHOLDOUT_REPORT.md` | complete train/validation execution, no holdout rows |
| Phase 9 selection | `docs/PHASE9_NONHOLDOUT_FREEZE.md` | selected non-holdout candidate frozen with caveats |
| Phase 10 variations | `docs/PHASE10_GENERATED_VARIATIONS.md` | generated suites and exact witnesses validated |
| Phase 10 exact anchors | `docs/PHASE10_EXACT_ANCHORS.md` | tiny and small exact-anchor suites complete |
| Phase 11 package | `docs/PHASE11_REPRODUCIBILITY_PACKAGE.md` | claim inventory and report outline validated |

### Source Availability and Provenance

| source | status | requested/path | evidence | note |
|---|---|---|---|---|
| `extracted_paper_text` | `present_used` | `paper/extracted/paper.txt` | `exists=true` | extracted paper text used for model-audit and table-extraction evidence |
| `fallback_project_spec` | `present_used` | `PROJECT_SPEC_CARS.md` | `exists=true` | project-local fallback specification used by audits and reports |
| `named_task_fallback_project_spec` | `missing_project_local_copy_used` | `ESPECIFICACAO_PROJETO_CARS.md` | `exists=false` | exact named task fallback is absent; project-local spec copy remains present and used |
| `preferred_project_spec` | `missing_allowed_by_fallback` | `docs/PROJECT_SPEC_CARS.md` | `exists=false`<br>`fallback=PROJECT_SPEC_CARS.md` | preferred docs path is absent; the project-local spec copy is used while the named task fallback path is also absent |
| `requested_pdf_main_revised_1` | `exact_filename_missing_local_substitute_present` | `main_revised-1.pdf` | `local_substitute=paper/sbc_cars_report/main_revised.pdf`<br>`local_substitute_exists=true`<br>`exact_name_matches=0`<br>`SD-13` | exact requested filename is absent; local main_revised PDF is documented as a substitute |
| `requested_pdf_tema11_3` | `exact_filename_missing_local_substitute_present` | `Tema11-3.pdf` | `local_substitute=paper/source/Tema11-1---87f1b3c3-7173-4d5b-9bf2-8fdfe3ec5a74.pdf`<br>`local_substitute_exists=true`<br>`exact_name_matches=0`<br>`SD-13` | exact requested filename is absent; local Tema11 source PDF is documented as a substitute |

## Literature Synthesis

The local literature anchor is the transcribed true-optima table from Goldbarg, Asconavieta, and Goldbarg (2011) and Dias et al. (2021), stored in `data/published/literature_true_optima.csv`. The table contains `18` proven rows. Phase 4 uses these values as the historical non-euclidean reproduction target where local exact DP is feasible.

The synthesis separates three evidence classes: historical non-euclidean rows with compatible corrected semantics, historical euclidean rows whose generator information is insufficient for reproduction, and synthetic/generated variants that are useful for local experimentation but are not SBPO historical reproduction evidence.

Exact requested reference PDF filenames remain an unresolved provenance limitation under SD-13. The current report uses documented local substitutes and extracted text, but does not claim byte-identical provenance for `Tema11-3.pdf` or `main_revised-1.pdf`.

## Model or Algorithm Design

The corrected evaluator represents tours as cyclic maximal same-car rental segments. The exact DP now tracks root-boundary semantics so it does not create zero-edge artificial rental segments at the root, and it allows a final car switch before closing the cycle when the final city is returnable. These fixes align the exact oracle with the segment evaluator used by the heuristic stack.

The selected non-holdout heuristic candidate is an ILS-regret configuration with non-worsening acceptance and ALNS route-block regret perturbation. Its frozen config is:

`phase9_ils_regret_i60_nonworsening:60:2:1:greedy:2:default:non_worsening:alns_route_block_regret`

## Implementation Path

The implementation path is staged: Phase 4 established reproduction semantics and exact anchors; Phase 8 executed full non-holdout benchmark families; Phase 9 selected a non-holdout candidate under a declared validation mean-cost rule; Phase 10 generated local variation suites and exact-anchor ledgers; Phase 11 packages the evidence for final-report review. Each stage writes versioned protocol/report artifacts and keeps final-holdout execution forbidden unless a later explicit unlock artifact is created.

## Experiments and Validation

### Phase 4

- DP validation rows: `4`.
- Literature true-optima rows: `18`.
- Path C comparison-grid rows: `290`.
- Result: corrected unrestricted DP matches literature true optima on all DP-feasible non-euclidean rows; paper-odd DP matches SBPO-2025 values on the same rows.

### Phase 8

- Planned/covered/ok rows: `43200` / `43200` / `43200`.
- Historical non-euclidean leader at largest budget: `phase8_ils_regret_control` with mean exact gap `0.548%` on the exact-reference subset.
- Synthetic euclidean variant leader at largest budget: `phase8_alns_lns_segment_dp` with mean exact gap `2.324%` on the variant exact-reference subset.

### Phase 9

- Selected candidate: `phase9_ils_regret_i60_nonworsening`.
- Validation instances: `27`; raw validation rows: `21870`.
- Ranking by validation mean run cost:

| budget | selected rank | selected mean cost | runner-up | runner-up mean cost |
|---:|---:|---:|---|---:|
| 600 | 1 | 3497.377 | `phase8_ils_regret_control` | 3508.579 |
| 1200 | 1 | 3178.273 | `phase8_ils_regret_control` | 3206.788 |
| 2400 | 1 | 3111.101 | `phase8_ils_regret_control` | 3162.383 |

### Phase 10

- Exact-anchor raw rows: `134`.
- Certified exact rows: `134`.
- Capped/error rows: `0` with error type counts `none`.
- Missing rows: `0`.
- Total DP states for certified rows: `260925944`.

## Results or Current Findings

| claim | status | limitation |
|---|---|---|
| `historical_noneuclidean_reproduction` | supported | historical euclidean is excluded under SD-12 Path C |
| `historical_euclidean_path_c` | limitation_documented | lost per-edge random multipliers make historical euclidean optima unrecoverable from `.car` files |
| `phase8_nonholdout_benchmark` | supported_nonholdout_only | train/validation evidence only; no final-holdout claim |
| `phase9_selected_candidate` | selected_nonholdout_candidate | phase9_ils_regret_i60_nonworsening is not a uniform stochastic dominator |
| `phase10_generated_variation_exact_anchors` | complete_tiny_small_exact_anchor_ledger | all required tiny/small generated-variation exact-anchor rows are certified |
| `source_provenance_inputs` | residual_provenance_gap | project-local spec and local PDF/text evidence are present and used, but the exact named task fallback spec `ESPECIFICACAO_PROJETO_CARS.md` and exact requested PDF filenames Tema11-3.pdf and main_revised-1.pdf remain absent |

The selected Phase 9 candidate is retained for non-holdout reporting because it ranks first by the declared mean-cost rule at budgets 600, 1200, and 2400. This does not imply stochastic dominance: Phase 9 records ALNS and GRASP exact-match and paired-win caveats at longer budgets.

### RQ0-RQ7 Answer Map

| RQ | answer | evidence | limitation |
|---|---|---|---|
| `RQ0` | The printed model, intended model, and verbal problem are not equivalent; C1, C2, and C3 microinstances expose the defects, and the corrected evaluator plus DP are the canonical local semantics. | `docs/MODEL_AUDIT.md`<br>`docs/SEMANTIC_DECISIONS.md`<br>`tests/test_model_audit.py` | This is a local semantic correction, not a claim that the printed formulation is valid. |
| `RQ1` | The 58 historical files are preserved and normalized as 29 non-euclidean and 29 euclidean files; non-euclidean explicit matrices are usable, while historical euclidean per-edge multipliers are unavailable. | `data/manifests/historical_58_instances.csv`<br>`data/manifests/downloads.csv`<br>`docs/SD12_EUCLIDEAN_RESOLUTION.md` | Historical euclidean reproduction remains SD-12 Path C. |
| `RQ2` | Corrected non-euclidean parsing plus the odd-return restriction reproduces the SBPO anchors; unrestricted corrected DP matches the literature true optima on DP-feasible rows. | `docs/PHASE4_REPRODUCTION_REPORT.md`<br>`experiments/runs/phase4_literature_true_optima_dp_validation.csv`<br>`experiments/runs/phase4_path_c_published_comparison_grid.csv` | The claim is limited to compatible historical non-euclidean rows. |
| `RQ3` | The exact base now includes microinstance, brute-force, DP-feasible historical, synthetic euclidean, and Phase 10 generated-variation anchors. | `tests/test_exact_bruteforce.py`<br>`data/processed/phase5_corrected_reference_optima.csv`<br>`experiments/runs/phase10_exact_anchor_summary.json` | No capped Phase 10 rows remain in the required tiny/small exact-anchor suites. |
| `RQ4` | Memetic, GRASP, ILS, and related variants were compared on common non-holdout budgets; Phase 9 selected ILS-regret by validation mean run cost. | `docs/PHASE8_NONHOLDOUT_REPORT.md`<br>`docs/PHASE9_SELECTION_CLOSEOUT.md`<br>`docs/PHASE9_NONHOLDOUT_FREEZE.md` | No final-holdout execution or stochastic-dominance claim is made. |
| `RQ5` | The source-mapped 2018 RVND-VNS-ILS family and additional ALNS/LNS-style candidates are represented; the frozen candidate is selected only under the declared non-holdout rule. | `docs/PHASE7_RVND_VNS_ILS_2018_SOURCE_AUDIT.md`<br>`docs/PHASE7_SOURCE_REVIEW.md`<br>`docs/PHASE9_NONHOLDOUT_FREEZE.md` | This is not a full current-literature benchmark sweep. |
| `RQ6` | The odd-city historical return rule is not representative enough by itself; Phase 10 adds suites varying return sets, pickup availability, asymmetry, topology, and reuse pressure. | `docs/PHASE10_GENERATED_VARIATIONS.md`<br>`experiments/configs/phase10_variation_scenarios_v1.json`<br>`data/generated/phase10_variations/phase10_exact_witnesses.json` | Generated suites are local benchmark evidence, not historical reproduction evidence. |
| `RQ7` | Ranking sensitivity is visible across tracks, budgets, exact-match rates, and paired-win signals; the generated axes provide a path for broader generalization tests. | `docs/PHASE8_NONHOLDOUT_REPORT.md`<br>`docs/PHASE9_NONHOLDOUT_FREEZE.md`<br>`docs/PHASE10_GENERATED_VARIATIONS.md` | No final-holdout or broad external-generalization claim is made. |

## Assumptions, Limitations, and Threats to Validity

- This package is not final-holdout execution approval.
- Do not report final-holdout performance.
- Do not claim historical euclidean reproduction; it remains SD-12 Path C.
- Do not treat synthetic euclidean or generated variation rows as SBPO historical reproduction evidence.
- Do not report exact gaps for capped Phase 10 exact-anchor rows.
- Do not describe the Phase 9 selected candidate as a uniform stochastic dominator.
- Local reference-PDF substitutes are not claimed byte-identical to the exact requested filenames.
- The exact-gap subset for historical non-euclidean benchmarking is small; broader historical claims use paired cost and performance-profile evidence rather than exact-gap claims.
- No capped Phase 10 rows remain in the required tiny/small exact-anchor suites.
- The worktree was dirty when the package was generated; a clean commit or tag remains required before any future final-holdout unlock.
- Exact requested reference PDF filenames `Tema11-3.pdf` and `main_revised-1.pdf` remain unresolved under SD-13; local substitutes are evidence for the current audit but not byte-identical provenance proof.

## Reproducibility Checklist

- Workspace: `/home/deveras/Master/GraphOptimization`.
- Data inputs: `data/instances/`, `data/synthetic/euclidean/`, `data/generated/phase10_variations/`, and `data/published/literature_true_optima.csv`.
- Config/protocol inputs: Phase 8 split/config manifests, Phase 9 freeze, Phase 10 scenario config, and Phase 11 reproducibility package.
- Validation commands:

  - `python scripts/reproduce_phase11_outputs.py --generated-on 2026-06-30`
  - `python scripts/build_phase11_final_report.py --generated-on 2026-06-30`
  - `python scripts/validate_phase11_final_report.py --json`
  - `python scripts/validate_reproducibility_hygiene.py --include-csv --json`
- Skipped checks: final-holdout execution, final-holdout performance inspection, and strict GLPK ledger as a reproduction blocker.

## Next Steps

- Review this report for prose quality and artifact references before publication or submission.
- Maintain the completed Phase 10 exact-anchor ledger; no capped Phase 10 revisit is currently pending.
- Create a separate final-holdout unlock artifact only after code/config/metric/seed/split freeze if final-holdout execution is later authorized.
- Validate a future final-holdout authorization artifact with `python scripts/validate_phase11_holdout_authorization_artifact.py --json` before replacing the current non-unlocking gate.
- Validate a future external target-machine certificate with `python scripts/validate_phase11_target_machine_certification_artifact.py --json`; the certificate path remains non-holdout unless a separate approved unlock workflow exists.
- Before claiming exact reference-PDF provenance: provide files named `Tema11-3.pdf` and `main_revised-1.pdf`, or document and validate byte-equivalence to the local substitutes under SD-13.

Final report status: `final_reviewed_holdout_locked`.
