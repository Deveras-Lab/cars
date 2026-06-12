# ILS ALNS Fixed-Pair Diagnostic Report

Date: 2026-06-12

## Scope

This report documents the fixed-pair split of the earlier `alns_light`
perturbation family.

Evidence class:

- three-instance smoke: `diagnostic_evidence`;
- 17-instance diagnostic: `new_heuristic_result`.

Validation track: exact-known non-Euclidean instances up to 14 cities. Euclidean
`EUC_2D`/`VECTOR` instances remain excluded because their original conversion
semantics are unresolved.

## Implementation

The ILS perturbation profile now accepts four fixed ALNS-style profiles:

| Profile | Removal policy | Repair policy | Operator label |
| --- | --- | --- | --- |
| `alns_route_block_best` | `route_block` | `block_best` | `route_block+block_best` |
| `alns_route_block_regret` | `route_block` | `regret` | `route_block+regret` |
| `alns_expensive_edge_best` | `expensive_edge` | `block_best` | `expensive_edge+block_best` |
| `alns_expensive_edge_regret` | `expensive_edge` | `regret` | `expensive_edge+regret` |

Run-level, per-instance, and summary CSVs now include:

- `perturbation_operator_counts`;
- `perturbation_best_update_counts`.

The counts are diagnostics only. Edge probes used inside destroy/repair scoring
are not counted as full objective evaluations; the hard budget remains
`solution_cost_calls`.

## Smoke Command

```bash
python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --protocol-label ils_alns_fixed_pair_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_alns_fixed_pair_smoke \
  --budget-note hard_solution_cost_call_ils_alns_fixed_pair_smoke \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config alns_route_block_best:100:2:1:greedy:2:default:improvement:alns_route_block_best \
  --ils-config alns_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret \
  --ils-config alns_expensive_best:100:2:1:greedy:2:default:improvement:alns_expensive_edge_best \
  --ils-config alns_expensive_regret:100:2:1:greedy:2:default:improvement:alns_expensive_edge_regret \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_alns_fixed_pair_smoke_runs.csv \
  --instance-output experiments/runs/ils_alns_fixed_pair_smoke_by_instance.csv \
  --summary-output experiments/runs/ils_alns_fixed_pair_smoke_summary.csv
```

Smoke outputs:

- `experiments/runs/ils_alns_fixed_pair_smoke_runs.csv`
- `experiments/runs/ils_alns_fixed_pair_smoke_by_instance.csv`
- `experiments/runs/ils_alns_fixed_pair_smoke_summary.csv`
- `experiments/runs/ils_alns_fixed_pair_smoke_pairwise_runs.csv`
- `experiments/runs/ils_alns_fixed_pair_smoke_pairwise_by_instance.csv`
- `experiments/runs/ils_alns_fixed_pair_smoke_pairwise_summary.csv`
- `experiments/runs/ils_alns_fixed_pair_smoke_internal_pairwise_runs.csv`
- `experiments/runs/ils_alns_fixed_pair_smoke_internal_pairwise_by_instance.csv`
- `experiments/runs/ils_alns_fixed_pair_smoke_internal_pairwise_summary.csv`

The smoke produced 210 raw rows and no over-budget rows. All 150 ILS rows had
non-empty operator counts.

## 17-Instance Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --max-cities 14 \
  --protocol-label ils_alns_fixed_pair_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_alns_fixed_pair_v1 \
  --budget-note hard_solution_cost_call_ils_alns_fixed_pair_v1 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config alns_route_block_best:100:2:1:greedy:2:default:improvement:alns_route_block_best \
  --ils-config alns_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret \
  --ils-config alns_expensive_best:100:2:1:greedy:2:default:improvement:alns_expensive_edge_best \
  --ils-config alns_expensive_regret:100:2:1:greedy:2:default:improvement:alns_expensive_edge_regret \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_alns_fixed_pair_v1_runs.csv \
  --instance-output experiments/runs/ils_alns_fixed_pair_v1_by_instance.csv \
  --summary-output experiments/runs/ils_alns_fixed_pair_v1_summary.csv
