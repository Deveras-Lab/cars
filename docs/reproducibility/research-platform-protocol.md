# CaRS Research Platform Protocol

Date: 2026-06-12

## Purpose

This document turns the reproduction audit workspace into a working protocol
for an original CaRS benchmark and new CaRS algorithm research inspired by SBPO
2025. It does not claim new algorithmic results. It defines how future
local-search moves, metaheuristics, and problem variants should be introduced
without weakening the existing audit trail.

The operational handoff for choosing the next concrete session task is
`docs/reproducibility/next-session-roadmap.md`. Update that roadmap whenever a
new experiment changes the current baseline, follow-up priority, or evidence
boundary.

## Evidence Classes

Use these labels in experiment reports and result tables:

- `paper_claim`: value or statement extracted from the SBPO 2025 paper.
- `validated_compatibility`: active label for local benchmark results supported
  by parser, evaluator, tests, and exact checks on the same local semantics.
  Use this for non-Euclidean compatibility anchors in new reports.
- `validated_reproduction`: legacy label retained for historical audit
  artifacts only. Do not use it in new experiment outputs unless the report
  explicitly states that it means local compatibility rather than original
  GLPK or Euclidean-environment equivalence.
- `diagnostic_evidence`: result that exposes a mismatch or open issue.
- `new_heuristic_result`: result from a new algorithm implemented in this
  workspace.
- `hypothesis`: plausible explanation or design rationale not yet validated.

The non-Euclidean explicit-matrix track is the primary validation track. The
Euclidean `EUC_2D`/`VECTOR` track remains diagnostic until the original
conversion formula, generator, GLPK files, or author confirmation is available.
Local GLPK 5.0 and DP outputs are internal benchmark references; they are not
the unavailable original GLPK model or solver environment.

## Baseline Manifest

Generate the canonical baseline index with:

```bash
python scripts/build_baseline_manifest.py
```

Default output:

```text
experiments/baselines/baseline_manifest.json
```

The manifest indexes:

- extracted paper benchmark tables;
- Rust exact DP artifacts up to 14 cities;
- reduced Python and Rust memetic comparisons;
- the current heuristic control registry for new metaheuristic cycles:
  `ils_p2_block_default`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1`;
- the current scientific status of Euclidean and non-Euclidean tracks;
- a recommended first validation set for new algorithm work.

Use this manifest as the first source for choosing baselines in new experiment
reports. It is an index of existing artifacts and current control roles, not a
replacement for raw CSVs.

## Minimum Experiment Contract

Every new algorithm or move library cycle must specify:

- research axis: metaheuristic, local search, or CaRS variation;
- hypothesis and expected failure mode;
- solution representation and whether it changes the existing one;
- construction, perturbation, repair, and local-search operators;
- exact input instances and instance class;
- baseline artifacts used for comparison;
- fixed seed protocol;
- stopping criteria;
- raw output format and output path;
- metrics: best, mean, standard deviation, median, mean time, time-to-best or
  unavailable reason, frequency of best, gap against exact or best available
  baseline when enabled, objective evaluations, instance-class behavior, and
  paired/statistical comparisons when enough paired rows exist;
- interpretation limits, especially for Euclidean rows.

Use `docs/reproducibility/research-cycle-record-template.md` as the fillable
record for these fields before implementation. The companion machine-readable
contract is `experiments/protocols/research_cycle_record_template_v1.json`.
The canonical metric schema for new result tables and reports is
`docs/reproducibility/experiment-metrics-contract.md`, with machine-readable
policy in `experiments/protocols/experiment_metrics_contract_v1.json`.

## First Research Cycle

The lowest-risk first extension is a local-search library followed by ILS or
GRASP+VND:

1. Implement isolated route and segment moves with unit tests.
2. Validate each move on toy instances and small non-Euclidean instances with
   known exact costs.
3. Run a fixed-seed smoke benchmark on the recommended non-Euclidean validation
   set from the baseline manifest.
4. Compare against Rust exact DP where available and the current reduced
   memetic baseline.
5. Document whether each improvement is a new heuristic contribution,
   validation evidence, or diagnostic evidence.

Recommended initial moves:

- segment car replacement;
- single-city swap;
- 2-opt with repair;
- relocate one city with repair;
- fixed-route car/segment reoptimization as an intensification step.

The current public Python local-search scaffold provides deterministic
first-improvement search over segment reassignment, swap, 2-opt, relocate, and
optional single-edge car reassignment. Run the smoke experiment with:

```bash
python scripts/run_local_search_smoke.py
```

Default output:

```text
experiments/runs/local_search_smoke.csv
```

This smoke run is a sanity check for the research platform, not a competitive
algorithmic result. Treat rows as `new_heuristic_result` only after adding a
formal experiment configuration, repeated runs when stochastic components are
introduced, and comparison against the baseline manifest.

Run deterministic neighborhood ablation with:

```bash
python scripts/run_local_search_ablation.py
```

Default outputs:

```text
experiments/runs/local_search_ablation.csv
experiments/runs/local_search_ablation_summary.csv
```

Use this ablation to decide which route, car, and segment neighborhoods deserve
priority in ILS or GRASP+VND. It is still a smoke-scale analysis, not a final
statistical study.

Run exact fixed-route car/segment reoptimization with:

```bash
python scripts/run_fixed_route_reopt_smoke.py
```

Default output:

```text
experiments/runs/fixed_route_reopt_smoke.csv
```

This operator preserves the cyclic route but optimizes car assignments and
segment boundaries by dynamic programming. It is an intensification component
for local search and metaheuristics, not a full-route exact solver.

The first alternative metaheuristic scaffold is an improvement-only ILS. It uses
random repaired starts, random route/car/segment perturbations, and the public
local-search module as intensification:

```bash
python scripts/run_ils_smoke.py
```

Default outputs:

```text
experiments/runs/ils_smoke_runs.csv
experiments/runs/ils_smoke_summary.csv
```

This ILS run is a smoke experiment for reproducibility plumbing and metric
generation. It becomes a research result only after parameter review, ablation,
and a larger fixed-seed protocol.

The second alternative metaheuristic scaffold is GRASP+VND. It uses
greedy-randomized route construction, exact fixed-route car reoptimization, and
VND over route moves plus fixed-route reoptimization:

```bash
python scripts/run_grasp_vnd_smoke.py
```

Default outputs:

```text
experiments/runs/grasp_vnd_smoke_runs.csv
experiments/runs/grasp_vnd_smoke_summary.csv
```

This run is a smoke experiment for construction and VND plumbing. Treat it as a
candidate research path until larger repeated experiments and ablations are
available.

Run the first GRASP+VND candidate protocol on exact-known non-Euclidean
instances up to 14 cities with:

```bash
python scripts/run_grasp_vnd_candidate.py
```

Default outputs:

```text
experiments/runs/grasp_vnd_candidate_noneuclidean_upto14_runs.csv
experiments/runs/grasp_vnd_candidate_noneuclidean_upto14_summary.csv
```

This protocol uses 10 runs per instance, 20 GRASP constructions per run, and
the Rust exact-DP artifact as the reference. Treat the output as
`new_heuristic_result` under `candidate_experiment` scope.

Run the strengthened GRASP+VND candidate protocol with 40 constructions per run
using:

```bash
python scripts/run_grasp_vnd_candidate.py \
  --iterations 40 \
  --rcl-size 3 \
  --local-search-passes 1 \
  --runs 10 \
  --protocol-label grasp_vnd_candidate_i40_noneuclidean_upto14 \
  --output experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_runs.csv \
  --summary-output experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_summary.csv
