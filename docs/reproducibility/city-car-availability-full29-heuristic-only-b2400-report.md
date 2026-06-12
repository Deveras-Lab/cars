# City-Car Availability Full29 Heuristic-Only b2400 Report

Date: 2026-06-12

## Scope

This report documents the budget-2400 half of the full29 heuristic-only
city-car availability protocol. It is a
`new_variant_heuristic_result_without_exact_reference` artifact.

The run covers all 29 non-Euclidean paper benchmark rows, five pickup
availability scenarios, two algorithms, and 10 seeds per
instance/scenario/algorithm. Exact references are intentionally skipped, so this
report must not be used for gap-to-exact claims.

## Commands

The exact execution command is stored in
`experiments/protocols/city_car_availability_full29_heuristic_only_v1.json` as
`recommended_commands[1]`.

The exact paired-analysis command is stored in the same protocol as
`recommended_pairwise_commands[1]`.

Both commands use:

- `--skip-exact`
- `--heuristic grasp_vnd`
- `--heuristic ils`
- `--heuristic-runs 10`
- `--heuristic-budget 2400`
- `--evidence-label new_variant_heuristic_result_without_exact_reference`

## Outputs

- `experiments/runs/city_car_availability_full29_heuristic_only_b2400.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_b2400_summary.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_b2400_pairwise.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_b2400_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_b2400_pairwise_summary.csv`

## Result Shape

- Raw rows: 2,900.
- Summary rows: 10.
- Paired run rows: 1,450.
- Paired by-instance rows: 145.
- Paired summary rows: 5.
- Instances: 29 non-Euclidean paper rows, 10 to 17 cities.
- Scenarios: `all`, `city_1_primary_only`, `even_primary_only`,
  `last_city_primary_only`, and `paper_odd_primary_only`.
- Algorithms: `grasp_vnd` and `ils`.
- Runs: 10 seeds per instance/scenario/algorithm.
- Budget: 2400 `solution_cost` calls.

All exact-reference fields are blank by design:
`exact_cost`, `gap_to_exact_percent`, `all_available_exact_cost`,
`delta_vs_all_available_exact`, and `gap_vs_all_available_percent`.

## Cost Summary

Mean costs:

| Algorithm | `all` | `city_1_primary_only` | `even_primary_only` | `last_city_primary_only` | `paper_odd_primary_only` |
| --- | ---: | ---: | ---: | ---: | ---: |
| GRASP+VND | 950.852 | 976.986 | 969.703 | 963.514 | 2288.703 |
| ILS | 919.145 | 953.607 | 983.686 | 977.797 | 2344.534 |

Best costs:

| Algorithm | `all` | `city_1_primary_only` | `even_primary_only` | `last_city_primary_only` | `paper_odd_primary_only` |
| --- | ---: | ---: | ---: | ---: | ---: |
| GRASP+VND | 167.000 | 167.000 | 167.000 | 167.000 | 217.000 |
| ILS | 167.000 | 167.000 | 167.000 | 167.000 | 217.000 |

## Paired ILS Versus GRASP+VND

Direction counts out of 290 paired runs per scenario:

| Scenario | ILS better | GRASP+VND better | Tie | Median delta ILS-GRASP | Sign-test p |
| --- | ---: | ---: | ---: | ---: | ---: |
| `all` | 158 | 89 | 43 | -2.000 | 1.341e-05 |
| `city_1_primary_only` | 133 | 114 | 43 | 0.000 | 0.252 |
| `even_primary_only` | 96 | 172 | 22 | 6.000 | 4.014e-06 |
| `last_city_primary_only` | 116 | 145 | 29 | 0.500 | 0.0829 |
| `paper_odd_primary_only` | 9 | 232 | 49 | 27.500 | 3.824e-57 |

By-instance mean-cost direction for ILS versus GRASP+VND:

| Scenario | ILS better instances | GRASP+VND better instances | Ties |
| --- | ---: | ---: | ---: |
| `all` | 22 | 6 | 1 |
| `city_1_primary_only` | 20 | 9 | 0 |
| `even_primary_only` | 10 | 18 | 1 |
| `last_city_primary_only` | 15 | 13 | 1 |
| `paper_odd_primary_only` | 0 | 27 | 2 |

By-instance best-cost direction:

| Scenario | ILS better best | GRASP+VND better best | Ties |
| --- | ---: | ---: | ---: |
| `all` | 8 | 8 | 13 |
| `city_1_primary_only` | 8 | 11 | 10 |
| `even_primary_only` | 6 | 13 | 10 |
| `last_city_primary_only` | 6 | 15 | 8 |
| `paper_odd_primary_only` | 0 | 16 | 13 |

## Size Patterns

By city count, ILS has lower mean cost than GRASP+VND at all eight city counts
for `all`, at seven of eight city counts for `city_1_primary_only`, at four of
eight city counts for `even_primary_only`, and at three of eight city counts for
`last_city_primary_only`. GRASP+VND has lower mean cost at every city count for
`paper_odd_primary_only`.

By car count, ILS has lower mean cost for all car counts under `all` and
`city_1_primary_only`. Under `even_primary_only`, ILS is lower only for car
count 4. Under `last_city_primary_only`, ILS is lower only for car count 3.
Under `paper_odd_primary_only`, GRASP+VND is lower for every car count.

## Cross-Budget Reading

Compared with the budget-1200 half:

| Scenario | b1200 mean delta ILS-GRASP | b2400 mean delta ILS-GRASP |
| --- | ---: | ---: |
| `all` | -70.290 | -31.707 |
| `city_1_primary_only` | -69.241 | -23.379 |
| `even_primary_only` | -25.579 | 13.983 |
| `last_city_primary_only` | -16.100 | 14.283 |
| `paper_odd_primary_only` | 42.610 | 55.831 |

Negative deltas favor ILS. Positive deltas favor GRASP+VND.

## Interpretation

- The full29 budget-2400 evidence still supports ILS on the fully available
  scenario and on the lightly restricted `city_1_primary_only` scenario.
- GRASP+VND is stronger on `paper_odd_primary_only` at both budgets.
- The `even_primary_only` and `last_city_primary_only` scenarios are
  budget-sensitive: ILS had lower mean cost at b1200, but GRASP+VND has lower
  mean cost at b2400.
- Because the protocol is heuristic-only, this should be read as a hypothesis
  about search dynamics under stricter availability, not as an exact dominance
  claim.
- The full29 heuristic-only protocol is now executed for its planned budgets
  1200 and 2400.

## Validation

Observed checks:

- Heuristic-only run wrote 2,900 raw rows and 10 summary rows.
- Pairwise analysis wrote 1,450 paired run rows, 145 by-instance rows, and 5
  paired summary rows.
- All raw rows have status `ok`.
- All raw rows use evidence label
  `new_variant_heuristic_result_without_exact_reference`.
- All exact-reference fields are blank, as required by `--skip-exact`.
