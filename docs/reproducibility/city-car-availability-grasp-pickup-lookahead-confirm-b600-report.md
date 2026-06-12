# City-Car Availability GRASP Pickup-Lookahead Confirmation Report

Date: 2026-06-12

## Scope

This report documents the six-instance exact-anchored confirmation for
`grasp_pickup_lookahead`, the GRASP+VND construction diagnostic introduced in
`docs/reproducibility/city-car-availability-grasp-pickup-lookahead-smoke-report.md`.

The tested mechanism is unchanged: during randomized greedy route construction,
candidate cities are scored by the current pickup-feasible edge plus one
pickup-feasible outgoing lookahead from the candidate city. The baseline
`grasp_vnd` keeps the historical edge-only construction.

This is a new city-car availability heuristic result, not an SBPO 2025
reproduction result.

## Protocol

Machine-readable protocol:

```text
experiments/protocols/city_car_availability_grasp_pickup_lookahead_confirm_v1.json
```

The confirmation uses:

- non-Euclidean instances `Mauritania10n`, `Colombia11n`, `Angola12n`,
  `Peru13n`, `Libia14n`, and `BrasilRJ14n`;
- scenarios `all`, `even_primary_only`, and `last_city_primary_only`;
- exact DP enabled;
- algorithms `grasp_vnd` and `grasp_pickup_lookahead`;
- 10 seeds per instance/scenario/algorithm;
- budget 600 `solution_cost` calls.

Euclidean rows are excluded.

## Outputs

- `experiments/runs/city_car_availability_grasp_pickup_lookahead_confirm_b600.csv`
- `experiments/runs/city_car_availability_grasp_pickup_lookahead_confirm_b600_summary.csv`
- `experiments/runs/city_car_availability_grasp_pickup_lookahead_confirm_b600_pairwise.csv`
- `experiments/runs/city_car_availability_grasp_pickup_lookahead_confirm_b600_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_grasp_pickup_lookahead_confirm_b600_pairwise_summary.csv`

## Result Shape

- Raw rows: 378.
- Summary rows: 9.
- Paired run rows: 180.
- Paired by-instance rows: 18.
- Paired summary rows: 3.
- Exact-reference fields are populated for all rows.
- All rows have status `ok`.

The exact optimum is unchanged by the tested availability restrictions on this
six-instance subset: the exact mean is 590.000 in `all`, `even_primary_only`,
and `last_city_primary_only`.

## Summary

Mean gaps to exact:

| Algorithm | `all` | `even_primary_only` | `last_city_primary_only` |
| --- | ---: | ---: | ---: |
| GRASP+VND edge construction | 6.413 | 9.790 | 8.090 |
| GRASP+VND pickup lookahead | 6.868 | 11.512 | 11.839 |

Mean costs:

| Algorithm | `all` | `even_primary_only` | `last_city_primary_only` |
| --- | ---: | ---: | ---: |
| GRASP+VND edge construction | 624.583 | 645.383 | 635.067 |
| GRASP+VND pickup lookahead | 622.850 | 646.250 | 655.717 |

Pairwise `grasp_pickup_lookahead` versus `grasp_vnd`:

| Scenario | Lookahead better | Edge GRASP better | Tie | Mean delta gap lookahead-edge |
| --- | ---: | ---: | ---: | ---: |
| `all` | 20 | 27 | 13 | 0.454 |
| `even_primary_only` | 19 | 29 | 12 | 1.722 |
| `last_city_primary_only` | 18 | 31 | 11 | 3.749 |

Positive delta gaps mean `grasp_pickup_lookahead` is worse than historical
`grasp_vnd`.

## Interpretation

- The three-instance smoke result does not survive six-instance confirmation.
- At budget 600, `grasp_pickup_lookahead` has worse mean gap than `grasp_vnd`
  in all three tested scenarios.
- The result is strongest against promotion on `last_city_primary_only`, where
  the mean gap penalty rises to 3.749 percentage points.
- `grasp_pickup_lookahead` can still find some better individual runs and
  best costs, but the paired direction and mean gaps do not support using it as
  a baseline.
- Do not expand this profile to full29 as currently defined. Future work should
  either redesign the lookahead to be scenario-conditional or move to a
  different availability-sensitive construction/repair mechanism.

## Failure Pattern

The negative signal is not uniform across all instances. It is concentrated in
three cases, while `Mauritania10n` and `Angola12n` still show some benefit for
lookahead in selected scenarios.

Average mean-delta gap across the three scenarios, where positive values mean
lookahead is worse:

| Instance | Average delta gap | Scenario deltas: `all`, `even`, `last` |
| --- | ---: | --- |
| `Colombia11n` | 8.539 | -0.110, 9.233, 16.495 |
| `BrasilRJ14n` | 7.924 | 6.228, 12.814, 4.731 |
| `Peru13n` | 4.243 | 3.409, 5.856, 3.465 |
| `Libia14n` | -0.623 | 1.223, -2.083, -1.008 |
| `Mauritania10n` | -2.772 | -0.915, -4.755, -2.647 |
| `Angola12n` | -5.460 | -7.109, -10.730, 1.461 |

Worst by-instance scenario rows:

| Scenario | Instance | Mean delta gap | Mean delta cost | Lookahead wins/losses/ties |
| --- | --- | ---: | ---: | ---: |
| `last_city_primary_only` | `Colombia11n` | 16.495 | 105.400 | 2/6/2 |
| `even_primary_only` | `BrasilRJ14n` | 12.814 | 21.400 | 1/8/1 |
| `even_primary_only` | `Colombia11n` | 9.233 | 59.000 | 1/6/3 |
| `all` | `BrasilRJ14n` | 6.228 | 10.400 | 1/8/1 |
| `even_primary_only` | `Peru13n` | 5.856 | 41.400 | 4/6/0 |

Two practical implications follow from this table:

- The mechanism is not only harmed by restricted availability scenarios. It is
  already worse on `BrasilRJ14n` and `Peru13n` under `all`, so the failure is
  partly a route-construction/DP-alignment issue.
- The lookahead can improve the best cost in a few rows, such as `BrasilRJ14n`
  under `all` and `last_city_primary_only`, while still worsening the mean.
  This points to higher variance rather than a stable construction advantage.

## Next Diagnostic Hypotheses

Use these as hypotheses, not conclusions:

1. The one-step outgoing edge lookahead may overfit cheap local exits that are
   later neutralized or reversed by fixed-route car/segment DP.
2. The lookahead may bias the route toward city orders whose best fixed-route
   car assignment has higher variance, even when an occasional run finds a
   good route.
3. The failure on `last_city_primary_only` suggests that a useful availability
   mechanism should reason about where restricted pickup cities appear relative
   to segment boundaries, not just about cheap outgoing edges.

Recommended next experiment:

1. Do not add another scalar penalty directly to this construction score.
2. First instrument selected runs with route/segment diagnostics: restricted
   city positions, segment starts, cars available at segment starts, and segment
   return cities.
3. If a new construction is attempted, test it first as a separate algorithm
   label on the same six-instance exact-anchored gate before any full29
   heuristic-only run.

Implementation note: the route/segment diagnostics support was added after
this confirmation and is documented in
`docs/reproducibility/city-car-availability-route-segment-diagnostics-support-report.md`.
The original confirmation CSVs were not regenerated by that support change.

## Validation

Observed checks:

- Raw run wrote 378 rows and 9 summary rows.
- Pairwise analysis wrote 180 paired run rows, 18 by-instance rows, and 3 paired
  summary rows.
- Exact rows use `new_variant_exact_result`.
- Heuristic rows use `new_variant_heuristic_result`.
- Exact-reference fields are populated for all rows.
- All rows have status `ok`.

Commands:

```bash
python scripts/run_city_car_availability_smoke.py --max-cities 14 --max-states 25000000 --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car data/instances/noneuclidean/Peru13n.car data/instances/noneuclidean/Libia14n.car data/instances/noneuclidean/BrasilRJ14n.car --scenarios all --scenario-config experiments/protocols/city_car_availability_dynamic_v1.json --heuristic grasp_vnd --heuristic grasp_pickup_lookahead --heuristic-runs 10 --heuristic-budget 600 --grasp-iterations 100 --grasp-rcl-size 2 --grasp-local-search-passes 1 --analysis-scope city_car_availability_grasp_pickup_lookahead_confirm_b600 --output experiments/runs/city_car_availability_grasp_pickup_lookahead_confirm_b600.csv --summary-output experiments/runs/city_car_availability_grasp_pickup_lookahead_confirm_b600_summary.csv
python scripts/analyze_city_car_availability_pairwise.py --input experiments/runs/city_car_availability_grasp_pickup_lookahead_confirm_b600.csv --pair pickup_lookahead_vs_grasp:grasp_pickup_lookahead:grasp_vnd --protocol-label city_car_availability_grasp_pickup_lookahead_confirm_v1_pairwise --budget-label b600 --evidence-label new_variant_heuristic_result --analysis-scope city_car_availability_grasp_pickup_lookahead_confirm_pairwise_b600 --output experiments/runs/city_car_availability_grasp_pickup_lookahead_confirm_b600_pairwise.csv --instance-output experiments/runs/city_car_availability_grasp_pickup_lookahead_confirm_b600_pairwise_by_instance.csv --summary-output experiments/runs/city_car_availability_grasp_pickup_lookahead_confirm_b600_pairwise_summary.csv
```
