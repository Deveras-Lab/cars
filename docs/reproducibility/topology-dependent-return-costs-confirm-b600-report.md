# Topology-Dependent Return-Cost B600 Confirmation Report

Date: 2026-06-12

Evidence class: `new_variant_heuristic_result`

## Scope

This report records a six-instance confirmation for the
`var_topology_dependent_return_costs` CaRS variation. It extends the
three-instance heuristic smoke to six non-Euclidean explicit-matrix instances,
using exact DP anchors and hard `solution_cost_calls` budgets.

This is original local benchmark evidence inspired by SBPO 2025. It is not a
paper reproduction result, not Euclidean evidence, and not evidence about the
unavailable original GLPK environment.

## Artifacts

- Protocol:
  `experiments/protocols/topology_return_cost_confirm_b600_v1.json`
- Raw output:
  `experiments/runs/topology_return_cost_confirm_b600.csv`
- Summary output:
  `experiments/runs/topology_return_cost_confirm_b600_summary.csv`
- Pairwise output:
  `experiments/runs/topology_return_cost_confirm_b600_pairwise.csv`
- Pairwise by-instance output:
  `experiments/runs/topology_return_cost_confirm_b600_pairwise_by_instance.csv`
- Pairwise summary:
  `experiments/runs/topology_return_cost_confirm_b600_pairwise_summary.csv`

## Command

```bash
PYTHONPATH=src python scripts/run_topology_return_cost_smoke.py --max-cities 14 --max-states 25000000 --scenario-config experiments/configs/topology_return_cost_smoke_scenarios_v1.json --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car data/instances/noneuclidean/Peru13n.car data/instances/noneuclidean/Libia14n.car data/instances/noneuclidean/BrasilRJ14n.car --protocol-label topology_return_cost_confirm_b600_v1 --analysis-scope topology_return_cost_confirm_b600 --heuristic grasp_vnd --heuristic ils --heuristic-runs 10 --heuristic-budget 600 --grasp-iterations 100 --grasp-rcl-size 2 --grasp-local-search-passes 1 --ils-iterations 100 --ils-perturbation-strength 2 --ils-local-search-passes 1 --ils-initialization greedy --ils-rcl-size 2 --local-search-passes 1 --output experiments/runs/topology_return_cost_confirm_b600.csv --summary-output experiments/runs/topology_return_cost_confirm_b600_summary.csv
```

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py --input experiments/runs/topology_return_cost_confirm_b600.csv --pair grasp_vs_ils_base:grasp_vnd:base_return_table:ils:base_return_table --pair grasp_vs_ils_single_return:grasp_vnd:penalize_car1_city1_to_city2_return:ils:penalize_car1_city1_to_city2_return --pair grasp_vs_ils_witness_returns:grasp_vnd:penalize_smoke_witness_returns:ils:penalize_smoke_witness_returns --protocol-label topology_return_cost_confirm_b600_pairwise_v1 --evidence-label new_variant_heuristic_result --analysis-scope topology_return_cost_confirm_b600_pairwise --output experiments/runs/topology_return_cost_confirm_b600_pairwise.csv --instance-output experiments/runs/topology_return_cost_confirm_b600_pairwise_by_instance.csv --summary-output experiments/runs/topology_return_cost_confirm_b600_pairwise_summary.csv
```

## Validation Set

Instances:

- `Mauritania10n`
- `Colombia11n`
- `Angola12n`
- `Peru13n`
- `Libia14n`
- `BrasilRJ14n`

Scenarios:

- `base_return_table`
- `penalize_car1_city1_to_city2_return`
- `penalize_smoke_witness_returns`

The witness-return scenario changed the exact reference only on `Colombia11n`
and `Angola12n`. On the added instances `Peru13n`, `Libia14n`, and
`BrasilRJ14n`, the exact optimum avoided the penalized return triples.

## Result Summary

Each heuristic used 10 runs per instance/scenario with a hard budget of 600
`solution_cost_calls`.

| Algorithm | Scenario | Mean exact gap % | Exact-match runs | Best cost | Budget-exhausted runs |
| --- | --- | ---: | ---: | ---: | ---: |
| `grasp_vnd` | `base_return_table` | 6.41 | 14 | 169 | 60 |
| `grasp_vnd` | `penalize_car1_city1_to_city2_return` | 6.41 | 14 | 169 | 60 |
| `grasp_vnd` | `penalize_smoke_witness_returns` | 9.35 | 6 | 169 | 60 |
| `ils` | `base_return_table` | 9.76 | 1 | 171 | 56 |
| `ils` | `penalize_car1_city1_to_city2_return` | 9.76 | 1 | 171 | 56 |
| `ils` | `penalize_smoke_witness_returns` | 14.85 | 1 | 182 | 55 |

Pairwise GRASP+VND vs ILS:

| Scenario | GRASP+VND better | ILS better | Ties | Mean delta GRASP-ILS | Sign-test p |
| --- | ---: | ---: | ---: | ---: | ---: |
| `base_return_table` | 46 | 9 | 5 | -17.73 | 4.34e-07 |
| `penalize_car1_city1_to_city2_return` | 46 | 9 | 5 | -17.73 | 4.34e-07 |
| `penalize_smoke_witness_returns` | 45 | 13 | 2 | -29.65 | 3.01e-05 |

Negative mean deltas favor GRASP+VND.

## Interpretation

This confirmation strengthens the smoke finding: the existing GRASP+VND
implementation is the stronger generic comparator than the current ILS
configuration for topology-dependent return-cost scenarios at budget 600.

It still does not constitute a topology-specific heuristic contribution. The
algorithms reuse the generic evaluator and generic route/segment local-search
machinery. The next contribution should add a return-cost-aware construction,
perturbation, or local-search operator, then test it against this confirmed
GRASP+VND comparator.

## Limitations

- Six non-Euclidean instances are included; this is not the full 17-instance
  exact-known set.
- The witness-return scenario is synthetic and derived from prior smoke
  solutions.
- The confirmation uses only budget 600; no budget-sensitivity claim is made.
- No Euclidean or paper-equivalent claim is made.
- No final global CaRS baseline is selected.

## Validation

Executed validation for this cycle:

```bash
python -m json.tool experiments/protocols/topology_return_cost_confirm_b600_v1.json
PYTHONPATH=src python -m unittest tests.test_topology_return_cost_smoke tests.test_next_session_roadmap
python scripts/validate_reproducibility_hygiene.py --include-csv --json
git diff --check
PYTHONPATH=src python -m unittest discover -s tests
```

Observed status:

- focused tests: 7 tests passed;
- reproducibility hygiene: `status: ok`, `error_count: 0`;
- full Python suite: 395 tests passed;
- Rust tests were not required because no Rust code or Rust parser/exact
  semantics changed.

## Next Steps

1. Use `docs/reproducibility/topology-dependent-return-costs-ils-return-cost-confirm-b600-report.md`
   as the confirmation evidence for `ils_return_cost`.
2. Test budget sensitivity at 600 and 1200, then a mixed policy combining
   `return_cost+regret` with the strongest route/block perturbations.
3. If the candidate remains strong, expand to the 17-instance exact-known
   non-Euclidean set.
