# ILS Structural Ablation Report

Date: 2026-06-12

## Scope

This report documents a larger ILS ablation after the greedy-start and
route-DP smoke tests.

Evidence label: `new_heuristic_result`.

Analysis scope: `ils_structural_ablation`.

Validation track: 17 exact-known non-Euclidean instances up to 14 cities.

The Euclidean benchmark rows remain excluded because the original
`EUC_2D`/`VECTOR` semantics are unresolved.

## Hypothesis

Greedy-start ILS is much stronger than random-start ILS, but the best
post-perturbation intensification and perturbation strength are still unclear.
This ablation tests:

- perturbation strength 2 versus 4;
- default local-search profile versus route-DP profile;
- the same GRASP+VND and memetic controls used in prior hard-budget protocols.

## Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label ils_structural_ablation_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_structural_ablation \
  --budget-note hard_solution_cost_call_ils_structural_ablation \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_greedy_p2_default:100:2:1:greedy:2 \
  --ils-config ils_greedy_p2_route_dp:100:2:1:greedy:2:route_dp \
  --ils-config ils_greedy_p4_default:100:4:1:greedy:2 \
  --ils-config ils_greedy_p4_route_dp:100:4:1:greedy:2:route_dp \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_structural_ablation_v1_runs.csv \
  --instance-output experiments/runs/ils_structural_ablation_v1_by_instance.csv \
  --summary-output experiments/runs/ils_structural_ablation_v1_summary.csv
```

Pairwise analysis against `grasp_rcl2_lsp1`:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/ils_structural_ablation_v1_runs.csv \
  --protocol-label ils_structural_ablation_v1_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_structural_ablation_pairwise \
  --output experiments/runs/ils_structural_ablation_v1_pairwise_runs.csv \
  --instance-output experiments/runs/ils_structural_ablation_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_structural_ablation_v1_pairwise_summary.csv
```

Internal ILS pairwise analysis:

```bash
python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_structural_ablation_v1_runs.csv \
  --pair p2_route_vs_default:ils:ils_greedy_p2_route_dp:ils:ils_greedy_p2_default \
  --pair p4_route_vs_default:ils:ils_greedy_p4_route_dp:ils:ils_greedy_p4_default \
  --pair p4_default_vs_p2_default:ils:ils_greedy_p4_default:ils:ils_greedy_p2_default \
  --pair p4_route_vs_p2_route:ils:ils_greedy_p4_route_dp:ils:ils_greedy_p2_route_dp \
  --protocol-label ils_structural_ablation_v1_internal_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_structural_ablation_internal_pairwise \
  --output experiments/runs/ils_structural_ablation_v1_internal_pairwise_runs.csv \
  --instance-output experiments/runs/ils_structural_ablation_v1_internal_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_structural_ablation_v1_internal_pairwise_summary.csv
```

## Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Instance-best count | Mean evaluations | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 7/17 | 20/170 | 14.662649% | 8.092567% | 14 | 600.000000 | 0 |
| 600 | `ils_greedy_p2_default` | 1/17 | 1/170 | 19.062087% | 13.506933% | 3 | 598.341176 | 0 |
| 600 | `ils_greedy_p2_route_dp` | 1/17 | 1/170 | 22.035656% | 17.816863% | 1 | 600.000000 | 0 |
| 600 | `ils_greedy_p4_default` | 1/17 | 1/170 | 25.302310% | 21.302614% | 2 | 539.494118 | 0 |
| 600 | `ils_greedy_p4_route_dp` | 0/17 | 0/170 | 23.024981% | 18.353928% | 1 | 600.000000 | 0 |
| 600 | `memetic_p50_lp1` | 1/17 | 1/170 | 20.108650% | 14.278814% | 1 | 600.000000 | 0 |
| 1200 | `grasp_rcl2_lsp1` | 11/17 | 33/170 | 8.729245% | 1.911556% | 15 | 1200.000000 | 0 |
| 1200 | `ils_greedy_p2_default` | 4/17 | 8/170 | 14.494762% | 10.523070% | 7 | 964.947059 | 0 |
| 1200 | `ils_greedy_p2_route_dp` | 2/17 | 3/170 | 14.573784% | 9.447281% | 5 | 1200.000000 | 0 |
| 1200 | `ils_greedy_p4_default` | 0/17 | 0/170 | 24.954904% | 19.861553% | 1 | 557.141176 | 0 |
| 1200 | `ils_greedy_p4_route_dp` | 0/17 | 0/170 | 16.328250% | 10.714285% | 0 | 1200.000000 | 0 |
| 1200 | `memetic_p50_lp1` | 1/17 | 1/170 | 16.397883% | 8.836299% | 1 | 1200.000000 | 0 |

