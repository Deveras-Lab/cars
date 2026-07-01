# Phase 9 Selection Closeout

Date: 2026-06-29

Status: executed.

This closeout compares the retained Cycle 3 candidate, `phase9_ils_regret_i60_nonworsening`,
against all eight frozen Phase 8 non-holdout controls on the full validation split. The replay is
validation-only selection evidence. It does not unlock, execute, or inspect the final holdout.

Protocol: `experiments/protocols/phase9_selection_closeout_v1.json`.

## Inputs

- Split: Phase 8 validation split only.
- Instances: 27 validation instances.
- Budgets: 600, 1200, 2400 solution-cost calls.
- Runs: 30 paired seeds per instance/config/budget.
- Seed base: `20260627`.
- Semantic profile: `intended_corrected`.
- Returnable rule: `all`.
- Candidate: `phase9_ils_regret_i60_nonworsening`.
- Frozen controls: `phase8_grasp_vnd_control`, `phase8_memetic_corrected_profile_default`,
  `phase8_alns_lns_segment_dp`, `phase8_gvns_rvnd_hybrid_control`, `phase8_ils_block_control`,
  `phase8_ils_regret_control`, `phase8_rvnd_vns_ils_2018`,
  `phase8_rvnd_vns_ils_2018_source_mapped`.

## Outputs

- `experiments/runs/phase9_selection_closeout_validation_runs.csv`: 21,870 raw rows.
- `experiments/runs/phase9_selection_closeout_validation_by_instance.csv`: 729 by-instance rows.
- `experiments/runs/phase9_selection_closeout_validation_summary.csv`: 27 summary rows.
- `experiments/runs/phase9_selection_closeout_validation_pairwise_runs.csv`: 19,440 paired rows.
- `experiments/runs/phase9_selection_closeout_validation_pairwise_by_instance.csv`: 648 paired by-instance rows.
- `experiments/runs/phase9_selection_closeout_validation_pairwise_summary.csv`: 24 paired summary rows.

## Primary Ranking

Primary selection is by validation mean run cost. The retained candidate ranked first at all three budgets.

| budget | rank 1 mean cost | rank 2 mean cost | rank 3 mean cost |
|---:|---|---|---|
| 600 | `phase9_ils_regret_i60_nonworsening` 3497.377 | `phase8_ils_regret_control` 3508.579 | `phase8_ils_block_control` 3704.553 |
| 1200 | `phase9_ils_regret_i60_nonworsening` 3178.273 | `phase8_ils_regret_control` 3206.788 | `phase8_alns_lns_segment_dp` 3445.096 |
| 2400 | `phase9_ils_regret_i60_nonworsening` 3111.101 | `phase8_ils_regret_control` 3162.383 | `phase8_alns_lns_segment_dp` 3370.914 |

The candidate's exact-gap summary is not uniformly best. In particular, `phase8_alns_lns_segment_dp`
has lower mean gap to exact where exact anchors exist and many more exact-match runs at budget 2400
(87 vs 37), while `phase8_grasp_vnd_control` also has more exact-match runs at budget 2400 (85 vs 37).
Those are secondary diagnostics under this closeout rule, not the primary selection metric.

## Pairwise Summary

Negative mean delta means the Phase 9 candidate has lower mean cost than the frozen control.

