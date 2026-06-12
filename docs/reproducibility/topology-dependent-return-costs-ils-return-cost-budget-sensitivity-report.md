# Topology-Dependent Return Costs: ILS Return-Cost Budget Sensitivity

Date: 2026-06-12

## Scope

This report compares the `ils_return_cost` candidate at hard budgets 600 and
1200 on the same six non-Euclidean explicit-matrix instances used by the b600
confirmation. It keeps the same three topology-return-cost scenarios and the
same 10 seeds per instance, scenario, and heuristic.

This is an original local benchmark result for a changed return-cost objective.
It is not an SBPO 2025 GLPK reproduction result, not Euclidean evidence, and not
evidence about the unavailable original solver environment.

## Artifacts

- Protocol:
  `experiments/protocols/topology_return_cost_ils_return_cost_budget_sensitivity_v1.json`
- Source b600 protocol:
  `experiments/protocols/topology_return_cost_ils_return_cost_confirm_b600_v1.json`
- b600 report:
  `docs/reproducibility/topology-dependent-return-costs-ils-return-cost-confirm-b600-report.md`
- b600 raw and pairwise outputs:
  `experiments/runs/topology_return_cost_ils_return_cost_confirm_b600*.csv`
- b1200 raw runs:
  `experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200.csv`
- b1200 summary:
  `experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200_summary.csv`
- b1200 pairwise runs:
  `experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200_pairwise.csv`
- b1200 pairwise by instance:
  `experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200_pairwise_by_instance.csv`
- b1200 pairwise summary:
  `experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200_pairwise_summary.csv`

## b1200 Command

```bash
PYTHONPATH=src python scripts/run_topology_return_cost_smoke.py \
  --max-cities 14 \
  --max-states 25000000 \
  --scenario-config experiments/configs/topology_return_cost_smoke_scenarios_v1.json \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car data/instances/noneuclidean/Peru13n.car data/instances/noneuclidean/Libia14n.car data/instances/noneuclidean/BrasilRJ14n.car \
  --protocol-label topology_return_cost_ils_return_cost_confirm_b1200_v1 \
  --analysis-scope topology_return_cost_ils_return_cost_confirm_b1200 \
  --heuristic grasp_vnd \
  --heuristic ils \
  --heuristic ils_return_cost \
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
  --local-search-passes 1 \
  --output experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200.csv \
  --summary-output experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200_summary.csv
```

Pairwise command:

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py \
  --input experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200.csv \
  --pair return_vs_ils_base:ils_return_cost:base_return_table:ils:base_return_table \
  --pair return_vs_ils_single_return:ils_return_cost:penalize_car1_city1_to_city2_return:ils:penalize_car1_city1_to_city2_return \
  --pair return_vs_ils_witness_returns:ils_return_cost:penalize_smoke_witness_returns:ils:penalize_smoke_witness_returns \
  --pair return_vs_grasp_base:ils_return_cost:base_return_table:grasp_vnd:base_return_table \
  --pair return_vs_grasp_single_return:ils_return_cost:penalize_car1_city1_to_city2_return:grasp_vnd:penalize_car1_city1_to_city2_return \
  --pair return_vs_grasp_witness_returns:ils_return_cost:penalize_smoke_witness_returns:grasp_vnd:penalize_smoke_witness_returns \
  --protocol-label topology_return_cost_ils_return_cost_confirm_b1200_pairwise_v1 \
  --evidence-label new_variant_heuristic_result \
  --analysis-scope topology_return_cost_ils_return_cost_confirm_b1200_pairwise \
  --output experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200_pairwise.csv \
  --instance-output experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200_pairwise_by_instance.csv \
  --summary-output experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200_pairwise_summary.csv
