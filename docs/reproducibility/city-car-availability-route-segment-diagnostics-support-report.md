# City-Car Availability Route-Segment Diagnostics Support Report

Date: 2026-06-12

## Scope

This report documents a support change to
`scripts/run_city_car_availability_smoke.py`. It adds route and rental-segment
diagnostic columns for heuristic rows in future city-car availability runs.

This is not a new benchmark result and it does not reinterpret previously
generated CSV files. It is instrumentation for the failure analysis requested
after the negative six-instance `grasp_pickup_lookahead` confirmation.

## Motivation

The `grasp_pickup_lookahead` confirmation report identified a plausible failure
mode: the construction may be choosing cheap local exits without understanding
where restricted pickup cities appear relative to rental-segment boundaries.
The next useful evidence is therefore structural, not another scalar tuning
term.

## Added Raw CSV Fields

New executions of `scripts/run_city_car_availability_smoke.py` now write these
diagnostic fields:

- `restricted_city_positions`: route positions of cities with restricted
  pickup availability.
- `solution_segment_count`: number of maximal same-car rental segments.
- `segment_start_positions`: route positions and cities where segments start.
- `restricted_segment_start_count`: number of segment starts at restricted
  pickup cities.
- `restricted_segment_start_ratio`: restricted segment starts divided by total
  segments.
- `min_available_cars_at_segment_start`: smallest pickup availability width
  over segment starts.
- `mean_available_cars_at_segment_start`: average pickup availability width
  over segment starts.
- `segment_start_signature`: segment start position, pickup city, car, and
  available car set.
- `segment_return_signature`: segment return position, return city, and
  returnability flag.

The Python exact DP currently returns cost, time, and state count, but not a
reconstructed solution. Exact rows therefore leave these fields blank. This is
intentional: the diagnostics are emitted only where the runner has an explicit
tour and car assignment.

## Added Summary CSV Fields

Scenario/algorithm summary rows now include:

- `mean_solution_segment_count`;
- `mean_restricted_segment_start_count`;
- `mean_restricted_segment_start_ratio`;
- `mean_available_cars_at_segment_start`.

These fields are blank for exact-only groups until exact-solution
reconstruction is implemented.

## Recommended Diagnostic Use

Use this support in a small rerun before designing another availability-aware
construction:

1. rerun the six-instance `grasp_vnd` versus `grasp_pickup_lookahead` gate on
   the same scenarios and budget;
2. filter paired rows for `Colombia11n`, `BrasilRJ14n`, and `Peru13n`;
3. compare segment starts at restricted pickup cities, return cities, and
   availability widths between winning and losing runs;
4. treat any observed pattern as `hypothesis` until confirmed by a new
   separate algorithm label on the six-instance exact-anchored gate.

Do not use this instrumentation to make Euclidean claims. The Euclidean
`EUC_2D`/`VECTOR` semantics remain unresolved.

## Validation

Commands run after adding the diagnostics:

```bash
python -m py_compile scripts/run_city_car_availability_smoke.py
python -m unittest tests.test_city_car_availability_smoke
python -m unittest tests.test_city_car_availability_smoke tests.test_next_session_roadmap
python scripts/run_city_car_availability_smoke.py --instances data/instances/noneuclidean/Mauritania10n.car --scenarios all city_1_primary_only --heuristic grasp_vnd --heuristic-runs 1 --heuristic-budget 80 --grasp-iterations 2 --grasp-local-search-passes 1 --analysis-scope city_car_availability_segment_diagnostics_check --output /tmp/city_car_availability_segment_diagnostics_check.csv --summary-output /tmp/city_car_availability_segment_diagnostics_check_summary.csv
python -m unittest discover -s tests
git diff --check
```

Observed results:

- syntax check: OK;
- focused city-car availability smoke tests: 12 tests OK;
- focused smoke plus roadmap tests: 14 tests OK;
- segment-diagnostics smoke check: 4 raw rows and 4 summary rows written;
- full Python suite: 169 tests OK;
- whitespace check: OK.
