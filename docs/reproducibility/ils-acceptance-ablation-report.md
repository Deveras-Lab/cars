# ILS Acceptance Ablation Report

Date: 2026-06-12

## Scope

This report documents an ILS acceptance/diversification ablation after the
structural ILS experiment.

Evidence label: `new_heuristic_result`.

Analysis scope: `ils_acceptance_ablation`.

Validation track: 17 exact-known non-Euclidean instances up to 14 cities.

The Euclidean benchmark rows remain excluded because the original
`EUC_2D`/`VECTOR` semantics are unresolved.

## Hypothesis

The previous best ILS diagnostic candidate, `ils_greedy_p2_default`, may be too
intensification-heavy because it accepts only improving post-perturbation local
optima. This ablation tests whether accepting equal-cost states or all states
improves diversification under the same hard `solution_cost` budgets.

Tested acceptance modes:

- `improvement`: accept only strictly better current states;
- `non_worsening`: accept equal or better current states;
- `always`: accept every locally searched candidate while still retaining the
  best solution found.

## Implementation Notes

The ILS configuration now exposes `acceptance` and normalizes aliases through
`ils_acceptance_for_mode`. The hard-budget sweep parser accepts:

```text
label:iterations:perturbation_strength:local_search_passes[:initialization][:rcl_size][:neighborhood_profile][:acceptance]
```

Raw ILS rows include `worsening_acceptances`, which is nonzero only when the
selected acceptance policy allows a strictly worse current state.

## Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label ils_acceptance_ablation_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_acceptance_ablation \
  --budget-note hard_solution_cost_call_ils_acceptance_ablation \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_improve_default:100:2:1:greedy:2:default:improvement \
  --ils-config ils_p2_nonworse_default:100:2:1:greedy:2:default:non_worsening \
  --ils-config ils_p2_always_default:100:2:1:greedy:2:default:always \
  --ils-config ils_p2_improve_route_dp:100:2:1:greedy:2:route_dp:improvement \
  --ils-config ils_p2_nonworse_route_dp:100:2:1:greedy:2:route_dp:non_worsening \
  --ils-config ils_p2_always_route_dp:100:2:1:greedy:2:route_dp:always \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_acceptance_ablation_v1_runs.csv \
  --instance-output experiments/runs/ils_acceptance_ablation_v1_by_instance.csv \
  --summary-output experiments/runs/ils_acceptance_ablation_v1_summary.csv
```

Pairwise analysis against `grasp_rcl2_lsp1`:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/ils_acceptance_ablation_v1_runs.csv \
  --protocol-label ils_acceptance_ablation_v1_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_acceptance_ablation_pairwise \
  --output experiments/runs/ils_acceptance_ablation_v1_pairwise_runs.csv \
  --instance-output experiments/runs/ils_acceptance_ablation_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_acceptance_ablation_v1_pairwise_summary.csv
```

Internal ILS pairwise analysis:

```bash
python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_acceptance_ablation_v1_runs.csv \
  --pair nonworse_default_vs_improve_default:ils:ils_p2_nonworse_default:ils:ils_p2_improve_default \
  --pair always_default_vs_improve_default:ils:ils_p2_always_default:ils:ils_p2_improve_default \
  --pair nonworse_route_vs_improve_route:ils:ils_p2_nonworse_route_dp:ils:ils_p2_improve_route_dp \
  --pair always_route_vs_improve_route:ils:ils_p2_always_route_dp:ils:ils_p2_improve_route_dp \
  --pair always_route_vs_always_default:ils:ils_p2_always_route_dp:ils:ils_p2_always_default \
  --pair improve_route_vs_improve_default:ils:ils_p2_improve_route_dp:ils:ils_p2_improve_default \
  --pair nonworse_route_vs_nonworse_default:ils:ils_p2_nonworse_route_dp:ils:ils_p2_nonworse_default \
  --protocol-label ils_acceptance_ablation_v1_internal_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_acceptance_ablation_internal_pairwise \
  --output experiments/runs/ils_acceptance_ablation_v1_internal_pairwise_runs.csv \
  --instance-output experiments/runs/ils_acceptance_ablation_v1_internal_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_acceptance_ablation_v1_internal_pairwise_summary.csv
```

## Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Instance-best count | Mean evaluations | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 7/17 | 20/170 | 14.662649% | 8.092567% | 15 | 600.000000 | 0 |
| 600 | `ils_p2_improve_default` | 1/17 | 1/170 | 19.062087% | 13.506933% | 4 | 598.341176 | 0 |
| 600 | `ils_p2_nonworse_default` | 1/17 | 1/170 | 19.197162% | 13.851797% | 4 | 598.188235 | 0 |
| 600 | `ils_p2_always_default` | 0/17 | 0/170 | 36.852686% | 34.780271% | 0 | 523.270588 | 0 |
| 600 | `ils_p2_improve_route_dp` | 1/17 | 1/170 | 22.035656% | 17.816863% | 1 | 600.000000 | 0 |
| 600 | `ils_p2_nonworse_route_dp` | 1/17 | 1/170 | 22.288238% | 17.581036% | 1 | 600.000000 | 0 |
| 600 | `ils_p2_always_route_dp` | 0/17 | 0/170 | 28.131914% | 23.137396% | 0 | 600.000000 | 0 |
| 600 | `memetic_p50_lp1` | 1/17 | 1/170 | 20.108650% | 14.278814% | 1 | 600.000000 | 0 |
| 1200 | `grasp_rcl2_lsp1` | 11/17 | 33/170 | 8.729245% | 1.911556% | 15 | 1200.000000 | 0 |
| 1200 | `ils_p2_improve_default` | 4/17 | 8/170 | 14.494762% | 10.523070% | 7 | 964.947059 | 0 |
| 1200 | `ils_p2_nonworse_default` | 7/17 | 12/170 | 14.184291% | 10.352559% | 10 | 960.676471 | 0 |
| 1200 | `ils_p2_always_default` | 0/17 | 0/170 | 38.128211% | 34.636775% | 0 | 530.876471 | 0 |
| 1200 | `ils_p2_improve_route_dp` | 2/17 | 3/170 | 14.573784% | 9.447281% | 5 | 1200.000000 | 0 |
| 1200 | `ils_p2_nonworse_route_dp` | 2/17 | 3/170 | 14.135382% | 9.036473% | 5 | 1200.000000 | 0 |
| 1200 | `ils_p2_always_route_dp` | 0/17 | 0/170 | 23.589307% | 19.255992% | 0 | 1200.000000 | 0 |
| 1200 | `memetic_p50_lp1` | 1/17 | 1/170 | 16.397883% | 8.836299% | 1 | 1200.000000 | 0 |

The instance-best count comes from
`experiments/runs/ils_acceptance_ablation_v1_by_instance.csv`; ties are counted
for each configuration.

## Pairwise Control Comparison

Control baseline: `grasp_rcl2_lsp1`.

| Budget | Candidate | Control better | Candidate better | Ties | Control non-tie win rate | Sign-test p | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `ils_p2_improve_default` | 120/170 | 44/170 | 6 | 0.731707 | 2.461226e-09 | -4.399438 pp |
| 600 | `ils_p2_nonworse_default` | 119/170 | 42/170 | 9 | 0.739130 | 1.011353e-09 | -4.534513 pp |
| 600 | `ils_p2_always_default` | 166/170 | 4/170 | 0 | 0.976471 | 4.597736e-44 | -22.190037 pp |
| 600 | `ils_p2_improve_route_dp` | 130/170 | 38/170 | 2 | 0.773810 | 5.593405e-13 | -7.373007 pp |
| 600 | `ils_p2_nonworse_route_dp` | 131/170 | 37/170 | 2 | 0.779762 | 1.601102e-13 | -7.625588 pp |
| 600 | `ils_p2_always_route_dp` | 149/170 | 21/170 | 0 | 0.876471 | 5.787106e-25 | -13.469265 pp |
| 600 | `memetic_p50_lp1` | 121/170 | 49/170 | 0 | 0.711765 | 3.253171e-08 | -5.446000 pp |
| 1200 | `ils_p2_improve_default` | 129/170 | 25/170 | 16 | 0.837662 | 4.330781e-18 | -5.765517 pp |
| 1200 | `ils_p2_nonworse_default` | 124/170 | 27/170 | 19 | 0.821192 | 4.685814e-16 | -5.455046 pp |
| 1200 | `ils_p2_always_default` | 168/170 | 1/170 | 1 | 0.994083 | 4.543700e-49 | -29.398966 pp |
| 1200 | `ils_p2_improve_route_dp` | 138/170 | 28/170 | 4 | 0.831325 | 1.140022e-18 | -5.844539 pp |
| 1200 | `ils_p2_nonworse_route_dp` | 136/170 | 30/170 | 4 | 0.819277 | 2.531910e-17 | -5.406137 pp |
| 1200 | `ils_p2_always_route_dp` | 159/170 | 10/170 | 1 | 0.940828 | 1.137686e-35 | -14.860062 pp |
| 1200 | `memetic_p50_lp1` | 139/170 | 29/170 | 2 | 0.827381 | 1.997715e-18 | -7.668638 pp |

