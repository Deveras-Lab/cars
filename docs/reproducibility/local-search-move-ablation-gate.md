# Local-Search Move Ablation Gate

Date: 2026-06-12

## Scope

This document defines the gate for the next focused local-search contribution
to the CaRS research platform.

It is not a benchmark result and it does not promote a new local-search move.
It is an experimental governance artifact for implementing, testing, and
measuring one move at a time before combining it with ILS, GRASP+VND, memetic
search, or variant-specific heuristics.

Evidence class: `diagnostic_evidence`.

Euclidean rows remain diagnostic-only because the original `EUC_2D`/`VECTOR`
semantics are unresolved.

Machine-readable protocol:

```text
experiments/protocols/local_search_move_ablation_gate_v1.json
```

## Evidence Basis

Use these current artifacts as the starting point:

- `docs/reproducibility/local-search-ablation-report.md`
- `docs/reproducibility/fixed-route-reoptimization-report.md`
- `docs/reproducibility/ils-segment-rebuild-dp-report.md`
- `tests/test_local_search.py`

The current evidence says local-search changes must be measured in isolation.
Fixed-route DP and segment-rebuild diagnostics are useful, but smoke-scale or
mechanism-specific improvements are not enough to change a baseline.

## Required Phases

### Phase 1 - Move Definition

Required evidence:

- formal move name and family: route, car, segment, or composite;
- preconditions for feasibility;
- repair rule if the move can create invalid rentals or return points;
- expected affected cost components;
- statement of whether the move is deterministic or stochastic.

### Phase 2 - Unit Semantics

Required evidence:

- focused tests in `tests/test_local_search.py`;
- at least one toy instance where the move changes the solution as intended;
- at least one no-op or infeasible case where the move is rejected or repaired;
- preservation of the SBPO-compatible all-cars-available default semantics.

### Phase 3 - Isolated Smoke

Required protocol:

- primary validation class: non-Euclidean explicit-matrix instances;
- exact reference enabled where feasible;
- first smoke on exact-known instances up to 12 cities;
- baseline local search configuration retained as a control;
- new move reported under a distinct label;
- budget reported in `solution_cost_calls`;
- fixed seeds if any stochastic choice is introduced.

Required outputs:

- raw run CSV;
- by-instance CSV when stochastic;
- summary CSV;
- pairwise CSV when compared against a control;
- interpretation report under `docs/reproducibility/`.

### Phase 4 - Isolated Decision

A move may proceed from isolated smoke to metaheuristic integration only if:

- all rows have status `ok`;
- exact-gap fields are present only when exact references were enabled;
- mean and median gap do not both degrade against the control on the validation
  set;
- paired results do not contradict the claimed direction of improvement;
- runtime or evaluation overhead is reported;
- Euclidean claims remain diagnostic-only.

Failure keeps the move diagnostic-only.

### Phase 5 - Integration Policy

Do not integrate the move into ILS, GRASP+VND, memetic search, or variant
heuristics as a promoted default until the isolated decision is documented.

Any integrated experiment must keep a no-new-move control in the same run set
and must report the move contribution separately from the metaheuristic effect.

## Forbidden Claims

Do not claim or imply that:

- this gate is an SBPO 2025 reproduction result;
- Euclidean reproduction is complete;
- a toy test or three-instance smoke promotes a local-search move;
- an integrated metaheuristic result proves the isolated value of the move;
- local Euclidean costs below paper values are improvements on the same paper
  instances;
- the local memetic implementation is the unavailable original SBPO 2025
  memetic implementation.

## Next Allowed Design Direction

The next local-search contribution should be a small, named move with unit
semantics and isolated measurement. Good candidates are a segment-level car
swap, a restricted return-point shift, or a route move followed by fixed-route
segment reoptimization, provided the move is reported independently before any
metaheuristic integration claim.
