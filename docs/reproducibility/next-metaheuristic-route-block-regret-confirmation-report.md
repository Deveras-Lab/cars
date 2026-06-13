# Next Metaheuristic Route-Block Regret Confirmation Report

Date: 2026-06-12

## Scope

This report confirms the route-block/regret ILS candidate that was used as the
first operational proxy for the queued `mh_gvns_route_segment_order`
hypothesis.

Evidence class: `new_heuristic_result`.

Validation track: 17 exact-known non-Euclidean explicit-matrix instances up to
14 cities. Euclidean `EUC_2D`/`VECTOR` rows are excluded because paper-equivalent
conversion semantics remain unresolved.

Benchmark framing: original CaRS benchmark inspired by SBPO 2025. This is not
an original GLPK-environment reproduction, not a Euclidean result, and not
evidence that the local memetic implementation is the unavailable SBPO 2025
memetic code.

Protocol:

```text
experiments/protocols/next_metaheuristic_route_block_regret_confirm_v1.json
```

## Candidate

Candidate configuration:

```text
ils_candidate_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret
```

This uses the existing `route_block+regret` perturbation profile. It is a
route-block diversification proxy, not a complete GVNS implementation.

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
  --protocol-label next_metaheuristic_route_block_regret_confirm_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope next_metaheuristic_route_block_regret_confirmation \
  --budget-note hard_solution_cost_call_route_block_regret_confirmation \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --ils-config ils_candidate_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret \
  --output experiments/runs/next_metaheuristic_route_block_regret_confirm_v1_runs.csv \
  --instance-output experiments/runs/next_metaheuristic_route_block_regret_confirm_v1_by_instance.csv \
  --summary-output experiments/runs/next_metaheuristic_route_block_regret_confirm_v1_summary.csv
```

Pairwise analysis:

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py \
  --input experiments/runs/next_metaheuristic_route_block_regret_confirm_v1_runs.csv \
  --pair route_block_regret_vs_ils_p2_block_default:ils:ils_candidate_route_block_regret:ils:ils_p2_block_default \
  --pair route_block_regret_vs_grasp_rcl2_lsp1:ils:ils_candidate_route_block_regret:grasp_vnd:grasp_rcl2_lsp1 \
  --pair route_block_regret_vs_memetic_p50_lp1:ils:ils_candidate_route_block_regret:memetic:memetic_p50_lp1 \
  --protocol-label next_metaheuristic_route_block_regret_confirm_v1_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope next_metaheuristic_route_block_regret_confirmation_pairwise \
  --output experiments/runs/next_metaheuristic_route_block_regret_confirm_v1_pairwise_runs.csv \
  --instance-output experiments/runs/next_metaheuristic_route_block_regret_confirm_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/next_metaheuristic_route_block_regret_confirm_v1_pairwise_summary.csv
```

## Outputs

- `experiments/runs/next_metaheuristic_route_block_regret_confirm_v1_runs.csv`
- `experiments/runs/next_metaheuristic_route_block_regret_confirm_v1_by_instance.csv`
- `experiments/runs/next_metaheuristic_route_block_regret_confirm_v1_summary.csv`
- `experiments/runs/next_metaheuristic_route_block_regret_confirm_v1_pairwise_runs.csv`
- `experiments/runs/next_metaheuristic_route_block_regret_confirm_v1_pairwise_by_instance.csv`
- `experiments/runs/next_metaheuristic_route_block_regret_confirm_v1_pairwise_summary.csv`

Observed rows:

- raw runs: 1360;
- by-instance rows: 136;
- summary rows: 8;
- pairwise run rows: 1020;
- pairwise by-instance rows: 102;
- pairwise summary rows: 6.

All raw rows have status `ok`. No over-budget row was reported.

## Summary

