# ILS Block-Reinsert Perturbation Report

Date: 2026-06-12

## Scope

This report documents the first structured destroy/repair perturbation for the
Python ILS scaffold. It is a new heuristic contribution on the exact-known
non-Euclidean validation track. It is not reproduction evidence for the
Euclidean `EUC_2D`/`VECTOR` rows.

Evidence labels:

- smoke: `diagnostic_evidence`;
- full non-Euclidean run: `new_heuristic_result`.

## Operator

The new ILS perturbation profile is `block_reinsert`.

For each perturbation step, it:

1. selects a short contiguous non-wrapping route block of size 1 to 3;
2. removes the block from the cyclic tour;
3. scores reinsertion positions using the cheapest available travel cost for
   the two boundary edges created by the insertion;
4. samples among the top two insertion positions;
5. rebuilds edge-car choices with cheapest per-edge cars;
6. applies the existing repair and local-search path before evaluation.

The hard budget remains `solution_cost_calls`. The edge probes used to rank
candidate insertion positions are not counted as full objective evaluations.

The hard-budget sweep parser accepts the optional perturbation profile as:

```text
label:iterations:perturbation_strength:local_search_passes[:initialization][:rcl_size][:neighborhood_profile][:acceptance][:acceptance_threshold_percent|perturbation_profile][:perturbation_profile]
```

Examples:

```text
ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert
ils_threshold_block:100:2:1:greedy:2:default:threshold:2.5:block_reinsert
```

## Smoke Command

```bash
python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car \
  --runs 5 \
  --budget 300 \
  --budget 600 \
  --protocol-label ils_block_reinsert_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_block_reinsert_smoke \
  --budget-note hard_solution_cost_call_ils_block_reinsert_smoke \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_improve_default:100:2:1:greedy:2:default:improvement \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config ils_p2_block_route_dp:100:2:1:greedy:2:route_dp:improvement:block_reinsert \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_block_reinsert_smoke_runs.csv \
  --instance-output experiments/runs/ils_block_reinsert_smoke_by_instance.csv \
  --summary-output experiments/runs/ils_block_reinsert_smoke_summary.csv
```

Smoke companion analyses:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/ils_block_reinsert_smoke_runs.csv \
  --protocol-label ils_block_reinsert_smoke_pairwise \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_block_reinsert_smoke_pairwise \
  --output experiments/runs/ils_block_reinsert_smoke_pairwise_runs.csv \
  --instance-output experiments/runs/ils_block_reinsert_smoke_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_block_reinsert_smoke_pairwise_summary.csv

python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_block_reinsert_smoke_runs.csv \
  --pair block_default_vs_default:ils:ils_p2_block_default:ils:ils_p2_improve_default \
  --pair block_route_vs_default:ils:ils_p2_block_route_dp:ils:ils_p2_improve_default \
  --pair block_route_vs_block_default:ils:ils_p2_block_route_dp:ils:ils_p2_block_default \
  --protocol-label ils_block_reinsert_smoke_internal_pairwise \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_block_reinsert_smoke_internal_pairwise \
  --output experiments/runs/ils_block_reinsert_smoke_internal_pairwise_runs.csv \
  --instance-output experiments/runs/ils_block_reinsert_smoke_internal_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_block_reinsert_smoke_internal_pairwise_summary.csv
