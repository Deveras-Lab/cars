# Current Results Technical Audit

Date: 2026-06-12

## Scope

This audit consolidates the current local CaRS result artifacts across
reproduction, heuristic research, local-search diagnostics, problem variations,
and reproducibility infrastructure. It is an analysis of existing artifacts. It
does not add a new benchmark, run a new experiment, or change parser,
evaluator, exact-solver, Rust, or heuristic semantics.

Current framing: active experiments belong to an original CaRS benchmark and
research platform inspired by SBPO 2025. Historical reproduction artifacts are
audit evidence; they do not establish equivalence to the original GLPK
environment or to the original Euclidean `EUC_2D`/`VECTOR` generation
semantics.

The pre-audit workspace state was large and intentionally dirty:

- 9 modified tracked paths and 545 untracked paths in `git status --short`;
- 408 CSV files under `experiments/runs/`;
- 141 summary CSVs and 64 pairwise-summary CSVs under `experiments/runs/`;
- newest result families by timestamp:
  `asymmetric_travel_smoke`, `local_search_segment_split_smoke`, and
  `ils_return_cost_alns_smoke`.

Evidence classes follow the local vocabulary enforced by the hygiene validator:
`validated_reproduction`, `diagnostic_evidence`, `new_heuristic_result`,
`new_variant_model_scaffold`, `new_variant_exact_result`,
`new_variant_heuristic_support`,
`new_variant_heuristic_result`,
`new_variant_heuristic_result_without_exact_reference`, and `hypothesis`.

## Current Claim Boundary

The primary scientific track remains non-Euclidean explicit-matrix CaRS. The
Rust exact subset and local Python/Rust evaluator path support anchored
compatibility/validation claims only on checked non-Euclidean exact-known
subsets.

Euclidean `EUC_2D` and `VECTOR` rows remain diagnostic-only. Local Euclidean
costs below paper values still indicate unresolved conversion semantics, not an
improvement on the same paper instances.

New variant outputs are not SBPO 2025 reproduction evidence. The return-set,
city-car availability, and asymmetric-travel artifacts should be read as local
research-extension evidence with their own protocols and claim limits.

Full29 city-car availability runs with `--skip-exact` are cost-only heuristic
extensions. Their exact-reference and exact-gap fields are blank by design and
must stay out of exact-gap summaries.

## Reproduction and Controls

The baseline manifest keeps four important anchors:

| Artifact | Current reading |
| --- | --- |
| `rust_exact_noneuclidean_upto14` | 17 non-Euclidean exact rows, all OK; strong explicit-matrix validation evidence for checked small cases. |
| `rust_exact_euclidean_upto14` | 17 Euclidean rows, all diagnostic because EUC_2D/VECTOR conversion remains unresolved. |
| Python/Rust reduced memetic comparisons | Useful local comparators, not the unavailable original SBPO implementation. |
| Paper tables | Extracted reference values for comparison, with non-Euclidean and Euclidean tracks kept separate. |

The current hard-budget heuristic control is `ils_p2_block_default`, promoted
by the ILS block-reinsert confirmation on 17 exact-known non-Euclidean
instances, budgets 600 and 1200, and 10 fixed-seed runs per
instance/configuration/budget.

Key confirmation metrics:

| Budget | Config | Mean gap | Median gap | Exact-best instances | Run exact matches |
| ---: | --- | ---: | ---: | ---: | ---: |
| 600 | `ils_p2_block_default` | 5.338782% | 2.398664% | 8/17 | 21/170 |
| 600 | `grasp_rcl2_lsp1` | 14.662649% | 8.092567% | 7/17 | 20/170 |
| 600 | `memetic_p50_lp1` | 20.108650% | 14.278814% | 1/17 | 1/170 |
| 1200 | `ils_p2_block_default` | 3.919104% | 1.159969% | 11/17 | 44/170 |
| 1200 | `grasp_rcl2_lsp1` | 8.729245% | 1.911556% | 11/17 | 33/170 |
| 1200 | `memetic_p50_lp1` | 16.397883% | 8.836299% | 1/17 | 1/170 |

`grasp_rcl2_lsp1` remains the historical GRASP+VND control. `memetic_p50_lp1`
remains a local comparator and should not be described as the original paper
implementation.

## Heuristic Research Reading

The strongest current heuristic conclusion is not broad algorithmic dominance.
It is narrower: under the current hard `solution_cost_calls` budget policy and
exact-known non-Euclidean track, `ils_p2_block_default` is the control to beat.

GRASP parameter changes did not justify a control change. The GRASP variant
equal-budget summaries show `grasp_rcl2_lsp1` remains better than the tested
`rcl2_lsp2` and `rcl3_lsp1` variants by mean and median exact gap.

