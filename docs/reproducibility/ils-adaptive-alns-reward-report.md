# ILS Adaptive ALNS Reward Diagnostic Report

Date: 2026-06-12

## Scope

This report documents the second adaptive ALNS reward rule for the Python ILS
scaffold.

Evidence class:

- three-instance smoke: `diagnostic_evidence`;
- 17-instance diagnostic: `new_heuristic_result`.

Validation track: exact-known non-Euclidean instances up to 14 cities. Euclidean
`EUC_2D`/`VECTOR` instances remain excluded because their original conversion
semantics are unresolved.

## Reward Rule

The existing `alns_adaptive` profile now supports:

- `adaptive_alns_reward_mode=best_update`, the original binary reward rule;
- `adaptive_alns_reward_mode=relative_improvement`, where reward is multiplied
  by the percentage improvement over the previous global best;
- `adaptive_alns_no_improvement_reward`, an explicit fallback reward for
  selected operators when no global-best update occurs.

The tested relative-improvement configuration was:

```text
alns_adaptive_relative:100:2:1:greedy:2:default:improvement:alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.0
```

The `0.5` multiplier rewards a 2% improvement with `1.0` weight unit. The
fallback reward is zero, so non-improving perturbations only decay weights.

## Smoke Command

```bash
python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --protocol-label ils_adaptive_alns_reward_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_adaptive_alns_reward_smoke \
  --budget-note hard_solution_cost_call_ils_adaptive_alns_reward_smoke \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config alns_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret \
  --ils-config alns_expensive_best:100:2:1:greedy:2:default:improvement:alns_expensive_edge_best \
  --ils-config alns_adaptive_default:100:2:1:greedy:2:default:improvement:alns_adaptive:1.0:0.9:0.1:5.0 \
  --ils-config alns_adaptive_relative:100:2:1:greedy:2:default:improvement:alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.0 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_adaptive_alns_reward_smoke_runs.csv \
  --instance-output experiments/runs/ils_adaptive_alns_reward_smoke_by_instance.csv \
  --summary-output experiments/runs/ils_adaptive_alns_reward_smoke_summary.csv
```

Smoke outputs:

- `experiments/runs/ils_adaptive_alns_reward_smoke_runs.csv`
- `experiments/runs/ils_adaptive_alns_reward_smoke_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_reward_smoke_summary.csv`
- `experiments/runs/ils_adaptive_alns_reward_smoke_pairwise_runs.csv`
- `experiments/runs/ils_adaptive_alns_reward_smoke_pairwise_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_reward_smoke_pairwise_summary.csv`
- `experiments/runs/ils_adaptive_alns_reward_smoke_internal_pairwise_runs.csv`
- `experiments/runs/ils_adaptive_alns_reward_smoke_internal_pairwise_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_reward_smoke_internal_pairwise_summary.csv`

The smoke produced 210 raw rows and no over-budget rows.

## 17-Instance Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --max-cities 14 \
  --protocol-label ils_adaptive_alns_reward_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_adaptive_alns_reward_v1 \
  --budget-note hard_solution_cost_call_ils_adaptive_alns_reward_v1 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config alns_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret \
  --ils-config alns_expensive_best:100:2:1:greedy:2:default:improvement:alns_expensive_edge_best \
  --ils-config alns_adaptive_default:100:2:1:greedy:2:default:improvement:alns_adaptive:1.0:0.9:0.1:5.0 \
  --ils-config alns_adaptive_relative:100:2:1:greedy:2:default:improvement:alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.0 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_adaptive_alns_reward_v1_runs.csv \
  --instance-output experiments/runs/ils_adaptive_alns_reward_v1_by_instance.csv \
  --summary-output experiments/runs/ils_adaptive_alns_reward_v1_summary.csv
