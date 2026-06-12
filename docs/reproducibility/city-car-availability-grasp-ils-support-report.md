# City-Car Availability GRASP/ILS Support Report

Date: 2026-06-12

## Scope

This report documents availability-aware support in the Python GRASP+VND and
ILS scaffolds for the city-car pickup availability variant. It is
implementation support for future `new_variant_heuristic_result` comparisons,
not a competitive benchmark.

The all-available SBPO-compatible default remains unchanged.

## Implemented Behavior

GRASP+VND:

- greedy-randomized route construction now scores outgoing edges using only
  cars available at the current city, treated as a potential pickup city;
- final car assignment still uses fixed-route DP, which already respects pickup
  availability.

ILS:

- random starts sample edge cars from the source city's availability set before
  repair;
- greedy-randomized route construction scores edges using pickup-available
  cars;
- edge-car perturbation only samples cars available at the changed edge's
  source city;
- segment-car perturbation only samples cars available at the selected segment's
  pickup city;
- ALNS destroy-repair helpers that assign cheapest edge cars now use
  pickup-available cars at each edge origin.

If a city has an empty availability set, the helper falls back to all car ids so
the move generator does not crash; feasibility is still enforced by repair,
fixed-route DP, and `validate_solution`. Empty-set scenarios remain a modeling
edge case for future dedicated tests.

## Validation

Focused tests added or extended in `tests/test_grasp_vnd.py` and
`tests/test_ils.py` cover:

- GRASP candidate car selection under restricted availability;
- GRASP greedy-randomized construction feasibility on an availability-restricted
  toy instance;
- ILS candidate car selection under restricted availability;
- random ILS start feasibility under restricted availability;
- edge-car and segment-car perturbations skipping unavailable choices;
- ALNS cheapest-edge car assignment using an available source-city car.

Commands run:

```bash
python -m py_compile src/graph_optimization/grasp_vnd.py src/graph_optimization/ils.py tests/test_grasp_vnd.py tests/test_ils.py
python -m unittest tests.test_grasp_vnd tests.test_ils
```

Observed results:

- Syntax check: OK.
- Focused GRASP/ILS tests: 52 tests OK.

## Interpretation

This closes the main construction and perturbation gap identified after the
exact-DP and local-search support steps. It still does not establish a
availability-variant heuristic result, because no hard-budget multi-instance
comparison has been executed after this change.

## Remaining Work

- Run a small hard-budget availability-variant comparison on the non-Euclidean
  validation track.
- Report GRASP+VND, ILS, local-search-only, and exact-DP rows with
  `new_variant_heuristic_result` labels for heuristic rows.
- Keep Euclidean rows out of success claims until the original
  `EUC_2D`/`VECTOR` conversion is resolved.
