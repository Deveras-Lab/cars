# CaRS Next-Session Roadmap

Date: 2026-06-12

## Purpose

This document is the handoff packet for the next CaRS research sessions. It is
not a new benchmark result. It consolidates the current evidence into a small,
testable sequence of next actions while preserving the distinction between
historical reproduction audits, local benchmark compatibility, new heuristic
results, and unresolved hypotheses.

Active framing: future experiments belong to an original CaRS benchmark and
research platform inspired by SBPO 2025. The paper, extracted tables, and
recovered instances are reference inputs and comparison anchors; they do not
prove equivalence to the original GLPK environment or to the original Euclidean
`EUC_2D`/`VECTOR` generation semantics.

## Current Scientific Boundary

Benchmark framing:

- original local benchmark inspired by the SBPO 2025 CaRS paper;
- historical reproduction reports remain audit evidence;
- local GLPK 5.0 and local DP outputs are internal baselines and consistency
  checks, not the unavailable original computational environment.

Primary validation track:

- non-Euclidean explicit-matrix instances;
- exact-known subset up to 14 cities from the Rust DP artifact;
- hard-budget heuristic comparisons using `solution_cost_calls`.

Diagnostic-only track:

- Euclidean `EUC_2D`/`VECTOR` instances;
- any result depending on the current local Euclidean conversion, unless it is
  explicitly reported as a local-semantics benchmark result;
- any claim that local Euclidean costs improve the paper values.

Paper-equivalent Euclidean comparison remains unavailable unless one of these
is obtained:

- original Euclidean generator;
- original GLPK input files;
- original model or preprocessing code;
- author confirmation of the conversion semantics.

## Evidence Anchors

| Topic | Evidence class | Anchor |
| --- | --- | --- |
| Original benchmark framing | `diagnostic_evidence` | `docs/reproducibility/original-benchmark-framing.md` |
| SBC report v1 article package | `diagnostic_evidence`, `new_heuristic_result` | `docs/reproducibility/sbc-report-v1-build-report.md`; `experiments/protocols/sbc_report_v1.json` |
| Formal SBPO-compatible semantics | `validated_compatibility` for the non-Euclidean local benchmark path | `docs/theory/cars_variant.md` |
| Literature-driven algorithmic agenda | `diagnostic_evidence` | `docs/literature/algorithmic-research-agenda.md` |
| Literature method matrix | `diagnostic_evidence` | `docs/literature/literature-method-matrix.csv` |
| Direct benchmark extraction queue | `diagnostic_evidence` | `docs/literature/direct-benchmark-extraction-protocol.md` |
| Direct benchmark extraction template | `diagnostic_evidence` | `docs/literature/direct-benchmark-extraction-template.csv` |
| Literature-to-experiment traceability | `diagnostic_evidence` | `docs/literature/literature-to-experiment-traceability.md` |
| Research hypothesis registry | `diagnostic_evidence`; rows remain `hypothesis` before execution | `docs/reproducibility/research-hypothesis-registry.md` |
| Reproducibility status | `validated_compatibility`, legacy `validated_reproduction`, and `diagnostic_evidence` | `docs/reproducibility/reproducibility-artifact-index.md` |
| Platform readiness boundary | `diagnostic_evidence` | `docs/reproducibility/research-platform-readiness-audit.md` |
| Reproducibility hygiene validator | `diagnostic_evidence` | `docs/reproducibility/reproducibility-hygiene-validator-report.md` |
| Minimum experiment metrics contract | `diagnostic_evidence` | `docs/reproducibility/experiment-metrics-contract.md` |
| Research-cycle execution queue | `diagnostic_evidence` | `experiments/protocols/research_cycle_queue_v1.json` |
| Current hard-budget heuristic control | `new_heuristic_result` | `docs/reproducibility/ils-block-reinsert-confirmation-report.md` |
| Historical GRASP+VND control | `new_heuristic_result` | `docs/reproducibility/equal-budget-pairwise-analysis-report.md` |
| GRASP parameter variants | `new_heuristic_result` | `docs/reproducibility/grasp-variant-equal-budget-v1-report.md` |
| ILS structural variants | `new_heuristic_result` | `docs/reproducibility/ils-structural-ablation-report.md` |
| ILS acceptance variants | `new_heuristic_result` | `docs/reproducibility/ils-acceptance-ablation-report.md` |
| ILS static threshold acceptance | `new_heuristic_result` | `docs/reproducibility/ils-threshold-acceptance-report.md` |
| ILS block-reinsert perturbation | `new_heuristic_result` | `docs/reproducibility/ils-block-reinsert-report.md` |
| ILS block-reinsert confirmation | `new_heuristic_result` | `docs/reproducibility/ils-block-reinsert-confirmation-report.md` |
| ILS ALNS-light perturbation | `new_heuristic_result` | `docs/reproducibility/ils-alns-light-report.md` |
| ILS ALNS fixed-pair diagnostic | `new_heuristic_result` | `docs/reproducibility/ils-alns-fixed-pair-report.md` |
| ILS adaptive ALNS diagnostic | `new_heuristic_result` | `docs/reproducibility/ils-adaptive-alns-report.md` |
| ILS adaptive ALNS reward diagnostic | `new_heuristic_result` | `docs/reproducibility/ils-adaptive-alns-reward-report.md` |
| ILS adaptive ALNS fallback diagnostic | `new_heuristic_result` | `docs/reproducibility/ils-adaptive-alns-fallback-report.md` |
| ILS adaptive ALNS penalty diagnostic | `new_heuristic_result` | `docs/reproducibility/ils-adaptive-alns-penalty-report.md` |
| ILS annealed acceptance diagnostic | `new_heuristic_result` | `docs/reproducibility/ils-annealed-acceptance-report.md` |
| ILS segment-cost ALNS diagnostic | `new_heuristic_result` | `docs/reproducibility/ils-segment-cost-alns-report.md` |
| ILS segment-rebuild DP diagnostic | `new_heuristic_result` | `docs/reproducibility/ils-segment-rebuild-dp-report.md` |
| ILS return-cost ALNS smoke | `diagnostic_evidence` | `docs/reproducibility/ils-return-cost-alns-smoke-report.md` |
| Local-search segment-split smoke | `diagnostic_evidence` | `docs/reproducibility/local-search-segment-split-smoke-report.md` |
| Arbitrary return-city variation smoke | `new_variant_exact_result`, `new_variant_heuristic_result` | `docs/reproducibility/return-set-variation-smoke-report.md` |
| Arbitrary return-city variation replication | `new_variant_exact_result`, `new_variant_heuristic_result` | `docs/reproducibility/return-set-variation-replication-report.md` |
| Arbitrary return-city GRASP vs ILS comparison | `new_variant_exact_result`, `new_variant_heuristic_result` | `docs/reproducibility/return-set-variation-heuristic-comparison-report.md` |
| Arbitrary return-city six-instance budget extension | `new_variant_exact_result`, `new_variant_heuristic_result` | `docs/reproducibility/return-set-variation-budget-extension-report.md` |
| Arbitrary return-city full 17-instance protocol | `new_variant_exact_result`, `new_variant_heuristic_result` | `docs/reproducibility/return-set-variation-full17-report.md` |
| Arbitrary return-city full17 statistical addendum | `new_variant_heuristic_result` | `docs/reproducibility/return-set-variation-full17-statistics-report.md` |
| City-car availability variation scaffold, exact smoke, heuristic support, and hard-budget smoke | `new_variant_model_scaffold`, `new_variant_exact_result`, `new_variant_heuristic_support`, `new_variant_heuristic_result` | `docs/reproducibility/city-car-availability-hard-budget-smoke-report.md` |
| City-car availability paired protocol | `new_variant_exact_result`, `new_variant_heuristic_result` | `docs/reproducibility/city-car-availability-paired-protocol.md` |
| City-car availability memetic support | `new_variant_heuristic_support` | `docs/reproducibility/city-car-availability-memetic-support-report.md` |
| City-car availability memetic hard-budget smoke | `new_variant_heuristic_result` | `docs/reproducibility/city-car-availability-memetic-hard-budget-smoke-report.md` |
| City-car availability paired b600 execution | `new_variant_exact_result`, `new_variant_heuristic_result` | `docs/reproducibility/city-car-availability-paired-b600-report.md` |
| City-car availability paired b1200 execution | `new_variant_exact_result`, `new_variant_heuristic_result` | `docs/reproducibility/city-car-availability-paired-b1200-report.md` |
| City-car availability full29 heuristic-only protocol | executed `new_variant_heuristic_result_without_exact_reference` | `docs/reproducibility/city-car-availability-full29-heuristic-only-protocol.md` |
| City-car availability full29 heuristic-only smoke | `new_variant_heuristic_result_without_exact_reference` | `docs/reproducibility/city-car-availability-full29-heuristic-only-smoke-report.md` |
| City-car availability full29 heuristic-only b1200 execution | `new_variant_heuristic_result_without_exact_reference` | `docs/reproducibility/city-car-availability-full29-heuristic-only-b1200-report.md` |
| City-car availability full29 heuristic-only b2400 execution | `new_variant_heuristic_result_without_exact_reference` | `docs/reproducibility/city-car-availability-full29-heuristic-only-b2400-report.md` |
| City-car availability exact-anchored budget-sensitivity b2400 execution | `new_variant_exact_result`, `new_variant_heuristic_result` | `docs/reproducibility/city-car-availability-exact-anchor-budget-sensitivity-b2400-report.md` |
| City-car availability ILS route-DP smoke | `new_variant_exact_result`, `new_variant_heuristic_result` | `docs/reproducibility/city-car-availability-ils-route-dp-smoke-report.md` |
| City-car availability GRASP pickup-lookahead smoke | `new_variant_exact_result`, `new_variant_heuristic_result` | `docs/reproducibility/city-car-availability-grasp-pickup-lookahead-smoke-report.md` |
| City-car availability GRASP pickup-lookahead b600 confirmation | `new_variant_exact_result`, `new_variant_heuristic_result` | `docs/reproducibility/city-car-availability-grasp-pickup-lookahead-confirm-b600-report.md` |
| City-car availability GRASP pickup-lookahead segment diagnostics | `diagnostic_evidence` | `docs/reproducibility/city-car-availability-grasp-pickup-lookahead-segment-diagnostics-b600-report.md` |
| City-car availability GRASP segment-boundary smoke | `new_variant_heuristic_result`, `diagnostic_evidence` | `docs/reproducibility/city-car-availability-grasp-segment-boundary-smoke-report.md` |
| City-car availability GRASP construction gate | `diagnostic_evidence` | `docs/reproducibility/city-car-availability-grasp-construction-gate.md` |
| Asymmetric travel-cost variation scaffold and exact smoke | `new_variant_model_scaffold`, `new_variant_exact_result` | `docs/reproducibility/asymmetric-travel-smoke-report.md` |
| Asymmetric travel-cost heuristic smoke | `new_variant_exact_result`, `new_variant_heuristic_result` | `docs/reproducibility/asymmetric-travel-heuristic-smoke-report.md` |
| Asymmetric travel-cost b600 confirmation | `new_variant_exact_result`, `new_variant_heuristic_result` | `docs/reproducibility/asymmetric-travel-confirm-b600-report.md` |
| Asymmetric travel-cost r10 b600/b1200 confirmation | `new_variant_exact_result`, `new_variant_heuristic_result` | `docs/reproducibility/asymmetric-travel-confirm-r10-b600-b1200-report.md` |
| Topology-dependent return-cost scaffold, exact smoke, heuristic smoke, b600 confirmation, ILS return-cost candidate smoke, ILS return-cost b600 confirmation, and ILS return-cost budget sensitivity | `new_variant_model_scaffold`, `new_variant_exact_result`, `new_variant_heuristic_result` | `docs/reproducibility/topology-dependent-return-costs-formalization-report.md`; `docs/reproducibility/topology-dependent-return-costs-smoke-report.md`; `docs/reproducibility/topology-dependent-return-costs-heuristic-smoke-report.md`; `docs/reproducibility/topology-dependent-return-costs-confirm-b600-report.md`; `docs/reproducibility/topology-dependent-return-costs-ils-return-cost-smoke-report.md`; `docs/reproducibility/topology-dependent-return-costs-ils-return-cost-confirm-b600-report.md`; `docs/reproducibility/topology-dependent-return-costs-ils-return-cost-budget-sensitivity-report.md` |
| Topology return-cost route-return-mix diagnostic | `new_variant_heuristic_result` | `docs/reproducibility/topology-return-cost-route-return-mix-report.md` |
| Euclidean historical comparability limit | `diagnostic_evidence` | `docs/reproducibility/euc2d-vector-semantics-sweep-report.md` |

