# City-Car Availability Paired B600 Report

Date: 2026-06-12

## Scope

This is the budget-600 execution of the proposed paired hard-budget protocol for
the city-car pickup availability CaRS variation. It is a
`new_variant_heuristic_result` on the non-Euclidean validation track.

This is not a reproduction result from the SBPO 2025 paper. The Python memetic
baseline is the local availability-aware implementation, not the unavailable
original paper implementation. The companion budget-1200 execution is
documented in
`docs/reproducibility/city-car-availability-paired-b1200-report.md`.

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
  --heuristic-budget 600 \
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
  --analysis-scope city_car_availability_paired_b600 \
  --output experiments/runs/city_car_availability_paired_b600.csv \
  --summary-output experiments/runs/city_car_availability_paired_b600_summary.csv
```

Pairwise analysis:

```bash
python scripts/analyze_city_car_availability_pairwise.py \
  --input experiments/runs/city_car_availability_paired_b600.csv \
  --pair ils_vs_grasp:ils:grasp_vnd \
  --pair ils_vs_memetic:ils:memetic \
  --pair grasp_vs_memetic:grasp_vnd:memetic \
  --pair ils_vs_local:ils:local_search \
  --pair grasp_vs_local:grasp_vnd:local_search \
  --pair memetic_vs_local:memetic:local_search \
  --protocol-label city_car_availability_paired_v1_pairwise \
  --budget-label b600 \
  --evidence-label new_variant_heuristic_result \
  --analysis-scope city_car_availability_pairwise_b600 \
  --output experiments/runs/city_car_availability_paired_b600_pairwise.csv \
  --instance-output experiments/runs/city_car_availability_paired_b600_pairwise_by_instance.csv \
  --summary-output experiments/runs/city_car_availability_paired_b600_pairwise_summary.csv