The instance-best count comes from
`experiments/runs/ils_structural_ablation_v1_by_instance.csv`; ties are counted
for each configuration.

## Pairwise Control Comparison

Control baseline: `grasp_rcl2_lsp1`.

| Budget | Candidate | Control better | Candidate better | Ties | Control non-tie win rate | Sign-test p | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `ils_greedy_p2_default` | 120/170 | 44/170 | 6 | 0.731707 | 2.461226e-09 | -4.399438 pp |
| 600 | `ils_greedy_p2_route_dp` | 130/170 | 38/170 | 2 | 0.773810 | 5.593405e-13 | -7.373007 pp |
| 600 | `ils_greedy_p4_default` | 144/170 | 23/170 | 3 | 0.862275 | 1.329237e-22 | -10.639661 pp |
| 600 | `ils_greedy_p4_route_dp` | 132/170 | 38/170 | 0 | 0.776471 | 2.309659e-13 | -8.362332 pp |
| 600 | `memetic_p50_lp1` | 121/170 | 49/170 | 0 | 0.711765 | 3.253171e-08 | -5.446000 pp |
| 1200 | `ils_greedy_p2_default` | 129/170 | 25/170 | 16 | 0.837662 | 4.330781e-18 | -5.765517 pp |
| 1200 | `ils_greedy_p2_route_dp` | 138/170 | 28/170 | 4 | 0.831325 | 1.140022e-18 | -5.844539 pp |
| 1200 | `ils_greedy_p4_default` | 161/170 | 7/170 | 2 | 0.958333 | 3.687894e-39 | -16.225659 pp |
| 1200 | `ils_greedy_p4_route_dp` | 149/170 | 20/170 | 1 | 0.881657 | 1.418891e-25 | -7.599005 pp |
| 1200 | `memetic_p50_lp1` | 139/170 | 29/170 | 2 | 0.827381 | 1.997715e-18 | -7.668638 pp |

The mean gap delta is:

```text
control GRASP gap to exact - candidate gap to exact
```

Negative values favor the control.

## ILS Internal Pair Counts

Source:
`experiments/runs/ils_structural_ablation_v1_internal_pairwise_summary.csv`.

| Budget | Comparison | First better | Second better | Ties |
| ---: | --- | ---: | ---: | ---: |
| 600 | `p2_route_dp` vs `p2_default` | 56/170 | 108/170 | 6 |
| 600 | `p4_route_dp` vs `p4_default` | 82/170 | 70/170 | 18 |
| 600 | `p4_default` vs `p2_default` | 46/170 | 119/170 | 5 |
| 600 | `p4_route_dp` vs `p2_route_dp` | 62/170 | 98/170 | 10 |
| 1200 | `p2_route_dp` vs `p2_default` | 68/170 | 92/170 | 10 |
| 1200 | `p4_route_dp` vs `p4_default` | 116/170 | 41/170 | 13 |
| 1200 | `p4_default` vs `p2_default` | 28/170 | 139/170 | 3 |
| 1200 | `p4_route_dp` vs `p2_route_dp` | 65/170 | 103/170 | 2 |

## Interpretation

The best ILS setting in this ablation is `ils_greedy_p2_default`. It improves
substantially over the earlier random-start ILS and is close to, or slightly
better than, the local memetic control in mean gap at both budgets. It is still
not competitive with deterministic `grasp_rcl2_lsp1`.

