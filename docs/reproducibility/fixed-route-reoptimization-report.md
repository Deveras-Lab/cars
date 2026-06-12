# Fixed-Route Reoptimization Report

Date: 2026-06-12

## Scope

This report documents exact car/segment reoptimization for a fixed cyclic CaRS
route. The operator preserves the route order up to cyclic rotation and chooses
car assignments plus returnable segment boundaries by dynamic programming.

Evidence label: `new_heuristic_result`. This is an intensification component
for future local search, ILS, and GRASP+VND experiments, not a full-route exact
solver.

## Implementation

Added `src/graph_optimization/fixed_route.py` with:

- `optimize_cars_for_tour`;
- `optimize_cars_for_solution`;
- `FixedRouteCarDPResult`;
- cyclic rotation to a returnable start city;
- dynamic programming over returnable segment endpoints and car choices;
- validation through the existing `validate_solution` and `solution_cost`.

The operator is also available as the optional local-search neighborhood
`fixed_route_reopt`.

## Command

```bash
python scripts/run_fixed_route_reopt_smoke.py
```

Output:

```text
experiments/runs/fixed_route_reopt_smoke.csv
```

Settings:

- instances: six non-Euclidean validation instances from the baseline manifest;
- initial route: deterministic sequential tour with one car, then repair;
- exact reference: `experiments/runs/rust_exact_noneuclidean_upto14.csv`.

## Results

| Instance | Initial | Fixed-route best | Improvement | Exact | Gap to exact | Segments |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mauritania10n | 1236 | 642 | 594 | 612 | 4.901961% | 2 |
| Colombia11n | 2471 | 1259 | 1212 | 639 | 97.026604% | 2 |
| Angola12n | 2637 | 911 | 1726 | 671 | 35.767511% | 2 |
| Peru13n | 2335 | 1219 | 1116 | 707 | 72.418670% | 2 |
| Libia14n | 1493 | 1111 | 382 | 744 | 49.327957% | 2 |
| BrasilRJ14n | 288 | 245 | 43 | 167 | 46.706587% | 2 |

## Interpretation

Fixed-route car/segment reoptimization is a useful intensification operator.
Starting from the naive sequential route, it gives substantially stronger
improvements than most isolated route moves. It does not solve the route-design
part of the problem, so gaps remain large when the route itself is poor.

Operational hypothesis for the next cycle: use fixed-route reoptimization after
route-changing moves, not only as a standalone move. That suggests ILS or
GRASP+VND variants with route construction/perturbation followed by this DP
operator.

## Validation

Commands run:

```bash
python -m unittest discover -s tests
python scripts/run_fixed_route_reopt_smoke.py
python scripts/run_local_search_ablation.py
```

Observed status during this cycle:

- Python unit tests: 24 passed after implementation.
- The fixed-route DP matches brute force on a toy route in unit tests.
- Fixed-route smoke table: 6 rows.
- Local-search ablation table regenerated with `fixed_route_reopt`: 60 rows.

## Limitations

- The operator optimizes car assignments for a fixed route only.
- The route may be cyclically rotated in the returned representation.
- Full objective recomputation is still used by surrounding local-search code.
- The smoke uses one deterministic initial route and six small non-Euclidean
  instances.
- Euclidean instances remain excluded because `EUC_2D`/`VECTOR` semantics are
  unresolved.
