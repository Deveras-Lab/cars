# City-Car Availability Memetic Hard-Budget Smoke Report

Date: 2026-06-12

## Scope

This is a memetic-inclusive hard-budget smoke comparison for the city-car
pickup availability variant. It is a `new_variant_heuristic_result` on the
non-Euclidean validation track, not a reproduction result from the SBPO 2025
paper and not a final heuristic ranking.

This run extends the previous availability hard-budget smoke by adding the
local Python memetic implementation after it was adapted to respect pickup
availability. The local memetic implementation remains separate from the
unavailable original paper implementation.

## Command

```bash
python scripts/run_city_car_availability_smoke.py \
  --scenario-config experiments/protocols/city_car_availability_dynamic_v1.json \
  --heuristic all_with_memetic \
  --heuristic-runs 3 \
  --heuristic-budget 300 \
  --grasp-iterations 20 \
  --ils-iterations 50 \
  --memetic-population-size 50 \
  --memetic-iterations 100 \
  --memetic-local-passes 1 \
  --analysis-scope city_car_availability_memetic_hard_budget_smoke \
  --output experiments/runs/city_car_availability_memetic_hard_budget_smoke.csv \
  --summary-output experiments/runs/city_car_availability_memetic_hard_budget_smoke_summary.csv
```

Pairwise analysis:

```bash
python scripts/analyze_city_car_availability_pairwise.py \
  --input experiments/runs/city_car_availability_memetic_hard_budget_smoke.csv \
  --pair ils_vs_grasp:ils:grasp_vnd \
  --pair ils_vs_memetic:ils:memetic \
  --pair grasp_vs_memetic:grasp_vnd:memetic \
  --pair ils_vs_local:ils:local_search \
  --pair grasp_vs_local:grasp_vnd:local_search \
  --pair memetic_vs_local:memetic:local_search \
  --protocol-label city_car_availability_memetic_hard_budget_smoke_pairwise \
  --budget-label b300 \
  --evidence-label new_variant_heuristic_result \
  --analysis-scope city_car_availability_memetic_hard_budget_smoke_pairwise \
  --output experiments/runs/city_car_availability_memetic_hard_budget_smoke_pairwise.csv \
  --instance-output experiments/runs/city_car_availability_memetic_hard_budget_smoke_pairwise_by_instance.csv \
  --summary-output experiments/runs/city_car_availability_memetic_hard_budget_smoke_pairwise_summary.csv
```

## Outputs

- `experiments/runs/city_car_availability_memetic_hard_budget_smoke.csv`
- `experiments/runs/city_car_availability_memetic_hard_budget_smoke_summary.csv`
- `experiments/runs/city_car_availability_memetic_hard_budget_smoke_pairwise.csv`
- `experiments/runs/city_car_availability_memetic_hard_budget_smoke_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_memetic_hard_budget_smoke_pairwise_summary.csv`

## Result Shape

- Raw rows: 195.
- Summary rows: 25.
- Paired run rows: 270.
- Paired by-instance rows: 90.
- Paired summary rows: 30.
- Instances: `Mauritania10n`, `Colombia11n`, `Angola12n`.
- Heuristic runs: 3 seeds per instance/scenario/heuristic.
- Heuristic budget: 300 `solution_cost` calls per run.
- Evidence labels:
  - exact rows: `new_variant_exact_result`;
  - heuristic rows: `new_variant_heuristic_result`.

## Summary

Mean gap to exact, in percent:

| Algorithm | `all` | `city_1_primary_only` | `even_primary_only` | `last_city_primary_only` | `paper_odd_primary_only` |
| --- | ---: | ---: | ---: | ---: | ---: |
| GRASP+VND | 8.323 | 11.665 | 21.811 | 18.878 | 1.096 |
| ILS | 1.076 | 0.801 | 3.651 | 5.094 | 1.566 |
| Memetic | 3.993 | 5.944 | 3.993 | 4.271 | 3.765 |
| Local search | 86.211 | 215.034 | 86.211 | 86.211 | 15.592 |

Exact-match run counts out of 9 heuristic runs per scenario:

| Algorithm | `all` | `city_1_primary_only` | `even_primary_only` | `last_city_primary_only` | `paper_odd_primary_only` |
| --- | ---: | ---: | ---: | ---: | ---: |
| GRASP+VND | 1 | 0 | 0 | 0 | 2 |
| ILS | 1 | 1 | 1 | 1 | 0 |
| Memetic | 0 | 0 | 0 | 0 | 2 |
| Local search | 0 | 0 | 0 | 0 | 0 |

Paired ILS versus memetic direction counts out of 9 runs per scenario:

| Scenario | ILS better | Memetic better | Tie | Sign-test p |
| --- | ---: | ---: | ---: | ---: |
| `all` | 8 | 1 | 0 | 0.039 |
| `city_1_primary_only` | 9 | 0 | 0 | 0.004 |
| `even_primary_only` | 4 | 5 | 0 | 1.000 |
| `last_city_primary_only` | 5 | 4 | 0 | 1.000 |
| `paper_odd_primary_only` | 6 | 3 | 0 | 0.508 |

Paired GRASP+VND versus memetic direction counts out of 9 runs per scenario:

| Scenario | GRASP+VND better | Memetic better | Tie | Sign-test p |
| --- | ---: | ---: | ---: | ---: |
| `all` | 6 | 3 | 0 | 0.508 |
| `city_1_primary_only` | 4 | 5 | 0 | 1.000 |
| `even_primary_only` | 4 | 5 | 0 | 1.000 |
| `last_city_primary_only` | 3 | 6 | 0 | 0.508 |
| `paper_odd_primary_only` | 7 | 1 | 1 | 0.070 |

## Interpretation

- ILS remains the strongest descriptive comparator by mean gap in four of five
  scenarios.
- The local memetic baseline is competitive in the dynamic restricted scenarios
  and has the best mean gap on `last_city_primary_only`, but the paired evidence
  is still underpowered.
- GRASP+VND remains strongest on `paper_odd_primary_only` in this smoke.
- Local-search-only remains a sanity baseline and is not competitive.
- These results justify keeping the local memetic baseline in the larger paired
  protocol; they do not justify selecting a final availability heuristic
  baseline.

## Validation

Commands run after adding memetic support and generating this smoke:

```bash
python -m py_compile src/graph_optimization/memetic.py scripts/run_city_car_availability_smoke.py tests/test_memetic.py tests/test_city_car_availability_smoke.py
python -m unittest tests.test_memetic tests.test_city_car_availability_smoke tests.test_variants tests.test_next_session_roadmap
python scripts/run_city_car_availability_smoke.py --scenario-config experiments/protocols/city_car_availability_dynamic_v1.json --heuristic all_with_memetic --heuristic-runs 3 --heuristic-budget 300 --grasp-iterations 20 --ils-iterations 50 --memetic-population-size 50 --memetic-iterations 100 --memetic-local-passes 1 --analysis-scope city_car_availability_memetic_hard_budget_smoke --output experiments/runs/city_car_availability_memetic_hard_budget_smoke.csv --summary-output experiments/runs/city_car_availability_memetic_hard_budget_smoke_summary.csv
python scripts/analyze_city_car_availability_pairwise.py --input experiments/runs/city_car_availability_memetic_hard_budget_smoke.csv --pair ils_vs_grasp:ils:grasp_vnd --pair ils_vs_memetic:ils:memetic --pair grasp_vs_memetic:grasp_vnd:memetic --pair ils_vs_local:ils:local_search --pair grasp_vs_local:grasp_vnd:local_search --pair memetic_vs_local:memetic:local_search --protocol-label city_car_availability_memetic_hard_budget_smoke_pairwise --budget-label b300 --evidence-label new_variant_heuristic_result --analysis-scope city_car_availability_memetic_hard_budget_smoke_pairwise --output experiments/runs/city_car_availability_memetic_hard_budget_smoke_pairwise.csv --instance-output experiments/runs/city_car_availability_memetic_hard_budget_smoke_pairwise_by_instance.csv --summary-output experiments/runs/city_car_availability_memetic_hard_budget_smoke_pairwise_summary.csv
python -m unittest discover -s tests
cargo test --release
```

Observed results:

- Focused Python tests: OK.
- Memetic-inclusive smoke: 195 raw rows and 25 summary rows written.
- Pairwise analysis: 270 paired run rows, 90 by-instance rows, and 30 summary
  rows written.
- Full Python suite: 158 tests OK.
- Rust release suite: 6 tests OK.
