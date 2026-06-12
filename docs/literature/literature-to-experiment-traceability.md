# Literature-to-Experiment Traceability Map

Date: 2026-06-12

## Review Boundary

Review type: `state_of_art` synthesis for experiment planning.

Evidence base:

- `docs/literature/literature-ledger.md`, with 21 direct CaRS/TCRP or variant
  papers and 17 adjacent/foundational papers.
- `docs/literature/literature-method-matrix.csv`, a ledger-level method matrix
  that maps each source to method family, allowed use, forbidden use, and
  extraction status.
- `docs/literature/direct-benchmark-extraction-protocol.md`, which defines the
  direct-source benchmark extraction queue without promoting extracted results.
- `docs/literature/state-of-art-review.md`, which separates direct CaRS/TCRP
  evidence from adjacent metaheuristic and formulation context.
- `docs/literature/algorithmic-research-agenda.md`, which prioritizes
  metaheuristic, local-search, matheuristic, tuning, and variation directions.
- `docs/literature/claims-table.md`, which preserves the claim boundary for
  partial non-Euclidean validation, unresolved Euclidean semantics, and
  unavailable original artifacts.
- `docs/literature/search-log.md`, which records the local targeted
  state-of-art search method and its limits.
- `docs/reproducibility/research-hypothesis-registry.md`, which names concrete
  candidate hypotheses by axis, gate, controls, and failure mode without
  promoting them to validated results.
- `experiments/protocols/research_hypothesis_registry_v1.json`, the
  machine-readable version of that registry.
- `docs/reproducibility/next-session-roadmap.md` and
  `experiments/protocols/research_cycle_queue_v1.json`, which define the
  current non-Euclidean, exact-anchored execution handoff.

No new external search was executed for this traceability map. It is a
planning artifact over the local literature ledger, not a complete systematic
review and not an updated claim about the whole 2026 literature.

## Evidence Rules

Direct CaRS/TCRP papers may motivate CaRS-specific hypotheses, but they do not
prove behavior on the SBPO 2025 variant unless their semantics, instances,
budgets, and controls match the local platform.

Adjacent routing and metaheuristic papers provide design vocabulary only. They
can justify implementing a method family such as ILS, VNS, ACO, hybrid search,
or automatic configuration, but they cannot justify a performance claim for
this CaRS variant without local evidence.

Formulation and linearization papers strengthen the need for semantic
separation. Any parser, evaluator, exact-DP, or Euclidean-conversion change must
remain behind theory and reproduction gates until validated on explicit
non-Euclidean instances.

All literature-derived algorithmic ideas start as `hypothesis`. They become
`diagnostic_evidence`, `new_heuristic_result`, `new_variant_exact_result`, or
`new_variant_heuristic_result` only after the corresponding local command,
output files, tests, and report exist.

Exact-gap claims require exact references or enabled exact solvers. Literature
support alone must not be used to report exact gaps from heuristic-only
evidence.

## Traceability Matrix

| Literature cluster | Local ledger support | Experiment hypothesis | First local artifact | Gate or queued cycle | Required controls | Minimum evidence before interpretation |
| --- | --- | --- | --- | --- | --- | --- |
| ILS and multi-neighborhood search | Direct ILS CaRS source #14; adjacent ILS/VNS sources #35 and #37 | A new perturbation, acceptance rule, or neighborhood order can improve exact gaps under the same hard evaluation cap | Research-cycle record for one named ILS/VNS candidate | `docs/reproducibility/metaheuristic-experiment-gate.md`; queued `next_metaheuristic_experiment` | `ils_p2_block_default`, `grasp_rcl2_lsp1`, `memetic_p50_lp1` unless a justified narrower comparison is recorded | Three-instance exact-anchored smoke, pairwise outputs, and no promotion without broader non-Euclidean confirmation |
| GRASP plus VND/VNS construction | Direct hybrid CaRS sources #8, #9, #10, #16; adjacent hybrid taxonomy #30 | A car-aware construction or VND ordering can improve initial solution quality or reduce repair overhead | Candidate config recorded through the queue inspector and a hard-budget smoke protocol | `docs/reproducibility/metaheuristic-experiment-gate.md` | Same global controls as the current metaheuristic gate | Raw, by-instance, summary, and pairwise CSVs under equal `solution_cost_calls` budgets |
| Segment-aware local search | Formulation/correction sources #11, #15, #17; local segment-split evidence in the roadmap | A route-car-segment move can improve a fixed or heuristic solution without changing SBPO-compatible semantics | One named move definition plus toy-instance tests | `docs/reproducibility/local-search-move-ablation-gate.md`; queued `local_search_move_ablation_next` | `local_search_no_new_move_control`; `ils_p2_block_default` only after integration | Unit tests for improvement/no-op/infeasible cases and isolated non-Euclidean smoke before metaheuristic integration |
| Matheuristic or exact subproblem repair | Direct evolutionary plus mathematical-programming source #18; formulation sources #11 and #17 | Exact fixed-route, subroute, or segment reoptimization can improve solution quality if its cost is charged consistently | A narrowly scoped intensification component with an accounting rule | Metaheuristic gate for integrated heuristics, local-search gate for isolated moves | Current heuristic control plus a no-repair or no-DP control | Exact-reference policy, budget accounting, and paired evidence showing the repair component rather than only the wrapper effect |
| ACO and constructive probabilistic search | Direct ACOCaRS source #19; adjacent ACO foundations #33 and #34 | Pheromone over city-car or city-segment transitions may diversify construction beyond GRASP | ACO representation and pheromone-state design note before code | `docs/reproducibility/metaheuristic-experiment-gate.md` | At least `grasp_rcl2_lsp1` and `ils_p2_block_default`; local memetic comparator where budget allows | Fixed seed policy, construction traceability, exact-anchored smoke, and pairwise comparison against current controls |
| Automatic configuration | Adjacent irace source #36; local sensitivity and hard-budget reports | Racing/tuning can identify better parameters after operators and budgets stabilize | Tuning protocol with train/confirmation split | Metaheuristic gate plus a separate tuning protocol | Frozen current controls and frozen candidate family | No baseline promotion from tuning-only evidence; confirmation split required on non-Euclidean exact-known instances |
| Problem variations | Direct quota, prize, passenger, and target-variant sources #6, #7, #12, #13, #21 | New operational restrictions can be studied if formal semantics and exact anchors precede heuristics | Theory document under `docs/theory/` | `docs/reproducibility/problem-variation-formalization-gate.md`; queued `next_formal_variation` | Exact/reference rows before heuristic controls; then controls whose semantics match the variation | `new_variant_model_scaffold` before parser/evaluator changes, `new_variant_exact_result` for anchors, and no SBPO reproduction label for changed semantics |