```

17-instance outputs:

- `experiments/runs/ils_alns_fixed_pair_v1_runs.csv`
- `experiments/runs/ils_alns_fixed_pair_v1_by_instance.csv`
- `experiments/runs/ils_alns_fixed_pair_v1_summary.csv`
- `experiments/runs/ils_alns_fixed_pair_v1_pairwise_runs.csv`
- `experiments/runs/ils_alns_fixed_pair_v1_pairwise_by_instance.csv`
- `experiments/runs/ils_alns_fixed_pair_v1_pairwise_summary.csv`
- `experiments/runs/ils_alns_fixed_pair_v1_internal_pairwise_runs.csv`
- `experiments/runs/ils_alns_fixed_pair_v1_internal_pairwise_by_instance.csv`
- `experiments/runs/ils_alns_fixed_pair_v1_internal_pairwise_summary.csv`

The 17-instance run produced 1,190 raw rows: 17 instances, 2 budgets, 7
configurations, and 5 fixed-seed runs per instance/configuration/budget. All
rows respected the hard `solution_cost_calls` budget. All 850 ILS raw rows had
non-empty operator counts.

## 17-Instance Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 5/17 | 9/85 | 15.650915% | 11.789474% | 0 |
| 600 | `alns_expensive_best` | 5/17 | 10/85 | 5.290586% | 2.970297% | 0 |
| 600 | `alns_expensive_regret` | 5/17 | 9/85 | 7.093609% | 3.677343% | 0 |
| 600 | `alns_route_block_best` | 6/17 | 10/85 | 5.389944% | 2.377972% | 0 |
| 600 | `alns_route_block_regret` | 9/17 | 20/85 | 6.132623% | 2.666667% | 0 |
| 600 | `ils_p2_block_default` | 6/17 | 10/85 | 5.389944% | 2.377972% | 0 |
| 600 | `memetic_p50_lp1` | 0/17 | 0/85 | 21.742699% | 18.022528% | 0 |
| 1200 | `grasp_rcl2_lsp1` | 8/17 | 15/85 | 8.941743% | 2.666667% | 0 |
| 1200 | `alns_expensive_best` | 9/17 | 18/85 | 4.617465% | 1.197605% | 0 |
| 1200 | `alns_expensive_regret` | 9/17 | 12/85 | 8.325132% | 3.567182% | 0 |
| 1200 | `alns_route_block_best` | 10/17 | 23/85 | 3.858416% | 0.968523% | 0 |
| 1200 | `alns_route_block_regret` | 12/17 | 31/85 | 4.338061% | 0.896287% | 0 |
| 1200 | `ils_p2_block_default` | 10/17 | 23/85 | 3.858416% | 0.968523% | 0 |
| 1200 | `memetic_p50_lp1` | 0/17 | 0/85 | 15.927355% | 8.837772% | 0 |

## Internal Pairwise Against Block-Reinsert

Source:
`experiments/runs/ils_alns_fixed_pair_v1_internal_pairwise_summary.csv`.

| Budget | Pair | First better | Second better | Ties | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: |
| 600 | `expensive_best` vs `block_reinsert` | 40/85 | 36/85 | 9 | -0.099358 pp |
| 600 | `expensive_regret` vs `block_reinsert` | 31/85 | 45/85 | 9 | 1.703666 pp |
| 600 | `route_best` vs `block_reinsert` | 0/85 | 0/85 | 85 | 0.000000 pp |
| 600 | `route_regret` vs `block_reinsert` | 38/85 | 33/85 | 14 | 0.742679 pp |
| 1200 | `expensive_best` vs `block_reinsert` | 27/85 | 41/85 | 17 | 0.759049 pp |
| 1200 | `expensive_regret` vs `block_reinsert` | 25/85 | 46/85 | 14 | 4.466716 pp |
| 1200 | `route_best` vs `block_reinsert` | 0/85 | 0/85 | 85 | 0.000000 pp |
| 1200 | `route_regret` vs `block_reinsert` | 33/85 | 26/85 | 26 | 0.479645 pp |

Positive mean gap deltas mean the first configuration has a higher mean gap
than `block_reinsert`. Negative values favor the first configuration.

## Interpretation

The fixed-pair split validates the ALNS diagnostic plumbing, but it does not
select a new baseline.

Main observations:

- `alns_route_block_best` is behaviorally identical to `block_reinsert`, as
  expected from the same random route-block removal and block-best repair
  policy.
- `alns_expensive_edge_best` is competitive but not robustly better: it has a
  slightly lower mean gap at budget 600 and a worse mean gap at budget 1200.
- `alns_route_block_regret` increases exact-match frequency, especially at
  budget 1200, but has worse mean gap than `block_reinsert`, indicating heavier
  tail risk.
- `alns_expensive_edge_regret` is not a good candidate for promotion.

Decision: keep `ils_p2_block_default` as the current best hard-budget heuristic
control on the exact-known non-Euclidean track. Do not promote any fixed ALNS
pair from this run.

This is not a Euclidean reproduction claim, not a claim of global algorithmic
dominance, and not evidence that the original paper's Euclidean rows have been
resolved.

## Validation

Focused tests were run after the implementation:

```bash
python -m unittest tests.test_ils tests.test_hard_budget_sweep
```

Result: 37 tests passed.

Full repository validation was also run:

```bash
python -m unittest discover -s tests
cargo test --release
```

Results:

- Python: 105 tests passed.
- Rust: 6 tests passed.

## Next Work

The next ALNS step should use the operator diagnostics rather than add another
unweighted random mix:

1. keep `block_reinsert` as the control;
2. treat `route_block+regret` as a diversification candidate with tail-risk
   safeguards;
3. treat `expensive_edge+block_best` as a secondary candidate for adaptive
   selection;
4. exclude or strongly downweight `expensive_edge+regret` unless a narrower
   use case is identified;
5. test adaptive operator weights only after parser/config tests cover the
   weighting parameters and CSV outputs expose operator weights or selections.
