# Return-Set Variation GRASP vs ILS Comparison Report

Date: 2026-06-12

## Scope

This report compares two existing heuristics on the arbitrary return-city-set
CaRS variation:

- GRASP+VND with the same settings used in the previous return-set replication;
- ILS with the current hard-budget control profile, `ils_p2_block_default`.

Evidence labels:

- `new_variant_exact_result` for exact DP rows;
- `new_variant_heuristic_result` for heuristic rows.

The experiment is on the variant path. It is not a reproduction claim for the
SBPO 2025 paper and it excludes Euclidean instances because the original
`EUC_2D`/`VECTOR` semantics remain unresolved.

## Command

```bash
python scripts/run_return_set_variation_smoke.py \
  --scenario-config experiments/protocols/return_set_variation_explicit_v1.json \
  --heuristic all \
  --heuristic-runs 10 \
  --heuristic-budget 600 \
  --heuristic-iterations 20 \
  --heuristic-rcl-size 2 \
  --heuristic-local-search-passes 1 \
  --ils-iterations 100 \
  --ils-perturbation-strength 2 \
  --ils-local-search-passes 1 \
  --ils-initialization greedy \
  --ils-rcl-size 2 \
  --ils-neighborhood-profile default \
  --ils-acceptance improvement \
  --ils-perturbation-profile block_reinsert \
  --analysis-scope return_set_variation_grasp_ils_r10_b600 \
  --output experiments/runs/return_set_variation_grasp_ils_r10_b600.csv \
  --instance-output experiments/runs/return_set_variation_grasp_ils_r10_b600_by_instance.csv \
  --summary-output experiments/runs/return_set_variation_grasp_ils_r10_b600_summary.csv \
  --comparison-output experiments/runs/return_set_variation_grasp_ils_r10_b600_pairwise.csv \
  --comparison-summary-output experiments/runs/return_set_variation_grasp_ils_r10_b600_pairwise_summary.csv
```

The run used:

- instances: `Mauritania10n`, `Colombia11n`, `Angola12n`;
- scenarios: `paper_odd`, `all`, `start_only`, `odd_plus_city_2`,
  `odd_without_last`;
- runs: 10 seeds per instance/scenario/heuristic;
- hard budget: 600 `solution_cost_calls`.

Outputs:

- `experiments/runs/return_set_variation_grasp_ils_r10_b600.csv`
- `experiments/runs/return_set_variation_grasp_ils_r10_b600_by_instance.csv`
- `experiments/runs/return_set_variation_grasp_ils_r10_b600_summary.csv`
- `experiments/runs/return_set_variation_grasp_ils_r10_b600_pairwise.csv`
- `experiments/runs/return_set_variation_grasp_ils_r10_b600_pairwise_summary.csv`

The command produced 315 raw rows, 45 by-instance rows, 15 scenario summary
rows, 150 paired run rows, and 5 paired scenario summary rows.

## Exact Baseline

| Scenario | Mean exact cost | Mean delta vs `paper_odd` exact |
| --- | ---: | ---: |
| `all` | 622.000000 | -18.666667 |
| `odd_plus_city_2` | 627.000000 | -13.666667 |
| `odd_without_last` | 650.333333 | +9.666667 |
| `paper_odd` | 640.666667 | 0.000000 |
| `start_only` | 1029.000000 | +388.333333 |

The exact rows preserve the expected monotonic relation between relaxed and
restricted return sets on this small non-Euclidean subset.

## Scenario Summary

| Scenario | Algorithm | Exact-best instances | Exact-match runs | Mean gap | Median gap | Budget-exhausted runs |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `all` | GRASP+VND | 2/3 | 7/30 | 1.155357% | 0.537592% | 30 |
| `all` | ILS | 2/3 | 12/30 | 0.876846% | 0.312989% | 30 |
| `odd_plus_city_2` | GRASP+VND | 2/3 | 4/30 | 3.398148% | 0.525394% | 30 |
| `odd_plus_city_2` | ILS | 3/3 | 6/30 | 0.704937% | 0.409873% | 30 |
| `odd_without_last` | GRASP+VND | 3/3 | 11/30 | 7.430563% | 0.224556% | 30 |
| `odd_without_last` | ILS | 3/3 | 13/30 | 0.338615% | 0.149676% | 30 |
| `paper_odd` | GRASP+VND | 3/3 | 11/30 | 5.864746% | 0.156495% | 30 |
| `paper_odd` | ILS | 3/3 | 13/30 | 0.432373% | 0.156495% | 30 |
| `start_only` | GRASP+VND | 3/3 | 19/30 | 0.109358% | 0.000000% | 30 |
| `start_only` | ILS | 1/3 | 7/30 | 0.789019% | 0.730282% | 18 |

No heuristic row exceeded the 600-call budget. GRASP+VND fully consumed the
budget in all heuristic rows. ILS consumed the budget in 138 of 150 rows; the
lower count is concentrated in constrained cases where the search can stop
before spending the full budget.

## Paired Evidence

Rows below compare GRASP+VND minus ILS on the same instance, scenario, and seed.
Negative deltas favor GRASP+VND; positive deltas favor ILS.

| Scenario | GRASP better | ILS better | Ties | Mean gap delta | Exact matches |
| --- | ---: | ---: | ---: | ---: | ---: |
| `all` | 6/30 | 15/30 | 9 | +0.278511 pp | 7 vs 12 |
| `odd_plus_city_2` | 12/30 | 10/30 | 8 | +2.693211 pp | 4 vs 6 |
| `odd_without_last` | 7/30 | 13/30 | 10 | +7.091949 pp | 11 vs 13 |
| `paper_odd` | 8/30 | 12/30 | 10 | +5.432373 pp | 11 vs 13 |
| `start_only` | 21/30 | 2/30 | 7 | -0.679661 pp | 19 vs 7 |

Interpretation:

- ILS has lower mean gap and more exact-match runs on `all`, `paper_odd`,
  `odd_without_last`, and `odd_plus_city_2`.
- GRASP+VND is clearly better on the constrained `start_only` scenario.
- The configured relaxation `odd_plus_city_2` has mixed paired direction
  despite a much better ILS mean gap; this is driven by a few larger GRASP+VND
  losses, so the evidence should not be overgeneralized.
- This small experiment supports adding ILS as a required comparator for future
  return-set variation studies, but it is not enough to select a universal
  variant heuristic.

## Runner Extension

`scripts/run_return_set_variation_smoke.py` now supports:

- repeated `--heuristic` values;
- `--heuristic all`, which runs both GRASP+VND and ILS;
- ILS-specific parameters mirroring the hard-budget ILS control;
- `--comparison-output`;
- `--comparison-summary-output`.

The comparison outputs are deterministic summaries of paired same-seed
heuristic rows.

## Validation

Commands run:

```bash
python -m py_compile scripts/run_return_set_variation_smoke.py tests/test_return_set_variation_smoke.py tests/test_next_session_roadmap.py
python -m unittest tests.test_return_set_variation_smoke tests.test_variants tests.test_next_session_roadmap
python -m unittest discover -s tests
cargo test --release
```

Observed results:

- Syntax check: OK.
- Focused return-set, variant, and roadmap tests: 11 tests OK.
- Full Python suite: 130 tests OK.
- Rust release suite: 6 tests OK.

## Limits

- Only three small non-Euclidean instances are included.
- The comparison uses one budget and one parameterization per heuristic.
- The result is useful for variant-platform direction, not for a final
  algorithmic ranking.
