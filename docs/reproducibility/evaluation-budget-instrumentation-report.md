# Evaluation-Budget Instrumentation Report

Date: 2026-06-12

## Scope

This report documents a small instrumentation step toward fairer CaRS
metaheuristic comparisons. It introduces a common work metric for the Python
research platform:

```text
work_units_kind = solution_cost_calls
```

Evidence label for the smoke output: `diagnostic_evidence`.

Analysis scope: `budget_instrumentation_smoke`.

This is not a competitive algorithmic result. It verifies that GRASP+VND and
the Python memetic runner now emit a comparable count of complete objective
evaluations.

## Instrumented Semantics

The `evaluations` field now counts complete calls to `solution_cost` in these
Python paths:

- fixed-route car/segment DP via `objective_evaluations`;
- local search initial and candidate objective evaluations;
- GRASP+VND construction fixed-route evaluations plus VND evaluations;
- Python memetic local search, sorting, tournament selection, and final best
  objective evaluation.

For GRASP+VND, raw rows also expose:

- `construction_evaluations`;
- `local_search_evaluations`.

For memetic runs, raw and summary rows now expose:

- `evaluations`;
- `mean_evaluations`;
- `total_evaluations`.

## Limitations

The metric is a common counter, not a full CPU-work model. It does not count
direct edge-cost probes through `instance.travel`, return-fee probes, or dynamic
programming transition states unless they result in a complete `solution_cost`
call. Wall-clock time remains useful but implementation-dependent.

Historical CSV artifacts created before this instrumentation may have older
`evaluations` semantics, especially for GRASP+VND. Regenerate candidate and
baseline CSVs before using evaluation counts for budget-normalized claims.

## Command

```bash
python scripts/run_evaluation_budget_smoke.py
```

Default output:

```text
experiments/runs/evaluation_budget_smoke.csv
```

Default smoke parameters:

- instances: first three exact-known non-Euclidean instances with up to 10
  cities;
- GRASP+VND: 1 run, 3 constructions, RCL size 2, 1 VND pass;
- memetic: 1 run, population 10, 2 iterations, 1 local-search pass.

After validating the smoke, the canonical GRASP+VND `i40` and Python memetic
`r10` artifacts were regenerated with the same `solution_cost_calls` semantics:

```bash
python scripts/run_memetic_exact_subset.py
python scripts/run_grasp_vnd_candidate.py \
  --iterations 40 \
  --rcl-size 3 \
  --local-search-passes 1 \
  --runs 10 \
  --protocol-label grasp_vnd_candidate_i40_noneuclidean_upto14 \
  --output experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_runs.csv \
  --summary-output experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_summary.csv
python scripts/compare_grasp_i40_memetic_r10.py
```

The regenerated run-level comparison records mean evaluations of `42772.8` for
GRASP+VND `i40` and `14316.7` for Python memetic `p50_i10_r10`.

For choosing smaller matched-budget pilots, run:

```bash
python scripts/run_budget_calibration_grid.py
```

This writes `experiments/runs/budget_calibration_grid.csv` and
`experiments/runs/budget_calibration_grid_summary.csv`.

## Smoke Output

| Instance | Algorithm | Best | Exact | Gap | Evaluations |
| --- | --- | ---: | ---: | ---: | ---: |
| `Mauritania10n` | `grasp_vnd` | 612 | 612 | 0.000000% | 1465 |
| `Mauritania10n` | `memetic` | 895 | 612 | 46.241830% | 173 |
| `Bolivia10n` | `grasp_vnd` | 897 | 825 | 8.727273% | 1158 |
| `Bolivia10n` | `memetic` | 980 | 825 | 18.787879% | 188 |
| `Etiopia10n` | `grasp_vnd` | 721 | 719 | 0.278164% | 2659 |
| `Etiopia10n` | `memetic` | 830 | 719 | 15.438108% | 144 |

These numbers only verify instrumentation under intentionally small budgets.
They should not be interpreted as a tuned GRASP-versus-memetic comparison.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_fixed_route tests.test_local_search tests.test_grasp_vnd tests.test_memetic tests.test_grasp_vnd_experiment tests.test_memetic_experiment tests.test_evaluation_budget_smoke
python scripts/run_evaluation_budget_smoke.py --help
python scripts/run_evaluation_budget_smoke.py
python scripts/run_memetic_exact_subset.py --instances data/instances/noneuclidean/Mauritania10n.car --runs 1 --population 6 --iterations 1 --output /tmp/memetic_eval_schema_runs.csv --summary-output /tmp/memetic_eval_schema_summary.csv
python scripts/run_grasp_vnd_candidate.py --instances data/instances/noneuclidean/Mauritania10n.car --runs 1 --iterations 1 --output /tmp/grasp_eval_schema_runs.csv --summary-output /tmp/grasp_eval_schema_summary.csv
python scripts/run_memetic_exact_subset.py
python scripts/run_grasp_vnd_candidate.py --iterations 40 --rcl-size 3 --local-search-passes 1 --runs 10 --protocol-label grasp_vnd_candidate_i40_noneuclidean_upto14 --output experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_runs.csv --summary-output experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_summary.csv
python scripts/compare_grasp_i40_memetic_r10.py
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- focused Python tests: 24 passed;
- budget smoke rows: 6;
- memetic schema smoke rows: 1 raw, 1 summary;
- GRASP schema smoke rows: 1 raw, 1 summary.
- regenerated memetic r10 rows: 170 raw, 17 summary;
- regenerated GRASP i40 rows: 170 raw, 17 summary;
- regenerated paired comparison rows: 17, summary rows: 2;
- full Python unit suite: 53 passed;
- Rust unit suite: 6 passed.
