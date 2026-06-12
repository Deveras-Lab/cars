# ILS Route-DP Smoke Report

Date: 2026-06-12

## Scope

This report documents a narrow smoke test for adding fixed-route car/segment
reoptimization as an ILS local-search intensification profile.

Evidence label: `diagnostic_evidence`.

Analysis scope: `ils_route_dp_smoke`.

Validation track: three exact-known non-Euclidean instances:
`Mauritania10n`, `Bolivia10n`, and `Angola12n`.

The Euclidean benchmark rows remain excluded because the original
`EUC_2D`/`VECTOR` semantics are unresolved.

## Hypothesis

The greedy-start ILS smoke showed that stronger initialization improves ILS, but
the method still trails GRASP+VND. This test checks whether reoptimizing
cars/segments for the current route before the usual ILS neighborhoods improves
post-perturbation intensification under the same hard objective-evaluation
budget.

## Implementation

Added a named ILS neighborhood profile:

- `default`: `segment_reassign`, `swap`, `two_opt`, `relocate`;
- `route_dp`: `fixed_route_reopt`, `segment_reassign`, `swap`, `two_opt`,
  `relocate`.

The fixed-route reoptimization is placed first in `route_dp` because the local
search is first-improvement and the tested protocol uses one local-search pass.
Placing it last would often leave it unvisited after an earlier route move.

The sweep script accepts:

```text
--ils-config label:iterations:perturbation_strength:local_search_passes[:initialization][:rcl_size][:neighborhood_profile]
```

## Command

```bash
python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car \
  --runs 5 \
  --budget 300 \
  --budget 600 \
  --protocol-label ils_route_dp_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_route_dp_smoke \
  --budget-note hard_solution_cost_call_ils_route_dp_smoke \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_greedy_default:100:2:1:greedy:2 \
  --ils-config ils_greedy_route_dp:100:2:1:greedy:2:route_dp \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_route_dp_smoke_runs.csv \
  --instance-output experiments/runs/ils_route_dp_smoke_by_instance.csv \
  --summary-output experiments/runs/ils_route_dp_smoke_summary.csv
```

## Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Mean evaluations | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 300 | `grasp_rcl2_lsp1` | 1/3 | 1/15 | 7.655024% | 2.384501% | 300.000000 | 0 |
| 300 | `ils_greedy_default` | 0/3 | 0/15 | 20.519489% | 23.856209% | 300.000000 | 0 |
| 300 | `ils_greedy_route_dp` | 0/3 | 0/15 | 23.725554% | 25.816993% | 300.000000 | 0 |
| 300 | `memetic_p50_lp1` | 0/3 | 0/15 | 8.015606% | 3.129657% | 300.000000 | 0 |
| 600 | `grasp_rcl2_lsp1` | 3/3 | 9/15 | 1.536543% | 0.000000% | 600.000000 | 0 |
| 600 | `ils_greedy_default` | 1/3 | 1/15 | 9.085626% | 2.980626% | 600.000000 | 0 |
| 600 | `ils_greedy_route_dp` | 1/3 | 1/15 | 6.888522% | 3.427720% | 600.000000 | 0 |
| 600 | `memetic_p50_lp1` | 0/3 | 0/15 | 9.344667% | 6.060606% | 600.000000 | 0 |

Run-level pair counts:

| Budget | Comparison | First better | Second better | Ties |
| ---: | --- | ---: | ---: | ---: |
| 300 | route-DP ILS vs default greedy ILS | 5/15 | 7/15 | 3 |
| 600 | route-DP ILS vs default greedy ILS | 6/15 | 7/15 | 2 |
| 300 | GRASP control vs route-DP ILS | 13/15 | 2/15 | 0 |
| 600 | GRASP control vs route-DP ILS | 13/15 | 1/15 | 1 |

## Interpretation

The `route_dp` profile is mixed in this smoke test. It is worse than default
greedy ILS at budget 300, but improves the mean gap at budget 600. The paired
counts do not show a stable run-level advantage, so this should not be treated
as a replacement configuration.

The result still supports keeping route-DP intensification as an experimental
component: at budget 600 it beats the local memetic configuration in mean gap on
this tiny subset. However, deterministic `grasp_rcl2_lsp1` remains clearly
stronger and remains the control.

Recommended next step: run a slightly larger ILS-only ablation over the 17
exact-known non-Euclidean instances with `greedy default`, `greedy route_dp`,
and a stronger perturbation setting, before committing a full equal-budget
protocol.

## Limits

- This is a smoke experiment on three non-Euclidean instances, not a full
  equal-budget protocol.
- Only one local-search pass and perturbation strength 2 were tested.
- The work budget counts complete `solution_cost` calls only.
- The Euclidean benchmark rows remain excluded.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_ils tests.test_hard_budget_sweep
python scripts/run_hard_budget_sweep.py --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car --runs 5 --budget 300 --budget 600 --protocol-label ils_route_dp_smoke --evidence-label diagnostic_evidence --analysis-scope ils_route_dp_smoke --budget-note hard_solution_cost_call_ils_route_dp_smoke --grasp-config grasp_rcl2_lsp1:100:2:1 --ils-config ils_greedy_default:100:2:1:greedy:2 --ils-config ils_greedy_route_dp:100:2:1:greedy:2:route_dp --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/ils_route_dp_smoke_runs.csv --instance-output experiments/runs/ils_route_dp_smoke_by_instance.csv --summary-output experiments/runs/ils_route_dp_smoke_summary.csv
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- focused Python tests: 18 passed;
- smoke rows: 120 raw, 24 by-instance, 8 summary;
- over-budget runs: 0;
- full Python tests: 83 passed;
- Rust tests: 6 passed.
