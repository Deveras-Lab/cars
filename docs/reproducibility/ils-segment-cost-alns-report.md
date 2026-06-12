# ILS Segment-Cost ALNS Diagnostic Report

Date: 2026-06-12

## Scope

This report documents a new fixed ALNS removal policy for the Python ILS
research scaffold. The operator targets expensive rental segments rather than
only random route blocks or high-cost travel edges.

Evidence class:

- three-instance smoke: `diagnostic_evidence`;
- 17-instance diagnostic: `new_heuristic_result`.

Validation track: exact-known non-Euclidean instances up to 14 cities. Euclidean
`EUC_2D`/`VECTOR` instances remain excluded because their original conversion
semantics are unresolved.

## Operator

The new removal policy is `segment_cost`. For each rental segment in the current
solution, it computes:

```text
segment travel cost + segment return fee
```

It selects one of the top three most expensive segments, removes a small cyclic
route block starting at that segment's drop-off city, and repairs the route with
one of the existing insertion policies:

- `alns_segment_cost_best`: `segment_cost + block_best`;
- `alns_segment_cost_regret`: `segment_cost + regret`.

The resulting tour receives cheapest-edge cars and then passes through the
existing solution repair and local search machinery. Operator counts use labels
such as `segment_cost+regret`.

## Smoke Command

```bash
python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --protocol-label ils_segment_cost_alns_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_segment_cost_alns_smoke \
  --budget-note hard_solution_cost_call_ils_segment_cost_alns_smoke \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config alns_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret \
  --ils-config alns_expensive_best:100:2:1:greedy:2:default:improvement:alns_expensive_edge_best \
  --ils-config alns_segment_best:100:2:1:greedy:2:default:improvement:alns_segment_cost_best \
  --ils-config alns_segment_regret:100:2:1:greedy:2:default:improvement:alns_segment_cost_regret \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_segment_cost_alns_smoke_runs.csv \
  --instance-output experiments/runs/ils_segment_cost_alns_smoke_by_instance.csv \
  --summary-output experiments/runs/ils_segment_cost_alns_smoke_summary.csv
```

The smoke produced 210 raw rows, 42 by-instance rows, and 14 summary rows.

## 17-Instance Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --max-cities 14 \
  --protocol-label ils_segment_cost_alns_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_segment_cost_alns_v1 \
  --budget-note hard_solution_cost_call_ils_segment_cost_alns_v1 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config alns_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret \
  --ils-config alns_expensive_best:100:2:1:greedy:2:default:improvement:alns_expensive_edge_best \
  --ils-config alns_segment_best:100:2:1:greedy:2:default:improvement:alns_segment_cost_best \
  --ils-config alns_segment_regret:100:2:1:greedy:2:default:improvement:alns_segment_cost_regret \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_segment_cost_alns_v1_runs.csv \
  --instance-output experiments/runs/ils_segment_cost_alns_v1_by_instance.csv \
  --summary-output experiments/runs/ils_segment_cost_alns_v1_summary.csv
```

Pairwise command:

```bash
python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_segment_cost_alns_v1_runs.csv \
  --pair segment_best_vs_block:ils:alns_segment_best:ils:ils_p2_block_default \
  --pair segment_regret_vs_block:ils:alns_segment_regret:ils:ils_p2_block_default \
  --pair segment_best_vs_route_regret:ils:alns_segment_best:ils:alns_route_block_regret \
  --pair segment_regret_vs_route_regret:ils:alns_segment_regret:ils:alns_route_block_regret \
  --pair segment_best_vs_expensive_best:ils:alns_segment_best:ils:alns_expensive_best \
  --pair segment_regret_vs_expensive_best:ils:alns_segment_regret:ils:alns_expensive_best \
  --pair segment_best_vs_grasp:ils:alns_segment_best:grasp_vnd:grasp_rcl2_lsp1 \
  --pair segment_regret_vs_grasp:ils:alns_segment_regret:grasp_vnd:grasp_rcl2_lsp1 \
  --protocol-label ils_segment_cost_alns_v1_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_segment_cost_alns_v1 \
  --output experiments/runs/ils_segment_cost_alns_v1_pairwise_runs.csv \
  --instance-output experiments/runs/ils_segment_cost_alns_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_segment_cost_alns_v1_pairwise_summary.csv