```

## Smoke Result

| Budget | Config | Mean run gap | Median run gap | Exact-best instances | Run exact matches | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 300 | `grasp_rcl2_lsp1` | 7.655024% | 2.384501% | 1/3 | 1/15 | 0 |
| 300 | `ils_p2_block_default` | 1.340425% | 0.596125% | 2/3 | 3/15 | 0 |
| 300 | `ils_p2_block_route_dp` | 8.538040% | 2.235469% | 0/3 | 0/15 | 0 |
| 300 | `ils_p2_improve_default` | 20.519489% | 23.856209% | 0/3 | 0/15 | 0 |
| 300 | `memetic_p50_lp1` | 8.015606% | 3.129657% | 0/3 | 0/15 | 0 |
| 600 | `grasp_rcl2_lsp1` | 1.536543% | 0.000000% | 3/3 | 9/15 | 0 |
| 600 | `ils_p2_block_default` | 1.268218% | 0.163399% | 2/3 | 6/15 | 0 |
| 600 | `ils_p2_block_route_dp` | 3.469943% | 2.614379% | 0/3 | 0/15 | 0 |
| 600 | `ils_p2_improve_default` | 9.085626% | 2.980626% | 1/3 | 1/15 | 0 |
| 600 | `memetic_p50_lp1` | 9.344667% | 6.060606% | 0/3 | 0/15 | 0 |

Smoke interpretation: the block perturbation with the default local-search
profile was consistently better than the default random perturbation. Coupling
the block perturbation to the `route_dp` profile was worse than default local
search in this smoke and was not promoted to the full run.

## Full Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 5 \
  --budget 300 \
  --budget 600 \
  --budget 1200 \
  --max-cities 14 \
  --protocol-label ils_block_reinsert_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_block_reinsert_v1 \
  --budget-note hard_solution_cost_call_ils_block_reinsert_v1 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_improve_default:100:2:1:greedy:2:default:improvement \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_block_reinsert_v1_runs.csv \
  --instance-output experiments/runs/ils_block_reinsert_v1_by_instance.csv \
  --summary-output experiments/runs/ils_block_reinsert_v1_summary.csv
```

Full companion analyses:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/ils_block_reinsert_v1_runs.csv \
  --protocol-label ils_block_reinsert_v1_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_block_reinsert_v1_pairwise \
  --output experiments/runs/ils_block_reinsert_v1_pairwise_runs.csv \
  --instance-output experiments/runs/ils_block_reinsert_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_block_reinsert_v1_pairwise_summary.csv

python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_block_reinsert_v1_runs.csv \
  --pair block_default_vs_default:ils:ils_p2_block_default:ils:ils_p2_improve_default \
  --protocol-label ils_block_reinsert_v1_internal_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_block_reinsert_v1_internal_pairwise \
  --output experiments/runs/ils_block_reinsert_v1_internal_pairwise_runs.csv \
  --instance-output experiments/runs/ils_block_reinsert_v1_internal_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_block_reinsert_v1_internal_pairwise_summary.csv
