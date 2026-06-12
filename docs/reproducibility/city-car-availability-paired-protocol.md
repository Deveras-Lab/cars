# City-Car Availability Paired Protocol

Date: 2026-06-12

## Status

This protocol has been executed for both planned budgets. It remains a
new-variant heuristic result, not a reproduction result from the SBPO 2025
paper.

- Current artifact evidence label: `new_variant_heuristic_result`
- Source evidence label: `new_variant_heuristic_result`
- Result evidence label after execution: `new_variant_heuristic_result`
- Analysis scopes after execution: `city_car_availability_paired_b600` and
  `city_car_availability_paired_b1200`
- Work unit: `solution_cost_calls`
- Execution reports:
  - `docs/reproducibility/city-car-availability-paired-b600-report.md`
  - `docs/reproducibility/city-car-availability-paired-b1200-report.md`

## Source Artifacts

- `docs/reproducibility/city-car-availability-hard-budget-smoke-report.md`
- `experiments/runs/city_car_availability_hard_budget_smoke.csv`
- `experiments/runs/city_car_availability_hard_budget_smoke_summary.csv`
- `experiments/protocols/city_car_availability_dynamic_v1.json`
- `experiments/protocols/city_car_availability_paired_v1.json`

## Scientific Boundary

This protocol belongs to the new city-car pickup availability variant. It is
not a reproduction claim for the SBPO 2025 paper.

Use only non-Euclidean explicit-matrix instances. Euclidean rows remain
excluded until the original `EUC_2D`/`VECTOR` conversion is resolved.

## Hypotheses

1. ILS remains the stronger comparator than GRASP+VND on most restricted
   availability scenarios under larger paired sampling.
2. GRASP+VND may remain competitive on `paper_odd_primary_only`, because the
   first smoke showed only a small gap against ILS in that scenario.
3. Local-search-only remains a sanity baseline and should not be promoted unless
   it unexpectedly closes the exact gap.

## Scope

- Instances: 6 non-Euclidean validation instances from 10 to 14 cities.
- Scenarios: `all`, `city_1_primary_only`, `paper_odd_primary_only`,
  `even_primary_only`, `last_city_primary_only`.
- Runs: 10 seeds per instance/scenario/heuristic/budget.
- Budgets: 600 and 1200 complete objective evaluations.
- Exact reference: Python exact DP for each restricted-availability scenario,
  with `--max-states 25000000`.

Instances:

- `data/instances/noneuclidean/Mauritania10n.car`
- `data/instances/noneuclidean/Colombia11n.car`
- `data/instances/noneuclidean/Angola12n.car`
- `data/instances/noneuclidean/Peru13n.car`
- `data/instances/noneuclidean/Libia14n.car`
- `data/instances/noneuclidean/BrasilRJ14n.car`

## Configurations

| Algorithm | Role | Parameters |
| --- | --- | --- |
| `grasp_vnd` | GRASP+VND comparator | `iterations=100`, `rcl_size=2`, `local_search_passes=1` |
| `ils` | ILS comparator | `iterations=100`, `initialization=greedy`, `perturbation_profile=block_reinsert`, `perturbation_strength=2`, `acceptance=improvement` |
| `local_search` | sanity baseline | `local_search_passes=1` |
| `memetic` | Python memetic baseline | `population_size=50`, `iterations=100`, `local_passes=1` |

The Python memetic baseline is included as an availability-aware local
implementation, not as the unavailable original paper implementation.

## Commands

Budget 600:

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

Budget 1200:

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

## Planned Outputs

- `experiments/runs/city_car_availability_paired_b600.csv`
- `experiments/runs/city_car_availability_paired_b600_summary.csv`
- `experiments/runs/city_car_availability_paired_b600_pairwise.csv`
- `experiments/runs/city_car_availability_paired_b600_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_paired_b600_pairwise_summary.csv`
- `experiments/runs/city_car_availability_paired_b1200.csv`
- `experiments/runs/city_car_availability_paired_b1200_summary.csv`
- `experiments/runs/city_car_availability_paired_b1200_pairwise.csv`
- `experiments/runs/city_car_availability_paired_b1200_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_paired_b1200_pairwise_summary.csv`

All planned output files above have been generated.

## Analysis Plan

Report, at minimum, by budget, scenario, algorithm, and instance class:

- best cost;
- mean cost;
- median cost;
- mean gap to exact;
- exact-match run count;
- mean evaluations;
- budget-exhausted runs;
- mean time.

Then compute paired comparisons by `(instance, scenario, run, seed, budget)`
for:

- `ils` versus `grasp_vnd`;
- `ils` versus `memetic`;
- `grasp_vnd` versus `memetic`;
- `ils` versus `local_search`;
- `grasp_vnd` versus `local_search`;
- `memetic` versus `local_search`.

Budget 600 paired analysis:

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

Budget 1200 paired analysis:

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

The paired analyzer reports per-run deltas, per-instance summaries, scenario
summaries, and two-sided exact sign tests excluding ties.

## Results Boundary

- This is a completed new-variant protocol, not a reproduction result.
- The exact DP reference is Python-only for restricted availability.
- All 30 exact references per budget solved within `--max-states 25000000`.
- The six-instance scope is an expanded exact-anchored validation subset, not
  the full 17-instance non-Euclidean suite.
- The result supports a scenario-specific interpretation: ILS is stronger by
  mean gap in most scenarios, while GRASP+VND remains stronger on
  `paper_odd_primary_only`.
- The result should not be used as a universal availability heuristic baseline
  without a larger follow-up protocol.
