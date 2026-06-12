# City-Car Availability Local-Search Support Report

Date: 2026-06-12

## Scope

This report documents a code-level adaptation of the reusable local-search
scaffold for the city-car pickup availability variant. It is implementation
support for future `new_variant_heuristic_result` experiments, not a competitive
heuristic benchmark.

The change preserves the SBPO-compatible all-available default.

## Implemented Behavior

The local-search module now accounts for pickup availability in these places:

- `sequential_solution` chooses a deterministic car available at the first
  pickup city when the preferred car is unavailable.
- `repair_solution` repairs rental segments whose car is unavailable at the
  segment pickup city.
- single-segment cyclic solutions are rotated to a returnable city where the
  chosen car can be picked up when possible.
- `segment_reassign` only tries cars available at the segment pickup city.
- `edge_reassign` only tries cars available at the source city of the changed
  edge.
- route-changing neighborhoods still use the existing repair path after the
  route change, because their move changes which cities become segment pickups.

The fixed-route DP reoptimization had already been made availability-aware in
the model scaffold step.

## Validation

Focused tests added or extended in `tests/test_local_search.py` cover:

- sequential construction with an unavailable preferred car;
- repair of a segment whose pickup city does not offer its car;
- filtering of segment and edge car-reassignment neighbors;
- running local search from an initially availability-infeasible solution.

Commands run:

```bash
python -m py_compile src/graph_optimization/local_search.py tests/test_local_search.py
python -m unittest tests.test_local_search tests.test_cars tests.test_fixed_route tests.test_city_car_availability_smoke
```

Observed results:

- Syntax check: OK.
- Focused local-search and availability tests: 25 tests OK.

## Interpretation

This is an availability-aware local-search support change. It does not yet
establish a heuristic baseline for the availability variant, because no
multi-instance GRASP/ILS/local-search comparison was run.

## Remaining Work

- Adapt GRASP construction to choose cars from each segment pickup city's
  availability set.
- Adapt ILS random starts and perturbations so new car choices are
  pickup-availability aware.
- Run a hard-budget smoke comparison labeled `new_variant_heuristic_result` on
  the non-Euclidean validation track.
