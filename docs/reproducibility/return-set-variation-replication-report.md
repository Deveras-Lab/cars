# Return-Set Variation Multi-Seed Replication Report

Date: 2026-06-12

## Scope

This report documents the first multi-seed replication for the arbitrary
return-city-set CaRS variation. It extends the earlier smoke by adding
aggregated outputs and 10 GRASP+VND seeds per instance/scenario.

Evidence labels:

- `new_variant_exact_result` for exact DP rows;
- `new_variant_heuristic_result` for GRASP+VND rows on modified return-set
  assumptions.

These rows are variant results. They are not reproduction claims for the SBPO
2025 paper and do not affect the unresolved Euclidean `EUC_2D`/`VECTOR`
question.

## Variant

The variant is unchanged from
`docs/theory/arbitrary_return_cities_variant.md`: preserve the SBPO-compatible
route, car-assignment, rental-segment, objective, and car-reuse semantics, but
replace the odd-city return rule with an explicit nonempty set of authorized
return cities.

Scenarios:

- `paper_odd`: SBPO-compatible odd 1-based city ids;
- `all`: all cities can receive returns;
- `start_only`: only city 1 can receive returns;
- `odd_plus_city_2`: configured relaxation from
  `experiments/protocols/return_set_variation_explicit_v1.json`;
- `odd_without_last`: configured restriction from the same JSON protocol.

## Command

```bash
python scripts/run_return_set_variation_smoke.py \
  --scenario-config experiments/protocols/return_set_variation_explicit_v1.json \
  --heuristic grasp_vnd \
  --heuristic-runs 10 \
  --heuristic-budget 600 \
  --heuristic-iterations 20 \
  --heuristic-rcl-size 2 \
  --heuristic-local-search-passes 1 \
  --analysis-scope return_set_variation_r10_b600 \
  --output experiments/runs/return_set_variation_config_heuristic_r10_b600.csv \
  --instance-output experiments/runs/return_set_variation_config_heuristic_r10_b600_by_instance.csv \
  --summary-output experiments/runs/return_set_variation_config_heuristic_r10_b600_summary.csv
```

The run used the existing non-Euclidean validation instances up to 12 cities:

- `Mauritania10n`;
- `Colombia11n`;
- `Angola12n`.

Outputs:

- `experiments/runs/return_set_variation_config_heuristic_r10_b600.csv`
- `experiments/runs/return_set_variation_config_heuristic_r10_b600_by_instance.csv`
- `experiments/runs/return_set_variation_config_heuristic_r10_b600_summary.csv`

The command produced 165 raw rows, 30 by-instance aggregate rows, and 10
scenario summary rows.

## Exact Results

| Scenario | Instances | Mean exact cost | Mean delta vs `paper_odd` exact |
| --- | ---: | ---: | ---: |
| `all` | 3 | 622.000000 | -18.666667 |
| `odd_plus_city_2` | 3 | 627.000000 | -13.666667 |
| `odd_without_last` | 3 | 650.333333 | +9.666667 |
| `paper_odd` | 3 | 640.666667 | 0.000000 |
| `start_only` | 3 | 1029.000000 | +388.333333 |

Interpretation:

- `paper_odd` remains the compatibility baseline.
- `all` and `odd_plus_city_2` are relaxations and do not increase exact cost on
  the checked instances.
- `start_only` is a strong restriction and increases exact cost on all checked
  instances.
- `odd_without_last` is a restriction; it only changes the exact optimum on
  `Angola12n` in this small set.

## GRASP+VND Results

Each scenario has 30 heuristic runs: 3 instances times 10 seeds.

| Scenario | Exact-best instances | Exact-match runs | Mean gap to scenario exact | Median gap | Mean delta vs `paper_odd` same seed |
| --- | ---: | ---: | ---: | ---: | ---: |
| `all` | 2/3 | 7/30 | 1.155357% | 0.537592% | -49.933333 |
| `odd_plus_city_2` | 2/3 | 4/30 | 3.398148% | 0.525394% | -30.500000 |
| `odd_without_last` | 3/3 | 11/30 | 7.430563% | 0.224556% | +20.500000 |
| `paper_odd` | 3/3 | 11/30 | 5.864746% | 0.156495% | 0.000000 |
| `start_only` | 3/3 | 19/30 | 0.109358% | 0.000000% | +350.966667 |

All heuristic rows used exactly 600 `solution_cost_calls`; no row exceeded the
budget. The `budget_exhausted` flag is true for all heuristic rows because the
hard budget is fully consumed.

Interpretation:

- The existing GRASP+VND implementation works over modified return sets because
  construction, repair, feasibility checks, fixed-route reoptimization, and
  objective evaluation all read `returnable_cities` from the instance.
- The same-seed deltas follow the expected operational direction in aggregate:
  relaxations are cheaper than `paper_odd`, restrictions are more expensive.
- The heuristic gaps are not monotonic across scenarios because search
  difficulty changes with the feasible set; this is a heuristic performance
  observation, not a contradiction of the exact monotonic relation.

## Runner Extension

`scripts/run_return_set_variation_smoke.py` now accepts:

- `--analysis-scope`;
- `--instance-output`;
- `--summary-output`.

The raw CSV remains available through `--output`. Aggregates are deterministic
summaries computed from the raw rows.

## Validation

Commands run:

```bash
python -m py_compile scripts/run_return_set_variation_smoke.py src/graph_optimization/variants.py
python -m unittest tests.test_return_set_variation_smoke tests.test_variants
python -m unittest tests.test_return_set_variation_smoke tests.test_variants tests.test_next_session_roadmap
python -m unittest discover -s tests
cargo test --release
```

Observed results:

- Focused return-set tests: 8 tests OK.
- Focused return-set plus roadmap tests: 10 tests OK.
- Full Python suite: 129 tests OK.
- Rust release suite: 6 tests OK.

## Limits

- The replication still uses only three small exact-known non-Euclidean
  instances.
- It evaluates one heuristic family, GRASP+VND, at one hard budget.
- It is enough to validate the variant experiment path and aggregation, but not
  enough to select a preferred algorithm for the return-set variant.
