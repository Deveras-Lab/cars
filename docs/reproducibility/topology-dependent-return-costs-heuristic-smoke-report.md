# Topology-Dependent Return-Cost Heuristic Smoke Report

Date: 2026-06-12

Evidence class: `new_variant_heuristic_result`

## Scope

This report records the first heuristic smoke for the
`var_topology_dependent_return_costs` CaRS variation. It uses the original
local CaRS benchmark framing inspired by SBPO 2025 and is not a reproduction of
the prior paper or of its unavailable GLPK environment.

Validation is restricted to three non-Euclidean explicit-matrix instances up to
12 cities. Euclidean `EUC_2D`/`VECTOR` rows remain excluded from
paper-equivalent claims.

## Artifacts

- Exact-anchor report:
  `docs/reproducibility/topology-dependent-return-costs-smoke-report.md`
- Protocol:
  `experiments/protocols/topology_return_cost_heuristic_smoke_v1.json`
- Raw output:
  `experiments/runs/topology_return_cost_heuristic_smoke.csv`
- Summary output:
  `experiments/runs/topology_return_cost_heuristic_smoke_summary.csv`
- Pairwise output:
  `experiments/runs/topology_return_cost_heuristic_smoke_pairwise.csv`
- Pairwise by-instance output:
  `experiments/runs/topology_return_cost_heuristic_smoke_pairwise_by_instance.csv`
- Pairwise summary:
  `experiments/runs/topology_return_cost_heuristic_smoke_pairwise_summary.csv`
- Six-instance confirmation:
  `docs/reproducibility/topology-dependent-return-costs-confirm-b600-report.md`

## Commands

```bash
PYTHONPATH=src python scripts/run_topology_return_cost_smoke.py --max-cities 12 --max-states 2000000 --scenario-config experiments/configs/topology_return_cost_smoke_scenarios_v1.json --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car --protocol-label topology_return_cost_heuristic_smoke_v1 --analysis-scope topology_return_cost_heuristic_smoke --heuristic grasp_vnd --heuristic ils --heuristic local_search --heuristic-runs 3 --heuristic-budget 300 --grasp-iterations 20 --grasp-rcl-size 2 --grasp-local-search-passes 1 --ils-iterations 50 --ils-perturbation-strength 2 --ils-local-search-passes 1 --ils-initialization greedy --ils-rcl-size 2 --local-search-passes 1 --output experiments/runs/topology_return_cost_heuristic_smoke.csv --summary-output experiments/runs/topology_return_cost_heuristic_smoke_summary.csv
```

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py --input experiments/runs/topology_return_cost_heuristic_smoke.csv --pair grasp_vs_ils_base:grasp_vnd:base_return_table:ils:base_return_table --pair grasp_vs_ils_single_return:grasp_vnd:penalize_car1_city1_to_city2_return:ils:penalize_car1_city1_to_city2_return --pair grasp_vs_ils_witness_returns:grasp_vnd:penalize_smoke_witness_returns:ils:penalize_smoke_witness_returns --pair local_vs_ils_base:local_search:base_return_table:ils:base_return_table --pair local_vs_ils_single_return:local_search:penalize_car1_city1_to_city2_return:ils:penalize_car1_city1_to_city2_return --pair local_vs_ils_witness_returns:local_search:penalize_smoke_witness_returns:ils:penalize_smoke_witness_returns --protocol-label topology_return_cost_heuristic_smoke_pairwise_v1 --evidence-label new_variant_heuristic_result --analysis-scope topology_return_cost_heuristic_smoke_pairwise --output experiments/runs/topology_return_cost_heuristic_smoke_pairwise.csv --instance-output experiments/runs/topology_return_cost_heuristic_smoke_pairwise_by_instance.csv --summary-output experiments/runs/topology_return_cost_heuristic_smoke_pairwise_summary.csv
```

## Result Summary

Each heuristic used 3 runs per instance/scenario with a hard budget of 300
`solution_cost_calls`.

| Algorithm | Scenario | Best cost | Mean exact gap % | Exact-match runs | Budget-exhausted runs |
| --- | --- | ---: | ---: | ---: | ---: |
| `grasp_vnd` | `base_return_table` | 612 | 8.32 | 1 | 9 |
| `grasp_vnd` | `penalize_car1_city1_to_city2_return` | 612 | 8.32 | 1 | 9 |
| `grasp_vnd` | `penalize_smoke_witness_returns` | 612 | 13.81 | 1 | 9 |
| `ils` | `base_return_table` | 618 | 14.73 | 0 | 9 |
| `ils` | `penalize_car1_city1_to_city2_return` | 618 | 14.73 | 0 | 9 |
| `ils` | `penalize_smoke_witness_returns` | 618 | 17.07 | 0 | 8 |
| `local_search` | `base_return_table` | 1063 | 86.21 | 0 | 0 |
| `local_search` | `penalize_car1_city1_to_city2_return` | 1063 | 86.21 | 0 | 0 |
| `local_search` | `penalize_smoke_witness_returns` | 1063 | 80.59 | 0 | 0 |

Pairwise smoke summary:

| Pair | First better | Second better | Ties | Mean delta first-second |
| --- | ---: | ---: | ---: | ---: |
| `grasp_vs_ils_base` | 9 | 0 | 0 | -39.56 |
| `grasp_vs_ils_single_return` | 9 | 0 | 0 | -39.56 |
| `grasp_vs_ils_witness_returns` | 8 | 1 | 0 | -19.56 |
| `local_vs_ils_base` | 0 | 9 | 0 | 453.78 |
| `local_vs_ils_single_return` | 0 | 9 | 0 | 453.78 |
| `local_vs_ils_witness_returns` | 0 | 9 | 0 | 415.78 |

Negative mean deltas favor the first algorithm. Positive mean deltas favor the
second algorithm.

## Interpretation

GRASP+VND is the strongest heuristic in this three-instance smoke. It reaches
one exact match in each scenario and has lower mean exact gap than ILS and
local-search-only. ILS is consistently stronger than local-search-only.

This does not select a final baseline. The sample is small, the witness-return
scenario is synthetic, and every changed-objective scenario remains local
variant evidence rather than SBPO 2025 reproduction evidence.

## Validation

Executed validation for this cycle:

```bash
python -m py_compile scripts/run_topology_return_cost_smoke.py tests/test_topology_return_cost_smoke.py
PYTHONPATH=src python -m unittest tests.test_topology_return_cost_smoke tests.test_variants
```

Broader closeout validation is recorded in the final session summary for this
commit.

## Next Steps

1. Use `docs/reproducibility/topology-dependent-return-costs-ils-return-cost-confirm-b600-report.md`
   as the stronger six-instance evidence for the first topology-return-cost-aware
   candidate.
2. Test budget sensitivity and mixed policies before any full 17-instance
   comparison.
3. Keep exact anchors enabled for all instances where the exact DP remains
   feasible.