The mean gap delta is:

```text
control GRASP gap to exact - candidate gap to exact
```

Negative values favor the control.

## ILS Internal Pair Counts

Source:
`experiments/runs/ils_acceptance_ablation_v1_internal_pairwise_summary.csv`.

| Budget | Comparison | First better | Second better | Ties | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: |
| 600 | `nonworse_default` vs `improve_default` | 19/170 | 25/170 | 126 | 0.135075 pp |
| 600 | `always_default` vs `improve_default` | 7/170 | 160/170 | 3 | 17.790599 pp |
| 600 | `nonworse_route_dp` vs `improve_route_dp` | 6/170 | 14/170 | 150 | 0.252582 pp |
| 600 | `always_route_dp` vs `improve_route_dp` | 23/170 | 130/170 | 17 | 6.096258 pp |
| 600 | `improve_route_dp` vs `improve_default` | 56/170 | 108/170 | 6 | 2.973569 pp |
| 600 | `nonworse_route_dp` vs `nonworse_default` | 56/170 | 108/170 | 6 | 3.091076 pp |
| 600 | `always_route_dp` vs `always_default` | 95/170 | 17/170 | 58 | -8.720772 pp |
| 1200 | `nonworse_default` vs `improve_default` | 38/170 | 24/170 | 108 | -0.310471 pp |
| 1200 | `always_default` vs `improve_default` | 3/170 | 165/170 | 2 | 23.633448 pp |
| 1200 | `nonworse_route_dp` vs `improve_route_dp` | 28/170 | 23/170 | 119 | -0.438402 pp |
| 1200 | `always_route_dp` vs `improve_route_dp` | 32/170 | 133/170 | 5 | 9.015523 pp |
| 1200 | `improve_route_dp` vs `improve_default` | 68/170 | 92/170 | 10 | 0.079022 pp |
| 1200 | `nonworse_route_dp` vs `nonworse_default` | 65/170 | 97/170 | 8 | -0.048909 pp |
| 1200 | `always_route_dp` vs `always_default` | 116/170 | 9/170 | 45 | -14.538904 pp |

Positive mean gap deltas mean the first configuration has a higher mean gap
than the second. Negative values favor the first configuration in mean gap.

## Worsening Acceptance Diagnostics

| Config | Mean worsening acceptances per run | Max | Runs with worsening acceptance |
| --- | ---: | ---: | ---: |
| `ils_p2_improve_default` | 0.000 | 0 | 0/340 |
| `ils_p2_nonworse_default` | 0.000 | 0 | 0/340 |
| `ils_p2_always_default` | 43.676 | 54 | 340/340 |
| `ils_p2_improve_route_dp` | 0.000 | 0 | 0/340 |
| `ils_p2_nonworse_route_dp` | 0.000 | 0 | 0/340 |
| `ils_p2_always_route_dp` | 9.171 | 25 | 340/340 |

## Interpretation

The `always` acceptance policy is negative evidence as a standalone ILS
diversification mechanism. It accepts worse states in every run and degrades
mean gap sharply, even though the best solution seen is still retained.

The `non_worsening` policy is close to `improvement`. At budget 600 it is
slightly worse in mean gap for both neighborhood profiles. At budget 1200 it is
slightly better in mean gap for both profiles, with more exact-match runs in
the default profile, but the internal paired evidence is weak: many runs tie,
and the sign-test p-values for direct `non_worsening` versus `improvement`
comparisons are not strong.

The best ILS mean gap in this ablation is `ils_p2_nonworse_route_dp` at budget
1200, but this does not make it a robust default. It has fewer exact matches
than `ils_p2_nonworse_default`, and the paired count against the non-worsening
default profile favors the default profile more often despite a slightly worse
mean. This is a distributional warning rather than a clean selection signal.

