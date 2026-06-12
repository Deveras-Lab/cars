# Asymmetric Travel-Cost Variant

## Purpose

This variant keeps the SBPO 2025 CaRS route, rental-segment, return-city,
pickup-availability, and objective semantics, but allows travel costs to be
directed:

```text
d_c(i,j) may differ from d_c(j,i).
```

It is a low-risk extension because the current `CarsInstance` model and
evaluator already read travel costs by ordered source-target city pair. The
variant therefore changes an input assumption, not the solution representation
or rental-segment accounting.

## Problem Change

Base local benchmark assumption in current SBPO-inspired experiments:

- travel-cost matrices are used as supplied by the instance parser and no
  additional directed arc overrides are applied.

Variant assumption:

- each car `c` may have an explicitly directed matrix `D_c`;
- selected ordered arcs `(c, i, j)` can be overridden by an experiment
  configuration;
- the reverse arc `(c, j, i)` is unchanged unless it is also explicitly
  overridden.

All other assumptions remain unchanged:

- complete graph;
- one Hamiltonian cycle;
- one car assigned to each tour edge;
- maximal same-car edge runs define rental segments;
- every segment pickup must use an available car at the pickup city;
- every segment drop-off city must be authorized for returns;
- objective combines directed travel cost and segment return fee;
- the same car type may be rented multiple times.

## Notation

- `V`: set of cities, indexed by 1-based city ids.
- `C`: set of car types, indexed by 1-based car ids.
- `R subseteq V`: cities authorized to receive returns.
- `A_i subseteq C`: car types available for pickup at city `i`.
- `d_c(i,j)`: directed travel cost from city `i` to city `j` using car `c`.
- `g_c(i,j)`: return fee for returning car `c` after pickup at city `i` and
  drop-off at city `j`.

For a solution with tour `(v_1, ..., v_n)` and edge-car assignment
`(c_1, ..., c_n)`, the travel portion is:

```text
sum_{k=1}^{n} d_{c_k}(v_k, v_{k+1})
```

where `v_{n+1} = v_1`. Return fees are unchanged and are still charged once per
maximal rental segment when pickup and drop-off differ.

## Input Representation

The instance file remains unchanged for the first smoke experiments. Directed
travel changes are supplied as experiment scenarios over a parsed instance.

Scenario config format:

```json
{
  "schema_version": 1,
  "scenarios": [
    {
      "name": "paper_matrix",
      "description": "No directed travel-cost overrides.",
      "arc_overrides": []
    },
    {
      "name": "penalize_car1_city2_to_city1",
      "description": "Increase one directed arc while leaving the reverse arc unchanged.",
      "arc_overrides": [
        {
          "car": 1,
          "source": 2,
          "target": 1,
          "travel_cost": 9999
        }
      ]
    },
    {
      "name": "penalize_first_witness_arcs",
      "description": "Penalize directed arcs observed in exact witnesses.",
      "arc_overrides": [
        {"car": 1, "source": 1, "target": 4, "travel_cost": 9999},
        {"car": 1, "source": 1, "target": 3, "travel_cost": 9999},
        {"car": 2, "source": 1, "target": 6, "travel_cost": 9999}
      ]
    }
  ]
}
```

Rules for scenario configs:

- each scenario must have a nonempty unique `name`;
- `arc_overrides` must be a list and may be empty;
- each override must define valid 1-based `car`, `source`, and `target` ids;
- `source` and `target` must differ;
- duplicate `(car, source, target)` overrides are rejected;
- `travel_cost` must exist and be nonnegative.

The main helpers are:

```python
with_travel_costs(instance, travel_cost, name_suffix="asymmetric")
load_asymmetric_travel_scenarios(instance, path)
apply_asymmetric_travel_definition(instance, scenario)
```

Default behavior remains SBPO-compatible: if no asymmetric scenario is applied,
the parsed travel-cost matrices are used exactly as before.

## Validation

Focused unit tests cover:

- directed cost evaluation on a tiny 3-city instance;
- exact DP selecting the cheap directed Hamiltonian cycle;
- exact DP returning a feasible solution witness for audit;
- JSON scenario loading and one-arc override application;
- preservation of the reverse arc when only one direction is overridden;
- rejection of malformed scenario configs;
- preservation of the unchanged `paper_matrix` control scenario.

