# Research Cycle Record: next-metaheuristic-experiment

Date: 2026-06-12

Evidence class: `diagnostic_evidence` until result rows justify a more specific label.

Machine-readable template contract:

```text
experiments/protocols/research_cycle_record_template_v1.json
```

## Cycle Header

- Owner/session: next-session-starter
- `cycle_label` Cycle label: next-metaheuristic-experiment
- `date` Date: 2026-06-12
- `research_axis` Research axis: metaheuristics
- `gate_followed` Gate followed: docs/reproducibility/metaheuristic-experiment-gate.md
- `cycle_owned_files` Files expected to belong to this cycle: this starter record; future cycle may own a new metaheuristic implementation module, focused tests, protocol JSON, CSV outputs under `experiments/runs/`, and an interpretation report.
- `out_of_scope_dirty_entries` Existing dirty worktree entries explicitly out of scope: pre-existing broad project changes and historical experiment outputs not required by this starter record; list exact dirty entries again at execution time.

## Scientific Boundary

- `benchmark_framing_status` Benchmark framing status: original_benchmark_inspired_by_sbpo2025
- `benchmark_framing_report` Benchmark framing report: `docs/reproducibility/original-benchmark-framing.md`; active cycle evidence is local/original benchmark evidence, not original GLPK or Euclidean-environment equivalence.
- `sbpo_semantics_touched` Base SBPO-inspired semantics touched: no
- `variation_semantics_touched` New variation semantics touched: no
- `rust_or_exact_semantics_touched` Rust exact/parser semantics touched: no
- `euclidean_use_policy` Euclidean rows used: no Euclidean rows for the starter; diagnostic-only or evidence-acquisition only in future work until the EUC_2D/VECTOR blocker is resolved.
- `primary_validation_track` Primary validation track: non-Euclidean explicit-matrix instances
- `planned_evidence_label` Evidence label planned for raw rows: diagnostic_evidence

## Hypothesis and Failure Mode

- `candidate_id` Hypothesis registry candidate id: TBD; choose one candidate_id from `mh_gvns_route_segment_order`, `mh_grasp_car_aware_construction`; inspect `python scripts/inspect_research_hypotheses.py --queued-cycle next_metaheuristic_experiment`
- `hypothesis` Hypothesis: a bounded structural destroy/repair or GVNS-style metaheuristic that rebuilds route blocks and rental segments jointly can improve mean and median exact gap over at least one current control under equal `solution_cost_calls` budgets on the non-Euclidean exact-known track.
- `expected_mechanism` Expected mechanism: route-block removal/reinsertion plus fixed-route car/segment reoptimization should escape segment-boundary patterns that simple scalar ILS acceptance changes and segment-cost removal variants did not improve reliably.
- `failure_mode` Failure mode: the extra reconstruction overhead may spend evaluations without improving route quality, or may duplicate behavior already captured by `ils_p2_block_default`.
- `falsification_signal` Diagnostic signal that would falsify or weaken the hypothesis: on the exact-anchored smoke, both mean and median exact gap degrade against `ils_p2_block_default` and paired direction is worse on most paired runs.
- `broader_followup_threshold` Minimum result needed to justify a broader follow-up: all rows `ok`, exact references present, no over-budget rows, and at least one budget where mean or median gap does not degrade against `ils_p2_block_default` while paired evidence is not contradictory.

## Baselines and Controls

- `baseline_manifest` Baseline manifest consulted: experiments/baselines/baseline_manifest.json
- `global_control_registry` Global control registry: use `control_registry.heuristic_controls`; required global controls remain `ils_p2_block_default`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1`.
- `scoped_variant_comparators` Scoped variant comparators available: consult `control_registry.scoped_variant_comparators`; currently `asymmetric_travel_grasp_vnd_r10_b600_b1200` is available only for its asymmetric-travel scope and is not a global CaRS baseline.
- `scoped_comparator_use_policy` Scoped comparator use policy: do not replace the global controls with a scoped comparator unless the report states a variation-specific protocol; never treat it as a global CaRS baseline.
- `selected_controls` Current controls selected: `ils_p2_block_default`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1` from the `research_cycle_queue_v1.json` execution_template and the baseline manifest.
- `control_relevance` Reason each control is relevant: `ils_p2_block_default` is the current best hard-budget heuristic control; `grasp_rcl2_lsp1` is the historical GRASP+VND comparator; `memetic_p50_lp1` preserves continuity with the local memetic comparator while not treating it as the original SBPO implementation.
- `exact_reference_artifact` Exact reference artifact: `rust_exact_noneuclidean_upto14` in `experiments/baselines/baseline_manifest.json`, backed by `experiments/runs/rust_exact_noneuclidean_upto14.csv`.
- `omitted_control_justification` If a current control is omitted, justify why: no omission is planned for confirmation; a first three-instance smoke may use only `ils_p2_block_default` if runtime is the limiting risk, but that would remain diagnostic-only.

