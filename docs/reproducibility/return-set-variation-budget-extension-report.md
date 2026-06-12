# Return-Set Variation Budget Extension Report

Date: 2026-06-12

## Scope

This report extends the arbitrary return-city-set CaRS variation comparison from
three to six exact-known non-Euclidean instances and adds a second hard budget.
It compares the same two heuristic families:

- GRASP+VND with the return-set replication settings;
- ILS with the current hard-budget control profile, `ils_p2_block_default`.

Evidence labels:

- `new_variant_exact_result` for exact DP rows;
- `new_variant_heuristic_result` for heuristic rows.

This is variant-platform evidence, not a reproduction claim for the SBPO 2025
Euclidean track. Euclidean instances remain excluded because the original
`EUC_2D`/`VECTOR` semantics are unresolved.

## Protocol

Instances:

- `data/instances/noneuclidean/Mauritania10n.car`
- `data/instances/noneuclidean/Colombia11n.car`
- `data/instances/noneuclidean/Angola12n.car`
- `data/instances/noneuclidean/Bolivia10n.car`
- `data/instances/noneuclidean/AfricaSul11n.car`
- `data/instances/noneuclidean/Niger12n.car`

Scenarios:

- `paper_odd`
- `all`
- `start_only`
- `odd_plus_city_2`
- `odd_without_last`

Common heuristic settings:

- 10 seeds per instance/scenario/heuristic;
- GRASP+VND: 20 construction iterations, RCL size 2, one local-search pass;
- ILS: 100 iterations, perturbation strength 2, greedy initialization, RCL
  size 2, default neighborhood profile, improvement acceptance, block-reinsert
  perturbation;
- budgets: 600 and 1200 `solution_cost_calls`.

## Commands

Budget 600:

```bash
python scripts/run_return_set_variation_smoke.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/AfricaSul11n.car data/instances/noneuclidean/Niger12n.car \
  --max-cities 12 \
  --max-states 3000000 \
  --scenario-config experiments/protocols/return_set_variation_explicit_v1.json \
  --heuristic all \
  --heuristic-runs 10 \
  --heuristic-budget 600 \
  --heuristic-iterations 20 \
  --heuristic-rcl-size 2 \
  --heuristic-local-search-passes 1 \
  --ils-iterations 100 \
  --ils-perturbation-strength 2 \
  --ils-local-search-passes 1 \
  --ils-initialization greedy \
  --ils-rcl-size 2 \
  --ils-neighborhood-profile default \
  --ils-acceptance improvement \
  --ils-perturbation-profile block_reinsert \
  --analysis-scope return_set_variation_grasp_ils_6inst_r10_b600 \
  --output experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600.csv \
  --instance-output experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600_by_instance.csv \
  --summary-output experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600_summary.csv \
  --comparison-output experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600_pairwise.csv \
  --comparison-summary-output experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600_pairwise_summary.csv
```

Budget 1200:

```bash
python scripts/run_return_set_variation_smoke.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/AfricaSul11n.car data/instances/noneuclidean/Niger12n.car \
  --max-cities 12 \
  --max-states 3000000 \
  --scenario-config experiments/protocols/return_set_variation_explicit_v1.json \
  --heuristic all \
  --heuristic-runs 10 \
  --heuristic-budget 1200 \
  --heuristic-iterations 20 \
  --heuristic-rcl-size 2 \
  --heuristic-local-search-passes 1 \
  --ils-iterations 100 \
  --ils-perturbation-strength 2 \
  --ils-local-search-passes 1 \
  --ils-initialization greedy \
  --ils-rcl-size 2 \
  --ils-neighborhood-profile default \
  --ils-acceptance improvement \
  --ils-perturbation-profile block_reinsert \
  --analysis-scope return_set_variation_grasp_ils_6inst_r10_b1200 \
  --output experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200.csv \
  --instance-output experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200_by_instance.csv \
  --summary-output experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200_summary.csv \
  --comparison-output experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200_pairwise.csv \
  --comparison-summary-output experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200_pairwise_summary.csv
```

Each budget produced 630 raw rows, 90 by-instance rows, 15 scenario summary
rows, 300 paired run rows, and 5 paired scenario summary rows.

## Outputs

Budget 600:

- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600_by_instance.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600_summary.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600_pairwise.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600_pairwise_summary.csv`

Budget 1200:

- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200_by_instance.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200_summary.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200_pairwise.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200_pairwise_summary.csv`

## Exact Baseline

| Scenario | Mean exact cost | Mean delta vs `paper_odd` exact |
| --- | ---: | ---: |
| `all` | 676.666667 | -49.000000 |
| `odd_plus_city_2` | 711.333333 | -14.333333 |
| `odd_without_last` | 746.833333 | +21.166667 |
| `paper_odd` | 725.666667 | 0.000000 |
| `start_only` | 1229.500000 | +503.833333 |

The exact means preserve the intended direction: relaxed return sets are cheaper
than `paper_odd`, while restricted return sets are more expensive on this
six-instance subset.

## Heuristic Scenario Summary

