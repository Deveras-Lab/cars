# GraphOptimization

Research and reproduction workspace for the SBPO 2025 CaRS paper:

> Mathematical model and memetic algorithm for a variant of the Traveling Car Renter Problem

The local source of truth is the extracted paper text in `paper/extracted/paper.txt`.
This workspace now separates source capture, theory notes, benchmark-result extraction,
and reusable code for validating/evaluating candidate solutions for the variant.

## Current Status

- Paper PDF and extracted text are present.
- Paper benchmark tables have been converted to CSV in `data/processed/`.
- The original CaRS benchmark archive was recovered from the Internet Archive
  copy of the old DIMAp/LAE page and extracted under `data/instances/`.
- `literature/sources/cars_page.html` is a saved 404 page for the current DIMAp data URL.
- `literature/sources/proceedings_212586.html` is a saved CAPTCHA page, not useful evidence.

The workspace can parse CaRSLIB instances, run the implemented memetic heuristic,
run a small exact dynamic-programming solver for validation, and compare output
against the paper's extracted benchmark tables.

Completed reproduction notes are in:

- `docs/reproduction/benchmark-report.md`
- `docs/reproduction/rust-glpk-pass-report.md`
- `docs/reproducibility/reproducibility-executive-report.md`
- `docs/reproducibility/technical-audit-report.md`
- `docs/literature/state-of-art-review.md`

## Layout

- `data/processed/` - extracted CSV tables from the paper.
- `docs/theory/` - problem definition and modeling notes.
- `docs/reproduction/` - original reproduction plan and execution reports.
- `docs/reproducibility/` - presentation-ready reproducibility reports.
- `docs/literature/` - state-of-art review, claims table, and paper ledger.
- `literature/notes/` - source ledger and citation notes.
- `paper/` - original PDF and extracted text.
- `src/graph_optimization/` - small Python support library.
- `tests/` - unit tests for the support library and result-table extraction.

## Quick Checks

From this directory:

```bash
PYTHONPATH=src python -m unittest discover -s tests
python scripts/summarize_results.py
python scripts/build_instance_inventory.py
PYTHONPATH=src python scripts/run_benchmark.py --runs 1 --iterations 10 --population 50
```

Expected high-level result summary:

- 29 Euclidean rows.
- 29 non-Euclidean rows.
- 58 total benchmark rows.

## Solver Note

`glpsol` is installed locally from GNU GLPK 5.0. The binary is available at
`/home/deveras/.local/bin/glpsol`.

The original GLPK model files from the paper are still unavailable, so the paper
model itself is not directly runnable. The local exact DP solver is useful for
small-instance checks, but it is not the paper's GLPK model.

The reduced benchmark completed on 2026-05-22 with 30 runs, population 50, and
10 iterations per paper instance. See
`experiments/runs/memetic_p50_i10_r30.csv` and
`experiments/runs/comparison_memetic_p50_i10_r30.csv`.

## Rust Implementation

A Rust implementation is available through Cargo:

```bash
cargo test --release
cargo run --release --bin cars_exact -- --max-cities 14 --class-filter noneuclidean --max-states 25000000
cargo run --release --bin cars_benchmark -- --runs 30 --iterations 10 --population 50
```

The detailed Rust/GLPK pass report is in
`docs/reproduction/rust-glpk-pass-report.md`.

## Presentation Reports

Presentation-ready reports are under `docs/reproducibility/`:

- `2026-05-22-presentation-package-plan.md`
- `reproducibility-executive-report.md`
- `technical-audit-report.md`
- `limitations-and-threats-to-validity.md`
- `euc2d-vector-semantics-sweep-report.md`
- `reproducibility-artifact-index.md`
- `presentation-outline.md`

The state-of-art literature review is under `docs/literature/` and covers 38
papers, with direct CaRS/TCRP papers separated from adjacent methodological
foundations.

## GLPK

`glpsol` was installed locally from GNU GLPK 5.0 under:

```text
/home/deveras/.local/opt/glpk-5.0
```

The executable is symlinked at `/home/deveras/.local/bin/glpsol`.
