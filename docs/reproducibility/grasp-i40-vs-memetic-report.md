# GRASP+VND i40 Versus Memetic Baselines Report

Date: 2026-06-12

## Scope

This report compares the documented GRASP+VND `i40` candidate protocol against
the available memetic baselines on the exact-known non-Euclidean instances up
to 14 cities.

Evidence labels:

- GRASP+VND `i40`: `new_heuristic_result`;
- local reduced memetic outputs: `baseline_reference`;
- paper memetic minima: `paper_claim`/`baseline_reference`.

Analysis scope: `paired_baseline_comparison`.

The comparison is paired by instance, but it is not an equal-budget or
statistical superiority test. The implementations, languages, run counts, and
stopping parameters differ.

## Command

```bash
python scripts/compare_grasp_i40_memetic.py
```

Outputs:

```text
experiments/runs/grasp_i40_vs_memetic_exact_noneuclidean.csv
experiments/runs/grasp_i40_vs_memetic_exact_noneuclidean_summary.csv
```

Inputs:

- `experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_summary.csv`
- `experiments/runs/comparison_memetic_p50_i10_r30.csv`
- `experiments/runs/comparison_rust_memetic_p50_i10_r30.csv`

## Summary

| Method | Instances | Run budget | Exact matches | Mean gap | Worst gap | Time field |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `grasp_vnd_i40` | 17 | 10 | 17 | 0.000000% | 0.000000% | mean run time |
| `paper_memetic_min` | 17 | n/a | 17 | 0.000000% | 0.000000% | n/a |
| `python_memetic_p50_i10_r30` | 17 | 30 | 15 | 0.049946% | 0.736842% | total instance time |
| `rust_memetic_p50_i10_r30` | 17 | 30 | 15 | 0.158459% | 2.568645% | total instance time |

Pairwise relations using best objective value:

| Comparison | Better | Tie | Worse |
| --- | ---: | ---: | ---: |
| GRASP `i40` vs paper memetic minimum | 0 | 17 | 0 |
| GRASP `i40` vs Python reduced memetic | 2 | 15 | 0 |
| GRASP `i40` vs Rust reduced memetic | 2 | 15 | 0 |

GRASP `i40` improves over the Python reduced memetic on:

- `Chade12n`: `891` vs `892`;
- `Mexico14n`: `950` vs `957`.

GRASP `i40` improves over the Rust reduced memetic on:

- `Mongolia13n`: `799` vs `800`;
- `Arabia14n`: `1129` vs `1158`.

## Interpretation

On the 17 exact-known non-Euclidean small instances, GRASP+VND `i40` reaches
the exact value on every instance by best run. It therefore ties the paper
memetic minimum on this subset and improves over the current reduced local
memetic artifacts where those reduced runs miss the exact value.

This is useful evidence that GRASP+VND `i40` is a serious candidate algorithm
for the validated non-Euclidean track. It is not enough to claim algorithmic
superiority over the paper memetic algorithm, because the available local
memetic baselines are reduced-budget reproductions and the timing columns are
not directly comparable across Python, Rust, and the current Python GRASP
implementation.

## Limitations

- Only exact-known non-Euclidean instances up to 14 cities are included.
- GRASP uses 10 runs with 40 constructions per run; local memetic artifacts use
  30 runs, population 50, and 10 iterations.
- Python and Rust timing fields measure different implementations and should
  not be interpreted as normalized runtime comparisons.
- Euclidean rows are excluded because `EUC_2D`/`VECTOR` semantics remain
  unresolved.
- This comparison uses best values, not full paired seed-by-seed trajectories.

## Next Step

The next comparison should use an equalized budget or at least a shared budget
definition, for example objective evaluations or wall-clock budget, and should
include raw run-level records for both algorithms where available.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_experiment_analysis
python scripts/compare_grasp_i40_memetic.py --help
python scripts/compare_grasp_i40_memetic.py
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- experiment-analysis tests: 8 passed;
- paired rows: 17;
- summary rows: 4.
- full Python unit suite: 47 passed;
- Rust unit suite: 6 passed.
