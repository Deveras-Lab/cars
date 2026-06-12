# ILS ALNS-Light Perturbation Report

Date: 2026-06-12

## Scope

This report documents the first ALNS-style perturbation family added to the
Python ILS scaffold after the confirmed `block_reinsert` baseline.

Evidence class:

- three-instance smoke: `diagnostic_evidence`;
- 17-instance diagnostic: `new_heuristic_result`.

Validation track: exact-known non-Euclidean instances only. Euclidean
`EUC_2D`/`VECTOR` rows remain excluded because their original conversion
semantics are unresolved.

## Operator Family

The new perturbation profile is `alns_light`.

Each perturbation step samples:

- a removal policy:
  - `route_block`: remove a short contiguous route block;
  - `expensive_edge`: remove a short block starting after one of the most
    expensive current routed edges;
- a repair policy:
  - `block_best`: reinsert the removed block as a unit using car-aware
    boundary-edge scoring;
  - `regret`: reinsert removed cities one at a time using regret-2 insertion.

After repair, edge cars are rebuilt by cheapest travel cost and the existing
feasibility repair/local-search pipeline is used. The edge probes used for
destroy/repair scoring are not counted as full objective evaluations; the hard
budget remains `solution_cost_calls`.

The hard-budget sweep suffix is:

```text
ils_p2_alns_light:100:2:1:greedy:2:default:improvement:alns_light
```

## Smoke Command

```bash
python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --protocol-label ils_alns_light_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_alns_light_smoke \
  --budget-note hard_solution_cost_call_ils_alns_light_smoke \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_improve_default:100:2:1:greedy:2:default:improvement \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config ils_p2_alns_light:100:2:1:greedy:2:default:improvement:alns_light \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_alns_light_smoke_runs.csv \
  --instance-output experiments/runs/ils_alns_light_smoke_by_instance.csv \
  --summary-output experiments/runs/ils_alns_light_smoke_summary.csv
```

Smoke companion analyses:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/ils_alns_light_smoke_runs.csv \
  --protocol-label ils_alns_light_smoke_pairwise \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_alns_light_smoke_pairwise \
  --output experiments/runs/ils_alns_light_smoke_pairwise_runs.csv \
  --instance-output experiments/runs/ils_alns_light_smoke_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_alns_light_smoke_pairwise_summary.csv

python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_alns_light_smoke_runs.csv \
  --pair alns_vs_block:ils:ils_p2_alns_light:ils:ils_p2_block_default \
  --pair alns_vs_default:ils:ils_p2_alns_light:ils:ils_p2_improve_default \
  --pair block_vs_default:ils:ils_p2_block_default:ils:ils_p2_improve_default \
  --protocol-label ils_alns_light_smoke_internal_pairwise \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_alns_light_smoke_internal_pairwise \
  --output experiments/runs/ils_alns_light_smoke_internal_pairwise_runs.csv \
  --instance-output experiments/runs/ils_alns_light_smoke_internal_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_alns_light_smoke_internal_pairwise_summary.csv
```

## 17-Instance Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --max-cities 14 \
  --protocol-label ils_alns_light_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_alns_light_v1 \
  --budget-note hard_solution_cost_call_ils_alns_light_v1 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_improve_default:100:2:1:greedy:2:default:improvement \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config ils_p2_alns_light:100:2:1:greedy:2:default:improvement:alns_light \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_alns_light_v1_runs.csv \
  --instance-output experiments/runs/ils_alns_light_v1_by_instance.csv \
  --summary-output experiments/runs/ils_alns_light_v1_summary.csv
```

17-instance companion analyses:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/ils_alns_light_v1_runs.csv \
  --protocol-label ils_alns_light_v1_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_alns_light_v1_pairwise \
  --output experiments/runs/ils_alns_light_v1_pairwise_runs.csv \
  --instance-output experiments/runs/ils_alns_light_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_alns_light_v1_pairwise_summary.csv

