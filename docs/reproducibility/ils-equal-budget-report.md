# ILS Equal-Budget Report

Date: 2026-06-12

## Scope

This report documents the first hard-budget Iterated Local Search protocol in
the Python CaRS research platform.

Evidence label: `new_heuristic_result`.

Analysis scope: `equal_budget_ils`.

Validation track: exact-known non-Euclidean instances up to 14 cities.

The Euclidean benchmark rows remain excluded because the original
`EUC_2D`/`VECTOR` semantics are unresolved.

## Hypothesis

The previous decay-tuning round did not find a robust VND-ordering improvement.
This protocol tests whether a simple improvement-only ILS, using random repaired
starts, random route/car/segment perturbations, and the shared local-search
module, can compete with the deterministic GRASP+VND equal-budget control.

## Implementation

The ILS scaffold now supports the same hard objective-evaluation budget used by
the GRASP+VND and memetic rows in `scripts/run_hard_budget_sweep.py`.

Implementation changes:

- `ILSConfig.max_evaluations` limits complete `solution_cost` calls.
- `ILSResult` records `iterations_completed` and `budget_exhausted`.
- `run_ils` passes the remaining objective-evaluation budget into each local
  search intensification step.
- `scripts/run_hard_budget_sweep.py` accepts ILS configurations with:

```text
--ils-config label:iterations:perturbation_strength:local_search_passes
```

## Smoke Command

```bash
python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car \
  --runs 3 \
  --budget 300 \
  --protocol-label ils_hard_budget_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_hard_budget_smoke \
  --budget-note hard_solution_cost_call_ils_smoke \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_i100_p2_lp1:100:2:1 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_hard_budget_smoke_runs.csv \
  --instance-output experiments/runs/ils_hard_budget_smoke_by_instance.csv \
  --summary-output experiments/runs/ils_hard_budget_smoke_summary.csv
```

The smoke run produced 9 raw rows, 3 by-instance rows, 3 summary rows, and zero
over-budget runs.

## Equal-Budget Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label ils_equal_budget_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope equal_budget_ils \
  --budget-note hard_solution_cost_call_ils \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_i100_p2_lp1:100:2:1 \
  --ils-config ils_i500_p2_lp1:500:2:1 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_equal_budget_v1_runs.csv \
  --instance-output experiments/runs/ils_equal_budget_v1_by_instance.csv \
  --summary-output experiments/runs/ils_equal_budget_v1_summary.csv
```

Pairwise analysis:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/ils_equal_budget_v1_runs.csv \
  --protocol-label ils_equal_budget_v1_pairwise \
  --analysis-scope equal_budget_ils_pairwise \
  --output experiments/runs/ils_equal_budget_v1_pairwise_runs.csv \
  --instance-output experiments/runs/ils_equal_budget_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_equal_budget_v1_pairwise_summary.csv
```

## Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Instance-best count | Mean evaluations | Budget-exhausted runs | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 7/17 | 20/170 | 14.662649% | 8.092567% | 17 | 600.000000 | 170/170 | 0 |
| 600 | `ils_i100_p2_lp1` | 1/17 | 1/170 | 39.311540% | 34.585290% | 1 | 592.317648 | 148/170 | 0 |
| 600 | `ils_i500_p2_lp1` | 1/17 | 1/170 | 39.247532% | 34.585290% | 1 | 600.000000 | 170/170 | 0 |
| 600 | `memetic_p50_lp1` | 1/17 | 1/170 | 20.108650% | 14.278814% | 1 | 600.000000 | 170/170 | 0 |
| 1200 | `grasp_rcl2_lsp1` | 11/17 | 33/170 | 8.729245% | 1.911556% | 17 | 1200.000000 | 170/170 | 0 |
| 1200 | `ils_i100_p2_lp1` | 1/17 | 2/170 | 33.812003% | 30.505963% | 1 | 862.382353 | 33/170 | 0 |
| 1200 | `ils_i500_p2_lp1` | 1/17 | 5/170 | 30.440609% | 28.461168% | 1 | 1200.000000 | 170/170 | 0 |
| 1200 | `memetic_p50_lp1` | 1/17 | 1/170 | 16.397883% | 8.836299% | 1 | 1200.000000 | 170/170 | 0 |

The instance-best count comes from
`experiments/runs/ils_equal_budget_v1_by_instance.csv`; ties are counted for
each configuration.

## Pairwise Control Comparison

Control baseline: `grasp_rcl2_lsp1`.