```

Default reference and instance filtering remain the same: non-Euclidean rows
with Rust exact-DP values up to 14 cities. This is the current strongest
candidate protocol on the validated small-instance track.

Compare GRASP+VND `i40` against the available reduced memetic baselines with:

```bash
python scripts/compare_grasp_i40_memetic.py
```

Default outputs:

```text
experiments/runs/grasp_i40_vs_memetic_exact_noneuclidean.csv
experiments/runs/grasp_i40_vs_memetic_exact_noneuclidean_summary.csv
```

This comparison is paired by instance, but not by equal computational budget.
Treat it as `paired_baseline_comparison` evidence, not a statistical
superiority test.

Generate a fresh run-level Python memetic baseline on the same exact-known
non-Euclidean subset with:

```bash
python scripts/run_memetic_exact_subset.py
```

Default outputs:

```text
experiments/runs/memetic_p50_i10_r10_exact_noneuclidean_runs.csv
experiments/runs/memetic_p50_i10_r10_exact_noneuclidean_summary.csv
```

This baseline uses 10 runs per instance, population 50, and 10 iterations. It
is a local `baseline_reference`, not a reproduction of the unavailable original
paper implementation.

Compare GRASP+VND `i40` against this run-level memetic baseline with:

```bash
python scripts/compare_grasp_i40_memetic_r10.py
```

Default outputs:

```text
experiments/runs/grasp_i40_vs_memetic_r10_exact_noneuclidean.csv
experiments/runs/grasp_i40_vs_memetic_r10_exact_noneuclidean_summary.csv
```

This comparison has matched run counts but not matched computational work.
Treat it as `run_level_baseline_comparison` evidence and keep the budget note
`same_run_count_not_equal_work_budget` in derived tables.

Smoke-test objective-evaluation budget instrumentation with:

```bash
python scripts/run_evaluation_budget_smoke.py
```

Default output:

```text
experiments/runs/evaluation_budget_smoke.csv
```

The common work metric is `work_units_kind=solution_cost_calls`. It counts
complete objective-function evaluations in the Python research platform and is
`diagnostic_evidence` under `budget_instrumentation_smoke` scope. It does not
count every direct edge-cost probe or DP transition, so it is a budget
normalization aid, not a complete CPU-work model. Regenerate historical
candidate and baseline CSVs before using `evaluations` for budget-normalized
claims.

Run a small budget-calibration grid with:

```bash
python scripts/run_budget_calibration_grid.py
```

Default outputs:

```text
experiments/runs/budget_calibration_grid.csv
experiments/runs/budget_calibration_grid_summary.csv
```

This grid is `diagnostic_evidence` under `budget_calibration_grid` scope. Use it
to select parameter settings with similar `solution_cost_calls` before running
a larger paired pilot. Do not treat the default grid as a competitive
comparison; it uses only three 10-city non-Euclidean instances and two runs per
configuration.

Run the first approximate-budget paired pilot with:

```bash
python scripts/run_approx_budget_pilot.py
```

Default outputs:

```text
experiments/runs/approx_budget_pilot_runs.csv
experiments/runs/approx_budget_pilot_paired.csv
experiments/runs/approx_budget_pilot_summary.csv
```

This pilot uses the closest mean-evaluation pair from the calibration grid, but
the full 17-instance subset still shows different observed work. Treat it as
`diagnostic_evidence` under `approx_budget_pilot` scope. It is not a final
equal-budget comparison.

Run the first hard-budget pilot with:

```bash
python scripts/run_hard_budget_pilot.py
```

Default outputs:

```text
experiments/runs/hard_budget_pilot_runs.csv
experiments/runs/hard_budget_pilot_paired.csv
experiments/runs/hard_budget_pilot_summary.csv
```

This pilot enforces the same `max_evaluations` value for both algorithms. It is
still `diagnostic_evidence`, because only one budget level and one configuration
per algorithm are tested, but unlike the approximate pilot it should have zero
over-budget runs.

Run a multi-budget hard-budget sweep with:

```bash
python scripts/run_hard_budget_sweep.py
```

Default outputs:

```text
experiments/runs/hard_budget_sweep_runs.csv
experiments/runs/hard_budget_sweep_by_instance.csv
experiments/runs/hard_budget_sweep_summary.csv
```

The default sweep uses budgets 300, 600, and 1200 `solution_cost_calls` on the
17 exact-known non-Euclidean instances, with one GRASP+VND configuration and
two memetic population settings. Treat it as `diagnostic_evidence` under
`hard_budget_sweep` scope. It is appropriate for selecting a narrower
equal-budget protocol with more replications, not for declaring final
algorithmic superiority.

Build the next proposed equal-budget replication protocol from the sweep with:

```bash
python scripts/build_next_equal_budget_protocol.py
```

Default outputs:

```text
experiments/runs/hard_budget_sweep_decision_table.csv
experiments/protocols/equal_budget_replication_v1.json
docs/reproducibility/equal-budget-replication-protocol.md
```

This step is a decision artifact. It keeps `hypothesis` as the evidence label
for the protocol itself, uses the hard-budget sweep as `diagnostic_evidence`,
and only assigns `new_heuristic_result` to the future run after the recommended
command is actually executed and validated.

The first executed equal-budget replication protocol is:

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label equal_budget_replication_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope equal_budget_replication \
  --budget-note hard_solution_cost_call_equal_budget_replication \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --memetic-config memetic_p20_lp1:20:100:1 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/equal_budget_replication_v1_runs.csv \
  --instance-output experiments/runs/equal_budget_replication_v1_by_instance.csv \
  --summary-output experiments/runs/equal_budget_replication_v1_summary.csv
```