```

17-instance outputs:

- `experiments/runs/ils_adaptive_alns_reward_v1_runs.csv`
- `experiments/runs/ils_adaptive_alns_reward_v1_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_reward_v1_summary.csv`
- `experiments/runs/ils_adaptive_alns_reward_v1_pairwise_runs.csv`
- `experiments/runs/ils_adaptive_alns_reward_v1_pairwise_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_reward_v1_pairwise_summary.csv`
- `experiments/runs/ils_adaptive_alns_reward_v1_internal_pairwise_runs.csv`
- `experiments/runs/ils_adaptive_alns_reward_v1_internal_pairwise_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_reward_v1_internal_pairwise_summary.csv`

The 17-instance run produced 1,190 raw rows: 17 instances, 2 budgets, 7
configurations, and 5 fixed-seed runs per instance/configuration/budget. All
rows respected the hard `solution_cost_calls` budget. All 170
`alns_adaptive_relative` rows had final weight fields.

## 17-Instance Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 5/17 | 9/85 | 15.650915% | 11.789474% | 0 |
| 600 | `alns_adaptive_default` | 9/17 | 17/85 | 5.845516% | 1.696970% | 0 |
| 600 | `alns_adaptive_relative` | 8/17 | 19/85 | 6.004601% | 2.615933% | 0 |
| 600 | `alns_expensive_best` | 5/17 | 10/85 | 5.290586% | 2.970297% | 0 |
| 600 | `alns_route_block_regret` | 9/17 | 20/85 | 6.132623% | 2.666667% | 0 |
| 600 | `ils_p2_block_default` | 6/17 | 10/85 | 5.389944% | 2.377972% | 0 |
| 600 | `memetic_p50_lp1` | 0/17 | 0/85 | 21.742699% | 18.022528% | 0 |
| 1200 | `grasp_rcl2_lsp1` | 8/17 | 15/85 | 8.941743% | 2.666667% | 0 |
| 1200 | `alns_adaptive_default` | 8/17 | 19/85 | 2.817686% | 1.452785% | 0 |
| 1200 | `alns_adaptive_relative` | 9/17 | 24/85 | 2.918002% | 0.672043% | 0 |
| 1200 | `alns_expensive_best` | 9/17 | 18/85 | 4.617465% | 1.197605% | 0 |
| 1200 | `alns_route_block_regret` | 12/17 | 31/85 | 4.338061% | 0.896287% | 0 |
| 1200 | `ils_p2_block_default` | 10/17 | 23/85 | 3.858416% | 0.968523% | 0 |
| 1200 | `memetic_p50_lp1` | 0/17 | 0/85 | 15.927355% | 8.837772% | 0 |

## Internal Pairwise Against Controls

Source:
`experiments/runs/ils_adaptive_alns_reward_v1_internal_pairwise_summary.csv`.

| Budget | Pair | First better | Second better | Ties | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: |
| 600 | `relative` vs `adaptive_default` | 25/85 | 25/85 | 35 | 0.159085 pp |
| 600 | `relative` vs `block_reinsert` | 39/85 | 35/85 | 11 | 0.614657 pp |
| 600 | `relative` vs `expensive_best` | 43/85 | 32/85 | 10 | 0.714015 pp |
| 600 | `relative` vs `route_regret` | 33/85 | 36/85 | 16 | -0.128022 pp |
| 1200 | `relative` vs `adaptive_default` | 29/85 | 23/85 | 33 | 0.100316 pp |
| 1200 | `relative` vs `block_reinsert` | 35/85 | 24/85 | 26 | -0.940414 pp |
| 1200 | `relative` vs `expensive_best` | 44/85 | 24/85 | 17 | -1.699463 pp |
| 1200 | `relative` vs `route_regret` | 29/85 | 28/85 | 28 | -1.420059 pp |

Positive mean gap deltas mean `alns_adaptive_relative` has a higher mean gap
than the comparator. Negative values favor `alns_adaptive_relative`.

## Operator Diagnostics

Summary-level `alns_adaptive_relative` operator counts:

| Budget | Operator counts | Best-update counts | Mean final weights |
| ---: | --- | --- | --- |
| 600 | `expensive_edge+block_best:1506`; `expensive_edge+regret:630`; `route_block+block_best:1498`; `route_block+regret:1442` | `expensive_edge+block_best:226`; `expensive_edge+regret:101`; `route_block+block_best:202`; `route_block+regret:303` | `expensive_edge+block_best:0.813806`; `expensive_edge+regret:0.445035`; `route_block+block_best:0.753090`; `route_block+regret:1.289905` |
| 1200 | `expensive_edge+block_best:2139`; `expensive_edge+regret:1436`; `route_block+block_best:2688`; `route_block+regret:2197` | `expensive_edge+block_best:233`; `expensive_edge+regret:173`; `route_block+block_best:322`; `route_block+regret:338` | `expensive_edge+block_best:0.286522`; `expensive_edge+regret:0.399308`; `route_block+block_best:0.437308`; `route_block+regret:0.574194` |

Relative-improvement rewards reduce the final-weight dominance of
`route_block+regret` compared with the binary best-update rule, but do not
remove its influence.

## Interpretation

The relative-improvement reward rule is useful diagnostic evidence, but it is
not selected as the new control.

Main observations:

- At budget 600, `alns_adaptive_relative` has more exact-match runs than
  `block_reinsert`, but worse mean and median gap.
- At budget 1200, `alns_adaptive_relative` improves mean and median gap over
  `block_reinsert` and has one more run-level exact match, but has fewer
  exact-best instances.
- Against `alns_adaptive_default`, the relative rule has more exact matches at
  both budgets, but slightly worse mean gap at both budgets.
- Pairwise evidence is not strong enough to promote the relative rule over the
  current control.

Decision: keep `ils_p2_block_default` as the current best hard-budget heuristic
control on the exact-known non-Euclidean track. Keep `alns_adaptive_default`
and `alns_adaptive_relative` as diagnostic candidates for future reward/penalty
tuning.

This is not a Euclidean reproduction claim, not a claim of global algorithmic
dominance, and not evidence that the original paper's Euclidean rows have been
resolved.

## Validation

Focused tests were run after implementation:

```bash
python -m unittest tests.test_ils tests.test_hard_budget_sweep
```

Result: 45 tests passed.

Full repository validation was also run:

```bash
python -m unittest discover -s tests
cargo test --release
```

Results:

- Python: 113 tests passed.
- Rust: 6 tests passed.

## Next Work

The next ALNS reward step should add risk control rather than only another
positive reward rule:

1. test a small no-improvement fallback reward grid, such as `0.0`, `0.02`, and
   `0.05`;
2. test an operator penalty when a selected operator appears in runs above a
   configured gap or cost-delta threshold;
3. keep `ils_p2_block_default`, `alns_adaptive_default`,
   `alns_adaptive_relative`, `alns_route_block_regret`,
   `alns_expensive_best`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1` as controls;
4. preserve `solution_cost_calls` as the hard-budget unit;
5. do not make Euclidean claims.
