# City-Car Availability Full29 Heuristic-Only Protocol

Date: 2026-06-12

## Status

This follow-up protocol has been executed for both planned budgets.

- Evidence label after execution:
  `new_variant_heuristic_result_without_exact_reference`
- Executed budgets:
  `1200` and `2400`
- Budget-1200 report:
  `docs/reproducibility/city-car-availability-full29-heuristic-only-b1200-report.md`
- Budget-2400 report:
  `docs/reproducibility/city-car-availability-full29-heuristic-only-b2400-report.md`
- Source evidence:
  - `docs/reproducibility/city-car-availability-paired-b600-report.md`
  - `docs/reproducibility/city-car-availability-paired-b1200-report.md`
- Machine-readable protocol:
  `experiments/protocols/city_car_availability_full29_heuristic_only_v1.json`

## Purpose

The completed six-instance city-car availability protocol is exact-anchored and
supports a scenario-specific reading: ILS is stronger by mean gap in most
scenarios, while GRASP+VND remains stronger on `paper_odd_primary_only`.

This follow-up expands coverage to all 29 non-Euclidean paper benchmark rows
without solving restricted-availability exact DP references. It is intended to
test whether the ILS/GRASP scenario split persists across city counts 10 to 17
and car counts 2 to 5.

## Scientific Boundary

This protocol is heuristic-only.

- `--skip-exact` must be used.
- `exact_cost`, `gap_to_exact_percent`, `all_available_exact_cost`,
  `delta_vs_all_available_exact`, and `gap_vs_all_available_percent` are left
  blank.
- Do not report exact gaps from this protocol.
- Do not select a universal availability baseline from this protocol alone.
- Euclidean instances remain excluded until the original `EUC_2D`/`VECTOR`
  semantics are resolved.

## Scope

- Instances: all 29 non-Euclidean paper benchmark rows.
- City counts: 10 to 17.
- Car counts: 2 to 5.
- Scenarios: `all`, `city_1_primary_only`, `paper_odd_primary_only`,
  `even_primary_only`, and `last_city_primary_only`.
- Algorithms: `grasp_vnd` and `ils`.
- Runs: 10 seeds per instance/scenario/algorithm/budget.
- Budgets: 1200 and 2400 `solution_cost` calls.

## Commands

The exact commands are stored in:

```text
experiments/protocols/city_car_availability_full29_heuristic_only_v1.json
```

Each run command uses:

```bash
python scripts/run_city_car_availability_smoke.py --skip-exact ...
```

Each paired analysis command uses:

```bash
python scripts/analyze_city_car_availability_pairwise.py \
  --pair ils_vs_grasp:ils:grasp_vnd \
  --evidence-label new_variant_heuristic_result_without_exact_reference ...
```

## Outputs

Budget 1200:

- `experiments/runs/city_car_availability_full29_heuristic_only_b1200.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_b1200_summary.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_b1200_pairwise.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_b1200_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_b1200_pairwise_summary.csv`

Budget 2400:

- `experiments/runs/city_car_availability_full29_heuristic_only_b2400.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_b2400_summary.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_b2400_pairwise.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_b2400_pairwise_by_instance.csv`
- `experiments/runs/city_car_availability_full29_heuristic_only_b2400_pairwise_summary.csv`

## Interpretation Plan

Report cost-only behavior by budget, scenario, algorithm, city count, and car
count. Use paired direction and median cost delta for ILS versus GRASP+VND.
Treat sign tests as descriptive because the protocol is heuristic-only and
because repeated runs are nested within instances.

Use the six-instance exact-anchored b600/b1200 protocol as the source for any
gap-to-exact statement. If full29 heuristic-only evidence contradicts the
exact-anchored scenario split, treat it as a hypothesis for a targeted exact
follow-up rather than as a new baseline selection.

## Executed Interpretation

- At b1200, ILS has lower mean cost than GRASP+VND in four of five scenarios;
  GRASP+VND is better on `paper_odd_primary_only`.
- At b2400, ILS remains better by mean cost on `all` and
  `city_1_primary_only`, while GRASP+VND is better on `even_primary_only`,
  `last_city_primary_only`, and `paper_odd_primary_only`.
- The stricter availability scenarios are budget-sensitive in this
  heuristic-only evidence. Use this as a hypothesis for targeted exact-anchored
  follow-up, not as a gap or dominance claim.