Default outputs:

```text
experiments/runs/equal_budget_replication_v1_runs.csv
experiments/runs/equal_budget_replication_v1_by_instance.csv
experiments/runs/equal_budget_replication_v1_summary.csv
```

This run is `new_heuristic_result` evidence under `equal_budget_replication`
scope on the non-Euclidean exact-known track. It is still not a final tuned
benchmark and does not alter the unresolved Euclidean status.

Analyze the equal-budget replication pairwise with:

```bash
python scripts/analyze_equal_budget_replication.py
```

Default outputs:

```text
experiments/runs/equal_budget_replication_v1_pairwise_runs.csv
experiments/runs/equal_budget_replication_v1_pairwise_by_instance.csv
experiments/runs/equal_budget_replication_v1_pairwise_summary.csv
```

This analysis pairs runs by budget, instance, run index, and seed. It includes
descriptive exact sign tests over non-tied pairs, but these p-values are
evidence for the finite local experiment only; they are not proof of general
algorithmic dominance.

Run the first equal-budget GRASP+VND variant protocol with:

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label grasp_variant_equal_budget_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope equal_budget_grasp_variant \
  --budget-note hard_solution_cost_call_grasp_variant \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --grasp-config grasp_rcl3_lsp1:100:3:1 \
  --grasp-config grasp_rcl2_lsp2:100:2:2 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/grasp_variant_equal_budget_v1_runs.csv \
  --instance-output experiments/runs/grasp_variant_equal_budget_v1_by_instance.csv \
  --summary-output experiments/runs/grasp_variant_equal_budget_v1_summary.csv
```

Default outputs:

```text
experiments/runs/grasp_variant_equal_budget_v1_runs.csv
experiments/runs/grasp_variant_equal_budget_v1_by_instance.csv
experiments/runs/grasp_variant_equal_budget_v1_summary.csv
```

This protocol tests whether a larger RCL or an extra local-search pass improves
the equal-budget GRASP+VND control. The first executed result keeps
`grasp_rcl2_lsp1` as the current control and suggests that the next algorithmic
extension should change the search mechanism, such as adaptive RCL, randomized
VND ordering, ILS, or ALNS.

Run the randomized VND-order equal-budget follow-up with:

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label randomized_vnd_equal_budget_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope equal_budget_randomized_vnd \
  --budget-note hard_solution_cost_call_randomized_vnd \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --grasp-config grasp_rcl2_lsp1_randvnd:100:2:1:true \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/randomized_vnd_equal_budget_v1_runs.csv \
  --instance-output experiments/runs/randomized_vnd_equal_budget_v1_by_instance.csv \
  --summary-output experiments/runs/randomized_vnd_equal_budget_v1_summary.csv
```

Default companion analysis:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/randomized_vnd_equal_budget_v1_runs.csv \
  --protocol-label randomized_vnd_equal_budget_v1_pairwise \
  --analysis-scope equal_budget_randomized_vnd_pairwise \
  --output experiments/runs/randomized_vnd_equal_budget_v1_pairwise_runs.csv \
  --instance-output experiments/runs/randomized_vnd_equal_budget_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/randomized_vnd_equal_budget_v1_pairwise_summary.csv
```

This result is negative evidence for plain randomized VND ordering. The
randomized variant has worse mean/median gaps and fewer exact matches than the
deterministic `grasp_rcl2_lsp1` control at both 600 and 1200
`solution_cost_calls`. Keep plain random VND order as a rejected low-complexity
variant and prioritize adaptive neighborhood ordering, ALNS destroy/repair, or
ILS perturbations in the next mechanism cycle.

Run the adaptive VND-order equal-budget follow-up with:

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label adaptive_vnd_equal_budget_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope equal_budget_adaptive_vnd \
  --budget-note hard_solution_cost_call_adaptive_vnd \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --grasp-config grasp_rcl2_lsp1_adaptvnd:100:2:1:adaptive \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/adaptive_vnd_equal_budget_v1_runs.csv \
  --instance-output experiments/runs/adaptive_vnd_equal_budget_v1_by_instance.csv \
  --summary-output experiments/runs/adaptive_vnd_equal_budget_v1_summary.csv
```