## Research Questions Ready for Cycles

1. Which single ILS/VNS neighborhood change improves paired non-Euclidean exact
   gaps against `ils_p2_block_default` without increasing over-budget runs?
2. Does a segment-aware local move contribute value in isolation, or only after
   integration inside ILS/GRASP wrappers?
3. Can exact fixed-route or subroute reoptimization improve solutions under a
   fair `solution_cost_calls` accounting rule?
4. Does a city-car or city-segment ACO representation add diversity beyond the
   current GRASP construction without losing exact-gap quality on small
   instances?
5. Which problem variation should be formalized next with exact anchors before
   any heuristic adaptation?
6. After a candidate family is stable, does configuration improve confirmation
   performance on held-out non-Euclidean exact-known instances, or only tune to
   the small smoke set?

## Immediate Use in the Queue

The current queue already reflects the safest ordering implied by the
literature:

1. `next_metaheuristic_experiment`: use the metaheuristic gate for one named
   algorithmic candidate under global controls and exact-anchored smoke.
2. `local_search_move_ablation_next`: define one local move, test semantics on
   toy instances, and compare against `local_search_no_new_move_control` before
   integration.
3. `next_formal_variation`: create a theory document and variation-specific
   exact anchors before heuristic adaptation.

This map should be used to justify why a cycle is worth running, not to claim
that the cycle will improve results. The claim remains a hypothesis until the
local protocol, raw outputs, analysis, and report exist.

## Inspector Command

Use the machine-readable protocol to inspect a cluster before starting a cycle:

```bash
python scripts/inspect_literature_traceability.py --cluster "ILS and VNS"
```

The inspector emits the recommended axis, gate, queued cycle when available,
first local artifact, required controls, method-matrix entries, minimum evidence
before interpretation, and starter commands. Its output is a planning handoff
only: literature support remains `hypothesis` until the corresponding
research-cycle record, local commands, raw outputs, analysis, tests, and report
exist.

Use the cluster inventory to inspect the whole literature portfolio before
choosing a cycle:

```bash
python scripts/inspect_literature_traceability.py --list
```

The list output includes a planning-only portfolio summary by research axis,
queue-binding status, clusters outside the immediate queue, and queued cycles
with more than one literature-derived hypothesis. It also reports the
ledger-level method-matrix row count and boundary. A contested queued cycle
means that one hypothesis must be chosen and recorded before execution; it is
not a performance ranking and does not promote any cluster.

The next-session preflight also includes this portfolio summary:

```bash
python scripts/inspect_next_session_preflight.py
```

As with the cluster inspector, the preflight does not run experiments and does
not convert literature support into `diagnostic_evidence` or
`new_heuristic_result`.

Use the direct benchmark extraction inspector before using direct literature
comparisons as baseline-design evidence:

```bash
python scripts/inspect_direct_benchmark_extraction.py --priority P1
```

This inspector lists paper-level extraction tasks only. It does not extract
papers and does not convert ledger-level source rows into performance evidence.

After choosing a literature cluster, inspect the research hypothesis registry
to select one explicit `candidate_id` before refreshing a cycle record:

```bash
python scripts/inspect_research_hypotheses.py --cluster "ILS and VNS"
```

Registry rows remain `hypothesis`; the inspector only narrows the planning
handoff to a candidate, gate, controls, minimum evidence, and anti-claims.

## Limits

- The source ledger is targeted, not exhaustive.
- The method matrix is a ledger-level extraction, not a full-paper extraction.
- The map does not include a fresh 2026 literature search.
- DOI metadata and paper titles in the ledger are accepted as local evidence,
  but benchmark details still need paper-level extraction before detailed
  method comparison.
- Adjacent TSP, VNS, ACO, ILS, memetic, and tuning sources cannot be used as
  direct performance evidence for the SBPO 2025 CaRS variant.
- The unresolved `EUC_2D`/`VECTOR` conversion remains outside this map; it
  requires original generator/source evidence, GLPK files, or author
  confirmation.
