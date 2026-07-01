# Phase 9 Cycle 3 ILS-Regret Parameter Race

Date: 2026-06-29

## Scope

Cycle 3 targeted the current ILS-regret family after Cycle 2 showed that the GVNS route/segment ordering did not beat `phase8_ils_regret_control`.

- Protocol: `experiments/protocols/phase9_cycle03_ils_regret_parameter_race_v1.json`
- Train split: six train smoke instances, budgets 600/1200/2400, five paired seeds.
- Validation split: all 27 Phase 8 validation instances, budgets 600/1200/2400, five paired seeds.
- Work unit: `solution_cost_calls`.
- Semantic profile: `intended_corrected`, `returnable_rule=all`.
- Final holdout: locked, unexecuted, and uninspected.

Negative mean delta means the Phase 9 candidate is better than the comparison control.

## Frozen Train Search Space

Frozen control:

- `phase8_ils_regret_control:30:2:1:greedy:2:default:improvement:alns_route_block_regret`

Candidates:

- `phase9_ils_regret_i60`
- `phase9_ils_regret_i60_s1`
- `phase9_ils_regret_i60_s3`
- `phase9_ils_regret_i60_nonworsening`
- `phase9_ils_return_route_mix_i60`
- `phase9_ils_segment_regret_i60`
- `phase9_ils_adaptive_i60`

Promotion rule from the frozen protocol required a candidate to have negative mean paired cost deltas at at least two budgets, non-negative paired direction at at least two budgets, and non-positive mean delta at budget 2400.

## Train Race Result

| Candidate vs `phase8_ils_regret_control` | 600 delta | 600 W/L/T | 1200 delta | 1200 W/L/T | 2400 delta | 2400 W/L/T | Decision |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `phase9_ils_regret_i60` | -1.667 | 2/0/28 | -0.700 | 2/0/28 | -0.300 | 1/0/29 | Eligible, weak |
| `phase9_ils_regret_i60_s1` | 1.800 | 5/12/13 | 4.767 | 2/8/20 | 0.300 | 6/4/20 | Reject |
| `phase9_ils_regret_i60_s3` | -2.800 | 10/2/18 | 0.100 | 6/8/16 | -2.433 | 7/2/21 | Eligible |
| `phase9_ils_regret_i60_nonworsening` | -4.833 | 11/4/15 | -2.200 | 7/1/22 | -1.433 | 9/3/18 | Selected |
| `phase9_ils_return_route_mix_i60` | 1.000 | 11/8/11 | -2.667 | 8/8/14 | -5.000 | 11/2/17 | Eligible |
| `phase9_ils_segment_regret_i60` | -0.767 | 11/9/10 | 0.033 | 7/14/9 | -0.067 | 7/9/14 | Reject |
| `phase9_ils_adaptive_i60` | -2.533 | 13/11/6 | -0.267 | 5/12/13 | -3.867 | 12/3/15 | Eligible |

`phase9_ils_regret_i60_nonworsening` had the best average train mean-delta across budgets among eligible candidates, so it was frozen for one validation replay.

Component ablation on the train data also favored non-worsening acceptance over the strict 60-iteration variant:

| Pair | 600 delta | 600 W/L/T | 1200 delta | 1200 W/L/T | 2400 delta | 2400 W/L/T |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `phase9_ils_regret_i60_nonworsening` vs `phase9_ils_regret_i60` | -3.167 | 10/4/16 | -1.500 | 5/1/24 | -1.133 | 9/3/18 |

## Validation Replay

The validation replay used all 27 Phase 8 validation instances and reran the frozen candidate beside the frozen control.

| Budget | Paired runs | Candidate W/L/T | Sign-test p | Mean cost delta | Mean exact-gap delta | Candidate mean exact gap | Control mean exact gap |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | 135 | 28/12/95 | 0.016589 | -6.252 | -0.631 | 10.012 | 10.643 |
| 1200 | 135 | 35/6/94 | 0.00000487 | -23.141 | -1.422 | 9.397 | 10.819 |
| 2400 | 135 | 45/5/85 | 0.00000000421 | -130.844 | -1.410 | 9.735 | 11.145 |

The median paired cost delta is 0.0 at all budgets because many validation runs tie. The non-tie direction still supports the candidate at all budgets, and the validation mean deltas do not contradict the train-selected hypothesis.

## Decision

Retain `phase9_ils_regret_i60_nonworsening` as the current Phase 9 non-holdout ILS-regret improvement candidate over `phase8_ils_regret_control`.

This is not a final algorithm-selection claim. The replay compares against the ILS-regret control only; Phase 9 still needs a non-holdout selection closeout against the broader frozen Phase 8 leaders before any final-holdout unlock can be considered. The final holdout remains locked, unexecuted, and uninspected.

## Artifacts

- `experiments/protocols/phase9_cycle03_ils_regret_parameter_race_v1.json`
- `experiments/runs/phase9_cycle03_ils_regret_parameter_race_runs.csv`
- `experiments/runs/phase9_cycle03_ils_regret_parameter_race_by_instance.csv`
- `experiments/runs/phase9_cycle03_ils_regret_parameter_race_summary.csv`
- `experiments/runs/phase9_cycle03_ils_regret_parameter_race_pairwise_runs.csv`
- `experiments/runs/phase9_cycle03_ils_regret_parameter_race_pairwise_by_instance.csv`
- `experiments/runs/phase9_cycle03_ils_regret_parameter_race_pairwise_summary.csv`
- `experiments/runs/phase9_cycle03_ils_regret_parameter_race_component_pairwise_runs.csv`
- `experiments/runs/phase9_cycle03_ils_regret_parameter_race_component_pairwise_by_instance.csv`
- `experiments/runs/phase9_cycle03_ils_regret_parameter_race_component_pairwise_summary.csv`
- `experiments/runs/phase9_cycle03_ils_regret_parameter_validation_runs.csv`
- `experiments/runs/phase9_cycle03_ils_regret_parameter_validation_by_instance.csv`
- `experiments/runs/phase9_cycle03_ils_regret_parameter_validation_summary.csv`
- `experiments/runs/phase9_cycle03_ils_regret_parameter_validation_pairwise_runs.csv`
- `experiments/runs/phase9_cycle03_ils_regret_parameter_validation_pairwise_by_instance.csv`
- `experiments/runs/phase9_cycle03_ils_regret_parameter_validation_pairwise_summary.csv`

