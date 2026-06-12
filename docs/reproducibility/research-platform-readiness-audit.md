# CaRS Research Platform Readiness Audit

Date: 2026-06-12

## Scope

This audit summarizes whether the current workspace is ready to support new
CaRS research cycles across metaheuristics, local search, and problem
variations.

It is not a new benchmark result and it does not close the broad project goal.
It records what is ready, what is only diagnostic, and what remains open.

Active framing: original CaRS benchmark and research platform inspired by SBPO 2025, not a full reproduction of the original computational environment.

Machine-readable companion:

```text
experiments/protocols/research_platform_readiness_v1.json
```

## Overall Assessment

The workspace is ready for incremental, reproducible research on the
non-Euclidean validation track. The Euclidean track is a historical
comparability limit and local-semantics diagnostic track, not a blocker for
active benchmark research. The platform should still not be treated as finished
for every CaRS variation. The local GNU GLPK 5.0 is not verified as the
original solver environment, and the original GLPK model files and Euclidean
`EUC_2D`/`VECTOR` generator are not available in this workspace.

Primary status:

- active experiments are local/original benchmark contributions with SBPO 2025
  as reference and inspiration;
- non-Euclidean explicit-matrix instances are the primary validation base;
- Euclidean `EUC_2D`/`VECTOR` rows remain diagnostic-only;
- new heuristic results must continue to be separated from reproduction claims;
- new variants must remain labeled as variant-platform evidence, not SBPO 2025
  reproduction.

## Readiness by Track

| Track | Readiness | Evidence | Main limit |
| --- | --- | --- | --- |
| Original benchmark framing | Active | `docs/reproducibility/original-benchmark-framing.md` | The SBPO 2025 paper is a reference/inspiration and comparison anchor, not proof of full environment equivalence. |
| Non-Euclidean explicit-matrix compatibility | Ready as primary validation base | `docs/reproducibility/reproducibility-executive-report.md`, `docs/reproduction/rust-glpk-pass-report.md` | Exact checks cover small/exact-known subsets, not all larger instances. |
| Euclidean local-semantics track | Historical comparability limited; diagnostic or original-benchmark-only | `docs/reproducibility/euc2d-vector-semantics-sweep-report.md` | Original `EUC_2D`/`VECTOR` conversion remains unavailable. |
| Heuristic research infrastructure | Ready for controlled incremental cycles | `docs/reproducibility/research-platform-protocol.md`, `docs/reproducibility/ils-block-reinsert-confirmation-report.md` | Baseline changes still need full evidence gates. |
| Local-search library | Ready for new focused moves and ablations | `docs/reproducibility/local-search-ablation-report.md`, `docs/reproducibility/fixed-route-reoptimization-report.md` | Many diagnostics are smoke-scale; broader claims need 17-instance protocols. |
| Return-set variation | Ready for follow-up variant research | `docs/theory/arbitrary_return_cities_variant.md`, `docs/reproducibility/return-set-variation-full17-report.md` | No universal heuristic baseline is selected across all return-set scenarios. |
| City-car availability variation | Active and ready for gated follow-up | `docs/theory/city_car_availability_variant.md`, `docs/reproducibility/city-car-availability-paired-b1200-report.md`, `docs/reproducibility/city-car-availability-grasp-construction-gate.md` | GRASP construction changes must pass the new gate before expansion; full29 heuristic-only evidence has no exact gaps. |
| Asymmetric travel-cost variation | Active with exact-anchored and scoped heuristic evidence | `docs/theory/asymmetric_travel_costs_variant.md`, `docs/reproducibility/asymmetric-travel-confirm-r10-b600-b1200-report.md`, `experiments/protocols/asymmetric_travel_confirm_r10_b600_b1200_v1.json` | The scoped GRASP+VND comparator is variant-specific and must not be promoted to a global CaRS baseline. |
| Other CaRS variations | Not yet implemented | Current theory folder and roadmap | Limited fleet, time windows, stochastic variants, multiobjective variants, and any additional changed-semantics variants still need formalization before implementation. |

