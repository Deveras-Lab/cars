# Asymmetric Travel-Cost Smoke Report

Date: 2026-06-12

## Scope

This report documents the first exact-DP smoke experiment for the asymmetric
travel-cost CaRS variation. It is a `new_variant_exact_result`, not a
reproduction result from the SBPO 2025 paper and not a heuristic benchmark.

The experiment stays on the primary validation track:

- non-Euclidean explicit-matrix instances;
- Python exact DP;
- directed travel-cost scenario config with ordered arc overrides.

Euclidean rows are not used.

## Command

```bash
PYTHONPATH=src python scripts/run_asymmetric_travel_smoke.py \
  --scenario-config experiments/configs/asymmetric_travel_smoke_scenarios_v1.json \
  --instances data/instances/noneuclidean/Mauritania10n.car \
    data/instances/noneuclidean/Colombia11n.car \
    data/instances/noneuclidean/Angola12n.car \
  --output experiments/runs/asymmetric_travel_smoke.csv \
  --summary-output experiments/runs/asymmetric_travel_smoke_summary.csv
```

Outputs:

- `experiments/runs/asymmetric_travel_smoke.csv`
- `experiments/runs/asymmetric_travel_smoke_summary.csv`

## Scenarios

- `paper_matrix`: no directed arc overrides; compatibility control for the
  current parsed-matrix path.
- `penalize_car1_city2_to_city1`: sets directed arc `(car=1, source=2,
  target=1)` to 9999 while leaving `(car=1, source=1, target=2)` unchanged.
- `penalize_first_witness_arcs`: targeted diagnostic scenario that penalizes
  one directed arc observed in the first exact witness for each smoke instance:
  `(car=1, 1 -> 4)`, `(car=1, 1 -> 3)`, and `(car=2, 1 -> 6)`.

All scenarios preserve return-city restrictions, pickup availability, rental
segments, and return-fee accounting.

## Summary

| Scenario | Instances | Mean exact cost | Mean delta vs base | Max delta vs base | Mean gap vs base | Mean override hits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `paper_matrix` | 3 | 640.666667 | 0.000000 | 0.000000 | 0.000000% | 0.000000 |
| `penalize_car1_city2_to_city1` | 3 | 640.666667 | 0.000000 | 0.000000 | 0.000000% | 0.000000 |
| `penalize_first_witness_arcs` | 3 | 642.333333 | 1.666667 | 3.000000 | 0.253361% | 0.000000 |

Included instances:

- `data/instances/noneuclidean/Mauritania10n.car`: exact cost 612.
- `data/instances/noneuclidean/Colombia11n.car`: exact cost 639.
- `data/instances/noneuclidean/Angola12n.car`: exact cost 671.

Targeted-scenario exact costs:

- `Mauritania10n`: 612, unchanged from base.
- `Colombia11n`: 641, delta +2.
- `Angola12n`: 674, delta +3.

Total exact-DP states reported by the summary:

- `paper_matrix`: 641566 states.
- `penalize_car1_city2_to_city1`: 641515 states.
- `penalize_first_witness_arcs`: 641410 states.

## Interpretation

- The config path successfully creates a directed matrix: the penalty scenario
  has one directed pair difference while the `paper_matrix` control has zero.
- The chosen penalized arc is not decisive for the optimum on this
  three-instance smoke subset; exact costs are unchanged.
- The targeted witness-arc scenario changes the exact optimum on two of the
  three smoke instances. The new exact witnesses avoid all overridden arcs, so
  `override_arc_hit_count` remains zero in the final rows.
- Because `penalize_first_witness_arcs` was chosen after inspecting exact
  witnesses, interpret it as a diagnostic stress scenario, not as an unbiased
  sample of asymmetric-travel variants.
- This validates scenario loading, directed evaluator use, exact-DP plumbing,
  `solution_*` witness output, and CSV output for the new variation.
- It does not validate any asymmetric-travel heuristic and does not change the
  local base-benchmark compatibility boundary.

## Validation

Commands run after adding helpers, tests, config, runner, protocol, and this
report:

```bash
python -m py_compile src/graph_optimization/exact.py src/graph_optimization/variants.py scripts/run_asymmetric_travel_smoke.py
PYTHONPATH=src python -m unittest tests.test_exact tests.test_variants
PYTHONPATH=src python scripts/run_asymmetric_travel_smoke.py \
  --scenario-config experiments/configs/asymmetric_travel_smoke_scenarios_v1.json \
  --instances data/instances/noneuclidean/Mauritania10n.car \
    data/instances/noneuclidean/Colombia11n.car \
    data/instances/noneuclidean/Angola12n.car \
  --output experiments/runs/asymmetric_travel_smoke.csv \
  --summary-output experiments/runs/asymmetric_travel_smoke_summary.csv
```

Observed results:

- Syntax check: OK.
- Focused exact/variant tests: 18 tests OK.
- Smoke run: 9 raw rows and 3 summary rows written.

## Next Step

Use this as the exact anchor for heuristic experiments. The first small
GRASP/ILS/local-search smoke is recorded separately in
`docs/reproducibility/asymmetric-travel-heuristic-smoke-report.md`.
