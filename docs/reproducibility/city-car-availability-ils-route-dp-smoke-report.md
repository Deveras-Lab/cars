# City-Car Availability ILS Route-DP Smoke Report

Date: 2026-06-12

## Scope

This report documents a small exact-anchored smoke for the new
`ils_route_dp` algorithm label in `scripts/run_city_car_availability_smoke.py`.
The label runs the existing availability-aware ILS with the `route_dp`
local-search neighborhood profile, which includes fixed-route DP
reoptimization.

The purpose is platform validation and early diagnostic evidence, not baseline
selection.

## Protocol

Machine-readable protocol:

```text
experiments/protocols/city_car_availability_ils_route_dp_smoke_v1.json
```

The smoke uses:

- non-Euclidean instances `Mauritania10n`, `Colombia11n`, and `Angola12n`;
- scenarios `all`, `even_primary_only`, and `last_city_primary_only`;
- exact DP enabled;
- algorithms `ils` and `ils_route_dp`;
- 3 seeds per instance/scenario/algorithm;
- budget 600 `solution_cost` calls.

## Outputs

- `experiments/runs/city_car_availability_ils_route_dp_smoke.csv`
- `experiments/runs/city_car_availability_ils_route_dp_smoke_summary.csv`
- `experiments/runs/city_car_availability_ils_route_dp_smoke_pairwise.csv`
- `experiments/runs/city_car_availability_ils_route_dp_smoke_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_ils_route_dp_smoke_pairwise_summary.csv`

## Result Shape

- Raw rows: 63.
- Summary rows: 9.
- Paired run rows: 27.
- Paired by-instance rows: 9.
- Paired summary rows: 3.
- Exact-reference fields are populated for all rows.

## Summary

Mean gaps to exact:

| Algorithm | `all` | `even_primary_only` | `last_city_primary_only` |
| --- | ---: | ---: | ---: |
| ILS default | 0.507 | 1.085 | 3.291 |
| ILS route-DP | 0.921 | 8.005 | 3.345 |

Mean costs:

| Algorithm | `all` | `even_primary_only` | `last_city_primary_only` |
| --- | ---: | ---: | ---: |
| ILS default | 644.000 | 647.778 | 661.778 |
| ILS route-DP | 646.778 | 693.111 | 662.111 |

Pairwise `ils_route_dp` versus default ILS:

| Scenario | Route-DP better | Default ILS better | Tie | Mean delta gap route-DP-default |
| --- | ---: | ---: | ---: | ---: |
| `all` | 1 | 4 | 4 | 0.413 |
| `even_primary_only` | 1 | 7 | 1 | 6.920 |
| `last_city_primary_only` | 2 | 5 | 2 | 0.054 |

Positive delta gaps mean `ils_route_dp` is worse than default ILS.

## Interpretation

- The new `ils_route_dp` label is technically usable in the city-car
  availability runner and pairwise analyzer.
- At budget 600 on this three-instance smoke, fixed-route DP local-search
  intensification is not beneficial as configured.
- The negative signal is strongest on `even_primary_only`.
- This should not be read as a general rejection of DP intensification. It
  indicates that applying fixed-route DP as a normal local-search neighborhood
  may spend budget poorly in this availability setting.

## Validation

Observed checks:

- Raw run wrote 63 rows and 9 summary rows.
- Pairwise analysis wrote 27 paired run rows, 9 by-instance rows, and 3 paired
  summary rows.
- All rows have status `ok`.
- Exact rows use `new_variant_exact_result`.
- Heuristic rows use `new_variant_heuristic_result`.
- Exact-reference fields are populated for all rows.
