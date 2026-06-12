# City-Car Availability Full29 Heuristic-Only Smoke Report

Date: 2026-06-12

## Scope

This is a small feasibility smoke for the proposed full29 heuristic-only
city-car availability protocol. It is a
`new_variant_heuristic_result_without_exact_reference` support artifact, not a
full protocol execution and not a competitive benchmark.

The smoke checks that `scripts/run_city_car_availability_smoke.py --skip-exact`
can run availability heuristics on a mixed small/larger non-Euclidean subset and
that the paired analyzer can process rows with blank exact-reference fields.

## Command

```bash
python scripts/run_city_car_availability_smoke.py \
  --skip-exact \
  --max-cities 17 \
  --instances \
    data/instances/noneuclidean/Mauritania10n.car \
    data/instances/noneuclidean/EUA17n.car \
  --scenario-config experiments/protocols/city_car_availability_dynamic_v1.json \
  --heuristic grasp_vnd \
  --heuristic ils \
  --heuristic-runs 2 \
  --heuristic-budget 300 \
  --grasp-iterations 20 \
  --grasp-rcl-size 2 \
  --grasp-local-search-passes 1 \
  --ils-iterations 50 \
  --ils-perturbation-strength 2 \
  --ils-local-search-passes 1 \
  --ils-initialization greedy \
  --ils-rcl-size 2 \
  --ils-neighborhood-profile default \
  --ils-acceptance improvement \
  --ils-perturbation-profile block_reinsert \
  --analysis-scope city_car_availability_full29_heuristic_only_smoke \
  --output experiments/runs/city_car_availability_full29_heuristic_only_smoke.csv \
  --summary-output experiments/runs/city_car_availability_full29_heuristic_only_smoke_summary.csv
```

Pairwise analysis:

```bash
python scripts/analyze_city_car_availability_pairwise.py \
  --input experiments/runs/city_car_availability_full29_heuristic_only_smoke.csv \
  --pair ils_vs_grasp:ils:grasp_vnd \
  --protocol-label city_car_availability_full29_heuristic_only_smoke_pairwise \
  --budget-label smoke_b300 \
  --evidence-label new_variant_heuristic_result_without_exact_reference \
  --analysis-scope city_car_availability_full29_heuristic_only_smoke_pairwise \
  --output experiments/runs/city_car_availability_full29_heuristic_only_smoke_pairwise.csv \
  --instance-output experiments/runs/city_car_availability_full29_heuristic_only_smoke_pairwise_by_instance.csv \
  --summary-output experiments/runs/city_car_availability_full29_heuristic_only_smoke_pairwise_summary.csv
```

## Outputs

- `experiments/runs/city_car_availability_full29_heuristic_only_smoke.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_smoke_summary.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_smoke_pairwise.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_smoke_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_smoke_pairwise_summary.csv`

## Result Shape

- Raw rows: 40.
- Summary rows: 10.
- Paired run rows: 20.
- Paired by-instance rows: 10.
- Paired summary rows: 5.
- Instances: `Mauritania10n` and `EUA17n`.
- Scenarios: `all`, `city_1_primary_only`, `even_primary_only`,
  `last_city_primary_only`, and `paper_odd_primary_only`.
- Algorithms: `grasp_vnd` and `ils`.
- Runs: 2 seeds per instance/scenario/algorithm.
- Budget: 300 `solution_cost` calls.

All exact-reference fields are blank by design.

## Smoke Summary

Mean costs:

| Algorithm | `all` | `city_1_primary_only` | `even_primary_only` | `last_city_primary_only` | `paper_odd_primary_only` |
| --- | ---: | ---: | ---: | ---: | ---: |
| GRASP+VND | 798.750 | 822.750 | 936.750 | 796.000 | 1536.000 |
| ILS | 732.500 | 736.250 | 747.250 | 734.750 | 1569.250 |

Paired ILS versus GRASP+VND direction counts out of 4 paired runs per scenario:

| Scenario | ILS better | GRASP+VND better | Tie | Sign-test p |
| --- | ---: | ---: | ---: | ---: |
| `all` | 4 | 0 | 0 | 0.125 |
| `city_1_primary_only` | 4 | 0 | 0 | 0.125 |
| `even_primary_only` | 3 | 1 | 0 | 0.625 |
| `last_city_primary_only` | 3 | 1 | 0 | 0.625 |
| `paper_odd_primary_only` | 0 | 4 | 0 | 0.125 |

## Interpretation

- The smoke validates the heuristic-only plumbing, not algorithm superiority.
- The pairwise analyzer preserves blank exact-gap fields and still reports
  cost-direction summaries.
- The small pattern is consistent with the exact-anchored protocol's
  scenario-specific split: ILS is stronger on flexible scenarios, while
  GRASP+VND is stronger on `paper_odd_primary_only`.
- Because this smoke has only two instances and two seeds, it should only be
  used to justify executing the proposed full29 protocol.

## Validation

Observed results:

- Heuristic-only smoke: 40 raw rows and 10 summary rows written.
- Pairwise analysis: 20 paired run rows, 10 by-instance rows, and 5 summary
  rows written.
- Exact-reference fields were intentionally left blank.
