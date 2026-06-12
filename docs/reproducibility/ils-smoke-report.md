# ILS Smoke Report

Date: 2026-06-12

## Scope

This report documents the first Iterated Local Search scaffold for the CaRS
research platform. It is a smoke experiment: the purpose is to verify that a new
metaheuristic can reuse the public evaluator and local-search library, run with
fixed seeds, write raw and aggregate CSV files, and compare against
non-Euclidean exact baselines.

Evidence label: `new_heuristic_result`. This is not a reproduction claim and
not yet a competitive algorithmic result.

## Algorithm

The ILS implementation in `src/graph_optimization/ils.py` uses:

- repaired random initial solutions;
- deterministic first-improvement local search as intensification;
- random perturbations over city swaps, relocations, 2-opt-style route changes,
  edge car changes, and segment car changes;
- improvement-only acceptance;
- fixed seed control through the runner script.

The parser, evaluator, exact DP, and memetic baseline were not changed.

## Command

```bash
python scripts/run_ils_smoke.py
```

Outputs:

```text
experiments/runs/ils_smoke_runs.csv
experiments/runs/ils_smoke_summary.csv
```

Settings:

- instances: six non-Euclidean validation instances from the baseline manifest;
- runs per instance: 3;
- iterations per run: 10;
- perturbation strength: 2;
- local-search passes: 2;
- seed base: 20260612.

## Summary Results

| Instance | Best | Mean | Stdev | Exact | Gap to exact | Frequency |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mauritania10n | 1061 | 1157.33 | 83.43 | 612 | 73.366013% | 1/3 |
| Colombia11n | 874 | 884.67 | 9.24 | 639 | 36.776213% | 1/3 |
| Angola12n | 695 | 862.67 | 169.53 | 671 | 3.576751% | 1/3 |
| Peru13n | 1961 | 2016.33 | 48.43 | 707 | 177.369165% | 1/3 |
| Libia14n | 879 | 1277.33 | 345.10 | 744 | 18.145161% | 1/3 |
| BrasilRJ14n | 224 | 232.00 | 7.55 | 167 | 34.131737% | 1/3 |

## Interpretation

The ILS scaffold is operational and reproducible. It generates raw runs and
aggregate metrics with fixed seeds, and every row is compared against the Rust
exact DP value available for the non-Euclidean validation set.

Algorithmic quality is mixed and should not be overinterpreted. The best run is
close to the exact value on `Angola12n`, but the method remains far from exact
on several instances. This is expected for a first smoke heuristic with short
runs, simple perturbations, and full objective recomputation.

The useful result here is platform progress: a new metaheuristic can now be
implemented, tested, run, summarized, and documented without touching the
reproduction semantics.

## Validation

Commands run:

```bash
python -m unittest discover -s tests
python scripts/run_ils_smoke.py
python scripts/build_baseline_manifest.py
```

Additional Rust validation is still required before treating a larger ILS
experiment as ready for reporting.

Observed status during this smoke cycle:

- Python unit tests: 19 passed.
- ILS raw run table: 18 rows.
- ILS summary table: 6 rows.
- Baseline manifest regenerated with 58 paper rows and 4 indexed baseline
  artifacts.

## Limitations

- Only 3 runs per instance were executed.
- Only six small non-Euclidean instances were used.
- No parameter tuning, ablation, confidence intervals, or statistical tests were
  performed.
- The method uses full objective recomputation rather than incremental deltas.
- The Euclidean track is deliberately excluded because `EUC_2D`/`VECTOR`
  semantics remain unresolved.
- Larger experiments must compare against the current reduced memetic baseline
  and exact DP where available.