## Current Decisions

- Use `ils_p2_block_default` as the current best hard-budget heuristic control
  on the exact-known non-Euclidean track.
- Treat the SBC report v1 package as a reproducible article synthesis of the
  local benchmark, not as an original GLPK-environment reproduction claim.
- Treat active algorithmic and variation work as original local benchmark
  research inspired by SBPO 2025, not as a full rerun of the original paper
  environment.
- Treat the topology-dependent return-cost variation as executable exact-anchor
  evidence on the local non-Euclidean benchmark, not as paper reproduction.
- Treat the topology-dependent return-cost heuristic smoke as three-instance
  orientation evidence; do not promote a final variant baseline from it.
- Treat the topology-dependent return-cost b600 confirmation as support for
  `grasp_vnd` as the current generic comparator, not as a topology-specific
  heuristic contribution.
- Treat `ils_return_cost` as the current topology-return-cost-aware candidate
  for the scoped six-instance b600/b1200 variation protocol. It remains
  strongly favorable against generic ILS at both budgets. Against GRASP+VND,
  mean exact gap favors `ils_return_cost`, but b1200 exact-match frequency and
  paired sign-test evidence are mixed; this is not a global CaRS baseline.
- Treat `mh_topology_route_return_mix` as executed mixed evidence, not as the
  next default session target. The candidate preserved large gains over
  generic ILS and kept lower mean exact gaps than GRASP+VND, but did not
  improve b1200 paired direction against GRASP+VND and did not replace
  `ils_return_cost` as the scoped topology-return-cost comparator.
- Keep `grasp_rcl2_lsp1` as the historical GRASP+VND control and include it in
  future comparison tables.
- Keep non-Euclidean exact-known instances as the primary validation set.
- Treat `ils_p2_nonworse_default` and `ils_p2_nonworse_route_dp` as diagnostic
  follow-up candidates, not selected baselines.
- Do not use unconditional `always` ILS acceptance as a baseline.
- Do not promote static `threshold` ILS acceptance to baseline; the 2.5% full
  run did not improve mean or median gaps over existing ILS controls.
- Do not promote `ils_p2_alns_light` to control; the first 17-instance
  diagnostic is mixed against `ils_p2_block_default`.
- Do not promote any fixed ALNS pair to control. The fixed-pair diagnostic
  validated operator accounting but did not produce a robust improvement over
  `ils_p2_block_default`.
- Do not promote `alns_adaptive_default` to control. The first adaptive ALNS
  diagnostic improved mean gap at budget 1200 but was mixed at budget 600 and
  did not improve exact-best frequency against `ils_p2_block_default`.
- Do not promote `alns_adaptive_relative` to control. Relative-improvement
  reward improved some exact-match counts but remained mixed in mean gap and
  pairwise evidence.
- Do not promote `alns_relative_fallback_002` or
  `alns_relative_fallback_005` to control. The no-improvement fallback grid is
  useful diagnostic evidence, but its benefit is budget-dependent.
- Do not promote `alns_penalty_p010_t0`, `alns_penalty_p020_t0`, or
  `alns_penalty_p020_t2` to control. The first penalty grid is mixed and does
  not dominate the positive-fallback or adaptive controls at budget 1200.
- Do not promote `ils_anneal_t2p5_d095_block` to control. The 10-run
  confirmation improves mean gap at budget 1200 but is mixed at budget 600 and
  does not improve exact-best frequency against `ils_p2_block_default` at
  budget 1200.
- Do not promote `alns_segment_best` or `alns_segment_regret` to control. The
  segment-cost ALNS diagnostic is worse than `ils_p2_block_default` and
  `alns_route_block_regret` in mean gap and paired evidence at budgets 600 and
  1200.
- Do not promote `alns_segment_rebuild_dp` to control. The full
  segment-rebuild plus fixed-route DP diagnostic is feasible and
  budget-accounted, but it is worse than `ils_p2_block_default` and
  `alns_route_block_regret` in mean gap, paired direction, and exact-match
  frequency.
- Do not promote `ils_return_cost_regret` as a generic hard-budget control from
  the older three-instance non-variation smoke. Separately, `ils_return_cost`
  is now confirmed only inside the topology-dependent return-cost variation
  protocol.
- Do not integrate or promote `segment_split_reassign` from the isolated
  local-search smoke. The move is feasible and improves the deterministic
  sequential initial solution on all three smoke instances, but it is worse
  than `segment_reassign` and `default_combo` by mean exact gap and paired
  direction.
- Do not spend the next algorithmic cycle on small GRASP parameter changes that
  only vary RCL size or local-search pass count.
- Do not treat the return-set GRASP+VND smoke as a competitive benchmark. The
  follow-up 10-seed replication validates the variation path and aggregation,
  but it still uses only one heuristic family and three small instances.
- Treat the return-set GRASP vs ILS comparison as small variant-platform
  evidence. ILS should be included as a required comparator in future return-set
  studies, but this does not select a universal variant heuristic; GRASP+VND is
  still better on the constrained `start_only` scenario in the executed
  protocol.
- Treat the six-instance return-set budget extension as stronger descriptive
  evidence for the same split: ILS is stronger on flexible return-set scenarios
  and GRASP+VND is stronger on `start_only` at budgets 600 and 1200. Do not
  extrapolate this to all non-Euclidean instances until a 17-instance protocol
  is executed.
- Treat the full 17-instance return-set protocol as the current strongest
  non-Euclidean variant evidence. It supports scenario-specific interpretation:
  ILS is the stronger comparator for flexible or near-paper return sets, while
  GRASP+VND is the stronger comparator for highly constrained `start_only`.
  Still report both algorithms in future return-set tables.
- Treat the full17 statistical addendum as the current uncertainty summary for
  this variation. Holm-adjusted sign tests and bootstrap intervals support the
  same scenario-specific split, but still do not justify a universal heuristic
  baseline.
- Treat the city-car availability work as a new variation scaffold with an
  initial hard-budget smoke, not as a final benchmark. The Python evaluator,
  exact DP, fixed-route reoptimization, helper API, local-search repair and
  car-changing moves, and GRASP/ILS primary car-selection paths now support
  explicit pickup availability maps. The exact-DP smoke validates scenario
  generation and CSV plumbing. The first three-instance hard-budget smoke is a
  `new_variant_heuristic_result` that justifies a larger paired protocol, but
  it does not select a final availability heuristic baseline.
- Treat the budget-600 city-car availability paired execution as partial
  protocol evidence. ILS is stronger by mean gap in four of five scenarios,
  GRASP+VND remains stronger on `paper_odd_primary_only`, and the local memetic
  baseline is dominated by ILS at this budget. Use it as the lower-budget
  comparison point for the completed b600/b1200 protocol.
