# Metaheuristic Experiment Gate

Date: 2026-06-12

## Scope

This document defines the generic gate for introducing, comparing, or promoting
a CaRS metaheuristic in the research platform.

It is not a benchmark result and it does not promote a new algorithm. It is a
governance artifact for keeping algorithm design, component tests, exact-
anchored smoke runs, confirmation runs, and baseline-promotion claims separate.

Evidence class: `diagnostic_evidence`.

Euclidean rows remain diagnostic-only because the original `EUC_2D`/`VECTOR`
semantics are unresolved.

Machine-readable protocol:

```text
experiments/protocols/metaheuristic_experiment_gate_v1.json
```

## Evidence Basis

Use these current artifacts as the starting point:

- `docs/reproducibility/equal-budget-pairwise-analysis-report.md`
- `docs/reproducibility/hard-budget-sweep-report.md`
- `docs/reproducibility/ils-block-reinsert-confirmation-report.md`
- `docs/reproducibility/ils-adaptive-alns-penalty-report.md`
- `docs/reproducibility/research-platform-protocol.md`

The current evidence says new metaheuristics must be controlled by hard
`solution_cost_calls` budgets and paired against existing controls. Small GRASP
parameter changes and several ILS acceptance variants are diagnostic or
negative evidence; structural route/segment perturbations and destroy/repair
mechanisms are better-supported next directions, but still require exact-
anchored validation before promotion.

## Required Phases

### Phase 1 - Algorithm Hypothesis

Required evidence:

- algorithm family and label;
- representation of route, cars, rental segments, and return points;
- construction, perturbation, recombination, or destroy/repair operators;
- local-search or intensification component, if any;
- one explicit hypothesis and one failure mode;
- current control algorithm labels to compare against.

### Phase 2 - Budget and Output Contract

Required evidence:

- hard budget in `solution_cost_calls`;
- fixed seed base and seed derivation rule for stochastic runs;
- validation set and instance paths;
- exact-reference policy;
- raw output path;
- summary output path;
- pairwise output path when a control is used;
- interpretation report path.

### Phase 3 - Component Semantics

Required evidence:

- focused tests for any new construction, perturbation, acceptance, or
  recombination rule;
- fixed-seed reproducibility test when the algorithm is stochastic;
- regression that existing control labels still run unchanged;
- no change to SBPO-compatible parser, evaluator, or exact semantics unless a
  separate theory or variation gate covers that change.

### Phase 4 - Exact-Anchored Smoke

Required protocol:

- primary validation class: non-Euclidean explicit-matrix instances;
- exact reference enabled where feasible;
- first smoke on exact-known instances up to 12 cities;
- at least one current control retained in the same run set;
- new algorithm reported under a distinct label;
- budget reported in `solution_cost_calls`;
- fixed seeds.

Required outputs:

- raw run CSV;
- by-instance CSV when stochastic;
- summary CSV;
- pairwise run or pairwise summary CSV when compared against a control;
- interpretation report under `docs/reproducibility/`.

### Phase 5 - Confirmation and Ablation

A candidate may proceed from smoke to a broader confirmation only if:

- all smoke rows have status `ok`;
- exact-gap fields are present only when exact references were enabled;
- mean and median exact gaps do not both degrade against every relevant
  control;
- paired results do not contradict the claimed direction of improvement;
- runtime or evaluation overhead is reported;
- component contribution is separated from the metaheuristic wrapper when a new
  local-search move or destroy/repair operator is introduced.

Confirmation should expand the exact-known non-Euclidean set before any
heuristic-only larger-instance expansion.

### Phase 6 - Baseline Promotion Policy

Do not promote a metaheuristic to a baseline or default until:

- exact-anchored confirmation is documented;
- a paired comparison against the relevant current controls is available;
- raw, summary, and pairwise outputs are indexed;
- the roadmap records the decision and rejected alternatives;
- Euclidean claims remain diagnostic-only.

Failure keeps the candidate diagnostic-only.

## Relationship to Specific Gates

This generic gate applies to new ILS, GRASP+VND, VNS, Tabu Search, Simulated
Annealing, ALNS, evolutionary, ant-colony, or matheuristic cycles.

If the candidate is a city-car availability GRASP construction profile, also
follow `docs/reproducibility/city-car-availability-grasp-construction-gate.md`.

If the candidate depends on a new local-search move, first follow
`docs/reproducibility/local-search-move-ablation-gate.md`.

If the candidate depends on a new CaRS problem variation, first follow
`docs/reproducibility/problem-variation-formalization-gate.md`.

## Forbidden Claims

Do not claim or imply that:

- this gate is an SBPO 2025 reproduction result;
- Euclidean reproduction is complete;
- a smoke run promotes a new metaheuristic baseline;
- a heuristic-only larger-instance run provides exact-gap evidence;
- an integrated algorithm result proves the isolated value of a new
  local-search move;
- local Euclidean costs below paper values are improvements on the same paper
  instances;
- the local memetic implementation is the unavailable original SBPO 2025
  memetic implementation.

## Next Allowed Design Direction

The next generic metaheuristic contribution should be a structural change with
a clear mechanism, such as ALNS-style destroy/repair, VNS/GVNS over route and
segment neighborhoods, or an ILS perturbation that explicitly preserves or
rebuilds useful rental-segment structure. Avoid another small scalar parameter
tweak unless the hypothesis explains why the existing negative evidence no
longer applies.
