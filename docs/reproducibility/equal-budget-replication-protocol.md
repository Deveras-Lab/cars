# Equal-Budget Replication Protocol

Date: 2026-06-12

## Status

This is a proposed next experiment, not an executed result.

- Current artifact evidence label: `hypothesis`
- Source evidence label: `diagnostic_evidence`
- Planned result evidence label after execution: `new_heuristic_result`
- Planned analysis scope after execution: `equal_budget_replication`
- Planned budget note after execution: `hard_solution_cost_call_equal_budget_replication`
- Work unit: `solution_cost_calls`

## Source Artifacts

- `experiments/runs/hard_budget_sweep_summary.csv`
- `experiments/runs/hard_budget_sweep_by_instance.csv`

## Proposed Scope

- Validation track: noneuclidean exact-known instances
- Instances: 17
- Budgets: 600, 1200
- Runs per instance/configuration/budget: 10

## Included Configurations

| Algorithm | Config | Base parameters |
| --- | --- | --- |
| `grasp_vnd` | `grasp_rcl2_lsp1` | `iterations=100;rcl_size=2;local_search_passes=1` |
| `memetic` | `memetic_p20_lp1` | `population=20;iterations=100;local_passes=1` |
| `memetic` | `memetic_p50_lp1` | `population=50;iterations=100;local_passes=1` |

## Selected Evidence Cells

| Budget | Algorithm | Config | Reasons | Mean gap | Exact-best instances | Instance-best count |
| ---: | --- | --- | --- | ---: | ---: | ---: |
| 600 | `grasp_vnd` | `grasp_rcl2_lsp1` | lowest_mean_gap_at_budget; highest_exact_best_count_at_budget; highest_instance_best_count_at_budget; best_within_algorithm_by_mean_gap | 16.937661% | 2 | 13 |
| 600 | `memetic` | `memetic_p50_lp1` | best_within_algorithm_by_mean_gap | 21.149728% | 0 | 2 |
| 1200 | `grasp_vnd` | `grasp_rcl2_lsp1` | lowest_mean_gap_at_budget; highest_exact_best_count_at_budget; highest_instance_best_count_at_budget; best_within_algorithm_by_mean_gap | 7.546440% | 7 | 14 |
| 1200 | `memetic` | `memetic_p20_lp1` | best_within_algorithm_by_mean_gap | 15.243541% | 1 | 3 |

## Recommended Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label equal_budget_replication_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope equal_budget_replication \
  --budget-note hard_solution_cost_call_equal_budget_replication \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --memetic-config memetic_p20_lp1:20:100:1 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/equal_budget_replication_v1_runs.csv \
  --instance-output experiments/runs/equal_budget_replication_v1_by_instance.csv \
  --summary-output experiments/runs/equal_budget_replication_v1_summary.csv
```

## Limits

- this file is a proposed protocol, not a completed experiment.
- source sweep has only 3 runs per instance/configuration/budget.
- budget counts complete solution_cost calls only.
- included configurations are selected from existing sweep evidence and are not fully tuned.
