# GraphOptimization

Original CaRS benchmark and research workspace inspired by the SBPO 2025 paper:

> Mathematical model and memetic algorithm for a variant of the Traveling Car Renter Problem

The local source of truth for earlier-paper claims is the extracted paper text
in `paper/extracted/paper.txt`. This workspace now separates source capture,
theory notes, benchmark-result extraction, and reusable code for
validating/evaluating candidate solutions for the variant.

Active scientific framing: this is a local/original benchmark platform with
references to and inspiration from SBPO 2025. The historical reproduction work
remains audit evidence, but new experiments should not be interpreted as a full
reproduction of the original GLPK environment or the original Euclidean
`EUC_2D`/`VECTOR` semantics.

## Current Status

- Paper PDF and extracted text are present.
- Paper benchmark tables have been converted to CSV in `data/processed/`.
- The original CaRS benchmark archive was recovered from the Internet Archive
  copy of the old DIMAp/LAE page and extracted under `data/instances/`.
- `literature/sources/cars_page.html` is a saved 404 page for the current DIMAp data URL.
- `literature/sources/proceedings_212586.html` is a saved CAPTCHA page, not useful evidence.

The workspace can parse CaRSLIB instances, run the implemented memetic heuristic,
run a small exact dynamic-programming solver for validation, and compare output
against the paper's extracted benchmark tables as reference anchors.

For research extensions, the Python core now also supports explicit
city-car pickup availability and topology-dependent return-cost scenarios as
new CaRS variation scaffolds. Both preserve SBPO-inspired default controls and
label changed-objective rows as original local benchmark evidence, not paper
reproduction evidence.

Completed reproduction, benchmark-framing, and reproducibility notes are in:

- `docs/reproducibility/original-benchmark-framing.md`
- `docs/reproduction/benchmark-report.md`
- `docs/reproduction/rust-glpk-pass-report.md`
- `docs/reproducibility/reproducibility-executive-report.md`
- `docs/reproducibility/technical-audit-report.md`
- `docs/reproducibility/research-platform-protocol.md`
- `docs/reproducibility/research-platform-readiness-audit.md`
- `docs/reproducibility/local-search-smoke-report.md`
- `docs/reproducibility/local-search-ablation-report.md`
- `docs/reproducibility/fixed-route-reoptimization-report.md`
- `docs/reproducibility/ils-smoke-report.md`
- `docs/reproducibility/grasp-vnd-smoke-report.md`
- `docs/reproducibility/grasp-vnd-candidate-report.md`
- `docs/reproducibility/grasp-vnd-arabia-sensitivity-report.md`
- `docs/reproducibility/grasp-vnd-candidate-i40-report.md`
- `docs/reproducibility/grasp-i40-vs-memetic-report.md`
- `docs/reproducibility/grasp-i40-vs-memetic-r10-report.md`
- `docs/reproducibility/evaluation-budget-instrumentation-report.md`
- `docs/reproducibility/budget-calibration-grid-report.md`
- `docs/reproducibility/approx-budget-pilot-report.md`
- `docs/reproducibility/hard-budget-pilot-report.md`
- `docs/reproducibility/hard-budget-sweep-report.md`
- `docs/reproducibility/equal-budget-replication-protocol.md`
- `docs/reproducibility/equal-budget-replication-v1-report.md`
- `docs/reproducibility/equal-budget-pairwise-analysis-report.md`
- `docs/reproducibility/grasp-variant-equal-budget-protocol.md`
- `docs/reproducibility/grasp-variant-equal-budget-v1-report.md`
- `docs/reproducibility/randomized-vnd-equal-budget-report.md`
- `docs/reproducibility/adaptive-vnd-equal-budget-report.md`
- `docs/reproducibility/scored-vnd-equal-budget-report.md`
- `docs/reproducibility/scored-vnd-decay-tuning-report.md`
- `docs/reproducibility/ils-equal-budget-report.md`
- `docs/reproducibility/ils-greedy-start-smoke-report.md`
- `docs/reproducibility/ils-route-dp-smoke-report.md`
- `docs/reproducibility/ils-structural-ablation-report.md`
- `docs/reproducibility/ils-acceptance-ablation-report.md`
- `docs/reproducibility/ils-threshold-acceptance-report.md`
- `docs/reproducibility/ils-block-reinsert-report.md`
- `docs/reproducibility/ils-block-reinsert-confirmation-report.md`
- `docs/reproducibility/ils-alns-light-report.md`
- `docs/reproducibility/ils-alns-fixed-pair-report.md`
- `docs/reproducibility/ils-adaptive-alns-report.md`
- `docs/reproducibility/ils-adaptive-alns-reward-report.md`
- `docs/reproducibility/ils-adaptive-alns-fallback-report.md`
- `docs/reproducibility/ils-adaptive-alns-penalty-report.md`
- `docs/reproducibility/ils-annealed-acceptance-report.md`
- `docs/reproducibility/ils-segment-cost-alns-report.md`
- `docs/reproducibility/ils-segment-rebuild-dp-report.md`
- `docs/reproducibility/next-session-roadmap.md`
- `docs/reproducibility/algorithm-smoke-comparison-report.md`
- `docs/reproducibility/return-set-variation-smoke-report.md`
- `docs/reproducibility/return-set-variation-replication-report.md`
- `docs/reproducibility/return-set-variation-heuristic-comparison-report.md`
- `docs/reproducibility/return-set-variation-budget-extension-report.md`
- `docs/reproducibility/return-set-variation-full17-report.md`
- `docs/reproducibility/return-set-variation-full17-statistics-report.md`
- `docs/reproducibility/topology-dependent-return-costs-formalization-report.md`
- `docs/reproducibility/topology-dependent-return-costs-smoke-report.md`
- `docs/reproducibility/topology-dependent-return-costs-heuristic-smoke-report.md`
- `docs/reproducibility/topology-dependent-return-costs-confirm-b600-report.md`
- `docs/reproducibility/topology-dependent-return-costs-ils-return-cost-smoke-report.md`
- `docs/reproducibility/topology-dependent-return-costs-ils-return-cost-confirm-b600-report.md`
- `docs/reproducibility/topology-dependent-return-costs-ils-return-cost-budget-sensitivity-report.md`
- `docs/reproducibility/city-car-availability-smoke-report.md`
- `docs/reproducibility/city-car-availability-local-search-support-report.md`
- `docs/reproducibility/city-car-availability-grasp-ils-support-report.md`
- `docs/reproducibility/city-car-availability-hard-budget-smoke-report.md`
- `docs/reproducibility/city-car-availability-paired-protocol.md`
- `docs/reproducibility/city-car-availability-memetic-support-report.md`
- `docs/reproducibility/city-car-availability-memetic-hard-budget-smoke-report.md`
- `docs/reproducibility/city-car-availability-paired-b600-report.md`
- `docs/reproducibility/city-car-availability-paired-b1200-report.md`
- `docs/reproducibility/city-car-availability-full29-heuristic-only-protocol.md`
- `docs/reproducibility/city-car-availability-full29-heuristic-only-smoke-report.md`
- `docs/reproducibility/city-car-availability-full29-heuristic-only-b1200-report.md`
- `docs/reproducibility/city-car-availability-full29-heuristic-only-b2400-report.md`
- `docs/reproducibility/city-car-availability-exact-anchor-budget-sensitivity-b2400-report.md`
- `docs/reproducibility/city-car-availability-ils-route-dp-smoke-report.md`
- `docs/reproducibility/city-car-availability-grasp-pickup-lookahead-smoke-report.md`
- `docs/reproducibility/city-car-availability-grasp-pickup-lookahead-confirm-b600-report.md`
- `docs/reproducibility/city-car-availability-route-segment-diagnostics-support-report.md`
- `docs/reproducibility/city-car-availability-grasp-pickup-lookahead-segment-diagnostics-b600-report.md`
- `docs/reproducibility/city-car-availability-grasp-segment-boundary-smoke-report.md`
- `docs/reproducibility/city-car-availability-grasp-construction-gate.md`
- `docs/literature/state-of-art-review.md`