Many ILS/ALNS-style diagnostics remain useful engineering evidence but do not
promote. The roadmap currently rejects promotion for ALNS-light, fixed-pair
ALNS, adaptive ALNS variants, penalty variants, annealed acceptance,
segment-cost ALNS, segment-rebuild DP, and return-cost ALNS. This is
scientifically healthy: the workspace has recorded negative and mixed results
instead of quietly discarding them.

The latest ILS return-cost ALNS smoke is feasible and budget-accounted, but it
does not beat the current ILS control:

| Config | Instances | Run exact matches | Mean gap | Median gap |
| --- | ---: | ---: | ---: | ---: |
| `ils_p2_block_default` | 3 | 3/9 | 0.272221% | 0.156495% |
| `ils_return_cost_regret` | 3 | 4/9 | 1.313217% | 0.745156% |
| `grasp_rcl2_lsp1` | 3 | 4/9 | 6.813028% | 0.745156% |
| `memetic_p50_lp1` | 3 | 0/9 | 5.943722% | 3.129657% |

Pairwise evidence for `ils_return_cost_regret` is negative against
`ils_p2_block_default`: 2 wins, 4 losses, 3 ties, and +1.040995 percentage
points mean gap delta for the candidate. It should remain diagnostic-only and
only be reused inside a mixed policy with an explicit fallback or component
ablation.

## Local-Search Reading

The local-search library is ready for focused move ablations, but current smoke
results reinforce that isolated move success on an initial solution is not the
same as integrated metaheuristic value.

The newest local-search result family, `segment_split_reassign`, validates a
new deterministic segment/car move. It respects return-city feasibility and
pickup availability, and it improves the sequential initial solution on all
three smoke instances. It still performs worse than existing controls in the
isolated smoke:

| Config | Improved instances | Mean improvement | Mean gap to exact | Over-budget runs |
| --- | ---: | ---: | ---: | ---: |
| `segment_split_reassign` | 3/3 | 782.000000 | 107.359422% | 0 |
| `segment_reassign` | 2/3 | 924.666667 | 86.428530% | 0 |
| `default_combo` | 3/3 | 928.333333 | 85.841095% | 0 |
| `fixed_route_reopt` | 3/3 | 1177.333333 | 45.898692% | 0 |

Pairwise rows compare `segment_split_reassign` as the first configuration:

| Pair | First better | Second better | Ties | Mean gap delta |
| --- | ---: | ---: | ---: | ---: |
| `split_vs_segment` | 1/3 | 2/3 | 0/3 | +20.930892 pp |
| `split_vs_default` | 1/3 | 2/3 | 0/3 | +21.518327 pp |

Positive deltas are worse for the new move. The correct decision is to keep
`segment_split_reassign` diagnostic-only unless a later move-ordering or
combined car-move ablation isolates a positive contribution.

## Return-Set Variation

The arbitrary return-city-set track has the strongest current variant-level
statistical story. The full 17-instance non-Euclidean protocol and statistical
addendum support scenario-specific interpretation:

| Budget | Scenario group | Supported direction |
| ---: | --- | --- |
| 600 and 1200 | `all`, `odd_plus_city_2`, `odd_without_last`, `paper_odd` | ILS has lower mean gap. |
| 600 and 1200 | `start_only` | GRASP+VND has lower mean gap. |

The addendum uses exact two-sided sign tests, Holm correction across 10
budget-scenario tests, and deterministic percentile bootstrap intervals for
mean paired gap delta. All intervals agree with the descriptive direction.

This supports scenario-specific future reporting. It does not justify a
universal heuristic baseline for every return-set scenario.

## City-Car Availability Variation

The city-car availability variation is an active, well-instrumented research
extension. The evaluator, exact DP, fixed-route reoptimization, helper APIs,
local-search repair, and primary GRASP/ILS paths support explicit pickup
availability while preserving SBPO-compatible defaults.

The completed b600/b1200 paired exact-anchored protocol supports a
scenario-specific reading: ILS is generally stronger by mean gap in most
availability scenarios, while GRASP+VND remains strongest on
`paper_odd_primary_only`.

The full29 heuristic-only extension broadens cost-only evidence to all 29
non-Euclidean rows but intentionally skips exact references. At budget 2400:

| Scenario | Lower mean cost |
| --- | --- |
| `all` | ILS |
| `city_1_primary_only` | ILS |
| `even_primary_only` | GRASP+VND |
| `last_city_primary_only` | GRASP+VND |
| `paper_odd_primary_only` | GRASP+VND |