Default companion analysis:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/adaptive_vnd_equal_budget_v1_runs.csv \
  --protocol-label adaptive_vnd_equal_budget_v1_pairwise \
  --analysis-scope equal_budget_adaptive_vnd_pairwise \
  --output experiments/runs/adaptive_vnd_equal_budget_v1_pairwise_runs.csv \
  --instance-output experiments/runs/adaptive_vnd_equal_budget_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/adaptive_vnd_equal_budget_v1_pairwise_summary.csv
```

This result is neutral to slightly negative for simple move-to-front adaptive
VND ordering. It changes VND orders in many raw runs but does not reliably
improve solution quality at the tested budgets. Keep deterministic
`grasp_rcl2_lsp1` as the current control and prioritize stronger mechanisms:
performance-scored neighborhood selection, ALNS destroy/repair, or ILS
perturbations that change route and segment structure before fixed-route
reoptimization.

Run the scored VND-order equal-budget follow-up with:

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label scored_vnd_equal_budget_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope equal_budget_scored_vnd \
  --budget-note hard_solution_cost_call_scored_vnd \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --grasp-config grasp_rcl2_lsp1_scoredvnd:100:2:1:scored \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/scored_vnd_equal_budget_v1_runs.csv \
  --instance-output experiments/runs/scored_vnd_equal_budget_v1_by_instance.csv \
  --summary-output experiments/runs/scored_vnd_equal_budget_v1_summary.csv
```

Default companion analysis:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/scored_vnd_equal_budget_v1_runs.csv \
  --protocol-label scored_vnd_equal_budget_v1_pairwise \
  --analysis-scope equal_budget_scored_vnd_pairwise \
  --output experiments/runs/scored_vnd_equal_budget_v1_pairwise_runs.csv \
  --instance-output experiments/runs/scored_vnd_equal_budget_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/scored_vnd_equal_budget_v1_pairwise_summary.csv
```

This result is mixed. The scored policy is slightly worse at budget 600 and
slightly better at budget 1200, but the paired evidence is dominated by ties.
Do not replace the deterministic control with this default scored policy. A
reasonable next step is a narrow score-rule tuning protocol over decay values,
failed-neighborhood penalties, and reward normalization before moving to a
larger ALNS or ILS mechanism.

Run the scored VND decay-tuning protocol with:

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label scored_vnd_decay_tuning_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope equal_budget_scored_vnd_decay_tuning \
  --budget-note hard_solution_cost_call_scored_vnd_decay_tuning \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --grasp-config grasp_scored_d025:100:2:1:scored:0.25 \
  --grasp-config grasp_scored_d050:100:2:1:scored:0.50 \
  --grasp-config grasp_scored_d075:100:2:1:scored:0.75 \
  --grasp-config grasp_scored_d090:100:2:1:scored:0.90 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/scored_vnd_decay_tuning_v1_runs.csv \
  --instance-output experiments/runs/scored_vnd_decay_tuning_v1_by_instance.csv \
  --summary-output experiments/runs/scored_vnd_decay_tuning_v1_summary.csv
```

Default companion analysis:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/scored_vnd_decay_tuning_v1_runs.csv \
  --protocol-label scored_vnd_decay_tuning_v1_pairwise \
  --analysis-scope equal_budget_scored_vnd_decay_tuning_pairwise \
  --output experiments/runs/scored_vnd_decay_tuning_v1_pairwise_runs.csv \
  --instance-output experiments/runs/scored_vnd_decay_tuning_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/scored_vnd_decay_tuning_v1_pairwise_summary.csv
