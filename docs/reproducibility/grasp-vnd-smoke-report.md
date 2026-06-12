# GRASP+VND Smoke Report

Date: 2026-06-12

## Scope

This report documents the first GRASP+VND scaffold for the CaRS research
platform. The experiment uses the primary non-Euclidean validation track and
compares against Rust exact DP values for small instances.

Evidence label: `new_heuristic_result`. This is a promising smoke result, not a
full competitive study.

## Algorithm

The implementation in `src/graph_optimization/grasp_vnd.py` uses:

- greedy-randomized route construction with a restricted candidate list;
- exact fixed-route car/segment reoptimization after construction;
- VND over `swap`, `two_opt`, `relocate`, and `fixed_route_reopt`;
- fixed seed control through the runner script;
- full objective evaluation through the existing CaRS evaluator.

The parser, evaluator, exact DP, and memetic baseline were not changed.

## Command

```bash
python scripts/run_grasp_vnd_smoke.py
```

Outputs:

```text
experiments/runs/grasp_vnd_smoke_runs.csv
experiments/runs/grasp_vnd_smoke_summary.csv
```

Settings:

- instances: six non-Euclidean validation instances from the baseline manifest;
- runs per instance: 3;
- GRASP constructions per run: 10;
- restricted candidate list size: 3;
- VND local-search passes per neighborhood call: 1;
- seed base: 20260612.

## Summary Results

| Instance | Best | Mean | Stdev | Exact | Gap to exact | Frequency |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mauritania10n | 612 | 612.00 | 0.00 | 612 | 0.000000% | 3/3 |
| Colombia11n | 639 | 640.00 | 1.00 | 639 | 0.000000% | 1/3 |
| Angola12n | 671 | 671.00 | 0.00 | 671 | 0.000000% | 3/3 |
| Peru13n | 707 | 707.00 | 0.00 | 707 | 0.000000% | 3/3 |
| Libia14n | 744 | 745.00 | 1.00 | 744 | 0.000000% | 1/3 |
| BrasilRJ14n | 167 | 167.33 | 0.58 | 167 | 0.000000% | 2/3 |

## Interpretation

GRASP+VND is the strongest smoke heuristic added so far. It found the exact
reference value at least once for all six validation instances, with all runs
exact on four of them. This supports the current operational direction:
combine route construction or route perturbation with exact fixed-route
car/segment reoptimization.

This should still be treated cautiously. The instance set is small, all rows
are non-Euclidean, and the settings were not tuned or statistically evaluated.
The result is strong enough to justify the next experiment cycle, not strong
enough to claim a new state-of-the-art algorithm.

## Validation

Commands run:

```bash
python -m unittest discover -s tests
python scripts/run_grasp_vnd_smoke.py
```

Observed status during this smoke cycle:

- Python unit tests: 29 passed before report finalization.
- GRASP+VND raw run table: 18 rows.
- GRASP+VND summary table: 6 rows.
- Exact reference rows were available for all six instances.

## Limitations

- Only 3 runs per instance were executed.
- Only six small non-Euclidean instances were used.
- No parameter tuning, ablation over `rcl_size`, or confidence intervals were
  performed.
- The VND implementation uses full objective recomputation via existing local
  search calls.
- The Euclidean track is deliberately excluded because `EUC_2D`/`VECTOR`
  semantics remain unresolved.
- Larger experiments must compare against the current reduced memetic baseline
  and exact DP where available.
