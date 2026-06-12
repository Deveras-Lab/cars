# Benchmark Report

Date: 2026-05-22

Current framing note, added 2026-06-12: this report is a historical
reproduction-audit artifact. The active project is now treated as an original
CaRS benchmark and research platform inspired by SBPO 2025, not as a full
reproduction of the original solver environment or Euclidean generation
semantics.

## Scope

This report covers the local reproduction implementation for the SBPO 2025 paper
`Mathematical model and memetic algorithm for a variant of the Traveling Car
Renter Problem`.

Primary sources:

- Paper DOI: https://doi.org/10.59254/sbpo-2025-212586
- Archived LAE/DIMAp CaRS page:
  https://web.archive.org/web/20220305013803/https://dimap.ufrn.br/lae/en/projects/CaRS.php
- Recovered instance archive:
  https://web.archive.org/web/20250621005338/https://www.dimap.ufrn.br/lae/downloads/Instancias-CaRS.zip
- CaRSLIB format reference:
  https://livrozilla.com/doc/1530853/universidade-federal-do-rio-grande-do-norte-departamento-de

## Environment

- Host: Linux `deveras` 6.18.31-1-lts x86_64
- Python: 3.14.5
- Solver binaries found locally: none for GLPK/CBC/SCIP/HiGHS
- GLPK status: `glpsol` is not installed, so the paper's GLPK model was not
  rerun.

## Data

The original paper URL is currently unavailable, but the Internet Archive copy of
the old LAE/DIMAp project page exposed `Instancias-CaRS.zip`.

- Downloaded archive: `data/raw/Instancias-CaRS.zip`
- SHA256: `c8ca066e29f11f6f737a020d6521595b8f0009401d1414de10a3b2e8bd24169b`
- Extracted instances: 100 `.car` files
- Paper benchmark coverage: all 58 paper rows have matching local instance files
- Inventory: `data/processed/instance_inventory.csv`

## Implementation

Implemented components:

- CaRSLIB `.car` parser in `src/graph_optimization/parser.py`
- CaRS objective, feasibility checks, and segment accounting in
  `src/graph_optimization/cars.py`
- Small exact dynamic-programming validator in `src/graph_optimization/exact.py`
- Memetic heuristic in `src/graph_optimization/memetic.py`
- Benchmark and comparison scripts under `scripts/`

The memetic implementation follows the paper structure at a practical level:
mixed greedy/random initial population, local-search mutation operators, elitism,
order-style crossover, and repair for repeated cities plus invalid car-return
positions. The original C++ implementation is not public in the recovered
sources, so this is an independent implementation rather than a source-level
rebuild.

## Commands Run

```bash
PYTHONPATH=src python -m unittest discover -s tests
python scripts/build_instance_inventory.py
PYTHONPATH=src python scripts/run_exact_dp.py --max-cities 12 --class-filter noneuclidean --max-states 2000000 --output experiments/runs/exact_dp_noneuclidean_upto12.csv
PYTHONPATH=src python scripts/run_exact_dp.py --max-cities 10 --class-filter euclidean --max-states 2000000 --output experiments/runs/exact_dp_euclidean_upto10.csv
PYTHONPATH=src python scripts/run_benchmark.py --runs 30 --iterations 10 --population 50 --instances paper --output experiments/runs/memetic_p50_i10_r30.csv
PYTHONPATH=src python scripts/compare_benchmark.py experiments/runs/memetic_p50_i10_r30.csv --output experiments/runs/comparison_memetic_p50_i10_r30.csv
python scripts/summarize_results.py
```

## Verification Results

Unit tests:

- 9 tests passed.

Exact DP, non-Euclidean subset up to 12 cities:

- 9 rows checked.
- All 9 local exact costs matched the paper's GLPK minimum:
  `Mauritania10n`, `Colombia11n`, `Angola12n`, `Bolivia10n`,
  `AfricaSul11n`, `Niger12n`, `Etiopia10n`, `Mali11n`, and `Chade12n`.
- Output: `experiments/runs/exact_dp_noneuclidean_upto12.csv`

Exact DP, Euclidean subset up to 10 cities:

- 3 rows checked.
- Local exact costs are below the paper's GLPK values:
  `Mauritania10e` 567 vs 622, `Bolivia10e` 641 vs 739, `Etiopia10e` 582 vs 631.
- Output: `experiments/runs/exact_dp_euclidean_upto10.csv`
- This indicates that the current EUC_2D VECTOR interpretation is not yet
  aligned with the paper's Euclidean cost construction.

## Reduced Benchmark

Benchmark settings:

- Instances: 58 paper instances
- Runs per instance: 30
- Population: 50
- Iterations: 10
- Total runtime: 696.49 seconds
- Output: `experiments/runs/memetic_p50_i10_r30.csv`
- Comparison: `experiments/runs/comparison_memetic_p50_i10_r30.csv`

Comparison against paper memetic minima:

- Overall: observed best <= paper memetic minimum on 50/58 rows.
- Euclidean: 29/29 observed best <= paper memetic minimum.
- Non-Euclidean: 21/29 observed best <= paper memetic minimum.
- Non-Euclidean exact GLPK equality in reduced benchmark: 11/29 rows.

The Euclidean comparison should not be treated as a successful reproduction
because the local exact solver also finds values below the paper GLPK values on
small Euclidean instances. The non-Euclidean comparison is stronger because both
the parser and exact validator agree with the paper on the small checked subset.

## Known Gaps

- The original GLPK model was not recreated or run with GLPK because `glpsol` is
  unavailable in this environment.
- The original C++ memetic implementation is unavailable; the local implementation
  is independent.
- Full paper heuristic parameters were 30 runs, population 150, iterations 100.
  Those settings are much slower in this Python implementation, so the completed
  benchmark uses reduced population and iteration counts.
- The Euclidean VECTOR cost conversion needs more source evidence or author
  confirmation before Euclidean results can be considered reproduced.
- The paper conclusion states GLPK found exact solutions for 37 instances, but
  the extracted tables contain 36 rows with zero gap. This remains an audit item.

## Follow-Up Pass

A later same-day pass installed `glpsol` locally, added a Rust implementation,
expanded exact validation, and ran a Rust reduced benchmark. See
`docs/reproduction/rust-glpk-pass-report.md`.