The `route_dp` profile is not a robust improvement at perturbation strength 2.
At perturbation strength 4, route-DP helps strongly relative to `p4_default`,
especially at budget 1200, but that combination remains worse than the
perturbation-2 default ILS. The most likely explanation is that stronger
perturbations create more route damage than one local-search pass can repair
unless fixed-route car/segment reoptimization is applied immediately.

Decision for the current platform:

- keep `grasp_rcl2_lsp1` as the equal-budget control;
- keep `ils_greedy_p2_default` as the current best ILS diagnostic candidate;
- keep `route_dp` as an experimental intensification component, not a default;
- do not pursue perturbation strength 4 without a different acceptance or
  repair strategy;
- next ILS work should test acceptance/diversification or a route destroy/repair
  operator rather than only increasing perturbation strength.

## Limits

- This ablation uses 17 exact-known non-Euclidean instances, not the unresolved
  Euclidean track.
- Only RCL size 2, one local-search pass, and perturbation strengths 2 and 4
  were tested.
- The work budget counts complete `solution_cost` calls only.
- The p-values are descriptive for this finite local experiment, not proof of
  global algorithmic dominance.

## Validation

Commands run before report finalization:

```bash
python scripts/run_hard_budget_sweep.py --runs 10 --protocol-label ils_structural_ablation_v1 --evidence-label new_heuristic_result --analysis-scope ils_structural_ablation --budget-note hard_solution_cost_call_ils_structural_ablation --budget 600 --budget 1200 --grasp-config grasp_rcl2_lsp1:100:2:1 --ils-config ils_greedy_p2_default:100:2:1:greedy:2 --ils-config ils_greedy_p2_route_dp:100:2:1:greedy:2:route_dp --ils-config ils_greedy_p4_default:100:4:1:greedy:2 --ils-config ils_greedy_p4_route_dp:100:4:1:greedy:2:route_dp --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/ils_structural_ablation_v1_runs.csv --instance-output experiments/runs/ils_structural_ablation_v1_by_instance.csv --summary-output experiments/runs/ils_structural_ablation_v1_summary.csv
python scripts/analyze_equal_budget_replication.py --input experiments/runs/ils_structural_ablation_v1_runs.csv --protocol-label ils_structural_ablation_v1_pairwise --evidence-label new_heuristic_result --analysis-scope ils_structural_ablation_pairwise --output experiments/runs/ils_structural_ablation_v1_pairwise_runs.csv --instance-output experiments/runs/ils_structural_ablation_v1_pairwise_by_instance.csv --summary-output experiments/runs/ils_structural_ablation_v1_pairwise_summary.csv
python scripts/analyze_config_pairwise.py --input experiments/runs/ils_structural_ablation_v1_runs.csv --pair p2_route_vs_default:ils:ils_greedy_p2_route_dp:ils:ils_greedy_p2_default --pair p4_route_vs_default:ils:ils_greedy_p4_route_dp:ils:ils_greedy_p4_default --pair p4_default_vs_p2_default:ils:ils_greedy_p4_default:ils:ils_greedy_p2_default --pair p4_route_vs_p2_route:ils:ils_greedy_p4_route_dp:ils:ils_greedy_p2_route_dp --protocol-label ils_structural_ablation_v1_internal_pairwise --evidence-label new_heuristic_result --analysis-scope ils_structural_ablation_internal_pairwise --output experiments/runs/ils_structural_ablation_v1_internal_pairwise_runs.csv --instance-output experiments/runs/ils_structural_ablation_v1_internal_pairwise_by_instance.csv --summary-output experiments/runs/ils_structural_ablation_v1_internal_pairwise_summary.csv
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- ablation rows: 2040 raw, 204 by-instance, 12 summary;
- paired rows: 1700 paired run rows, 170 paired by-instance rows, 10 paired summary rows;
- internal paired rows: 1360 paired run rows, 136 paired by-instance rows, 8 paired summary rows;
- over-budget runs: 0;
- full Python tests: 84 passed;
- Rust tests: 6 passed.