## Validation Set

- `instance_class` Instance class: noneuclidean
- `instance_paths` Instance paths: start with `data/instances/noneuclidean/Mauritania10n.car`, `data/instances/noneuclidean/Colombia11n.car`, and `data/instances/noneuclidean/Angola12n.car`; expand to the 17 exact-known non-Euclidean instances up to 14 cities only after smoke evidence passes.
- `max_city_count` Maximum city count: 12 for the first smoke, 14 for exact-anchored confirmation.
- `exact_reference_policy` Exact reference policy: keep exact references enabled where feasible; queue execution_template exact_source is `experiments/runs/rust_exact_noneuclidean_upto14.csv`.
- `scenario_or_config_path` Scenario/config path, if any: `experiments/protocols/research_cycle_queue_v1.json` now carries the `execution_template` for this starter, including smoke instances, controls, budget, seed base, exact source, outputs, and evidence label before execution.
- `skip_exact_policy` Skip-exact policy, if any: do not use `--skip-exact` in the first smoke or confirmation; if a later heuristic-only expansion uses skip_exact, leave exact gap fields blank and do not make exact-gap claims.

## Metrics Contract

- `metrics_contract_report` Metrics contract report: `docs/reproducibility/experiment-metrics-contract.md`
- `metrics_contract_protocol` Metrics contract protocol: `experiments/protocols/experiment_metrics_contract_v1.json`
- `required_metric_families` Required metric families: raw runs; by-instance; summary; pairwise when controlled; instance-class behavior; report.
- `time_to_best_policy` Time-to-best policy: record `time_to_best_s` or `evaluations_to_best` for new stochastic runners when exposed; otherwise record an unavailable reason and do not treat missing values as zero.
- `exact_gap_metric_policy` Exact-gap metric policy: compute `gap_to_exact_percent` only against enabled exact references for the same semantics; leave exact-gap fields blank for heuristic-only or `skip_exact` outputs.
- `statistical_comparison_policy` Statistical comparison policy: include paired direction counts for controlled comparisons; add sign test, confidence interval, or explicit smoke-scale limitation when paired sample size allows.

## Implementation Plan

- `representation` Representation: reuse the existing tour plus per-edge car assignment and derived rental-segment representation; do not introduce a new instance format.
- `operators` New or changed operators: one structural candidate only, preferably a route-block destroy/repair or GVNS neighborhood sequence that explicitly rebuilds route blocks and rental segments; avoid another scalar-only acceptance or RCL-size tweak.
- `parser_evaluator_exact_changes` Parser/evaluator/exact changes: none planned; any parser, evaluator, or exact-solver semantic change requires a separate theory or variation gate.
- `repair_or_infeasibility_handling` Repair or infeasibility handling: use existing solution validation and fixed-route car/segment reoptimization where possible; rejected or repaired moves must preserve authorized return cities.
- `seed_policy` Randomness and seed policy: fixed seed base `20260612` from the queue execution_template with deterministic per-instance, per-run derivation; 3 runs per instance for smoke and at least 10 runs per instance for confirmation.
- `budget_and_stopping` Budget and stopping criterion: hard `solution_cost_calls` budget(s): 600 for smoke; runs per instance: 3; budget_note: `hard_solution_cost_call_next_metaheuristic_experiment_smoke`; confirmation should include budgets 600 and 1200 unless a stronger documented budget replaces them.
- `expected_outputs` Expected output files: raw `experiments/runs/next_metaheuristic_experiment_smoke_runs.csv`; by-instance `experiments/runs/next_metaheuristic_experiment_smoke_by_instance.csv`; summary `experiments/runs/next_metaheuristic_experiment_smoke_summary.csv`; pairwise runs `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_runs.csv`; pairwise by-instance `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_by_instance.csv`; pairwise summary `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_summary.csv`; plus a report under `docs/reproducibility/`.

## Required Tests