## Evidence Discipline

Future sessions should keep these labels strict:

- `validated_compatibility`: non-Euclidean parser/evaluator/exact evidence
  under the checked local semantics; this is the active label for compatibility
  anchors in the original local benchmark.
- `validated_reproduction`: legacy historical-audit label only. Treat it as
  compatibility evidence when reading older reports, not as full original GLPK
  or Euclidean-environment equivalence.
- `diagnostic_evidence`: Euclidean mismatch, failed or mixed algorithmic
  mechanisms, smoke plumbing, and structural diagnostics.
- `new_heuristic_result`: algorithms implemented in this workspace under
  documented protocols.
- `new_variant_exact_result`: exact results for a formally documented CaRS
  variation.
- `new_variant_heuristic_support`: heuristic-support evidence for a variation
  before a full result protocol is complete.
- `new_variant_heuristic_result`: heuristic results for a variation, not a
  paper reproduction claim.
- `new_variant_heuristic_result_without_exact_reference`: heuristic-only
  variation evidence where exact gaps must not be reported.
- `hypothesis`: design rationale or causal explanation not yet supported by a
  completed protocol.

New reports should say "original benchmark inspired by SBPO 2025" when
describing active experiments. Historical reproduction reports remain audit
evidence and should not be rewritten into a full-equivalence claim.

## Minimum Next-Session Gates

Before any new algorithmic contribution is reported as more than a smoke:

1. identify the axis: metaheuristic, local search, or variation;
2. inspect `git status --short` and list which files belong to the cycle;
3. create or update a research-cycle record with
   `scripts/create_research_cycle_record.py`;
4. state the hypothesis and failure mode;
5. choose comparison controls from the baseline manifest;
6. use non-Euclidean explicit-matrix instances first;
7. keep exact references enabled where feasible;
8. record seeds, budget, scenario config, and output paths;
9. apply the minimum experiment metrics contract in
   `docs/reproducibility/experiment-metrics-contract.md`;
10. run the execution-readiness preflight with
    `python scripts/check_research_cycle_readiness.py <record>`;
11. write raw CSV plus summary and pairwise outputs when stochastic;
12. update the roadmap and artifact index;
13. run focused tests and the full Python suite;
14. run Rust tests if Rust code, parser semantics, or exact-baseline claims are
   touched;
15. keep Euclidean claims diagnostic or local-semantics-only unless
    primary-source evidence establishes paper-equivalent conversion semantics.

The machine-readable queue for the immediate starter cycles is:

```text
experiments/protocols/research_cycle_queue_v1.json
```

It orders the next generic metaheuristic, local-search ablation, and formal
variation starters, but it is not an experiment result and does not promote any
baseline.

Inspect the next queued starter with:

```bash
python scripts/inspect_research_cycle_queue.py --next
```

## Recommended Next Sessions

### 1. Generic Metaheuristic Experiment

Implement one structural metaheuristic change for the SBPO-compatible
non-Euclidean track, such as ALNS destroy/repair, VNS/GVNS over route and
segment neighborhoods, or a focused ILS perturbation that preserves or rebuilds
rental-segment structure.

Required gate:

- follow `docs/reproducibility/metaheuristic-experiment-gate.md`;
- keep at least one current control in the same run set;
- use hard `solution_cost_calls` budgets and fixed seeds;
- run the exact-anchored smoke before any broader confirmation or baseline
  promotion claim.

### 2. Availability GRASP Segment-Stability Candidate

Implement one materially new construction mechanism for city-car availability
that targets route/segment stability, not another scalar outgoing-edge penalty.

Required gate:

- follow `docs/reproducibility/city-car-availability-grasp-construction-gate.md`;
- keep `grasp_vnd` as the control;
- run the three-instance smoke with pairwise and segment diagnostics before any
  six-instance confirmation.

### 3. Local-Search Move Ablation

