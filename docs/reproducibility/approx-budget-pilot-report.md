# Approximate-Budget Pilot Report

Date: 2026-06-12

## Scope

This report documents a first paired pilot using the closest mean-evaluation
pair suggested by the budget-calibration grid:

- GRASP+VND `grasp_i1_rcl2_lsp1`;
- Python memetic `memetic_p20_i3_lp1`.

Evidence label: `diagnostic_evidence`.

Analysis scope: `approx_budget_pilot`.

The pilot is run on the 17 exact-known non-Euclidean instances up to 14 cities.
It is not a final fair-budget comparison because the stopping rule is still
parameter based, not a hard shared `solution_cost_calls` or wall-clock budget.

## Command

```bash
python scripts/run_approx_budget_pilot.py
```

Outputs:

```text
experiments/runs/approx_budget_pilot_runs.csv
experiments/runs/approx_budget_pilot_paired.csv
experiments/runs/approx_budget_pilot_summary.csv
```

Default settings:

- instances: 17 exact-known non-Euclidean instances up to 14 cities;
- runs per algorithm per instance: 5;
- GRASP+VND: 1 construction, RCL size 2, 1 VND pass;
- memetic: population 20, 3 iterations, 1 local-search pass;
- work metric: `solution_cost_calls`;
- budget note: `calibrated_parameter_pair_not_hard_budget_stop`.

## Summary

| Algorithm | Config | Exact-best instances | Run exact matches | Mean run gap | Mean evaluations | Mean time |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `grasp_vnd` | `grasp_i1_rcl2_lsp1` | 8/17 | 13/85 | 11.087181% | 1051.1 | 0.023355s |
| `memetic` | `memetic_p20_i3_lp1` | 0/17 | 0/85 | 26.980983% | 543.4 | 0.008136s |

Paired best-value relation by instance:

| Relation | Count |
| --- | ---: |
| GRASP better | 17 |
| Tie | 0 |
| Memetic better | 0 |

The mean per-instance evaluation ratio is `1.9466`, so GRASP used about twice
as many complete `solution_cost` calls as memetic in this full 17-instance
pilot.

## Interpretation

The pilot shows that the selected low-budget GRASP+VND setting is much stronger
than the selected low-budget memetic setting on this non-Euclidean exact-known
subset by best objective value. It reaches the exact value by best run on 8 of
17 instances, while the memetic setting reaches none.

However, the observed work budget is not actually matched on the full subset.
The calibration pair was close on the three 10-city calibration instances, but
GRASP's local-search effort grows more sharply on larger and higher-car cases.
Therefore this pilot is useful for choosing the next budget design, not for
claiming algorithmic superiority under an equal budget.

## Limitations

- The stopping rules are parameter based, not hard evaluation limits.
- GRASP uses about `1.95x` the mean complete objective evaluations of memetic.
- Only 5 runs per instance are included.
- Direct edge-cost probes and DP transition states are not counted by
  `solution_cost_calls`.
- Euclidean rows remain excluded because `EUC_2D`/`VECTOR` semantics are still
  unresolved.

## Next Step

The hard-budget follow-up is documented in
`docs/reproducibility/hard-budget-pilot-report.md`. It enforces 600 complete
`solution_cost` calls per run for both algorithms and reports zero over-budget
runs.

Keep this approximate pilot as a calibration artifact and use the hard-budget
protocol for future controlled-budget comparisons.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_approx_budget_pilot
python scripts/run_approx_budget_pilot.py --help
python scripts/run_approx_budget_pilot.py
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- approximate-budget pilot test: 1 passed;
- raw rows: 170;
- paired rows: 17;
- summary rows: 2.
- full Python unit suite: 55 passed;
- Rust unit suite: 6 passed.