- Treat the completed b600/b1200 city-car availability paired protocol as
  scenario-specific evidence, not a universal baseline selection. ILS is the
  strongest mean-gap comparator in most scenarios, but GRASP+VND remains the
  strongest comparator on `paper_odd_primary_only`; both dominate the local
  memetic baseline in paired direction at budget 1200.
- Treat the full29 city-car availability follow-up as a planned
  heuristic-only extension. It should use `--skip-exact`, leave gap fields
  blank, and use the six-instance exact-anchored protocol as the only source
  for exact-gap statements.
- Treat the two-instance full29 heuristic-only smoke as a plumbing check. It
  validates `--skip-exact` output and pairwise analysis with blank exact fields,
  but it is not a competitive benchmark.
- Treat the executed full29 heuristic-only protocol as cost-only extension
  evidence. At b1200, ILS is stronger by mean cost on four of five scenarios
  and GRASP+VND is stronger on `paper_odd_primary_only`. At b2400, ILS remains
  stronger on `all` and `city_1_primary_only`, while GRASP+VND is stronger on
  `even_primary_only`, `last_city_primary_only`, and
  `paper_odd_primary_only`. Do not report exact gaps from this evidence; use it
  to motivate targeted exact-anchored follow-up on budget-sensitive scenarios.
- Treat the exact-anchored b2400 budget-sensitivity follow-up as a narrowed
  six-instance check. It supports the full29 reversal for
  `last_city_primary_only`, but not cleanly for `even_primary_only`: ILS remains
  slightly better by mean gap on `even_primary_only`, while GRASP+VND has more
  paired wins. This is evidence for scenario-specific search dynamics, not a
  universal baseline selection.
- Treat `ils_route_dp` as a supported diagnostic label in the city-car
  availability runner. The first three-instance exact-anchored smoke is
  negative against default ILS at budget 600, especially on
  `even_primary_only`; do not promote this configuration.
- Treat `grasp_pickup_lookahead` as a supported diagnostic label in the
  city-car availability runner, but do not promote it. The first three-instance
  smoke was mixed, and the six-instance b600 exact-anchored confirmation is
  negative by mean gap in `all`, `even_primary_only`, and
  `last_city_primary_only`.
- Treat `grasp_segment_boundary` as a supported diagnostic label in the
  city-car availability runner, but do not promote it. The first
  three-instance smoke improves the small `all` scenario sample but worsens
  mean gap in `even_primary_only` and `last_city_primary_only`.
- Use the city-car availability GRASP construction gate before testing any new
  construction profile beyond unit semantics and runner-label plumbing. The
  gate keeps three-instance smoke, six-instance confirmation, segment
  diagnostics, and full29 heuristic-only evidence as separate phases.
- Treat the asymmetric travel-cost work as a new variation scaffold with exact
  anchor only. The scenario loader, helper API, focused tests, exact-solution
  witness output, and three-instance non-Euclidean exact smoke are in place.
  The first single-arc penalty did not change the exact optimum, while the
  targeted witness-arc scenario changed `Colombia11n` and `Angola12n`.
- Treat the asymmetric travel-cost heuristic smoke as small exact-anchored
  variant evidence, not a baseline decision. GRASP+VND is stronger than ILS
  and local-search-only in mean exact gap and paired direction on the
  three-instance smoke, but the witness-derived scenario is targeted and a
  larger confirmation is required before promotion.
- Treat the asymmetric travel-cost b600 six-instance confirmation as stronger
  variant evidence, still not a baseline decision. GRASP+VND remains ahead of
  ILS by mean exact gap and paired direction in all three scenarios, but the
  single-arc scenario is less decisive and the witness-derived scenario remains
  targeted diagnostic evidence.
- Treat the asymmetric travel-cost r10 b600/b1200 confirmation as the current
  scoped comparator evidence for that variation. On six exact-known
  non-Euclidean instances and three configured scenarios, GRASP+VND is stronger
  than the current ILS configuration by mean exact gap and paired direction at
  both hard evaluation caps. This is an equal-cap, not equal-consumed-
  evaluations, comparison and does not promote a global CaRS baseline or
  provide paper-equivalent Euclidean conversion evidence.
- Treat `var_topology_dependent_return_costs` as an active formalized variation
  with exact-anchored local evidence, not as the next unstarted formal
  variation. The theory document
  `docs/theory/topology_dependent_return_costs_variant.md` and formalization
  report exist; parser/evaluator tests, exact anchors, generic heuristic
  confirmation, `ils_return_cost` smoke, `ils_return_cost` b600 confirmation,
  and `ils_return_cost` b600/b1200 budget sensitivity are now in place.
- Treat the executed `next_metaheuristic_experiment_smoke` and the follow-up
  `next_metaheuristic_route_block_regret_confirm_v1` as evidence for the
  `route_block+regret` proxy, not for a complete GVNS implementation. The
  17-instance confirmation shows the proxy beats GRASP+VND and the local
  memetic comparator at budgets 600 and 1200, but it has worse mean exact gap
  than `ils_p2_block_default` at both budgets. Keep `ils_p2_block_default` as
  the current hard-budget heuristic control.
- Treat the implemented `gvns_route_segment_order` profile as the current
  executable version of the `mh_gvns_route_segment_order` hypothesis. Its
  three-instance smoke is weakly positive against `ils_p2_block_default`
  (2 wins, 0 losses, 7 ties; lower mean gap and equal median gap), but it is
  diagnostic only. Confirm on the 17-instance non-Euclidean exact-known set
  before any baseline claim.
- Treat the executed `local_search_move_ablation_next` as positive isolated
  evidence for `two_opt_segment_reopt`, not as an integrated local-search
  default. On the three exact-anchored non-Euclidean smoke instances, the
  composite 2-opt plus fixed-route segment reoptimization move beat the
  route-only 2-opt control on all three paired rows and reduced mean exact gap
  from 218.493502% to 28.373247%, but used more evaluations and still remained
  far from exact on `Colombia11n` and `Angola12n`. Confirm on a broader
  non-Euclidean exact-known set before integration into ILS, GRASP+VND, or
  memetic search.
- Treat `local_search_two_opt_segment_reopt_confirm_v1` as the broader
  isolated confirmation for `two_opt_segment_reopt`, still not as metaheuristic
  integration evidence. On 17 exact-known non-Euclidean instances at budget
  600, the candidate beat route-only 2-opt on all 17 paired rows and reduced
  mean exact gap from 199.108249% to 53.265318%, with zero over-budget rows.
  It still uses substantially more evaluations than route-only 2-opt and does
  not prove value inside ILS, GRASP+VND, memetic search, or variation-specific
  heuristics.
- Treat the research-platform readiness audit as the current boundary for what
  is ready, diagnostic, and still missing across metaheuristics, local search,
  variants, and experiment hygiene.
- Use the generic metaheuristic experiment gate before introducing or promoting
  a new ILS, GRASP+VND, VNS/GVNS, Tabu Search, Simulated Annealing, ALNS,
  evolutionary, ant-colony, or matheuristic cycle. The gate keeps algorithm
  hypothesis, budget/output contract, component semantics, exact-anchored
  smoke, confirmation, and baseline-promotion policy as separate steps:
  `docs/reproducibility/metaheuristic-experiment-gate.md`.
- Use the local-search move ablation gate before adding or promoting a new
  route, car, segment, or composite move. The gate keeps unit semantics,
  isolated non-Euclidean smoke evidence, and later metaheuristic integration as
  separate steps: `docs/reproducibility/local-search-move-ablation-gate.md`.
- Use the problem-variation formalization gate before implementing a new CaRS
  variation. The gate keeps theory, input contract, evaluator/feasibility
  tests, small exact anchors, and first heuristic adaptation as separate steps:
  `docs/reproducibility/problem-variation-formalization-gate.md`.
- Run `scripts/validate_reproducibility_hygiene.py` after adding or changing
  protocol JSON files, major reports, or handoff references. Use
  the default protocol-contract check, roadmap evidence-anchor check,
  repeated-run seed policy and structured-output checks,
  artifact-index coverage check for reproducibility reports, protocol JSON,
  Python source modules, Python scripts, and Python test files, plus the
  Markdown claim-boundary scanner for calibrated forbidden phrases.
  Use `--include-csv` after generating major result CSVs to check recognized
  schemas, lightweight value domains, conservative numeric consistency, and
  sibling-source lineage plus aggregate, direct count, segment-diagnostic, and
  selected continuous-metric checks.
- Keep Euclidean work on the evidence-acquisition track, not on benchmark claims.

## City-Car Availability Variant Handoff

Research axis: new CaRS variation and availability-aware local search.

Completed scaffold:

1. Added optional `available_cars_by_city` semantics to `CarsInstance`, with
   the SBPO-compatible default `A_i = C` for every city.
2. Added pickup-availability checks for every rental segment in
   `validate_solution`.
3. Updated the Python exact DP so starts and segment switches only use cars
   available at the pickup city.
4. Updated fixed-route car/segment reoptimization to respect the same pickup
   availability rule.
5. Added `with_city_car_availability` and preserved availability when composing
   with arbitrary return-city-set variants.
6. Documented the formal variant in
   `docs/theory/city_car_availability_variant.md`.
7. Added focused tests for evaluator, exact DP, fixed-route DP, and variant
   helper behavior.
8. Added dynamic availability scenarios in
   `experiments/protocols/city_car_availability_dynamic_v1.json`.
9. Added exact-DP smoke runner `scripts/run_city_car_availability_smoke.py`.
10. Ran the first exact-DP smoke on non-Euclidean instances up to 12 cities,
    writing `experiments/runs/city_car_availability_smoke.csv` and
    `experiments/runs/city_car_availability_smoke_summary.csv`.
11. Documented the smoke result in
    `docs/reproducibility/city-car-availability-smoke-report.md`.
