# Topology Return-Cost Route-Return-Mix Report

Date: 2026-06-12

## Scope

This report tests `ils_route_return_mix`, a topology-return-cost ILS profile
that alternates `return_cost+regret` and `route_block+regret` perturbations.
The objective is to check whether route/block disruption can preserve the
return-cost gains of `ils_return_cost` while improving the mixed b1200 evidence
against GRASP+VND.

This is a local `new_variant_heuristic_result` for the
topology-dependent-return-cost variation. It is not an SBPO 2025 GLPK
reproduction result, not Euclidean evidence, and not a global CaRS baseline
decision.

## Artifacts

- Protocol:
  `experiments/protocols/topology_return_cost_route_return_mix_v1.json`
- Starter record:
  `docs/reproducibility/research-cycle-topology-return-cost-route-return-mix.md`
- Raw b600:
  `experiments/runs/topology_return_cost_route_return_mix_b600.csv`
- Summary b600:
  `experiments/runs/topology_return_cost_route_return_mix_b600_summary.csv`
- Pairwise b600:
  `experiments/runs/topology_return_cost_route_return_mix_b600_pairwise.csv`
- Pairwise-by-instance b600:
  `experiments/runs/topology_return_cost_route_return_mix_b600_pairwise_by_instance.csv`
- Pairwise summary b600:
  `experiments/runs/topology_return_cost_route_return_mix_b600_pairwise_summary.csv`
- Raw b1200:
  `experiments/runs/topology_return_cost_route_return_mix_b1200.csv`
- Summary b1200:
  `experiments/runs/topology_return_cost_route_return_mix_b1200_summary.csv`
- Pairwise b1200:
  `experiments/runs/topology_return_cost_route_return_mix_b1200_pairwise.csv`
- Pairwise-by-instance b1200:
  `experiments/runs/topology_return_cost_route_return_mix_b1200_pairwise_by_instance.csv`
- Pairwise summary b1200:
  `experiments/runs/topology_return_cost_route_return_mix_b1200_pairwise_summary.csv`

## Design

The candidate reuses the existing ILS implementation and adds one perturbation
profile:

- profile: `alns_route_return_mix`;
- runner label: `ils_route_return_mix`;
- operator schedule per perturbation call:
  `return_cost+regret`, then `route_block+regret`, repeating;
- parser, evaluator, exact DP, and topology-return-cost semantics: unchanged.

The controls are `ils_return_cost`, generic `ils`, and `grasp_vnd`.

## Validation Set

- Instances: `Mauritania10n`, `Colombia11n`, `Angola12n`, `Peru13n`,
  `Libia14n`, and `BrasilRJ14n`.
- Scenarios: `base_return_table`,
  `penalize_car1_city1_to_city2_return`, and
  `penalize_smoke_witness_returns`.
- Budgets: 600 and 1200 hard `solution_cost_calls`.
- Seeds: 10 per instance/scenario/heuristic.
- Exact references: enabled for all scenarios.

Each budget output has 738 raw rows: 18 exact-DP rows and 720 heuristic rows.
Each budget has 540 paired run rows, 54 paired instance rows, and 9 pairwise
summary rows.

## Commands

b600 run:

```bash
PYTHONPATH=src python scripts/run_topology_return_cost_smoke.py --max-cities 14 --max-states 25000000 --scenario-config experiments/configs/topology_return_cost_smoke_scenarios_v1.json --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car data/instances/noneuclidean/Peru13n.car data/instances/noneuclidean/Libia14n.car data/instances/noneuclidean/BrasilRJ14n.car --protocol-label topology_return_cost_route_return_mix_b600_v1 --analysis-scope topology_return_cost_route_return_mix_b600 --heuristic grasp_vnd --heuristic ils --heuristic ils_return_cost --heuristic ils_route_return_mix --heuristic-runs 10 --heuristic-budget 600 --grasp-iterations 100 --grasp-rcl-size 2 --grasp-local-search-passes 1 --ils-iterations 100 --ils-perturbation-strength 2 --ils-local-search-passes 1 --ils-initialization greedy --ils-rcl-size 2 --local-search-passes 1 --output experiments/runs/topology_return_cost_route_return_mix_b600.csv --summary-output experiments/runs/topology_return_cost_route_return_mix_b600_summary.csv
```

b1200 used the same command with `--heuristic-budget 1200`,
`--protocol-label topology_return_cost_route_return_mix_b1200_v1`,
`--analysis-scope topology_return_cost_route_return_mix_b1200`,
`--output experiments/runs/topology_return_cost_route_return_mix_b1200.csv`,
and
`--summary-output experiments/runs/topology_return_cost_route_return_mix_b1200_summary.csv`.

Pairwise analysis used `scripts/analyze_config_pairwise.py` with the nine
candidate-versus-control pairs listed in
`experiments/protocols/topology_return_cost_route_return_mix_v1.json`.

## Summary

Mean exact gap by scenario:

| Budget | Scenario | GRASP+VND | ILS | `ils_return_cost` | `ils_route_return_mix` |
| ---: | --- | ---: | ---: | ---: | ---: |
| 600 | `base_return_table` | 6.4132 | 9.7592 | 1.4807 | 1.4202 |
| 600 | `penalize_car1_city1_to_city2_return` | 6.4132 | 9.7592 | 1.4807 | 1.4202 |
| 600 | `penalize_smoke_witness_returns` | 9.3520 | 14.8546 | 4.0833 | 2.9357 |
| 1200 | `base_return_table` | 3.0734 | 7.5078 | 0.8379 | 1.0539 |
| 1200 | `penalize_car1_city1_to_city2_return` | 3.0734 | 7.5078 | 0.8379 | 1.0539 |
| 1200 | `penalize_smoke_witness_returns` | 4.5061 | 11.3449 | 2.9564 | 2.6584 |

