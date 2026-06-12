# City-Car Availability Paired B1200 Report

Date: 2026-06-12

## Scope

This is the budget-1200 execution of the paired hard-budget protocol for the
city-car pickup availability CaRS variation. It is a
`new_variant_heuristic_result` on the non-Euclidean validation track.

This is not a reproduction result from the SBPO 2025 paper. The Python memetic
baseline is the local availability-aware implementation, not the unavailable
original paper implementation. Together with the budget-600 execution, this
completes the documented paired protocol.

## Command

```bash
python scripts/run_city_car_availability_smoke.py \
  --max-cities 14 \
  --max-states 25000000 \
  --instances \
    data/instances/noneuclidean/Mauritania10n.car \
    data/instances/noneuclidean/Colombia11n.car \
    data/instances/noneuclidean/Angola12n.car \
    data/instances/noneuclidean/Peru13n.car \
    data/instances/noneuclidean/Libia14n.car \
    data/instances/noneuclidean/BrasilRJ14n.car \
  --scenario-config experiments/protocols/city_car_availability_dynamic_v1.json \
  --heuristic grasp_vnd \
  --heuristic ils \
  --heuristic local_search \
  --heuristic memetic \
  --heuristic-runs 10 \
  --heuristic-budget 1200 \
  --grasp-iterations 100 \
  --grasp-rcl-size 2 \
  --grasp-local-search-passes 1 \
  --ils-iterations 100 \
  --ils-perturbation-strength 2 \
  --ils-local-search-passes 1 \
  --ils-initialization greedy \
  --ils-rcl-size 2 \
  --ils-neighborhood-profile default \
  --ils-acceptance improvement \
  --ils-perturbation-profile block_reinsert \
  --local-search-passes 1 \
  --memetic-population-size 50 \
  --memetic-iterations 100 \
  --memetic-local-passes 1 \
  --analysis-scope city_car_availability_paired_b1200 \
  --output experiments/runs/city_car_availability_paired_b1200.csv \
  --summary-output experiments/runs/city_car_availability_paired_b1200_summary.csv
```

Pairwise analysis:

```bash
python scripts/analyze_city_car_availability_pairwise.py \
  --input experiments/runs/city_car_availability_paired_b1200.csv \
  --pair ils_vs_grasp:ils:grasp_vnd \
  --pair ils_vs_memetic:ils:memetic \
  --pair grasp_vs_memetic:grasp_vnd:memetic \
  --pair ils_vs_local:ils:local_search \
  --pair grasp_vs_local:grasp_vnd:local_search \
  --pair memetic_vs_local:memetic:local_search \
  --protocol-label city_car_availability_paired_v1_pairwise \
  --budget-label b1200 \
  --evidence-label new_variant_heuristic_result \
  --analysis-scope city_car_availability_pairwise_b1200 \
  --output experiments/runs/city_car_availability_paired_b1200_pairwise.csv \
  --instance-output experiments/runs/city_car_availability_paired_b1200_pairwise_by_instance.csv \
  --summary-output experiments/runs/city_car_availability_paired_b1200_pairwise_summary.csv
```

## Outputs

- `experiments/runs/city_car_availability_paired_b1200.csv`
- `experiments/runs/city_car_availability_paired_b1200_summary.csv`
- `experiments/runs/city_car_availability_paired_b1200_pairwise.csv`
- `experiments/runs/city_car_availability_paired_b1200_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_paired_b1200_pairwise_summary.csv`

## Result Shape

- Raw rows: 1230.
- Summary rows: 25.
- Paired run rows: 1800.
- Paired by-instance rows: 180.
- Paired summary rows: 30.
- Instances: `Mauritania10n`, `Colombia11n`, `Angola12n`, `Peru13n`,
  `Libia14n`, and `BrasilRJ14n`.
- Scenarios: `all`, `city_1_primary_only`, `even_primary_only`,
  `last_city_primary_only`, and `paper_odd_primary_only`.
- Heuristic runs: 10 seeds per instance/scenario/heuristic.
- Heuristic budget: 1200 `solution_cost` calls per run.
- Evidence labels:
  - exact rows: `new_variant_exact_result`;
  - heuristic rows: `new_variant_heuristic_result`.

All 30 exact references solved within the documented `--max-states` limit.

## Summary

Mean gap to exact, in percent:

| Algorithm | `all` | `city_1_primary_only` | `even_primary_only` | `last_city_primary_only` | `paper_odd_primary_only` |
| --- | ---: | ---: | ---: | ---: | ---: |
| GRASP+VND | 3.073 | 3.813 | 3.405 | 3.493 | 0.331 |
| ILS | 0.560 | 0.804 | 1.576 | 2.580 | 1.347 |
| Memetic | 6.900 | 8.448 | 6.835 | 6.668 | 4.503 |
| Local search | 109.652 | 173.719 | 109.652 | 109.652 | 21.339 |

Exact-match run counts out of 60 heuristic runs per scenario:

| Algorithm | `all` | `city_1_primary_only` | `even_primary_only` | `last_city_primary_only` | `paper_odd_primary_only` |
| --- | ---: | ---: | ---: | ---: | ---: |
| GRASP+VND | 24 | 22 | 18 | 21 | 30 |
| ILS | 27 | 27 | 14 | 20 | 15 |
| Memetic | 1 | 1 | 1 | 1 | 3 |
| Local search | 0 | 0 | 0 | 0 | 0 |

Paired ILS versus GRASP+VND direction counts out of 60 paired runs per
scenario:

| Scenario | ILS better | GRASP+VND better | Tie | Sign-test p |
| --- | ---: | ---: | ---: | ---: |
| `all` | 23 | 19 | 18 | 0.644 |
| `city_1_primary_only` | 30 | 14 | 16 | 0.023 |
| `even_primary_only` | 20 | 25 | 15 | 0.551 |
| `last_city_primary_only` | 23 | 23 | 14 | 1.000 |
| `paper_odd_primary_only` | 8 | 38 | 14 | 9.25e-06 |

Paired ILS versus memetic direction counts out of 60 paired runs per scenario:

| Scenario | ILS better | Memetic better | Tie | Sign-test p |
| --- | ---: | ---: | ---: | ---: |
| `all` | 59 | 1 | 0 | 1.06e-16 |
| `city_1_primary_only` | 55 | 5 | 0 | 1.04e-11 |
| `even_primary_only` | 54 | 6 | 0 | 9.72e-11 |
| `last_city_primary_only` | 50 | 10 | 0 | 1.62e-07 |
| `paper_odd_primary_only` | 52 | 5 | 3 | 6.40e-11 |

Paired GRASP+VND versus memetic direction counts out of 60 paired runs per
scenario:

| Scenario | GRASP+VND better | Memetic better | Tie | Sign-test p |
| --- | ---: | ---: | ---: | ---: |
| `all` | 53 | 6 | 1 | 1.75e-10 |
| `city_1_primary_only` | 53 | 6 | 1 | 1.75e-10 |
| `even_primary_only` | 51 | 9 | 0 | 3.09e-08 |
| `last_city_primary_only` | 52 | 8 | 0 | 5.21e-09 |
| `paper_odd_primary_only` | 57 | 1 | 2 | 4.09e-16 |

## Interpretation

- Budget 1200 improves the competitive algorithms over budget 600, but does
  not change the main scenario split.
- ILS has the lowest mean gap in four of five scenarios, but its paired
  advantage over GRASP+VND is clear only on `city_1_primary_only` at this
  budget. The `all`, `even_primary_only`, and `last_city_primary_only` paired
  directions are mixed or tied-heavy.
- GRASP+VND remains the stronger comparator on `paper_odd_primary_only`, with
  lower mean gap, more exact matches, and a clear paired direction advantage.
- Both ILS and GRASP+VND dominate the local memetic baseline by paired direction
  in every scenario at this budget.
- Local-search-only remains a sanity baseline and is not competitive.
- The completed b600/b1200 protocol supports a scenario-specific availability
  interpretation, not a universal heuristic baseline.

## Validation

Commands run:

```bash
python scripts/run_city_car_availability_smoke.py --max-cities 14 --max-states 25000000 --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car data/instances/noneuclidean/Peru13n.car data/instances/noneuclidean/Libia14n.car data/instances/noneuclidean/BrasilRJ14n.car --scenario-config experiments/protocols/city_car_availability_dynamic_v1.json --heuristic grasp_vnd --heuristic ils --heuristic local_search --heuristic memetic --heuristic-runs 10 --heuristic-budget 1200 --grasp-iterations 100 --grasp-rcl-size 2 --grasp-local-search-passes 1 --ils-iterations 100 --ils-perturbation-strength 2 --ils-local-search-passes 1 --ils-initialization greedy --ils-rcl-size 2 --ils-neighborhood-profile default --ils-acceptance improvement --ils-perturbation-profile block_reinsert --local-search-passes 1 --memetic-population-size 50 --memetic-iterations 100 --memetic-local-passes 1 --analysis-scope city_car_availability_paired_b1200 --output experiments/runs/city_car_availability_paired_b1200.csv --summary-output experiments/runs/city_car_availability_paired_b1200_summary.csv
python scripts/analyze_city_car_availability_pairwise.py --input experiments/runs/city_car_availability_paired_b1200.csv --pair ils_vs_grasp:ils:grasp_vnd --pair ils_vs_memetic:ils:memetic --pair grasp_vs_memetic:grasp_vnd:memetic --pair ils_vs_local:ils:local_search --pair grasp_vs_local:grasp_vnd:local_search --pair memetic_vs_local:memetic:local_search --protocol-label city_car_availability_paired_v1_pairwise --budget-label b1200 --evidence-label new_variant_heuristic_result --analysis-scope city_car_availability_pairwise_b1200 --output experiments/runs/city_car_availability_paired_b1200_pairwise.csv --instance-output experiments/runs/city_car_availability_paired_b1200_pairwise_by_instance.csv --summary-output experiments/runs/city_car_availability_paired_b1200_pairwise_summary.csv
```

Observed results:

- Protocol run: 1230 raw rows and 25 summary rows written.
- Pairwise analysis: 1800 paired run rows, 180 by-instance rows, and 30
  summary rows written.