```

## Outputs

- `experiments/runs/ils_segment_cost_alns_smoke_runs.csv`
- `experiments/runs/ils_segment_cost_alns_smoke_by_instance.csv`
- `experiments/runs/ils_segment_cost_alns_smoke_summary.csv`
- `experiments/runs/ils_segment_cost_alns_v1_runs.csv`
- `experiments/runs/ils_segment_cost_alns_v1_by_instance.csv`
- `experiments/runs/ils_segment_cost_alns_v1_summary.csv`
- `experiments/runs/ils_segment_cost_alns_v1_pairwise_runs.csv`
- `experiments/runs/ils_segment_cost_alns_v1_pairwise_by_instance.csv`
- `experiments/runs/ils_segment_cost_alns_v1_pairwise_summary.csv`

The 17-instance run produced 1,190 raw rows, 238 by-instance rows, and 14
summary rows. The pairwise analysis produced 1,360 paired run rows, 272 paired
by-instance rows, and 16 pairwise summary rows.

## 17-Instance Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 5/17 | 9/85 | 15.650915% | 11.789474% | 0 |
| 600 | `alns_expensive_best` | 5/17 | 10/85 | 5.290586% | 2.970297% | 0 |
| 600 | `alns_route_block_regret` | 9/17 | 20/85 | 6.132623% | 2.666667% | 0 |
| 600 | `alns_segment_best` | 2/17 | 5/85 | 8.303417% | 4.166667% | 0 |
| 600 | `alns_segment_regret` | 6/17 | 13/85 | 8.084187% | 3.536068% | 0 |
| 600 | `ils_p2_block_default` | 6/17 | 10/85 | 5.389944% | 2.377972% | 0 |
| 600 | `memetic_p50_lp1` | 0/17 | 0/85 | 21.742699% | 18.022528% | 0 |
| 1200 | `grasp_rcl2_lsp1` | 8/17 | 15/85 | 8.941743% | 2.666667% | 0 |
| 1200 | `alns_expensive_best` | 9/17 | 18/85 | 4.617465% | 1.197605% | 0 |
| 1200 | `alns_route_block_regret` | 12/17 | 31/85 | 4.338061% | 0.896287% | 0 |
| 1200 | `alns_segment_best` | 8/17 | 16/85 | 5.341510% | 1.696970% | 0 |
| 1200 | `alns_segment_regret` | 11/17 | 16/85 | 6.762374% | 2.666667% | 0 |
| 1200 | `ils_p2_block_default` | 10/17 | 23/85 | 3.858416% | 0.968523% | 0 |
| 1200 | `memetic_p50_lp1` | 0/17 | 0/85 | 15.927355% | 8.837772% | 0 |

## Pairwise Highlights

Source: `experiments/runs/ils_segment_cost_alns_v1_pairwise_summary.csv`.
Positive mean gap deltas mean the segment-cost variant has a higher mean gap
than the comparator. Negative values favor the segment-cost variant.

| Budget | Pair | Segment-cost better | Comparator better | Ties | Mean gap delta | Sign-test p |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `segment_best` vs `block_reinsert` | 23/85 | 53/85 | 9 | 2.913474 pp | 0.000765 |
| 600 | `segment_regret` vs `block_reinsert` | 31/85 | 45/85 | 9 | 2.694243 pp | 0.135385 |
| 600 | `segment_best` vs `route_block_regret` | 23/85 | 53/85 | 9 | 2.170795 pp | 0.000765 |
| 600 | `segment_regret` vs `route_block_regret` | 25/85 | 45/85 | 15 | 1.951564 pp | 0.022463 |
| 1200 | `segment_best` vs `block_reinsert` | 20/85 | 50/85 | 15 | 1.483094 pp | 0.000440 |
| 1200 | `segment_regret` vs `block_reinsert` | 25/85 | 46/85 | 14 | 2.903959 pp | 0.016995 |
| 1200 | `segment_best` vs `route_block_regret` | 25/85 | 48/85 | 12 | 1.003449 pp | 0.009542 |
| 1200 | `segment_regret` vs `route_block_regret` | 18/85 | 45/85 | 22 | 2.424313 pp | 0.000898 |

## Interpretation

The `segment_cost` removal policy is validated as a feasible, instrumented
destroy/repair operator, but it is not selected as a baseline or as the next
adaptive ALNS component.

Main observations:

- `alns_segment_best` and `alns_segment_regret` both preserve budget accounting
  and produce valid operator-count traces.
- Both segment-cost variants are worse than `ils_p2_block_default` in mean gap
  at budgets 600 and 1200.
- The pairwise evidence is unfavorable against both `block_reinsert` and
  `route_block_regret`.
- `segment_cost+regret` increases exact matches over `block_reinsert` at budget
  600, but this does not compensate for the worse mean/median gap and weaker
  budget-1200 behavior.

Decision: keep `ils_p2_block_default` as the current hard-budget control.
Do not add `segment_cost` to the adaptive ALNS default pool without a stronger
redesign, such as removing a larger segment-aware neighborhood and repairing
with fixed-route DP.

This is not a Euclidean reproduction claim and not a claim of global
algorithmic dominance.

## Validation

Commands run after report drafting:

```bash
python -m py_compile src/graph_optimization/ils.py
python -m unittest tests.test_ils
python -m unittest tests.test_hard_budget_sweep tests.test_next_session_roadmap
python -m unittest discover -s tests
cargo test --release
```

Results:

- Python compile check: passed.
- Focused ILS tests: 32 passed.
- Focused sweep/roadmap validation with ILS tests: 56 passed.
- Full Python suite: 126 passed.
- Rust release suite: 6 passed.

## Next Work

The next algorithmic cycle should avoid adding `segment_cost` to adaptive ALNS
as-is. Better candidates:

1. A segment-aware destroy operator that removes an entire expensive segment and
   rebuilds with fixed-route DP.
2. A local-search move that shifts a segment drop-off to a neighboring
   returnable city and evaluates the affected fixed route.
3. A multi-seed return-set variation replication if the project wants to
   continue the variation branch before more metaheuristic work.
