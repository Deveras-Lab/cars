# Reproducibility Artifact Index

Date: 2026-05-22

## Reports

- Planning report:
  `docs/reproducibility/2026-05-22-presentation-package-plan.md`
- Executive report:
  `docs/reproducibility/reproducibility-executive-report.md`
- Technical audit:
  `docs/reproducibility/technical-audit-report.md`
- Limitations:
  `docs/reproducibility/limitations-and-threats-to-validity.md`
- EUC_2D/VECTOR semantics sweep:
  `docs/reproducibility/euc2d-vector-semantics-sweep-report.md`
- Presentation outline:
  `docs/reproducibility/presentation-outline.md`
- Earlier reproduction report:
  `docs/reproduction/benchmark-report.md`
- Rust/GLPK pass report:
  `docs/reproduction/rust-glpk-pass-report.md`

## Literature Reports

- State-of-art review:
  `docs/literature/state-of-art-review.md`
- Literature ledger:
  `docs/literature/literature-ledger.md`
- Claims table:
  `docs/literature/claims-table.md`
- Search log:
  `docs/literature/search-log.md`
- Source ledger:
  `literature/notes/source-ledger.md`

## Paper Sources

- Paper PDF:
  `paper/source/Tema11-1---87f1b3c3-7173-4d5b-9bf2-8fdfe3ec5a74.pdf`
- Extracted paper text:
  `paper/extracted/paper.txt`
- Paper DOI:
  https://doi.org/10.59254/sbpo-2025-212586

## Data

- Recovered archive:
  `data/raw/Instancias-CaRS.zip`
- Archive SHA256:
  `c8ca066e29f11f6f737a020d6521595b8f0009401d1414de10a3b2e8bd24169b`
- Extracted instances:
  `data/instances/`
- Instance inventory:
  `data/processed/instance_inventory.csv`
- Extracted Euclidean paper table:
  `data/processed/paper_results_euclidean.csv`
- Extracted non-Euclidean paper table:
  `data/processed/paper_results_noneuclidean.csv`

## Python Code

- Parser:
  `src/graph_optimization/parser.py`
- Objective and feasibility:
  `src/graph_optimization/cars.py`
- Exact DP:
  `src/graph_optimization/exact.py`
- Memetic heuristic:
  `src/graph_optimization/memetic.py`
- Results helpers:
  `src/graph_optimization/results.py`
- Tests:
  `tests/`

## Rust Code

- Crate:
  `Cargo.toml`
- Parser:
  `rust/src/parser.rs`
- Objective and feasibility:
  `rust/src/cars.rs`
- Exact DP:
  `rust/src/exact.rs`
- Memetic heuristic:
  `rust/src/memetic.rs`
- Exact CLI:
  `rust/src/bin/cars_exact.rs`
- Benchmark CLI:
  `rust/src/bin/cars_benchmark.rs`
- Inspect CLI:
  `rust/src/bin/cars_inspect.rs`

## Execution Outputs

Python exact and benchmark outputs:

- `experiments/runs/exact_dp_noneuclidean_upto12.csv`
- `experiments/runs/exact_dp_euclidean_upto10.csv`
- `experiments/runs/memetic_p50_i10_r30.csv`
- `experiments/runs/comparison_memetic_p50_i10_r30.csv`

Rust exact and benchmark outputs:

- `experiments/runs/rust_exact_noneuclidean_upto12.csv`
- `experiments/runs/rust_exact_noneuclidean_upto13.csv`
- `experiments/runs/rust_exact_noneuclidean_upto14.csv`
- `experiments/runs/rust_exact_euclidean_upto10.csv`
- `experiments/runs/rust_exact_euclidean_upto14.csv`
- `experiments/runs/rust_memetic_smoke_r3_i5_p30_l10.csv`
- `experiments/runs/rust_memetic_p50_i10_r30.csv`
- `experiments/runs/comparison_rust_memetic_p50_i10_r30.csv`

EUC_2D/VECTOR sweep outputs:

- `experiments/euc2d_vector_semantics_2026-05-22/RUN.md`
- `experiments/euc2d_vector_semantics_2026-05-22/primary_focus_summary.csv`
- `experiments/euc2d_vector_semantics_2026-05-22/primary_focus_details.csv`
- `experiments/euc2d_vector_semantics_2026-05-22/orientation_focus_summary.csv`
- `experiments/euc2d_vector_semantics_2026-05-22/orientation_focus_details.csv`
- `experiments/euc2d_vector_semantics_2026-05-22/broad_focus_summary.csv`
- `experiments/euc2d_vector_semantics_2026-05-22/broad_focus_details.csv`
- `experiments/euc2d_vector_semantics_2026-05-22/structural_core_10_summary.csv`
- `experiments/euc2d_vector_semantics_2026-05-22/structural_core_10_details.csv`

## Reproduction Status by Evidence Type

| Evidence type | Status | Notes |
| --- | --- | --- |
| Paper PDF/text | Present | Local PDF and extracted text preserved. |
| Paper tables | Present | Converted to CSV. |
| Benchmark archive | Recovered | Archived source, checksum recorded. |
| Instance coverage | Complete for paper rows | 58/58 benchmark rows have matching files. |
| Non-Euclidean exact checks | Strong | 17 rows up to 14 cities checked; zero-gap rows match. |
| Euclidean exact checks | Unresolved | 17/17 checked rows below paper values. |
| EUC_2D/VECTOR sweep | No matching semantics found | Best broad candidate matched 1/9 rows up to 12 cities. |
| GLPK binary | Available | Built locally from GNU GLPK 5.0. |
| Original GLPK model | Missing | Not public in recovered artifacts. |
| Original memetic source | Missing | Local implementation is independent. |
| Literature review | Present | 30+ papers with source links and relevance labels. |

## Commands for Rechecking

```bash
PYTHONPATH=src python -m unittest discover -s tests
cargo fmt --check
cargo test --release
cargo run --release --bin cars_exact -- --max-cities 14 --class-filter noneuclidean --max-states 25000000
cargo run --release --bin cars_exact -- --max-cities 14 --class-filter euclidean --max-states 25000000
```