12. Adapted local-search sequential construction, repair, segment reassignment,
    and edge reassignment to respect pickup availability.
13. Documented this support step in
    `docs/reproducibility/city-car-availability-local-search-support-report.md`.
14. Adapted GRASP+VND route-construction scoring and ILS random starts,
    greedy starts, car perturbations, and ALNS cheapest-edge helpers to use
    pickup-available cars.
15. Documented this support step in
    `docs/reproducibility/city-car-availability-grasp-ils-support-report.md`.
16. Extended `scripts/run_city_car_availability_smoke.py` with optional
    hard-budget heuristic rows for GRASP+VND, ILS, local-search-only, or all
    three while preserving exact-only default behavior.
17. Ran the first hard-budget availability smoke on non-Euclidean instances up
    to 12 cities, writing
    `experiments/runs/city_car_availability_hard_budget_smoke.csv` and
    `experiments/runs/city_car_availability_hard_budget_smoke_summary.csv`.
18. Documented the smoke result in
    `docs/reproducibility/city-car-availability-hard-budget-smoke-report.md`.
19. Added the proposed paired protocol in
    `docs/reproducibility/city-car-availability-paired-protocol.md` with
    machine-readable parameters in
    `experiments/protocols/city_car_availability_paired_v1.json`.
20. Added `scripts/analyze_city_car_availability_pairwise.py` so the paired
    protocol can generate run-level, by-instance, and scenario-summary
    comparison tables for ILS, GRASP+VND, and local-search-only.
21. Generated paired tables for the existing hard-budget availability smoke:
    `experiments/runs/city_car_availability_hard_budget_smoke_pairwise.csv`,
    `experiments/runs/city_car_availability_hard_budget_smoke_pairwise_by_instance.csv`,
    and
    `experiments/runs/city_car_availability_hard_budget_smoke_pairwise_summary.csv`.
22. Adapted the Python memetic construction, repair, car-neighborhood moves,
    and availability smoke runner so the local memetic baseline can be included
    in restricted pickup-availability experiments.
23. Documented this support step in
    `docs/reproducibility/city-car-availability-memetic-support-report.md`.
24. Ran the memetic-inclusive availability hard-budget smoke and pairwise
    analysis, writing
    `experiments/runs/city_car_availability_memetic_hard_budget_smoke.csv`,
    `experiments/runs/city_car_availability_memetic_hard_budget_smoke_summary.csv`,
    `experiments/runs/city_car_availability_memetic_hard_budget_smoke_pairwise.csv`,
    `experiments/runs/city_car_availability_memetic_hard_budget_smoke_pairwise_by_instance.csv`,
    and
    `experiments/runs/city_car_availability_memetic_hard_budget_smoke_pairwise_summary.csv`.
25. Documented the memetic-inclusive smoke in
    `docs/reproducibility/city-car-availability-memetic-hard-budget-smoke-report.md`.
26. Executed the budget-600 half of the paired availability protocol, writing
    `experiments/runs/city_car_availability_paired_b600.csv`,
    `experiments/runs/city_car_availability_paired_b600_summary.csv`,
    `experiments/runs/city_car_availability_paired_b600_pairwise.csv`,
    `experiments/runs/city_car_availability_paired_b600_pairwise_by_instance.csv`,
    and
    `experiments/runs/city_car_availability_paired_b600_pairwise_summary.csv`.
27. Documented the budget-600 paired execution in
    `docs/reproducibility/city-car-availability-paired-b600-report.md`.
28. Executed the budget-1200 half of the paired availability protocol, writing
    `experiments/runs/city_car_availability_paired_b1200.csv`,
    `experiments/runs/city_car_availability_paired_b1200_summary.csv`,
    `experiments/runs/city_car_availability_paired_b1200_pairwise.csv`,
    `experiments/runs/city_car_availability_paired_b1200_pairwise_by_instance.csv`,
    and
    `experiments/runs/city_car_availability_paired_b1200_pairwise_summary.csv`.
29. Documented the budget-1200 paired execution in
    `docs/reproducibility/city-car-availability-paired-b1200-report.md` and
    updated the protocol status to executed.
30. Added explicit `--skip-exact` support to
    `scripts/run_city_car_availability_smoke.py` for heuristic-only availability
    follow-ups where exact references are intentionally absent.
31. Added the full29 heuristic-only follow-up protocol in
    `docs/reproducibility/city-car-availability-full29-heuristic-only-protocol.md`
    with machine-readable parameters in
    `experiments/protocols/city_car_availability_full29_heuristic_only_v1.json`.
32. Ran a two-instance heuristic-only smoke with one 10-city and one 17-city
    non-Euclidean instance, writing
    `experiments/runs/city_car_availability_full29_heuristic_only_smoke.csv`,
    `experiments/runs/city_car_availability_full29_heuristic_only_smoke_summary.csv`,
    `experiments/runs/city_car_availability_full29_heuristic_only_smoke_pairwise.csv`,
    `experiments/runs/city_car_availability_full29_heuristic_only_smoke_pairwise_by_instance.csv`,
    and
    `experiments/runs/city_car_availability_full29_heuristic_only_smoke_pairwise_summary.csv`.
33. Documented the smoke in
    `docs/reproducibility/city-car-availability-full29-heuristic-only-smoke-report.md`.
34. Executed the budget-1200 half of the full29 heuristic-only protocol,
    writing
    `experiments/runs/city_car_availability_full29_heuristic_only_b1200.csv`,
    `experiments/runs/city_car_availability_full29_heuristic_only_b1200_summary.csv`,
    `experiments/runs/city_car_availability_full29_heuristic_only_b1200_pairwise.csv`,
    `experiments/runs/city_car_availability_full29_heuristic_only_b1200_pairwise_by_instance.csv`,
    and
    `experiments/runs/city_car_availability_full29_heuristic_only_b1200_pairwise_summary.csv`.
35. Documented the budget-1200 execution in
    `docs/reproducibility/city-car-availability-full29-heuristic-only-b1200-report.md`.
36. Executed the budget-2400 half of the full29 heuristic-only protocol,
    writing
    `experiments/runs/city_car_availability_full29_heuristic_only_b2400.csv`,
    `experiments/runs/city_car_availability_full29_heuristic_only_b2400_summary.csv`,
    `experiments/runs/city_car_availability_full29_heuristic_only_b2400_pairwise.csv`,
    `experiments/runs/city_car_availability_full29_heuristic_only_b2400_pairwise_by_instance.csv`,
    and
    `experiments/runs/city_car_availability_full29_heuristic_only_b2400_pairwise_summary.csv`.
37. Documented the budget-2400 execution in
    `docs/reproducibility/city-car-availability-full29-heuristic-only-b2400-report.md`
    and updated the protocol status to executed.
38. Added and executed the exact-anchored budget-sensitivity follow-up for
    `all`, `even_primary_only`, and `last_city_primary_only` at budget 2400,
    writing
    `experiments/runs/city_car_availability_exact_anchor_budget_sensitivity_b2400.csv`,
    `experiments/runs/city_car_availability_exact_anchor_budget_sensitivity_b2400_summary.csv`,
    `experiments/runs/city_car_availability_exact_anchor_budget_sensitivity_b2400_pairwise.csv`,
    `experiments/runs/city_car_availability_exact_anchor_budget_sensitivity_b2400_pairwise_by_instance.csv`,
    and
    `experiments/runs/city_car_availability_exact_anchor_budget_sensitivity_b2400_pairwise_summary.csv`.
39. Documented the exact-anchored follow-up in
    `docs/reproducibility/city-car-availability-exact-anchor-budget-sensitivity-b2400-report.md`.
40. Added `ils_route_dp` as a separate city-car availability runner label,
    backed by ILS with fixed-route DP reoptimization in the local-search
    neighborhood profile.
41. Ran the first exact-anchored `ils_route_dp` smoke, writing
    `experiments/runs/city_car_availability_ils_route_dp_smoke.csv`,
    `experiments/runs/city_car_availability_ils_route_dp_smoke_summary.csv`,
    `experiments/runs/city_car_availability_ils_route_dp_smoke_pairwise.csv`,
    `experiments/runs/city_car_availability_ils_route_dp_smoke_pairwise_by_instance.csv`,
    and
    `experiments/runs/city_car_availability_ils_route_dp_smoke_pairwise_summary.csv`.
42. Documented the smoke in
    `docs/reproducibility/city-car-availability-ils-route-dp-smoke-report.md`.
43. Added `GRASPVNDConfig.construction_profile`, preserving the default
    edge-only construction and adding `pickup_lookahead` as a candidate-city
    pickup-aware construction profile.
44. Added `grasp_pickup_lookahead` as a separate city-car availability runner
    label backed by GRASP+VND with the `pickup_lookahead` construction profile.
45. Ran the first exact-anchored `grasp_pickup_lookahead` smoke, writing
    `experiments/runs/city_car_availability_grasp_pickup_lookahead_smoke.csv`,
    `experiments/runs/city_car_availability_grasp_pickup_lookahead_smoke_summary.csv`,
    `experiments/runs/city_car_availability_grasp_pickup_lookahead_smoke_pairwise.csv`,
    `experiments/runs/city_car_availability_grasp_pickup_lookahead_smoke_pairwise_by_instance.csv`,
    and
    `experiments/runs/city_car_availability_grasp_pickup_lookahead_smoke_pairwise_summary.csv`.
46. Documented the smoke in
    `docs/reproducibility/city-car-availability-grasp-pickup-lookahead-smoke-report.md`.
