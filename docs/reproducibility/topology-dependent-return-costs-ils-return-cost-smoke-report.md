# Topology-Dependent Return Costs: ILS Return-Cost Smoke

Date: 2026-06-12

## Scope

This smoke exposes the existing ILS `alns_return_cost_regret` perturbation as a
separate topology-return-cost benchmark candidate, `ils_return_cost`.

This is an original local benchmark result for a changed return-cost objective.
It is not an SBPO 2025 GLPK reproduction result, not Euclidean evidence, and not
evidence about the unavailable original solver environment.

## Artifacts

- Protocol:
  `experiments/protocols/topology_return_cost_ils_return_cost_smoke_v1.json`
- Raw runs:
  `experiments/runs/topology_return_cost_ils_return_cost_smoke.csv`
- Summary:
  `experiments/runs/topology_return_cost_ils_return_cost_smoke_summary.csv`
- Pairwise runs:
  `experiments/runs/topology_return_cost_ils_return_cost_smoke_pairwise.csv`
- Pairwise by instance:
  `experiments/runs/topology_return_cost_ils_return_cost_smoke_pairwise_by_instance.csv`
- Pairwise summary:
  `experiments/runs/topology_return_cost_ils_return_cost_smoke_pairwise_summary.csv`

## Command

```bash
PYTHONPATH=src python scripts/run_topology_return_cost_smoke.py \
  --max-cities 12 \
  --max-states 2000000 \
  --scenario-config experiments/configs/topology_return_cost_smoke_scenarios_v1.json \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car \
  --protocol-label topology_return_cost_ils_return_cost_smoke_v1 \
  --analysis-scope topology_return_cost_ils_return_cost_smoke \
  --heuristic grasp_vnd \
  --heuristic ils \
  --heuristic ils_return_cost \
  --heuristic-runs 3 \
  --heuristic-budget 600 \
  --grasp-iterations 100 \
  --grasp-rcl-size 2 \
  --grasp-local-search-passes 1 \
  --ils-iterations 100 \
  --ils-perturbation-strength 2 \
  --ils-local-search-passes 1 \
  --ils-initialization greedy \
  --ils-rcl-size 2 \
  --local-search-passes 1 \
  --output experiments/runs/topology_return_cost_ils_return_cost_smoke.csv \
  --summary-output experiments/runs/topology_return_cost_ils_return_cost_smoke_summary.csv
```

Pairwise command:

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py \
  --input experiments/runs/topology_return_cost_ils_return_cost_smoke.csv \
  --pair return_vs_ils_base:ils_return_cost:base_return_table:ils:base_return_table \
  --pair return_vs_ils_single_return:ils_return_cost:penalize_car1_city1_to_city2_return:ils:penalize_car1_city1_to_city2_return \
  --pair return_vs_ils_witness_returns:ils_return_cost:penalize_smoke_witness_returns:ils:penalize_smoke_witness_returns \
  --pair return_vs_grasp_base:ils_return_cost:base_return_table:grasp_vnd:base_return_table \
  --pair return_vs_grasp_single_return:ils_return_cost:penalize_car1_city1_to_city2_return:grasp_vnd:penalize_car1_city1_to_city2_return \
  --pair return_vs_grasp_witness_returns:ils_return_cost:penalize_smoke_witness_returns:grasp_vnd:penalize_smoke_witness_returns \
  --protocol-label topology_return_cost_ils_return_cost_smoke_pairwise_v1 \
  --evidence-label new_variant_heuristic_result \
  --analysis-scope topology_return_cost_ils_return_cost_smoke_pairwise \
  --output experiments/runs/topology_return_cost_ils_return_cost_smoke_pairwise.csv \
  --instance-output experiments/runs/topology_return_cost_ils_return_cost_smoke_pairwise_by_instance.csv \
  --summary-output experiments/runs/topology_return_cost_ils_return_cost_smoke_pairwise_summary.csv
