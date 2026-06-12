# Budget Calibration Grid Report

Date: 2026-06-12

## Scope

This report documents a small parameter grid used to calibrate
`solution_cost_calls` before designing equal-budget CaRS metaheuristic
comparisons. It compares several GRASP+VND and Python memetic parameter
settings on exact-known non-Euclidean instances with 10 cities.

Evidence label: `diagnostic_evidence`.

Analysis scope: `budget_calibration_grid`.

This is not a competitive benchmark and not a statistical superiority test. It
is a reproducibility aid for choosing future budget-normalized protocols.

## Command

```bash
python scripts/run_budget_calibration_grid.py
```

Outputs:

```text
experiments/runs/budget_calibration_grid.csv
experiments/runs/budget_calibration_grid_summary.csv
```

Default settings:

- instances: first three exact-known non-Euclidean instances up to 10 cities;
- runs per instance and configuration: 2;
- GRASP+VND configs:
  - `grasp_i1_rcl2_lsp1`: 1 construction, RCL 2, 1 VND pass;
  - `grasp_i3_rcl2_lsp1`: 3 constructions, RCL 2, 1 VND pass;
  - `grasp_i5_rcl3_lsp1`: 5 constructions, RCL 3, 1 VND pass;
- memetic configs:
  - `memetic_p6_i1_lp1`: population 6, 1 iteration, 1 local-search pass;
  - `memetic_p10_i2_lp1`: population 10, 2 iterations, 1 local-search pass;
  - `memetic_p20_i3_lp1`: population 20, 3 iterations, 1 local-search pass.

## Summary

| Algorithm | Config | Exact-best instances | Mean gap | Mean evaluations | Mean time |
| --- | --- | ---: | ---: | ---: | ---: |
| `grasp_vnd` | `grasp_i1_rcl2_lsp1` | 1/3 | 10.385426% | 576.5 | 0.010579s |
| `grasp_vnd` | `grasp_i3_rcl2_lsp1` | 1/3 | 2.415954% | 1766.8 | 0.030528s |
| `grasp_vnd` | `grasp_i5_rcl3_lsp1` | 1/3 | 1.017350% | 3228.2 | 0.062225s |
| `memetic` | `memetic_p6_i1_lp1` | 0/3 | 35.018587% | 71.2 | 0.001070s |
| `memetic` | `memetic_p10_i2_lp1` | 0/3 | 15.710231% | 198.0 | 0.002658s |
| `memetic` | `memetic_p20_i3_lp1` | 0/3 | 11.906553% | 539.7 | 0.006902s |

## Interpretation

The grid confirms that `solution_cost_calls` scales predictably with the
intended parameter increases, but also shows that the tested GRASP+VND settings
use substantially more complete objective evaluations than the small memetic
settings. The closest mean-evaluation pair in this grid is:

- `grasp_i1_rcl2_lsp1`: `576.5` mean evaluations;
- `memetic_p20_i3_lp1`: `539.7` mean evaluations.

That pair is a reasonable first candidate for a narrow equal-budget pilot, but
it should be rerun with more seeds and more instances before drawing
algorithmic conclusions.

## Limitations

- Only three 10-city non-Euclidean instances are included.
- Only two runs per instance/configuration are included.
- The grid uses complete `solution_cost` calls only; direct edge-cost probes
  and DP transition states are not counted.
- Configurations are intentionally small and are not tuned.
- Euclidean rows remain excluded because `EUC_2D`/`VECTOR` semantics are still
  unresolved.

## Next Step

The first pilot from this grid is documented in
`docs/reproducibility/approx-budget-pilot-report.md`. It confirms that the
candidate pair is not truly equal-budget on the full 17-instance subset because
GRASP's observed mean evaluations are about `1.95x` the memetic setting.

The next step is to enforce a hard evaluation or wall-clock budget, or to refine
the parameter pair until observed evaluations are closer across the full subset.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_budget_calibration_grid
python scripts/run_budget_calibration_grid.py --help
python scripts/run_budget_calibration_grid.py
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- budget calibration grid test: 1 passed;
- raw rows: 36;
- summary rows: 6.
- full Python unit suite: 54 passed;
- Rust unit suite: 6 passed.