```

This tuning result does not support replacing the deterministic control. All
tested decays are worse at budget 600. At budget 1200, `0.75` and `0.90` are
slightly better in mean gap, but the paired evidence is dominated by ties. Stop
tuning decay alone. A next scored-VND experiment should change the reward or
penalty rule; otherwise prioritize structural ILS changes or ALNS
destroy/repair.

Run the first hard-budget ILS protocol with:

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label ils_equal_budget_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope equal_budget_ils \
  --budget-note hard_solution_cost_call_ils \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_i100_p2_lp1:100:2:1 \
  --ils-config ils_i500_p2_lp1:500:2:1 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_equal_budget_v1_runs.csv \
  --instance-output experiments/runs/ils_equal_budget_v1_by_instance.csv \
  --summary-output experiments/runs/ils_equal_budget_v1_summary.csv
```

Default companion analysis:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/ils_equal_budget_v1_runs.csv \
  --protocol-label ils_equal_budget_v1_pairwise \
  --analysis-scope equal_budget_ils_pairwise \
  --output experiments/runs/ils_equal_budget_v1_pairwise_runs.csv \
  --instance-output experiments/runs/ils_equal_budget_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_equal_budget_v1_pairwise_summary.csv
```

This result validates ILS support in the common hard-budget sweep, including
`--ils-config label:iterations:perturbation_strength:local_search_passes`.
It is negative evidence for the current random-start improvement-only ILS:
both tested ILS configurations are substantially worse than deterministic
`grasp_rcl2_lsp1` at 600 and 1200 `solution_cost_calls`. Keep the ILS scaffold
as infrastructure, not as a competitive baseline, until initialization and
intensification change.

Run the focused ILS greedy-start smoke check with:

```bash
python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car \
  --runs 5 \
  --budget 300 \
  --budget 600 \
  --protocol-label ils_greedy_start_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_greedy_start_smoke \
  --budget-note hard_solution_cost_call_ils_greedy_start_smoke \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_random_i100_p2_lp1:100:2:1 \
  --ils-config ils_greedy_i100_p2_lp1:100:2:1:greedy:2 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_greedy_start_smoke_runs.csv \
  --instance-output experiments/runs/ils_greedy_start_smoke_by_instance.csv \
  --summary-output experiments/runs/ils_greedy_start_smoke_summary.csv
```

The optional ILS config suffix is:

```text
label:iterations:perturbation_strength:local_search_passes[:initialization][:rcl_size]
```

Use `:greedy:2` to start ILS from a car-aware greedy-randomized route optimized
by fixed-route DP. The first smoke result improves substantially over
random-start ILS, but deterministic `grasp_rcl2_lsp1` remains stronger. Treat
this as a design signal for the next ILS intensification cycle, not as a
competitive result.

Run the focused ILS route-DP intensification smoke check with:

```bash
python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car \
  --runs 5 \
  --budget 300 \
  --budget 600 \
  --protocol-label ils_route_dp_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_route_dp_smoke \
  --budget-note hard_solution_cost_call_ils_route_dp_smoke \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_greedy_default:100:2:1:greedy:2 \
  --ils-config ils_greedy_route_dp:100:2:1:greedy:2:route_dp \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_route_dp_smoke_runs.csv \
  --instance-output experiments/runs/ils_route_dp_smoke_by_instance.csv \
  --summary-output experiments/runs/ils_route_dp_smoke_summary.csv
```

The optional `:route_dp` suffix selects a local-search profile that applies
fixed-route car/segment reoptimization before the default ILS neighborhoods.
The first smoke result is mixed: it worsens the 300-evaluation budget, improves
mean gap at 600 evaluations, and still trails the deterministic GRASP+VND
control. Treat it as an experimental component for a larger ILS ablation, not
as a selected baseline.

Run the ILS structural ablation over the exact-known non-Euclidean subset with:

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label ils_structural_ablation_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_structural_ablation \
  --budget-note hard_solution_cost_call_ils_structural_ablation \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_greedy_p2_default:100:2:1:greedy:2 \
  --ils-config ils_greedy_p2_route_dp:100:2:1:greedy:2:route_dp \
  --ils-config ils_greedy_p4_default:100:4:1:greedy:2 \
  --ils-config ils_greedy_p4_route_dp:100:4:1:greedy:2:route_dp \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_structural_ablation_v1_runs.csv \
  --instance-output experiments/runs/ils_structural_ablation_v1_by_instance.csv \
  --summary-output experiments/runs/ils_structural_ablation_v1_summary.csv
```