## Layout

- `data/processed/` - extracted CSV tables from the paper.
- `docs/theory/` - problem definition and modeling notes.
- `docs/reproduction/` - original reproduction plan and execution reports.
- `docs/reproducibility/` - presentation-ready reproducibility reports.
- `docs/literature/` - state-of-art review, claims table, and paper ledger.
- `literature/notes/` - source ledger and citation notes.
- `paper/` - original PDF and extracted text.
- `src/graph_optimization/` - small Python support library.
- `tests/` - unit tests for the support library and result-table extraction.

## Quick Checks

From this directory:

```bash
PYTHONPATH=src python -m unittest discover -s tests
python scripts/summarize_results.py
python scripts/build_baseline_manifest.py
python scripts/run_local_search_smoke.py
python scripts/run_local_search_ablation.py
python scripts/run_fixed_route_reopt_smoke.py
python scripts/run_ils_smoke.py
python scripts/run_grasp_vnd_smoke.py
python scripts/compare_smoke_algorithms.py
python scripts/run_evaluation_budget_smoke.py
python scripts/run_budget_calibration_grid.py
python scripts/run_approx_budget_pilot.py
python scripts/run_hard_budget_pilot.py
python scripts/run_hard_budget_sweep.py
python scripts/build_next_equal_budget_protocol.py
python scripts/analyze_equal_budget_replication.py
python scripts/analyze_config_pairwise.py --help
python scripts/run_memetic_exact_subset.py
python scripts/compare_grasp_i40_memetic_r10.py
python scripts/run_return_set_variation_smoke.py
python scripts/run_city_car_availability_smoke.py
python scripts/analyze_city_car_availability_pairwise.py --help
python scripts/create_research_cycle_record.py --cycle-label demo-cycle --axis metaheuristics --date 2026-06-12 --dry-run
python scripts/inspect_research_cycle_queue.py --next
python scripts/inspect_research_cycle_queue.py --cycle-label next_metaheuristic_experiment --candidate-algorithm ils --candidate-config ils_candidate:100:2:1:greedy:2:default:improvement:alns_route_block_regret
python scripts/inspect_next_session_preflight.py --candidate-id mh_gvns_route_segment_order
python scripts/inspect_next_session_preflight.py --candidate-id mh_topology_route_return_mix
python scripts/inspect_direct_benchmark_extraction.py --list
python scripts/validate_reproducibility_hygiene.py
python scripts/build_instance_inventory.py
PYTHONPATH=src python scripts/run_benchmark.py --runs 1 --iterations 10 --population 50
```