47. Ran the six-instance exact-anchored b600 `grasp_pickup_lookahead`
    confirmation, writing
    `experiments/runs/city_car_availability_grasp_pickup_lookahead_confirm_b600.csv`,
    `experiments/runs/city_car_availability_grasp_pickup_lookahead_confirm_b600_summary.csv`,
    `experiments/runs/city_car_availability_grasp_pickup_lookahead_confirm_b600_pairwise.csv`,
    `experiments/runs/city_car_availability_grasp_pickup_lookahead_confirm_b600_pairwise_by_instance.csv`,
    and
    `experiments/runs/city_car_availability_grasp_pickup_lookahead_confirm_b600_pairwise_summary.csv`.
48. Documented the confirmation in
    `docs/reproducibility/city-car-availability-grasp-pickup-lookahead-confirm-b600-report.md`.
49. Added route/segment diagnostics to future
    `scripts/run_city_car_availability_smoke.py` heuristic rows, including
    restricted city positions, segment starts, availability widths at segment
    starts, and segment return cities.
50. Documented the instrumentation in
    `docs/reproducibility/city-car-availability-route-segment-diagnostics-support-report.md`.
51. Added `scripts/analyze_city_car_availability_segment_diagnostics.py` to
    build paired route/segment structural diagnostics from raw availability
    CSVs.
52. Executed the six-instance exact-anchored b600 `grasp_pickup_lookahead`
    segment diagnostic rerun, writing raw, summary, pairwise, and target
    structural CSVs under
    `experiments/runs/city_car_availability_grasp_pickup_lookahead_segment_diagnostics_b600*`.
53. Documented the rerun in
    `docs/reproducibility/city-car-availability-grasp-pickup-lookahead-segment-diagnostics-b600-report.md`.
54. Added `segment_boundary` as a GRASP construction profile. The proxy scores
    a candidate by comparing same-car continuation with a returnable candidate
    segment switch that pays return fee and respects pickup availability at the
    candidate.
55. Added `grasp_segment_boundary` as a separate city-car availability runner
    label.
56. Ran the first three-instance exact-anchored b600 smoke for
    `grasp_segment_boundary`, writing
    `experiments/runs/city_car_availability_grasp_segment_boundary_smoke*`.
57. Documented the mixed smoke in
    `docs/reproducibility/city-car-availability-grasp-segment-boundary-smoke-report.md`.
58. Executed the asymmetric travel-cost six-instance r10 confirmation at
    budgets 600 and 1200, writing raw and summary CSVs under
    `experiments/runs/asymmetric_travel_confirm_b600_r10*` and
    `experiments/runs/asymmetric_travel_confirm_b1200_r10*`.
59. Generated paired GRASP+VND-vs-ILS summaries for both asymmetric
    confirmation budgets, preserving the `paper_matrix`,
    `penalize_car1_city2_to_city1`, and `penalize_first_witness_arcs`
    scenarios separately.
60. Documented the scoped asymmetric-travel comparator evidence in
    `docs/reproducibility/asymmetric-travel-confirm-r10-b600-b1200-report.md`
    and recorded the protocol in
    `experiments/protocols/asymmetric_travel_confirm_r10_b600_b1200_v1.json`.
58. Added the GRASP construction promotion gate in
    `docs/reproducibility/city-car-availability-grasp-construction-gate.md`
    with machine-readable criteria in
    `experiments/protocols/city_car_availability_grasp_construction_gate_v1.json`.
59. Added the platform readiness audit in
    `docs/reproducibility/research-platform-readiness-audit.md` with a
    machine-readable manifest in
    `experiments/protocols/research_platform_readiness_v1.json`.
60. Added the reproducibility hygiene validator
    `scripts/validate_reproducibility_hygiene.py` and documented it in
    `docs/reproducibility/reproducibility-hygiene-validator-report.md`.
61. Extended the reproducibility hygiene validator to require repeated-run
    protocols to record seed policy and repeated-run execution protocols to
    declare structured result outputs.
62. Executed the topology-dependent return-cost `ils_return_cost` budget
    sensitivity at budget 1200, writing
    `experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200.csv`,
    `experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200_summary.csv`,
    `experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200_pairwise.csv`,
    `experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200_pairwise_by_instance.csv`,
    and
    `experiments/runs/topology_return_cost_ils_return_cost_confirm_b1200_pairwise_summary.csv`.
63. Documented the b600/b1200 topology-return-cost budget-sensitivity result
    in
    `docs/reproducibility/topology-dependent-return-costs-ils-return-cost-budget-sensitivity-report.md`
    with protocol metadata in
    `experiments/protocols/topology_return_cost_ils_return_cost_budget_sensitivity_v1.json`.
64. Added `topology_return_cost_ils_return_cost_b600_b1200` to the baseline
    manifest as a scoped variant comparator, explicitly separate from global
    CaRS controls.
65. Added the `mh_topology_route_return_mix` hypothesis to the research
    hypothesis registry as the next topology-return-cost metaheuristic
    follow-up candidate.
66. Executed the topology return-cost route-return-mix cycle, writing
    `experiments/runs/topology_return_cost_route_return_mix_b600*.csv` and
    `experiments/runs/topology_return_cost_route_return_mix_b1200*.csv`, with
    protocol metadata in
    `experiments/protocols/topology_return_cost_route_return_mix_v1.json`.
67. Documented the route-return-mix result in
    `docs/reproducibility/topology-return-cost-route-return-mix-report.md` and
    demoted that cycle from the next-session priority because the result is
    mixed against `ils_return_cost` and b1200 GRASP+VND paired direction.
68. Confirmed the route-block/regret proxy from
    `next_metaheuristic_experiment_smoke` on 17 exact-known non-Euclidean
    instances at budgets 600 and 1200. The candidate beats GRASP+VND and the
    local memetic comparator but does not replace `ils_p2_block_default` by
    mean exact gap.
69. Added the real `gvns_route_segment_order` ILS neighborhood profile
    (`swap > two_opt > relocate > fixed_route_reopt > segment_reassign`) and
    validated it with focused unit tests plus a three-instance exact-anchored
    smoke. The profile remains diagnostic and needs 17-instance confirmation.
70. Fixed hard-budget accounting for late fixed-route reoptimization inside
    local search by making expensive-neighborhood budget queries lazy. The
    regression covers the previous `Mauritania10n`, seed `20260618`, budget
    600 over-budget case.
71. Confirmed `gvns_route_segment_order` on 17 exact-known non-Euclidean
    instances at budgets 600 and 1200. The confirmation has 1360 raw rows,
    1020 paired rows, zero over-budget rows, and is documented in
    `docs/reproducibility/gvns-route-segment-order-confirmation-report.md`
    with protocol metadata in
    `experiments/protocols/gvns_route_segment_order_confirm_v1.json`.
72. Harmonized hard-budget traceability for the main variation smoke runners.
    `city_car_availability`, `return_set_variation`, `asymmetric_travel`, and
    `topology_return_cost` rows now expose explicit `over_budget` flags, and
    the first two also expose `max_evaluations` in raw and aggregate outputs.
    This is an experiment-infrastructure change, not a new benchmark result.
73. Confirmed the isolated `two_opt_segment_reopt` local-search move on 17
    exact-known non-Euclidean instances at budget 600. The confirmation has 34
    raw rows, 17 paired rows, zero over-budget rows, and is documented in
    `docs/reproducibility/local-search-two-opt-segment-reopt-confirmation-report.md`
    with protocol metadata in
    `experiments/protocols/local_search_two_opt_segment_reopt_confirm_v1.json`.
74. Tightened the reproducibility hygiene validator so generic hard-budget raw
    CSVs must expose `elapsed_s`, `max_evaluations`, and explicit
    `over_budget` columns. Existing recognized hard-budget raw CSVs that were
    missing `over_budget` were backfilled mechanically from
    `evaluations > max_evaluations`; no objective, gap, seed, timing, or status
    values were reinterpreted.
75. Added hygiene-validator recognition for `instance_class_behavior` CSVs
    required by the experiment metrics contract. The schema now checks the
    explicit `instance_class`, `city_count_band`, `car_count_band`, and
    `scenario_label` breakdowns plus cost, gap, time, evaluation, frequency,
    work-unit, evidence, and analysis-scope fields; frequency values are
    bounded in `[0, 1]` when present.
76. Added `scripts/analyze_instance_class_behavior.py` and the first generated
    class-behavior table for
    `local_search_two_opt_segment_reopt_confirm_v1`. The analyzer keeps
    scenario fallback explicit, refuses mixed budget/signature/work-unit groups,
    and writes the validator-recognized schema without changing the scientific
    status of the underlying diagnostic local-search confirmation.

Next small target:

1. Do not promote `gvns_route_segment_order`: it beats GRASP+VND and the local
   memetic comparator, but it has worse mean exact gap than
   `ils_p2_block_default` at budgets 600 and 1200. Keep `ils_p2_block_default`
   as the current hard-budget heuristic control and keep
   `ils_gvns_route_segment_order` only as a route-first neighborhood-order
   comparator.
2. Do not tune plain `ils_route_dp` further before changing the mechanism; the
   smoke suggests the fixed-route DP neighborhood spends budget poorly as a
   normal ILS local-search step.
3. Do not expand `grasp_pickup_lookahead` to full29 as currently defined; the
   six-instance b600 confirmation is negative by mean gap in all tested
   scenarios.
4. Treat the route/segment diagnostic as evidence against a simple restricted
   pickup-start explanation: on `Peru13n`, `BrasilRJ14n`, and `Colombia11n`,
   pickup lookahead does not increase mean restricted segment starts, but it
   often changes segment-start and return signatures and usually uses fewer
   segments. The next construction idea should therefore be materially
   segment-boundary aware, not another scalar penalty on the existing
   one-step outgoing-edge score. The first local segment-boundary proxy has
   now been tested and is mixed, so the next candidate should address the
   restricted-scenario degradation before any six-instance confirmation.
