# Topology-Dependent Return-Cost Formalization Report

Date: 2026-06-12

Evidence class: `new_variant_model_scaffold`

## Scope

This report records the formalization-only cycle for the selected
`var_topology_dependent_return_costs` hypothesis. It is not a parser,
evaluator, exact-solver, heuristic, or benchmark-result report.

The active framing is the original local CaRS benchmark inspired by SBPO 2025.
This changed-objective variation must not be interpreted as a reproduction of
the prior paper or as an improvement on the same paper instances.

## Selected Candidate

Selected candidate:

```text
var_topology_dependent_return_costs
```

Reason for selection:

- it is queued for `next_formal_variation`;
- it has direct benchmark priority `P0` in the hypothesis registry;
- it changes only rental-segment return-cost semantics;
- it can preserve the current route, edge-car, and rental-segment
  representation;
- it can start with a default `base_return_table` scenario that preserves the
  local SBPO-compatible return-cost table.

The alternative queued candidate, `var_limited_fleet_by_car_type`, remains a
higher-risk later variation because it requires explicit fleet-capacity and
reuse semantics before exact anchors can be trusted.

## Formal Artifact

The theory scaffold is:

```text
docs/theory/topology_dependent_return_costs_variant.md
```

It defines:

- the changed return-cost function `h_c(i,j; T)`;
- the unchanged travel-cost and rental-segment semantics;
- the default `base_return_table` compatibility scenario;
- an explicit `return_cost_overrides` scenario schema;
- validation rules for valid and malformed scenarios;
- the exact-anchor-first interpretation policy.

## Readiness

The research-cycle record is:

```text
docs/reproducibility/research-cycle-next-formal-variation.md
```

It binds the next formal variation starter to
`var_topology_dependent_return_costs` and records the planned non-Euclidean
smoke instances:

```text
data/instances/noneuclidean/Mauritania10n.car
data/instances/noneuclidean/Colombia11n.car
data/instances/noneuclidean/Angola12n.car
```

The next implementation cycle should run:

```bash
python scripts/check_research_cycle_readiness.py docs/reproducibility/research-cycle-next-formal-variation.md
python scripts/validate_reproducibility_hygiene.py --include-csv --json
PYTHONPATH=src python -m unittest discover -s tests
```

Closeout validation for this scaffold:

```bash
python scripts/check_research_cycle_readiness.py docs/reproducibility/research-cycle-next-formal-variation.md --json
PYTHONPATH=src python -m unittest tests.test_research_cycle_readiness tests.test_next_session_preflight tests.test_next_session_roadmap
python scripts/validate_reproducibility_hygiene.py --include-csv --json
git diff --check
PYTHONPATH=src python -m unittest discover -s tests
```

Observed status:

- research-cycle readiness: `ready`, `issue_count: 0`;
- focused tests: 31 tests passed;
- hygiene validator: `status: ok`, `error_count: 0`;
- whitespace check: passed;
- full Python suite: 388 tests passed.

## Next Implementation Steps

1. Add a scenario/config loader for `return_cost_overrides`.
2. Add evaluator tests showing the default scenario preserves parsed return
   costs.
3. Add valid and invalid scenario tests.
4. Add a tiny exact case where one return-cost override changes an optimal
   segment choice.
5. Generate small non-Euclidean exact anchors before adapting any heuristic.

## Limitations

- No result CSVs were generated in this cycle.
- No parser, evaluator, exact, Rust, or heuristic code was changed.
- Exact gaps are not available yet for this variation.
- Euclidean rows remain diagnostic or local-semantics-only unless primary
  evidence establishes paper-equivalent `EUC_2D`/`VECTOR` semantics.
