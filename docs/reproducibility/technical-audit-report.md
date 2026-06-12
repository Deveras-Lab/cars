# Technical Audit Report

Date: 2026-05-22

## Scope

This report documents the technical state of the local reproducibility
workspace for the SBPO 2025 CaRS-variant paper. It emphasizes traceable
artifacts, executed commands, and scientific limits.

## Source Artifacts

Primary local inputs:

- Paper PDF:
  `paper/source/Tema11-1---87f1b3c3-7173-4d5b-9bf2-8fdfe3ec5a74.pdf`
- Extracted paper text:
  `paper/extracted/paper.txt`
- Extracted Euclidean table:
  `data/processed/paper_results_euclidean.csv`
- Extracted non-Euclidean table:
  `data/processed/paper_results_noneuclidean.csv`
- Recovered benchmark archive:
  `data/raw/Instancias-CaRS.zip`
- Instance inventory:
  `data/processed/instance_inventory.csv`

Web/source ledger:

- `literature/notes/source-ledger.md`

The original paper data URL is not currently live. The benchmark archive was
recovered from an Internet Archive capture of the old DIMAp/LAE CaRS page.

## Implemented Software

Python implementation:

- Parser: `src/graph_optimization/parser.py`
- Objective and feasibility checks: `src/graph_optimization/cars.py`
- Exact dynamic-programming validator: `src/graph_optimization/exact.py`
- Memetic heuristic: `src/graph_optimization/memetic.py`
- Paper-table loading/comparison helpers:
  `src/graph_optimization/results.py`
- Unit tests: `tests/`

Rust implementation:

- Crate: `Cargo.toml`
- Parser: `rust/src/parser.rs`
- Objective and feasibility checks: `rust/src/cars.rs`
- Exact dynamic-programming validator: `rust/src/exact.rs`
- Memetic heuristic: `rust/src/memetic.rs`
- Result-table helpers: `rust/src/results.rs`
- Exact CLI: `rust/src/bin/cars_exact.rs`
- Benchmark CLI: `rust/src/bin/cars_benchmark.rs`
- Inspect CLI: `rust/src/bin/cars_inspect.rs`

GLPK:

- Installed locally from GNU GLPK 5.0.
- Install prefix: `/home/deveras/.local/opt/glpk-5.0`
- Executable symlink: `/home/deveras/.local/bin/glpsol`
- The install is documented in `docs/reproduction/rust-glpk-pass-report.md`.

## Model Interpretation Implemented Locally

The local solution representation is:

- A Hamiltonian cycle over all cities.
- One car assigned to each cycle edge.
- A maximal run of edges using the same car is a rental segment.
- Every rental segment must end in an allowed return city.
- Objective value is travel cost plus the return fee for each rental segment.

The strongest validation of this interpretation is the non-Euclidean exact
check, because non-Euclidean instances store explicit matrices rather than
requiring a derived Euclidean/vector conversion.

## Exact Validation

Rust exact non-Euclidean command:

```bash
cargo run --release --bin cars_exact -- --max-cities 14 --class-filter noneuclidean --max-states 25000000 \
  > experiments/runs/rust_exact_noneuclidean_upto14.csv
```

Result:

- 17 rows checked.
- 11 rows matched the paper GLPK value.
- 6 rows improved the paper GLPK value.
- 0 rows were worse than the paper GLPK value.

The six improvements were exactly on rows where the paper table reported a
nonzero GLPK gap:

- `Libia14n`: local exact 744, paper GLPK 745.
- `BrasilRJ14n`: local exact 167, paper GLPK 168.
- `Mongolia13n`: local exact 799, paper GLPK 804.
- `Indonesia14n`: local exact 843, paper GLPK 848.
- `Ira13n`: local exact 989, paper GLPK 1010.
- `Mexico14n`: local exact 950, paper GLPK 959.

Interpretation:

- For zero-gap non-Euclidean rows, the local exact solver agrees with the paper.
- For nonzero-gap rows, the local exact solver finds better feasible values and
  matches the paper memetic minima.
- This is coherent with the paper's GLPK gap reporting.

Rust exact Euclidean command:

```bash
cargo run --release --bin cars_exact -- --max-cities 14 --class-filter euclidean --max-states 25000000 \
  > experiments/runs/rust_exact_euclidean_upto14.csv
```

Result:

