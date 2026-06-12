# ILS Adaptive ALNS Penalty Diagnostic Report

Date: 2026-06-12

## Scope

This report documents the first negative-feedback mechanism for the Python ILS
adaptive ALNS scaffold.

Evidence class:

- three-instance smoke: `diagnostic_evidence`;
- 17-instance diagnostic: `new_heuristic_result`.

Validation track: exact-known non-Euclidean instances up to 14 cities. Euclidean
`EUC_2D`/`VECTOR` instances remain excluded because their original conversion
semantics are unresolved.

## Penalty Rule

The adaptive ALNS weight update now supports:

- `adaptive_alns_penalty`;
- `adaptive_alns_penalty_threshold_percent`;
- `adaptive_alns_penalty_counts` in hard-budget CSVs.

After decay and reward computation, the selected operator loses
`adaptive_alns_penalty` if the candidate local optimum does not improve the
global best and its cost is above:

```text
best_cost * (1 + adaptive_alns_penalty_threshold_percent / 100)
```

The tested candidates reused the relative-improvement reward rule and the
previously most promising fallback value:

- `alns_penalty_p010_t0`: penalty `0.10`, threshold `0.0%`;
- `alns_penalty_p020_t0`: penalty `0.20`, threshold `0.0%`;
- `alns_penalty_p020_t2`: penalty `0.20`, threshold `2.0%`.

## Smoke Command

```bash
python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --protocol-label ils_adaptive_alns_penalty_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_adaptive_alns_penalty_smoke \
  --budget-note hard_solution_cost_call_ils_adaptive_alns_penalty_smoke \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config alns_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret \
  --ils-config alns_expensive_best:100:2:1:greedy:2:default:improvement:alns_expensive_edge_best \
  --ils-config alns_adaptive_default:100:2:1:greedy:2:default:improvement:alns_adaptive:1.0:0.9:0.1:5.0 \
  --ils-config alns_adaptive_relative:100:2:1:greedy:2:default:improvement:alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.0 \
  --ils-config alns_relative_fallback_002:100:2:1:greedy:2:default:improvement:alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.02 \
  --ils-config alns_penalty_p010_t0:100:2:1:greedy:2:default:improvement:alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.02:0.10:0.0 \
  --ils-config alns_penalty_p020_t0:100:2:1:greedy:2:default:improvement:alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.02:0.20:0.0 \
  --ils-config alns_penalty_p020_t2:100:2:1:greedy:2:default:improvement:alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.02:0.20:2.0 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_adaptive_alns_penalty_smoke_runs.csv \
  --instance-output experiments/runs/ils_adaptive_alns_penalty_smoke_by_instance.csv \
  --summary-output experiments/runs/ils_adaptive_alns_penalty_smoke_summary.csv
```

The smoke produced 330 raw rows, 66 by-instance rows, and 22 summary rows.

## 17-Instance Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --max-cities 14 \
  --protocol-label ils_adaptive_alns_penalty_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_adaptive_alns_penalty_v1 \
  --budget-note hard_solution_cost_call_ils_adaptive_alns_penalty_v1 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config alns_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret \
  --ils-config alns_expensive_best:100:2:1:greedy:2:default:improvement:alns_expensive_edge_best \
  --ils-config alns_adaptive_default:100:2:1:greedy:2:default:improvement:alns_adaptive:1.0:0.9:0.1:5.0 \
  --ils-config alns_adaptive_relative:100:2:1:greedy:2:default:improvement:alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.0 \
  --ils-config alns_relative_fallback_002:100:2:1:greedy:2:default:improvement:alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.02 \
  --ils-config alns_penalty_p010_t0:100:2:1:greedy:2:default:improvement:alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.02:0.10:0.0 \
  --ils-config alns_penalty_p020_t0:100:2:1:greedy:2:default:improvement:alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.02:0.20:0.0 \
  --ils-config alns_penalty_p020_t2:100:2:1:greedy:2:default:improvement:alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.02:0.20:2.0 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_adaptive_alns_penalty_v1_runs.csv \
  --instance-output experiments/runs/ils_adaptive_alns_penalty_v1_by_instance.csv \
  --summary-output experiments/runs/ils_adaptive_alns_penalty_v1_summary.csv