| Budget | Scenario | Algorithm | Exact-best instances | Exact-match runs | Mean gap | Median gap | Budget-exhausted runs |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `all` | GRASP+VND | 3/6 | 8/60 | 4.512965% | 2.440942% | 60 |
| 600 | `all` | ILS | 4/6 | 18/60 | 1.548416% | 0.469484% | 60 |
| 600 | `odd_plus_city_2` | GRASP+VND | 4/6 | 6/60 | 7.861897% | 3.487892% | 60 |
| 600 | `odd_plus_city_2` | ILS | 6/6 | 11/60 | 2.118336% | 0.611052% | 60 |
| 600 | `odd_without_last` | GRASP+VND | 3/6 | 11/60 | 12.364289% | 3.832761% | 60 |
| 600 | `odd_without_last` | ILS | 5/6 | 17/60 | 1.733592% | 0.520456% | 60 |
| 600 | `paper_odd` | GRASP+VND | 4/6 | 12/60 | 8.880245% | 3.125907% | 60 |
| 600 | `paper_odd` | ILS | 5/6 | 17/60 | 1.611911% | 0.479840% | 60 |
| 600 | `start_only` | GRASP+VND | 6/6 | 34/60 | 1.858690% | 0.000000% | 60 |
| 600 | `start_only` | ILS | 2/6 | 9/60 | 4.490906% | 0.903286% | 37 |
| 1200 | `all` | GRASP+VND | 5/6 | 15/60 | 2.745368% | 1.310036% | 60 |
| 1200 | `all` | ILS | 6/6 | 27/60 | 1.056358% | 0.156495% | 60 |
| 1200 | `odd_plus_city_2` | GRASP+VND | 4/6 | 14/60 | 3.900846% | 0.584728% | 60 |
| 1200 | `odd_plus_city_2` | ILS | 6/6 | 22/60 | 1.134750% | 0.199459% | 60 |
| 1200 | `odd_without_last` | GRASP+VND | 4/6 | 22/60 | 6.184720% | 0.797838% | 60 |
| 1200 | `odd_without_last` | ILS | 6/6 | 28/60 | 0.941782% | 0.156495% | 54 |
| 1200 | `paper_odd` | GRASP+VND | 5/6 | 20/60 | 4.219843% | 0.819672% | 60 |
| 1200 | `paper_odd` | ILS | 6/6 | 26/60 | 0.784248% | 0.152763% | 57 |
| 1200 | `start_only` | GRASP+VND | 6/6 | 41/60 | 1.163430% | 0.000000% | 60 |
| 1200 | `start_only` | ILS | 3/6 | 11/60 | 4.147428% | 0.778968% | 10 |

## Paired Evidence

Rows below compare GRASP+VND minus ILS on the same instance, scenario, and seed.
Negative deltas favor GRASP+VND; positive deltas favor ILS.

| Budget | Scenario | GRASP better | ILS better | Ties | Mean gap delta | Exact matches |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `all` | 17/60 | 33/60 | 10 | +2.964549 pp | 8 vs 18 |
| 600 | `odd_plus_city_2` | 15/60 | 33/60 | 12 | +5.743562 pp | 6 vs 11 |
| 600 | `odd_without_last` | 12/60 | 38/60 | 10 | +10.630697 pp | 11 vs 17 |
| 600 | `paper_odd` | 15/60 | 34/60 | 11 | +7.268333 pp | 12 vs 17 |
| 600 | `start_only` | 46/60 | 5/60 | 9 | -2.632216 pp | 34 vs 9 |
| 1200 | `all` | 13/60 | 29/60 | 18 | +1.689010 pp | 15 vs 27 |
| 1200 | `odd_plus_city_2` | 14/60 | 26/60 | 20 | +2.766095 pp | 14 vs 22 |
| 1200 | `odd_without_last` | 12/60 | 30/60 | 18 | +5.242938 pp | 22 vs 28 |
| 1200 | `paper_odd` | 14/60 | 30/60 | 16 | +3.435595 pp | 20 vs 26 |
| 1200 | `start_only` | 49/60 | 0/60 | 11 | -2.983998 pp | 41 vs 11 |

## Interpretation

- ILS has lower mean gap and more exact-match runs on `all`, `paper_odd`,
  `odd_plus_city_2`, and `odd_without_last` at both budgets.
- GRASP+VND remains clearly better on the constrained `start_only` scenario at
  both budgets; at budget 1200, ILS is never better in paired same-seed runs for
  this scenario.
- Increasing the budget from 600 to 1200 improves both algorithms on most
  scenarios, but it does not reverse the qualitative split: ILS is stronger on
  flexible return sets, while GRASP+VND is stronger when only the start city is
  returnable.
- This supports using both heuristics as required comparators in return-set
  variation studies. It does not justify a universal variant baseline or a
  claim beyond the six small non-Euclidean instances tested here.

## Validation

The experiment commands completed successfully and produced the row counts
listed above.

Commands run after updating the report, index, roadmap, and traceability tests:

```bash
python -m py_compile tests/test_next_session_roadmap.py
python -m unittest tests.test_next_session_roadmap tests.test_return_set_variation_smoke tests.test_variants
python -m unittest discover -s tests
cargo test --release
```

Observed results:

- Syntax check: OK.
- Focused roadmap, return-set, and variant tests: 11 tests OK.
- Full Python suite: 130 tests OK.
- Rust release suite: 6 tests OK.

## Limits

- Only six non-Euclidean instances up to 12 cities are included.
- The protocol still uses one parameterization per heuristic.
- No statistical test is reported here; the evidence is descriptive and paired
  by instance, scenario, and seed.
- Euclidean rows are excluded.
