# Adaptive VND Equal-Budget Report

Date: 2026-06-12

## Scope

This report documents an equal-budget test of an adaptive VND neighborhood
ordering policy inside the GRASP+VND scaffold.

Evidence label: `new_heuristic_result`.

Analysis scope: `equal_budget_adaptive_vnd`.

Validation track: exact-known non-Euclidean instances up to 14 cities.

The Euclidean benchmark rows remain excluded because the original
`EUC_2D`/`VECTOR` semantics are unresolved.

## Implementation

`GRASPVNDConfig` now supports:

```text
adaptive_vnd_order: bool = False
```

The default VND order remains deterministic. When `adaptive_vnd_order=True`,
the VND loop moves a neighborhood to the front whenever that neighborhood
produces an improving solution. This is a move-to-front policy based on recent
improvements, not a scored or probabilistic adaptive scheme.

The hard-budget sweep accepts the explicit GRASP config suffix:

```text
label:iterations:rcl_size:local_search_passes:adaptive
```

Raw GRASP rows include `vnd_order_updates` and `final_vnd_neighborhoods` for
auditability.

## Hypothesis

Moving recently useful VND neighborhoods earlier may reduce wasted local-search
work after a restart while preserving the same representation, evaluator, and
hard `solution_cost` budget.

## Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label adaptive_vnd_equal_budget_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope equal_budget_adaptive_vnd \
  --budget-note hard_solution_cost_call_adaptive_vnd \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --grasp-config grasp_rcl2_lsp1_adaptvnd:100:2:1:adaptive \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/adaptive_vnd_equal_budget_v1_runs.csv \
  --instance-output experiments/runs/adaptive_vnd_equal_budget_v1_by_instance.csv \
  --summary-output experiments/runs/adaptive_vnd_equal_budget_v1_summary.csv
```

Pairwise analysis:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/adaptive_vnd_equal_budget_v1_runs.csv \
  --protocol-label adaptive_vnd_equal_budget_v1_pairwise \
  --analysis-scope equal_budget_adaptive_vnd_pairwise \
  --output experiments/runs/adaptive_vnd_equal_budget_v1_pairwise_runs.csv \
  --instance-output experiments/runs/adaptive_vnd_equal_budget_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/adaptive_vnd_equal_budget_v1_pairwise_summary.csv
```

## Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Instance-best count | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 7/17 | 20/170 | 14.662649% | 8.092567% | 16 | 0 |
| 600 | `grasp_rcl2_lsp1_adaptvnd` | 7/17 | 20/170 | 14.666255% | 7.532622% | 17 | 0 |
| 600 | `memetic_p50_lp1` | 1/17 | 1/170 | 20.108650% | 14.278814% | 1 | 0 |
| 1200 | `grasp_rcl2_lsp1` | 11/17 | 33/170 | 8.729245% | 1.911556% | 15 | 0 |
| 1200 | `grasp_rcl2_lsp1_adaptvnd` | 11/17 | 31/170 | 9.001365% | 2.581847% | 15 | 0 |
| 1200 | `memetic_p50_lp1` | 1/17 | 1/170 | 16.397883% | 8.836299% | 1 | 0 |

The instance-best count comes from
`experiments/runs/adaptive_vnd_equal_budget_v1_by_instance.csv`; ties are
counted for each configuration.

Adaptive-order audit:

| Config | Runs | Runs with order update | Mean order updates |
| --- | ---: | ---: | ---: |
| `grasp_rcl2_lsp1` | 340 | 0 | 0.000000 |
| `grasp_rcl2_lsp1_adaptvnd` | 340 | 224 | 1.138235 |

## Pairwise Control Comparison

Control baseline: `grasp_rcl2_lsp1`.