Expected high-level result summary:

- 29 Euclidean rows.
- 29 non-Euclidean rows.
- 58 total benchmark rows.

## Solver Note

`glpsol` is installed locally from GNU GLPK 5.0. The binary is available at
`/home/deveras/.local/bin/glpsol`.

The original GLPK model files from the paper are still unavailable, so the paper
model itself is not directly runnable. The local exact DP solver is useful for
small-instance checks, but it is not the paper's GLPK model.
Because the original solver environment is not verified, local GLPK output is
an internal benchmark/reference check, not evidence that the original SBPO 2025
GLPK experiment has been rerun.

The reduced benchmark completed on 2026-05-22 with 30 runs, population 50, and
10 iterations per paper instance. See
`experiments/runs/memetic_p50_i10_r30.csv` and
`experiments/runs/comparison_memetic_p50_i10_r30.csv`.

## Rust Implementation

A Rust implementation is available through Cargo:

```bash
cargo test --release
cargo run --release --bin cars_exact -- --max-cities 14 --class-filter noneuclidean --max-states 25000000
cargo run --release --bin cars_benchmark -- --runs 30 --iterations 10 --population 50
```

The detailed Rust/GLPK pass report is in
`docs/reproduction/rust-glpk-pass-report.md`.

## Presentation Reports

Presentation-ready reports are under `docs/reproducibility/`:

- `2026-05-22-presentation-package-plan.md`
- `reproducibility-executive-report.md`
- `technical-audit-report.md`
- `limitations-and-threats-to-validity.md`
- `original-benchmark-framing.md`
- `euc2d-vector-semantics-sweep-report.md`
- `reproducibility-artifact-index.md`
- `presentation-outline.md`

The state-of-art literature review is under `docs/literature/` and covers 38
papers, with direct CaRS/TCRP papers separated from adjacent methodological
foundations. The planning-oriented synthesis for the next algorithmic cycles is
`docs/literature/algorithmic-research-agenda.md`; the traceability map from
literature clusters to queued experiments is
`docs/literature/literature-to-experiment-traceability.md`; and the
ledger-level method matrix is `docs/literature/literature-method-matrix.csv`.
The direct CaRS/TCRP benchmark-extraction queue is
`docs/literature/direct-benchmark-extraction-protocol.md`, with the template in
`docs/literature/direct-benchmark-extraction-template.csv`; it keeps benchmark
details as `not_extracted` until full-text evidence locations exist.
The research-hypothesis registry is
`docs/reproducibility/research-hypothesis-registry.md`, backed by
`experiments/protocols/research_hypothesis_registry_v1.json`; it names
candidate hypotheses by axis, queue, gate, controls, failure mode, and minimum
local evidence without treating them as validated algorithmic results.
Start a new research session with
`python scripts/inspect_next_session_preflight.py`; it aggregates platform
readiness, queue priority, starter-record readiness, literature handoffs, next
commands, direct benchmark-extraction queue status, research-hypothesis
registry status, and anti-claims without running experiments.
Use `--candidate-id <id>` to bind the preflight to one registry hypothesis,
infer its queued cycle and literature cluster, and emit the research-cycle
record dry-run command with the same candidate id.
For a selected metaheuristic candidate, pass `--candidate-algorithm` and
`--candidate-config` to emit exact-anchored smoke and pairwise command
templates; these remain planning templates until explicitly executed and
reported.
Inspect a literature cluster before opening a new cycle with
`python scripts/inspect_literature_traceability.py --cluster "ILS and VNS"`;
this emits the required gate, controls, evidence boundary, and starter commands
without treating literature support as performance evidence.
Use `python scripts/inspect_literature_traceability.py --list` for the full
planning portfolio: clusters by research axis, queued versus non-queued
clusters, and any queued cycle with multiple literature-derived hypotheses that
must be narrowed to one execution record.
Use `python scripts/inspect_direct_benchmark_extraction.py --priority P1` to
inspect the direct-source benchmark extraction queue before using literature
comparisons to refine local baseline or semantics hypotheses.
Use `python scripts/inspect_research_hypotheses.py --queued-cycle next_metaheuristic_experiment`
to narrow the next queued cycle to one explicit `candidate_id` before refreshing
its research-cycle record.

## Research Extension Protocol

