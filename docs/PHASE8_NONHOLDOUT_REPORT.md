# Phase 8 Non-Holdout Benchmark Report

Generated: 2026-06-29

## Scope and Anti-Claims

This report summarizes Phase 8 train/validation evidence only. The final holdout remains locked, unexecuted, and uninspected.

- Non-holdout train/validation evidence only.
- Final holdout remains locked and uninspected.
- Historical euclidean reproduction remains closed under SD-12 Path C.
- Synthetic euclidean rows are variant evidence, not historical euclidean reproduction.
- Rows without exact references must not report exact gaps.
- GLPK TIME_LIMIT or ERROR incumbents are not optimality certificates.
- This snapshot is not a final algorithm-selection claim for the locked holdout.

## Coverage

- Execution status: `complete_nonholdout_execution`.
- Planned/covered/ok rows: `43200` / `43200` / `43200`.
- Pending rows: `0`.
- Official artifacts: `phase8_corrected_heuristic_benchmark_*` and `phase8_variant_benchmark_*`.
- Validation split only: train and validation rows are present; final holdout rows are `0`.

## Freeze Snapshot

- Freeze status: `nonholdout_analysis_frozen_holdout_locked`.
- Phase 9 gate status: `ready_for_train_validation_improvement_cycle`.
- Git HEAD: `554ba09bfd3304957b9065a2dbceff6b4f1f06f0`.
- Worktree dirty at snapshot time: `True`.
- Clean commit/tag is still required before any final-holdout execution approval.
- Config manifest SHA-256: `29f1f401f97be9798aa4e88ed5b7a5dc0e38bb00d1648a916b7ef0c54f213efa`.
- Split manifest SHA-256: `b6d58e771094148284deff8280e9f5e312df54221de81ee1b4254907a72148df`.
- Protocol SHA-256: `09c826c1e9e7d4e295fb4509433c934873a3de2c9411492545435a21f7341632`.

## Historical Non-Euclidean Findings

Track `historical_noneuclidean` has `15840` rows, `15840` ok rows, `2880` exact-gap rows, and budgets `[600, 1200, 2400]`.

| Rank | Config | Mean gap % | 95% CI | Exact refs | Track runs | tau<=1.05 | tau<=1.10 |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | `phase8_ils_regret_control` | 0.548 | [0.000, 1.715] | 4 | 660 | 0.752 | 0.885 |
| 2 | `phase8_alns_lns_segment_dp` | 0.837 | [0.072, 1.827] | 4 | 660 | 0.761 | 0.894 |
| 3 | `phase8_grasp_vnd_control` | 0.974 | [0.000, 4.814] | 4 | 660 | 0.589 | 0.723 |
| 4 | `phase8_ils_block_control` | 0.988 | [0.131, 2.209] | 4 | 660 | 0.648 | 0.812 |
| 5 | `phase8_gvns_rvnd_hybrid_control` | 1.060 | [0.072, 2.310] | 4 | 660 | 0.645 | 0.789 |
| 6 | `phase8_rvnd_vns_ils_2018` | 1.401 | [0.340, 3.020] | 4 | 660 | 0.565 | 0.761 |
| 7 | `phase8_memetic_corrected_profile_default` | 1.628 | [0.661, 2.641] | 4 | 660 | 0.445 | 0.724 |
| 8 | `phase8_rvnd_vns_ils_2018_source_mapped` | 70.222 | [41.097, 105.515] | 4 | 660 | 0.000 | 0.005 |

Interpretation: the exact-gap table is restricted to the four DP/literature-anchored non-euclidean instances. Performance-profile columns use all historical non-holdout instances in the track.

## Synthetic Euclidean Variant Findings

Track `synthetic_euclidean_variant` has `27360` rows, `27360` ok rows, `13680` exact-gap rows, and budgets `[600, 1200, 2400]`.

| Rank | Config | Mean gap % | 95% CI | Exact refs | Track runs | tau<=1.05 | tau<=1.10 |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | `phase8_alns_lns_segment_dp` | 2.324 | [1.199, 3.624] | 19 | 1140 | 0.597 | 0.752 |
| 2 | `phase8_grasp_vnd_control` | 3.456 | [1.640, 5.519] | 19 | 1140 | 0.454 | 0.587 |
| 3 | `phase8_ils_regret_control` | 13.594 | [10.889, 16.298] | 19 | 1140 | 0.067 | 0.243 |
| 4 | `phase8_memetic_corrected_profile_default` | 16.794 | [13.090, 20.644] | 19 | 1140 | 0.042 | 0.114 |
| 5 | `phase8_rvnd_vns_ils_2018` | 18.369 | [14.966, 22.440] | 19 | 1140 | 0.042 | 0.123 |
| 6 | `phase8_gvns_rvnd_hybrid_control` | 20.029 | [15.165, 24.520] | 19 | 1140 | 0.027 | 0.115 |
| 7 | `phase8_ils_block_control` | 22.965 | [18.294, 27.513] | 19 | 1140 | 0.010 | 0.061 |
| 8 | `phase8_rvnd_vns_ils_2018_source_mapped` | 56.586 | [48.466, 65.676] | 19 | 1140 | 0.000 | 0.004 |

Interpretation: this is a seeded synthetic FULL_MATRIX variant derived from the resolved euclidean rule. It is not evidence for the lost historical euclidean cost matrices.

## Phase 9 Implications

- Historical non-euclidean exact-subset leader at the largest budget: `phase8_ils_regret_control`.
- Synthetic euclidean variant exact-subset leader at the largest budget: `phase8_alns_lns_segment_dp`.
- The GRASP/ILS top-2 aspiration is not yet uniformly achieved across both non-holdout tracks; Phase 9 remains an improvement and ablation phase, not a holdout-reporting phase.
- Use train for tuning and validation for selection; keep final_holdout_locked rows out of all Phase 9 performance inspection.
- Preserve the current Phase 8 raw outputs as append-only baseline evidence.

## Validation Evidence

- `python scripts/validate_phase8_benchmark_protocols.py --json`
- `python scripts/validate_phase8_nonholdout_results.py --json`
- `python scripts/validate_phase8_nonholdout_freeze.py --json`

## Limitations

- The historical non-euclidean exact-gap subset is small; claims over the full historical track should use paired cost comparisons and performance profiles, not exact gaps.
- Wilcoxon is recorded as not computed without SciPy in the current statistics artifacts; paired exact sign tests, Holm correction, and paired mean-delta effect sizes are available.
- Source-mapped RVND-VNS-ILS 2018 evidence remains diagnostic and negative under these local settings; it is not a proof that the original method is weak.
- Final-holdout execution remains blocked until a later explicit unlock artifact confirms code/config/metric/seed freeze after Phase 9 selection.
