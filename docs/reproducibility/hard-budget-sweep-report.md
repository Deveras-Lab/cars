# Hard-Budget Sweep Report

Date: 2026-06-12

## Scope

This report documents a multi-budget diagnostic sweep for CaRS heuristics using
a hard shared work limit:

```text
work_units_kind = solution_cost_calls
max_evaluations in {300, 600, 1200}
```

Evidence label: `diagnostic_evidence`.

Analysis scope: `hard_budget_sweep`.

The sweep runs on the 17 exact-known non-Euclidean instances up to 14 cities.
It is a controlled-budget sensitivity experiment, not a final algorithmic
superiority claim.

## Command

```bash
python scripts/run_hard_budget_sweep.py
```

Outputs:

```text
experiments/runs/hard_budget_sweep_runs.csv
experiments/runs/hard_budget_sweep_by_instance.csv
experiments/runs/hard_budget_sweep_summary.csv
```

Default settings:

- instances: 17 exact-known non-Euclidean instances up to 14 cities;
- budgets: 300, 600, and 1200 complete `solution_cost` calls per run;
- runs per configuration per instance per budget: 3;
- GRASP+VND: RCL size 2, 1 VND pass, high iteration cap, stopped by budget;
- memetic variants: population 20 and population 50, 1 local-search pass, high
  iteration cap, stopped by budget.

## Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Instance-best count | Mean evaluations | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 300 | `grasp_rcl2_lsp1` | 1/17 | 1/51 | 21.682363% | 14 | 300.0 | 0 |
| 300 | `memetic_p20_lp1` | 0/17 | 0/51 | 30.296173% | 3 | 300.0 | 0 |
| 300 | `memetic_p50_lp1` | 0/17 | 0/51 | 21.034035% | 2 | 300.0 | 0 |
| 600 | `grasp_rcl2_lsp1` | 2/17 | 4/51 | 16.937661% | 13 | 600.0 | 0 |
| 600 | `memetic_p20_lp1` | 0/17 | 0/51 | 22.485861% | 2 | 600.0 | 0 |
| 600 | `memetic_p50_lp1` | 0/17 | 0/51 | 21.149728% | 2 | 600.0 | 0 |
| 1200 | `grasp_rcl2_lsp1` | 7/17 | 11/51 | 7.546440% | 14 | 1200.0 | 0 |
| 1200 | `memetic_p20_lp1` | 1/17 | 1/51 | 15.243541% | 3 | 1200.0 | 0 |
| 1200 | `memetic_p50_lp1` | 0/17 | 0/51 | 15.749632% | 2 | 1200.0 | 0 |

The instance-best count is computed from
`experiments/runs/hard_budget_sweep_by_instance.csv`; ties are counted for each
configuration, so counts may sum to more than 17 at a given budget.

No run exceeded its hard budget. Every row reached the budget limit because the
configured iteration caps are intentionally high; `budget_exhausted=True` is
therefore expected in this diagnostic protocol.

## Interpretation

The hard-budget sweep confirms that solution quality improves with larger
`solution_cost_calls` budgets for all three tested configurations. The
GRASP+VND configuration has the strongest exact-match behavior on this validated
small-instance track, increasing from 1 exact-best instance at budget 300 to 7
exact-best instances at budget 1200.

The result is not uniform across all metrics. At budget 300, the population-50
memetic configuration has a slightly lower mean run gap than GRASP+VND
(`21.034035%` versus `21.682363%`), while GRASP+VND has more instance-best rows
and the only exact run. At budgets 600 and 1200, GRASP+VND is better in both
mean run gap and exact-match counts for the tested configurations.

This is useful evidence for designing a larger equal-budget study, but it is
not enough to declare a general algorithmic ordering. The tested GRASP
configuration, memetic populations, and run count are still limited.

## Limitations

- The budget counts complete `solution_cost` calls only; direct edge-cost probes
  and DP transition states are not counted.
- Only one GRASP+VND configuration and two memetic population settings are
  tested.
- Only 3 runs per instance/configuration/budget are included.
- All runs stop by budget, so these data describe anytime behavior at fixed
  cutoffs rather than convergence.
- Euclidean rows remain excluded because `EUC_2D`/`VECTOR` semantics are still
  unresolved.

## Next Step

Use this sweep to choose a focused equal-budget protocol with more replications.
The deterministic selection helper is:

```bash
python scripts/build_next_equal_budget_protocol.py
```

It generates `experiments/protocols/equal_budget_replication_v1.json` and
`docs/reproducibility/equal-budget-replication-protocol.md`. The generated
protocol keeps budgets 600 and 1200, includes the leading GRASP+VND setting and
the best memetic settings indicated by the sweep, and raises replications to 10
runs per instance/configuration/budget. It remains a proposed protocol until the
recommended command is executed.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_hard_budget_sweep
python -m unittest tests.test_hard_budget_sweep tests.test_hard_budget_pilot
python scripts/run_hard_budget_sweep.py --help
python scripts/run_hard_budget_sweep.py
python scripts/build_next_equal_budget_protocol.py --help
python scripts/build_next_equal_budget_protocol.py
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- focused Python test: 1 passed;
- focused hard-budget tests: 2 passed;
- raw rows: 459;
- by-instance rows: 153;
- summary rows: 9;
- decision rows: 6;
- over-budget runs: 0;
- full Python unit suite: 64 passed;
- Rust unit suite: 6 passed.