Decision for the current platform:

- keep deterministic `grasp_rcl2_lsp1` as the equal-budget control;
- keep `ils_p2_nonworse_default` and `ils_p2_nonworse_route_dp` as diagnostic
  follow-up candidates for larger ILS work;
- do not use `always` acceptance as the next ILS baseline;
- next ILS work should test structured destroy/repair, threshold acceptance, or
  simulated-annealing-style acceptance rather than unconditional random-walk
  acceptance.

## Limits

- This ablation uses 17 exact-known non-Euclidean instances, not the unresolved
  Euclidean track.
- Only perturbation strength 2, greedy RCL size 2, and one local-search pass
  were tested.
- The work budget counts complete `solution_cost` calls only.
- The p-values are descriptive for this finite local experiment, not proof of
  global algorithmic dominance.

## Validation

Commands run before report finalization:

```bash
python scripts/run_hard_budget_sweep.py --runs 10 --protocol-label ils_acceptance_ablation_v1 --evidence-label new_heuristic_result --analysis-scope ils_acceptance_ablation --budget-note hard_solution_cost_call_ils_acceptance_ablation --budget 600 --budget 1200 --grasp-config grasp_rcl2_lsp1:100:2:1 --ils-config ils_p2_improve_default:100:2:1:greedy:2:default:improvement --ils-config ils_p2_nonworse_default:100:2:1:greedy:2:default:non_worsening --ils-config ils_p2_always_default:100:2:1:greedy:2:default:always --ils-config ils_p2_improve_route_dp:100:2:1:greedy:2:route_dp:improvement --ils-config ils_p2_nonworse_route_dp:100:2:1:greedy:2:route_dp:non_worsening --ils-config ils_p2_always_route_dp:100:2:1:greedy:2:route_dp:always --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/ils_acceptance_ablation_v1_runs.csv --instance-output experiments/runs/ils_acceptance_ablation_v1_by_instance.csv --summary-output experiments/runs/ils_acceptance_ablation_v1_summary.csv
python scripts/analyze_equal_budget_replication.py --input experiments/runs/ils_acceptance_ablation_v1_runs.csv --protocol-label ils_acceptance_ablation_v1_pairwise --evidence-label new_heuristic_result --analysis-scope ils_acceptance_ablation_pairwise --output experiments/runs/ils_acceptance_ablation_v1_pairwise_runs.csv --instance-output experiments/runs/ils_acceptance_ablation_v1_pairwise_by_instance.csv --summary-output experiments/runs/ils_acceptance_ablation_v1_pairwise_summary.csv
python scripts/analyze_config_pairwise.py --input experiments/runs/ils_acceptance_ablation_v1_runs.csv --pair nonworse_default_vs_improve_default:ils:ils_p2_nonworse_default:ils:ils_p2_improve_default --pair always_default_vs_improve_default:ils:ils_p2_always_default:ils:ils_p2_improve_default --pair nonworse_route_vs_improve_route:ils:ils_p2_nonworse_route_dp:ils:ils_p2_improve_route_dp --pair always_route_vs_improve_route:ils:ils_p2_always_route_dp:ils:ils_p2_improve_route_dp --pair always_route_vs_always_default:ils:ils_p2_always_route_dp:ils:ils_p2_always_default --pair improve_route_vs_improve_default:ils:ils_p2_improve_route_dp:ils:ils_p2_improve_default --pair nonworse_route_vs_nonworse_default:ils:ils_p2_nonworse_route_dp:ils:ils_p2_nonworse_default --protocol-label ils_acceptance_ablation_v1_internal_pairwise --evidence-label new_heuristic_result --analysis-scope ils_acceptance_ablation_internal_pairwise --output experiments/runs/ils_acceptance_ablation_v1_internal_pairwise_runs.csv --instance-output experiments/runs/ils_acceptance_ablation_v1_internal_pairwise_by_instance.csv --summary-output experiments/runs/ils_acceptance_ablation_v1_internal_pairwise_summary.csv
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- ablation rows: 2720 raw, 272 by-instance, 16 summary;
- paired rows: 2380 paired run rows, 238 paired by-instance rows, 14 paired summary rows;
- internal paired rows: 2380 paired run rows, 238 paired by-instance rows, 14 paired summary rows;
- over-budget runs: 0;
- full Python tests: 87 passed;
- Rust tests: 6 passed.