| Budget | Config | Exact-best instances | Exact-match runs | Mean gap | Median gap | Mean evaluations |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 7/17 | 20/170 | 14.662649% | 8.092567% | 600.000000 |
| 600 | `ils_candidate_route_block_regret` | 9/17 | 38/170 | 6.366503% | 2.666667% | 596.188235 |
| 600 | `ils_p2_block_default` | 8/17 | 21/170 | 5.338782% | 2.398664% | 599.382353 |
| 600 | `memetic_p50_lp1` | 1/17 | 1/170 | 20.108650% | 14.278814% | 600.000000 |
| 1200 | `grasp_rcl2_lsp1` | 11/17 | 33/170 | 8.729245% | 1.911556% | 1200.000000 |
| 1200 | `ils_candidate_route_block_regret` | 12/17 | 58/170 | 4.206642% | 0.896287% | 1153.852941 |
| 1200 | `ils_p2_block_default` | 11/17 | 44/170 | 3.919104% | 1.159969% | 1140.882353 |
| 1200 | `memetic_p50_lp1` | 1/17 | 1/170 | 16.397883% | 8.836299% | 1200.000000 |

## Pairwise Results

Rows compare `ils_candidate_route_block_regret` as the first configuration.
Negative mean gap deltas favor the candidate.

| Budget | Control | Candidate better | Control better | Ties | Mean gap delta | Sign-test p |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 114 | 39 | 17 | -8.296146 pp | 1.016344e-09 |
| 600 | `ils_p2_block_default` | 72 | 70 | 28 | +1.027721 pp | 0.933161 |
| 600 | `memetic_p50_lp1` | 156 | 12 | 2 | -13.742147 pp | 4.083088e-33 |
| 1200 | `grasp_rcl2_lsp1` | 98 | 37 | 35 | -4.522603 pp | 1.502095e-07 |
| 1200 | `ils_p2_block_default` | 67 | 57 | 46 | +0.287539 pp | 0.419074 |
| 1200 | `memetic_p50_lp1` | 156 | 13 | 1 | -12.191241 pp | 2.672270e-32 |

## Interpretation

The route-block/regret proxy is a useful heuristic candidate, but it does not
replace `ils_p2_block_default`.

Supported:

- it is stronger than GRASP+VND by mean exact gap and paired direction at both
  budgets;
- it strongly dominates the local memetic comparator at both budgets;
- it reaches more run-level exact matches than `ils_p2_block_default` at both
  budgets.

Not supported:

- it has worse mean exact gap than `ils_p2_block_default` at both budgets;
- paired direction against `ils_p2_block_default` is close and not decisive;
- it is not a complete GVNS implementation.

Decision: keep `ils_p2_block_default` as the current hard-budget heuristic
control. Keep `ils_candidate_route_block_regret` in comparison tables as a
route-block diversification comparator, not as the promoted baseline.

## Validation

Focused validation before execution:

```bash
PYTHONPATH=src python -m unittest tests.test_baselines
PYTHONPATH=src python -m unittest tests.test_hard_budget_sweep
PYTHONPATH=src python -m unittest tests.test_ils
PYTHONPATH=src python -m unittest tests.test_grasp_vnd tests.test_memetic
```

Observed focused results:

- `tests.test_baselines`: 4 tests passed.
- `tests.test_hard_budget_sweep`: 24 tests passed before adding the GVNS
  profile test.
- `tests.test_ils`: 40 tests passed before adding the GVNS profile tests.
- `tests.test_grasp_vnd tests.test_memetic`: 22 tests passed.
- Final focused metaheuristic suite:
  `PYTHONPATH=src python -m unittest tests.test_ils tests.test_hard_budget_sweep tests.test_baselines tests.test_grasp_vnd tests.test_memetic`
  passed with 93 tests.
- Full Python suite:
  `PYTHONPATH=src python -m unittest discover -s tests` passed with 406 tests.
- Reproducibility hygiene:
  `python scripts/validate_reproducibility_hygiene.py --include-csv --json`
  returned `status=ok`, `error_count=0`.
- `git diff --check`: passed.

Rust tests were not required for this confirmation because no Rust code, parser
semantics, evaluator semantics, or exact-solver semantics were touched.

## Limits

- The result is local non-Euclidean benchmark evidence, not Euclidean
  reproduction.
- Equal hard caps do not mean equal consumed evaluations.
- The candidate is a route-block/regret proxy, not a full GVNS method.
- The local memetic comparator is not the unavailable original SBPO 2025
  implementation.