5. Use the GRASP construction gate before any new availability-aware GRASP
   construction confirmation: first unit semantics, then runner label, then
   three-instance exact-anchored smoke with pairwise and segment diagnostics.
6. Keep exact-anchored six-instance checks as the gate before any full29
   heuristic-only expansion.
7. Keep the local memetic baseline labeled as a local implementation, not the
   unavailable original SBPO 2025 memetic implementation.
8. Do not promote `two_opt_segment_reopt` directly into default local search or
   a metaheuristic. Its isolated 17-instance confirmation is positive against
   route-only 2-opt, but the next step must be a gated integration experiment
   that keeps a no-new-move control in the same run set.

## Priority 1 - Adaptive ALNS Reward Tuning

Research axis: metaheuristic and local search.

Evidence basis:

- GRASP parameter variants did not improve the control.
- ILS route-DP helps some damaged routes but is not a robust default.
- Static threshold acceptance at 2.5% did not improve the existing ILS controls
  on the full 17-instance non-Euclidean protocol.
- `block_reinsert` improved mean/median gap over the default ILS perturbation
  at budgets 300, 600, and 1200 in the five-run diagnostic protocol.
- The 10-run confirmation promoted `ils_p2_block_default` to the current best
  hard-budget heuristic control on the exact-known non-Euclidean track.
- `alns_light` showed that extra removal/repair policies are useful but that a
  simple random mix does not dominate `block_reinsert`.
- The fixed-pair diagnostic split `alns_light` into four explicit profiles and
  added operator-use and best-update counts. `route_block+block_best` matched
  `block_reinsert` exactly; `route_block+regret` increased exact-match
  frequency but had worse mean gap; `expensive_edge+regret` was weak.
- The first adaptive ALNS policy added weighted operator selection with reward,
  decay, and min/max safeguards. It improved mean gap at budget 1200 but not at
  budget 600, and it did not improve exact-best frequency against
  `ils_p2_block_default`.
- The relative-improvement reward rule reduced some overemphasis from the
  binary best-update rule and improved exact-match counts, but did not dominate
  `block_reinsert` or `alns_adaptive_default`.
- The no-improvement fallback grid showed that `0.02` is the most promising
  fallback at budget 1200, while `0.05` helps budget 600 but degrades budget
  1200. Neither fallback is selected as a control.
- The first negative-feedback penalty grid improves some budget-600 mean gaps
  and records explicit penalty counts, but it does not dominate `fallback_002`
  or `adaptive_default` at budget 1200. Further tiny ALNS weight tweaks should
  not be the default next step.
- Annealed ILS acceptance with `initial_temperature_percent=2.5` and
  `acceptance_decay=0.95` is a useful diagnostic candidate, but the 10-run
  confirmation does not justify replacing `ils_p2_block_default`.

Hypothesis:

Destroying and repairing a contiguous route region with car-aware insertion and
additional removal/repair policies may explore better route/segment
combinations than random swaps and simple perturbations.

Completed fixed-pair target:

1. `alns_light` has been split into explicit fixed-pair profiles.
2. `ils_p2_block_default`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1` were kept
   as controls.
3. Operator-usage and best-update diagnostics are written to hard-budget CSVs.
4. Objective evaluations remain under the same hard-budget contract.
5. Tests cover fixed-profile normalization, feasibility, and CSV count fields.

Completed adaptive-selection target:

1. Added an adaptive operator-selection policy with explicit initial weights,
   reward update rule, and minimum/maximum weight safeguards.
2. Kept `ils_p2_block_default`, `alns_route_block_regret`,
   `alns_expensive_best`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1` as controls.
3. Recorded operator selections, best-update counts, and final weights.
4. Kept objective evaluations under the same hard-budget contract.
5. Added parser/config tests for malformed adaptive parameters.

Completed reward-rule target:

1. Added a second adaptive reward rule based on relative improvement magnitude,
   with an explicit fallback when no improvement occurs.
2. Kept `ils_p2_block_default`, `alns_adaptive_default`,
   `alns_route_block_regret`, `alns_expensive_best`, `grasp_rcl2_lsp1`, and
   `memetic_p50_lp1` as controls.
3. Recorded the reward rule name, operator selections, best-update counts, and
   final weights.
4. Added parser/config tests for malformed reward-rule parameters.

Completed fallback-grid target:

1. Tested no-improvement fallback values `0.0`, `0.02`, and `0.05` for the
   relative-improvement adaptive ALNS reward rule.
2. Kept `ils_p2_block_default`, `alns_adaptive_default`,
   `alns_adaptive_relative`, `alns_route_block_regret`,
   `alns_expensive_best`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1` as controls.
3. Recorded risk-control parameters through the existing adaptive ALNS
   parameter signature and final weight fields.
4. Saved raw, by-instance, summary, and pairwise CSVs for the 17-instance
   non-Euclidean diagnostic.

Completed penalty-grid target:

1. Added an adaptive ALNS penalty rule triggered by non-improving candidate
   local optima above a configurable threshold against the current global best.
2. Added parser/config support for `adaptive_alns_penalty` and
   `adaptive_alns_penalty_threshold_percent`.
3. Recorded `adaptive_alns_penalty_counts` in raw, by-instance, and summary
   hard-budget CSVs.
4. Tested penalty values `0.10` and `0.20` with thresholds `0.0%` and `2.0%`.
5. Kept `ils_p2_block_default`, `alns_adaptive_default`,
   `alns_adaptive_relative`, `alns_relative_fallback_002`,
   `alns_route_block_regret`, `alns_expensive_best`, `grasp_rcl2_lsp1`, and
   `memetic_p50_lp1` as controls.

Completed segment-cost target:

1. Added fixed ALNS profiles `alns_segment_cost_best` and
   `alns_segment_cost_regret`.
2. The removal policy targets high-cost rental segments using segment travel
   cost plus return fee, then removes a small route block near the segment
   drop-off city.
3. Recorded operator counts as `segment_cost+block_best` and
   `segment_cost+regret` in hard-budget CSVs.
4. Saved smoke, 17-instance, and pairwise CSVs under
   `experiments/runs/ils_segment_cost_alns_*`, including
   `experiments/runs/ils_segment_cost_alns_v1_summary.csv` and
   `experiments/runs/ils_segment_cost_alns_v1_pairwise_summary.csv`.
5. The 17-instance diagnostic is negative against `ils_p2_block_default` and
   `alns_route_block_regret`; do not add `segment_cost` to the adaptive ALNS
   default pool as implemented.

Completed segment-rebuild DP target:

1. Added perturbation profile `alns_segment_rebuild_dp`.
2. The operator removes the cities traversed by one of the most expensive
   rental segments, rebuilds the tour by regret insertion, and reoptimizes cars
   and segment boundaries for that fixed route by DP.
3. Added internal perturbation accounting so fixed-route DP objective calls are
   counted inside the same hard `solution_cost_calls` budget used by ILS.
4. Recorded operator counts as `segment_rebuild+fixed_route_dp` in hard-budget
   CSVs.
5. Saved smoke, 17-instance, and pairwise CSVs under
   `experiments/runs/ils_segment_rebuild_dp_*`, including
   `experiments/runs/ils_segment_rebuild_dp_v1_summary.csv` and
   `experiments/runs/ils_segment_rebuild_dp_v1_pairwise_summary.csv`.
6. The 17-instance diagnostic is negative against `ils_p2_block_default` and
   `alns_route_block_regret`; do not tune this exact operator before specifying
   a materially different structural mechanism.

Next small implementation target:

1. The multi-seed return-set replication and GRASP versus ILS comparison have
   now been executed under Priority 3. Do not restart small ALNS tuning unless
   the next mechanism is materially different from segment-cost or
   segment-rebuild removal.
2. Keep `ils_p2_block_default`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1` as
   required controls.
3. Include `alns_route_block_regret`, `alns_relative_fallback_002`, and
   `alns_penalty_p020_t2` only as diagnostic ALNS comparators if the new
   mechanism is still ALNS-related. Include `ils_anneal_t2p5_d095_block` only
   if acceptance policy is directly under study.
4. Preserve hard `solution_cost_calls` budgets and exact-known non-Euclidean
   instances as the validation base.

Definition of done:

- operator preserves city permutation and return feasibility after repair;
- budget accounting is explicit;
- smoke and 17-instance comparisons include the existing ILS, GRASP, memetic,
  and fixed-pair controls;
- no Euclidean claims are made.

## Priority 2 - Annealed ILS Acceptance Completed Diagnostic

Research axis: metaheuristic.

Evidence basis:

- `ils_p2_nonworse_*` was slightly better than `improvement` at budget 1200 but
  not robust enough to select.
- `always` acceptance was strongly negative, so uncontrolled worsening moves
  are not useful.
- static `threshold_2p5` acceptance was also not robust on the full
  non-Euclidean protocol.
- `ils_anneal_t2p5_d095_block` improved budget-1200 mean gap in the 10-run
  confirmation, but did not improve budget-600 mean gap or exact-best instance
  count at budget 1200 against `ils_p2_block_default`.

Tested hypothesis:

Decaying or annealed worsening acceptance may improve diversification without
the damage seen under unconditional random-walk or static-threshold acceptance.

Completed target:

1. Added `acceptance=annealed` with an initial temperature percent and
   `acceptance_decay`.
2. Added parser support for
   `label:iterations:perturbation_strength:local_search_passes:greedy:2:default:annealed:temperature:decay[:perturbation_profile]`.
3. Added tests for mode aliases, decaying-temperature acceptance, malformed
   parser inputs, and hard-budget safety.
4. Ran a three-instance smoke, a five-run 17-instance tuning diagnostic, and a
   10-run 17-instance confirmation.
5. Recorded raw, by-instance, summary, and pairwise CSVs.
6. Kept outputs labeled as `diagnostic_evidence` or `new_heuristic_result`, not
   reproduction.