New metaheuristics, local searches, and CaRS variants should follow
`docs/reproducibility/research-platform-protocol.md`. The operational handoff
for the next sessions is `docs/reproducibility/next-session-roadmap.md`; the
current platform-readiness boundary is summarized in
`docs/reproducibility/research-platform-readiness-audit.md`. Start each new
research cycle from
`docs/reproducibility/research-cycle-record-template.md`, or generate a
fillable record from the machine-readable contract with
`python scripts/create_research_cycle_record.py --cycle-label <label> --axis <axis>`.
When `<label>` matches a queued cycle, the generated record inherits the queue
`execution_template` fields for smoke instances, seed base, budget, exact
source, and planned CSV outputs. Queued local-search and problem-variation
cycles that do not yet have runnable experiment templates inherit their
`orientation_contract` instead, including the first artifact, validation
instances, control policy, seed/budget policy, evidence labels, and planned
CSV paths.
The current ordered starter queue can be inspected with
`python scripts/inspect_research_cycle_queue.py --next`, or filtered by
`--axis` / `--cycle-label`. Once a concrete candidate configuration is chosen,
the same inspector can emit the exact smoke and pairwise command templates with
`--candidate-algorithm` and `--candidate-config`, using the queue
`execution_template`.
The hypothesis backlog can be inspected with
`python scripts/inspect_research_hypotheses.py --list`, or filtered by
`--axis`, `--queued-cycle`, `--cluster`, or `--candidate-id`. Registry rows are
planning rows with `work_units_kind=research_hypothesis_rows`; they remain
`hypothesis` until the matching local protocol, outputs, analysis, tests, and
report exist.
New experiment tables and reports should also follow the minimum metrics
contract in `docs/reproducibility/experiment-metrics-contract.md`, with the
machine-readable protocol
`experiments/protocols/experiment_metrics_contract_v1.json`. The contract
requires best, mean, standard deviation, median, average time, time-to-best or
an unavailable reason, best-solution frequency, exact gap when enabled,
evaluation counts, behavior by instance class, and paired/statistical
comparisons when enough paired rows exist.
Before executing a filled cycle record, run
`python scripts/check_research_cycle_readiness.py <record>`. Starter records are
expected to fail this execution-readiness preflight until placeholders,
candidate labels, exact commands, seeds, budgets, and output paths are filled.
The city-car
availability variation scaffold is described in
`docs/theory/city_car_availability_variant.md`; its first exact-DP smoke report
is `docs/reproducibility/city-car-availability-smoke-report.md`. Its first
hard-budget GRASP+VND/ILS/local-search smoke report is
`docs/reproducibility/city-car-availability-hard-budget-smoke-report.md`. The
next paired protocol is
`docs/reproducibility/city-car-availability-paired-protocol.md` and its machine
readable parameters are in
`experiments/protocols/city_car_availability_paired_v1.json`. The budget-600
half of that protocol is reported in
`docs/reproducibility/city-car-availability-paired-b600-report.md`; the
budget-1200 half is reported in
`docs/reproducibility/city-car-availability-paired-b1200-report.md`. The next
larger heuristic-only follow-up is specified in
`docs/reproducibility/city-car-availability-full29-heuristic-only-protocol.md`
with machine-readable parameters in
`experiments/protocols/city_car_availability_full29_heuristic_only_v1.json`;
its two-instance plumbing smoke is reported in
`docs/reproducibility/city-car-availability-full29-heuristic-only-smoke-report.md`;
the executed budget halves are reported in
`docs/reproducibility/city-car-availability-full29-heuristic-only-b1200-report.md`
and
`docs/reproducibility/city-car-availability-full29-heuristic-only-b2400-report.md`.
The targeted exact-anchored budget-sensitivity follow-up is reported in
`docs/reproducibility/city-car-availability-exact-anchor-budget-sensitivity-b2400-report.md`.
The first exact-anchored availability-aware `ils_route_dp` smoke is reported in
`docs/reproducibility/city-car-availability-ils-route-dp-smoke-report.md`.
The first exact-anchored GRASP pickup-lookahead construction smoke is reported
in
`docs/reproducibility/city-car-availability-grasp-pickup-lookahead-smoke-report.md`.
The six-instance exact-anchored b600 confirmation is reported in
`docs/reproducibility/city-car-availability-grasp-pickup-lookahead-confirm-b600-report.md`;
it does not support promoting pickup lookahead over historical `grasp_vnd`.
Future city-car availability runs now emit heuristic route/segment diagnostics
for restricted city positions, segment starts, cars available at segment starts,
and segment return cities; the support change is documented in
`docs/reproducibility/city-car-availability-route-segment-diagnostics-support-report.md`.
The first exact-anchored b600 diagnostic rerun using those fields is reported in
`docs/reproducibility/city-car-availability-grasp-pickup-lookahead-segment-diagnostics-b600-report.md`.
The first segment-boundary GRASP construction smoke is reported in
`docs/reproducibility/city-car-availability-grasp-segment-boundary-smoke-report.md`;
it is mixed and does not promote `grasp_segment_boundary`.
Future availability-aware GRASP construction profiles must follow the promotion
gate in
`docs/reproducibility/city-car-availability-grasp-construction-gate.md` before
any six-instance confirmation or full29 heuristic-only expansion.
Future generic metaheuristic experiments must follow
`docs/reproducibility/metaheuristic-experiment-gate.md` before baseline
promotion claims or broad confirmation runs.
Future local-search moves must follow
`docs/reproducibility/local-search-move-ablation-gate.md` before metaheuristic
integration or baseline-promotion claims.
Future CaRS variations must follow
`docs/reproducibility/problem-variation-formalization-gate.md` before parser,
evaluator, exact-anchor, or heuristic claims.
Reproducibility artifact hygiene can be checked with
`python scripts/validate_reproducibility_hygiene.py`; it checks protocol JSON,
minimum execution/gate protocol metadata, repeated-run seed and structured-output
contracts, research-platform readiness gates, next-session axis coverage,
baseline-manifest control registry checks, queue execution/orientation
contracts, and handoff synchronization, critical references, filled
research-cycle record structure,
roadmap evidence-anchor labels and paths,
artifact-index coverage for reproducibility Markdown,
protocol JSON files, Python source modules, Python scripts, and Python test
files, plus calibrated Markdown
forbidden-claim phrases. Add `--include-csv` to validate recognized result CSV
schemas, lightweight value domains, and conservative numeric consistency plus
sibling-source lineage and aggregate count, direct count, segment-diagnostic,
and selected continuous-metric checks.
The first validator report is
`docs/reproducibility/reproducibility-hygiene-validator-report.md`.
The baseline index can be regenerated with:

```bash
python scripts/build_baseline_manifest.py
```

The generated manifest is written to
`experiments/baselines/baseline_manifest.json` and records the current paper,
exact-DP, reduced memetic baselines, and the current heuristic control
registry: `ils_p2_block_default`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1`.
Treat non-Euclidean instances as the primary validation track; Euclidean rows
remain diagnostic until the original `EUC_2D`/`VECTOR` conversion is resolved.

A deterministic first local-search smoke check is available through:

```bash
python scripts/run_local_search_smoke.py
```

It writes `experiments/runs/local_search_smoke.csv` and is meant to validate the
local-search scaffold before running competitive experiments.

Neighborhood ablation for the same non-Euclidean validation set is available
through:

```bash
python scripts/run_local_search_ablation.py
```

It writes detailed rows to `experiments/runs/local_search_ablation.csv` and
aggregate metrics to `experiments/runs/local_search_ablation_summary.csv`.

Exact fixed-route car/segment reoptimization for the same validation set is
available through:

```bash
python scripts/run_fixed_route_reopt_smoke.py
```

It writes `experiments/runs/fixed_route_reopt_smoke.csv`.

A first improvement-only ILS smoke experiment is available through:

```bash
python scripts/run_ils_smoke.py
```

It writes raw runs to `experiments/runs/ils_smoke_runs.csv` and aggregate
metrics to `experiments/runs/ils_smoke_summary.csv`.

A GRASP+VND smoke experiment is available through:

```bash
python scripts/run_grasp_vnd_smoke.py
```

It writes raw runs to `experiments/runs/grasp_vnd_smoke_runs.csv` and aggregate
metrics to `experiments/runs/grasp_vnd_smoke_summary.csv`.

The first GRASP+VND candidate experiment over exact-known non-Euclidean
instances up to 14 cities can be regenerated with:

```bash
python scripts/run_grasp_vnd_candidate.py
```

It writes raw runs to
`experiments/runs/grasp_vnd_candidate_noneuclidean_upto14_runs.csv` and
aggregate metrics to
`experiments/runs/grasp_vnd_candidate_noneuclidean_upto14_summary.csv`.

The strengthened GRASP+VND candidate protocol suggested by the `Arabia14n`
sensitivity check is:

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

It writes `experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_runs.csv`
and `experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_summary.csv`.

Compare the GRASP+VND `i40` candidate against the available reduced memetic
baselines on the exact-known non-Euclidean subset with:

```bash
python scripts/compare_grasp_i40_memetic.py
```

It writes `experiments/runs/grasp_i40_vs_memetic_exact_noneuclidean.csv` and
`experiments/runs/grasp_i40_vs_memetic_exact_noneuclidean_summary.csv`.

Generate a fresh run-level Python memetic baseline on the same exact-known
non-Euclidean subset with:

```bash
python scripts/run_memetic_exact_subset.py
```

It writes `experiments/runs/memetic_p50_i10_r10_exact_noneuclidean_runs.csv`
and `experiments/runs/memetic_p50_i10_r10_exact_noneuclidean_summary.csv`.

Compare GRASP+VND `i40` against that 10-run memetic baseline with:

```bash
python scripts/compare_grasp_i40_memetic_r10.py
```

It writes
`experiments/runs/grasp_i40_vs_memetic_r10_exact_noneuclidean.csv` and
`experiments/runs/grasp_i40_vs_memetic_r10_exact_noneuclidean_summary.csv`.
This comparison has the same run count, but not an equal work budget.

Objective-evaluation budget instrumentation can be smoke-tested with:

```bash
python scripts/run_evaluation_budget_smoke.py
```

It writes `experiments/runs/evaluation_budget_smoke.csv` with
`work_units_kind=solution_cost_calls`. This is diagnostic evidence for the
measurement pipeline; regenerate full candidate/baseline CSVs before making
budget-normalized conclusions.

A small budget-calibration grid for choosing future equal-budget pilots is:

```bash
python scripts/run_budget_calibration_grid.py
```

It writes `experiments/runs/budget_calibration_grid.csv` and
`experiments/runs/budget_calibration_grid_summary.csv`.

The first approximate-budget pilot over the 17 exact-known non-Euclidean
instances is:

```bash
python scripts/run_approx_budget_pilot.py
```

It writes `experiments/runs/approx_budget_pilot_runs.csv`,
`experiments/runs/approx_budget_pilot_paired.csv`, and
`experiments/runs/approx_budget_pilot_summary.csv`. Treat this as diagnostic:
the selected parameter pair is calibrated, but not controlled by a hard shared
evaluation budget.

The first hard-budget pilot, using 600 `solution_cost` calls per run for both
GRASP+VND and the Python memetic heuristic, is:

```bash
python scripts/run_hard_budget_pilot.py
```

It writes `experiments/runs/hard_budget_pilot_runs.csv`,
`experiments/runs/hard_budget_pilot_paired.csv`, and
`experiments/runs/hard_budget_pilot_summary.csv`.

A multi-budget hard-budget sweep over the same validated non-Euclidean subset is:

```bash
python scripts/run_hard_budget_sweep.py
```

It writes `experiments/runs/hard_budget_sweep_runs.csv`,
`experiments/runs/hard_budget_sweep_by_instance.csv`, and
`experiments/runs/hard_budget_sweep_summary.csv`. The default sweep uses
budgets 300, 600, and 1200 `solution_cost` calls, one GRASP+VND configuration,
and two memetic population settings.

Build the next proposed equal-budget replication protocol from the sweep with:

```bash
python scripts/build_next_equal_budget_protocol.py
```

It writes `experiments/runs/hard_budget_sweep_decision_table.csv`,
`experiments/protocols/equal_budget_replication_v1.json`, and
`docs/reproducibility/equal-budget-replication-protocol.md`. This is a proposed
protocol, not an executed result.

The first executed equal-budget replication over budgets 600 and 1200 is:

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

It writes `experiments/runs/equal_budget_replication_v1_runs.csv`,
`experiments/runs/equal_budget_replication_v1_by_instance.csv`, and
`experiments/runs/equal_budget_replication_v1_summary.csv`. This is a
`new_heuristic_result` on the validated non-Euclidean track, not a Euclidean
reproduction claim.

Analyze that equal-budget replication pairwise by shared seed and run index
with:

```bash
python scripts/analyze_equal_budget_replication.py
```

It writes `experiments/runs/equal_budget_replication_v1_pairwise_runs.csv`,
`experiments/runs/equal_budget_replication_v1_pairwise_by_instance.csv`, and
`experiments/runs/equal_budget_replication_v1_pairwise_summary.csv`.

The first equal-budget GRASP+VND variant round is:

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

It writes `experiments/runs/grasp_variant_equal_budget_v1_runs.csv`,
`experiments/runs/grasp_variant_equal_budget_v1_by_instance.csv`, and
`experiments/runs/grasp_variant_equal_budget_v1_summary.csv`.

The randomized VND-order equal-budget follow-up is:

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

The optional fifth field in `--grasp-config` enables randomized VND
neighborhood order. The first executed result is negative evidence for plain
random ordering: deterministic `grasp_rcl2_lsp1` remains the current
equal-budget GRASP+VND control on the exact-known non-Euclidean subset.

The adaptive VND-order equal-budget follow-up is:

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

The `:adaptive` suffix enables move-to-front VND neighborhood ordering based
on recent improvements. The first executed result is neutral to slightly
negative, so deterministic `grasp_rcl2_lsp1` remains the current equal-budget
GRASP+VND control.

The scored VND-order equal-budget follow-up is:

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

The `:scored` suffix enables score-and-decay VND ordering with
`vnd_score_decay=0.75`. The first executed result is mixed: slightly worse at
budget 600 and slightly better at budget 1200, without enough paired evidence
to replace the deterministic control.

The scored VND decay-tuning follow-up is:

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

This tuning did not produce a robust replacement for deterministic
`grasp_rcl2_lsp1`. Decay alone should no longer be the next tuning target;
future scored-VND work should change the reward/penalty rule, or the project
should move to structural ILS changes or ALNS destroy/repair.

The first hard-budget ILS follow-up is:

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

This run validates the ILS hard-budget plumbing but is negative evidence for
the current random-start improvement-only ILS design. Deterministic
`grasp_rcl2_lsp1` remained the equal-budget control at this stage; later
`block_reinsert` confirmation superseded it on the non-Euclidean hard-budget
track.

A focused ILS greedy-start smoke check is:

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

The optional ILS config suffix `:greedy:2` enables car-aware greedy-randomized
initialization with fixed-route car/segment reoptimization and RCL size 2. This
smoke improves strongly over random-start ILS but still trails the deterministic
GRASP+VND control.

A focused ILS route-DP intensification smoke check is:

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

The optional ILS config suffix `:route_dp` enables fixed-route car/segment
reoptimization before the default ILS neighborhoods. The first smoke result is
mixed: worse than default greedy ILS at budget 300, better in mean gap at
budget 600, and still weaker than the GRASP+VND control.

The ILS structural ablation over the 17 exact-known non-Euclidean instances is:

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

The current best ILS diagnostic candidate is `ils_greedy_p2_default`. It is
better than the local memetic control in mean gap at budgets 600 and 1200, but
still loses clearly to deterministic `grasp_rcl2_lsp1`.

The ILS acceptance/diversification ablation over the same subset is:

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
`always` acceptance. The first result is negative for unconditional `always`
acceptance and weakly positive for `non_worsening` only at budget 1200; GRASP+VND
remained the equal-budget control at that stage.

The static-threshold ILS acceptance follow-up is documented in
`docs/reproducibility/ils-threshold-acceptance-report.md`. It adds
`acceptance=threshold` with `acceptance_threshold_percent` as the final ILS
config field. The 2.5% threshold is not selected as a baseline; the next
algorithmic cycle should move to structured destroy/repair or annealed
acceptance rather than another static-threshold grid.

The first structured destroy/repair ILS follow-up is documented in
`docs/reproducibility/ils-block-reinsert-report.md`. It adds
`perturbation_profile=block_reinsert` as an optional ILS config suffix:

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

The five-run diagnostic result is positive for `ils_p2_block_default` against
the previous ILS default and against the GRASP control in mean gap and paired
win counts.

The 10-run confirmation is documented in
`docs/reproducibility/ils-block-reinsert-confirmation-report.md`:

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

The confirmation promotes `ils_p2_block_default` to the current best
hard-budget heuristic control on the exact-known non-Euclidean track. This does
not change the unresolved Euclidean status and does not imply global
algorithmic dominance.

The first ALNS-style perturbation family is documented in
`docs/reproducibility/ils-alns-light-report.md`. It adds
`perturbation_profile=alns_light`, combining two removal policies
(`route_block`, `expensive_edge`) and two repair policies (`block_best`,
`regret`). The 17-instance diagnostic keeps `ils_p2_block_default` as the
current control: `alns_light` is stronger than default ILS, but mixed against
the confirmed block-reinsert profile.

The fixed-pair ALNS diagnostic is documented in
`docs/reproducibility/ils-alns-fixed-pair-report.md`. It splits `alns_light`
into explicit profiles (`alns_route_block_best`, `alns_route_block_regret`,
`alns_expensive_edge_best`, and `alns_expensive_edge_regret`) and records
operator-use and best-update counts in the hard-budget sweep CSVs. The
17-instance diagnostic does not promote a new baseline; `ils_p2_block_default`
remains the current hard-budget control on the exact-known non-Euclidean track.

The first adaptive ALNS diagnostic is documented in
`docs/reproducibility/ils-adaptive-alns-report.md`. It adds
`perturbation_profile=alns_adaptive` with reward, decay, and weight-bound
parameters in the ILS config suffix. The 17-instance diagnostic is promising at
budget 1200 in mean gap, but it is mixed against `ils_p2_block_default` and does
not promote a new baseline.

The adaptive ALNS reward-rule diagnostic is documented in
`docs/reproducibility/ils-adaptive-alns-reward-report.md`. It adds
`adaptive_alns_reward_mode=relative_improvement` and
`adaptive_alns_no_improvement_reward` to the ILS config suffix. The
relative-improvement rule improves some exact-match counts but remains mixed in
mean gap, so `ils_p2_block_default` remains the control.

The adaptive ALNS no-improvement fallback diagnostic is documented in
`docs/reproducibility/ils-adaptive-alns-fallback-report.md`. It tests
`adaptive_alns_no_improvement_reward` values `0.02` and `0.05` under the
relative-improvement reward rule. The smaller fallback is the most promising at
budget 1200, but the evidence is still mixed across budgets, so
`ils_p2_block_default` remains the control.

The adaptive ALNS penalty diagnostic is documented in
`docs/reproducibility/ils-adaptive-alns-penalty-report.md`. It adds
`adaptive_alns_penalty`, `adaptive_alns_penalty_threshold_percent`, and
`adaptive_alns_penalty_counts`. The penalty improves some budget-600 mean gaps
but does not dominate the positive-fallback or adaptive controls at budget
1200, so no baseline changes.

The annealed ILS acceptance diagnostic is documented in
`docs/reproducibility/ils-annealed-acceptance-report.md`. It adds
`acceptance=annealed` with an initial temperature percent and
`acceptance_decay` in the ILS config suffix. The 10-run confirmation is mixed:
the annealed block-reinsert candidate improves mean gap at budget 1200, but not
the budget-600 mean gap or the exact-best instance count at budget 1200. Keep
`ils_p2_block_default` as the current hard-budget control.

The segment-cost ALNS diagnostic is documented in
`docs/reproducibility/ils-segment-cost-alns-report.md`. It adds fixed profiles
`alns_segment_cost_best` and `alns_segment_cost_regret`, which destroy a route
block near the drop-off city of an expensive rental segment. The 17-instance
diagnostic is negative against `ils_p2_block_default` and `route_block_regret`,
so no baseline changes.

The segment-rebuild DP diagnostic is documented in
`docs/reproducibility/ils-segment-rebuild-dp-report.md`. It adds
`alns_segment_rebuild_dp`, which removes the route region traversed by an
expensive rental segment, repairs the route by regret insertion, and reoptimizes
cars for the rebuilt fixed route by exact DP under the same hard evaluation
budget. The 17-instance diagnostic validates feasibility and accounting but is
worse than `ils_p2_block_default` and `alns_route_block_regret`, so no baseline
changes.

Generic pairwise comparisons between any two configurations in a raw run CSV
can be regenerated with:

```bash
python scripts/analyze_config_pairwise.py --help
```

This analyzer writes paired run, by-instance, and summary CSVs for named pairs
such as ILS route-DP versus default profiles.

The focused follow-up sensitivity for the residual `Arabia14n` case is:

```bash
python scripts/run_grasp_vnd_arabia_sensitivity.py
```

It writes `experiments/runs/grasp_vnd_arabia14n_sensitivity_runs.csv` and
`experiments/runs/grasp_vnd_arabia14n_sensitivity_summary.csv`.

Current smoke-scale algorithm outputs can be normalized and compared with:

```bash
python scripts/compare_smoke_algorithms.py
```

It writes `experiments/runs/algorithm_smoke_comparison.csv` and
`experiments/runs/algorithm_smoke_comparison_summary.csv`. This comparison is
exploratory and uses the `new_heuristic_result` evidence label.

The first CaRS variation, arbitrary authorized return-city sets, is documented
in `docs/theory/arbitrary_return_cities_variant.md` and can be smoke-tested with:

```bash
python scripts/run_return_set_variation_smoke.py
```

It writes `experiments/runs/return_set_variation_smoke.csv`.

The configured return-set variation smoke with one GRASP+VND heuristic pass is:

```bash
python scripts/run_return_set_variation_smoke.py \
  --scenario-config experiments/protocols/return_set_variation_explicit_v1.json \
  --heuristic grasp_vnd \
  --heuristic-runs 1 \
  --heuristic-budget 600 \
  --heuristic-iterations 10 \
  --output experiments/runs/return_set_variation_config_heuristic_smoke.csv
