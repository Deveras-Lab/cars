# Literature-Driven Algorithmic Research Agenda

Date: 2026-06-12

## Review Boundary

Review type: `state_of_art`, targeted for algorithmic planning.

Evidence base:

- `docs/literature/literature-ledger.md`, 38-source CaRS/TCRP and adjacent-methods ledger.
- `docs/literature/literature-method-matrix.csv`, a ledger-level matrix of
  method family, local research cluster, allowed use, forbidden use, and
  extraction status.
- `docs/literature/direct-benchmark-extraction-protocol.md`, a benchmark-review
  extraction guardrail for the 21 direct CaRS/TCRP sources.
- `docs/literature/state-of-art-review.md`, prior synthesis for reproducibility.
- `docs/literature/claims-table.md`, claim/evidence boundary for presentation.
- `docs/literature/search-log.md`, search method and inclusion notes.

No new systematic search was executed in this pass. The agenda below is a
planning synthesis over the existing local ledger, not an exhaustive or updated
systematic review. Direct CaRS/TCRP evidence and adjacent metaheuristic context
are separated because adjacent TSP, VNS, ILS, ACO, and memetic papers do not by
themselves validate behavior on the SBPO 2025 CaRS variant.

For a cycle-by-cycle mapping from these literature clusters to hypotheses,
first artifacts, gates, controls, and minimum local evidence, see
`docs/literature/literature-to-experiment-traceability.md`. For a
machine-readable ledger-level classification of the 38 sources, use
`docs/literature/literature-method-matrix.csv`. For direct-source benchmark
field extraction, use `docs/literature/direct-benchmark-extraction-protocol.md`
and keep benchmark details as `not_extracted` until full-text evidence
locations exist.

## Direct Evidence

The direct CaRS/TCRP ledger supports four stable observations.

First, CaRS/TCRP has repeatedly been studied with tailored evolutionary,
memetic, transgenetic, ILS, ACO, and hybrid algorithms. This supports
implementing additional metaheuristics, but it does not identify one universal
best method for the SBPO 2025 variant.

Second, formulation correctness is a recurring theme. Integer-programming,
linearization, corrected-formulation, and efficient-formulation papers show that
small semantic details matter. This supports keeping exact non-Euclidean
anchors and forbids treating lower local Euclidean values as improvements while
the `EUC_2D`/`VECTOR` conversion remains unresolved.

Third, variant papers on quota, prize-collecting, passengers, and altered model
structures justify extending the platform beyond reproduction. Those variants
also show that every new variation needs its own theory, input contract,
evaluator tests, exact anchors, and evidence labels.

Fourth, the target SBPO 2025 paper belongs to the model-plus-metaheuristic
branch of this literature. The local platform should therefore compare new
heuristics against both exact references, when available, and current heuristic
controls under equal `solution_cost_calls`.

## Agenda

| Priority | Research direction | Literature support | Platform implication | Evidence boundary |
| --- | --- | --- | --- | --- |
| 1 | Exact-anchored ILS and VNS/GVNS variants | Direct ILS CaRS work in ledger #14; adjacent ILS and VNS frameworks in #35 and #37 | Keep `ils_p2_block_default` as a control and test one new neighborhood family at a time with paired non-Euclidean evidence | Adjacent ILS/VNS sources justify method structure, not performance on this variant |
| 2 | GRASP + VND/VNS construction studies | Direct hybrid and efficient hybrid CaRS papers in #8, #9, #10, #16; adjacent hybrid taxonomy in #30 | Use explicit construction parameters, local-search passes, seed policy, and hard-budget outputs | Existing GRASP/VND results are local platform evidence, not proof of global dominance |
| 3 | Segment-aware local search library | Formulation and corrected-formulation papers #11, #15, #17 show rental/return semantics are central | Separate route moves, car/segment moves, return-point moves, and fixed-route DP reoptimization; require toy feasibility tests | Literature supports semantic caution more strongly than any specific local move |
| 4 | Matheuristics and subproblem exact repair | Direct evolutionary-plus-mathematical-programming work #18 and formulation papers #11, #17 | Use exact DP for fixed-route or subroute intensification where evaluation budgets remain comparable | Exact repair may improve feasibility/accounting but must be charged consistently |
| 5 | ACO and constructive probabilistic methods | Direct ACOCaRS source #19; adjacent ACO foundations #33 and #34 | If implemented, define pheromone state over city-car or city-segment transitions and compare against GRASP/ILS controls | ACO evidence is promising as method diversity, not a priority over validated controls |
| 6 | Automatic configuration after operator semantics stabilize | Adjacent irace source #36; stochastic sensitivity visible across local experiments | Defer racing/tuning until operators, budgets, seeds, and output schemas are fixed | Configuration can overfit the small exact-known set; use confirmation splits |
| 7 | New CaRS variations with exact anchors first | Direct quota, prize, passenger, and target-variant papers #6, #7, #12, #13, #21 | Treat arbitrary return sets, availability, asymmetry, and other variations as separate evidence tracks | Variant results must not be labeled SBPO 2025 reproduction |

## Recommended Next Literature Tasks

1. Expand `docs/literature/literature-method-matrix.csv` from ledger-level
   classification into paper-level extraction only where full papers are read
   and cited. Keep representation, neighborhoods, exact model use, benchmark
   instances, seeds, time limits, statistical testing, and code/data
   availability as `not_extracted` until then.
2. Execute the direct benchmark-extraction protocol for the 21 direct CaRS/TCRP
   papers. The review question should be: which algorithmic comparisons are
   reproducible enough to inform fair baselines for this platform?
3. Add a modeling-review layer for formulation papers #11, #15, and #17 before
   changing parser, evaluator, exact DP, or Euclidean conversion semantics.
4. Keep adjacent metaheuristic sources as design vocabulary unless a direct
   CaRS/TCRP implementation paper or local experiment validates the behavior.
5. Record every new literature-derived hypothesis as `hypothesis` until a
   local exact-anchored experiment produces `diagnostic_evidence` or
   `new_heuristic_result`.

## Safe Planning Conclusion

The literature supports turning this workspace into a research platform through
incremental, exact-anchored algorithmic cycles. The strongest next path is not a
broad untested metaheuristic sweep; it is a sequence of small cycles that add or
compare one structural idea at a time, preserve the non-Euclidean exact track,
and maintain separate evidence labels for reproduction, validation, new
heuristic results, and variant-specific results.