- `unit_tests` Unit tests: add focused tests for the new construction, perturbation, acceptance, destroy/repair, or recombination rule, plus deterministic seed behavior if stochastic.
- `regression_tests` Regression tests: keep existing labels `ils_p2_block_default`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1` runnable unchanged.
- `readiness_preflight_command` Research-cycle readiness preflight command: python scripts/check_research_cycle_readiness.py docs/reproducibility/research-cycle-next-metaheuristic-experiment.md
- `focused_smoke_command` Focused smoke command: generate the exact three-instance non-Euclidean smoke and pairwise commands with `python scripts/inspect_research_cycle_queue.py --next --candidate-algorithm <ils|grasp_vnd|memetic> --candidate-config <candidate-config>`, then execute the emitted `run_hard_budget_sweep.py` command followed by the emitted `analyze_config_pairwise.py` command.
- `full_python_command` Full Python command: PYTHONPATH=src python -m unittest discover -s tests
- `rust_command_or_not_required` Rust command if Rust/parser/exact semantics are touched: not required unless Rust/parser/exact semantics are touched
- `hygiene_validator_command` Hygiene validator command: python scripts/validate_reproducibility_hygiene.py --include-csv --json

## Result Artifacts

- `raw_csv` Raw CSV: planned `experiments/runs/next_metaheuristic_experiment_smoke_runs.csv`
- `summary_csv` Summary CSV: planned `experiments/runs/next_metaheuristic_experiment_smoke_summary.csv`
- `pairwise_csv_when_controlled` Pairwise CSV when controlled: planned `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_runs.csv`, `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_by_instance.csv`, and `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_summary.csv`
- `report_path` Report path: docs/reproducibility/research-cycle-next-metaheuristic-experiment-report.md
- `roadmap_update` Roadmap update: add or revise a decision only after executed results; this starter is listed as a next-session starting point.
- `artifact_index_update` Artifact-index update: this starter record is listed in `docs/reproducibility/reproducibility-artifact-index.md`.

## Interpretation Boundary

- `allowed_claims_if_successful` Allowed Claims If Successful: if executed and labeled appropriately, claim only that the tested candidate produced diagnostic or new heuristic evidence on the specified non-Euclidean instances, budgets, seeds, and controls.
- `forbidden_claims` What this cycle cannot claim:
  - Do not claim the broad project objective is complete from one cycle record.
  - Do not claim Euclidean reproduction is complete.
  - Do not claim local Euclidean costs below paper values are improvements on the same paper instances.
  - Do not promote a heuristic baseline from a smoke-only cycle.
  - Do not report exact gaps from heuristic-only evidence.
  - Do not label new variant results as SBPO 2025 reproduction.
  - Do not claim the local memetic implementation is the unavailable original SBPO 2025 memetic implementation.
- `exact_gap_policy` How exact gaps are computed or why they are absent: compute exact gaps only when exact references from the non-Euclidean exact-known artifact or enabled DP are present; do not report exact gaps from heuristic-only evidence.
- `euclidean_policy` How Euclidean evidence is handled: diagnostic only unless primary EUC_2D/VECTOR evidence is obtained
- `remaining_hypotheses` Which claims remain hypotheses: baseline replacement, cross-instance dominance, and transfer to Euclidean or variant settings remain hypotheses until separate evidence exists.

## Closeout Checklist

- `commands_recorded` Commands recorded exactly: starter only; execution commands must be recorded in the future report.
- `seeds_budget_scenarios_outputs_recorded` Seeds, budget, scenarios, and output paths recorded: planned seeds, budget, smoke instances, and output paths are inherited from the queue execution_template; future execution must record exact command arguments.
- `outputs_saved` Raw and processed outputs saved: no, this starter does not execute results.
- `evidence_labels_checked` Evidence labels checked: starter uses `diagnostic_evidence`; future rows must be checked before interpretation.
- `pairwise_comparison_when_controlled` Pairwise comparison included when a control is used: no
- `focused_tests_run` Focused tests run: no
- `full_python_suite_run` Full Python suite run: no
- `rust_tests_run_or_not_required` Rust tests run or explicitly not required: not required
- `hygiene_validator_run` Hygiene validator run: no
- `roadmap_and_artifact_index_updated` Roadmap and artifact index updated: starter record is intended to be listed in both; verify with the hygiene validator.
- `dirty_worktree_scope_listed` Dirty worktree scope listed: partial starter scope listed; execution cycle must refresh from `git status --short`.
