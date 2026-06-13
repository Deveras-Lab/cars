# GVNS Route-Segment Order Confirmation Report

Date: 2026-06-12

## Scope

This report confirms the `mh_gvns_route_segment_order` local-search
neighborhood-order profile on the current exact-known non-Euclidean benchmark
track.

Evidence class: `new_heuristic_result`.

Validation track: 17 exact-known non-Euclidean explicit-matrix instances up to
14 cities. Euclidean `EUC_2D`/`VECTOR` rows are excluded because
paper-equivalent conversion semantics remain unresolved.

Benchmark framing: original CaRS benchmark inspired by SBPO 2025. This is not
an original GLPK-environment reproduction, not a Euclidean result, and not
evidence that the local memetic implementation is the unavailable SBPO 2025
memetic code.

Protocol:

```text
experiments/protocols/gvns_route_segment_order_confirm_v1.json
```

## Candidate

Candidate configuration:

```text
ils_gvns_route_segment_order:100:2:1:greedy:2:gvns_route_segment_order:improvement:block_reinsert
```

Neighborhood order:

```text
swap > two_opt > relocate > fixed_route_reopt > segment_reassign
```

The candidate keeps the same `block_reinsert` perturbation as
`ils_p2_block_default`, so this confirmation isolates the effect of the
route-first local-search order. It is a neighborhood-order profile inside ILS,
not a full standalone GVNS implementation.

Controls:

- `ils_p2_block_default`
- `grasp_rcl2_lsp1`
- `memetic_p50_lp1`

## Commands

Confirmation:

```bash
PYTHONPATH=src python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --budget 600 \
  --budget 1200 \
  --max-cities 14 \
  --seed-base 20260612 \
  --exact-source experiments/runs/rust_exact_noneuclidean_upto14.csv \
  --protocol-label gvns_route_segment_order_confirm_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope gvns_route_segment_order_confirmation \
  --budget-note hard_solution_cost_call_gvns_route_segment_order_confirmation \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --ils-config ils_gvns_route_segment_order:100:2:1:greedy:2:gvns_route_segment_order:improvement:block_reinsert \
  --output experiments/runs/gvns_route_segment_order_confirm_v1_runs.csv \
  --instance-output experiments/runs/gvns_route_segment_order_confirm_v1_by_instance.csv \
  --summary-output experiments/runs/gvns_route_segment_order_confirm_v1_summary.csv
```

Pairwise analysis:

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py \
  --input experiments/runs/gvns_route_segment_order_confirm_v1_runs.csv \
  --pair gvns_route_segment_order_vs_ils_p2_block_default:ils:ils_gvns_route_segment_order:ils:ils_p2_block_default \
  --pair gvns_route_segment_order_vs_grasp_rcl2_lsp1:ils:ils_gvns_route_segment_order:grasp_vnd:grasp_rcl2_lsp1 \
  --pair gvns_route_segment_order_vs_memetic_p50_lp1:ils:ils_gvns_route_segment_order:memetic:memetic_p50_lp1 \
  --protocol-label gvns_route_segment_order_confirm_v1_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope gvns_route_segment_order_confirmation_pairwise \
  --output experiments/runs/gvns_route_segment_order_confirm_v1_pairwise_runs.csv \
  --instance-output experiments/runs/gvns_route_segment_order_confirm_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/gvns_route_segment_order_confirm_v1_pairwise_summary.csv