| Budget | Candidate | Control better | Candidate better | Ties | Control non-tie win rate | Sign-test p | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1_adaptvnd` | 12/170 | 12/170 | 146 | 0.500000 | 1.000000e+00 | -0.003606 pp |
| 600 | `memetic_p50_lp1` | 121/170 | 49/170 | 0 | 0.711765 | 3.253171e-08 | -5.446000 pp |
| 1200 | `grasp_rcl2_lsp1_adaptvnd` | 26/170 | 22/170 | 122 | 0.541667 | 6.654658e-01 | -0.272120 pp |
| 1200 | `memetic_p50_lp1` | 139/170 | 29/170 | 2 | 0.827381 | 1.997715e-18 | -7.668638 pp |

The mean gap delta is:

```text
control GRASP gap to exact - candidate gap to exact
```

Negative values favor the deterministic control.

## Interpretation

The simple move-to-front adaptive VND policy is effectively neutral at budget
600 and slightly worse at budget 1200. It does cause real order changes in the
raw runs, but those changes do not translate into a reliable quality gain under
this protocol.

The deterministic `grasp_rcl2_lsp1` remains the current equal-budget GRASP+VND
control. The next mechanism should be stronger than plain recent-improvement
promotion: candidates include performance-scored neighborhood selection, ALNS
destroy/repair, or ILS perturbations that alter route and segment structure
before fixed-route reoptimization.

## Limits

- This tests only a move-to-front adaptive order policy.
- It does not test weighted scoring, decay, bandit selection, or adaptive RCL.
- The work budget counts complete `solution_cost` calls only.
- The Euclidean benchmark rows remain excluded.
- Sign-test p-values are descriptive evidence for this finite local experiment,
  not proof of global algorithmic dominance.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_grasp_vnd tests.test_hard_budget_sweep
python scripts/run_hard_budget_sweep.py --instances data/instances/noneuclidean/Mauritania10n.car --runs 3 --budget 300 --protocol-label adaptive_vnd_smoke --evidence-label diagnostic_evidence --analysis-scope adaptive_vnd_smoke --budget-note hard_solution_cost_call_adaptive_vnd_smoke --grasp-config grasp_rcl2_lsp1:100:2:1 --grasp-config grasp_rcl2_lsp1_adaptvnd:100:2:1:adaptive --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/adaptive_vnd_smoke_runs.csv --instance-output experiments/runs/adaptive_vnd_smoke_by_instance.csv --summary-output experiments/runs/adaptive_vnd_smoke_summary.csv
python scripts/run_hard_budget_sweep.py --runs 10 --protocol-label adaptive_vnd_equal_budget_v1 --evidence-label new_heuristic_result --analysis-scope equal_budget_adaptive_vnd --budget-note hard_solution_cost_call_adaptive_vnd --budget 600 --budget 1200 --grasp-config grasp_rcl2_lsp1:100:2:1 --grasp-config grasp_rcl2_lsp1_adaptvnd:100:2:1:adaptive --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/adaptive_vnd_equal_budget_v1_runs.csv --instance-output experiments/runs/adaptive_vnd_equal_budget_v1_by_instance.csv --summary-output experiments/runs/adaptive_vnd_equal_budget_v1_summary.csv
python scripts/analyze_equal_budget_replication.py --input experiments/runs/adaptive_vnd_equal_budget_v1_runs.csv --protocol-label adaptive_vnd_equal_budget_v1_pairwise --analysis-scope equal_budget_adaptive_vnd_pairwise --output experiments/runs/adaptive_vnd_equal_budget_v1_pairwise_runs.csv --instance-output experiments/runs/adaptive_vnd_equal_budget_v1_pairwise_by_instance.csv --summary-output experiments/runs/adaptive_vnd_equal_budget_v1_pairwise_summary.csv
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- focused Python tests: 13 passed;
- full Python tests: 70 passed;
- Rust tests: 6 passed;
- smoke raw rows: 9;
- raw rows: 1020;
- by-instance rows: 102;
- summary rows: 6;
- paired run rows: 680;
- paired by-instance rows: 68;
- paired summary rows: 4;
- over-budget runs: 0.
