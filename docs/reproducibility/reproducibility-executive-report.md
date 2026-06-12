# Reproducibility Executive Report

Date: 2026-05-22

Target paper:

- Title: Mathematical model and memetic algorithm for a variant of the Traveling
  Car Renter Problem
- Venue/source: SBPO 2025 proceedings
- DOI: https://doi.org/10.59254/sbpo-2025-212586

## Bottom Line

This workspace achieved a partial, scientifically useful reproduction audit.

The strongest result is for the non-Euclidean instances. The recovered
non-Euclidean `.car` files, the local parser, the CaRS objective implementation,
and the Rust exact dynamic-programming solver are mutually consistent with the
paper tables on all checked zero-gap small instances. On nonzero-gap
non-Euclidean rows up to 14 cities, the Rust exact solver finds values equal to
the paper memetic minima and below the paper GLPK feasible values, which is
consistent with the paper's claim that GLPK did not close those instances.

The Euclidean side is not reproduced. The local implementation finds exact
values below the paper's GLPK and memetic values on every checked Euclidean
instance up to 14 cities. That means the current `EUC_2D`/`VECTOR` conversion is
not aligned with the conversion used for the paper tables, or the recovered data
does not encode the Euclidean instances exactly as interpreted by the paper.

A later `EUC_2D`/`VECTOR` sweep tested alternate rounding, vector direction,
return-rate, returnability, fixed-start, and no-car-reuse interpretations. The
best broad candidate matched only 1 of 9 Euclidean rows up to 12 cities, so no
tested simple semantic variant should replace the production parser.

Therefore, the defensible presentation claim is:

> We recovered the benchmark archive, implemented independent Python and Rust
> artifacts, validated the non-Euclidean model path strongly, and isolated the
> remaining reproducibility blocker to the Euclidean `EUC_2D`/`VECTOR` instance
> interpretation. We cannot claim full reproduction without the original
> generator/source code or author confirmation.

## Achieved

- Initialized a git repository for the workspace.
- Preserved the paper PDF and extracted text.
- Extracted paper benchmark tables to CSV.
- Recovered the CaRSLIB archive through the Internet Archive.
- Extracted 100 `.car` instance files:
  - 50 Euclidean.
  - 50 non-Euclidean.
- Matched all 58 benchmark rows from the paper to local instance files.
- Implemented a Python parser, evaluator, exact checker, and memetic heuristic.
- Installed GLPK 5.0 locally as `glpsol`.
- Implemented a Rust parser, evaluator, exact dynamic-programming solver, and
  memetic heuristic.
- Ran Python and Rust tests.
- Ran reduced Python and Rust benchmarks over all 58 paper instances.
- Ran Rust exact checks up to 14 cities for both Euclidean and non-Euclidean
  classes.
- Built this report package and a state-of-art literature review.
- Ran an `EUC_2D`/`VECTOR` semantics sweep and rejected simple alternate
  conversions as explanations for the Euclidean mismatch.

## Key Quantitative Evidence

Paper table extraction:

- 58 total benchmark rows:
  - 29 Euclidean.
  - 29 non-Euclidean.
- Paper rows with zero GLPK gap:
  - 25 Euclidean.
  - 11 non-Euclidean.
- The paper conclusion says GLPK solved 37 instances exactly, but the extracted
  tables show 36 zero-gap rows. This is an internal discrepancy to mention.

Recovered data:

- Archive: `data/raw/Instancias-CaRS.zip`
- SHA256:
  `c8ca066e29f11f6f737a020d6521595b8f0009401d1414de10a3b2e8bd24169b`
- Extracted instance files: 100.
- Paper row coverage: 58/58 rows have matching local `.car` files.

Rust exact non-Euclidean check:

- Output: `experiments/runs/rust_exact_noneuclidean_upto14.csv`
- Rows checked: 17.
- Matched paper GLPK values: 11/17.
- Improved paper GLPK values: 6/17.
- Worse than paper GLPK values: 0/17.
- Matched paper memetic minima for the checked non-Euclidean rows: 17/17.
- Interpretation: strong evidence that the non-Euclidean parsing and model
  objective are correct.

Rust exact Euclidean check:

- Output: `experiments/runs/rust_exact_euclidean_upto14.csv`
- Rows checked: 17.
- Matched paper GLPK values: 0/17.
- Below paper GLPK values: 17/17.
- Interpretation: the Euclidean conversion is not reproduced.

Reduced Rust benchmark:

- Output: `experiments/runs/rust_memetic_p50_i10_r30.csv`
- Comparison: `experiments/runs/comparison_rust_memetic_p50_i10_r30.csv`
- Settings: 30 runs, population 50, 10 iterations.
- Runtime: 25.87 seconds summed over rows.
- Observed best <= paper memetic minimum: 47/58 rows.
- Observed best <= paper GLPK value: 53/58 rows.

Reduced Python benchmark:

- Output: `experiments/runs/memetic_p50_i10_r30.csv`
- Comparison: `experiments/runs/comparison_memetic_p50_i10_r30.csv`
- Settings: 30 runs, population 50, 10 iterations.
- Runtime: 696.41 seconds summed over rows.
- Observed best <= paper memetic minimum: 50/58 rows.
- Observed best <= paper GLPK value: 53/58 rows.

## What Should Be Presented Carefully

The benchmark minima beating the paper on Euclidean rows are not a success
signal. Because exact Euclidean costs are also below the paper values, those
rows indicate a mismatch in instance interpretation.

The non-Euclidean rows are much stronger evidence. They use explicit cost
matrices, and the exact solver reproduces the paper's zero-gap GLPK results on
the checked subset. Where the paper GLPK had nonzero gaps, the Rust exact solver
improves those GLPK values and matches the paper memetic minima.

The local memetic algorithms are independent implementations, not source-level
rebuilds of the authors' code. They are useful for audit and comparison, but
they cannot prove that the original implementation behaved identically.

## Presentation Narrative

1. The paper's public data URL is no longer live, but the benchmark archive was
   recovered from the Internet Archive.
2. The recovered archive gave enough material to implement independent parsers,
   validators, and benchmarks.
3. Non-Euclidean explicit-matrix instances provide strong compatibility
   evidence under the recovered data and local model implementation.
4. Euclidean instances expose a precise unresolved reproducibility gap:
   `EUC_2D`/`VECTOR` conversion.
5. This is not a binary reproduction verdict; it is a useful audit and the
   basis for a new benchmark that identifies exactly which assumptions still
   need primary-source evidence.

## Recommended Next Step

Ask the paper authors, or the maintainers of the original CaRSLIB archive, for:

- the original Euclidean instance generator,
- the original `EUC_2D`/`VECTOR` conversion formula,
- the original GLPK model files,
- the original memetic source or parameter file,
- raw GLPK logs for the 58 paper rows.

Those artifacts would determine whether the Euclidean mismatch is caused by our
conversion, a benchmark-generation difference, or a table/reporting issue.
