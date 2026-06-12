# ILS Adaptive ALNS Diagnostic Report

Date: 2026-06-12

## Scope

This report documents the first adaptive ALNS operator-selection policy for the
Python ILS scaffold.

Evidence class:

- three-instance smoke: `diagnostic_evidence`;
- 17-instance diagnostic: `new_heuristic_result`.

Validation track: exact-known non-Euclidean instances up to 14 cities. Euclidean
`EUC_2D`/`VECTOR` instances remain excluded because their original conversion
semantics are unresolved.

## Adaptive Policy

The new perturbation profile is `alns_adaptive`.

It selects among the four fixed-pair ALNS operators:

| Operator | Initial weight |
| --- | ---: |
| `route_block+block_best` | 1.00 |
| `route_block+regret` | 0.75 |
| `expensive_edge+block_best` | 0.75 |
| `expensive_edge+regret` | 0.25 |

Default update parameters:

- `adaptive_alns_reward=1.0`;
- `adaptive_alns_decay=0.9`;
- `adaptive_alns_min_weight=0.1`;
- `adaptive_alns_max_weight=5.0`.

At each ILS perturbation iteration, all adaptive weights are decayed. If the
local-search result improves the global best solution, each selected operator
in that perturbation receives the reward. Weights are clipped to the configured
minimum and maximum.

Run-level, per-instance, and summary CSVs include:

- `perturbation_operator_counts`;
- `perturbation_best_update_counts`;
- `adaptive_alns_final_weights`.

The adaptive-selection probes do not change the hard budget definition. The
budget remains `solution_cost_calls`.

## Smoke Command

```bash
python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --protocol-label ils_adaptive_alns_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_adaptive_alns_smoke \
  --budget-note hard_solution_cost_call_ils_adaptive_alns_smoke \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config alns_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret \
  --ils-config alns_expensive_best:100:2:1:greedy:2:default:improvement:alns_expensive_edge_best \
  --ils-config alns_adaptive_default:100:2:1:greedy:2:default:improvement:alns_adaptive:1.0:0.9:0.1:5.0 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_adaptive_alns_smoke_runs.csv \
  --instance-output experiments/runs/ils_adaptive_alns_smoke_by_instance.csv \
  --summary-output experiments/runs/ils_adaptive_alns_smoke_summary.csv
```

Smoke outputs:

- `experiments/runs/ils_adaptive_alns_smoke_runs.csv`
- `experiments/runs/ils_adaptive_alns_smoke_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_smoke_summary.csv`
- `experiments/runs/ils_adaptive_alns_smoke_pairwise_runs.csv`
- `experiments/runs/ils_adaptive_alns_smoke_pairwise_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_smoke_pairwise_summary.csv`
- `experiments/runs/ils_adaptive_alns_smoke_internal_pairwise_runs.csv`
- `experiments/runs/ils_adaptive_alns_smoke_internal_pairwise_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_smoke_internal_pairwise_summary.csv`

The smoke produced 180 raw rows and no over-budget rows. All 30 adaptive rows
had final weight fields.

## 17-Instance Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --max-cities 14 \
  --protocol-label ils_adaptive_alns_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_adaptive_alns_v1 \
  --budget-note hard_solution_cost_call_ils_adaptive_alns_v1 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config alns_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret \
  --ils-config alns_expensive_best:100:2:1:greedy:2:default:improvement:alns_expensive_edge_best \
  --ils-config alns_adaptive_default:100:2:1:greedy:2:default:improvement:alns_adaptive:1.0:0.9:0.1:5.0 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_adaptive_alns_v1_runs.csv \
  --instance-output experiments/runs/ils_adaptive_alns_v1_by_instance.csv \
  --summary-output experiments/runs/ils_adaptive_alns_v1_summary.csv
