# GRASP Variant Equal-Budget Protocol

Date: 2026-06-12

## Status

This is the protocol for the next executed CaRS metaheuristic experiment. It is
derived from `equal_budget_replication_v1` and its paired analysis.

Evidence label after execution: `new_heuristic_result`.

Analysis scope after execution: `equal_budget_grasp_variant`.

Validation track: exact-known non-Euclidean instances up to 14 cities.

The Euclidean track remains excluded because the original `EUC_2D`/`VECTOR`
semantics are unresolved.

## Hypotheses

1. Increasing the GRASP RCL size from 2 to 3 may improve route-construction
   diversity under the same hard objective-evaluation budget.
2. Increasing local-search passes from 1 to 2 may improve intensification, but
   can also spend budget on neighborhoods that do not improve the final result.
3. The original `grasp_rcl2_lsp1` equal-budget configuration remains the
   control baseline for this round.

## Configurations

All configurations use `iterations=100` as a high cap and stop by
`max_evaluations`.

| Label | Algorithm | Parameters |
| --- | --- | --- |
| `grasp_rcl2_lsp1` | GRASP+VND control | `rcl_size=2`, `local_search_passes=1` |
| `grasp_rcl3_lsp1` | GRASP+VND diversity variant | `rcl_size=3`, `local_search_passes=1` |
| `grasp_rcl2_lsp2` | GRASP+VND intensification variant | `rcl_size=2`, `local_search_passes=2` |
| `memetic_p50_lp1` | memetic reference | `population=50`, `local_passes=1` |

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

Expected outputs:

```text
experiments/runs/grasp_variant_equal_budget_v1_runs.csv
experiments/runs/grasp_variant_equal_budget_v1_by_instance.csv
experiments/runs/grasp_variant_equal_budget_v1_summary.csv
```

## Pairwise Analysis

After execution, compare the control GRASP configuration against the variants
and memetic reference with:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/grasp_variant_equal_budget_v1_runs.csv \
  --protocol-label grasp_variant_equal_budget_v1_pairwise \
  --analysis-scope equal_budget_grasp_variant_pairwise \
  --output experiments/runs/grasp_variant_equal_budget_v1_pairwise_runs.csv \
  --instance-output experiments/runs/grasp_variant_equal_budget_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/grasp_variant_equal_budget_v1_pairwise_summary.csv
```

## Limits

- The budget counts complete `solution_cost` calls only.
- This protocol changes GRASP construction/local-search parameters only.
- It does not tune all GRASP+VND parameters.
- It does not test Euclidean instances.
- The memetic reference is a local Python baseline, not the unavailable original
  paper implementation.
