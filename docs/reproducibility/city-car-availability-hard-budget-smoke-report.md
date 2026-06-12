# City-Car Availability Hard-Budget Smoke Report

Date: 2026-06-12

## Scope

This is the first hard-budget heuristic smoke comparison for the city-car
pickup availability variant. It is a `new_variant_heuristic_result` on the
non-Euclidean validation track, not a reproduction result from the SBPO 2025
paper and not a definitive heuristic ranking.

The run compares:

- exact Python DP for small-instance references;
- GRASP+VND;
- ILS;
- local-search-only from the deterministic sequential solution.

Euclidean rows are excluded.

## Command

```bash
python scripts/run_city_car_availability_smoke.py \
  --scenario-config experiments/protocols/city_car_availability_dynamic_v1.json \
  --heuristic all \
  --heuristic-runs 3 \
  --heuristic-budget 300 \
  --grasp-iterations 20 \
  --ils-iterations 50 \
  --analysis-scope city_car_availability_hard_budget_smoke \
  --output experiments/runs/city_car_availability_hard_budget_smoke.csv \
  --summary-output experiments/runs/city_car_availability_hard_budget_smoke_summary.csv
```

Outputs:

- `experiments/runs/city_car_availability_hard_budget_smoke.csv`
- `experiments/runs/city_car_availability_hard_budget_smoke_summary.csv`
- `experiments/runs/city_car_availability_hard_budget_smoke_pairwise.csv`
- `experiments/runs/city_car_availability_hard_budget_smoke_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_hard_budget_smoke_pairwise_summary.csv`

The run used the default non-Euclidean validation instances up to 12 cities:

- `data/instances/noneuclidean/Mauritania10n.car`
- `data/instances/noneuclidean/Colombia11n.car`
- `data/instances/noneuclidean/Angola12n.car`

## Result Shape

- Raw rows: 150.
- Summary rows: 20.
- Paired run rows: 135.
- Paired by-instance rows: 45.
- Paired summary rows: 15.
- Scenarios: `all`, `city_1_primary_only`, `paper_odd_primary_only`,
  `even_primary_only`, `last_city_primary_only`.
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
| Local search | 86.211 | 215.034 | 86.211 | 86.211 | 15.592 |

Exact-match run counts out of 9 heuristic runs per scenario:

| Algorithm | `all` | `city_1_primary_only` | `even_primary_only` | `last_city_primary_only` | `paper_odd_primary_only` |
| --- | ---: | ---: | ---: | ---: | ---: |
| GRASP+VND | 1 | 0 | 0 | 0 | 2 |
| ILS | 1 | 1 | 1 | 1 | 0 |
| Local search | 0 | 0 | 0 | 0 | 0 |

Budget accounting:

- maximum heuristic evaluations observed: 300;
- GRASP+VND exhausted the budget in all 45 heuristic rows;
- ILS exhausted the budget in 42 of 45 heuristic rows;
- local-search-only did not exhaust the budget and performed only a small
  deterministic improvement attempt.

Paired ILS versus GRASP+VND direction counts out of 9 runs per scenario:

| Scenario | ILS better | GRASP+VND better | Tie | Sign-test p |
| --- | ---: | ---: | ---: | ---: |
| `all` | 3 | 5 | 1 | 0.727 |
| `city_1_primary_only` | 7 | 2 | 0 | 0.180 |
| `even_primary_only` | 6 | 3 | 0 | 0.508 |
| `last_city_primary_only` | 6 | 3 | 0 | 0.508 |
| `paper_odd_primary_only` | 2 | 7 | 0 | 0.180 |

## Interpretation

- ILS is the strongest heuristic in this small smoke on four of five scenarios
  by mean gap to exact.
- GRASP+VND is strongest on `paper_odd_primary_only` in this smoke, but the
  difference against ILS is small and underpowered.
- The paired sign-test summaries agree with the descriptive split, but none of
  the ILS-versus-GRASP scenario tests is conclusive at this sample size.
- Local-search-only is a sanity baseline, not competitive in this configuration.
  Both ILS and GRASP+VND beat it in every paired run in every scenario.
- These results justify a larger paired availability-variant protocol; they do
  not justify selecting a final availability heuristic baseline.

## Validation

Commands run after adding the hard-budget runner support, tests, generated
outputs, and this report:

```bash
python -m py_compile scripts/run_city_car_availability_smoke.py tests/test_city_car_availability_smoke.py
python -m unittest tests.test_city_car_availability_smoke
python scripts/run_city_car_availability_smoke.py --scenario-config experiments/protocols/city_car_availability_dynamic_v1.json --heuristic all --heuristic-runs 3 --heuristic-budget 300 --grasp-iterations 20 --ils-iterations 50 --analysis-scope city_car_availability_hard_budget_smoke --output experiments/runs/city_car_availability_hard_budget_smoke.csv --summary-output experiments/runs/city_car_availability_hard_budget_smoke_summary.csv
python scripts/analyze_city_car_availability_pairwise.py --input experiments/runs/city_car_availability_hard_budget_smoke.csv --pair ils_vs_grasp:ils:grasp_vnd --pair ils_vs_local:ils:local_search --pair grasp_vs_local:grasp_vnd:local_search --protocol-label city_car_availability_hard_budget_smoke_pairwise --budget-label b300 --evidence-label new_variant_heuristic_result --analysis-scope city_car_availability_hard_budget_smoke_pairwise --output experiments/runs/city_car_availability_hard_budget_smoke_pairwise.csv --instance-output experiments/runs/city_car_availability_hard_budget_smoke_pairwise_by_instance.csv --summary-output experiments/runs/city_car_availability_hard_budget_smoke_pairwise_summary.csv
python -m unittest discover -s tests
cargo test --release
```

Observed results:

- Focused runner tests: OK.
- Hard-budget smoke: 150 raw rows and 20 summary rows written.
- Pairwise smoke analysis: 135 paired run rows, 45 by-instance rows, and 15
  summary rows written.
- Full Python suite: 158 tests OK.
- Rust release suite: 6 tests OK.

## Next Step

Run a larger paired availability-variant protocol, likely with 10 seeds on the
17 exact-known non-Euclidean instances where exact costs are computationally
available, or with a clearly separated exact-small subset plus heuristic-only
extension when exact DP becomes too expensive.
