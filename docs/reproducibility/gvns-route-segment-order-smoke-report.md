# GVNS Route-Segment Order Smoke Report

Date: 2026-06-12

## Scope

This report documents the first executable smoke for the actual
`mh_gvns_route_segment_order` neighborhood-order hypothesis.

Evidence class: `diagnostic_evidence`.

Validation track: three exact-known non-Euclidean explicit-matrix instances.
Euclidean `EUC_2D`/`VECTOR` rows are excluded because paper-equivalent
conversion semantics remain unresolved.

Benchmark framing: original CaRS benchmark inspired by SBPO 2025. This is not
an original GLPK-environment reproduction, not a Euclidean result, and not
evidence that the local memetic implementation is the unavailable SBPO 2025
memetic code.

Protocol:

```text
experiments/protocols/gvns_route_segment_order_smoke_v1.json
```

## Implementation

The new profile is exposed through `ils_neighborhoods_for_profile` and through
the seventh field of `--ils-config` in `scripts/run_hard_budget_sweep.py`.

Profile:

```text
gvns_route_segment_order = swap > two_opt > relocate > fixed_route_reopt > segment_reassign
```

The candidate keeps the same `block_reinsert` perturbation as
`ils_p2_block_default`, so the smoke isolates the local-search neighborhood
ordering effect.

Candidate configuration:

```text
ils_gvns_route_segment_order:100:2:1:greedy:2:gvns_route_segment_order:improvement:block_reinsert
```

## Commands

Smoke:

```bash
PYTHONPATH=src python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car \
  --runs 3 \
  --budget 600 \
  --seed-base 20260612 \
  --exact-source experiments/runs/rust_exact_noneuclidean_upto14.csv \
  --protocol-label gvns_route_segment_order_smoke_v1 \
  --evidence-label diagnostic_evidence \
  --analysis-scope gvns_route_segment_order_smoke \
  --budget-note hard_solution_cost_call_gvns_route_segment_order_smoke \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --ils-config ils_gvns_route_segment_order:100:2:1:greedy:2:gvns_route_segment_order:improvement:block_reinsert \
  --output experiments/runs/gvns_route_segment_order_smoke_v1_runs.csv \
  --instance-output experiments/runs/gvns_route_segment_order_smoke_v1_by_instance.csv \
  --summary-output experiments/runs/gvns_route_segment_order_smoke_v1_summary.csv
```

Pairwise analysis:

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py \
  --input experiments/runs/gvns_route_segment_order_smoke_v1_runs.csv \
  --pair gvns_route_segment_order_vs_ils_p2_block_default:ils:ils_gvns_route_segment_order:ils:ils_p2_block_default \
  --pair gvns_route_segment_order_vs_grasp_rcl2_lsp1:ils:ils_gvns_route_segment_order:grasp_vnd:grasp_rcl2_lsp1 \
  --pair gvns_route_segment_order_vs_memetic_p50_lp1:ils:ils_gvns_route_segment_order:memetic:memetic_p50_lp1 \
  --protocol-label gvns_route_segment_order_smoke_v1_pairwise \
  --evidence-label diagnostic_evidence \
  --analysis-scope gvns_route_segment_order_smoke_pairwise \
  --output experiments/runs/gvns_route_segment_order_smoke_v1_pairwise_runs.csv \
  --instance-output experiments/runs/gvns_route_segment_order_smoke_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/gvns_route_segment_order_smoke_v1_pairwise_summary.csv
```

## Outputs

- `experiments/runs/gvns_route_segment_order_smoke_v1_runs.csv`
- `experiments/runs/gvns_route_segment_order_smoke_v1_by_instance.csv`
- `experiments/runs/gvns_route_segment_order_smoke_v1_summary.csv`
- `experiments/runs/gvns_route_segment_order_smoke_v1_pairwise_runs.csv`
- `experiments/runs/gvns_route_segment_order_smoke_v1_pairwise_by_instance.csv`
- `experiments/runs/gvns_route_segment_order_smoke_v1_pairwise_summary.csv`

Observed rows:

- raw runs: 36;
- by-instance rows: 12;
- summary rows: 4;
- pairwise run rows: 27;
- pairwise by-instance rows: 9;
- pairwise summary rows: 3.

All raw rows have status `ok`. No over-budget row was reported.

## Summary

| Config | Exact-best instances | Exact-match runs | Mean gap | Median gap | Mean evaluations |
| --- | ---: | ---: | ---: | ---: | ---: |
| `grasp_rcl2_lsp1` | 3/3 | 4/9 | 6.813028% | 0.745156% | 600.000000 |
| `ils_gvns_route_segment_order` | 2/3 | 3/9 | 0.202793% | 0.156495% | 600.000000 |
| `ils_p2_block_default` | 2/3 | 3/9 | 0.272221% | 0.156495% | 600.000000 |
| `memetic_p50_lp1` | 0/3 | 0/9 | 5.943722% | 3.129657% | 600.000000 |

## Pairwise Results

Rows compare `ils_gvns_route_segment_order` as the first configuration.
Negative mean gap deltas favor the candidate.

| Control | Candidate better | Control better | Ties | Mean gap delta | Sign-test p |
| --- | ---: | ---: | ---: | ---: | ---: |
| `grasp_rcl2_lsp1` | 4 | 2 | 3 | -6.610235 pp | 0.687500 |
| `ils_p2_block_default` | 2 | 0 | 7 | -0.069429 pp | 0.500000 |
| `memetic_p50_lp1` | 9 | 0 | 0 | -5.740930 pp | 0.003906 |

## Interpretation

The smoke validates the new profile plumbing and gives a weak positive signal:
the candidate has lower mean exact gap than the default ILS control on this
three-instance smoke while keeping the same median gap and exact-match count.

This is not enough to promote the profile. The correct next step is a
17-instance non-Euclidean confirmation with budgets 600 and 1200, using the
same controls and exact source.

## Validation

Implementation validation:

```bash
PYTHONPATH=src python -m unittest tests.test_ils
PYTHONPATH=src python -m unittest tests.test_hard_budget_sweep
python -m py_compile src/graph_optimization/ils.py scripts/run_hard_budget_sweep.py tests/test_ils.py tests/test_hard_budget_sweep.py
```

Observed focused results:

- `tests.test_ils`: 42 tests passed.
- `tests.test_hard_budget_sweep`: 25 tests passed.
- Python compile check: passed.
- Final focused metaheuristic suite:
  `PYTHONPATH=src python -m unittest tests.test_ils tests.test_hard_budget_sweep tests.test_baselines tests.test_grasp_vnd tests.test_memetic`
  passed with 93 tests.
- Full Python suite:
  `PYTHONPATH=src python -m unittest discover -s tests` passed with 406 tests.
- Reproducibility hygiene:
  `python scripts/validate_reproducibility_hygiene.py --include-csv --json`
  returned `status=ok`, `error_count=0`.
- `git diff --check`: passed.

Rust tests were not required for this smoke because no Rust code, parser
semantics, evaluator semantics, or exact-solver semantics were touched.

## Limits

- Smoke scale: 3 instances and 3 runs per instance.
- No Euclidean rows were used.
- The profile is a neighborhood-order test, not a full standalone GVNS
  implementation.
- Baseline replacement remains unproven.
