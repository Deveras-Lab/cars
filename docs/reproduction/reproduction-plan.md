# Reproduction Plan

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

## Blocker

The original CaRS instance files are missing. The paper points to:

```text
http://www.dimap.ufrn.br/lae/en/projects/CaRS.php
```

The local saved copy of that page is a DIMAp 404 page. Without the benchmark
instances, the exact GLPK and memetic-algorithm experiments cannot be rerun.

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
