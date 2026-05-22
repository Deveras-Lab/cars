# euc2d-vector semantics sweep

Created: 2026-05-22T13:46:03-03:00
Working directory: /home/deveras/Master/GraphOptimization
Git commit: 4039c2f

## Hypothesis

One or more plausible EUC_2D/VECTOR conversion semantics can reproduce the paper's Euclidean GLPK values on small exact instances.

## Decision

Adopt a conversion only if exact costs match the paper across the small Euclidean benchmark subset; otherwise document the best residual mismatch and next evidence needed.

## Inputs

- Paper Euclidean benchmark table:
  `data/processed/paper_results_euclidean.csv`
- Euclidean `.car` instances:
  `data/instances/euclidean/`
- Production Rust exact solver:
  `rust/src/exact.rs`
- CaRSLIB format source:
  https://livrozilla.com/doc/1530853/universidade-federal-do-rio-grande-do-norte-departamento-de
- Relevant source statement:
  `NODE_COORD_SECTION` defines Euclidean distances, and `EDGE_WEIGHT_SECTION`
  with `VECTOR` gives edge cost as
  `((vetor[i]*2+vetor[j]*3)/3)+(dist[i][j])`.

## Planned Hypotheses

The sweep will test these families:

- Distance rounding: nearest TSPLIB-style `floor(d + 0.5)`, floor, and ceil.
- Edge formula orientation: source-to-target and reversed target-to-source.
- Edge formula rounding: floor, nearest, and ceil of the vector term.
- Return-rate interpretation: vector formula, reversed formula, source-only,
  target-only, average, rounded average, zero, and formula plus Euclidean
  distance.
- Returnable cities: paper odd convention, source odd convention, and all
  cities.
- Search boundary variants, if needed: fixed start city and no-car-reuse.

## Decision Rule

Adopt a conversion only if it reproduces the paper GLPK exact values across the
small Euclidean exact set. A candidate that matches only one or two rows is a
diagnostic clue, not a valid conversion.

## Environment

- Working directory: `/home/deveras/Master/GraphOptimization`
- Git commit: `4039c2f`
- Metrics file: `metrics.json`
- Artifacts: `artifacts/`
- Logs: `logs/`

## Commands

- Planned harness:
  `cargo run --release --bin euc_semantics_sweep -- --max-cities 12 --top 20`
- Planned expanded run:
  `cargo run --release --bin euc_semantics_sweep -- --max-cities 14 --top 30 --expanded`
- Primary run:
  `cargo run --release --bin euc_semantics_sweep -- --family primary --screen-max-cities 10 --screen-keep 120 --max-cities 12 --expand-top 12 --expand-max-cities 14 --max-states 25000000`
- Orientation run:
  `cargo run --release --bin euc_semantics_sweep -- --family orientation --screen-max-cities 10 --screen-keep 120 --max-cities 12 --expand-top 0 --max-states 25000000`
- Broad run:
  `cargo run --release --bin euc_semantics_sweep -- --family broad --screen-max-cities 10 --screen-keep 150 --max-cities 12 --expand-top 0 --max-states 25000000`
- Structural-control 10-city run:
  `cargo run --release --bin euc_semantics_sweep -- --family structural_core --screen-max-cities 10 --screen-keep 20 --max-cities 10 --expand-top 0 --max-states 25000000`

## Metrics

```json
{
  "primary_best_matches": "1/9",
  "primary_best_total_abs_diff": 273,
  "orientation_best_matches": "1/9",
  "orientation_best_total_abs_diff": 270,
  "broad_best_matches": "1/9",
  "broad_best_total_abs_diff": 270,
  "structural_core_10_best_matches": "0/3",
  "structural_core_10_best_total_abs_diff": 104
}
```

## Results

- No tested conversion family reproduced the paper Euclidean GLPK values.
- Primary documented-formula variants: best 1/9 matches up to 12 cities.
- Direction-reversal variants: best 1/9 matches up to 12 cities.
- Broad edge-vector variants: best 1/9 matches up to 12 cities.
- Reduced structural controls: best 0/3 matches on the 10-city rows.

## Artifacts

- `primary_focus_summary.csv`
- `primary_focus_details.csv`
- `orientation_focus_summary.csv`
- `orientation_focus_details.csv`
- `broad_focus_summary.csv`
- `broad_focus_details.csv`
- `structural_core_10_summary.csv`
- `structural_core_10_details.csv`
- `docs/reproducibility/euc2d-vector-semantics-sweep-report.md`

## Verdict

Reject all tested conversion candidates. Keep the production parser unchanged
and continue to classify Euclidean reproduction as unresolved pending primary
source artifacts.
