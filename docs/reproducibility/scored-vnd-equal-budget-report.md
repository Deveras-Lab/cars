# Scored VND Equal-Budget Report

Date: 2026-06-12

## Scope

This report documents an equal-budget test of a score-and-decay VND
neighborhood ordering policy inside the GRASP+VND scaffold.

Evidence label: `new_heuristic_result`.

Analysis scope: `equal_budget_scored_vnd`.

Validation track: exact-known non-Euclidean instances up to 14 cities.

The Euclidean benchmark rows remain excluded because the original
`EUC_2D`/`VECTOR` semantics are unresolved.

## Implementation

`GRASPVNDConfig` now supports:

```text
scored_vnd_order: bool = False
vnd_score_decay: float = 0.75
```

The default VND order remains deterministic. When `scored_vnd_order=True`,
the VND loop maintains one score per neighborhood. At each neighborhood trial,
all scores are multiplied by `vnd_score_decay`; if the neighborhood improves
the solution, it receives a reward equal to improvement divided by objective
evaluations used by that local-search call. Neighborhoods are then ordered by
descending score with stable tie-breaking.

The hard-budget sweep accepts the explicit GRASP config suffix:

```text
label:iterations:rcl_size:local_search_passes:scored
```

Raw GRASP rows include `vnd_order_updates`, `final_vnd_neighborhoods`, and
`final_vnd_scores` for auditability.

## Hypothesis

A decayed score based on recent improvement per evaluation may avoid promoting
one lucky improving neighborhood too aggressively while still moving useful
neighborhoods earlier than in the static VND order.

## Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label scored_vnd_equal_budget_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope equal_budget_scored_vnd \
  --budget-note hard_solution_cost_call_scored_vnd \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --grasp-config grasp_rcl2_lsp1_scoredvnd:100:2:1:scored \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/scored_vnd_equal_budget_v1_runs.csv \
  --instance-output experiments/runs/scored_vnd_equal_budget_v1_by_instance.csv \
  --summary-output experiments/runs/scored_vnd_equal_budget_v1_summary.csv
```

Pairwise analysis:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/scored_vnd_equal_budget_v1_runs.csv \
  --protocol-label scored_vnd_equal_budget_v1_pairwise \
  --analysis-scope equal_budget_scored_vnd_pairwise \
  --output experiments/runs/scored_vnd_equal_budget_v1_pairwise_runs.csv \
  --instance-output experiments/runs/scored_vnd_equal_budget_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/scored_vnd_equal_budget_v1_pairwise_summary.csv
```

## Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Instance-best count | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 7/17 | 20/170 | 14.662649% | 8.092567% | 17 | 0 |
| 600 | `grasp_rcl2_lsp1_scoredvnd` | 7/17 | 20/170 | 14.691528% | 8.092567% | 17 | 0 |
| 600 | `memetic_p50_lp1` | 1/17 | 1/170 | 20.108650% | 14.278814% | 1 | 0 |
| 1200 | `grasp_rcl2_lsp1` | 11/17 | 33/170 | 8.729245% | 1.911556% | 15 | 0 |
| 1200 | `grasp_rcl2_lsp1_scoredvnd` | 12/17 | 33/170 | 8.698559% | 1.911556% | 16 | 0 |
| 1200 | `memetic_p50_lp1` | 1/17 | 1/170 | 16.397883% | 8.836299% | 1 | 0 |

The instance-best count comes from
`experiments/runs/scored_vnd_equal_budget_v1_by_instance.csv`; ties are counted
for each configuration.

Scored-order audit:

| Config | Runs | Runs with order update | Mean order updates |
| --- | ---: | ---: | ---: |
| `grasp_rcl2_lsp1` | 340 | 0 | 0.000000 |
| `grasp_rcl2_lsp1_scoredvnd` | 340 | 155 | 0.591176 |

## Pairwise Control Comparison

Control baseline: `grasp_rcl2_lsp1`.

