# City-Car Availability Variant

## Purpose

This variant keeps the SBPO 2025 CaRS route, rental-segment, return-city, and
objective semantics, but relaxes one operational assumption from the paper:
not every car type must be available at every pickup city.

It is a low-risk extension because it changes only pickup feasibility. Travel
costs, return fees, Hamiltonian-cycle structure, return-city restrictions, and
same-car reuse remain unchanged.

## Problem Change

Base SBPO 2025 assumption:

- every car type is available in every city.

Variant assumption:

- each city `i` has an explicit availability set `A_i` of car types that can be
  rented at that city.

All other assumptions remain unchanged:

- complete graph;
- one Hamiltonian cycle;
- one car assigned to each tour edge;
- maximal same-car edge runs define rental segments;
- each rental segment has one pickup city and one drop-off city;
- every drop-off city must be authorized for returns;
- objective combines travel costs and segment return fees;
- the same car type may be rented again in a later segment if it is available at
  that later pickup city.

## Notation

- `V`: set of cities, indexed by 1-based city ids.
- `C`: set of car types, indexed by 1-based car ids.
- `R subseteq V`: cities authorized to receive returns.
- `A_i subseteq C`: car types available for pickup at city `i`.
- `d_c(i,j)`: travel cost from city `i` to city `j` using car `c`.
- `g_c(i,j)`: return fee for returning car `c` after pickup at city `i` and
  drop-off at city `j`.

For every rental segment `s`, let:

- `c_s` be the car used by the segment;
- `p_s` be the pickup city;
- `q_s` be the drop-off city.

The new feasibility condition is:

```text
c_s in A_{p_s} for every rental segment s.
```

The existing return feasibility condition remains:

```text
q_s in R for every rental segment s.
```

The objective is unchanged:

```text
minimize total travel cost + total segment return fee.
```

## Input Representation

The current Python implementation stores availability as an optional
`available_cars_by_city` map on `CarsInstance`.

Default behavior:

- if no map is supplied, every city receives `A_i = C`;
- this preserves the local base benchmark semantics used for SBPO-inspired
  compatibility checks.

Explicit availability behavior:

- the map must contain one entry for every 1-based city id;
- each entry is a set of valid 1-based car ids;
- empty availability sets are allowed at the data level, but any rental segment
  starting at that city must use a car in the set and therefore becomes
  infeasible if the set is empty.

The first helper for experiments is:

```python
with_city_car_availability(instance, available_cars_by_city, name_suffix="restricted")
```

This clones an instance while preserving travel costs, return fees, and return
cities. It can be composed with `with_returnable_cities`.

## Exact Solver Semantics

The Python exact DP now respects availability in two places:

- initial states include only cars available at the chosen start/pickup city;
- switch states include only cars available at the return city where the next
  segment starts.

Continuing with the same car across an edge does not require that car to be
available at the intermediate city, because no new rental starts there.

The fixed-route car/segment reoptimization follows the same rule:

- a segment using car `c` from pickup city `i` is considered only when
  `c in A_i`.

## Validation

Focused unit tests cover:

- default all-city/all-car availability;
- rejection of a solution whose segment pickup uses an unavailable car;
- validation of malformed availability maps;
- exact DP refusing to use a cheap car unavailable at the start city;
- fixed-route car reoptimization refusing the same infeasible cheap-car choice;
- local-search sequential construction, repair, and car-reassignment moves
  respecting pickup availability;
- GRASP and ILS construction or perturbation helpers sampling cars from pickup
  availability sets;
- memetic construction, repair, car-changing moves, and runner integration
  respecting pickup availability;
- composition with arbitrary return-city-set variants.

Run the focused checks with:

```bash
python -m unittest tests.test_cars tests.test_exact tests.test_fixed_route tests.test_variants
```

Run the first exact-DP smoke experiment with:

```bash
python scripts/run_city_car_availability_smoke.py \
  --scenario-config experiments/protocols/city_car_availability_dynamic_v1.json
```

Default outputs:

```text
experiments/runs/city_car_availability_smoke.csv
experiments/runs/city_car_availability_smoke_summary.csv
```

The smoke uses non-Euclidean validation instances up to 12 cities and labels
rows as `new_variant_exact_result`.

Run the first hard-budget heuristic smoke experiment with:

```bash
python scripts/run_city_car_availability_smoke.py \
  --scenario-config experiments/protocols/city_car_availability_dynamic_v1.json \
  --heuristic all \
  --heuristic-runs 3 \
  --heuristic-budget 300 \
  --grasp-iterations 20 \
  --ils-iterations 50 \
  --analysis-scope city_car_availability_hard_budget_smoke \
  --output experiments/runs/city_car_availability_hard_budget_smoke.csv \
  --summary-output experiments/runs/city_car_availability_hard_budget_smoke_summary.csv
```

This smoke keeps Euclidean rows excluded, compares GRASP+VND, ILS, and a
local-search-only scaffold against exact DP references on small non-Euclidean
instances, and labels heuristic rows as `new_variant_heuristic_result`.

## Interpretation Rules

- This is a new variant scaffold, not a reproduction result from the SBPO 2025
  paper.
- The non-Euclidean explicit-matrix path remains the primary validation track
  for future availability experiments.
- Euclidean rows remain diagnostic until the original `EUC_2D`/`VECTOR`
  conversion is resolved.
- Any heuristic result on restricted availability must be labeled as
  `new_variant_heuristic_result`, not `validated_reproduction`.

## Limitations

- No standalone CaRSLIB extension format is defined yet.
- The Rust exact solver still represents the SBPO-compatible all-available
  assumption.
- Local-search sequential construction, repair, fixed-route reoptimization, and
  basic car-reassignment moves are now availability-aware.
- GRASP+VND and ILS construction/perturbation helpers are now
  availability-aware for their primary car-selection paths.
- The Python memetic implementation is availability-aware, but remains a local
  baseline rather than the unavailable original paper implementation.
- A first three-instance hard-budget availability heuristic smoke has been
  executed, but no larger paired protocol is available yet.

## Next Steps

1. Expand the availability-aware GRASP+VND, ILS, and local-search comparison
   by executing `docs/reproducibility/city-car-availability-paired-protocol.md`.
2. Interpret the local memetic baseline separately from the paper's original
   memetic implementation.