python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_alns_light_v1_runs.csv \
  --pair alns_vs_block:ils:ils_p2_alns_light:ils:ils_p2_block_default \
  --pair alns_vs_default:ils:ils_p2_alns_light:ils:ils_p2_improve_default \
  --pair block_vs_default:ils:ils_p2_block_default:ils:ils_p2_improve_default \
  --protocol-label ils_alns_light_v1_internal_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_alns_light_v1_internal_pairwise \
  --output experiments/runs/ils_alns_light_v1_internal_pairwise_runs.csv \
  --instance-output experiments/runs/ils_alns_light_v1_internal_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_alns_light_v1_internal_pairwise_summary.csv
```

## 17-Instance Summary

The 17-instance run used 850 rows: 17 instances, 2 budgets, 5 configurations,
and 5 fixed-seed runs per instance/configuration/budget.

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Mean evaluations | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 5/17 | 9/85 | 15.650915% | 11.789474% | 600.000000 | 0 |
| 600 | `ils_p2_alns_light` | 6/17 | 16/85 | 5.989204% | 2.666667% | 600.000000 | 0 |
| 600 | `ils_p2_block_default` | 6/17 | 10/85 | 5.389944% | 2.377972% | 600.000000 | 0 |
| 600 | `ils_p2_improve_default` | 0/17 | 0/85 | 20.216141% | 14.144272% | 597.129412 | 0 |
| 600 | `memetic_p50_lp1` | 0/17 | 0/85 | 21.742699% | 18.022528% | 600.000000 | 0 |
| 1200 | `grasp_rcl2_lsp1` | 8/17 | 15/85 | 8.941743% | 2.666667% | 1200.000000 | 0 |
| 1200 | `ils_p2_alns_light` | 7/17 | 19/85 | 3.401119% | 1.272984% | 1177.011765 | 0 |
| 1200 | `ils_p2_block_default` | 10/17 | 23/85 | 3.858416% | 0.968523% | 1140.188235 | 0 |
| 1200 | `ils_p2_improve_default` | 3/17 | 4/85 | 15.525058% | 13.075061% | 942.529412 | 0 |
| 1200 | `memetic_p50_lp1` | 0/17 | 0/85 | 15.927355% | 8.837772% | 1200.000000 | 0 |

All 850 rows respected the hard budget.

## Internal Pairwise Result

Source:
`experiments/runs/ils_alns_light_v1_internal_pairwise_summary.csv`.

| Budget | Comparison | First better | Second better | Ties | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: |
| 600 | `alns_light` vs `block_reinsert` | 36/85 | 37/85 | 12 | 0.599260 pp |
| 1200 | `alns_light` vs `block_reinsert` | 29/85 | 35/85 | 21 | -0.457297 pp |
| 600 | `alns_light` vs `default` | 74/85 | 9/85 | 2 | -14.226937 pp |
| 1200 | `alns_light` vs `default` | 76/85 | 5/85 | 4 | -12.123939 pp |

Positive mean gap deltas mean the first configuration has a higher mean gap
than the second. Negative values favor the first configuration in mean gap.

## Interpretation

`alns_light` is a useful ablation, but it is not selected as the new control.
It is much stronger than the previous default ILS perturbation and remains
competitive with `block_reinsert`, but the comparison against the confirmed
control is mixed:

- budget 600 favors `block_reinsert` in mean gap and median gap;
- budget 1200 favors `alns_light` in mean gap but not in median gap, exact-best
  instances, run exact matches, or paired win count;
- the simple random mix of removal/repair policies does not clearly dominate
  the single best `block_reinsert` operator.

Decision: keep `ils_p2_block_default` as the current best hard-budget heuristic
control on the exact-known non-Euclidean track. Treat `alns_light` as a
diagnostic operator family and use it to guide the next ALNS cycle.

## Next Work

The next ALNS step should not simply add more random operators. It should expose
operator-level evidence:

1. split `alns_light` into explicit profiles for each removal/repair pair;
2. report or log operator usage and contribution to best updates;
3. test adaptive operator weights after the fixed-pair ablation;
4. keep `ils_p2_block_default` as the control and `grasp_rcl2_lsp1` as the
   historical GRASP+VND comparator.
