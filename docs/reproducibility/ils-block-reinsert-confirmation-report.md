# ILS Block-Reinsert Confirmation Report

Date: 2026-06-12

## Scope

This report confirms the `block_reinsert` ILS perturbation after the initial
five-run diagnostic in `docs/reproducibility/ils-block-reinsert-report.md`.

Evidence class: `new_heuristic_result`.

Validation track: exact-known non-Euclidean instances up to 14 cities. Euclidean
`EUC_2D`/`VECTOR` instances remain excluded because their original conversion
semantics are unresolved.

## Confirmation Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --budget 600 \
  --budget 1200 \
  --max-cities 14 \
  --protocol-label ils_block_reinsert_confirm_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_block_reinsert_confirmation \
  --budget-note hard_solution_cost_call_ils_block_reinsert_confirmation \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_improve_default:100:2:1:greedy:2:default:improvement \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_block_reinsert_confirm_v1_runs.csv \
  --instance-output experiments/runs/ils_block_reinsert_confirm_v1_by_instance.csv \
  --summary-output experiments/runs/ils_block_reinsert_confirm_v1_summary.csv
```

Raw outputs:

- `experiments/runs/ils_block_reinsert_confirm_v1_runs.csv`
- `experiments/runs/ils_block_reinsert_confirm_v1_by_instance.csv`
- `experiments/runs/ils_block_reinsert_confirm_v1_summary.csv`

The run produced 1,360 rows: 17 instances, 2 budgets, 4 configurations, and 10
fixed-seed runs per instance/configuration/budget.

## Pairwise Commands

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/ils_block_reinsert_confirm_v1_runs.csv \
  --protocol-label ils_block_reinsert_confirm_v1_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_block_reinsert_confirmation_pairwise \
  --output experiments/runs/ils_block_reinsert_confirm_v1_pairwise_runs.csv \
  --instance-output experiments/runs/ils_block_reinsert_confirm_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_block_reinsert_confirm_v1_pairwise_summary.csv

python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_block_reinsert_confirm_v1_runs.csv \
  --pair block_default_vs_default:ils:ils_p2_block_default:ils:ils_p2_improve_default \
  --protocol-label ils_block_reinsert_confirm_v1_internal_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_block_reinsert_confirmation_internal_pairwise \
  --output experiments/runs/ils_block_reinsert_confirm_v1_internal_pairwise_runs.csv \
  --instance-output experiments/runs/ils_block_reinsert_confirm_v1_internal_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_block_reinsert_confirm_v1_internal_pairwise_summary.csv
```

Pairwise outputs:

- `experiments/runs/ils_block_reinsert_confirm_v1_pairwise_runs.csv`
- `experiments/runs/ils_block_reinsert_confirm_v1_pairwise_by_instance.csv`
- `experiments/runs/ils_block_reinsert_confirm_v1_pairwise_summary.csv`
- `experiments/runs/ils_block_reinsert_confirm_v1_internal_pairwise_runs.csv`
- `experiments/runs/ils_block_reinsert_confirm_v1_internal_pairwise_by_instance.csv`
- `experiments/runs/ils_block_reinsert_confirm_v1_internal_pairwise_summary.csv`

## Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Mean evaluations | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 7/17 | 20/170 | 14.662649% | 8.092567% | 600.000000 | 0 |
| 600 | `ils_p2_block_default` | 8/17 | 21/170 | 5.338782% | 2.398664% | 599.382353 | 0 |
| 600 | `ils_p2_improve_default` | 1/17 | 1/170 | 19.062087% | 13.506933% | 598.341176 | 0 |
| 600 | `memetic_p50_lp1` | 1/17 | 1/170 | 20.108650% | 14.278814% | 600.000000 | 0 |
| 1200 | `grasp_rcl2_lsp1` | 11/17 | 33/170 | 8.729245% | 1.911556% | 1200.000000 | 0 |
| 1200 | `ils_p2_block_default` | 11/17 | 44/170 | 3.919104% | 1.159969% | 1140.882353 | 0 |
| 1200 | `ils_p2_improve_default` | 4/17 | 8/170 | 14.494762% | 10.523070% | 964.947059 | 0 |
| 1200 | `memetic_p50_lp1` | 1/17 | 1/170 | 16.397883% | 8.836299% | 1200.000000 | 0 |

All 1,360 rows respected the hard `solution_cost_calls` budget.

## Pairwise Against GRASP Control

Control baseline: `grasp_rcl2_lsp1`.

| Budget | Candidate | Control better | Candidate better | Ties | Control non-tie win rate | Sign-test p | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `ils_p2_block_default` | 37/170 | 120/170 | 13 | 0.235669 | 1.996073e-11 | 9.323868 pp |
| 600 | `ils_p2_improve_default` | 120/170 | 44/170 | 6 | 0.731707 | 2.461226e-09 | -4.399438 pp |
| 600 | `memetic_p50_lp1` | 121/170 | 49/170 | 0 | 0.711765 | 3.253171e-08 | -5.446000 pp |
| 1200 | `ils_p2_block_default` | 38/170 | 100/170 | 32 | 0.275362 | 1.288482e-07 | 4.810142 pp |
| 1200 | `ils_p2_improve_default` | 129/170 | 25/170 | 16 | 0.837662 | 4.330781e-18 | -5.765517 pp |
| 1200 | `memetic_p50_lp1` | 139/170 | 29/170 | 2 | 0.827381 | 1.997715e-18 | -7.668638 pp |

Mean gap delta is `GRASP control gap - candidate gap`; positive values favor
the candidate.

## ILS Internal Confirmation

| Budget | Comparison | First better | Second better | Ties | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: |
| 600 | `block_reinsert` vs `default` | 149/170 | 17/170 | 4 | -13.723305 pp |
| 1200 | `block_reinsert` vs `default` | 142/170 | 17/170 | 11 | -10.575659 pp |

Negative mean gap deltas favor `block_reinsert` in this internal table.

## Baseline Decision

`ils_p2_block_default` satisfies the current minimum evidence rule for changing
the hard-budget heuristic control on the exact-known non-Euclidean track:

- 17 exact-known non-Euclidean instances are included;
- budgets 600 and 1200 are both tested;
- 10 fixed-seed runs per instance are saved;
- pairwise comparisons against `grasp_rcl2_lsp1` are generated;
- mean gap, median gap, exact-match frequency, and paired win counts support
  `ils_p2_block_default` at both budgets.

Decision: promote `ils_p2_block_default` to the current best hard-budget
heuristic control for future non-Euclidean exact-known experiments.

This is not a Euclidean reproduction claim, not a claim of global algorithmic
dominance, and not a final tuned benchmark. `grasp_rcl2_lsp1` remains the
historical GRASP+VND control and should remain in comparison tables until a
broader protocol replaces it.

## Next Work

The next algorithmic cycle should generalize from one successful structured
perturbation into a small ALNS-style destroy/repair family:

1. add at least one second removal policy, such as multi-block removal or
   high-cost edge removal;
2. add at least one second repair policy, such as regret insertion or
   fixed-route DP intensification after insertion;
3. keep hard `solution_cost_calls` accounting and explicit seed protocols;
4. compare against `ils_p2_block_default`, `grasp_rcl2_lsp1`,
   `ils_p2_improve_default`, and `memetic_p50_lp1`.
