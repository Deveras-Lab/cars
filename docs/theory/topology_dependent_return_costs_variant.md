# Topology-Dependent Return-Cost Variant

## Purpose

This variant keeps the local SBPO-inspired CaRS route, travel-cost,
rental-segment, return-city, and pickup-availability semantics, but replaces
the current return-fee table with an explicit topology-dependent return-cost
component.

It is a low-risk formalization target because it changes the cost of closing a
rental segment, not the Hamiltonian route representation or the rule that every
segment must end at an authorized return city.

## Problem Change

Base local benchmark assumption:

- the return fee for car `c` picked up at city `i` and dropped off at city `j`
  is read from the parsed instance return-cost table `g_c(i,j)`.

Variant assumption:

- the segment return fee is supplied by a topology-dependent function
  `h_c(i,j; T)`, where `T` is explicit return-cost data such as a return
  matrix, shortest-path metric, surcharge table, or distance-derived callback;
- `h_c(i,j; T)` may differ from the parsed return table while travel costs
  `d_c(i,j)` remain unchanged;
- the default scenario must satisfy `h_c(i,j; T_default) = g_c(i,j)` for all
  cars and city pairs, preserving the SBPO-compatible local benchmark path.

All other assumptions remain unchanged:

- complete graph;
- one Hamiltonian cycle;
- one car assigned to each tour edge;
- maximal same-car edge runs define rental segments;
- every segment pickup must use an available car at the pickup city;
- every segment drop-off city must be authorized for returns;
- objective combines travel cost and one return fee per rental segment;
- the same car type may be rented multiple times in different segments.

## Notation

- `V`: set of cities, indexed by 1-based city ids.
- `C`: set of car types, indexed by 1-based car ids.
- `R subseteq V`: cities authorized to receive returns.
- `A_i subseteq C`: car types available for pickup at city `i`.
- `d_c(i,j)`: travel cost from city `i` to city `j` using car `c`.
- `g_c(i,j)`: base local benchmark return fee from the parsed instance.
- `T`: explicit topology-dependent return-cost data.
- `h_c(i,j; T)`: variant return fee for returning car `c` after pickup at
  city `i` and drop-off at city `j`.

For a solution with tour `(v_1, ..., v_n)` and edge-car assignment
`(c_1, ..., c_n)`, the travel portion is unchanged:

```text
sum_{k=1}^{n} d_{c_k}(v_k, v_{k+1})
```

where `v_{n+1} = v_1`.

For each maximal rental segment `s`, let `c_s` be the car, `p_s` the pickup
city, and `q_s` the drop-off city. The variant return-cost portion is:

```text
sum_s h_{c_s}(p_s, q_s; T)
```

The objective is:

```text
minimize total travel cost + topology-dependent return cost
```

## Input Representation

The first implementation should use experiment-level scenario data over a
parsed CaRSLIB instance, not a new standalone CaRSLIB file format.

Recommended scenario config:

```json
{
  "schema_version": 1,
  "scenarios": [
    {
      "name": "base_return_table",
      "description": "Use the parsed instance return-cost table.",
      "return_cost_overrides": []
    },
    {
      "name": "penalize_car1_city2_to_city5_return",
      "description": "Increase one segment return cost while preserving travel costs.",
      "return_cost_overrides": [
        {
          "car": 1,
          "pickup": 2,
          "dropoff": 5,
          "return_cost": 9999
        }
      ]
    }
  ]
}
```

Validation rules:

- each scenario must have a nonempty unique `name`;
- `return_cost_overrides` must be a list and may be empty;
- each override must define valid 1-based `car`, `pickup`, and `dropoff` ids;
- phase-1 executable scenarios require `pickup != dropoff`;
- `return_cost` must exist and be nonnegative;
- duplicate `(car, pickup, dropoff)` overrides are rejected;
- the default scenario with an empty override list must preserve the parsed
  instance return costs exactly.

Future scenarios may replace explicit overrides with topology-derived
callbacks, but only after the matrix-override scaffold is tested.

## Validation Plan

Phase 1 added focused tests before heuristic work:

- default scenario preserves every parsed `return_cost(c,i,j)`;
- one override changes only the selected `(car, pickup, dropoff)` return fee;
- malformed scenario configs are rejected;
- a tiny exact case changes optimum only when the altered segment return cost
  is used by the witness solution;
- unchanged SBPO-compatible parser, evaluator, and existing variant tests still
  pass.

The first exact-anchor smoke uses non-Euclidean explicit-matrix instances:

```text
data/instances/noneuclidean/Mauritania10n.car
data/instances/noneuclidean/Colombia11n.car
data/instances/noneuclidean/Angola12n.car
```

Rows from exact-anchor runs should use `new_variant_exact_result`. Heuristic
adaptation should remain out of scope until exact anchors exist.

## Interpretation Rules

- `base_return_table` is a default-regression scenario for the local
  SBPO-compatible benchmark path.
- Override scenarios are changed-semantics variant evidence, not reproduction
  evidence for SBPO 2025.
- Exact gaps may be reported only against variation-specific exact anchors.
- If a return-cost override has no effect on the optimum, the altered segment
  may not be used by an optimal solution.
- Local Euclidean rows remain diagnostic or local-semantics-only unless
  primary evidence establishes paper-equivalent `EUC_2D`/`VECTOR` semantics.

## Limitations

- The CaRSLIB parser remains unchanged; topology-return scenarios are layered
  over already parsed instances.
- Python variant helpers, exact-smoke output, generic heuristic smoke output,
  and a six-instance b600 confirmation exist. GRASP+VND remains the generic
  comparator for this variation.
- The first topology-return-cost-aware candidate is `ils_return_cost`, which
  exposes the existing ILS `alns_return_cost_regret` perturbation as a separate
  benchmark algorithm. Its six-instance b600/b1200 budget-sensitivity result is
  positive against generic ILS in this scoped variation protocol. Against
  GRASP+VND, mean exact gap favors `ils_return_cost`, but b1200 exact-match
  frequency and paired sign-test evidence are mixed; it is not a global CaRS
  baseline.
- Phase-1 executable scenarios reject same-city return overrides because the
  current evaluator and exact-DP accounting need a separate diagonal-return
  semantics decision.
- Explicit return-cost overrides are the first scaffold; shortest-path or
  distance-derived topology callbacks require a later input-contract extension.
- The variation changes objective semantics, so results must not be compared as
  same-instance improvements over SBPO 2025 tables.
- Broader heuristic comparison beyond generic reuse should introduce a scoped
  return-cost-aware operator before full exact-known expansion.

## Evidence Labels

- `diagnostic_evidence`: planning records, gates, and smoke plumbing.
- `new_variant_model_scaffold`: this theory document and later input-contract
  scaffolds before result rows exist.
- `new_variant_exact_result`: exact rows for topology-dependent return-cost
  scenarios.
- `new_variant_heuristic_result`: heuristic rows after exact anchors and a
  scoped comparison protocol exist.
