# GRASP Variant Equal-Budget V1 Report

Date: 2026-06-12

## Scope

This report documents an equal-budget GRASP+VND variant experiment derived from
`equal_budget_replication_v1`.

Evidence label: `new_heuristic_result`.

Analysis scope: `equal_budget_grasp_variant`.

Validation track: exact-known non-Euclidean instances up to 14 cities.

The Euclidean benchmark rows remain excluded because the original
`EUC_2D`/`VECTOR` semantics are unresolved.

## Protocol

The protocol is stored in:

```text
docs/reproducibility/grasp-variant-equal-budget-protocol.md
```

Tested hypotheses:

- larger RCL (`rcl_size=3`) may improve construction diversity;
- an extra local-search pass may improve intensification;
- the previous `grasp_rcl2_lsp1` setting remains the control baseline.

## Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label grasp_variant_equal_budget_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope equal_budget_grasp_variant \
  --budget-note hard_solution_cost_call_grasp_variant \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --grasp-config grasp_rcl3_lsp1:100:3:1 \
  --grasp-config grasp_rcl2_lsp2:100:2:2 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/grasp_variant_equal_budget_v1_runs.csv \
  --instance-output experiments/runs/grasp_variant_equal_budget_v1_by_instance.csv \
  --summary-output experiments/runs/grasp_variant_equal_budget_v1_summary.csv
```

Pairwise analysis command:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/grasp_variant_equal_budget_v1_runs.csv \
  --protocol-label grasp_variant_equal_budget_v1_pairwise \
  --analysis-scope equal_budget_grasp_variant_pairwise \
  --output experiments/runs/grasp_variant_equal_budget_v1_pairwise_runs.csv \
  --instance-output experiments/runs/grasp_variant_equal_budget_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/grasp_variant_equal_budget_v1_pairwise_summary.csv
```

## Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Instance-best count | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 7/17 | 20/170 | 14.662649% | 8.092567% | 11 | 0 |
| 600 | `grasp_rcl2_lsp2` | 7/17 | 19/170 | 14.833072% | 8.092567% | 11 | 0 |
| 600 | `grasp_rcl3_lsp1` | 4/17 | 10/170 | 15.551056% | 9.654002% | 9 | 0 |
| 600 | `memetic_p50_lp1` | 1/17 | 1/170 | 20.108650% | 14.278814% | 1 | 0 |
| 1200 | `grasp_rcl2_lsp1` | 11/17 | 33/170 | 8.729245% | 1.911556% | 15 | 0 |
| 1200 | `grasp_rcl2_lsp2` | 10/17 | 30/170 | 8.926505% | 2.161064% | 14 | 0 |
| 1200 | `grasp_rcl3_lsp1` | 8/17 | 26/170 | 9.172483% | 3.298285% | 10 | 0 |
| 1200 | `memetic_p50_lp1` | 1/17 | 1/170 | 16.397883% | 8.836299% | 1 | 0 |

The instance-best count comes from
`experiments/runs/grasp_variant_equal_budget_v1_by_instance.csv`; ties are
counted for each configuration.

## Pairwise Control Comparison

Control baseline: `grasp_rcl2_lsp1`.

In the table below, `control better` means `grasp_rcl2_lsp1` has lower cost
than the candidate in the paired run. The sign test is a two-sided exact sign
test over non-tied paired runs.

| Budget | Candidate | Control better | Candidate better | Ties | Control non-tie win rate | Sign-test p | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp2` | 22/170 | 10/170 | 138 | 0.687500 | 5.010246e-02 | -0.170423 pp |
| 600 | `grasp_rcl3_lsp1` | 88/170 | 70/170 | 12 | 0.556962 | 1.760442e-01 | -0.888407 pp |
| 600 | `memetic_p50_lp1` | 121/170 | 49/170 | 0 | 0.711765 | 3.253171e-08 | -5.446000 pp |
| 1200 | `grasp_rcl2_lsp2` | 26/170 | 9/170 | 135 | 0.742857 | 5.988121e-03 | -0.197260 pp |
| 1200 | `grasp_rcl3_lsp1` | 76/170 | 62/170 | 32 | 0.550725 | 2.683900e-01 | -0.443238 pp |
| 1200 | `memetic_p50_lp1` | 139/170 | 29/170 | 2 | 0.827381 | 1.997715e-18 | -7.668638 pp |

The mean gap delta is:

```text
control GRASP gap to exact - candidate gap to exact
```

Negative values favor the control.

## Interpretation

Neither tested GRASP+VND variant improves on `grasp_rcl2_lsp1` under these
hard budgets. The extra local-search pass is very close to the control and
produces many exact ties, but its mean gap and exact-run count are slightly
worse at both budgets. The larger RCL size also does not improve the control
in this protocol.

The result supports keeping `grasp_rcl2_lsp1` as the current equal-budget
control on the validated non-Euclidean track. It does not rule out other GRASP
variants, adaptive RCL choices, different neighborhood orderings, or higher
budgets.

The memetic population-50 reference remains behind all tested GRASP+VND
settings in this experiment.

## Limits

- This is a small parameter-neighborhood test, not full hyperparameter tuning.
- Only two GRASP changes are tested.
- The budget counts complete `solution_cost` calls only.
- The Euclidean benchmark rows remain excluded.
- The sign-test p-values are descriptive evidence for this finite local
  experiment, not a proof of general dominance.

## Next Step

The next algorithmic extension should change the search mechanism, not only
these two GRASP parameters. Good candidates are adaptive RCL sizing, randomized
neighborhood order inside VND, or an ALNS/ILS variant using fixed-route
reoptimization as intensification.

## Validation

Commands run before report finalization:

```bash
python scripts/run_hard_budget_sweep.py --runs 10 --protocol-label grasp_variant_equal_budget_v1 --evidence-label new_heuristic_result --analysis-scope equal_budget_grasp_variant --budget-note hard_solution_cost_call_grasp_variant --budget 600 --budget 1200 --grasp-config grasp_rcl2_lsp1:100:2:1 --grasp-config grasp_rcl3_lsp1:100:3:1 --grasp-config grasp_rcl2_lsp2:100:2:2 --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/grasp_variant_equal_budget_v1_runs.csv --instance-output experiments/runs/grasp_variant_equal_budget_v1_by_instance.csv --summary-output experiments/runs/grasp_variant_equal_budget_v1_summary.csv
python scripts/analyze_equal_budget_replication.py --input experiments/runs/grasp_variant_equal_budget_v1_runs.csv --protocol-label grasp_variant_equal_budget_v1_pairwise --analysis-scope equal_budget_grasp_variant_pairwise --output experiments/runs/grasp_variant_equal_budget_v1_pairwise_runs.csv --instance-output experiments/runs/grasp_variant_equal_budget_v1_pairwise_by_instance.csv --summary-output experiments/runs/grasp_variant_equal_budget_v1_pairwise_summary.csv
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- raw rows: 1360;
- by-instance rows: 136;
- summary rows: 8;
- paired run rows: 1020;
- paired by-instance rows: 102;
- paired summary rows: 6;
- over-budget runs: 0;
- full Python unit suite: 64 passed;
- Rust unit suite: 6 passed.
