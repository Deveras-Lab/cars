# Reproduction Plan

Current framing note, added 2026-06-12: this is a historical audit artifact.
The active project is now treated as an original CaRS benchmark and research
platform inspired by SBPO 2025, not as a full reproduction of the original
solver environment or Euclidean generation semantics.

## Scope

Reproduce, or at least independently audit, the computational experiment from the
SBPO 2025 CaRS-variant paper.

Current date of workspace completion: 2026-05-22.

## Completed

- Preserved the source PDF and extracted text.
- Converted Tables 1 and 2 into structured CSV files:
  - `data/processed/paper_results_euclidean.csv`
  - `data/processed/paper_results_noneuclidean.csv`
- Added theory notes for the variant and the local solution representation.
- Added Python support code for solution validation, segment extraction, and cost
  evaluation.
- Added result-table loading and summary helpers.
- Added unit tests.
- Downloaded and extracted the recovered CaRSLIB archive.
- Added a parser, exact-DP validation helper, independent memetic heuristic, and
  benchmark/comparison scripts.
- Ran a reduced 30-run benchmark over all 58 paper instances.
- Wrote the reproduction report in `docs/reproduction/benchmark-report.md`.

## Data Acquisition

The paper points to:

```text
http://www.dimap.ufrn.br/lae/en/projects/CaRS.php
```

The current page is unavailable, but an Internet Archive snapshot of the old
LAE/DIMAp page exposes `Instancias-CaRS.zip`. It has been downloaded to
`data/raw/Instancias-CaRS.zip` and extracted into `data/instances/`.

## Instance Acquisition Checklist

1. Search for a mirrored CaRSLIB or CaRS benchmark archive.
2. Check author/project pages for downloadable files.
3. If no public archive is available, contact the paper authors or maintainers.
4. Store original archives under `data/raw/`.
5. Extract normalized instance files under `data/instances/`.
6. Record checksums and source URLs in `literature/notes/source-ledger.md`.

## Implementation Checklist After Instances Arrive

1. Add an instance parser that produces `CarsInstance`.
2. Add parser tests using one small hand-built fixture and one real instance.
3. Implement a GLPK model generator or Pyomo/MIP adapter.
4. Implement the memetic algorithm:
   - greedy initial population,
   - multi-operator local search,
   - elite population,
   - 1X-style recombination,
   - repair for repeated cities and invalid return cities.
5. Run a small smoke benchmark first.
6. Compare new results against the extracted CSV tables.

Items 1, 2, 4, 5, and 6 now have an implementation. Item 3 remains limited by
source availability rather than solver availability: `glpsol` has since been
installed locally from GNU GLPK 5.0, but the original GLPK model files from the
paper are not public in the recovered artifacts. A direct exact
dynamic-programming solver was added for small-instance validation, but it is
not the GLPK model from the paper.

Benchmark outputs from the completed reduced run:

- `experiments/runs/exact_dp_noneuclidean_upto12.csv`
- `experiments/runs/exact_dp_euclidean_upto10.csv`
- `experiments/runs/memetic_p50_i10_r30.csv`
- `experiments/runs/comparison_memetic_p50_i10_r30.csv`
- `experiments/runs/rust_exact_noneuclidean_upto14.csv`
- `experiments/runs/rust_exact_euclidean_upto14.csv`
- `experiments/runs/rust_memetic_p50_i10_r30.csv`
- `experiments/runs/comparison_rust_memetic_p50_i10_r30.csv`

The Rust/GLPK follow-up pass is documented in
`docs/reproduction/rust-glpk-pass-report.md`.

A presentation-oriented report package is documented in
`docs/reproducibility/`, and the state-of-art literature review is documented in
`docs/literature/`.

## Verification Criteria

The reproduction should report:

- Number of instances successfully parsed.
- Exact solver status per instance.
- Best, mean, frequency, and runtime for 30 heuristic runs per instance.
- Difference from the paper tables.
- Hardware and software versions used.

## Paper/Table Discrepancy

The conclusion states that GLPK found exact solutions for 37 instances. The
extracted Tables 1 and 2 show 36 rows with `GAP (%) = 0`:

- 25 Euclidean rows.
- 11 non-Euclidean rows.

Keep this as an audit item until the authors' raw outputs or model logs are
available.