- 17 rows checked.
- 0 rows matched the paper GLPK value.
- 17 rows were below the paper GLPK value.

Interpretation:

- This is not plausible as a pure algorithmic improvement on rows where the
  paper reports zero GLPK gap.
- The Euclidean instance conversion is therefore unresolved.

## Heuristic Benchmark

The paper's full settings were 30 runs, population 150, and 100 iterations. The
local reduced benchmark kept 30 runs but used population 50 and 10 iterations to
make repeated audit runs practical.

Python reduced benchmark:

```bash
PYTHONPATH=src python scripts/run_benchmark.py --runs 30 --iterations 10 --population 50 --instances paper \
  --output experiments/runs/memetic_p50_i10_r30.csv
PYTHONPATH=src python scripts/compare_benchmark.py experiments/runs/memetic_p50_i10_r30.csv \
  --output experiments/runs/comparison_memetic_p50_i10_r30.csv
```

Python result:

- 58 rows.
- Runtime sum: 696.41 seconds.
- Observed best <= paper memetic minimum: 50/58.
- Observed best <= paper GLPK value: 53/58.

Rust reduced benchmark:

```bash
cargo run --release --bin cars_benchmark -- --runs 30 --iterations 10 --population 50 \
  --output experiments/runs/rust_memetic_p50_i10_r30.csv
PYTHONPATH=src python scripts/compare_benchmark.py experiments/runs/rust_memetic_p50_i10_r30.csv \
  --output experiments/runs/comparison_rust_memetic_p50_i10_r30.csv
```

Rust result:

- 58 rows.
- Runtime sum: 25.87 seconds.
- Observed best <= paper memetic minimum: 47/58.
- Observed best <= paper GLPK value: 53/58.

Interpretation:

- Rust is the preferred path for further experiments because it is much faster.
- The heuristic benchmark is not the main scientific proof; exact checks are the
  stronger evidence for parsing and objective correctness.
- Euclidean benchmark comparisons must be excluded from success claims until the
  conversion issue is resolved.

## Suspected Root Cause

The current best explanation is a Euclidean `EUC_2D`/`VECTOR` conversion
mismatch.

Evidence:

1. Non-Euclidean `.car` files store explicit matrices.
2. Exact non-Euclidean checks match paper zero-gap GLPK values.
3. Exact non-Euclidean checks improve only rows where the paper reported GLPK
   gaps.
4. Euclidean `.car` files require conversion from coordinates/vectors.
5. Exact Euclidean checks are below paper GLPK values on every checked row.

Therefore, the high-level CaRS model and rental-segment interpretation are
probably correct, while the Euclidean conversion formula remains the unresolved
point.

## EUC_2D/VECTOR Sweep

A follow-up sweep tested whether a plausible alternate Euclidean conversion
could reproduce the paper's Euclidean GLPK values.

Report:

- `docs/reproducibility/euc2d-vector-semantics-sweep-report.md`

Result:

- Primary documented-formula variants: best 1/9 matches up to 12 cities.
- Direction-reversal variants: best 1/9 matches up to 12 cities.
- Broad edge-vector variants: best 1/9 matches up to 12 cities.
- Reduced structural controls on 10-city rows: best 0/3 matches.

Interpretation:

- Do not change the production parser.
- The unresolved Euclidean issue is not explained by simple rounding,
  source/target reversal, return-rate formula, odd-city convention, fixed-start
  assumption, or no-car-reuse assumption.
- The next evidence needs to be primary: generator, model input files, raw GLPK
  logs, or author confirmation.

## Paper Discrepancy

The paper conclusion states that GLPK found exact solutions for 37 instances.
The extracted tables contain 36 zero-gap rows:

- 25 Euclidean rows.
- 11 non-Euclidean rows.

This is a reportable discrepancy. It might be a table-extraction issue, a
rounding/reporting issue, or an error in the paper text. It should not be
presented as misconduct or proof that the paper is wrong.

## Audit Verdict

The non-Euclidean explicit-matrix track is strong enough to present as local
benchmark compatibility evidence under the recovered data and documented local
semantics.

The Euclidean paper-equivalence question is unresolved and should be presented
as an identified reproducibility blocker for the earlier-paper comparison, not
as a blocker for using the local benchmark under documented semantics.

The local implementation is useful for scientific audit, future exact checks,
and presentation preparation, but it is not a full replication of the original
GLPK and C++ memetic code.
