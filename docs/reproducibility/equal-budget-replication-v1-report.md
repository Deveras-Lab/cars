# Equal-Budget Replication V1 Report

Date: 2026-06-12

## Scope

This report documents the first executed equal-budget CaRS replication protocol
derived from the hard-budget sweep.

Evidence label: `new_heuristic_result`.

Analysis scope: `equal_budget_replication`.

The run uses the 17 exact-known non-Euclidean instances up to 14 cities. The
Euclidean track remains excluded because the original `EUC_2D`/`VECTOR`
semantics are still unresolved.

## Protocol Source

The protocol proposal is stored in:

```text
experiments/protocols/equal_budget_replication_v1.json
docs/reproducibility/equal-budget-replication-protocol.md
```

The proposal was generated from:

```bash
python scripts/build_next_equal_budget_protocol.py
```

## Command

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

Outputs:

```text
experiments/runs/equal_budget_replication_v1_runs.csv
experiments/runs/equal_budget_replication_v1_by_instance.csv
experiments/runs/equal_budget_replication_v1_summary.csv
```

## Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Instance-best count | Mean evaluations | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 7/17 | 20/170 | 14.662649% | 8.092567% | 17 | 600.0 | 0 |
| 600 | `memetic_p20_lp1` | 1/17 | 1/170 | 24.159801% | 19.987528% | 1 | 600.0 | 0 |
| 600 | `memetic_p50_lp1` | 1/17 | 1/170 | 20.108650% | 14.278814% | 1 | 600.0 | 0 |
| 1200 | `grasp_rcl2_lsp1` | 11/17 | 33/170 | 8.729245% | 1.911556% | 17 | 1200.0 | 0 |
| 1200 | `memetic_p20_lp1` | 1/17 | 1/170 | 17.036264% | 11.202285% | 2 | 1200.0 | 0 |
| 1200 | `memetic_p50_lp1` | 1/17 | 1/170 | 16.397883% | 8.836299% | 1 | 1200.0 | 0 |

The instance-best count is computed from
`experiments/runs/equal_budget_replication_v1_by_instance.csv`; ties are counted
for each configuration.

All 1020 raw run rows use:

```text
protocol_label = equal_budget_replication_v1
evidence_label = new_heuristic_result
analysis_scope = equal_budget_replication
work_units_kind = solution_cost_calls
```

No row exceeded its hard budget.

## Pairwise Analysis

A run-level paired analysis derived from these raw rows is documented in:

```text
docs/reproducibility/equal-budget-pairwise-analysis-report.md
```

Generate it with:

```bash
python scripts/analyze_equal_budget_replication.py
```

## Interpretation

Under this equal `solution_cost_calls` protocol, the tested GRASP+VND
configuration is the strongest of the three included configurations on the
validated non-Euclidean small-instance track. It has the lowest mean and median
gap at both budgets, reaches exact values on more instances, and is tied for
best value on every instance at both budgets.

The larger budget improves the GRASP+VND exact-best count from 7/17 to 11/17
and reduces its median run gap from `8.092567%` to `1.911556%`. The memetic
population-50 setting has the better mean gap among the two memetic settings at
both budgets, but both memetic settings remain behind GRASP+VND in exact-best
and instance-best counts in this protocol.

This is a stronger result than the diagnostic sweep because it uses 10 runs per
instance/configuration/budget and writes result rows with the
`new_heuristic_result` evidence label. It is still not a final tuned benchmark:
only one GRASP configuration and two memetic configurations are included.

## Limits

- The work budget counts complete `solution_cost` calls only.
- Direct edge-cost probes and DP transition states are not included in the
  budget metric.
- Only exact-known non-Euclidean instances up to 14 cities are included.
- The Euclidean benchmark rows remain diagnostic and excluded.
- The memetic configurations are local Python baselines, not the unavailable
  original paper implementation.

## Next Step

The next useful research step is to expand the equal-budget protocol with one
or two GRASP+VND variants, especially a larger RCL or an extra local-search pass,
while preserving budgets 600 and 1200 and the same exact-known non-Euclidean
validation track.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_hard_budget_sweep tests.test_next_equal_budget_protocol
python scripts/build_next_equal_budget_protocol.py
python scripts/run_hard_budget_sweep.py --runs 10 --protocol-label equal_budget_replication_v1 --evidence-label new_heuristic_result --analysis-scope equal_budget_replication --budget-note hard_solution_cost_call_equal_budget_replication --budget 600 --budget 1200 --grasp-config grasp_rcl2_lsp1:100:2:1 --memetic-config memetic_p20_lp1:20:100:1 --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/equal_budget_replication_v1_runs.csv --instance-output experiments/runs/equal_budget_replication_v1_by_instance.csv --summary-output experiments/runs/equal_budget_replication_v1_summary.csv
python scripts/analyze_equal_budget_replication.py
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- focused Python tests: 3 passed;
- raw rows: 1020;
- by-instance rows: 102;
- summary rows: 6;
- over-budget runs: 0;
- pairwise summary rows: 4;
- full Python unit suite: 64 passed;
- Rust unit suite: 6 passed.
