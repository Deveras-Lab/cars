# Phase 9 Iterative Improvement Plan

Generated: 2026-06-29

## Scope and Lock

Phase 9 starts from the Phase 8 non-holdout freeze and uses only train and validation rows. The final holdout remains locked, unexecuted, and uninspected.

- Do not execute or inspect final_holdout_locked rows during Phase 9.
- Do not tune on validation; validation is for selection after train-only tuning.
- Do not claim a Phase 9 candidate is final-holdout top-2 before holdout execution is explicitly unlocked.
- Do not treat synthetic euclidean variants as historical euclidean reproduction.
- Do not report exact gaps where exact_reference_status is unavailable.
- Do not promote a component without paired ablation evidence.

## Metric Definitions

- Primary metric: `mean_per_instance_normalized_gap_auc_over_budget`.
- `observed_best_gap_auc_percent`: percent excess over the best observed mean non-holdout cost at the same split, instance, and budget; this is not an exact optimality gap.
- `exact_gap_auc_percent`: exact-gap AUC only where compatible exact references exist.
- Train is for tuning; validation is for selection after settings are frozen.

## Train Validation Baseline

- Rows analyzed: `43200`.
- Families: `heuristics, variants`.
- Budgets: `[600, 1200, 2400]`.

### heuristics / train

| Observed Rank | Config | Observed AUC % | Exact AUC % | Exact refs | Instances | Rows |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | `phase8_ils_regret_control` | 0.360 | 1.014 | 2 | 11 | 990 |
| 2 | `phase8_ils_block_control` | 2.063 | 1.243 | 2 | 11 | 990 |
| 3 | `phase8_alns_lns_segment_dp` | 2.304 | 1.491 | 2 | 11 | 990 |
| 4 | `phase8_gvns_rvnd_hybrid_control` | 3.494 | 1.386 | 2 | 11 | 990 |
| 5 | `phase8_memetic_corrected_profile_default` | 5.167 | 2.022 | 2 | 11 | 990 |
| 6 | `phase8_rvnd_vns_ils_2018` | 5.826 | 2.210 | 2 | 11 | 990 |
| 7 | `phase8_grasp_vnd_control` | 6.141 | 0.964 | 2 | 11 | 990 |
| 8 | `phase8_rvnd_vns_ils_2018_source_mapped` | 88.072 | 63.764 | 2 | 11 | 990 |

### heuristics / validation

| Observed Rank | Config | Observed AUC % | Exact AUC % | Exact refs | Instances | Rows |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | `phase8_ils_regret_control` | 0.094 | 0.657 | 2 | 11 | 990 |
| 2 | `phase8_ils_block_control` | 1.892 | 0.693 | 2 | 11 | 990 |
| 3 | `phase8_alns_lns_segment_dp` | 2.617 | 0.857 | 2 | 11 | 990 |
| 4 | `phase8_gvns_rvnd_hybrid_control` | 3.102 | 1.012 | 2 | 11 | 990 |
| 5 | `phase8_memetic_corrected_profile_default` | 5.633 | 1.805 | 2 | 11 | 990 |
| 6 | `phase8_rvnd_vns_ils_2018` | 6.378 | 1.856 | 2 | 11 | 990 |
| 7 | `phase8_grasp_vnd_control` | 7.708 | 2.636 | 2 | 11 | 990 |
| 8 | `phase8_rvnd_vns_ils_2018_source_mapped` | 95.551 | 84.793 | 2 | 11 | 990 |

### variants / train

| Observed Rank | Config | Observed AUC % | Exact AUC % | Exact refs | Instances | Rows |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | `phase8_alns_lns_segment_dp` | 0.263 | 4.432 | 11 | 22 | 1980 |
| 2 | `phase8_grasp_vnd_control` | 4.444 | 7.046 | 11 | 22 | 1980 |
| 3 | `phase8_ils_regret_control` | 9.622 | 13.568 | 11 | 22 | 1980 |
| 4 | `phase8_rvnd_vns_ils_2018` | 14.834 | 21.786 | 11 | 22 | 1980 |
| 5 | `phase8_gvns_rvnd_hybrid_control` | 14.974 | 21.212 | 11 | 22 | 1980 |
| 6 | `phase8_ils_block_control` | 16.081 | 23.555 | 11 | 22 | 1980 |
| 7 | `phase8_memetic_corrected_profile_default` | 18.078 | 20.165 | 11 | 22 | 1980 |
| 8 | `phase8_rvnd_vns_ils_2018_source_mapped` | 129.124 | 55.918 | 11 | 22 | 1980 |

### variants / validation

| Observed Rank | Config | Observed AUC % | Exact AUC % | Exact refs | Instances | Rows |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | `phase8_alns_lns_segment_dp` | 2.172 | 4.180 | 8 | 16 | 1440 |
| 2 | `phase8_ils_regret_control` | 7.870 | 13.067 | 8 | 16 | 1440 |
| 3 | `phase8_grasp_vnd_control` | 8.142 | 6.918 | 8 | 16 | 1440 |
| 4 | `phase8_gvns_rvnd_hybrid_control` | 17.827 | 21.647 | 8 | 16 | 1440 |
| 5 | `phase8_ils_block_control` | 18.117 | 22.383 | 8 | 16 | 1440 |
| 6 | `phase8_rvnd_vns_ils_2018` | 18.754 | 21.035 | 8 | 16 | 1440 |
| 7 | `phase8_memetic_corrected_profile_default` | 19.223 | 18.869 | 8 | 16 | 1440 |
| 8 | `phase8_rvnd_vns_ils_2018_source_mapped` | 89.044 | 55.130 | 8 | 16 | 1440 |

## Phase 9 Cycle Queue

- `phase9_cycle01_grasp_car_aware_construction`: `mh_grasp_car_aware_construction`; status `planned`; train `train`, validation `validation`.
- `phase9_cycle02_ils_gvns_route_segment_confirmation`: `mh_gvns_route_segment_order`; status `planned`; train `train`, validation `validation`.
- `phase9_cycle03_parameter_racing_confirmation`: `mh_parameter_racing_confirmation`; status `planned_after_candidate_family_freeze`; train `train`, validation `validation`.
- `phase9_cycle04_component_ablation_and_prune`: `mh_matheuristic_segment_repair`; status `planned_optional`; train `train`, validation `validation`.

## Decision Rules

- Maximum hypothesis cycles: `8`.
- Promotion rule: A candidate may proceed only if train gains do not disappear on validation, paired direction does not contradict the hypothesis, and component ablations support the claimed mechanism.
- Removal rule: Remove or disable components whose ablation shows no robust train/validation gain or whose cost accounting explains the apparent improvement.
- Any Phase 9 candidate remains non-holdout evidence until a separate final-holdout unlock and execution exists.

## Validation Commands

- `python scripts/validate_phase8_nonholdout_freeze.py --json`
- `python scripts/build_phase9_train_validation_analysis.py --generated-on 2026-06-29`
- `python scripts/validate_phase9_readiness.py --json`