```

Pairwise command:

```bash
python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_adaptive_alns_penalty_v1_runs.csv \
  --pair p010_vs_block:ils:alns_penalty_p010_t0:ils:ils_p2_block_default \
  --pair p020t0_vs_block:ils:alns_penalty_p020_t0:ils:ils_p2_block_default \
  --pair p020t2_vs_block:ils:alns_penalty_p020_t2:ils:ils_p2_block_default \
  --pair p010_vs_fallback002:ils:alns_penalty_p010_t0:ils:alns_relative_fallback_002 \
  --pair p020t0_vs_fallback002:ils:alns_penalty_p020_t0:ils:alns_relative_fallback_002 \
  --pair p020t2_vs_fallback002:ils:alns_penalty_p020_t2:ils:alns_relative_fallback_002 \
  --pair p010_vs_adaptive_default:ils:alns_penalty_p010_t0:ils:alns_adaptive_default \
  --pair p010_vs_relative0:ils:alns_penalty_p010_t0:ils:alns_adaptive_relative \
  --pair p010_vs_route_regret:ils:alns_penalty_p010_t0:ils:alns_route_block_regret \
  --pair p010_vs_expensive_best:ils:alns_penalty_p010_t0:ils:alns_expensive_best \
  --pair p010_vs_p020t0:ils:alns_penalty_p010_t0:ils:alns_penalty_p020_t0 \
  --pair p010_vs_p020t2:ils:alns_penalty_p010_t0:ils:alns_penalty_p020_t2 \
  --protocol-label ils_adaptive_alns_penalty_v1_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_adaptive_alns_penalty_v1 \
  --output experiments/runs/ils_adaptive_alns_penalty_v1_pairwise_runs.csv \
  --instance-output experiments/runs/ils_adaptive_alns_penalty_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_adaptive_alns_penalty_v1_pairwise_summary.csv