```

It writes exact rows labeled `new_variant_exact_result` and heuristic rows
labeled `new_variant_heuristic_result`. Treat this as a variant smoke, not a
competitive benchmark.

The multi-seed return-set variation replication is documented in
`docs/reproducibility/return-set-variation-replication-report.md` and can be
regenerated with:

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

This remains a small non-Euclidean variant replication, not a full algorithm
selection study.

The paired GRASP+VND versus ILS comparison on the same return-set scenarios is
documented in
`docs/reproducibility/return-set-variation-heuristic-comparison-report.md` and
can be regenerated with:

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

This is `new_variant_heuristic_result`: ILS is a required comparator for
future return-set studies, while GRASP+VND remains better on the constrained
`start_only` scenario in this small protocol.

The six-instance, two-budget return-set extension is documented in
`docs/reproducibility/return-set-variation-budget-extension-report.md`. It
expands the GRASP+VND versus ILS comparison to six non-Euclidean instances up to
12 cities and budgets 600 and 1200. The result preserves the same qualitative
split: ILS is stronger on flexible return-set scenarios, while GRASP+VND is
stronger on `start_only`.

The full exact-known non-Euclidean return-set protocol is documented in
`docs/reproducibility/return-set-variation-full17-report.md`. It uses the
dynamic scenario config
`experiments/protocols/return_set_variation_dynamic_v1.json`, spans 17
instances up to 14 cities, and keeps budgets 600 and 1200. It supports
scenario-specific heuristic interpretation rather than a universal return-set
baseline: ILS is stronger on flexible and near-paper return sets; GRASP+VND is
stronger on highly constrained `start_only`.

The statistical addendum is
`docs/reproducibility/return-set-variation-full17-statistics-report.md`. It
adds paired sign tests with Holm correction and deterministic bootstrap
intervals for the full 17-instance return-set protocol.

## GLPK

`glpsol` was installed locally from GNU GLPK 5.0 under:

```text
/home/deveras/.local/opt/glpk-5.0
```

The executable is symlinked at `/home/deveras/.local/bin/glpsol`.
