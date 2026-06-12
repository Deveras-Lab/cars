# Hard-Budget Pilot Report

Date: 2026-06-12

## Scope

This report documents the first CaRS metaheuristic pilot with a hard shared
budget measured in complete objective evaluations:

```text
work_units_kind = solution_cost_calls
max_evaluations = 600
```

Evidence label: `diagnostic_evidence`.

Analysis scope: `hard_budget_pilot`.

The pilot runs on the 17 exact-known non-Euclidean instances up to 14 cities.
It is a controlled-budget diagnostic experiment, not a final algorithmic
superiority claim.

## Command

```bash
python scripts/run_hard_budget_pilot.py
```

Outputs:

```text
experiments/runs/hard_budget_pilot_runs.csv
experiments/runs/hard_budget_pilot_paired.csv
experiments/runs/hard_budget_pilot_summary.csv
```

Default settings:

- instances: 17 exact-known non-Euclidean instances up to 14 cities;
- runs per algorithm per instance: 5;
- budget: 600 complete `solution_cost` calls per run;
- GRASP+VND: high iteration cap, RCL size 2, 1 VND pass, stopped by budget;
- memetic: population 50, high iteration cap, 1 local-search pass, stopped by
  budget.

## Summary

| Algorithm | Exact-best instances | Run exact matches | Mean run gap | Mean evaluations | Budget-exhausted runs |
| --- | ---: | ---: | ---: | ---: | ---: |
| `grasp_vnd` | 5/17 | 9/85 | 15.650915% | 600.0 | 85/85 |
| `memetic` | 0/17 | 0/85 | 21.742699% | 600.0 | 85/85 |

Paired best-value relation by instance:

| Relation | Count |
| --- | ---: |
| GRASP better | 17 |
| Tie | 0 |
| Memetic better | 0 |

No run exceeded the budget: maximum observed evaluations were `600`, and the
over-budget count was `0`.

## Interpretation

Under the first hard `solution_cost_calls` budget, the GRASP+VND scaffold
dominates this specific memetic configuration by best value on all 17 paired
instances and reaches the exact value by best run on 5 instances. The memetic
configuration does not reach an exact value in this pilot.

This result is stronger than the earlier approximate-budget pilot in one
specific sense: both algorithms now use the same number of complete objective
evaluations. It is still diagnostic because only one budget level, one GRASP
configuration, one memetic configuration, and 5 runs per instance are included.

## Limitations

- The budget counts complete `solution_cost` calls only; direct edge-cost probes
  and DP transition states are not counted.
- Only one hard budget level is tested.
- The memetic configuration may not be well tuned for a 600-evaluation budget.
- Only 5 runs per instance are included.
- Euclidean rows remain excluded because `EUC_2D`/`VECTOR` semantics are still
  unresolved.

## Follow-Up

The suggested hard-budget sensitivity sweep over budgets `300`, `600`, and
`1200` was added in `docs/reproducibility/hard-budget-sweep-report.md`.
Continue to treat both artifacts as diagnostic evidence until a larger
equal-budget protocol with more replications is run.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_fixed_route tests.test_local_search tests.test_grasp_vnd tests.test_memetic tests.test_hard_budget_pilot
python scripts/run_hard_budget_pilot.py --help
python scripts/run_hard_budget_pilot.py
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- focused Python tests: 20 passed;
- raw rows: 170;
- paired rows: 17;
- summary rows: 2;
- maximum observed evaluations: 600;
- over-budget runs: 0.
- full Python unit suite: 60 passed;
- Rust unit suite: 6 passed.
