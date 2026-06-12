# Arbitrary Return-City Set Variant

## Purpose

This variant keeps the SBPO 2025 CaRS route, car-assignment, and rental-segment
semantics, but replaces the fixed odd-city return rule with an explicit set of
authorized return cities.

It is the first low-risk CaRS variation in this workspace because the existing
`CarsInstance` model already stores `returnable_cities` independently from the
cost matrices.

## Problem Change

Base SBPO 2025 assumption:

- cars may be returned only at odd 1-based city ids.

Variant assumption:

- cars may be returned only at cities in a provided nonempty set `R`.

All other assumptions remain unchanged:

- complete graph;
- one Hamiltonian cycle;
- one car per tour edge;
- maximal same-car edge runs define rental segments;
- every rental segment must end at an authorized return city;
- objective combines travel costs and segment return fees;
- same car type may be rented multiple times.

## Input Representation

For smoke experiments, the instance file remains unchanged and `R` is supplied
as an experiment scenario over a parsed instance. The scenario can come from a
named built-in rule or from an explicit JSON config file.

Named scenarios currently used:

- `paper_odd`: odd 1-based city ids; local base benchmark default inspired by
  the paper setting.
- `all`: every city can receive returns; relaxed variant.
- `start_only`: only city 1 can receive returns; constrained variant.
- `paper_even`: even 1-based city ids; diagnostic variant.

Future experiments can replace these named scenarios with explicit return-city
lists or dynamic return-city rules in configuration files.

Explicit scenario config format:

```json
{
  "schema_version": 1,
  "scenarios": [
    {
      "name": "odd_plus_city_2",
      "description": "SBPO odd return cities plus city 2.",
      "returnable_cities": [1, 2, 3, 5, 7, 9]
    }
  ]
}
```

Dynamic scenario config format:

```json
{
  "schema_version": 1,
  "scenarios": [
    {
      "name": "odd_plus_city_2",
      "description": "SBPO odd return cities plus city 2.",
      "returnable_rule": "paper_odd_plus_city_2"
    }
  ]
}
```

Rules for scenario configs:

- each scenario must have a nonempty unique `name`;
- each scenario must define exactly one of `returnable_cities` or
  `returnable_rule`;
- `returnable_cities` must be a nonempty list of 1-based city ids valid for the
  parsed instance;
- `returnable_rule` currently supports `paper_odd`, `all`, `start_only`,
  `paper_even`, `paper_odd_plus_city_2`, and `paper_odd_without_last`;
- duplicate city ids are rejected;
- `paper_odd` should remain in the smoke protocol as the compatibility baseline;
- use dynamic rules instead of fixed lists when a protocol spans instances with
  different numbers of cities.

## Validation

For small non-Euclidean instances, use the Python exact DP solver:

```bash
python scripts/run_return_set_variation_smoke.py
```

To combine exact checks with configured scenarios and one GRASP+VND heuristic
adaptation, use:

```bash
python scripts/run_return_set_variation_smoke.py \
  --scenario-config experiments/protocols/return_set_variation_explicit_v1.json \
  --heuristic grasp_vnd \
  --heuristic-runs 1 \
  --heuristic-budget 600 \
  --heuristic-iterations 10 \
  --output experiments/runs/return_set_variation_config_heuristic_smoke.csv
```

For protocols spanning several instance sizes, use:

```bash
python scripts/run_return_set_variation_smoke.py \
  --scenario-config experiments/protocols/return_set_variation_dynamic_v1.json \
  --heuristic all \
  --heuristic-runs 10
```

Default output:

```text
experiments/runs/return_set_variation_smoke.csv
```

The default smoke uses only non-Euclidean instances up to 12 cities from the
baseline manifest. This preserves the primary validation track while avoiding
the unresolved Euclidean `EUC_2D`/`VECTOR` semantics.

## Interpretation Rules

- `paper_odd` rows are compatibility checks against the current SBPO 2025
  semantics.
- `all` rows should be less than or equal to `paper_odd` exact costs because the
  feasible set is relaxed.
- `start_only` rows may be greater than or equal to `paper_odd` exact costs
  because the feasible set is constrained.
- Any violation of those monotonic expectations should be treated as a bug or a
  modeling issue to audit.

## Limitations

- The current external format supplies experiment-level return sets, not a new
  standalone CaRSLIB instance format.
- Only small exact checks and smoke-scale heuristic checks are intended
  initially.
- Euclidean rows remain diagnostic until the original vector conversion is
  resolved.
