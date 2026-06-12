# GRASP+VND i40 Versus Python Memetic r10 Report

Date: 2026-06-12

## Scope

This report compares the GRASP+VND `i40` candidate protocol against a fresh
Python memetic baseline run with the same number of stochastic runs per
instance on the exact-known non-Euclidean instances up to 14 cities.

Evidence labels:

- GRASP+VND `i40`: `new_heuristic_result`;
- Python memetic `p50_i10_r10`: `baseline_reference`.

Analysis scope: `run_level_baseline_comparison`.

The comparison uses 10 runs per instance for both methods, but it is still not
an equal computational-budget comparison. GRASP+VND `i40` uses 40 constructions
per run plus VND and fixed-route reoptimization; the memetic baseline uses
population 50 and 10 iterations.

## Commands

Generate the Python memetic run-level baseline:

```bash
python scripts/run_memetic_exact_subset.py
```

Outputs:

```text
experiments/runs/memetic_p50_i10_r10_exact_noneuclidean_runs.csv
experiments/runs/memetic_p50_i10_r10_exact_noneuclidean_summary.csv
```

Compare GRASP+VND `i40` against that baseline:

```bash
python scripts/compare_grasp_i40_memetic_r10.py
```

Outputs:

```text
experiments/runs/grasp_i40_vs_memetic_r10_exact_noneuclidean.csv
experiments/runs/grasp_i40_vs_memetic_r10_exact_noneuclidean_summary.csv
```

Inputs:

- `experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_summary.csv`
- `experiments/runs/memetic_p50_i10_r10_exact_noneuclidean_summary.csv`

## Summary

| Method | Instances | Runs per instance | Exact-match instances | Run-level exact matches | Mean gap | Worst gap | Mean time | Mean evaluations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `grasp_vnd_i40` | 17 | 10 | 17 | 133/170 | 0.000000% | 0.000000% | 0.926867 s | 42772.8 |
| `python_memetic_p50_i10_r10` | 17 | 10 | 13 | 44/170 | 0.353064% | 3.985828% | 0.221537 s | 14316.7 |

Pairwise relations using best objective value:

| Comparison | Better | Tie | Worse |
| --- | ---: | ---: | ---: |
| GRASP `i40` vs Python memetic `r10` | 4 | 13 | 0 |

GRASP `i40` improves over the Python memetic `r10` best value on:

- `Mongolia13n`: `799` vs `807`;
- `Etiopia10n`: `719` vs `721`;
- `Mexico14n`: `950` vs `957`;
- `Arabia14n`: `1129` vs `1174`.

GRASP `i40` has lower mean cost on all 17 paired instances in this run-level
comparison.

## Interpretation

On the validated small non-Euclidean track, GRASP+VND `i40` reaches the exact
value by best run on every instance and has many more exact-value runs than the
fresh Python memetic `r10` baseline. This strengthens the case for treating
GRASP+VND `i40` as the current leading candidate protocol in the Python
research platform.

This is empirical `new_heuristic_result` evidence, not a superiority claim over
the paper's original memetic algorithm. The paper's full implementation,
original GLPK files, and equalized budget data are still unavailable locally.

## Limitations

- Only exact-known non-Euclidean instances up to 14 cities are included.
- The methods have the same run count but different work per run.
- Timing is from local Python implementations and should not be interpreted as
  normalized performance across algorithm families.
- Euclidean rows are excluded because `EUC_2D`/`VECTOR` semantics remain
  unresolved.
- The `Mean evaluations` column counts complete `solution_cost` calls after the
  instrumentation documented in
  `evaluation-budget-instrumentation-report.md`; it is not a full CPU-work
  model and the stopping criteria are still not equalized by evaluations or
  wall-clock time.

## Next Step

The next fairer comparison should define a stopping rule based on
`solution_cost_calls` or wall-clock time and rerun both algorithms under that
shared budget before claiming budget-normalized dominance.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_memetic_experiment
python scripts/run_memetic_exact_subset.py --help
python scripts/run_memetic_exact_subset.py
python -m unittest tests.test_experiment_analysis
python scripts/compare_grasp_i40_memetic_r10.py --help
python scripts/compare_grasp_i40_memetic_r10.py
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- memetic experiment tests: 2 passed;
- experiment-analysis tests: 11 passed;
- memetic raw rows: 170;
- memetic summary rows: 17;
- paired comparison rows: 17;
- comparison summary rows: 2;
- mean evaluations recorded with `work_units_kind=solution_cost_calls`;
- full Python unit suite: 53 passed;
- Rust unit suite: 6 passed.
