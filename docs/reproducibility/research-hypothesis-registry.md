# Research Hypothesis Registry

Date: 2026-06-12

## Purpose

This registry turns the current literature-to-experiment traceability map into
named, selectable CaRS research hypotheses. It is a planning artifact. It does
not execute experiments, does not validate a new algorithm, and does not
promote any baseline.

Machine-readable protocol:
`experiments/protocols/research_hypothesis_registry_v1.json`.

Every candidate row starts as `hypothesis`. A candidate can move beyond that
label only after the matching research-cycle record, local commands, raw
outputs, analysis, focused tests, and report exist.

## Evidence Boundary

Primary validation remains the non-Euclidean explicit-matrix track with exact
references where feasible. Euclidean `EUC_2D`/`VECTOR` instances remain
diagnostic until the original conversion or generator semantics are obtained
from primary evidence.

The registry depends on:

- `docs/literature/literature-to-experiment-traceability.md`;
- `docs/literature/literature-method-matrix.csv`;
- `docs/literature/direct-benchmark-extraction-protocol.md`;
- `experiments/protocols/literature_to_experiment_traceability_v1.json`;
- `experiments/protocols/direct_benchmark_extraction_v1.json`;
- `experiments/protocols/research_cycle_queue_v1.json`;
- `experiments/baselines/baseline_manifest.json`.
- `experiments/protocols/topology_return_cost_ils_return_cost_budget_sensitivity_v1.json`;
- `docs/reproducibility/topology-dependent-return-costs-ils-return-cost-budget-sensitivity-report.md`.
- `experiments/protocols/topology_return_cost_route_return_mix_v1.json`;
- `docs/reproducibility/topology-return-cost-route-return-mix-report.md`.

Direct CaRS/TCRP sources motivate local hypotheses, but benchmark details are
not usable as performance evidence until paper-level extraction records the
instances, budgets, metrics, controls, and result fields. Adjacent method
sources provide design vocabulary only.

## Candidate Registry

| Candidate | Axis | Queue | Gate | Status | First evidence before interpretation |
| --- | --- | --- | --- | --- | --- |
| `mh_gvns_route_segment_order` | metaheuristics | `next_metaheuristic_experiment` | `docs/reproducibility/metaheuristic-experiment-gate.md` | `hypothesis` | Three-instance exact-anchored smoke and paired controls |
| `mh_grasp_car_aware_construction` | metaheuristics | `next_metaheuristic_experiment` | `docs/reproducibility/metaheuristic-experiment-gate.md` | `hypothesis` | Equal-budget raw, summary, and pairwise CSVs |
| `mh_topology_route_return_mix` | metaheuristics | `topology_return_cost_route_return_mix` | `docs/reproducibility/metaheuristic-experiment-gate.md` | tested mixed result | Six-instance topology-return-cost b600/b1200 exact-anchored smoke with paired controls |
| `mh_matheuristic_segment_repair` | metaheuristics | not in immediate queue | `docs/reproducibility/metaheuristic-experiment-gate.md` | `hypothesis` | Repair-cost accounting and no-repair ablation |
| `mh_aco_city_car_pheromone` | metaheuristics | not in immediate queue | `docs/reproducibility/metaheuristic-experiment-gate.md` | `hypothesis` | Representation note before code and exact-anchored smoke |
| `mh_parameter_racing_confirmation` | metaheuristics | not in immediate queue | `docs/reproducibility/metaheuristic-experiment-gate.md` | `hypothesis` | Tuning protocol with train/confirmation split |
| `ls_segment_boundary_shift` | local_search | `local_search_move_ablation_next` | `docs/reproducibility/local-search-move-ablation-gate.md` | `hypothesis` | Toy-instance move tests and isolated non-Euclidean smoke |
| `ls_two_opt_segment_reopt` | local_search | `local_search_move_ablation_next` | `docs/reproducibility/local-search-move-ablation-gate.md` | `hypothesis` | Route-reversal tests and isolated exact-anchored ablation |
| `var_topology_dependent_return_costs` | problem_variations | `next_formal_variation` | `docs/reproducibility/problem-variation-formalization-gate.md` | `hypothesis` | Theory document, input contract, evaluator tests, exact anchors |
| `var_limited_fleet_by_car_type` | problem_variations | `next_formal_variation` | `docs/reproducibility/problem-variation-formalization-gate.md` | `hypothesis` | Capacity semantics, toy tests, exact anchors |
| `var_passenger_cost_sharing` | problem_variations | not in immediate queue | `docs/reproducibility/problem-variation-formalization-gate.md` | `hypothesis` | Scope note, formal objective, toy instances, exact anchors |

## Selection Policy

Use one candidate at a time. For the next executable cycle, prefer candidates
already bound to `next_metaheuristic_experiment`,
`local_search_move_ablation_next`, or `next_formal_variation`.

Before implementation:

1. Inspect the registry row.
2. Inspect the queued cycle and required gate.
3. Refresh the research-cycle record with the chosen `candidate_id`.
4. State one hypothesis, one failure mode, and one falsification signal.
5. Record controls, validation instances, seeds or deterministic policy,
   budget accounting, output paths, and evidence labels.

## Inspector Commands

List all candidates:

```bash
python scripts/inspect_research_hypotheses.py --list
```

Filter by axis:

```bash
python scripts/inspect_research_hypotheses.py --axis metaheuristics
```

Filter by queued cycle:

```bash
python scripts/inspect_research_hypotheses.py --queued-cycle next_metaheuristic_experiment
```

Inspect one candidate before refreshing a research-cycle record:

```bash
python scripts/inspect_research_hypotheses.py --candidate-id mh_gvns_route_segment_order
```

The next-session preflight also summarizes the registry:

```bash
python scripts/inspect_next_session_preflight.py
```

## Anti-Claims

- Do not claim this registry is an experiment result.
- Do not claim a hypothesis is validated until local outputs, tests, analysis,
  and report exist.
- Do not claim Euclidean reproduction is complete.
- Do not promote a heuristic baseline from literature support alone.
- Do not label changed-variation results as SBPO 2025 reproduction.
- Do not report exact gaps from heuristic-only evidence.
