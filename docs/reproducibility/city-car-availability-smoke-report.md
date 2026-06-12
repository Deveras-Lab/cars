# City-Car Availability Smoke Report

Date: 2026-06-12

## Scope

This report documents the first exact-DP smoke experiment for the city-car
pickup availability variant. It is a `new_variant_exact_result`, not a
reproduction result from the SBPO 2025 paper and not a heuristic benchmark.

The experiment stays on the primary validation track:

- non-Euclidean explicit-matrix instances;
- Python exact DP;
- dynamic availability rules that work across instance sizes.

Euclidean rows are not used.

## Command

```bash
python scripts/run_city_car_availability_smoke.py \
  --scenario-config experiments/protocols/city_car_availability_dynamic_v1.json
```

Outputs:

- `experiments/runs/city_car_availability_smoke.csv`
- `experiments/runs/city_car_availability_smoke_summary.csv`

## Scenarios

Built-in scenarios:

- `all`: SBPO-compatible availability, every car in every city.
- `city_1_primary_only`: only car 1 is available at city 1.
- `paper_odd_primary_only`: only car 1 is available at odd 1-based city ids.

Configured dynamic scenarios:

- `even_primary_only`: only car 1 is available at even 1-based city ids.
- `last_city_primary_only`: only car 1 is available at the largest city id.

All scenarios preserve the original return-city rule and objective.

## Summary

| Scenario | Instances | Mean exact cost | Mean delta vs `all` | Max delta vs `all` | Mean gap vs `all` |
| --- | ---: | ---: | ---: | ---: | ---: |
| `all` | 3 | 640.666667 | 0.000000 | 0.000000 | 0.000000% |
| `city_1_primary_only` | 3 | 647.333333 | 6.666667 | 20.000000 | 0.993542% |
| `even_primary_only` | 3 | 640.666667 | 0.000000 | 0.000000 | 0.000000% |
| `last_city_primary_only` | 3 | 640.666667 | 0.000000 | 0.000000 | 0.000000% |
| `paper_odd_primary_only` | 3 | 1758.333333 | 1117.666667 | 1486.000000 | 173.080107% |

The smoke used the default maximum of 12 cities, so the included instances were:

- `data/instances/noneuclidean/Mauritania10n.car`
- `data/instances/noneuclidean/Colombia11n.car`
- `data/instances/noneuclidean/Angola12n.car`

## Interpretation

- Restricting availability cannot improve the exact optimum relative to `all`;
  the observed deltas are nonnegative in all smoke rows.
- `paper_odd_primary_only` is intentionally strong because odd cities are also
  the SBPO-compatible return cities. This restriction strongly changes which
  cars can start new rental segments.
- `even_primary_only` and `last_city_primary_only` did not change the exact
  optimum on this three-instance smoke subset. Treat that as local diagnostic
  evidence only.
- These rows validate the exact-DP path and CSV plumbing for the new variant.
  They do not validate availability-aware GRASP, ILS, memetic, or ALNS
  heuristics.

## Validation

Commands run after adding the scenario helpers, script, protocol, tests, and
this report:

```bash
python -m py_compile src/graph_optimization/variants.py src/graph_optimization/__init__.py scripts/run_city_car_availability_smoke.py tests/test_variants.py tests/test_city_car_availability_smoke.py
python -m unittest tests.test_variants tests.test_city_car_availability_smoke
python scripts/run_city_car_availability_smoke.py --scenario-config experiments/protocols/city_car_availability_dynamic_v1.json
```

Observed results:

- Syntax check: OK.
- Focused helper and smoke-script tests: 14 tests OK.
- Smoke run: 15 raw rows and 5 summary rows written.

## Next Step

Adapt construction and car-changing moves in GRASP+VND, ILS, and local search
to choose cars from the pickup-city availability set before running any
heuristic comparison for this variation.