```

17-instance outputs:

- `experiments/runs/ils_adaptive_alns_v1_runs.csv`
- `experiments/runs/ils_adaptive_alns_v1_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_v1_summary.csv`
- `experiments/runs/ils_adaptive_alns_v1_pairwise_runs.csv`
- `experiments/runs/ils_adaptive_alns_v1_pairwise_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_v1_pairwise_summary.csv`
- `experiments/runs/ils_adaptive_alns_v1_internal_pairwise_runs.csv`
- `experiments/runs/ils_adaptive_alns_v1_internal_pairwise_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_v1_internal_pairwise_summary.csv`

The 17-instance run produced 1,020 raw rows: 17 instances, 2 budgets, 6
configurations, and 5 fixed-seed runs per instance/configuration/budget. All
rows respected the hard `solution_cost_calls` budget. All 170 adaptive rows had
final weight fields.

## 17-Instance Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 5/17 | 9/85 | 15.650915% | 11.789474% | 0 |
| 600 | `alns_adaptive_default` | 9/17 | 17/85 | 5.845516% | 1.696970% | 0 |
| 600 | `alns_expensive_best` | 5/17 | 10/85 | 5.290586% | 2.970297% | 0 |
| 600 | `alns_route_block_regret` | 9/17 | 20/85 | 6.132623% | 2.666667% | 0 |
| 600 | `ils_p2_block_default` | 6/17 | 10/85 | 5.389944% | 2.377972% | 0 |
| 600 | `memetic_p50_lp1` | 0/17 | 0/85 | 21.742699% | 18.022528% | 0 |
| 1200 | `grasp_rcl2_lsp1` | 8/17 | 15/85 | 8.941743% | 2.666667% | 0 |
| 1200 | `alns_adaptive_default` | 8/17 | 19/85 | 2.817686% | 1.452785% | 0 |
| 1200 | `alns_expensive_best` | 9/17 | 18/85 | 4.617465% | 1.197605% | 0 |
| 1200 | `alns_route_block_regret` | 12/17 | 31/85 | 4.338061% | 0.896287% | 0 |
| 1200 | `ils_p2_block_default` | 10/17 | 23/85 | 3.858416% | 0.968523% | 0 |
| 1200 | `memetic_p50_lp1` | 0/17 | 0/85 | 15.927355% | 8.837772% | 0 |

## Internal Pairwise Against Controls

Source:
`experiments/runs/ils_adaptive_alns_v1_internal_pairwise_summary.csv`.

| Budget | Pair | First better | Second better | Ties | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: |
| 600 | `adaptive` vs `block_reinsert` | 40/85 | 35/85 | 10 | 0.455572 pp |
| 600 | `adaptive` vs `expensive_best` | 44/85 | 29/85 | 12 | 0.554930 pp |
| 600 | `adaptive` vs `route_regret` | 40/85 | 31/85 | 14 | -0.287107 pp |
| 1200 | `adaptive` vs `block_reinsert` | 35/85 | 29/85 | 21 | -1.040730 pp |
| 1200 | `adaptive` vs `expensive_best` | 42/85 | 24/85 | 19 | -1.799778 pp |
| 1200 | `adaptive` vs `route_regret` | 33/85 | 27/85 | 25 | -1.520375 pp |

Positive mean gap deltas mean the adaptive configuration has a higher mean gap
than the comparator. Negative values favor the adaptive configuration.

## Operator Diagnostics

Summary-level adaptive operator counts:

| Budget | Operator counts | Best-update counts | Mean final weights |
| ---: | --- | --- | --- |
| 600 | `expensive_edge+block_best:1321`; `expensive_edge+regret:570`; `route_block+block_best:1494`; `route_block+regret:1435` | `expensive_edge+block_best:226`; `expensive_edge+regret:93`; `route_block+block_best:205`; `route_block+regret:308` | `expensive_edge+block_best:0.890531`; `expensive_edge+regret:0.491565`; `route_block+block_best:0.767008`; `route_block+regret:1.329538` |
| 1200 | `expensive_edge+block_best:2246`; `expensive_edge+regret:1532`; `route_block+block_best:2755`; `route_block+regret:2293` | `expensive_edge+block_best:247`; `expensive_edge+regret:147`; `route_block+block_best:326`; `route_block+regret:324` | `expensive_edge+block_best:0.360457`; `expensive_edge+regret:0.381684`; `route_block+block_best:0.439833`; `route_block+regret:0.887238` |

The default update rule tends to keep `route_block+regret` at the highest final
weight. This is consistent with its high best-update count, but the 17-instance
fixed-pair diagnostic showed tail-risk in its mean gap. The next adaptive
variant should therefore test a reward rule that accounts for improvement
magnitude or penalizes damaging runs, not only best-update occurrence.

## Interpretation

The adaptive profile is promising but not selected as the new control.

Main observations:

- At budget 600, `alns_adaptive_default` improves exact-match frequency over
  `block_reinsert` but has a worse mean and median gap.
- At budget 1200, `alns_adaptive_default` has a better mean gap than
  `block_reinsert`, but worse exact-best instance count and fewer exact-match
  runs.
- The pairwise sign-test evidence against `block_reinsert` is not decisive at
  either budget.
- The reward rule overweights operators that create best updates without
  considering tail risk or improvement magnitude.

Decision: keep `ils_p2_block_default` as the current best hard-budget heuristic
control on the exact-known non-Euclidean track. Do not promote
`alns_adaptive_default`.

This is not a Euclidean reproduction claim, not a claim of global algorithmic
dominance, and not evidence that the original paper's Euclidean rows have been
resolved.

## Validation

Focused tests were run after implementation:

```bash
python -m unittest tests.test_ils tests.test_hard_budget_sweep
```

Result: 42 tests passed.

Full repository validation was also run:

```bash
python -m unittest discover -s tests
cargo test --release
```

Results:

- Python: 110 tests passed.
- Rust: 6 tests passed.

## Next Work

The next ALNS step should tune the adaptive reward mechanism rather than
promote the current default:

1. test reward by relative improvement magnitude, not only best-update count;
2. add a penalty or lower reward for operators involved in high-cost accepted
   local optima;
3. compare against `ils_p2_block_default`, `alns_adaptive_default`,
   `alns_route_block_regret`, and `alns_expensive_best`;
4. keep `grasp_rcl2_lsp1` and `memetic_p50_lp1` as historical controls;
5. maintain the same hard `solution_cost_calls` budget contract.