```

## Validation Set

Instances:

- `data/instances/noneuclidean/Mauritania10n.car`
- `data/instances/noneuclidean/Colombia11n.car`
- `data/instances/noneuclidean/Angola12n.car`
- `data/instances/noneuclidean/Peru13n.car`
- `data/instances/noneuclidean/Libia14n.car`
- `data/instances/noneuclidean/BrasilRJ14n.car`

Scenarios:

- `base_return_table`
- `penalize_car1_city1_to_city2_return`
- `penalize_smoke_witness_returns`

For both budgets, the raw file has 558 rows: 18 exact-DP rows and 540
heuristic rows. Each candidate-focused pairwise file has 360 paired run rows.

## Budget Summary

Mean exact gap by scenario:

| Budget | Scenario | GRASP+VND | ILS | `ils_return_cost` |
| ---: | --- | ---: | ---: | ---: |
| 600 | `base_return_table` | 6.4132 | 9.7592 | 1.4807 |
| 600 | `penalize_car1_city1_to_city2_return` | 6.4132 | 9.7592 | 1.4807 |
| 600 | `penalize_smoke_witness_returns` | 9.3520 | 14.8546 | 4.0833 |
| 1200 | `base_return_table` | 3.0734 | 7.5078 | 0.8379 |
| 1200 | `penalize_car1_city1_to_city2_return` | 3.0734 | 7.5078 | 0.8379 |
| 1200 | `penalize_smoke_witness_returns` | 4.5061 | 11.3449 | 2.9564 |

Exact-match runs:

| Budget | Scenario | GRASP+VND | ILS | `ils_return_cost` |
| ---: | --- | ---: | ---: | ---: |
| 600 | `base_return_table` | 14/60 | 1/60 | 17/60 |
| 600 | `penalize_car1_city1_to_city2_return` | 14/60 | 1/60 | 17/60 |
| 600 | `penalize_smoke_witness_returns` | 6/60 | 1/60 | 6/60 |
| 1200 | `base_return_table` | 24/60 | 4/60 | 21/60 |
| 1200 | `penalize_car1_city1_to_city2_return` | 24/60 | 4/60 | 21/60 |
| 1200 | `penalize_smoke_witness_returns` | 14/60 | 3/60 | 11/60 |

Mean costs:

| Budget | Scenario | GRASP+VND | ILS | `ils_return_cost` |
| ---: | --- | ---: | ---: | ---: |
| 600 | `base_return_table` | 624.5833 | 642.3167 | 597.9167 |
| 600 | `penalize_car1_city1_to_city2_return` | 624.5833 | 642.3167 | 597.9167 |
| 600 | `penalize_smoke_witness_returns` | 655.3333 | 684.9833 | 625.7833 |
| 1200 | `base_return_table` | 606.9500 | 629.6000 | 593.8500 |
| 1200 | `penalize_car1_city1_to_city2_return` | 606.9500 | 629.6000 | 593.8500 |
| 1200 | `penalize_smoke_witness_returns` | 627.9000 | 665.8833 | 618.5500 |

Increasing the cap from 600 to 1200 improved all three heuristics in all three
scenarios by mean exact gap, mean cost, and exact-match count.

## Pairwise Summary

`ils_return_cost` versus generic ILS:

| Budget | Scenario | Better | Worse | Ties | Mean Delta Cost | Sign-Test p |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `base_return_table` | 50 | 9 | 1 | -44.4000 | 5.2648e-08 |
| 600 | `penalize_car1_city1_to_city2_return` | 50 | 9 | 1 | -44.4000 | 5.2648e-08 |
| 600 | `penalize_smoke_witness_returns` | 49 | 10 | 1 | -59.2000 | 2.7063e-07 |
| 1200 | `base_return_table` | 46 | 8 | 6 | -35.7500 | 1.3843e-07 |
| 1200 | `penalize_car1_city1_to_city2_return` | 46 | 8 | 6 | -35.7500 | 1.3843e-07 |
| 1200 | `penalize_smoke_witness_returns` | 47 | 11 | 2 | -47.3333 | 2.0316e-06 |

`ils_return_cost` versus GRASP+VND:

| Budget | Scenario | Better | Worse | Ties | Mean Delta Cost | Sign-Test p |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `base_return_table` | 32 | 19 | 9 | -26.6667 | 0.0919 |
| 600 | `penalize_car1_city1_to_city2_return` | 32 | 19 | 9 | -26.6667 | 0.0919 |
| 600 | `penalize_smoke_witness_returns` | 40 | 19 | 1 | -29.5500 | 0.0086 |
| 1200 | `base_return_table` | 24 | 20 | 16 | -13.1000 | 0.6516 |
| 1200 | `penalize_car1_city1_to_city2_return` | 24 | 20 | 16 | -13.1000 | 0.6516 |
| 1200 | `penalize_smoke_witness_returns` | 29 | 22 | 9 | -9.3500 | 0.4011 |

Negative mean delta means the first algorithm, `ils_return_cost`, had lower
cost on average. The paired evidence remains strong against generic ILS at both
budgets. Against GRASP+VND, `ils_return_cost` keeps lower mean cost and lower
mean exact gap, but the b1200 paired direction is not decisive, and GRASP+VND
has more exact-match runs at b1200.

## Interpretation

The budget-sensitivity result supports three conclusions:

1. The topology-return-cost variation is producing stable, exact-anchored local
   benchmark evidence on the non-Euclidean track.
2. `ils_return_cost` is the current scoped topology-return-cost-aware candidate
   against generic ILS, including at the larger b1200 cap.
3. `ils_return_cost` should not be promoted as a global baseline over
   GRASP+VND. At b1200 the mean gap favors `ils_return_cost`, but exact-match
   frequency and paired sign-test evidence are mixed against GRASP+VND.

The next useful algorithmic step is a mixed policy that combines
return-cost-aware perturbation with route/block perturbations, followed by the
same exact-anchored six-instance protocol before any 17-instance expansion.

## Limitations

- Six non-Euclidean instances are included; this is not the full exact-known
  non-Euclidean set.
- The witness scenario is targeted diagnostic evidence, not an unbiased sample.
- `ils_return_cost` is topology-aware through `instance.return_cost`, but it is
  not an independent algorithm outside the existing ILS ALNS implementation.
- The b600 and b1200 budgets are equal hard caps, not equal consumed-evaluation
  guarantees.
- No Euclidean or paper-equivalent claim is made.
- No global CaRS baseline is selected.

## Validation

Commands run for generation:

```bash
PYTHONPATH=src python scripts/run_topology_return_cost_smoke.py ...
PYTHONPATH=src python scripts/analyze_config_pairwise.py ...
```

Closeout validation command set:

```bash
python -m json.tool experiments/protocols/topology_return_cost_ils_return_cost_budget_sensitivity_v1.json
PYTHONPATH=src python -m unittest tests.test_topology_return_cost_smoke tests.test_next_session_roadmap
python scripts/validate_reproducibility_hygiene.py --include-csv --json
git diff --check
PYTHONPATH=src python -m unittest discover -s tests
```

Observed status:

- CSV and protocol consistency checks:
  `topology_budget_sensitivity_checks=ok`;
- focused tests:
  `PYTHONPATH=src python -m unittest tests.test_topology_return_cost_smoke tests.test_next_session_roadmap`
  passed, 11 tests;
- reproducibility hygiene:
  `status: ok`, `error_count: 0`, 198 result CSVs checked;
- whitespace check:
  `git diff --check` passed;
- full Python suite:
  `PYTHONPATH=src python -m unittest discover -s tests` passed, 399 tests;
- Rust tests were not required because no Rust code, parser semantics, or exact
  solver implementation changed in this cycle.