```

## Validation Set

Instances:

- `data/instances/noneuclidean/Mauritania10n.car`
- `data/instances/noneuclidean/Colombia11n.car`
- `data/instances/noneuclidean/Angola12n.car`

Scenarios:

- `base_return_table`
- `penalize_car1_city1_to_city2_return`
- `penalize_smoke_witness_returns`

The raw file has 90 rows: 9 exact-DP rows and 81 heuristic rows. The pairwise
file has 54 paired run rows.

## Result Summary

| Algorithm | Scenario | Mean Gap to Exact (%) | Exact Matches | Mean Cost | Operator Counts |
| --- | --- | ---: | ---: | ---: | --- |
| `grasp_vnd` | `base_return_table` | 7.1065 | 2/9 | 687.7778 |  |
| `ils` | `base_return_table` | 10.5150 | 0/9 | 708.7778 | generic mixed perturbations |
| `ils_return_cost` | `base_return_table` | 0.6491 | 3/9 | 644.8889 | `return_cost+regret:618` |
| `grasp_vnd` | `penalize_car1_city1_to_city2_return` | 7.1065 | 2/9 | 687.7778 |  |
| `ils` | `penalize_car1_city1_to_city2_return` | 10.5150 | 0/9 | 708.7778 | generic mixed perturbations |
| `ils_return_cost` | `penalize_car1_city1_to_city2_return` | 0.6491 | 3/9 | 644.8889 | `return_cost+regret:618` |
| `grasp_vnd` | `penalize_smoke_witness_returns` | 10.4911 | 1/9 | 732.6667 |  |
| `ils` | `penalize_smoke_witness_returns` | 12.9027 | 0/9 | 747.0000 | generic mixed perturbations |
| `ils_return_cost` | `penalize_smoke_witness_returns` | 3.0488 | 0/9 | 680.6667 | `return_cost+regret:566` |

## Pairwise Summary

`ils_return_cost` versus generic ILS:

| Scenario | Better | Worse | Ties | Mean Delta Cost | Sign-Test p |
| --- | ---: | ---: | ---: | ---: | ---: |
| `base_return_table` | 6 | 3 | 0 | -63.8889 | 0.5078 |
| `penalize_car1_city1_to_city2_return` | 6 | 3 | 0 | -63.8889 | 0.5078 |
| `penalize_smoke_witness_returns` | 5 | 3 | 1 | -66.3333 | 0.7266 |

`ils_return_cost` versus GRASP+VND:

| Scenario | Better | Worse | Ties | Mean Delta Cost | Sign-Test p |
| --- | ---: | ---: | ---: | ---: | ---: |
| `base_return_table` | 3 | 4 | 2 | -42.8889 | 1.0000 |
| `penalize_car1_city1_to_city2_return` | 3 | 4 | 2 | -42.8889 | 1.0000 |
| `penalize_smoke_witness_returns` | 3 | 6 | 0 | -52.0000 | 0.5078 |

Negative mean delta means the first algorithm, `ils_return_cost`, had lower
cost on average. The sign-test direction is still mixed against GRASP+VND.

## Interpretation

The candidate is operationally topology-aware: the runner records
`perturbation_profile=alns_return_cost_regret`, and every candidate summary row
contains `return_cost+regret` operator counts. Because the operator scores
rental segments through `instance.return_cost(car, pickup, dropoff)`, scenario
overrides are visible to the perturbation policy.

On this three-instance smoke, `ils_return_cost` improves mean exact gap over the
generic ILS in all three scenarios. Against GRASP+VND, the evidence is mixed:
mean cost favors `ils_return_cost`, but paired direction does not support a
dominance claim.

## Limitations

- Only three non-Euclidean instances are included.
- The witness scenario is targeted diagnostic evidence, not an unbiased sample.
- `ils_return_cost` reuses an existing ILS ALNS operator; this smoke promotes
  it only from hidden profile to explicit topology-variation candidate.
- No Euclidean rows are included.
- No baseline promotion is justified from this smoke.

## Validation

Commands run:

```bash
python -m json.tool experiments/protocols/topology_return_cost_ils_return_cost_smoke_v1.json
python -m py_compile scripts/run_topology_return_cost_smoke.py tests/test_topology_return_cost_smoke.py
PYTHONPATH=src python -m unittest tests.test_topology_return_cost_smoke
PYTHONPATH=src python scripts/run_topology_return_cost_smoke.py ...
PYTHONPATH=src python scripts/analyze_config_pairwise.py ...
PYTHONPATH=src python -m unittest tests.test_topology_return_cost_smoke tests.test_ils tests.test_next_session_roadmap
python scripts/validate_reproducibility_hygiene.py --include-csv --json
git diff --check
PYTHONPATH=src python -m unittest discover -s tests
```

Observed status:

- JSON validity: passed;
- py_compile: passed;
- focused topology smoke test: 5 tests passed before report updates;
- focused closeout tests: 48 tests passed;
- reproducibility hygiene: `status: ok`, `error_count: 0`;
- whitespace check: passed;
- full Python suite: 397 tests passed;
- Rust tests were not required because no Rust code, parser, evaluator, or exact
  semantics changed in this cycle.

## Next Steps

1. Use the six-instance b600 confirmation in
   `docs/reproducibility/topology-dependent-return-costs-ils-return-cost-confirm-b600-report.md`
   as the stronger evidence for `ils_return_cost`.
2. Test budget sensitivity at 600 and 1200, then a mixed adaptive policy
   combining `return_cost+regret` and the strongest route/block perturbations.
3. Keep Euclidean work on the evidence-acquisition track only.
