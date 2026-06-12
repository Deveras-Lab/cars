# ILS Segment-Rebuild DP Diagnostic Report

Date: 2026-06-12

## Scope

This report documents a larger structural ILS perturbation for the Python CaRS
research scaffold. The operator removes the route region traversed by an
expensive rental segment, rebuilds the route by regret insertion, and then
reoptimizes car/segment assignments for the fixed route with the existing exact
DP.

Evidence class:

- three-instance smoke: `diagnostic_evidence`;
- 17-instance diagnostic: `new_heuristic_result`.

Validation track: exact-known non-Euclidean instances up to 14 cities. Euclidean
`EUC_2D`/`VECTOR` instances remain excluded because their original conversion
semantics are unresolved.

## Operator

The new perturbation profile is:

```text
alns_segment_rebuild_dp
```

For each rental segment in the current solution, the operator computes segment
travel cost plus return fee. It selects one of the top three most expensive
segments, removes the cities reached while traversing that segment while
preserving at least one city in the route, reinserts the removed cities with the
existing regret insertion repair, and calls fixed-route DP to choose cars and
segment boundaries for the rebuilt tour.

Operator counts use:

```text
segment_rebuild+fixed_route_dp
```

The implementation keeps the public `perturb_solution(...) -> Solution` API
unchanged. `run_ils` now uses an internal perturbation result carrying
`evaluations`, optional `cost`, and `budget_exhausted`, so objective calls made
inside fixed-route DP are charged to the same hard `solution_cost_calls` budget
as local search and construction.

## Smoke Command

```bash
python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car \
  --runs 3 \
  --budget 600 \
  --budget 1200 \
  --protocol-label ils_segment_rebuild_dp_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_segment_rebuild_dp_smoke \
  --budget-note hard_solution_cost_call_ils_segment_rebuild_dp_smoke \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config alns_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret \
  --ils-config alns_segment_rebuild_dp:100:1:1:greedy:2:default:improvement:alns_segment_rebuild_dp \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_segment_rebuild_dp_smoke_runs.csv \
  --instance-output experiments/runs/ils_segment_rebuild_dp_smoke_by_instance.csv \
  --summary-output experiments/runs/ils_segment_rebuild_dp_smoke_summary.csv
```

The smoke produced 90 raw rows, 30 by-instance rows, and 10 summary rows.

Smoke pairwise command:

```bash
python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_segment_rebuild_dp_smoke_runs.csv \
  --pair rebuild_vs_block:ils:alns_segment_rebuild_dp:ils:ils_p2_block_default \
  --pair rebuild_vs_route_regret:ils:alns_segment_rebuild_dp:ils:alns_route_block_regret \
  --pair rebuild_vs_grasp:ils:alns_segment_rebuild_dp:grasp_vnd:grasp_rcl2_lsp1 \
  --protocol-label ils_segment_rebuild_dp_smoke_pairwise \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_segment_rebuild_dp_smoke_pairwise \
  --output experiments/runs/ils_segment_rebuild_dp_smoke_pairwise_runs.csv \
  --instance-output experiments/runs/ils_segment_rebuild_dp_smoke_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_segment_rebuild_dp_smoke_pairwise_summary.csv
```

## 17-Instance Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --max-cities 14 \
  --protocol-label ils_segment_rebuild_dp_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_segment_rebuild_dp_v1 \
  --budget-note hard_solution_cost_call_ils_segment_rebuild_dp_v1 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config alns_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret \
  --ils-config alns_segment_rebuild_dp:100:1:1:greedy:2:default:improvement:alns_segment_rebuild_dp \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_segment_rebuild_dp_v1_runs.csv \
  --instance-output experiments/runs/ils_segment_rebuild_dp_v1_by_instance.csv \
  --summary-output experiments/runs/ils_segment_rebuild_dp_v1_summary.csv
```

Pairwise command:

```bash
python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_segment_rebuild_dp_v1_runs.csv \
  --pair rebuild_vs_block:ils:alns_segment_rebuild_dp:ils:ils_p2_block_default \
  --pair rebuild_vs_route_regret:ils:alns_segment_rebuild_dp:ils:alns_route_block_regret \
  --pair rebuild_vs_grasp:ils:alns_segment_rebuild_dp:grasp_vnd:grasp_rcl2_lsp1 \
  --protocol-label ils_segment_rebuild_dp_v1_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_segment_rebuild_dp_v1 \
  --output experiments/runs/ils_segment_rebuild_dp_v1_pairwise_runs.csv \
  --instance-output experiments/runs/ils_segment_rebuild_dp_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_segment_rebuild_dp_v1_pairwise_summary.csv
