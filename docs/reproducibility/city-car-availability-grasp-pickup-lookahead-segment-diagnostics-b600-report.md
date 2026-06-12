# City-Car Availability GRASP Pickup-Lookahead Segment Diagnostics Report

Date: 2026-06-12

## Scope

This report documents a diagnostic rerun of `grasp_vnd` versus
`grasp_pickup_lookahead` using the route/segment fields added to
`scripts/run_city_car_availability_smoke.py`.

Evidence class: `diagnostic_evidence`.

This is not an SBPO 2025 reproduction result and it does not promote
`grasp_pickup_lookahead`. Euclidean instances remain excluded because the
original `EUC_2D`/`VECTOR` semantics are unresolved.

## Protocol

Machine-readable protocol:

```text
experiments/protocols/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_v1.json
```

The rerun uses the same six-instance exact-anchored b600 gate as the negative
confirmation:

- instances: `Mauritania10n`, `Colombia11n`, `Angola12n`, `Peru13n`,
  `Libia14n`, and `BrasilRJ14n`;
- scenarios: `all`, `even_primary_only`, and `last_city_primary_only`;
- algorithms: `grasp_vnd` and `grasp_pickup_lookahead`;
- 10 seeds per instance/scenario/algorithm;
- budget: 600 `solution_cost_calls`;
- exact DP enabled.

The segment-diagnostic summary is restricted to the three instances highlighted
by the confirmation failure pattern: `Colombia11n`, `Peru13n`, and
`BrasilRJ14n`.

## Outputs

- `experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600.csv`
- `experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600_summary.csv`
- `experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600_pairwise.csv`
- `experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600_pairwise_summary.csv`
- `experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600_target_pairwise.csv`
- `experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600_target_summary.csv`

Result shape:

- raw rows: 378;
- summary rows: 9;
- paired run rows: 180;
- paired by-instance rows: 18;
- paired summary rows: 3;
- target segment paired rows: 90;
- target segment summary rows: 9.

## Pairwise Check

The rerun preserves the negative confirmation signal. Positive delta gaps mean
`grasp_pickup_lookahead` is worse than historical `grasp_vnd`.

| Scenario | Lookahead better | Edge GRASP better | Tie | Mean delta gap |
| --- | ---: | ---: | ---: | ---: |
| `all` | 20 | 27 | 13 | 0.454 |
| `even_primary_only` | 19 | 29 | 12 | 1.722 |
| `last_city_primary_only` | 18 | 31 | 11 | 3.749 |

## Target Segment Diagnostics

The table below reports mean deltas as
`grasp_pickup_lookahead - grasp_vnd`. Positive gap deltas are worse for
lookahead. Negative segment-count deltas mean lookahead used fewer rental
segments on average.

| Scenario | Instance | Lookahead/edge/tie | Mean delta gap | Delta segments | Delta restricted starts | Segment-start differences | Return-signature differences |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `all` | `BrasilRJ14n` | 1/8/1 | 6.228 | -0.2 | 0.0 | 8 | 8 |
| `all` | `Colombia11n` | 3/3/4 | -0.110 | 0.0 | 0.0 | 6 | 6 |
| `all` | `Peru13n` | 1/9/0 | 3.409 | -0.2 | 0.0 | 10 | 10 |
| `even_primary_only` | `BrasilRJ14n` | 1/8/1 | 12.814 | -0.5 | 0.0 | 9 | 9 |
| `even_primary_only` | `Colombia11n` | 1/6/3 | 9.233 | -0.4 | 0.0 | 9 | 9 |
| `even_primary_only` | `Peru13n` | 4/6/0 | 5.856 | -0.2 | 0.0 | 10 | 10 |
| `last_city_primary_only` | `BrasilRJ14n` | 2/7/1 | 4.731 | -0.2 | 0.0 | 8 | 8 |
| `last_city_primary_only` | `Colombia11n` | 2/6/2 | 16.495 | -0.5 | 0.0 | 10 | 10 |
| `last_city_primary_only` | `Peru13n` | 1/9/0 | 3.465 | -0.2 | 0.0 | 10 | 10 |

## Interpretation

The diagnostic does not support the hypothesis that pickup lookahead fails by
starting more rental segments at restricted pickup cities. On the three target
instances, the mean delta in restricted segment starts is `0.0` for every
scenario.

The stronger signal is different: lookahead often uses fewer rental segments
and changes segment-start and segment-return signatures in most paired runs.
This is visible even under the `all` scenario, where there are no restricted
pickup cities. Therefore, the failure appears to be partly a route-construction
and fixed-route-DP alignment issue, not only an availability-restriction issue.

Treat this as a hypothesis for the next design cycle:

1. do not add another scalar availability penalty to the existing one-step
   lookahead score;
2. if a new construction is attempted, make it explicitly segment-boundary
   aware and register it as a separate algorithm label;
3. gate any new construction through the same six-instance exact-anchored
   protocol before considering full29 heuristic-only expansion.

## Commands

```bash
python scripts/run_city_car_availability_smoke.py --max-cities 14 --max-states 25000000 --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car data/instances/noneuclidean/Peru13n.car data/instances/noneuclidean/Libia14n.car data/instances/noneuclidean/BrasilRJ14n.car --scenarios all --scenario-config experiments/protocols/city_car_availability_dynamic_v1.json --heuristic grasp_vnd --heuristic grasp_pickup_lookahead --heuristic-runs 10 --heuristic-budget 600 --grasp-iterations 100 --grasp-rcl-size 2 --grasp-local-search-passes 1 --analysis-scope city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600 --output experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600.csv --summary-output experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600_summary.csv
python scripts/analyze_city_car_availability_pairwise.py --input experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600.csv --pair pickup_lookahead_vs_grasp:grasp_pickup_lookahead:grasp_vnd --protocol-label city_car_availability_grasp_pickup_lookahead_segment_diagnostics_v1_pairwise --budget-label b600 --evidence-label diagnostic_evidence --analysis-scope city_car_availability_grasp_pickup_lookahead_segment_diagnostics_pairwise_b600 --output experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600_pairwise.csv --instance-output experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600_pairwise_by_instance.csv --summary-output experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600_pairwise_summary.csv
python scripts/analyze_city_car_availability_segment_diagnostics.py --input experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600.csv --pair pickup_lookahead_vs_grasp:grasp_pickup_lookahead:grasp_vnd --instance Colombia11n --instance Peru13n --instance BrasilRJ14n --protocol-label city_car_availability_grasp_pickup_lookahead_segment_diagnostics_v1 --budget-label b600 --evidence-label diagnostic_evidence --analysis-scope city_car_availability_grasp_pickup_lookahead_segment_diagnostics_target_b600 --output experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600_target_pairwise.csv --summary-output experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600_target_summary.csv
```

## Validation

Observed checks after adding the analyzer and report:

```bash
python -m py_compile scripts/analyze_city_car_availability_segment_diagnostics.py tests/test_city_car_availability_segment_diagnostics.py
python -m unittest tests.test_city_car_availability_segment_diagnostics
python -m json.tool experiments/protocols/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_v1.json
python -m unittest tests.test_city_car_availability_segment_diagnostics tests.test_city_car_availability_smoke tests.test_next_session_roadmap
python -m unittest discover -s tests
git diff --check
```

Observed results:

- syntax check: OK;
- focused segment-diagnostics analyzer tests: 2 tests OK;
- protocol JSON validity: OK;
- focused segment diagnostics, smoke, and roadmap tests: 16 tests OK;
- full Python suite: 171 tests OK;
- whitespace check: OK.
