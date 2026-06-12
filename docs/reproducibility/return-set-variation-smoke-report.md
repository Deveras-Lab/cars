# Return-Set Variation Smoke Report

Date: 2026-06-12

## Scope

This report documents the first CaRS problem-variation smoke experiment in the
workspace: replacing the SBPO 2025 odd-city return rule with arbitrary
authorized return-city sets.

Evidence labels:

- `new_variant_exact_result` for exact DP rows;
- `new_variant_heuristic_result` for GRASP+VND rows on modified return-set
  assumptions.

These rows are variant results, not reproduction claims for the original paper.

## Variant

The formal variant is documented in:

```text
docs/theory/arbitrary_return_cities_variant.md
```

All original CaRS route, car-assignment, rental-segment, and objective semantics
are preserved. Only the set of cities where cars may be returned changes.

Scenarios in this smoke:

- `paper_odd`: original SBPO-compatible odd 1-based city ids.
- `all`: every city may receive returns.
- `start_only`: only city 1 may receive returns.
- `odd_plus_city_2`: explicit config relaxation from
  `experiments/protocols/return_set_variation_explicit_v1.json`.
- `odd_without_last`: explicit config restriction from
  `experiments/protocols/return_set_variation_explicit_v1.json`.

## Command

```bash
python scripts/run_return_set_variation_smoke.py
```

Output:

```text
experiments/runs/return_set_variation_smoke.csv
```

Configured exact+heuristic smoke:

```bash
python scripts/run_return_set_variation_smoke.py \
  --scenario-config experiments/protocols/return_set_variation_explicit_v1.json \
  --heuristic grasp_vnd \
  --heuristic-runs 1 \
  --heuristic-budget 600 \
  --heuristic-iterations 10 \
  --heuristic-rcl-size 2 \
  --heuristic-local-search-passes 1 \
  --output experiments/runs/return_set_variation_config_heuristic_smoke.csv
```

Configured output:

```text
experiments/runs/return_set_variation_config_heuristic_smoke.csv
```

Settings:

- instances: non-Euclidean validation instances up to 12 cities;
- solver: Python exact DP;
- heuristic: optional GRASP+VND smoke adaptation using `solution_cost_calls`;
- max states: 2,000,000;
- scenarios: `paper_odd`, `all`, `start_only`, plus configured explicit
  scenarios when a JSON config is supplied.

## Results

Initial exact-only smoke:

| Instance | Scenario | Returnable cities | Exact cost | Delta vs paper_odd |
| --- | --- | ---: | ---: | ---: |
| Mauritania10n | paper_odd | 5 | 612 | 0 |
| Mauritania10n | all | 10 | 571 | -41 |
| Mauritania10n | start_only | 1 | 1200 | 588 |
| Colombia11n | paper_odd | 6 | 639 | 0 |
| Colombia11n | all | 11 | 639 | 0 |
| Colombia11n | start_only | 1 | 860 | 221 |
| Angola12n | paper_odd | 6 | 671 | 0 |
| Angola12n | all | 12 | 656 | -15 |
| Angola12n | start_only | 1 | 1027 | 356 |

Configured exact smoke:

| Instance | Scenario | Returnable cities | Exact cost | Delta vs paper_odd exact |
| --- | --- | ---: | ---: | ---: |
| Mauritania10n | `paper_odd` | 5 | 612 | 0 |
| Mauritania10n | `odd_plus_city_2` | 6 | 571 | -41 |
| Mauritania10n | `odd_without_last` | 4 | 612 | 0 |
| Colombia11n | `paper_odd` | 6 | 639 | 0 |
| Colombia11n | `odd_plus_city_2` | 6 | 639 | 0 |
| Colombia11n | `odd_without_last` | 4 | 639 | 0 |
| Angola12n | `paper_odd` | 6 | 671 | 0 |
| Angola12n | `odd_plus_city_2` | 6 | 671 | 0 |
| Angola12n | `odd_without_last` | 4 | 700 | 29 |

Configured GRASP+VND smoke, one fixed seed per instance/scenario and 600
`solution_cost` calls:

| Instance | Scenario | Heuristic cost | Exact cost | Gap to exact | Delta vs paper_odd same run |
| --- | --- | ---: | ---: | ---: | ---: |
| Mauritania10n | `paper_odd` | 612 | 612 | 0.000000% | 0 |
| Mauritania10n | `odd_plus_city_2` | 573 | 571 | 0.350263% | -39 |
| Mauritania10n | `odd_without_last` | 612 | 612 | 0.000000% | 0 |
| Colombia11n | `paper_odd` | 640 | 639 | 0.156495% | 0 |
| Colombia11n | `odd_plus_city_2` | 643 | 639 | 0.625978% | 3 |
| Colombia11n | `odd_without_last` | 640 | 639 | 0.156495% | 0 |
| Angola12n | `paper_odd` | 676 | 671 | 0.745156% | 0 |
| Angola12n | `odd_plus_city_2` | 671 | 671 | 0.000000% | -5 |
| Angola12n | `odd_without_last` | 705 | 700 | 0.714286% | 29 |

## Interpretation

The smoke confirms expected monotonic behavior on the checked instances:

- relaxing returns to all cities does not increase exact cost;
- restricting returns to city 1 does not decrease exact cost;
- `paper_odd` continues to recover the known non-Euclidean exact baseline.

This establishes the first audited path for studying CaRS variants while
preserving the original reproduction semantics as a named baseline scenario.

The configured heuristic smoke additionally confirms that the existing
GRASP+VND implementation can run over modified `returnable_cities` because
construction, fixed-route DP, repair, feasibility checks, and objective
evaluation use the instance-level returnability predicate.

This is only a smoke-scale heuristic adaptation. It is not a competitive
benchmark and does not establish that GRASP+VND is the preferred algorithm for
the return-set variant.

## Validation

Commands run:

```bash
python -m py_compile src/graph_optimization/__init__.py src/graph_optimization/variants.py scripts/run_return_set_variation_smoke.py
python -m unittest tests.test_variants tests.test_return_set_variation_smoke tests.test_next_session_roadmap
python -m unittest discover -s tests
python scripts/run_return_set_variation_smoke.py
python scripts/run_return_set_variation_smoke.py \
  --scenario-config experiments/protocols/return_set_variation_explicit_v1.json \
  --heuristic grasp_vnd \
  --heuristic-runs 1 \
  --heuristic-budget 600 \
  --heuristic-iterations 10 \
  --output experiments/runs/return_set_variation_config_heuristic_smoke.csv
cargo test --release
```

Observed status during this cycle:

- Python compile check: passed.
- Focused Python tests: 10 passed.
- Full Python suite: 125 passed.
- Rust release suite: 6 passed.
- Exact variation smoke table: 9 rows.
- Configured exact+heuristic smoke table: 30 rows.
- All rows use non-Euclidean explicit-matrix instances.

## Limitations

- Only three small instances were solved exactly.
- The explicit config file is experiment-level JSON, not a standalone instance
  format.
- The heuristic check uses one seed per instance/scenario only.
- Euclidean rows remain excluded because `EUC_2D`/`VECTOR` semantics are
  unresolved.