| budget | control | W/L/T | mean delta | sign-test p | exact matches candidate/control |
|---:|---|---:|---:|---:|---:|
| 600 | `phase8_alns_lns_segment_dp` | 452/298/60 | -369.779 | 2.07e-08 | 31/24 |
| 600 | `phase8_grasp_vnd_control` | 551/182/77 | -340.893 | 5.83e-44 | 31/20 |
| 600 | `phase8_gvns_rvnd_hybrid_control` | 601/78/131 | -268.842 | 6.24e-101 | 31/12 |
| 600 | `phase8_ils_block_control` | 585/87/138 | -207.177 | 1.61e-91 | 31/12 |
| 600 | `phase8_ils_regret_control` | 186/38/586 | -11.202 | 1.30e-24 | 31/29 |
| 600 | `phase8_memetic_corrected_profile_default` | 735/73/2 | -451.948 | 1.77e-138 | 31/1 |
| 600 | `phase8_rvnd_vns_ils_2018` | 683/66/61 | -387.819 | 3.73e-130 | 31/4 |
| 600 | `phase8_rvnd_vns_ils_2018_source_mapped` | 810/0/0 | -5853.933 | 2.93e-244 | 31/0 |
| 1200 | `phase8_alns_lns_segment_dp` | 360/421/29 | -266.823 | 3.17e-02 | 31/50 |
| 1200 | `phase8_grasp_vnd_control` | 477/293/40 | -512.954 | 3.45e-11 | 31/38 |
| 1200 | `phase8_gvns_rvnd_hybrid_control` | 597/82/131 | -445.956 | 1.94e-97 | 31/12 |
| 1200 | `phase8_ils_block_control` | 587/88/135 | -340.359 | 2.04e-91 | 31/14 |
| 1200 | `phase8_ils_regret_control` | 233/52/525 | -28.515 | 1.61e-28 | 31/33 |
| 1200 | `phase8_memetic_corrected_profile_default` | 700/103/7 | -694.000 | 7.29e-110 | 31/1 |
| 1200 | `phase8_rvnd_vns_ils_2018` | 693/89/28 | -566.337 | 9.35e-117 | 31/4 |
| 1200 | `phase8_rvnd_vns_ils_2018_source_mapped` | 810/0/0 | -6386.436 | 2.93e-244 | 31/0 |
| 2400 | `phase8_alns_lns_segment_dp` | 296/477/37 | -259.812 | 7.86e-11 | 37/87 |
| 2400 | `phase8_grasp_vnd_control` | 367/408/35 | -617.777 | 1.51e-01 | 37/85 |
| 2400 | `phase8_gvns_rvnd_hybrid_control` | 617/80/113 | -513.175 | 1.26e-103 | 37/12 |
| 2400 | `phase8_ils_block_control` | 618/74/118 | -382.531 | 8.57e-108 | 37/12 |
| 2400 | `phase8_ils_regret_control` | 277/39/494 | -51.281 | 2.27e-45 | 37/38 |
| 2400 | `phase8_memetic_corrected_profile_default` | 693/113/4 | -670.014 | 1.72e-102 | 37/2 |
| 2400 | `phase8_rvnd_vns_ils_2018` | 646/133/31 | -644.804 | 1.27e-81 | 37/12 |
| 2400 | `phase8_rvnd_vns_ils_2018_source_mapped` | 810/0/0 | -6191.909 | 2.93e-244 | 37/0 |

The ALNS and GRASP controls show important caveats at longer budgets: the candidate has lower mean cost,
but ALNS wins more paired runs at 1200/2400 and both ALNS and GRASP have stronger exact-match counts at 2400.
This suggests Phase 10/11 reporting should not describe the candidate as a uniform stochastic dominator.

## Decision

Retain `phase9_ils_regret_i60_nonworsening` as the Phase 9 selected non-holdout candidate for the next
freeze/readiness step. It was not dominated or lower-ranked by any frozen Phase 8 control under the protocol's
primary validation mean-cost rule at budgets 600/1200/2400.

This is not a final-holdout claim and not a historical reproduction claim. The final holdout remains locked,
unexecuted, and uninspected.

## Verification

- `python -m json.tool experiments/protocols/phase9_selection_closeout_v1.json`: passed.
- `python scripts/validate_reproducibility_hygiene.py --include-csv --json`: status `ok`, error_count `0`.
- `python scripts/validate_phase9_readiness.py --json`: status `ok`, final_holdout_unlocked `false`.
- `python -m unittest tests.test_ils tests.test_hard_budget_sweep tests.test_phase9_readiness`: 84 tests passed.