Exact-match runs:

| Budget | Scenario | GRASP+VND | ILS | `ils_return_cost` | `ils_route_return_mix` |
| ---: | --- | ---: | ---: | ---: | ---: |
| 600 | `base_return_table` | 14/60 | 1/60 | 17/60 | 9/60 |
| 600 | `penalize_car1_city1_to_city2_return` | 14/60 | 1/60 | 17/60 | 9/60 |
| 600 | `penalize_smoke_witness_returns` | 6/60 | 1/60 | 6/60 | 7/60 |
| 1200 | `base_return_table` | 24/60 | 4/60 | 21/60 | 13/60 |
| 1200 | `penalize_car1_city1_to_city2_return` | 24/60 | 4/60 | 21/60 | 13/60 |
| 1200 | `penalize_smoke_witness_returns` | 14/60 | 3/60 | 11/60 | 11/60 |

## Pairwise Reading

Against generic ILS, `ils_route_return_mix` is consistently stronger:

| Budget | Scenario | Better | Worse | Ties | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: |
| 600 | `base_return_table` | 48 | 12 | 0 | -8.3390 pp |
| 600 | `penalize_car1_city1_to_city2_return` | 48 | 12 | 0 | -8.3390 pp |
| 600 | `penalize_smoke_witness_returns` | 51 | 9 | 0 | -11.9189 pp |
| 1200 | `base_return_table` | 46 | 12 | 2 | -6.4539 pp |
| 1200 | `penalize_car1_city1_to_city2_return` | 46 | 12 | 2 | -6.4539 pp |
| 1200 | `penalize_smoke_witness_returns` | 50 | 10 | 0 | -8.6866 pp |

Negative mean gap delta favors `ils_route_return_mix`.

Against `ils_return_cost`, the evidence is mixed:

| Budget | Scenario | Better | Worse | Ties | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: |
| 600 | `base_return_table` | 20 | 25 | 15 | -0.0605 pp |
| 600 | `penalize_car1_city1_to_city2_return` | 20 | 25 | 15 | -0.0605 pp |
| 600 | `penalize_smoke_witness_returns` | 23 | 27 | 10 | -1.1476 pp |
| 1200 | `base_return_table` | 20 | 25 | 15 | +0.2160 pp |
| 1200 | `penalize_car1_city1_to_city2_return` | 20 | 25 | 15 | +0.2160 pp |
| 1200 | `penalize_smoke_witness_returns` | 20 | 29 | 11 | -0.2980 pp |

Against GRASP+VND, mean exact gaps favor `ils_route_return_mix`, but b1200
paired direction does not:

| Budget | Scenario | Better | Worse | Ties | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: |
| 600 | `base_return_table` | 31 | 22 | 7 | -4.9930 pp |
| 600 | `penalize_car1_city1_to_city2_return` | 31 | 22 | 7 | -4.9930 pp |
| 600 | `penalize_smoke_witness_returns` | 39 | 18 | 3 | -6.4162 pp |
| 1200 | `base_return_table` | 22 | 28 | 10 | -2.0194 pp |
| 1200 | `penalize_car1_city1_to_city2_return` | 22 | 28 | 10 | -2.0194 pp |
| 1200 | `penalize_smoke_witness_returns` | 23 | 30 | 7 | -1.8477 pp |

## Interpretation

The hypothesis is only partially supported.

Supported:

- the mixed candidate preserves a large advantage over generic ILS at both
  budgets;
- it keeps lower mean exact gaps than GRASP+VND in all six budget-scenario
  summaries;
- it improves the witness-return mean gap relative to `ils_return_cost`.

Not supported:

- it does not improve the b1200 paired direction against GRASP+VND;
- it loses more paired runs than it wins against `ils_return_cost` in every
  budget-scenario comparison;
- it has fewer exact-match runs than `ils_return_cost` on the base and
  single-return scenarios, and fewer than GRASP+VND at b1200.

Decision: keep `ils_return_cost` as the scoped topology-return-cost-aware
comparator. Treat `ils_route_return_mix` as a diagnostic mixed-policy result,
not as a new baseline and not as a full follow-up candidate for expansion.

## Next Work

The next topology-specific attempt should not simply alternate two fixed
operators. More useful follow-ups are:

- adaptive weighting between return-cost and route-block operators;
- a conditional fallback that uses route-block perturbation only after
  return-cost stagnation;
- a per-scenario ablation that separates exact-match frequency from mean-gap
  improvement.

The immediate project queue should move to the next unexecuted research cycle
unless a new topology-specific hypothesis is registered with a distinct failure
mode.

## Validation

Observed checks before this report:

```bash
python -m py_compile src/graph_optimization/ils.py scripts/run_topology_return_cost_smoke.py
PYTHONPATH=src python -m unittest tests.test_ils tests.test_topology_return_cost_smoke
```

Observed status:

- Syntax check: OK.
- Focused tests: 49 tests OK.
- b600 raw output: 738 rows.
- b600 pairwise output: 540 paired run rows.
- b1200 raw output: 738 rows.
- b1200 pairwise output: 540 paired run rows.

Closeout checks after report and protocol updates:

```bash
python scripts/validate_reproducibility_hygiene.py --include-csv --json
PYTHONPATH=src python -m unittest discover -s tests
git diff --check
```

Observed status:

- Hygiene validator with CSV: `status: ok`.
- Full Python suite: 403 tests OK.
- Diff whitespace check: OK.

These checks validate artifact consistency and regression coverage. They do not
support any stronger algorithmic claim than the scoped interpretation above.