Run focused checks with:

```bash
PYTHONPATH=src python -m unittest tests.test_variants
```

Run the first exact-DP non-Euclidean smoke with:

```bash
PYTHONPATH=src python scripts/run_asymmetric_travel_smoke.py \
  --scenario-config experiments/configs/asymmetric_travel_smoke_scenarios_v1.json \
  --instances data/instances/noneuclidean/Mauritania10n.car \
    data/instances/noneuclidean/Colombia11n.car \
    data/instances/noneuclidean/Angola12n.car \
  --output experiments/runs/asymmetric_travel_smoke.csv \
  --summary-output experiments/runs/asymmetric_travel_smoke_summary.csv
```

Exact rows must be labeled `new_variant_exact_result`.

The smoke runner records `solution_tour`, `solution_cars`,
`solution_arc_signature`, `override_arc_hit_count`, and
`override_arc_hit_signature` so directed scenarios can be audited against exact
or heuristic solution witnesses. A scenario built from a previous exact witness
should be interpreted as a targeted diagnostic, not as an unbiased benchmark
sample.

The same runner can execute a first exact-anchored heuristic smoke:

```bash
PYTHONPATH=src python scripts/run_asymmetric_travel_smoke.py \
  --scenario-config experiments/configs/asymmetric_travel_smoke_scenarios_v1.json \
  --instances data/instances/noneuclidean/Mauritania10n.car \
    data/instances/noneuclidean/Colombia11n.car \
    data/instances/noneuclidean/Angola12n.car \
  --heuristic all \
  --heuristic-runs 3 \
  --heuristic-budget 300 \
  --analysis-scope asymmetric_travel_heuristic_smoke \
  --protocol-label asymmetric_travel_heuristic_smoke_v1 \
  --output experiments/runs/asymmetric_travel_heuristic_smoke.csv \
  --summary-output experiments/runs/asymmetric_travel_heuristic_smoke_summary.csv
```

Heuristic rows must be labeled `new_variant_heuristic_result`.

The first six-instance confirmation uses the same scenario set and compares
GRASP+VND against ILS at budget 600. It is documented in:

```text
docs/reproducibility/asymmetric-travel-confirm-b600-report.md
```

A follow-up six-instance confirmation uses 10 seeds and two hard budgets,
600 and 1200 `solution_cost_calls`. It keeps exact DP rows as
`new_variant_exact_result` anchors and heuristic comparison rows as
`new_variant_heuristic_result`. It is documented in:

```text
docs/reproducibility/asymmetric-travel-confirm-r10-b600-b1200-report.md
```

## Interpretation Rules

- `paper_matrix` is a compatibility control for the current parsed matrix path.
- Directed-override scenarios are new variant evidence, not reproduction
  evidence for the SBPO 2025 paper.
- If an override raises the exact optimum, that is expected when it penalizes an
  arc used by the best route; if it has no effect, the penalized arc may not be
  on an optimal route.
- If an override lowers a cost below the paper value, treat it as a new variant
  result or a semantic diagnostic, not as proof that the paper value is wrong.
- Euclidean rows remain excluded until the original `EUC_2D`/`VECTOR`
  conversion is resolved.

## Limitations

- This is an experiment-level config, not a new standalone CaRSLIB file format.
- The first implementation supports explicit arc overrides rather than a
  generator for full directed matrices.
- A first three-instance heuristic smoke exists for GRASP+VND, ILS, and
  local-search-only. Six-instance GRASP+VND-vs-ILS confirmations now exist for
  b600 and for a 10-seed b600/b1200 protocol. These support a scoped
  asymmetric-travel comparator statement, not a global CaRS baseline selection.
- Rust exact support remains on the SBPO-compatible parsed-matrix path unless a
  later cycle adds equivalent scenario loading.

## Next Steps

1. Use the exact smoke output to confirm the config path and non-Euclidean
   anchors.
2. Add a fixed-route reoptimization or ILS/GRASP smoke only after exact anchors
   exist.
3. Consider a later standalone instance format if directed costs become a
   primary research variation.