```

## Outputs

- `experiments/runs/gvns_route_segment_order_confirm_v1_runs.csv`
- `experiments/runs/gvns_route_segment_order_confirm_v1_by_instance.csv`
- `experiments/runs/gvns_route_segment_order_confirm_v1_summary.csv`
- `experiments/runs/gvns_route_segment_order_confirm_v1_pairwise_runs.csv`
- `experiments/runs/gvns_route_segment_order_confirm_v1_pairwise_by_instance.csv`
- `experiments/runs/gvns_route_segment_order_confirm_v1_pairwise_summary.csv`

Observed rows:

- raw runs: 1360;
- by-instance rows: 136;
- summary rows: 8;
- pairwise run rows: 1020;
- pairwise by-instance rows: 102;
- pairwise summary rows: 6.

All raw rows have status `ok`. No over-budget row was reported after the
local-search budget accounting fix for late fixed-route reoptimization.

## Summary

| Budget | Config | Exact-best instances | Exact-match runs | Mean gap | Median gap | Mean evaluations | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 7/17 | 20/170 | 14.662649% | 8.092567% | 600.000000 | 0 |
| 600 | `ils_gvns_route_segment_order` | 8/17 | 21/170 | 6.415667% | 2.037405% | 600.000000 | 0 |
| 600 | `ils_p2_block_default` | 8/17 | 21/170 | 5.338782% | 2.398664% | 599.382353 | 0 |
| 600 | `memetic_p50_lp1` | 1/17 | 1/170 | 20.108650% | 14.278814% | 600.000000 | 0 |
| 1200 | `grasp_rcl2_lsp1` | 11/17 | 33/170 | 8.729245% | 1.911556% | 1200.000000 | 0 |
| 1200 | `ils_gvns_route_segment_order` | 10/17 | 43/170 | 4.578826% | 1.197605% | 1161.594118 | 0 |
| 1200 | `ils_p2_block_default` | 11/17 | 44/170 | 3.919104% | 1.159969% | 1140.882353 | 0 |
| 1200 | `memetic_p50_lp1` | 1/17 | 1/170 | 16.397883% | 8.836299% | 1200.000000 | 0 |

## Pairwise Results

Rows compare `ils_gvns_route_segment_order` as the first configuration.
Negative mean gap deltas favor the candidate.

| Budget | Control | Candidate better | Control better | Ties | Mean gap delta | Sign-test p |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 110 | 47 | 13 | -8.246982 pp | 5.342154e-07 |
| 600 | `ils_p2_block_default` | 46 | 58 | 66 | +1.076885 pp | 0.280690 |
| 600 | `memetic_p50_lp1` | 160 | 9 | 1 | -13.692982 pp | 7.061256e-37 |
| 1200 | `grasp_rcl2_lsp1` | 94 | 47 | 29 | -4.150419 pp | 9.334490e-05 |
| 1200 | `ils_p2_block_default` | 44 | 43 | 83 | +0.659723 pp | 1.000000 |
| 1200 | `memetic_p50_lp1` | 160 | 8 | 2 | -11.819057 pp | 7.472092e-38 |

## Interpretation

The route-segment neighborhood order is useful as a comparator, but it does not
replace the current hard-budget heuristic control.

Supported:

- it is much stronger than GRASP+VND by mean gap and paired direction at both
  budgets;
- it strongly dominates the local memetic comparator at both budgets;
- it reaches similar exact-match frequency to `ils_p2_block_default`.

Not supported:

- it has worse mean exact gap than `ils_p2_block_default` at both budgets;
- paired direction against `ils_p2_block_default` is not decisive;
- it has fewer exact-best instances and fewer run-level exact matches than
  `ils_p2_block_default` at budget 1200;
- it is not a full GVNS implementation.

Decision: keep `ils_p2_block_default` as the current hard-budget heuristic
control on the exact-known non-Euclidean track. Keep
`ils_gvns_route_segment_order` as a route-first neighborhood-order comparator.

## Budget Accounting Fix

The first confirmation attempt exposed six over-budget rows for the candidate.
The cause was stale budget reservation for expensive fixed-route
reoptimization when `fixed_route_reopt` appeared after many route moves in the
same local-search pass.

The local-search candidate generator now asks for the fixed-route budget lazily
when each expensive candidate is generated. A regression test with the
previously failing `Mauritania10n`, seed `20260618`, budget 600 case confirms
that the run stops at the configured budget.

## Validation

Focused validation before rerunning confirmation:

```bash
python -m py_compile src/graph_optimization/local_search.py tests/test_ils.py
PYTHONPATH=src python -m unittest tests.test_local_search tests.test_ils
```

Observed focused results:

- syntax check: OK;
- focused local-search and ILS tests: 58 tests passed;
- six previously over-budget cases now stop at exactly their configured budget.

Confirmation validation:

```text
raw rows: 1360
by-instance rows: 136
summary rows: 8
pairwise run rows: 1020
pairwise by-instance rows: 102
pairwise summary rows: 6
raw over-budget rows: 0
raw statuses: ok
max evaluation delta: 0
```

Final closeout validation is recorded in the commit that adds this report and
the associated protocol.

## Limits

- Only exact-known non-Euclidean instances up to 14 cities are included.
- Euclidean rows remain diagnostic and excluded.
- The local memetic comparator is not the unavailable original SBPO 2025
  implementation.
- Equal hard caps do not imply equal consumed evaluations.
- This confirms a neighborhood-order profile, not a general GVNS algorithm.