Default companion analysis:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/ils_structural_ablation_v1_runs.csv \
  --protocol-label ils_structural_ablation_v1_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_structural_ablation_pairwise \
  --output experiments/runs/ils_structural_ablation_v1_pairwise_runs.csv \
  --instance-output experiments/runs/ils_structural_ablation_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_structural_ablation_v1_pairwise_summary.csv
```

Internal ILS pairwise analysis:

```bash
python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_structural_ablation_v1_runs.csv \
  --pair p2_route_vs_default:ils:ils_greedy_p2_route_dp:ils:ils_greedy_p2_default \
  --pair p4_route_vs_default:ils:ils_greedy_p4_route_dp:ils:ils_greedy_p4_default \
  --pair p4_default_vs_p2_default:ils:ils_greedy_p4_default:ils:ils_greedy_p2_default \
  --pair p4_route_vs_p2_route:ils:ils_greedy_p4_route_dp:ils:ils_greedy_p2_route_dp \
  --protocol-label ils_structural_ablation_v1_internal_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_structural_ablation_internal_pairwise \
  --output experiments/runs/ils_structural_ablation_v1_internal_pairwise_runs.csv \
  --instance-output experiments/runs/ils_structural_ablation_v1_internal_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_structural_ablation_v1_internal_pairwise_summary.csv
```

The current best ILS diagnostic candidate is `ils_greedy_p2_default`.
`route_dp` remains experimental: it helps perturbation strength 4 but does not
improve the best perturbation-2 ILS configuration. Deterministic
`grasp_rcl2_lsp1` remained the equal-budget control at this stage; the later
`block_reinsert` confirmation supersedes it on the non-Euclidean hard-budget
track.

Run the ILS acceptance/diversification ablation over the exact-known
non-Euclidean subset with:

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label ils_acceptance_ablation_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_acceptance_ablation \
  --budget-note hard_solution_cost_call_ils_acceptance_ablation \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_improve_default:100:2:1:greedy:2:default:improvement \
  --ils-config ils_p2_nonworse_default:100:2:1:greedy:2:default:non_worsening \
  --ils-config ils_p2_always_default:100:2:1:greedy:2:default:always \
  --ils-config ils_p2_improve_route_dp:100:2:1:greedy:2:route_dp:improvement \
  --ils-config ils_p2_nonworse_route_dp:100:2:1:greedy:2:route_dp:non_worsening \
  --ils-config ils_p2_always_route_dp:100:2:1:greedy:2:route_dp:always \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_acceptance_ablation_v1_runs.csv \
  --instance-output experiments/runs/ils_acceptance_ablation_v1_by_instance.csv \
  --summary-output experiments/runs/ils_acceptance_ablation_v1_summary.csv
```

The optional final ILS config field selects `improvement`, `non_worsening`, or
`always` acceptance. At this stage deterministic `grasp_rcl2_lsp1` remained the
equal-budget control. `always` is negative evidence; `non_worsening` is only a
diagnostic follow-up candidate for larger ILS work.

The static-threshold ILS acceptance follow-up is:

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label ils_threshold_acceptance_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_threshold_acceptance \
  --budget-note hard_solution_cost_call_ils_threshold_acceptance \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_improve_default:100:2:1:greedy:2:default:improvement \
  --ils-config ils_p2_nonworse_default:100:2:1:greedy:2:default:non_worsening \
  --ils-config ils_p2_threshold_2p5pct:100:2:1:greedy:2:default:threshold:2.5 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_threshold_acceptance_v1_runs.csv \
  --instance-output experiments/runs/ils_threshold_acceptance_v1_by_instance.csv \
  --summary-output experiments/runs/ils_threshold_acceptance_v1_summary.csv
```

The `threshold` mode accepts candidates within a fixed percent above the current
cost. The first full result is negative as a baseline-selection signal:
`threshold_2p5` did not improve mean or median gaps against the existing ILS
controls, so future acceptance work should use decaying/annealed acceptance or
be paired with structured destroy/repair.

Run the first structured ILS destroy/repair perturbation follow-up with:

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 5 \
  --budget 300 \
  --budget 600 \
  --budget 1200 \
  --max-cities 14 \
  --protocol-label ils_block_reinsert_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_block_reinsert_v1 \
  --budget-note hard_solution_cost_call_ils_block_reinsert_v1 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_improve_default:100:2:1:greedy:2:default:improvement \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_block_reinsert_v1_runs.csv \
  --instance-output experiments/runs/ils_block_reinsert_v1_by_instance.csv \
  --summary-output experiments/runs/ils_block_reinsert_v1_summary.csv
```

