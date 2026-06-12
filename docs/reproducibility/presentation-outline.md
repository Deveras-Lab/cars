# Presentation Outline

Date: 2026-05-22

## Title

Partial Reproducibility Audit of a CaRS Variant: What We Recovered, Rebuilt,
Validated, and Could Not Yet Confirm

## Slide 1 - Research Question

Question:

- Can we reproduce the computational results of the SBPO 2025 CaRS-variant
  paper using public artifacts?

Position:

- Full reproduction was not possible from public artifacts alone.
- A strong partial audit was possible.

## Slide 2 - What the Paper Studies

Explain briefly:

- CaRS combines a route over cities with rental-car choices.
- The solution cost includes travel plus car-return costs.
- The studied variant changes base-city and car-return restrictions.
- The paper compares GLPK model results and a memetic algorithm over Euclidean
  and non-Euclidean instances.

## Slide 3 - Artifact Recovery

Show:

- Original paper data URL is no longer live.
- Internet Archive capture exposed the benchmark archive.
- 100 `.car` instances recovered.
- 58/58 paper benchmark rows matched local filenames.

Key line:

- "Recovered data is plausible and useful, but not author-checksummed."

## Slide 4 - Local Implementation

Show:

- Python parser/evaluator/exact/heuristic.
- Rust parser/evaluator/exact/heuristic.
- Local GLPK 5.0 installed.
- Exact dynamic programming used as independent validator for small instances.

Key line:

- "Exact checks are stronger evidence than heuristic comparisons."

## Slide 5 - Non-Euclidean Validation

Show:

- 17 non-Euclidean rows checked up to 14 cities.
- 11/17 matched paper GLPK exactly.
- 6/17 improved paper GLPK where paper reported nonzero gap.
- 17/17 matched paper memetic minima.

Interpretation:

- Non-Euclidean path is the strongest anchored validation track.

## Slide 6 - Euclidean Blocker

Show:

- 17 Euclidean rows checked up to 14 cities.
- 0/17 matched paper GLPK.
- 17/17 were below paper GLPK.

Interpretation:

- Not a valid improvement claim.
- It indicates unresolved `EUC_2D`/`VECTOR` conversion semantics.

## Slide 7 - Reduced Benchmark

Show:

- Python: 30 runs, population 50, 10 iterations, 696.41 seconds.
- Rust: 30 runs, population 50, 10 iterations, 25.87 seconds.
- Rust observed best <= paper GLPK on 53/58 rows.

Careful framing:

- "Benchmark results are secondary evidence because settings are reduced and
  Euclidean interpretation is unresolved."

## Slide 8 - Literature Context

Show:

- CaRS literature evolved from memetic/evolutionary heuristics to corrected
  formulations and variants.
- Repeated formulation/linearization papers make model details scientifically
  important.
- The exact/heuristic hybrid direction is consistent with the field.

Use:

- `docs/literature/state-of-art-review.md`
- `docs/literature/literature-ledger.md`

## Slide 9 - Scientific Claims

Safe claims:

- Benchmark archive recovered.
- Non-Euclidean model path is the strongest anchored validation track.
- Euclidean conversion unresolved.
- Original source code and exact model files are still missing.

Unsafe claims:

- Full paper reproduced.
- Paper is wrong.
- Euclidean rows improved.

## Slide 10 - What We Need Next

Ask authors/maintainers for:

- Euclidean conversion formula or generator.
- Original GLPK model files.
- Original memetic source code.
- Raw solver logs.
- Raw benchmark run logs.

## Slide 11 - Conclusion

Suggested close:

> The audit did not merely fail or succeed. It narrowed the problem.
> Non-Euclidean explicit-matrix results provide strong local benchmark
> compatibility evidence from recovered public artifacts; Euclidean paper
> equivalence depends on missing conversion semantics. That is actionable
> scientific evidence for a new, traceable benchmark.

## Backup Slide - Numeric Summary

- Paper rows: 58.
- Recovered instances: 100.
- Paper-row file coverage: 58/58.
- Extracted zero-gap paper rows: 36.
- Rust exact non-Euclidean checked rows: 17.
- Rust exact Euclidean checked rows: 17.
- Literature review: 30+ papers.
