# Problem-Variation Formalization Gate

Date: 2026-06-12

## Scope

This document defines the gate for introducing a new CaRS problem variation in
the research platform.

It is not a benchmark result and it does not implement a new variation. It is a
governance artifact for preventing parser, evaluator, exact-solver, and
heuristic work from running ahead of a documented problem definition.

Evidence class: `diagnostic_evidence`.

Euclidean rows remain diagnostic-only because the original `EUC_2D`/`VECTOR`
semantics are unresolved.

Machine-readable protocol:

```text
experiments/protocols/problem_variation_formalization_gate_v1.json
```

## Evidence Basis

Use these existing variation artifacts as examples:

- `docs/theory/arbitrary_return_cities_variant.md`
- `docs/theory/city_car_availability_variant.md`
- `docs/reproducibility/return-set-variation-full17-report.md`
- `docs/reproducibility/city-car-availability-paired-b1200-report.md`

The current workspace supports low-risk variation work when the semantic change
is explicit, the SBPO-compatible default remains intact, and evidence labels
separate variant results from reproduction claims.

## Required Phases

### Phase 1 - Formal Scope

Required evidence:

- variation name and motivation;
- base SBPO-compatible assumptions that remain unchanged;
- exact operational assumption changed by the variation;
- feasibility implications;
- objective-function implications;
- expected relationship to the SBPO-compatible baseline, if monotonicity or
  dominance is expected.

### Phase 2 - Theory Document

Before parser or evaluator code changes, create a theory document under
`docs/theory/`.

The document must include:

- purpose;
- problem change;
- notation;
- input representation;
- validation plan;
- interpretation rules;
- limitations;
- evidence labels that future outputs should use.

### Phase 3 - Minimal Input Contract

Required evidence:

- schema or config format for the changed data;
- validation rules for malformed inputs;
- default behavior that preserves the SBPO-compatible semantics;
- at least one minimal valid example;
- at least one invalid example or rejection rule.

### Phase 4 - Evaluator and Feasibility Tests

Required evidence:

- focused parser/config tests when input syntax changes;
- evaluator tests for valid and invalid solutions;
- feasibility checks for the new constraint or objective component;
- regression test that the unchanged SBPO-compatible default still works.

### Phase 5 - Exact Anchor

For small instances, implement or adapt an exact reference when feasible.

Required protocol:

- non-Euclidean explicit-matrix instances first;
- Euclidean rows excluded or diagnostic-only;
- exact reference enabled for small instances unless the report explains why it
  is not feasible;
- outputs labeled `new_variant_exact_result` when they are exact results for
  the variation.

### Phase 6 - First Heuristic Adaptation

Only after phases 1 to 5 should a heuristic adaptation be reported.

Required evidence:

- one baseline-compatible control;
- distinct scenario or variation labels;
- fixed seeds when stochastic;
- raw and summary outputs;
- pairwise outputs when comparing two heuristics;
- heuristic rows labeled as variant evidence, not reproduction evidence.

## Promotion Policy

A variation may become a routine experimental track only after:

- the theory document exists;
- parser/config, evaluator, and feasibility tests pass;
- exact anchors exist for at least the smallest non-Euclidean cases, or a
  documented limitation explains why not;
- the first heuristic adaptation is compared against a relevant control;
- reports keep local base-benchmark compatibility claims separate from variation
  claims.

## Forbidden Claims

Do not claim or imply that:

- a new variation result reproduces the SBPO 2025 paper;
- Euclidean reproduction is complete;
- changing feasibility semantics creates an improvement on the same SBPO paper
  instance;
- heuristic-only evidence establishes exact gaps;
- a variation is ready for broad benchmark claims before parser/evaluator tests
  and small exact anchors exist;
- the local memetic implementation is the unavailable original SBPO 2025
  memetic implementation.

## Next Allowed Design Direction

The next formal variation should be low risk and should reuse existing
infrastructure where possible. Asymmetric travel costs and city-car
availability are already active tracks, so they should be treated as follow-up
or scoped-comparator work rather than as new formalization candidates. Good
new candidates include topology-dependent return costs, mandatory or multiple
base-city variants, limited fleet by car type, or time-window restrictions,
provided the semantic delta is documented in `docs/theory/` before
implementation.
