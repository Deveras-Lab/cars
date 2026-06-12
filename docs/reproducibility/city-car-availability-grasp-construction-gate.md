# City-Car Availability GRASP Construction Gate

Date: 2026-06-12

## Scope

This document defines the promotion gate for future GRASP construction profiles
on the city-car availability CaRS variation.

It is not a new benchmark result. It is an experimental governance artifact for
the next research sessions, built from the negative and mixed evidence already
observed for availability-aware GRASP construction changes.

Evidence class: `diagnostic_evidence`.

Euclidean rows remain excluded from this gate because the original
`EUC_2D`/`VECTOR` semantics are unresolved.

Machine-readable protocol:

```text
experiments/protocols/city_car_availability_grasp_construction_gate_v1.json
```

## Evidence Basis

The gate is based on three recent results:

1. `grasp_pickup_lookahead` failed its six-instance exact-anchored b600
   confirmation. It was worse than historical `grasp_vnd` by mean gap in
   `all`, `even_primary_only`, and `last_city_primary_only`.
2. The segment-diagnostic rerun showed that this failure is not explained by
   more restricted segment starts. On the target failure instances, the mean
   delta in restricted segment starts was `0.0` in every tested scenario, while
   segment-start and return signatures changed frequently and lookahead often
   used fewer rental segments.
3. `grasp_segment_boundary` improved the small `all` scenario sample in a
   three-instance smoke, but worsened mean gap in both restricted scenarios.
   It is therefore retained only as diagnostic evidence and is not promoted.

Interpretation: the next construction change should address restricted-scenario
route/segment degradation directly. Another scalar penalty on the existing
one-step outgoing-edge score is not enough evidence-driven work.

## Required Phases

Every new availability-aware GRASP construction label must pass these phases in
order.

### Phase 1 - Unit Semantics

Required evidence:

- a focused toy-instance test for the construction score or decision rule;
- a reproducibility test for fixed seeds when the profile is stochastic;
- explicit preservation of the default edge-only `grasp_vnd` behavior.

The test must show the intended semantic difference from both historical
`edge` construction and any failed diagnostic profile it replaces.

### Phase 2 - Runner Label

Required evidence:

- a separate `scripts/run_city_car_availability_smoke.py` heuristic label;
- CSV rows whose `algorithm` value is distinct from `grasp_vnd`;
- `new_variant_heuristic_result` for cost/gap rows;
- no change to the SBPO-compatible default all-available semantics.

### Phase 3 - Three-Instance Exact-Anchored Smoke

Required protocol:

- instances: `Mauritania10n`, `Colombia11n`, and `Angola12n`;
- scenarios: `all`, `even_primary_only`, and `last_city_primary_only`;
- exact DP enabled;
- control: historical `grasp_vnd`;
- budget: 600 `solution_cost_calls`;
- runs: 3 fixed seeds per instance/scenario/algorithm;
- Euclidean rows excluded.

Required outputs:

- raw run CSV;
- summary CSV;
- pairwise run CSV;
- pairwise by-instance CSV;
- pairwise summary CSV;
- segment diagnostic pairwise CSV;
- segment diagnostic summary CSV;
- report under `docs/reproducibility/`.

### Phase 4 - Smoke Promotion Decision

A candidate may proceed from three-instance smoke to six-instance confirmation
only if all of these are true:

- all rows have status `ok`;
- mean gap is not worse than `grasp_vnd` in all three scenarios;
- neither restricted scenario has mean-gap degradation;
- paired direction does not contradict the mean-gap signal in restricted
  scenarios;
- segment diagnostics show no obvious regression in restricted segment starts,
  route/segment signatures, or segment-count compression;
- the report keeps Euclidean claims excluded.

Any failure keeps the candidate diagnostic-only.

### Phase 5 - Six-Instance Exact-Anchored Confirmation

Required protocol:

- instances: `Mauritania10n`, `Colombia11n`, `Angola12n`, `Peru13n`,
  `Libia14n`, and `BrasilRJ14n`;
- scenarios: `all`, `even_primary_only`, and `last_city_primary_only`;
- exact DP enabled;
- control: historical `grasp_vnd`;
- budget: 600 `solution_cost_calls`;
- runs: 10 fixed seeds per instance/scenario/algorithm;
- pairwise and segment diagnostic outputs regenerated from the confirmation
  raw CSV.

Passing this phase is necessary before any full29 heuristic-only expansion.

### Phase 6 - Full29 Policy

Full29 availability experiments may use `--skip-exact` only after the candidate
has passed the six-instance exact-anchored confirmation.

Full29 outputs must not report exact gaps. They may report cost-only and paired
heuristic comparisons, with exact-gap statements limited to the six-instance
confirmation.

## Current Candidate Status

| Candidate | Status | Evidence | Decision |
| --- | --- | --- | --- |
| `grasp_pickup_lookahead` | failed six-instance confirmation | `docs/reproducibility/city-car-availability-grasp-pickup-lookahead-confirm-b600-report.md` and `docs/reproducibility/city-car-availability-grasp-pickup-lookahead-segment-diagnostics-b600-report.md` | Do not promote; do not expand to full29 as currently defined. |
| `grasp_segment_boundary` | held after three-instance smoke | `docs/reproducibility/city-car-availability-grasp-segment-boundary-smoke-report.md` | Do not promote; redesign before any six-instance confirmation. |

## Forbidden Claims

Do not claim or imply that:

- this gate is an SBPO 2025 reproduction result;
- Euclidean reproduction is complete;
- `grasp_pickup_lookahead` is promoted;
- `grasp_segment_boundary` is promoted;
- a three-instance smoke is enough for full29 expansion;
- a full29 heuristic-only run provides exact-gap evidence;
- the local memetic implementation is the unavailable original SBPO 2025
  memetic implementation.

## Next Allowed Design Direction

The next GRASP construction candidate should be materially different from the
failed profiles. It should target route/segment stability under restricted
pickup availability, for example by discouraging harmful segment compression,
preserving useful segment-boundary opportunities, or incorporating a stronger
fixed-route-DP compatibility proxy.

Register it under a new algorithm label, keep `grasp_vnd` as the control, and
run the three-instance smoke before any confirmation or full29 experiment.
