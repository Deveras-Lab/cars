# Randomized VND Equal-Budget Report

Date: 2026-06-12

## Scope

This report documents an equal-budget test of randomized VND neighborhood order
inside the GRASP+VND scaffold.

Evidence label: `new_heuristic_result`.

Analysis scope: `equal_budget_randomized_vnd`.

Validation track: exact-known non-Euclidean instances up to 14 cities.

The Euclidean benchmark rows remain excluded because the original
`EUC_2D`/`VECTOR` semantics are unresolved.

## Implementation

`GRASPVNDConfig` now supports:

```text
randomize_vnd_order: bool = False
```

When enabled, the VND neighborhood order is shuffled with the same seeded RNG
used by the GRASP run. The default remains deterministic, so prior configs keep
the same behavior unless the fifth GRASP config field is set:

```text
label:iterations:rcl_size:local_search_passes:true
```

## Hypothesis

Randomizing the VND neighborhood order may avoid deterministic local-search
bias and improve robustness under the same hard objective-evaluation budget.

## Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label randomized_vnd_equal_budget_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope equal_budget_randomized_vnd \
  --budget-note hard_solution_cost_call_randomized_vnd \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --grasp-config grasp_rcl2_lsp1_randvnd:100:2:1:true \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/randomized_vnd_equal_budget_v1_runs.csv \
  --instance-output experiments/runs/randomized_vnd_equal_budget_v1_by_instance.csv \
  --summary-output experiments/runs/randomized_vnd_equal_budget_v1_summary.csv
```

Pairwise analysis:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/randomized_vnd_equal_budget_v1_runs.csv \
  --protocol-label randomized_vnd_equal_budget_v1_pairwise \
  --analysis-scope equal_budget_randomized_vnd_pairwise \
  --output experiments/runs/randomized_vnd_equal_budget_v1_pairwise_runs.csv \
  --instance-output experiments/runs/randomized_vnd_equal_budget_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/randomized_vnd_equal_budget_v1_pairwise_summary.csv
```

## Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Instance-best count | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 7/17 | 20/170 | 14.662649% | 8.092567% | 14 | 0 |
| 600 | `grasp_rcl2_lsp1_randvnd` | 6/17 | 14/170 | 17.309680% | 10.145078% | 10 | 0 |
| 600 | `memetic_p50_lp1` | 1/17 | 1/170 | 20.108650% | 14.278814% | 1 | 0 |
| 1200 | `grasp_rcl2_lsp1` | 11/17 | 33/170 | 8.729245% | 1.911556% | 14 | 0 |
| 1200 | `grasp_rcl2_lsp1_randvnd` | 9/17 | 27/170 | 9.575387% | 3.129657% | 12 | 0 |
| 1200 | `memetic_p50_lp1` | 1/17 | 1/170 | 16.397883% | 8.836299% | 1 | 0 |

The instance-best count comes from
`experiments/runs/randomized_vnd_equal_budget_v1_by_instance.csv`; ties are
counted for each configuration.

## Pairwise Control Comparison

Control baseline: `grasp_rcl2_lsp1`.

| Budget | Candidate | Control better | Candidate better | Ties | Control non-tie win rate | Sign-test p | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1_randvnd` | 73/170 | 40/170 | 57 | 0.646018 | 2.455811e-03 | -2.647031 pp |
| 600 | `memetic_p50_lp1` | 121/170 | 49/170 | 0 | 0.711765 | 3.253171e-08 | -5.446000 pp |
| 1200 | `grasp_rcl2_lsp1_randvnd` | 74/170 | 42/170 | 54 | 0.637931 | 3.806927e-03 | -0.846142 pp |
| 1200 | `memetic_p50_lp1` | 139/170 | 29/170 | 2 | 0.827381 | 1.997715e-18 | -7.668638 pp |

The mean gap delta is:

```text
control GRASP gap to exact - candidate gap to exact
```

Negative values favor the deterministic control.

## Interpretation

The randomized VND neighborhood order did not improve the current control.
Under both budgets, `grasp_rcl2_lsp1_randvnd` has worse mean and median gaps,
fewer exact-match runs, and fewer instance-best counts than deterministic
`grasp_rcl2_lsp1`.

This negative result is useful: the next mechanism change should not be plain
random VND order. More promising next directions are adaptive neighborhood
ordering based on recent improvements, ALNS destroy/repair operators, or an ILS
that perturbs route and segment structure before fixed-route reoptimization.

## Limits

- This tests randomizing the existing neighborhood order only.
- It does not test adaptive or performance-weighted neighborhood selection.
- The work budget counts complete `solution_cost` calls only.
- The Euclidean benchmark rows remain excluded.
- Sign-test p-values are descriptive evidence for this finite local experiment,
  not proof of global algorithmic dominance.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_grasp_vnd tests.test_hard_budget_sweep
python scripts/run_hard_budget_sweep.py --instances data/instances/noneuclidean/Mauritania10n.car --runs 3 --budget 300 --protocol-label randomized_vnd_smoke --evidence-label diagnostic_evidence --analysis-scope randomized_vnd_smoke --budget-note hard_solution_cost_call_randomized_vnd_smoke --grasp-config grasp_rcl2_lsp1:100:2:1 --grasp-config grasp_rcl2_lsp1_randvnd:100:2:1:true --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/randomized_vnd_smoke_runs.csv --instance-output experiments/runs/randomized_vnd_smoke_by_instance.csv --summary-output experiments/runs/randomized_vnd_smoke_summary.csv
python scripts/run_hard_budget_sweep.py --runs 10 --protocol-label randomized_vnd_equal_budget_v1 --evidence-label new_heuristic_result --analysis-scope equal_budget_randomized_vnd --budget-note hard_solution_cost_call_randomized_vnd --budget 600 --budget 1200 --grasp-config grasp_rcl2_lsp1:100:2:1 --grasp-config grasp_rcl2_lsp1_randvnd:100:2:1:true --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/randomized_vnd_equal_budget_v1_runs.csv --instance-output experiments/runs/randomized_vnd_equal_budget_v1_by_instance.csv --summary-output experiments/runs/randomized_vnd_equal_budget_v1_summary.csv
python scripts/analyze_equal_budget_replication.py --input experiments/runs/randomized_vnd_equal_budget_v1_runs.csv --protocol-label randomized_vnd_equal_budget_v1_pairwise --analysis-scope equal_budget_randomized_vnd_pairwise --output experiments/runs/randomized_vnd_equal_budget_v1_pairwise_runs.csv --instance-output experiments/runs/randomized_vnd_equal_budget_v1_pairwise_by_instance.csv --summary-output experiments/runs/randomized_vnd_equal_budget_v1_pairwise_summary.csv
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- focused Python tests: 9 passed;
- full Python tests: 66 passed;
- Rust tests: 6 passed;
- smoke raw rows: 9;
- raw rows: 1020;
- by-instance rows: 102;
- summary rows: 6;
- paired run rows: 680;
- paired by-instance rows: 68;
- paired summary rows: 4;
- over-budget runs: 0.
