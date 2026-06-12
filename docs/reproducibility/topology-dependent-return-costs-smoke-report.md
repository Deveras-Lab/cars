# Topology-Dependent Return-Cost Smoke Report

Date: 2026-06-12

Evidence class: `new_variant_exact_result`

## Scope

This report records the first executable scaffold for the
`var_topology_dependent_return_costs` CaRS variation. It belongs to the
original local CaRS benchmark platform inspired by SBPO 2025. It is not a
reproduction of the prior paper, not evidence about the unavailable original
GLPK model, and not evidence that the Euclidean `EUC_2D`/`VECTOR` semantics are
paper-equivalent.

The implementation keeps the existing route, edge-car, rental-segment,
pickup-availability, and return-city feasibility semantics. It changes only the
scenario-level return-fee table used when closing rental segments.

## Artifacts

- Theory: `docs/theory/topology_dependent_return_costs_variant.md`
- Scenario config:
  `experiments/configs/topology_return_cost_smoke_scenarios_v1.json`
- Protocol:
  `experiments/protocols/topology_return_cost_smoke_v1.json`
- Runner:
  `scripts/run_topology_return_cost_smoke.py`
- Raw output:
  `experiments/runs/topology_return_cost_smoke.csv`
- Summary output:
  `experiments/runs/topology_return_cost_smoke_summary.csv`
- Follow-up heuristic smoke:
  `docs/reproducibility/topology-dependent-return-costs-heuristic-smoke-report.md`
- Focused tests:
  `tests/test_variants.py`
- Smoke-runner tests:
  `tests/test_topology_return_cost_smoke.py`

## Command

```bash
PYTHONPATH=src python scripts/run_topology_return_cost_smoke.py --max-cities 12 --max-states 2000000 --scenario-config experiments/configs/topology_return_cost_smoke_scenarios_v1.json --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car --output experiments/runs/topology_return_cost_smoke.csv --summary-output experiments/runs/topology_return_cost_smoke_summary.csv
```

## Result Summary

| Scenario | Instances | Mean exact cost | Mean delta vs base | Max delta vs base | Mean override hits |
| --- | ---: | ---: | ---: | ---: | ---: |
| `base_return_table` | 3 | 640.67 | 0.00 | 0.00 | 0.00 |
| `penalize_car1_city1_to_city2_return` | 3 | 640.67 | 0.00 | 0.00 | 0.00 |
| `penalize_smoke_witness_returns` | 3 | 661.33 | 20.67 | 42.00 | 0.00 |

By instance for `penalize_smoke_witness_returns`:

| Instance | Base exact | Witness exact | Delta |
| --- | ---: | ---: | ---: |
| `Mauritania10n` | 612 | 612 | 0 |
| `Colombia11n` | 639 | 681 | 42 |
| `Angola12n` | 671 | 691 | 20 |

The control scenario exactly preserves the current parsed return-fee table on
the three non-Euclidean smoke instances. The single `r_1(1,2)` penalty is loaded
and solved but does not affect the exact optimum on this subset. The witness
scenario penalizes return triples observed in the control solutions; the exact
solver changes the optimum on two of three instances and avoids the overridden
return triples in the resulting witness solutions.

## Implementation Notes

The new public helpers are:

- `TopologyReturnCostScenario`
- `with_return_costs`
- `topology_return_cost_scenario_from_mapping`
- `load_topology_return_cost_scenarios`
- `apply_topology_return_cost_definition`

The scenario loader accepts an empty `return_cost_overrides` list for the
`base_return_table` control and rejects malformed scenario entries. Same-city
return overrides are rejected in this first version because the evaluator skips
same-city segment return costs while the exact DP has a closing-state accounting
path that must be formalized before diagonal overrides are allowed.

## Validation

Focused validation executed:

```bash
python -m py_compile scripts/run_topology_return_cost_smoke.py src/graph_optimization/variants.py tests/test_variants.py
PYTHONPATH=src python -m unittest tests.test_variants
PYTHONPATH=src python -m unittest tests.test_topology_return_cost_smoke
```

Observed focused-test result:

```text
tests.test_variants: Ran 19 tests, OK
tests.test_topology_return_cost_smoke: Ran 2 tests, OK
OK
```

## Limitations

- This is an exact-only smoke on three non-Euclidean explicit-matrix instances.
- The witness scenario is synthetic and derived from local exact control
  solutions; it is useful for integration evidence, not external benchmarking.
- Heuristic adaptation is documented separately in
  `docs/reproducibility/topology-dependent-return-costs-heuristic-smoke-report.md`.
- No Euclidean claim is made.
- No changed-objective row should be compared as if it were the same SBPO 2025
  instance.

## Next Steps

1. Use the executed b600 confirmation as the generic GRASP+VND versus ILS
   comparator evidence.
2. Use `ils_return_cost` as the first topology-return-cost-aware candidate and
   confirm it before expanding beyond generic heuristic reuse.