Implement or refine one focused local-search move and measure it in isolation
before combining it with ILS, GRASP+VND, or variant-specific heuristics.

Required gate:

- follow `docs/reproducibility/local-search-move-ablation-gate.md`;
- start from `docs/reproducibility/local-search-ablation-report.md`;
- add or update focused tests in `tests/test_local_search.py`;
- keep exact-known non-Euclidean instances as the first validation set;
- report the move alone before reporting combined metaheuristic effects.

### 4. Protocol and Result Hygiene

The first lightweight protocol/report hygiene validator has been implemented:

```bash
python scripts/validate_reproducibility_hygiene.py
```

It checks JSON protocol parsing, minimum execution/gate protocol metadata,
repeated-run seed policies and structured-output declarations, evidence-label
vocabulary, non-Euclidean validation boundaries, the research-cycle record
template and filled records, the machine-readable research-cycle queue,
skip-exact forbidden claims, critical path references, core handoff references,
roadmap evidence-anchor labels and paths, artifact-index coverage for
reproducibility Markdown reports, protocol JSON files, Python source modules,
Python scripts, and Python test files, calibrated Markdown forbidden-claim
phrases, and, with
`--include-csv`, recognized result CSV
schemas plus lightweight value domains for status, scope, work-unit kind, and
budget flags, together with conservative numeric consistency checks for
parsable counts/costs/times/gaps, pairwise count sums, and segment diagnostic
count bounds, and conservative sibling-source lineage checks for summary,
pairwise, and segment-diagnostic CSVs. It also recomputes conservative
row-count and distinct-instance aggregate checks from clear raw and pairwise
source CSVs, plus selected exact-match, budget-flag, and pairwise relation
counts, together with selected mean, median, worst-gap, timing, evaluation, and
pairwise delta metrics when those fields have clear sibling source columns. It
also checks selected segment-diagnostic run counts, structural-difference
counts, and segment metric summaries against clear pairwise diagnostic sources.
The report is
`docs/reproducibility/reproducibility-hygiene-validator-report.md`.

The next improvement is optional broader recomputation for additional explicit
families or a richer report-level claim ledger; statistical interpretation
remains outside the hygiene validator.

### 5. Return-Set Structural Diagnostics

If continuing the arbitrary return-city-set path, add structural diagnostics
for why `start_only` favors GRASP+VND while flexible scenarios favor ILS in the
full17 protocol.

### 6. Next Formal Variation

Choose one low-risk next variation that is not already active and formalize it
before coding. Natural candidates include limited fleet, time windows,
stochastic costs, multiobjective variants, or availability plus explicit
input-file format, because they can reuse parts of the current parser,
evaluator, exact-DP, and heuristic infrastructure with explicit semantic
change. Asymmetric travel costs are no longer a next-formalization candidate in
this audit; they are already represented by a theory scaffold, exact smoke, and
scoped heuristic evidence.

Required gate:

- follow `docs/reproducibility/problem-variation-formalization-gate.md`;
- create or update the `docs/theory/` formulation before parser, evaluator, or
  heuristic changes;
- preserve SBPO-compatible default semantics as a regression path;
- add small non-Euclidean exact anchors when feasible before heuristic-only
  claims.

## Anti-Claims

Do not claim:

- the broad project objective is complete;
- the active workspace is a full reproduction of the original SBPO 2025
  benchmark;
- Euclidean reproduction is complete;
- local GNU GLPK 5.0 is the original GLPK environment;
- local Euclidean improvements are improvements on the same paper instances;
- any diagnostic GRASP construction profile is promoted;
- full29 heuristic-only evidence contains exact-gap information;
- a new variant result reproduces the SBPO 2025 paper;
- the local memetic implementation is the original unavailable SBPO 2025
  implementation.

## Current Practical Risk

The project has many generated and untracked artifacts. Before treating any
future cycle as finished, inspect `git status --short`, identify which files
belong to the cycle, and either commit/package them intentionally or list them
as outstanding workspace state.
