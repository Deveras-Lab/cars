# GraphOptimization

Research and reproduction workspace for the SBPO 2025 CaRS paper:

> Mathematical model and memetic algorithm for a variant of the Traveling Car Renter Problem

The local source of truth is the extracted paper text in `paper/extracted/paper.txt`.
This workspace now separates source capture, theory notes, benchmark-result extraction,
and reusable code for validating/evaluating candidate solutions for the variant.

## Current Status

- Paper PDF and extracted text are present.
- Paper benchmark tables have been converted to CSV in `data/processed/`.
- The original CaRS benchmark instances are not present under `data/instances/`.
- `literature/sources/cars_page.html` is a saved 404 page for the old DIMAp data URL.
- `literature/sources/proceedings_212586.html` is a saved CAPTCHA page, not useful evidence.

Because the actual instance files are missing, this workspace can audit the paper,
load extracted result tables, and validate/evaluate solutions for provided instances,
but it cannot yet rerun the 58-instance benchmark.

## Layout

- `data/processed/` - extracted CSV tables from the paper.
- `docs/theory/` - problem definition and modeling notes.
- `docs/reproduction/` - reproduction plan and known blockers.
- `literature/notes/` - source ledger and citation notes.
- `paper/` - original PDF and extracted text.
- `src/graph_optimization/` - small Python support library.
- `tests/` - unit tests for the support library and result-table extraction.

## Quick Checks

From this directory:

```bash
PYTHONPATH=src python -m unittest discover -s tests
python scripts/summarize_results.py
```

Expected high-level result summary:

- 29 Euclidean rows.
- 29 non-Euclidean rows.
- 58 total benchmark rows.

## Next Reproduction Step

Acquire the original CaRS instance files and place them in `data/instances/`.
Once those files are present, the next implementation step is a parser that converts
them into `CarsInstance` objects from `src/graph_optimization/cars.py`.
