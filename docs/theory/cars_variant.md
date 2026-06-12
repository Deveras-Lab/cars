# CaRS Variant Notes

## Paper

The paper studies a variant of the Traveling Car Renter Problem (CaRS). CaRS is a
TSP generalization where route edges can be traveled by different rented cars, and
each car has its own travel costs and return fees.

## Local Benchmark Framing

These notes define the local semantics used by the current benchmark workspace.
The active project is an original CaRS benchmark and research platform inspired
by the SBPO 2025 paper. Non-Euclidean explicit-matrix instances provide the
strongest compatibility checks against the earlier reported behavior, while
Euclidean `EUC_2D`/`VECTOR` rows remain local-semantics or diagnostic evidence
until the original conversion/generation rule is available.

The studied variant changes three common assumptions from prior CaRS work:

- No fixed base city is required for the tour.
- The same car type may be rented more than once along the tour.
- Cars may only be returned in a restricted subset of cities. In the paper's
  experiments, those are cities with odd indices.

## Instance Assumptions

The paper describes the tested instances as follows:

- Complete graph.
- Symmetric travel costs.
- All cars are available in every city.
- Return fees are not tied to the graph topology.
- Same car type can be reused.
- Return cities are limited to odd-indexed cities.
- Two classes are used: Euclidean and non-Euclidean.

## Solution Representation Used Here

The support library represents a solution as:

- `tour`: a permutation of 1-based city ids.
- `cars`: one 1-based car id per edge in the cyclic tour.

For edge `k`, car `cars[k]` travels from `tour[k]` to `tour[(k + 1) % n]`.
Maximal consecutive runs of the same car are interpreted as rental segments.
The drop-off city at the end of each segment must be returnable.

This representation deliberately keeps the tour cyclic. There is no base city.

## Objective

The objective combines:

- Travel cost for every traversed edge using the selected car.
- Return fee for each rental segment where pickup and drop-off cities differ.

This corresponds to the paper's objective structure:

```text
min sum(c,i,j) f[c,i,j] * d[c,i,j] + sum(c,i,j) w[c,i,j] * gamma[c,i,j]
```

## Modeling Cautions

The extracted paper text has OCR and typesetting issues in the mathematical
formulation. Treat the prose and experimental assumptions as the more reliable
interpretation until the original LaTeX or model implementation is available.

Specific cautions:

- The binary-domain line appears to include cost parameters as binary variables.
- The return-city restriction is described in prose and repair logic, but the
  visible model excerpt does not clearly show the explicit odd-city restriction.
- Some variable names are inconsistent across prose and formula OCR.

These are not necessarily errors in the paper; they may be extraction artifacts.