The b1200 to b2400 comparison shows budget-sensitive search dynamics:
`even_primary_only` and `last_city_primary_only` favor ILS by mean cost at
b1200 but favor GRASP+VND at b2400. The exact-anchored b2400 follow-up supports
the `last_city_primary_only` reversal more cleanly than the
`even_primary_only` reversal.

Recent GRASP construction diagnostics should not be promoted. Pickup-lookahead
and segment-boundary profiles are supported as runner labels and diagnostics,
but their smoke/confirmation evidence is mixed or negative.

## Asymmetric Travel-Cost Variation

The asymmetric-travel track is now formalized as a low-risk variant where
directed travel costs are supplied by scenario config over parsed
non-Euclidean instances. The first exact-DP smoke validates scenario loading,
directed evaluator use, exact witness output, and CSV plumbing.

Smoke summary:

| Scenario | Instances | Mean exact cost | Mean delta vs base | Max delta vs base |
| --- | ---: | ---: | ---: | ---: |
| `paper_matrix` | 3 | 640.666667 | 0.000000 | 0.000000 |
| `penalize_car1_city2_to_city1` | 3 | 640.666667 | 0.000000 | 0.000000 |
| `penalize_first_witness_arcs` | 3 | 642.333333 | 1.666667 | 3.000000 |

The targeted witness-arc scenario changes exact optima on two of three smoke
instances, but it was selected after inspecting exact witnesses. It is a
diagnostic stress scenario, not an unbiased sample of directed-cost variants.

Later asymmetric-travel reports add scoped heuristic evidence for the same
variant. The current strongest asymmetric-travel evidence is the six-instance,
10-seed, b600/b1200 confirmation in
`docs/reproducibility/asymmetric-travel-confirm-r10-b600-b1200-report.md`,
with exact DP anchors on non-Euclidean instances up to 14 cities and paired
GRASP+VND-vs-ILS summaries. This supports a scoped asymmetric-travel comparator
for that variation only. It is not a global CaRS baseline, not SBPO 2025
reproduction, and not Euclidean evidence.

## Infrastructure and Hygiene

The platform is ready for incremental non-Euclidean research cycles, not broad
closure. The active gate system is a strength:

- metaheuristic experiment gate before new baseline promotion;
- local-search move ablation gate before integrating new moves;
- problem-variation formalization gate before coding new variants;
- research-cycle records and queue for repeatable handoff;
- baseline manifest to keep controls and anti-claims synchronized;
- hygiene validator for protocol JSON, artifact index coverage, evidence
  labels, result CSV schemas, and selected aggregate recomputations.

The final hygiene validation after adding this audit and updating the artifact
index was:

```text
python scripts/validate_reproducibility_hygiene.py --include-csv --json
status: ok
error_count: 0
checked_protocols: 22
checked_protocol_contracts: 18
checked_result_csvs: 175
checked_markdown_files: 100
checked_artifact_index_paths: 196
```

The current practical risk is workspace management, not missing analysis
machinery. There are hundreds of untracked generated artifacts. Future cycles
should list cycle-owned paths, package or commit them intentionally, and avoid
mixing unrelated experimental outputs in one closure step.

## Recommended Next Actions

1. Treat `ils_p2_block_default` as the current non-Euclidean hard-budget
   heuristic control.
2. Keep `grasp_rcl2_lsp1` and `memetic_p50_lp1` in comparison tables as the
   historical GRASP+VND control and local memetic comparator.
3. Start the next generic metaheuristic experiment from
   `docs/reproducibility/metaheuristic-experiment-gate.md` and include the
   required controls in the same run set.
4. Keep `segment_split_reassign` and `ils_return_cost_regret` diagnostic-only
   unless a later component ablation demonstrates a positive isolated
   contribution.
5. For return-set studies, report scenario-specific results instead of a single
   universal winner.
6. For city-car availability, separate exact-anchored six-instance evidence
   from full29 cost-only evidence.
7. For asymmetric travel, treat the r10 b600/b1200 confirmation as scoped
   variant evidence and preserve exact anchors before any broader scenario or
   instance expansion.
8. Run the hygiene validator with `--include-csv` after adding or updating any
   report, protocol, result CSV, or artifact-index entry.

## Anti-Claims

Do not claim:

- Euclidean reproduction has been resolved;
- local Euclidean costs below paper values are improvements on the same paper
  instances;
- full29 heuristic-only city-car availability evidence contains exact-gap
  information;
- a diagnostic local-search or ALNS smoke is a promoted control;
- a new variant result reproduces the SBPO 2025 paper;
- the local memetic implementation is the unavailable original SBPO 2025
  implementation.
