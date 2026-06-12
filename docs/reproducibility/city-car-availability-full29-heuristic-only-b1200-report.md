# City-Car Availability Full29 Heuristic-Only b1200 Report

Date: 2026-06-12

## Scope

This report documents the budget-1200 half of the full29 heuristic-only
city-car availability protocol. It is a
`new_variant_heuristic_result_without_exact_reference` artifact.

The run covers all 29 non-Euclidean paper benchmark rows, five pickup
availability scenarios, two algorithms, and 10 seeds per
instance/scenario/algorithm. Exact references are intentionally skipped, so this
report must not be used for gap-to-exact claims.

## Commands

The exact execution command is stored in
`experiments/protocols/city_car_availability_full29_heuristic_only_v1.json` as
`recommended_commands[0]`.

The exact paired-analysis command is stored in the same protocol as
`recommended_pairwise_commands[0]`.

Both commands use:

- `--skip-exact`
- `--heuristic grasp_vnd`
- `--heuristic ils`
- `--heuristic-runs 10`
- `--heuristic-budget 1200`
- `--evidence-label new_variant_heuristic_result_without_exact_reference`

## Outputs

- `experiments/runs/city_car_availability_full29_heuristic_only_b1200.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_b1200_summary.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_b1200_pairwise.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_b1200_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_b1200_pairwise_summary.csv`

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
- Budget: 1200 `solution_cost` calls.

All exact-reference fields are blank by design:
`exact_cost`, `gap_to_exact_percent`, `all_available_exact_cost`,
`delta_vs_all_available_exact`, and `gap_vs_all_available_percent`.

## Cost Summary

Mean costs:

| Algorithm | `all` | `city_1_primary_only` | `even_primary_only` | `last_city_primary_only` | `paper_odd_primary_only` |
| --- | ---: | ---: | ---: | ---: | ---: |
| GRASP+VND | 995.734 | 1030.038 | 1013.093 | 1001.462 | 2306.466 |
| ILS | 925.445 | 960.797 | 987.514 | 985.362 | 2349.076 |

Best costs:

| Algorithm | `all` | `city_1_primary_only` | `even_primary_only` | `last_city_primary_only` | `paper_odd_primary_only` |
| --- | ---: | ---: | ---: | ---: | ---: |
| GRASP+VND | 168.000 | 167.000 | 168.000 | 168.000 | 217.000 |
| ILS | 167.000 | 167.000 | 167.000 | 167.000 | 217.000 |

## Paired ILS Versus GRASP+VND

Direction counts out of 290 paired runs per scenario:

| Scenario | ILS better | GRASP+VND better | Tie | Median delta ILS-GRASP | Sign-test p |
| --- | ---: | ---: | ---: | ---: | ---: |
| `all` | 190 | 69 | 31 | -18.500 | 2.988e-14 |
| `city_1_primary_only` | 183 | 83 | 24 | -15.500 | 8.153e-10 |
| `even_primary_only` | 141 | 128 | 21 | 0.000 | 0.464 |
| `last_city_primary_only` | 151 | 117 | 22 | -4.000 | 0.0436 |
| `paper_odd_primary_only` | 37 | 213 | 40 | 21.000 | 3.109e-31 |

By-instance mean-cost direction for ILS versus GRASP+VND:

| Scenario | ILS better instances | GRASP+VND better instances | Ties |
| --- | ---: | ---: | ---: |
| `all` | 27 | 1 | 1 |
| `city_1_primary_only` | 26 | 3 | 0 |
| `even_primary_only` | 20 | 9 | 0 |
| `last_city_primary_only` | 18 | 10 | 1 |
| `paper_odd_primary_only` | 1 | 27 | 1 |

By-instance best-cost direction is weaker because several instances tie on the
best value:

| Scenario | ILS better best | GRASP+VND better best | Ties |
| --- | ---: | ---: | ---: |
| `all` | 12 | 6 | 11 |
| `city_1_primary_only` | 10 | 8 | 11 |
| `even_primary_only` | 11 | 11 | 7 |
| `last_city_primary_only` | 8 | 13 | 8 |
| `paper_odd_primary_only` | 0 | 17 | 12 |

## Size Patterns

By city count, ILS has lower mean cost than GRASP+VND at every city count for
`all` and `city_1_primary_only`, at seven of eight city counts for
`even_primary_only`, and at four of eight city counts for
`last_city_primary_only`. GRASP+VND has lower mean cost at every city count for
`paper_odd_primary_only`.

By car count, ILS has lower mean cost for all car counts under `all`,
`city_1_primary_only`, and `even_primary_only`. Under
`last_city_primary_only`, ILS is lower for car counts 2, 3, and 5, while
GRASP+VND is lower for car count 4. Under `paper_odd_primary_only`, GRASP+VND
is lower for every car count.

## Interpretation

- The full29 budget-1200 heuristic-only evidence preserves the scenario split
  observed in the smaller exact-anchored protocol.
- ILS is the stronger mean-cost comparator on the flexible and lightly
  restricted scenarios: `all`, `city_1_primary_only`, `even_primary_only`, and
  `last_city_primary_only`.
- GRASP+VND remains the stronger comparator on the highly restrictive
  `paper_odd_primary_only` scenario.
- The evidence is cost-only. It does not prove exact optimality, exact gap, or
  universal baseline dominance.
- The budget-2400 half has since been executed and is reported separately in
  `docs/reproducibility/city-car-availability-full29-heuristic-only-b2400-report.md`.

## Validation

Observed checks:

- Heuristic-only run wrote 2,900 raw rows and 10 summary rows.
- Pairwise analysis wrote 1,450 paired run rows, 145 by-instance rows, and 5
  paired summary rows.
- All raw rows have status `ok`.
- All raw rows use evidence label
  `new_variant_heuristic_result_without_exact_reference`.
- All exact-reference fields are blank, as required by `--skip-exact`.