```

## Outputs

- `experiments/runs/city_car_availability_paired_b600.csv`
- `experiments/runs/city_car_availability_paired_b600_summary.csv`
- `experiments/runs/city_car_availability_paired_b600_pairwise.csv`
- `experiments/runs/city_car_availability_paired_b600_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_paired_b600_pairwise_summary.csv`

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
- Heuristic budget: 600 `solution_cost` calls per run.
- Evidence labels:
  - exact rows: `new_variant_exact_result`;
  - heuristic rows: `new_variant_heuristic_result`.

All 30 exact references solved within the documented `--max-states` limit.

## Summary

Mean gap to exact, in percent:

| Algorithm | `all` | `city_1_primary_only` | `even_primary_only` | `last_city_primary_only` | `paper_odd_primary_only` |
| --- | ---: | ---: | ---: | ---: | ---: |
| GRASP+VND | 6.413 | 7.368 | 9.790 | 8.090 | 0.990 |
| ILS | 1.134 | 1.527 | 2.649 | 3.158 | 2.028 |
| Memetic | 9.268 | 11.444 | 9.278 | 9.615 | 6.877 |
| Local search | 109.652 | 173.719 | 109.652 | 109.652 | 21.339 |

Exact-match run counts out of 60 heuristic runs per scenario:

| Algorithm | `all` | `city_1_primary_only` | `even_primary_only` | `last_city_primary_only` | `paper_odd_primary_only` |
| --- | ---: | ---: | ---: | ---: | ---: |
| GRASP+VND | 14 | 9 | 8 | 14 | 23 |
| ILS | 14 | 15 | 8 | 11 | 7 |
| Memetic | 1 | 0 | 0 | 0 | 2 |
| Local search | 0 | 0 | 0 | 0 | 0 |

Paired ILS versus GRASP+VND direction counts out of 60 paired runs per scenario:

| Scenario | ILS better | GRASP+VND better | Tie | Sign-test p |
| --- | ---: | ---: | ---: | ---: |
| `all` | 32 | 16 | 12 | 0.029 |
| `city_1_primary_only` | 38 | 16 | 6 | 0.004 |
| `even_primary_only` | 31 | 20 | 9 | 0.161 |
| `last_city_primary_only` | 30 | 20 | 10 | 0.203 |
| `paper_odd_primary_only` | 10 | 42 | 8 | 9.06e-06 |

Paired ILS versus memetic direction counts out of 60 paired runs per scenario:

| Scenario | ILS better | Memetic better | Tie | Sign-test p |
| --- | ---: | ---: | ---: | ---: |
| `all` | 59 | 1 | 0 | 1.06e-16 |
| `city_1_primary_only` | 58 | 2 | 0 | 3.18e-15 |
| `even_primary_only` | 54 | 6 | 0 | 9.72e-11 |
| `last_city_primary_only` | 51 | 9 | 0 | 3.09e-08 |
| `paper_odd_primary_only` | 55 | 4 | 1 | 1.70e-12 |

Paired GRASP+VND versus memetic direction counts out of 60 paired runs per
scenario:

| Scenario | GRASP+VND better | Memetic better | Tie | Sign-test p |
| --- | ---: | ---: | ---: | ---: |
| `all` | 48 | 12 | 0 | 3.18e-06 |
| `city_1_primary_only` | 49 | 11 | 0 | 7.56e-07 |
| `even_primary_only` | 43 | 17 | 0 | 0.001 |
| `last_city_primary_only` | 46 | 14 | 0 | 4.22e-05 |
| `paper_odd_primary_only` | 58 | 1 | 1 | 2.08e-16 |

## Interpretation

- ILS is the strongest descriptive comparator by mean gap in four of five
  scenarios at budget 600.
- GRASP+VND remains stronger on `paper_odd_primary_only`, with lower mean gap,
  more exact matches, and a clear paired direction advantage.
- ILS dominates the local memetic baseline in every scenario at this budget.
- GRASP+VND also beats the memetic baseline by paired direction in every
  scenario, although `even_primary_only` has a slightly lower mean gap for the
  memetic baseline because mean magnitude and paired direction disagree.
- Local-search-only remains a sanity baseline and is not competitive.
- These results should now be read together with the budget-1200 companion
  report before selecting or promoting any availability-variant baseline.

## Validation

Commands run:

```bash
python -m json.tool experiments/protocols/city_car_availability_paired_v1.json
python scripts/run_city_car_availability_smoke.py --max-cities 14 --max-states 25000000 --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car data/instances/noneuclidean/Peru13n.car data/instances/noneuclidean/Libia14n.car data/instances/noneuclidean/BrasilRJ14n.car --scenario-config experiments/protocols/city_car_availability_dynamic_v1.json --heuristic grasp_vnd --heuristic ils --heuristic local_search --heuristic memetic --heuristic-runs 10 --heuristic-budget 600 --grasp-iterations 100 --grasp-rcl-size 2 --grasp-local-search-passes 1 --ils-iterations 100 --ils-perturbation-strength 2 --ils-local-search-passes 1 --ils-initialization greedy --ils-rcl-size 2 --ils-neighborhood-profile default --ils-acceptance improvement --ils-perturbation-profile block_reinsert --local-search-passes 1 --memetic-population-size 50 --memetic-iterations 100 --memetic-local-passes 1 --analysis-scope city_car_availability_paired_b600 --output experiments/runs/city_car_availability_paired_b600.csv --summary-output experiments/runs/city_car_availability_paired_b600_summary.csv
python scripts/analyze_city_car_availability_pairwise.py --input experiments/runs/city_car_availability_paired_b600.csv --pair ils_vs_grasp:ils:grasp_vnd --pair ils_vs_memetic:ils:memetic --pair grasp_vs_memetic:grasp_vnd:memetic --pair ils_vs_local:ils:local_search --pair grasp_vs_local:grasp_vnd:local_search --pair memetic_vs_local:memetic:local_search --protocol-label city_car_availability_paired_v1_pairwise --budget-label b600 --evidence-label new_variant_heuristic_result --analysis-scope city_car_availability_pairwise_b600 --output experiments/runs/city_car_availability_paired_b600_pairwise.csv --instance-output experiments/runs/city_car_availability_paired_b600_pairwise_by_instance.csv --summary-output experiments/runs/city_car_availability_paired_b600_pairwise_summary.csv
```

Observed results:

- Protocol JSON formatting: OK.
- Protocol run: 1230 raw rows and 25 summary rows written.
- Pairwise analysis: 1800 paired run rows, 180 by-instance rows, and 30
  summary rows written.