```

The 17-instance diagnostic produced 850 raw rows, 170 by-instance rows, 10
summary rows, and 510 paired run rows.

## Outputs

- `experiments/runs/ils_segment_rebuild_dp_smoke_runs.csv`
- `experiments/runs/ils_segment_rebuild_dp_smoke_by_instance.csv`
- `experiments/runs/ils_segment_rebuild_dp_smoke_summary.csv`
- `experiments/runs/ils_segment_rebuild_dp_smoke_pairwise_runs.csv`
- `experiments/runs/ils_segment_rebuild_dp_smoke_pairwise_by_instance.csv`
- `experiments/runs/ils_segment_rebuild_dp_smoke_pairwise_summary.csv`
- `experiments/runs/ils_segment_rebuild_dp_v1_runs.csv`
- `experiments/runs/ils_segment_rebuild_dp_v1_by_instance.csv`
- `experiments/runs/ils_segment_rebuild_dp_v1_summary.csv`
- `experiments/runs/ils_segment_rebuild_dp_v1_pairwise_runs.csv`
- `experiments/runs/ils_segment_rebuild_dp_v1_pairwise_by_instance.csv`
- `experiments/runs/ils_segment_rebuild_dp_v1_pairwise_summary.csv`

## 17-Instance Summary

| Budget | Config | Exact-best instances | Exact-match runs | Mean gap | Median gap | Over-budget runs |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 5/17 | 9/85 | 15.650915% | 11.789474% | 0 |
| 600 | `alns_route_block_regret` | 9/17 | 20/85 | 6.132623% | 2.666667% | 0 |
| 600 | `alns_segment_rebuild_dp` | 3/17 | 3/85 | 6.968850% | 3.442879% | 0 |
| 600 | `ils_p2_block_default` | 6/17 | 10/85 | 5.389944% | 2.377972% | 0 |
| 600 | `memetic_p50_lp1` | 0/17 | 0/85 | 21.742699% | 18.022528% | 0 |
| 1200 | `grasp_rcl2_lsp1` | 8/17 | 15/85 | 8.941743% | 2.666667% | 0 |
| 1200 | `alns_route_block_regret` | 12/17 | 31/85 | 4.338061% | 0.896287% | 0 |
| 1200 | `alns_segment_rebuild_dp` | 3/17 | 4/85 | 5.304437% | 2.190923% | 0 |
| 1200 | `ils_p2_block_default` | 10/17 | 23/85 | 3.858416% | 0.968523% | 0 |
| 1200 | `memetic_p50_lp1` | 0/17 | 0/85 | 15.927355% | 8.837772% | 0 |

## Pairwise Evidence

For the rows below, `first better` means `alns_segment_rebuild_dp` has lower
cost than the comparator on the paired run.

| Budget | Comparator | First better | Comparator better | Ties | Mean gap delta | Exact matches |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `ils_p2_block_default` | 32/85 | 46/85 | 7 | +1.578906 pp | 3 vs 10 |
| 600 | `alns_route_block_regret` | 25/85 | 53/85 | 7 | +0.836227 pp | 3 vs 20 |
| 600 | `grasp_rcl2_lsp1` | 50/85 | 32/85 | 3 | -8.682065 pp | 3 vs 9 |
| 1200 | `ils_p2_block_default` | 25/85 | 52/85 | 8 | +1.446021 pp | 4 vs 23 |
| 1200 | `alns_route_block_regret` | 22/85 | 53/85 | 10 | +0.966375 pp | 4 vs 31 |
| 1200 | `grasp_rcl2_lsp1` | 43/85 | 35/85 | 7 | -3.637306 pp | 4 vs 15 |

Interpretation:

- The operator is feasible and budget-accounted.
- It improves mean gap against the historical GRASP+VND control in this
  diagnostic, but it has fewer exact matches than GRASP at both budgets.
- It is worse than `ils_p2_block_default` and `alns_route_block_regret` in mean
  gap, paired direction, and exact-match frequency.
- Do not promote `alns_segment_rebuild_dp` to a control baseline.

## Validation

Commands run after implementation:

```bash
python -m py_compile src/graph_optimization/ils.py scripts/run_hard_budget_sweep.py
python -m unittest tests.test_ils
python -m unittest tests.test_ils tests.test_hard_budget_sweep
python -m unittest tests.test_ils tests.test_hard_budget_sweep tests.test_next_session_roadmap
python -m unittest discover -s tests
cargo test --release
```

Observed results:

- `tests.test_ils`: 34 tests OK.
- `tests.test_ils tests.test_hard_budget_sweep`: 57 tests OK.
- `tests.test_ils tests.test_hard_budget_sweep tests.test_next_session_roadmap`: 59 tests OK.
- Full Python suite: 129 tests OK.
- Rust release suite: 6 tests OK.

## Decision

Keep `ils_p2_block_default` as the current hard-budget control. Keep
`alns_route_block_regret` as a useful ALNS diagnostic comparator. Treat
`alns_segment_rebuild_dp` as a validated but currently non-competitive
structural operator. Further work should not tune this exact operator before a
different structural mechanism is specified.