Key outputs:

- `docs/reproducibility/ils-annealed-acceptance-report.md`
- `experiments/runs/ils_annealed_acceptance_confirm_v1_runs.csv`
- `experiments/runs/ils_annealed_acceptance_confirm_v1_by_instance.csv`
- `experiments/runs/ils_annealed_acceptance_confirm_v1_summary.csv`
- `experiments/runs/ils_annealed_acceptance_confirm_v1_pairwise_runs.csv`
- `experiments/runs/ils_annealed_acceptance_confirm_v1_pairwise_by_instance.csv`
- `experiments/runs/ils_annealed_acceptance_confirm_v1_pairwise_summary.csv`

Primary runner and smoke instances:

- `scripts/run_hard_budget_sweep.py`
- `data/instances/noneuclidean/Mauritania10n.car`
- `data/instances/noneuclidean/Bolivia10n.car`
- `data/instances/noneuclidean/Angola12n.car`

Decision:

- keep `ils_p2_block_default` as the current hard-budget control;
- keep `ils_anneal_t2p5_d095_block` as a diagnostic candidate only;
- do not spend the next cycle on a larger annealing temperature grid unless
  acceptance policy itself becomes the research question.

Definition of done for this priority:

- acceptance semantics documented;
- parser rejects malformed parameters;
- tests cover acceptance normalization and budget safety;
- smoke output saved;
- full 17-instance confirmation saved;
- interpretation states that no baseline change is justified.

## Priority 3 - Return-Set Variation Configs and Heuristic Adaptation

Research axis: CaRS variation.

Evidence basis:

- `paper_odd`, `all`, and `start_only` exact smoke results behave
  monotonically on three small non-Euclidean instances.
- The configured smoke adds
  `experiments/protocols/return_set_variation_explicit_v1.json` with explicit
  return-city sets and writes
  `experiments/runs/return_set_variation_config_heuristic_smoke.csv`.
- The GRASP+VND heuristic smoke uses one fixed seed per instance/scenario and is
  labeled `new_variant_heuristic_result`.
- The multi-seed replication adds raw, by-instance, and summary outputs under
  `experiments/runs/return_set_variation_config_heuristic_r10_b600*` and is
  documented in
  `docs/reproducibility/return-set-variation-replication-report.md`.
- The paired GRASP+VND versus ILS comparison adds raw, by-instance, summary,
  paired-run, and paired-summary outputs under
  `experiments/runs/return_set_variation_grasp_ils_r10_b600*` and is documented
  in
  `docs/reproducibility/return-set-variation-heuristic-comparison-report.md`.
- The six-instance budget extension adds the same output families for budgets
  600 and 1200 under
  `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600*` and
  `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200*`; it is
  documented in
  `docs/reproducibility/return-set-variation-budget-extension-report.md`.
- The full 17-instance protocol uses
  `experiments/protocols/return_set_variation_dynamic_v1.json`, adds dynamic
  scenario rules for multi-size instance sets, and saves outputs under
  `experiments/runs/return_set_variation_grasp_ils_17inst_r10_b600*` and
  `experiments/runs/return_set_variation_grasp_ils_17inst_r10_b1200*`; it is
  documented in
  `docs/reproducibility/return-set-variation-full17-report.md`.
- The full17 statistical addendum uses
  `scripts/analyze_return_set_statistics.py` and writes
  `experiments/runs/return_set_variation_full17_statistical_summary.csv`; it is
  documented in
  `docs/reproducibility/return-set-variation-full17-statistics-report.md`.

Six-instance budget-extension outputs:

- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600_by_instance.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600_summary.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600_pairwise.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b600_pairwise_summary.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200_by_instance.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200_summary.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200_pairwise.csv`
- `experiments/runs/return_set_variation_grasp_ils_6inst_r10_b1200_pairwise_summary.csv`

Six-instance budget-extension instances:

- `data/instances/noneuclidean/Mauritania10n.car`
- `data/instances/noneuclidean/Colombia11n.car`
- `data/instances/noneuclidean/Angola12n.car`
- `data/instances/noneuclidean/Bolivia10n.car`
- `data/instances/noneuclidean/AfricaSul11n.car`
- `data/instances/noneuclidean/Niger12n.car`

Full 17-instance return-set outputs:

- `experiments/protocols/return_set_variation_dynamic_v1.json`
- `scripts/analyze_return_set_statistics.py`
- `experiments/runs/return_set_variation_grasp_ils_17inst_r10_b600.csv`
- `experiments/runs/return_set_variation_grasp_ils_17inst_r10_b600_by_instance.csv`
- `experiments/runs/return_set_variation_grasp_ils_17inst_r10_b600_summary.csv`
- `experiments/runs/return_set_variation_grasp_ils_17inst_r10_b600_pairwise.csv`
- `experiments/runs/return_set_variation_grasp_ils_17inst_r10_b600_pairwise_summary.csv`
- `experiments/runs/return_set_variation_grasp_ils_17inst_r10_b1200.csv`
- `experiments/runs/return_set_variation_grasp_ils_17inst_r10_b1200_by_instance.csv`
- `experiments/runs/return_set_variation_grasp_ils_17inst_r10_b1200_summary.csv`
- `experiments/runs/return_set_variation_grasp_ils_17inst_r10_b1200_pairwise.csv`
- `experiments/runs/return_set_variation_grasp_ils_17inst_r10_b1200_pairwise_summary.csv`
- `experiments/runs/return_set_variation_full17_statistical_summary.csv`

Hypothesis:

Arbitrary return-city sets can be studied cleanly if return-set definitions move
from hard-coded scenarios into explicit config files and if one heuristic is
adapted to read the modified instance semantics.

Completed implementation target:

1. Add a config format for explicit return-city sets.
2. Extend the smoke runner to load at least one config file.
3. Adapt one heuristic, preferably GRASP+VND or ILS, to run on the modified
   instance.
4. Compare each variation against `paper_odd` on the same instance and seed set.
5. Add deterministic by-instance and scenario summary outputs for multi-seed
   variant replications.
6. Extend the runner to execute repeated `--heuristic` values, including
   `--heuristic all` for GRASP+VND plus ILS.
7. Add deterministic paired heuristic comparison outputs for same
   instance/scenario/seed rows.
8. Run a six-instance, two-budget extension over exact-known non-Euclidean
   instances up to 12 cities.
9. Add dynamic return-set scenario rules so protocols spanning several instance
   sizes do not reuse fixed city lists incorrectly.
10. Run the full 17-instance, two-budget return-set protocol on exact-known
    non-Euclidean instances up to 14 cities.
11. Add paired statistical summaries with sign tests, Holm correction, and
    deterministic bootstrap intervals for the full 17-instance protocol.

Suggested baseline command:

```bash
python scripts/run_return_set_variation_smoke.py
```

Configured exact+heuristic command:

```bash
python scripts/run_return_set_variation_smoke.py \
  --scenario-config experiments/protocols/return_set_variation_explicit_v1.json \
  --heuristic grasp_vnd \
  --heuristic-runs 1 \
  --heuristic-budget 600 \
  --heuristic-iterations 10 \
  --output experiments/runs/return_set_variation_config_heuristic_smoke.csv
```

Multi-seed replication command:

```bash
python scripts/run_return_set_variation_smoke.py \
  --scenario-config experiments/protocols/return_set_variation_explicit_v1.json \
  --heuristic grasp_vnd \
  --heuristic-runs 10 \
  --heuristic-budget 600 \
  --heuristic-iterations 20 \
  --analysis-scope return_set_variation_r10_b600 \
  --output experiments/runs/return_set_variation_config_heuristic_r10_b600.csv \
  --instance-output experiments/runs/return_set_variation_config_heuristic_r10_b600_by_instance.csv \
  --summary-output experiments/runs/return_set_variation_config_heuristic_r10_b600_summary.csv
```

GRASP+VND versus ILS comparison command:

```bash
python scripts/run_return_set_variation_smoke.py \
  --scenario-config experiments/protocols/return_set_variation_explicit_v1.json \
  --heuristic all \
  --heuristic-runs 10 \
  --heuristic-budget 600 \
  --heuristic-iterations 20 \
  --heuristic-rcl-size 2 \
  --heuristic-local-search-passes 1 \
  --ils-iterations 100 \
  --ils-perturbation-strength 2 \
  --ils-local-search-passes 1 \
  --ils-initialization greedy \
  --ils-rcl-size 2 \
  --ils-neighborhood-profile default \
  --ils-acceptance improvement \
  --ils-perturbation-profile block_reinsert \
  --analysis-scope return_set_variation_grasp_ils_r10_b600 \
  --output experiments/runs/return_set_variation_grasp_ils_r10_b600.csv \
  --instance-output experiments/runs/return_set_variation_grasp_ils_r10_b600_by_instance.csv \
  --summary-output experiments/runs/return_set_variation_grasp_ils_r10_b600_summary.csv \
  --comparison-output experiments/runs/return_set_variation_grasp_ils_r10_b600_pairwise.csv \
  --comparison-summary-output experiments/runs/return_set_variation_grasp_ils_r10_b600_pairwise_summary.csv
