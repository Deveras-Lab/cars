# City-Car Availability GRASP Segment-Boundary Smoke Report

Date: 2026-06-12

## Scope

This report documents the first exact-anchored smoke for
`grasp_segment_boundary`, a GRASP+VND construction diagnostic introduced after
the route/segment analysis of `grasp_pickup_lookahead`.

Evidence class: `new_variant_heuristic_result` for cost/gap rows and
`diagnostic_evidence` for segment-structure rows.

This is not an SBPO 2025 reproduction result, not a Euclidean result, and not a
baseline promotion.

## Construction Profile

The new `segment_boundary` construction profile scores a candidate city using a
two-edge proxy:

1. continue from current city to candidate city to a lookahead target with the
   same car; or
2. if the candidate city is returnable, close a segment at the candidate,
   include the return fee from current to candidate, and start a new car from
   the candidate to the lookahead target.

The score is the best feasible value among those alternatives. This differs
from `pickup_lookahead`, which adds a cheap outgoing edge from the candidate
without checking whether a segment switch at that candidate is returnable.

The proxy is still local and approximate. It does not know the actual pickup
city of the current partial segment, so its return-fee term uses the current
city as the local segment-start proxy.

## Protocol

Machine-readable protocol:

```text
experiments/protocols/city_car_availability_grasp_segment_boundary_smoke_v1.json
```

The smoke uses:

- non-Euclidean instances `Mauritania10n`, `Colombia11n`, and `Angola12n`;
- scenarios `all`, `even_primary_only`, and `last_city_primary_only`;
- exact DP enabled;
- algorithms `grasp_vnd` and `grasp_segment_boundary`;
- 3 seeds per instance/scenario/algorithm;
- budget 600 `solution_cost_calls`.

Euclidean rows are excluded.

## Outputs

- `experiments/runs/city_car_availability_grasp_segment_boundary_smoke.csv`
- `experiments/runs/city_car_availability_grasp_segment_boundary_smoke_summary.csv`
- `experiments/runs/city_car_availability_grasp_segment_boundary_smoke_pairwise.csv`
- `experiments/runs/city_car_availability_grasp_segment_boundary_smoke_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_grasp_segment_boundary_smoke_pairwise_summary.csv`
- `experiments/runs/city_car_availability_grasp_segment_boundary_smoke_segment_pairwise.csv`
- `experiments/runs/city_car_availability_grasp_segment_boundary_smoke_segment_summary.csv`

Result shape:

- raw rows: 63;
- summary rows: 9;
- paired run rows: 27;
- paired by-instance rows: 9;
- paired summary rows: 3;
- segment paired rows: 27;
- segment summary rows: 9.

## Result

Mean gaps to exact:

| Scenario | `grasp_segment_boundary` | `grasp_vnd` |
| --- | ---: | ---: |
| `all` | 0.432 | 7.107 |
| `even_primary_only` | 13.883 | 5.610 |
| `last_city_primary_only` | 10.106 | 6.661 |

Pairwise `grasp_segment_boundary` versus `grasp_vnd`:

| Scenario | Segment-boundary better | Edge GRASP better | Tie | Mean delta gap segment-boundary-edge |
| --- | ---: | ---: | ---: | ---: |
| `all` | 4 | 1 | 4 | -6.674 |
| `even_primary_only` | 3 | 4 | 2 | 8.273 |
| `last_city_primary_only` | 2 | 1 | 6 | 3.445 |

Negative delta gaps favor `grasp_segment_boundary`; positive delta gaps favor
historical `grasp_vnd`.

## Interpretation

The profile is a useful diagnostic implementation, but the smoke is mixed:

- it strongly improves the small `all` scenario sample;
- it is worse by mean gap on both restricted-availability scenarios;
- it does not solve the failure mode that motivated it.

Decision: do not promote `grasp_segment_boundary` and do not expand it to a
full29 heuristic-only run. A six-instance confirmation would only be justified
after a revised mechanism addresses the restricted-scenario degradation.

Next design implication:

- a construction should not only permit local returnable switches;
- it should also avoid compressing the route into segment patterns that are
  weak after fixed-route DP under restricted pickup availability;
- the next candidate should be tested under a new algorithm label and pass the
  same three-instance smoke before any six-instance confirmation.

## Commands

```bash
python scripts/run_city_car_availability_smoke.py --max-cities 12 --max-states 2000000 --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car --scenarios all --scenario-config experiments/protocols/city_car_availability_dynamic_v1.json --heuristic grasp_vnd --heuristic grasp_segment_boundary --heuristic-runs 3 --heuristic-budget 600 --grasp-iterations 40 --grasp-rcl-size 2 --grasp-local-search-passes 1 --analysis-scope city_car_availability_grasp_segment_boundary_smoke --output experiments/runs/city_car_availability_grasp_segment_boundary_smoke.csv --summary-output experiments/runs/city_car_availability_grasp_segment_boundary_smoke_summary.csv
python scripts/analyze_city_car_availability_pairwise.py --input experiments/runs/city_car_availability_grasp_segment_boundary_smoke.csv --pair segment_boundary_vs_grasp:grasp_segment_boundary:grasp_vnd --protocol-label city_car_availability_grasp_segment_boundary_smoke_v1_pairwise --budget-label b600 --evidence-label new_variant_heuristic_result --analysis-scope city_car_availability_grasp_segment_boundary_pairwise_smoke --output experiments/runs/city_car_availability_grasp_segment_boundary_smoke_pairwise.csv --instance-output experiments/runs/city_car_availability_grasp_segment_boundary_smoke_pairwise_by_instance.csv --summary-output experiments/runs/city_car_availability_grasp_segment_boundary_smoke_pairwise_summary.csv
python scripts/analyze_city_car_availability_segment_diagnostics.py --input experiments/runs/city_car_availability_grasp_segment_boundary_smoke.csv --pair segment_boundary_vs_grasp:grasp_segment_boundary:grasp_vnd --protocol-label city_car_availability_grasp_segment_boundary_smoke_v1_segment_diagnostics --budget-label b600 --evidence-label diagnostic_evidence --analysis-scope city_car_availability_grasp_segment_boundary_segment_diagnostics_smoke --output experiments/runs/city_car_availability_grasp_segment_boundary_smoke_segment_pairwise.csv --summary-output experiments/runs/city_car_availability_grasp_segment_boundary_smoke_segment_summary.csv
```

## Validation

Observed checks after adding the construction profile and runner label:

```bash
python -m py_compile src/graph_optimization/grasp_vnd.py scripts/run_city_car_availability_smoke.py tests/test_grasp_vnd.py tests/test_city_car_availability_smoke.py
python -m unittest tests.test_grasp_vnd tests.test_city_car_availability_smoke
python -m json.tool experiments/protocols/city_car_availability_grasp_segment_boundary_smoke_v1.json
python -m unittest tests.test_grasp_vnd tests.test_city_car_availability_smoke tests.test_next_session_roadmap
python -m unittest discover -s tests
git diff --check
```

Observed results:

- syntax check: OK;
- focused GRASP and city-car availability smoke tests: 32 tests OK;
- protocol JSON validity: OK;
- focused GRASP, city-car availability smoke, and roadmap tests: 35 tests OK;
- full Python suite: 175 tests OK;
- whitespace check: OK.