```

## Full Summary

The full run used 17 exact-known non-Euclidean instances up to 14 cities, three
hard budgets, four configurations, and five fixed-seed runs per instance.

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Mean evaluations | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 300 | `grasp_rcl2_lsp1` | 1/17 | 1/85 | 21.024351% | 17.087968% | 300.000000 | 0 |
| 300 | `ils_p2_block_default` | 4/17 | 5/85 | 8.560667% | 4.569892% | 300.000000 | 0 |
| 300 | `ils_p2_improve_default` | 0/17 | 0/85 | 26.527377% | 27.098079% | 300.000000 | 0 |
| 300 | `memetic_p50_lp1` | 0/17 | 0/85 | 22.885556% | 18.309859% | 300.000000 | 0 |
| 600 | `grasp_rcl2_lsp1` | 4/17 | 9/85 | 15.580188% | 10.169492% | 600.000000 | 0 |
| 600 | `ils_p2_block_default` | 6/17 | 10/85 | 5.770630% | 2.628285% | 599.882353 | 0 |
| 600 | `ils_p2_improve_default` | 1/17 | 1/85 | 19.382511% | 16.765755% | 598.929412 | 0 |
| 600 | `memetic_p50_lp1` | 0/17 | 0/85 | 20.806181% | 14.285714% | 600.000000 | 0 |
| 1200 | `grasp_rcl2_lsp1` | 7/17 | 15/85 | 9.987699% | 2.853746% | 1200.000000 | 0 |
| 1200 | `ils_p2_block_default` | 8/17 | 14/85 | 3.560616% | 0.848656% | 1145.905882 | 0 |
| 1200 | `ils_p2_improve_default` | 3/17 | 4/85 | 14.124467% | 8.484006% | 967.717647 | 0 |
| 1200 | `memetic_p50_lp1` | 0/17 | 0/85 | 15.790106% | 8.986928% | 1200.000000 | 0 |

All 1,020 full-run rows respected the hard budget.

## Pairwise Control Comparison

Control baseline: `grasp_rcl2_lsp1`.

| Budget | Candidate | Control better | Candidate better | Ties | Control non-tie win rate | Sign-test p | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 300 | `ils_p2_block_default` | 18/85 | 65/85 | 2 | 0.216867 | 2.105454e-07 | 12.463684 pp |
| 300 | `ils_p2_improve_default` | 69/85 | 15/85 | 1 | 0.821429 | 1.938192e-09 | -5.503026 pp |
| 300 | `memetic_p50_lp1` | 48/85 | 37/85 | 0 | 0.564706 | 2.779993e-01 | -1.861205 pp |
| 600 | `ils_p2_block_default` | 20/85 | 58/85 | 7 | 0.256410 | 1.951909e-05 | 9.809558 pp |
| 600 | `ils_p2_improve_default` | 66/85 | 16/85 | 3 | 0.804878 | 2.251980e-08 | -3.802323 pp |
| 600 | `memetic_p50_lp1` | 62/85 | 23/85 | 0 | 0.729412 | 2.771361e-05 | -5.225993 pp |
| 1200 | `ils_p2_block_default` | 20/85 | 54/85 | 11 | 0.270270 | 9.612987e-05 | 6.427083 pp |
| 1200 | `ils_p2_improve_default` | 65/85 | 14/85 | 6 | 0.822785 | 5.194941e-09 | -4.136768 pp |
| 1200 | `memetic_p50_lp1` | 63/85 | 20/85 | 2 | 0.759036 | 2.430698e-06 | -5.802408 pp |

Mean gap delta is `control GRASP gap - candidate gap`; positive values favor
the candidate.

## ILS Internal Pair Counts

Source:
`experiments/runs/ils_block_reinsert_v1_internal_pairwise_summary.csv`.

| Budget | Comparison | First better | Second better | Ties | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: |
| 300 | `block_reinsert` vs `default` | 73/85 | 8/85 | 4 | -17.966711 pp |
| 600 | `block_reinsert` vs `default` | 74/85 | 9/85 | 2 | -13.611881 pp |
| 1200 | `block_reinsert` vs `default` | 75/85 | 8/85 | 2 | -10.563851 pp |

Negative mean gap deltas favor the first configuration in this internal table.

## Interpretation

`block_reinsert` is the strongest ILS perturbation tested so far. It improves
mean and median gap over the default random perturbation at every tested budget
and also beats the current GRASP control in paired run counts and mean gap for
this five-run diagnostic protocol.

It is not yet a replacement for the project control because the minimal
baseline-change evidence still asks for at least 10 runs per instance, and the
current GRASP control keeps competitive exact-match frequency at 1200
evaluations. The correct next step is a 10-run confirmation and then a more
general ALNS-style destroy/repair design with multiple removal and repair
operators.

Limitations:

- only non-Euclidean explicit-matrix instances are included;
- Euclidean reproduction remains unresolved;
- insertion scoring uses cheap edge probes, not full objective evaluations;
- the operator currently uses only one block-removal family and one repair
  strategy;
- the smoke showed that naive `route_dp` coupling can hurt this perturbation.

## Decision

Promote `ils_p2_block_default` to a serious follow-up candidate. Do not yet
replace `grasp_rcl2_lsp1` as the equal-budget control.

The required 10-run confirmation was later completed in
`docs/reproducibility/ils-block-reinsert-confirmation-report.md`; that report
supersedes this preliminary decision for baseline selection.

Next recommended experiment:

1. rerun `ils_p2_block_default` with 10 runs per instance at budgets 600 and
   1200 against `grasp_rcl2_lsp1`, `ils_p2_improve_default`, and
   `memetic_p50_lp1`;
2. if confirmed, generalize the perturbation into an ALNS-style operator set
   with at least two removal operators and two repair policies;
3. keep the Euclidean track out of the algorithmic claim until the original
   conversion semantics are resolved.