| Budget | Candidate | Control better | Candidate better | Ties | Control non-tie win rate | Sign-test p | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1_scoredvnd` | 5/170 | 4/170 | 161 | 0.555556 | 1.000000e+00 | -0.028879 pp |
| 600 | `memetic_p50_lp1` | 121/170 | 49/170 | 0 | 0.711765 | 3.253171e-08 | -5.446000 pp |
| 1200 | `grasp_rcl2_lsp1_scoredvnd` | 5/170 | 11/170 | 154 | 0.312500 | 2.101135e-01 | 0.030686 pp |
| 1200 | `memetic_p50_lp1` | 139/170 | 29/170 | 2 | 0.827381 | 1.997715e-18 | -7.668638 pp |

The mean gap delta is:

```text
control GRASP gap to exact - candidate gap to exact
```

Positive values favor the scored VND candidate.

## Interpretation

The scored VND policy is mixed rather than decisive. At budget 600 it is
slightly worse than the deterministic control. At budget 1200 it is slightly
better in mean gap and exact-best instance count, but the paired comparison has
many ties and does not provide strong evidence of dominance.

The deterministic `grasp_rcl2_lsp1` remains the current equal-budget control.
Unlike plain random order and move-to-front adaptive order, the scored policy
does show a small positive signal at the larger budget, so the next focused
experiment should tune the scoring rule rather than accept this default as the
new baseline. Candidate tuning dimensions: decay value, reward normalization,
penalty for non-improvement, and neighborhood-specific warm-start priors.

## Limits

- This tests only one score decay value: `0.75`.
- It does not test penalties for failed neighborhoods or multi-armed-bandit
  selection.
- The work budget counts complete `solution_cost` calls only.
- The Euclidean benchmark rows remain excluded.
- Sign-test p-values are descriptive evidence for this finite local experiment,
  not proof of global algorithmic dominance.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_grasp_vnd tests.test_hard_budget_sweep
python scripts/run_hard_budget_sweep.py --instances data/instances/noneuclidean/Mauritania10n.car --runs 3 --budget 300 --protocol-label scored_vnd_smoke --evidence-label diagnostic_evidence --analysis-scope scored_vnd_smoke --budget-note hard_solution_cost_call_scored_vnd_smoke --grasp-config grasp_rcl2_lsp1:100:2:1 --grasp-config grasp_rcl2_lsp1_scoredvnd:100:2:1:scored --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/scored_vnd_smoke_runs.csv --instance-output experiments/runs/scored_vnd_smoke_by_instance.csv --summary-output experiments/runs/scored_vnd_smoke_summary.csv
python scripts/run_hard_budget_sweep.py --runs 10 --protocol-label scored_vnd_equal_budget_v1 --evidence-label new_heuristic_result --analysis-scope equal_budget_scored_vnd --budget-note hard_solution_cost_call_scored_vnd --budget 600 --budget 1200 --grasp-config grasp_rcl2_lsp1:100:2:1 --grasp-config grasp_rcl2_lsp1_scoredvnd:100:2:1:scored --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/scored_vnd_equal_budget_v1_runs.csv --instance-output experiments/runs/scored_vnd_equal_budget_v1_by_instance.csv --summary-output experiments/runs/scored_vnd_equal_budget_v1_summary.csv
python scripts/analyze_equal_budget_replication.py --input experiments/runs/scored_vnd_equal_budget_v1_runs.csv --protocol-label scored_vnd_equal_budget_v1_pairwise --analysis-scope equal_budget_scored_vnd_pairwise --output experiments/runs/scored_vnd_equal_budget_v1_pairwise_runs.csv --instance-output experiments/runs/scored_vnd_equal_budget_v1_pairwise_by_instance.csv --summary-output experiments/runs/scored_vnd_equal_budget_v1_pairwise_summary.csv
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- focused Python tests: 16 passed;
- full Python tests: 73 passed;
- Rust tests: 6 passed;
- smoke raw rows: 9;
- raw rows: 1020;
- by-instance rows: 102;
- summary rows: 6;
- paired run rows: 680;
- paired by-instance rows: 68;
- paired summary rows: 4;
- over-budget runs: 0.