The `block_reinsert` perturbation removes a short contiguous route block,
reinserts it using car-aware boundary-edge scoring, rebuilds cheap edge cars,
and then uses the existing repair and local-search pipeline. The first five-run
result is positive enough to justify a 10-run confirmation and ALNS-style
generalization, but it does not yet replace `grasp_rcl2_lsp1` as the
equal-budget control.

The 10-run confirmation is:

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --budget 600 \
  --budget 1200 \
  --max-cities 14 \
  --protocol-label ils_block_reinsert_confirm_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_block_reinsert_confirmation \
  --budget-note hard_solution_cost_call_ils_block_reinsert_confirmation \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_improve_default:100:2:1:greedy:2:default:improvement \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_block_reinsert_confirm_v1_runs.csv \
  --instance-output experiments/runs/ils_block_reinsert_confirm_v1_by_instance.csv \
  --summary-output experiments/runs/ils_block_reinsert_confirm_v1_summary.csv
```

This confirmation promotes `ils_p2_block_default` to the current best
hard-budget heuristic control on the exact-known non-Euclidean track. Keep
`grasp_rcl2_lsp1` as the historical GRASP+VND control in comparison tables.
The decision does not apply to unresolved Euclidean rows.

The first ALNS-style perturbation family is:

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --max-cities 14 \
  --protocol-label ils_alns_light_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_alns_light_v1 \
  --budget-note hard_solution_cost_call_ils_alns_light_v1 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_improve_default:100:2:1:greedy:2:default:improvement \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config ils_p2_alns_light:100:2:1:greedy:2:default:improvement:alns_light \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_alns_light_v1_runs.csv \
  --instance-output experiments/runs/ils_alns_light_v1_by_instance.csv \
  --summary-output experiments/runs/ils_alns_light_v1_summary.csv
```

`alns_light` adds two removal policies and two repair policies. The first
17-instance diagnostic is mixed against `ils_p2_block_default`, so it is not a
new control. Use it as operator-family evidence for the next fixed-pair or
adaptive-weight ALNS cycle.

Run the focused `Arabia14n` sensitivity check with:

```bash
python scripts/run_grasp_vnd_arabia_sensitivity.py
```

Default outputs:

```text
experiments/runs/grasp_vnd_arabia14n_sensitivity_runs.csv
experiments/runs/grasp_vnd_arabia14n_sensitivity_summary.csv
```

This diagnostic grid tests whether the residual gap responds to more GRASP
constructions, wider restricted candidate lists, or more VND passes. Treat the
output as `new_heuristic_result` under `sensitivity_experiment` scope.

Normalize and compare the current smoke-scale algorithm outputs with:

```bash
python scripts/compare_smoke_algorithms.py
```

Default outputs:

```text
experiments/runs/algorithm_smoke_comparison.csv
experiments/runs/algorithm_smoke_comparison_summary.csv
```

This analyzer reads existing smoke artifacts and writes long-format rows plus a
summary by algorithm/source. The output is `smoke_scale_exploratory` evidence
for choosing the next experiment cycle; it is not a statistical comparison or a
state-of-the-art claim.

The first problem-variation scaffold replaces the fixed odd-city return rule
with named return-city sets:

```bash
python scripts/run_return_set_variation_smoke.py
```

Default output:

```text
experiments/runs/return_set_variation_smoke.csv
```

This smoke uses exact DP on small non-Euclidean instances and keeps `paper_odd`
as the baseline scenario.

## Readiness Gate

A contribution is not ready until:

- parser/evaluator semantics are unchanged or explicitly documented;
- unit tests cover feasibility and objective changes for the main moves;
- non-Euclidean small-instance regressions pass;
- Python and Rust relevant tests pass;
- raw outputs are saved in a stable format;
- aggregate metrics are regenerable;
- comparison is made against at least one baseline artifact;
- Euclidean results, if included, are labeled diagnostic;
- README or a specific reproducibility document records the run command.
