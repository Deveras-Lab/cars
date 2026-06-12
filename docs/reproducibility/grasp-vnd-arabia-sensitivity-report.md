# GRASP+VND Arabia14n Sensitivity Report

Date: 2026-06-12

## Scope

This report documents a focused GRASP+VND sensitivity check for `Arabia14n`,
the only exact-known non-Euclidean instance up to 14 cities that the first
candidate protocol did not solve to exact optimality.

Evidence label: `new_heuristic_result`.

Analysis scope: `sensitivity_experiment`. This is a targeted diagnostic for
the current heuristic design, not a full tuning study.

## Command

```bash
python scripts/run_grasp_vnd_arabia_sensitivity.py
```

Default outputs:

```text
experiments/runs/grasp_vnd_arabia14n_sensitivity_runs.csv
experiments/runs/grasp_vnd_arabia14n_sensitivity_summary.csv
```

Default settings:

- instance: `data/instances/noneuclidean/Arabia14n.car`;
- exact reference: `1129`, from `experiments/runs/rust_exact_noneuclidean_upto14.csv`;
- runs per configuration: 5;
- seed base: 20260612;
- tested factors: GRASP constructions, restricted candidate list size, and VND
  local-search passes.

## Results

| Configuration | Iterations | RCL | VND passes | Best | Gap | Exact runs | Mean | Mean time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `baseline_i20_rcl3_lsp1` | 20 | 3 | 1 | 1155 | 2.302923% | 0/5 | 1183.4 | 1.168023s |
| `more_iterations_i40_rcl3_lsp1` | 40 | 3 | 1 | 1129 | 0.000000% | 2/5 | 1150.2 | 2.467434s |
| `wider_rcl_i20_rcl5_lsp1` | 20 | 5 | 1 | 1159 | 2.657219% | 0/5 | 1196.0 | 0.995395s |
| `more_vnd_i20_rcl3_lsp2` | 20 | 3 | 2 | 1155 | 2.302923% | 0/5 | 1173.8 | 1.241158s |
| `combined_i40_rcl5_lsp2` | 40 | 5 | 2 | 1158 | 2.568645% | 0/5 | 1180.4 | 1.950786s |

## Interpretation

Increasing the number of GRASP constructions from 20 to 40 while keeping
`rcl_size=3` and one VND pass solved the residual `Arabia14n` case in 2 of 5
runs. In this small grid, widening the restricted candidate list to 5 and
increasing VND passes did not improve the best result.

The practical next configuration for the non-Euclidean candidate protocol is:

```text
iterations=40
rcl_size=3
local_search_passes=1
```

This should be tested on all 17 exact-known non-Euclidean instances before
claiming a stronger candidate protocol. The result is a parameter-direction
signal, not a final tuning conclusion.

## Scientific Status

This is a new heuristic sensitivity result. It does not change the reproduction
status of the paper, and it does not address the unresolved Euclidean
`EUC_2D`/`VECTOR` semantics.

## Validation

Commands run in this cycle:

```bash
python -m unittest tests.test_grasp_vnd_experiment
python scripts/run_grasp_vnd_arabia_sensitivity.py --help
python scripts/run_grasp_vnd_arabia_sensitivity.py
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- GRASP+VND experiment/sensitivity tests: 6 passed;
- sensitivity configurations: 5;
- raw run rows: 25;
- summary rows: 5.
- full Python unit suite: 43 passed;
- Rust unit suite: 6 passed.
