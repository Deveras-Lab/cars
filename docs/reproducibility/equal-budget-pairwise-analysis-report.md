# Equal-Budget Pairwise Analysis Report

Date: 2026-06-12

## Scope

This report documents a paired analysis of
`equal_budget_replication_v1`. The comparison pairs runs by:

```text
max_evaluations, instance name, run index, seed
```

Baseline: `grasp_vnd/grasp_rcl2_lsp1`.

Candidates: `memetic/memetic_p20_lp1` and `memetic/memetic_p50_lp1`.

Evidence label: `new_heuristic_result`.

Analysis scope: `equal_budget_pairwise_analysis`.

The analysis uses only the exact-known non-Euclidean validation track. It does
not change the unresolved status of Euclidean rows.

## Command

```bash
python scripts/analyze_equal_budget_replication.py
```

Outputs:

```text
experiments/runs/equal_budget_replication_v1_pairwise_runs.csv
experiments/runs/equal_budget_replication_v1_pairwise_by_instance.csv
experiments/runs/equal_budget_replication_v1_pairwise_summary.csv
```

## Summary

In the table below, `GRASP better` means the GRASP+VND baseline has lower cost
than the candidate in the paired run. The sign test is a two-sided exact sign
test over non-tied paired runs.

| Budget | Candidate | GRASP better | Candidate better | Ties | GRASP non-tie win rate | Sign-test p | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `memetic_p20_lp1` | 127/170 | 42/170 | 1 | 0.751479 | 3.983773e-11 | -9.497152 pp |
| 600 | `memetic_p50_lp1` | 121/170 | 49/170 | 0 | 0.711765 | 3.253171e-08 | -5.446000 pp |
| 1200 | `memetic_p20_lp1` | 141/170 | 25/170 | 4 | 0.849398 | 7.919498e-21 | -8.307019 pp |
| 1200 | `memetic_p50_lp1` | 139/170 | 29/170 | 2 | 0.827381 | 1.997715e-18 | -7.668638 pp |

The mean gap delta is:

```text
GRASP gap to exact - candidate gap to exact
```

Negative values favor GRASP.

## Instance-Level View

By mean cost per instance:

| Budget | Candidate | GRASP better instances | Candidate better instances | Ties |
| ---: | --- | ---: | ---: | ---: |
| 600 | `memetic_p20_lp1` | 16 | 1 | 0 |
| 600 | `memetic_p50_lp1` | 14 | 3 | 0 |
| 1200 | `memetic_p20_lp1` | 16 | 1 | 0 |
| 1200 | `memetic_p50_lp1` | 14 | 3 | 0 |

By best cost per instance:

| Budget | Candidate | GRASP better instances | Candidate better instances | Ties |
| ---: | --- | ---: | ---: | ---: |
| 600 | `memetic_p20_lp1` | 16 | 0 | 1 |
| 600 | `memetic_p50_lp1` | 16 | 0 | 1 |
| 1200 | `memetic_p20_lp1` | 15 | 0 | 2 |
| 1200 | `memetic_p50_lp1` | 16 | 0 | 1 |

## Interpretation

The paired analysis strengthens the conclusion from the aggregate
equal-budget report: under these exact `solution_cost_calls` budgets and tested
configurations, GRASP+VND is consistently better than both memetic
configurations on the non-Euclidean exact-known track.

The strongest paired signal occurs at budget 1200 against `memetic_p20_lp1`,
where GRASP wins 141 non-tied run pairs versus 25 candidate wins, with 4 ties.
Against the stronger memetic population-50 setting, GRASP still wins 139
non-tied run pairs versus 29 candidate wins at budget 1200.

The sign-test p-values are descriptive statistical evidence for this finite
paired dataset. They should not be interpreted as proof of general dominance
over all CaRS variants, all parameter settings, or the unavailable original
paper implementation.

## Limits

- Pairing is by shared run index and seed inside this local implementation.
- The analysis covers one GRASP+VND configuration and two memetic configurations.
- The work metric is complete `solution_cost` calls only.
- The Euclidean benchmark remains excluded.
- This is not a mathematical proof and not a full parameter-tuning study.

## Next Step

Use this paired result as the control baseline for the next equal-budget
protocol. The next experiment should add one or two GRASP variants, such as a
larger RCL size or an extra local-search pass, and preserve the same paired
analysis outputs.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_equal_budget_pairwise_analysis
python scripts/analyze_equal_budget_replication.py --help
python scripts/analyze_equal_budget_replication.py
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- focused Python test: 1 passed;
- paired run rows: 680;
- paired by-instance rows: 68;
- paired summary rows: 4;
- full Python unit suite: 64 passed;
- Rust unit suite: 6 passed.