```

Next small implementation target:

1. If continuing the return-set variation path, add per-instance diagnostic
   tables that identify where `start_only` differs structurally from the other
   return sets.
2. Alternatively, broaden asymmetric-travel evidence beyond the completed
   six-instance r10 b600/b1200 confirmation by adding non-targeted scenario
   generation or a larger non-Euclidean instance set before any stronger
   baseline statement.
3. Keep `paper_odd` in every config-backed run and include exact costs for all
   small instances before heuristic interpretation.

Definition of done:

- formal variant doc updated if semantics change;
- parser/config tests cover valid and invalid return sets;
- exact smoke remains monotonic on the previous three instances;
- heuristic output is labeled `new_variant_heuristic_result`.

## Priority 4 - Reproducibility Hygiene

Research axis: platform engineering.

Evidence basis:

- The workspace now has many generated reports and CSVs.
- Future sessions need a stable way to discover which artifacts are results,
  diagnostics, protocols, and hypotheses.

Small implementation target:

1. Keep `docs/reproducibility/reproducibility-artifact-index.md` current.
2. For each new experiment, follow
   `docs/reproducibility/experiment-metrics-contract.md` and its
   machine-readable protocol
   `experiments/protocols/experiment_metrics_contract_v1.json`.
3. Write raw, by-instance, summary, and pairwise CSVs when the design is
   stochastic or controlled.
4. Add a report with commands, evidence label, scope, limits, metric tables,
   and validation.
5. Update this roadmap when a decision changes.

Suggested validation commands:

```bash
python scripts/validate_reproducibility_hygiene.py
python scripts/validate_reproducibility_hygiene.py --include-csv
python -m unittest discover -s tests
cargo test --release
```

## Start-of-Session Checklist

Run this checklist before implementing a new CaRS algorithmic contribution:

1. Read `README.md`, `docs/theory/cars_variant.md`, and this roadmap.
   For platform status, also read
   `docs/reproducibility/research-platform-readiness-audit.md`.
   Run `python scripts/inspect_next_session_preflight.py` for the aggregated
   start-of-session view of platform readiness, queue priority, starter-record
   readiness, literature handoffs, next commands, and anti-claims.
   For a chosen metaheuristic candidate, add `--candidate-algorithm` and
   `--candidate-config` to emit exact-anchored smoke and pairwise command
   templates; the preflight still does not run experiments or promote results.
2. Inspect `git status --short`; do not revert unrelated user or prior-session
   changes, and list which files belong to the current cycle.
3. Identify the axis: metaheuristic, local search, or problem variation.
4. Choose one small hypothesis, one explicit failure mode, and one validation
   set.
   If the cycle is literature-motivated, inspect its cluster first with
   `python scripts/inspect_literature_traceability.py --cluster "<cluster>"`;
   this reports the gate, controls, queue binding, promotion boundary,
   method-matrix entries, and evidence limits without treating literature
   support as performance evidence.
   If literature benchmark details are needed, inspect the direct-source queue
   with `python scripts/inspect_direct_benchmark_extraction.py --list` or a
   priority filter; this is an extraction task list, not extracted benchmark
   evidence.
   Before refreshing the cycle record, inspect the research hypothesis registry
   with `python scripts/inspect_research_hypotheses.py --list`, or narrow it by
   `--axis`, `--queued-cycle`, `--cluster`, or `--candidate-id`. Record one
   explicit `candidate_id` from
   `docs/reproducibility/research-hypothesis-registry.md`; registry rows use
   `work_units_kind=research_hypothesis_rows`, are backed by
   `experiments/protocols/research_hypothesis_registry_v1.json`, and remain
   `hypothesis` until local outputs, analysis, tests, and a report exist.
5. Create or update a research-cycle record with
   `scripts/create_research_cycle_record.py` or start from
   `docs/reproducibility/research-cycle-record-template.md`; its
   machine-readable contract is
   `experiments/protocols/research_cycle_record_template_v1.json`.
   Starter records already exist for the immediate candidate cycles:
   `docs/reproducibility/research-cycle-next-metaheuristic-experiment.md`,
   `docs/reproducibility/research-cycle-local-search-move-ablation-next.md`,
   and `docs/reproducibility/research-cycle-next-formal-variation.md`.
   The machine-readable queue that orders these starters is
   `experiments/protocols/research_cycle_queue_v1.json`.
   Inspect the next queued cycle with
   `python scripts/inspect_research_cycle_queue.py --next`. The inspector now
   prints both global controls from `control_registry.heuristic_controls` and
   variation-limited entries from `control_registry.scoped_variant_comparators`,
   including the hard-budget runner arguments for each global control and the
   queue no-skip gates that must remain visible before implementation. For
   queued local-search and problem-variation cycles, it also prints the
   `orientation_contract`: first artifact, smoke instances, control policy,
   seed/budget policy, exact-reference policy, evidence-label policy when
   applicable, and planned CSV paths.
   When a concrete candidate label exists, add `--candidate-algorithm` and
   `--candidate-config` to emit exact-anchored smoke and pairwise command
   templates from the queue `execution_template` without retyping the control
   set, smoke instances, seed base, exact source, or output paths.
   Generated research-cycle records derive current control defaults from
   `experiments/baselines/baseline_manifest.json` and include separate fields for
   `global_control_registry`, `scoped_variant_comparators`, and
   `scoped_comparator_use_policy`. When the requested cycle label matches a
   queued cycle, the generator also inherits the queue `execution_template`
   smoke instances, seed base, budget, exact source, and planned CSV outputs,
   or the queue `orientation_contract` for cycles that are intentionally
   theory-first or move-definition-first.
6. Choose comparison controls from the baseline manifest:
   `experiments/baselines/baseline_manifest.json`. Use
   `control_registry.heuristic_controls` for global local-benchmark
   metaheuristic controls, and use `control_registry.scoped_variant_comparators`
   only when the next cycle matches that variation scope. The current scoped
   entry is `asymmetric_travel_grasp_vnd_r10_b600_b1200`; it is not a global
   CaRS baseline. For global controls, reuse the manifest's `runner_config_flag`
   and `runner_config` fields rather than retyping control labels by hand.
7. Add tests before or with the implementation.
8. Run the smallest smoke first.
9. Keep exact references enabled where feasible, especially on exact-known
   non-Euclidean instances.
10. Record seeds, budget, scenario config, and output paths.
11. Apply the minimum experiment metrics contract in
   `docs/reproducibility/experiment-metrics-contract.md`, backed by
   `experiments/protocols/experiment_metrics_contract_v1.json`: report best,
   mean, standard deviation, median, average time, time-to-best or unavailable
   reason, best-solution frequency, exact gap when enabled, evaluations,
   instance-class behavior, and paired/statistical comparisons when enough
   paired rows exist.
12. Run the research-cycle execution-readiness preflight before treating a
    record as executable:
    `python scripts/check_research_cycle_readiness.py <record>`. Starter
    records are expected to fail until placeholders, candidate labels, exact
    commands, seeds, budgets, and output paths are filled.
13. Save raw, by-instance, summary, and pairwise outputs when stochastic, then
   write an interpretation report.
14. Update the roadmap and artifact index when a decision or artifact set
    changes.
15. Run focused tests and the full Python suite.
16. Run Rust tests when Rust code, parser semantics, or exact-baseline claims
    are touched.
17. Keep Euclidean results diagnostic or local-semantics-only; use
    paper-equivalent Euclidean claims only if primary evidence establishes the
    conversion semantics.
18. For generic metaheuristic changes, follow
    `docs/reproducibility/metaheuristic-experiment-gate.md`.
19. For city-car availability GRASP construction changes, follow
    `docs/reproducibility/city-car-availability-grasp-construction-gate.md`.
20. Run `python scripts/validate_reproducibility_hygiene.py` after modifying
    protocols, reports, README, artifact index, or this roadmap; it includes
    execution/gate protocol-contract validation, repeated-run seed policy and
    structured result-output declarations, roadmap evidence-anchor validation,
    artifact-index coverage for reports, protocol JSON, Python source modules,
    Python scripts, Python test files, and a calibrated Markdown forbidden-claim
    scanner.
21. Run `python scripts/validate_reproducibility_hygiene.py --include-csv`
    after generating major hard-budget, variation, pairwise, or segment
    diagnostic CSVs; it checks recognized schemas, lightweight value domains,
    conservative numeric consistency, sibling-source lineage, and aggregate
    plus direct count, segment-diagnostic, and selected continuous-metric
    checks, not statistical interpretation.

## Anti-Claims

Do not write or imply these claims from the current evidence:

- Euclidean reproduction is complete.
- Local Euclidean costs below the paper values are better solutions to the same
  paper instances.
- `non_worsening` ILS is a selected baseline.
- `always` ILS acceptance is a useful diversification strategy.
- static `threshold` ILS acceptance is a selected baseline.
- `alns_light` is a selected baseline.
- positive no-improvement fallback ALNS is a selected baseline.
- adaptive ALNS penalty variants are selected baselines.
- annealed ILS acceptance is a selected baseline.
- segment-cost ALNS removal is a selected baseline.
- the one-seed return-set GRASP+VND smoke is a competitive benchmark.
- the return-set GRASP vs ILS comparison selects a universal variant heuristic.
- the six-instance return-set budget extension proves behavior on all
  non-Euclidean instances.
- the full 17-instance return-set protocol resolves historical Euclidean
  comparability or selects a universal heuristic for every possible return-set
  variant.
- `block_reinsert` resolves the Euclidean historical-comparability limitation.
- `block_reinsert` establishes global algorithmic dominance beyond the local
  exact-known non-Euclidean protocol.
- Current GRASP+VND results establish global algorithmic dominance.
- New city-car availability GRASP construction profiles can skip the
  three-instance smoke, segment diagnostics, or six-instance exact-anchored
  confirmation gate.

## Minimal Evidence Required to Change Baselines

A new heuristic should replace the current control only after:

- 17 exact-known non-Euclidean instances are included;
- budgets 600 and 1200 are both tested, or a documented stronger budget protocol
  replaces them;
- at least 10 fixed-seed runs per instance are saved;
- pairwise comparisons against `grasp_rcl2_lsp1` are generated;
- exact-match frequency, mean gap, median gap, and paired win counts support the
  change;
- the report states limitations and keeps Euclidean rows excluded or diagnostic.