```

## Outputs

- `experiments/runs/ils_adaptive_alns_penalty_smoke_runs.csv`
- `experiments/runs/ils_adaptive_alns_penalty_smoke_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_penalty_smoke_summary.csv`
- `experiments/runs/ils_adaptive_alns_penalty_v1_runs.csv`
- `experiments/runs/ils_adaptive_alns_penalty_v1_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_penalty_v1_summary.csv`
- `experiments/runs/ils_adaptive_alns_penalty_v1_pairwise_runs.csv`
- `experiments/runs/ils_adaptive_alns_penalty_v1_pairwise_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_penalty_v1_pairwise_summary.csv`

The 17-instance run produced 1,870 raw rows: 17 instances, 2 budgets, 11
configurations, and 5 fixed-seed runs per instance/configuration/budget. The
pairwise file contains 2,040 paired run rows. The summary reports zero
over-budget rows for every configuration.

## 17-Instance Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 5/17 | 9/85 | 15.650915% | 11.789474% | 0 |
| 600 | `alns_adaptive_default` | 9/17 | 17/85 | 5.845516% | 1.696970% | 0 |
| 600 | `alns_adaptive_relative` | 8/17 | 19/85 | 6.004601% | 2.615933% | 0 |
| 600 | `alns_relative_fallback_002` | 6/17 | 16/85 | 6.092199% | 2.615933% | 0 |
| 600 | `alns_penalty_p010_t0` | 8/17 | 21/85 | 5.824163% | 2.419355% | 0 |
| 600 | `alns_penalty_p020_t0` | 8/17 | 19/85 | 5.301774% | 2.252816% | 0 |
| 600 | `alns_penalty_p020_t2` | 9/17 | 18/85 | 5.169071% | 2.666667% | 0 |
| 600 | `alns_expensive_best` | 5/17 | 10/85 | 5.290586% | 2.970297% | 0 |
| 600 | `alns_route_block_regret` | 9/17 | 20/85 | 6.132623% | 2.666667% | 0 |
| 600 | `ils_p2_block_default` | 6/17 | 10/85 | 5.389944% | 2.377972% | 0 |
| 600 | `memetic_p50_lp1` | 0/17 | 0/85 | 21.742699% | 18.022528% | 0 |
| 1200 | `grasp_rcl2_lsp1` | 8/17 | 15/85 | 8.941743% | 2.666667% | 0 |
| 1200 | `alns_adaptive_default` | 8/17 | 19/85 | 2.817686% | 1.452785% | 0 |
| 1200 | `alns_adaptive_relative` | 9/17 | 24/85 | 2.918002% | 0.672043% | 0 |
| 1200 | `alns_relative_fallback_002` | 10/17 | 27/85 | 2.776059% | 0.896287% | 0 |
| 1200 | `alns_penalty_p010_t0` | 10/17 | 23/85 | 3.295253% | 1.452785% | 0 |
| 1200 | `alns_penalty_p020_t0` | 11/17 | 25/85 | 3.109583% | 1.197605% | 0 |
| 1200 | `alns_penalty_p020_t2` | 10/17 | 20/85 | 2.880697% | 1.152369% | 0 |
| 1200 | `alns_expensive_best` | 9/17 | 18/85 | 4.617465% | 1.197605% | 0 |
| 1200 | `alns_route_block_regret` | 12/17 | 31/85 | 4.338061% | 0.896287% | 0 |
| 1200 | `ils_p2_block_default` | 10/17 | 23/85 | 3.858416% | 0.968523% | 0 |
| 1200 | `memetic_p50_lp1` | 0/17 | 0/85 | 15.927355% | 8.837772% | 0 |

## Pairwise Highlights

Source: `experiments/runs/ils_adaptive_alns_penalty_v1_pairwise_summary.csv`.

Positive mean gap deltas mean the penalty variant has a higher mean gap than
the comparator. Negative values favor the penalty variant.

| Budget | Pair | First better | Second better | Ties | Mean gap delta | Sign-test p |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `p020_t0` vs `block_reinsert` | 44/85 | 29/85 | 12 | -0.088170 pp | 0.1006437 |
| 600 | `p020_t2` vs `block_reinsert` | 43/85 | 30/85 | 12 | -0.220873 pp | 0.1597117 |
| 600 | `p020_t0` vs `fallback_002` | 29/85 | 28/85 | 28 | -0.790425 pp | 1.0000000 |
| 600 | `p020_t2` vs `fallback_002` | 28/85 | 31/85 | 26 | -0.923128 pp | 0.7948437 |
| 1200 | `p020_t0` vs `block_reinsert` | 36/85 | 28/85 | 21 | -0.748833 pp | 0.3817328 |
| 1200 | `p020_t2` vs `block_reinsert` | 33/85 | 28/85 | 24 | -0.977719 pp | 0.6089207 |
| 1200 | `p020_t0` vs `fallback_002` | 25/85 | 26/85 | 34 | 0.333524 pp | 1.0000000 |
| 1200 | `p020_t2` vs `fallback_002` | 25/85 | 26/85 | 34 | 0.104638 pp | 1.0000000 |
| 1200 | `p010_t0` vs `adaptive_relative` | 16/85 | 30/85 | 39 | 0.377251 pp | 0.0540760 |

## Operator Diagnostics

Penalty counts are high by design because the threshold is compared against the
current global best. For the two more competitive penalty settings:

| Budget | Config | Penalty counts | Mean final weights |
| ---: | --- | --- | --- |
| 600 | `p020_t0` | `expensive_edge+block_best:1036`; `expensive_edge+regret:666`; `route_block+block_best:1092`; `route_block+regret:958` | `expensive_edge+block_best:0.453081`; `expensive_edge+regret:0.434711`; `route_block+block_best:0.418262`; `route_block+regret:0.659710` |
| 600 | `p020_t2` | `expensive_edge+block_best:934`; `expensive_edge+regret:580`; `route_block+block_best:1024`; `route_block+regret:852` | `expensive_edge+block_best:0.489741`; `expensive_edge+regret:0.538857`; `route_block+block_best:0.438281`; `route_block+regret:0.781403` |
| 1200 | `p020_t0` | `expensive_edge+block_best:1707`; `expensive_edge+regret:1329`; `route_block+block_best:1910`; `route_block+regret:1494` | `expensive_edge+block_best:0.194395`; `expensive_edge+regret:0.445628`; `route_block+block_best:0.241165`; `route_block+regret:0.433134` |
| 1200 | `p020_t2` | `expensive_edge+block_best:1548`; `expensive_edge+regret:1148`; `route_block+block_best:1594`; `route_block+regret:1316` | `expensive_edge+block_best:0.226190`; `expensive_edge+regret:0.463911`; `route_block+block_best:0.273978`; `route_block+regret:0.423182` |

The penalty suppresses final weights relative to the positive-fallback variant,
but does not create a robust dominance pattern.

## Interpretation

The penalty mechanism is validated as instrumentation and as a candidate
adaptive control, but it is not selected as a new baseline.

Main observations:

- At budget 600, `p020_t2` has the best mean gap among the tested penalty
  variants and beats `block_reinsert` in mean gap by 0.220873 percentage
  points, but the paired sign-test evidence is weak.
- At budget 1200, `p020_t2` still improves mean gap over `block_reinsert`, but
  `alns_relative_fallback_002` and `alns_adaptive_default` remain better in
  mean gap.
- `p020_t0` has the highest exact-best instance count among penalty variants at
  budget 1200, but its mean gap is worse than `fallback_002`,
  `adaptive_default`, and `adaptive_relative`.
- `p010_t0` increases exact-match count at budget 600 but is weaker at budget
  1200 and is nearly worse than `adaptive_relative` by paired sign test.

Decision: keep `ils_p2_block_default` as the current hard-budget control on the
exact-known non-Euclidean track. Keep `alns_relative_fallback_002` and
`alns_penalty_p020_t2` as diagnostic candidates only. Stop treating small ALNS
reward/penalty tweaks as the highest-priority next cycle unless a stronger
protocol is explicitly requested.

This is not a Euclidean reproduction claim, not a claim of global algorithmic
dominance, and not evidence that the original paper's Euclidean rows have been
resolved.

## Validation

Focused implementation tests:

```bash
python -m py_compile src/graph_optimization/ils.py scripts/run_hard_budget_sweep.py
python -m unittest tests.test_ils tests.test_hard_budget_sweep
```

Result: 49 tests passed.

Full validation:

```bash
python -m unittest discover -s tests
cargo test --release
```

Results:

- roadmap reference test: 2 tests passed;
- Python full suite: 117 tests passed;
- Rust release suite: 6 tests passed.

## Next Work

The next algorithmic cycle should move away from small adaptive ALNS
weight-update tweaks and test one of these larger mechanisms:

1. annealed ILS acceptance with decaying worsening tolerance;
2. a new destroy/repair operator that changes the route and segment structure
   more substantially;
3. the arbitrary return-city variation with one heuristic adapted to the
   modified semantics.
