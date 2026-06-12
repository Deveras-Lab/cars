# City-Car Availability Exact-Anchored Budget-Sensitivity b2400 Report

Date: 2026-06-12

## Scope

This report documents a targeted exact-anchored follow-up for the city-car
pickup availability variation. It responds to the full29 heuristic-only b2400
result, where `even_primary_only` and `last_city_primary_only` changed direction
relative to b1200.

This artifact is `new_variant_exact_result` for exact-DP rows and
`new_variant_heuristic_result` for heuristic rows. It is not a reproduction
claim for the SBPO 2025 paper and does not include Euclidean instances.

## Protocol

Machine-readable protocol:

```text
experiments/protocols/city_car_availability_exact_anchor_budget_sensitivity_v1.json
```

The command uses:

- six non-Euclidean instances up to 14 cities;
- `--max-states 25000000`;
- scenarios `all`, `even_primary_only`, and `last_city_primary_only`;
- exact DP enabled;
- `grasp_vnd` and `ils`;
- 10 seeds per instance/scenario/heuristic;
- budget 2400 `solution_cost` calls.

## Outputs

- `experiments/runs/city_car_availability_exact_anchor_budget_sensitivity_b2400.csv`
- `experiments/runs/city_car_availability_exact_anchor_budget_sensitivity_b2400_summary.csv`
- `experiments/runs/city_car_availability_exact_anchor_budget_sensitivity_b2400_pairwise.csv`
- `experiments/runs/city_car_availability_exact_anchor_budget_sensitivity_b2400_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_exact_anchor_budget_sensitivity_b2400_pairwise_summary.csv`

## Result Shape

- Raw rows: 378.
- Summary rows: 9.
- Paired run rows: 180.
- Paired by-instance rows: 18.
- Paired summary rows: 3.
- Instances: `Mauritania10n`, `Colombia11n`, `Angola12n`, `Peru13n`,
  `Libia14n`, and `BrasilRJ14n`.
- Scenarios: `all`, `even_primary_only`, and `last_city_primary_only`.

## Exact Baseline

On this six-instance subset, the restricted availability scenarios did not
increase the exact optimum relative to the all-available reference.

| Scenario | Mean exact cost | Mean delta versus `all` exact | Max delta versus `all` exact |
| --- | ---: | ---: | ---: |
| `all` | 590.000 | 0.000 | 0.000 |
| `even_primary_only` | 590.000 | 0.000 | 0.000 |
| `last_city_primary_only` | 590.000 | 0.000 | 0.000 |

This does not prove the same behavior on all 29 non-Euclidean rows.

## b2400 Summary

Mean gaps to exact:

| Algorithm | `all` | `even_primary_only` | `last_city_primary_only` |
| --- | ---: | ---: | ---: |
| GRASP+VND | 0.549 | 1.724 | 1.135 |
| ILS | 0.294 | 1.382 | 2.319 |

Mean costs:

| Algorithm | `all` | `even_primary_only` | `last_city_primary_only` |
| --- | ---: | ---: | ---: |
| GRASP+VND | 592.083 | 598.700 | 595.767 |
| ILS | 591.733 | 598.667 | 604.667 |

Exact-match runs:

| Algorithm | `all` | `even_primary_only` | `last_city_primary_only` |
| --- | ---: | ---: | ---: |
| GRASP+VND | 35 | 25 | 30 |
| ILS | 36 | 18 | 26 |

## Paired ILS Versus GRASP+VND

Direction counts out of 60 paired runs per scenario:

| Scenario | ILS better | GRASP+VND better | Tie | Mean delta gap ILS-GRASP | Median delta gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| `all` | 17 | 19 | 24 | -0.255 | 0.000 |
| `even_primary_only` | 14 | 29 | 17 | -0.342 | 0.000 |
| `last_city_primary_only` | 15 | 26 | 19 | 1.184 | 0.000 |

Negative delta gaps favor ILS. Positive delta gaps favor GRASP+VND.

## Comparison With Existing b1200 Exact-Anchored Evidence

| Scenario | b1200 mean gap delta ILS-GRASP | b2400 mean gap delta ILS-GRASP |
| --- | ---: | ---: |
| `all` | -2.514 | -0.255 |
| `even_primary_only` | -1.829 | -0.342 |
| `last_city_primary_only` | -0.912 | 1.184 |

At b1200, ILS had lower mean gap than GRASP+VND on all three listed scenarios
in the six-instance protocol. At b2400, ILS remains slightly better by mean gap
on `all` and `even_primary_only`, while GRASP+VND becomes better on
`last_city_primary_only`.

## Interpretation

- The full29 heuristic-only b2400 reversal is supported for
  `last_city_primary_only` on this exact-anchored subset.
- The `even_primary_only` signal is mixed: GRASP+VND has more paired wins, but
  ILS remains slightly better by mean cost and mean gap on this six-instance
  subset.
- The medians are zero in all three paired comparisons, so many paired seeds
  tie on cost or gap.
- This follow-up narrows the uncertainty; it does not select a universal
  availability heuristic baseline.

## Validation

Observed checks:

- Raw run wrote 378 rows and 9 summary rows.
- Pairwise analysis wrote 180 paired run rows, 18 by-instance rows, and 3
  paired summary rows.
- All rows have status `ok`.
- Exact-reference fields are populated for all rows.
- Exact rows use `new_variant_exact_result`.
- Heuristic rows use `new_variant_heuristic_result`.
