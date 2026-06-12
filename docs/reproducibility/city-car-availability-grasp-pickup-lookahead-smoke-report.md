# City-Car Availability GRASP Pickup-Lookahead Smoke Report

Date: 2026-06-12

## Scope

This report documents a small exact-anchored smoke for the
`grasp_pickup_lookahead` algorithm label in
`scripts/run_city_car_availability_smoke.py`.

The label runs GRASP+VND with
`GRASPVNDConfig(construction_profile="pickup_lookahead")`. During randomized
greedy route construction, each candidate city is scored by:

```text
best pickup-feasible edge from current city to candidate
+ best pickup-feasible outgoing edge from candidate to a remaining city
```

If the candidate would be the last unvisited city, the lookahead target is the
route start. The evaluator, fixed-route car DP, VND, and hard budget semantics
are unchanged. As in the original GRASP construction, construction edge scoring
is not counted as `solution_cost_calls`; the fixed-route DP and local search
objective evaluations remain budget-accounted.

The purpose is platform validation and early diagnostic evidence, not baseline
selection.

## Protocol

Machine-readable protocol:

```text
experiments/protocols/city_car_availability_grasp_pickup_lookahead_smoke_v1.json
```

The smoke uses:

- non-Euclidean instances `Mauritania10n`, `Colombia11n`, and `Angola12n`;
- scenarios `all`, `even_primary_only`, and `last_city_primary_only`;
- exact DP enabled;
- algorithms `grasp_vnd` and `grasp_pickup_lookahead`;
- 3 seeds per instance/scenario/algorithm;
- budget 600 `solution_cost` calls.

## Outputs

- `experiments/runs/city_car_availability_grasp_pickup_lookahead_smoke.csv`
- `experiments/runs/city_car_availability_grasp_pickup_lookahead_smoke_summary.csv`
- `experiments/runs/city_car_availability_grasp_pickup_lookahead_smoke_pairwise.csv`
- `experiments/runs/city_car_availability_grasp_pickup_lookahead_smoke_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_grasp_pickup_lookahead_smoke_pairwise_summary.csv`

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
| GRASP+VND edge construction | 7.107 | 5.610 | 6.661 |
| GRASP+VND pickup lookahead | 0.714 | 4.045 | 17.674 |

Mean costs:

| Algorithm | `all` | `even_primary_only` | `last_city_primary_only` |
| --- | ---: | ---: | ---: |
| GRASP+VND edge construction | 687.778 | 677.444 | 685.333 |
| GRASP+VND pickup lookahead | 645.444 | 666.556 | 755.556 |

Pairwise `grasp_pickup_lookahead` versus `grasp_vnd`:

| Scenario | Lookahead better | Edge GRASP better | Tie | Mean delta gap lookahead-edge |
| --- | ---: | ---: | ---: | ---: |
| `all` | 4 | 1 | 4 | -6.393 |
| `even_primary_only` | 4 | 1 | 4 | -1.565 |
| `last_city_primary_only` | 2 | 4 | 3 | 11.013 |

Negative delta gaps mean `grasp_pickup_lookahead` is better than the historical
edge-only GRASP construction.

## Interpretation

- The new `grasp_pickup_lookahead` label is technically usable in the
  city-car availability runner and pairwise analyzer.
- At budget 600 on this three-instance smoke, pickup lookahead improves mean
  gap on `all` and `even_primary_only`.
- The same profile is worse on `last_city_primary_only`, mainly due to the
  `Colombia11n` restricted-last-city case.
- This is mixed diagnostic evidence. It does not justify promoting pickup
  lookahead to a baseline or replacing `grasp_vnd`.
- A larger exact-anchored follow-up should test whether the profile is useful
  only for some availability scenarios or whether the last-city failure is a
  small-sample artifact.

Post-confirmation note: the six-instance b600 confirmation in
`docs/reproducibility/city-car-availability-grasp-pickup-lookahead-confirm-b600-report.md`
does not support promoting this construction profile. Treat the smoke as
historical diagnostic evidence only.

## Validation

Observed checks:

- Raw run wrote 63 rows and 9 summary rows.
- Pairwise analysis wrote 27 paired run rows, 9 by-instance rows, and 3 paired
  summary rows.
- All rows have status `ok`.
- Exact rows use `new_variant_exact_result`.
- Heuristic rows use `new_variant_heuristic_result`.
- Exact-reference fields are populated for all rows.

Additional code checks:

```bash
python -m py_compile src/graph_optimization/grasp_vnd.py scripts/run_city_car_availability_smoke.py tests/test_grasp_vnd.py tests/test_city_car_availability_smoke.py
python -m unittest tests.test_grasp_vnd
python -m unittest tests.test_city_car_availability_smoke
```
