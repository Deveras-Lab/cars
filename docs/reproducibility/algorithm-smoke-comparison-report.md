# Algorithm Smoke Comparison Report

Date: 2026-06-12

## Scope

This report consolidates the current smoke-scale algorithm outputs for the CaRS
research platform. It normalizes deterministic local search, fixed-route
reoptimization, ILS, GRASP+VND, and local-search ablation rows into one long
table and one summary table.

Evidence label: `new_heuristic_result`.

Analysis scope: `smoke_scale_exploratory`. This is a navigation artifact for
choosing the next experiment cycle, not a competitive benchmark or statistical
claim.

## Command

```bash
python scripts/compare_smoke_algorithms.py
```

Outputs:

```text
experiments/runs/algorithm_smoke_comparison.csv
experiments/runs/algorithm_smoke_comparison_summary.csv
```

The command reads existing smoke outputs and does not rerun the algorithms.

## Inputs

- `experiments/runs/local_search_smoke.csv`
- `experiments/runs/local_search_ablation.csv`
- `experiments/runs/fixed_route_reopt_smoke.csv`
- `experiments/runs/ils_smoke_summary.csv`
- `experiments/runs/grasp_vnd_smoke_summary.csv`
- `experiments/runs/rust_exact_noneuclidean_upto14.csv`
- `data/processed/paper_results_noneuclidean.csv`

All normalized rows are from the six non-Euclidean validation instances listed
in the baseline manifest.

## Main Algorithm Summary

| Algorithm | Instances | Runs | Exact matches | Best observed | Mean gap to exact | Mean time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `grasp_vnd` | 6 | 18 | 6 | 6 | 0.000000% | 0.242818s |
| `fixed_route_reopt` | 6 | 6 | 0 | 0 | 51.024882% | 0.000540s |
| `ils` | 6 | 18 | 0 | 0 | 57.227507% | 0.002840s |
| `local_search_default` | 6 | 6 | 0 | 0 | 107.447168% | 0.000104s |

`best_observed` counts how many instance rows match the best cost observed
among all normalized smoke algorithms in this comparison. In this smoke data,
GRASP+VND is also equal to the Rust exact reference on all six instances.

## Ablation Signals

The local-search ablation remains useful mainly as component evidence:

| Ablation config | Mean gap to exact | Best gap to exact | Mean work units |
| --- | ---: | ---: | ---: |
| `fixed_route_reopt` | 51.024882% | 4.901961% | 2.00 |
| `car_moves` | 78.091682% | 4.901961% | 14.67 |
| `car_moves_with_reopt` | 78.091682% | 4.901961% | 14.67 |
| `default_combo` | 107.447168% | 58.271237% | 5.50 |
| `edge_reassign` | 107.767878% | 4.901961% | 14.67 |

The strongest signal is that route construction plus fixed-route car/segment
reoptimization is more promising than applying simple route moves to the
sequential starting tour. This supports prioritizing GRASP+VND and improving
ILS initialization/intensification rather than over-investing in isolated route
moves from weak starts.

## Interpretation

GRASP+VND is the best current smoke candidate for the next non-Euclidean
experiment cycle. Fixed-route reoptimization is a useful intensification
component, but by itself it only optimizes car and segment choices for a fixed
route and therefore cannot close route-quality gaps.

ILS currently underperforms GRASP+VND on this smoke set. That should be treated
as an implementation and design signal: the next ILS cycle should test stronger
initial construction, larger perturbation schedules, and explicit fixed-route
reoptimization after each accepted route perturbation.

## Limitations

- Only six small non-Euclidean instances are included.
- GRASP+VND and ILS use only 3 runs per instance.
- The algorithms were not tuned under a controlled parameter protocol.
- The timing values are smoke-run timings, not hardware-normalized benchmark
  results.
- No confidence intervals or paired statistical tests are justified yet.
- Euclidean instances are deliberately excluded because `EUC_2D`/`VECTOR`
  semantics remain unresolved.

## Validation

Commands run for this comparison cycle:

```bash
python -m unittest tests.test_experiment_analysis
python -m unittest discover -s tests
python scripts/compare_smoke_algorithms.py
cargo test --release
```

Observed outputs:

- new experiment-analysis tests: 4 passed;
- full Python unit suite: 37 passed;
- Rust unit suite: 6 passed;
- normalized comparison rows: 84;
- algorithm summary rows: 14.