| Budget | Candidate | Control better | Candidate better | Ties | Control non-tie win rate | Sign-test p | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `ils_i100_p2_lp1` | 143/170 | 24/170 | 3 | 0.856287 | 8.051239e-22 | -24.648891 pp |
| 600 | `ils_i500_p2_lp1` | 143/170 | 24/170 | 3 | 0.856287 | 8.051239e-22 | -24.584883 pp |
| 600 | `memetic_p50_lp1` | 121/170 | 49/170 | 0 | 0.711765 | 3.253171e-08 | -5.446000 pp |
| 1200 | `ils_i100_p2_lp1` | 156/170 | 12/170 | 2 | 0.928571 | 4.083088e-33 | -25.082758 pp |
| 1200 | `ils_i500_p2_lp1` | 144/170 | 20/170 | 6 | 0.878049 | 2.411808e-24 | -21.711364 pp |
| 1200 | `memetic_p50_lp1` | 139/170 | 29/170 | 2 | 0.827381 | 1.997715e-18 | -7.668638 pp |

The mean gap delta is:

```text
control GRASP gap to exact - candidate gap to exact
```

Negative values favor the control.

## ILS Budget Diagnostics

| Budget | ILS config | Mean completed iterations | Mean accepted moves | Mean best updates | Budget-exhausted runs |
| ---: | --- | ---: | ---: | ---: | ---: |
| 600 | `ils_i100_p2_lp1` | 76.335 | 11.200 | 11.200 | 148/170 |
| 600 | `ils_i500_p2_lp1` | 77.694 | 11.241 | 11.241 | 170/170 |
| 1200 | `ils_i100_p2_lp1` | 96.876 | 12.194 | 12.194 | 33/170 |
| 1200 | `ils_i500_p2_lp1` | 131.935 | 13.606 | 13.606 | 170/170 |

The short ILS configuration does not always consume the 1200-evaluation budget,
so `ils_i500_p2_lp1` is the fairer budget-filling diagnostic at that budget.
Both ILS variants remain substantially worse than the deterministic GRASP+VND
control.

## Interpretation

This is negative evidence for the current random-start, improvement-only ILS
design. It validates the ILS budget plumbing and result schema, but the tested
algorithm should not become a competitive baseline.

The main issue is structural: the ILS starts from random repaired tours and then
relies on local improvement. GRASP+VND starts from a car-aware construction and
uses fixed-route reoptimization, which gives it a much stronger initial
solution distribution under the same objective-evaluation budgets.

Recommended next ILS directions:

- initialize ILS from GRASP+VND or fixed-route-DP-improved starts;
- add fixed-route car/segment reoptimization after perturbations;
- test acceptance rules that allow controlled worsening moves;
- perturb larger route/segment regions instead of only small random moves;
- consider moving to ALNS destroy/repair if ILS remains dominated.

## Limits

- Only two ILS iteration caps were tested: 100 and 500.
- Perturbation strength was fixed at 2.
- Local search used one pass in this equal-budget protocol.
- The work budget counts complete `solution_cost` calls only.
- The Euclidean benchmark rows remain excluded.
- Sign-test p-values are descriptive evidence for this finite local experiment,
  not proof of global algorithmic dominance.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_ils tests.test_hard_budget_sweep
python scripts/run_hard_budget_sweep.py --instances data/instances/noneuclidean/Mauritania10n.car --runs 3 --budget 300 --protocol-label ils_hard_budget_smoke --evidence-label diagnostic_evidence --analysis-scope ils_hard_budget_smoke --budget-note hard_solution_cost_call_ils_smoke --grasp-config grasp_rcl2_lsp1:100:2:1 --ils-config ils_i100_p2_lp1:100:2:1 --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/ils_hard_budget_smoke_runs.csv --instance-output experiments/runs/ils_hard_budget_smoke_by_instance.csv --summary-output experiments/runs/ils_hard_budget_smoke_summary.csv
python scripts/run_hard_budget_sweep.py --runs 10 --protocol-label ils_equal_budget_v1 --evidence-label new_heuristic_result --analysis-scope equal_budget_ils --budget-note hard_solution_cost_call_ils --budget 600 --budget 1200 --grasp-config grasp_rcl2_lsp1:100:2:1 --ils-config ils_i100_p2_lp1:100:2:1 --ils-config ils_i500_p2_lp1:500:2:1 --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/ils_equal_budget_v1_runs.csv --instance-output experiments/runs/ils_equal_budget_v1_by_instance.csv --summary-output experiments/runs/ils_equal_budget_v1_summary.csv
python scripts/analyze_equal_budget_replication.py --input experiments/runs/ils_equal_budget_v1_runs.csv --protocol-label ils_equal_budget_v1_pairwise --analysis-scope equal_budget_ils_pairwise --output experiments/runs/ils_equal_budget_v1_pairwise_runs.csv --instance-output experiments/runs/ils_equal_budget_v1_pairwise_by_instance.csv --summary-output experiments/runs/ils_equal_budget_v1_pairwise_summary.csv
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- focused Python tests: 12 passed;
- smoke rows: 9 raw, 3 by-instance, 3 summary;
- equal-budget rows: 1360 raw, 136 by-instance, 8 summary;
- paired rows: 1020 paired run rows, 102 paired by-instance rows, 6 paired summary rows;
- over-budget runs: 0;
- full Python tests: 77 passed;
- Rust tests: 6 passed.
