# Research Cycle Record: local-search-move-ablation-next

Date: 2026-06-12

Evidence class: `diagnostic_evidence` until result rows justify a more specific label.

Machine-readable template contract:

```text
experiments/protocols/research_cycle_record_template_v1.json
```

## Cycle Header

- Owner/session: next-session-starter
- `cycle_label` Cycle label: local-search-move-ablation-next
- `date` Date: 2026-06-12
- `research_axis` Research axis: local_search
- `gate_followed` Gate followed: docs/reproducibility/local-search-move-ablation-gate.md
- `cycle_owned_files` Files expected to belong to this cycle: this starter record; future cycle may own one local-search implementation change, focused tests in `tests/test_local_search.py`, a smoke protocol or command, CSV outputs, and an interpretation report.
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

- `candidate_id` Hypothesis registry candidate id: TBD; choose one candidate_id from `ls_segment_boundary_shift`, `ls_two_opt_segment_reopt`; inspect `python scripts/inspect_research_hypotheses.py --queued-cycle local_search_move_ablation_next`
- `hypothesis` Hypothesis: one named local move, measured in isolation, can reduce exact gap or repair overhead without changing SBPO-compatible semantics when compared with the current local-search control.
- `expected_mechanism` Expected mechanism: a route move followed by fixed-route segment reoptimization, or a restricted segment/return-point move, should expose improvement opportunities that edge-only car changes miss while keeping feasibility checks simple.
- `failure_mode` Failure mode: the move may create costly repair churn, duplicate existing VND behavior, or improve only a toy case without improving exact-anchored smoke results.
- `falsification_signal` Diagnostic signal that would falsify or weaken the hypothesis: the isolated smoke has worse mean and median gap than the control, paired direction is mostly negative, or unit tests reveal ambiguous feasibility semantics.
- `broader_followup_threshold` Minimum result needed to justify a broader follow-up: all focused tests pass, all smoke rows `ok`, exact references are present, and the move does not degrade both mean and median gap against the no-new-move control.

## Baselines and Controls

- `baseline_manifest` Baseline manifest consulted: experiments/baselines/baseline_manifest.json
- `global_control_registry` Global control registry: use `control_registry.heuristic_controls`; available global controls are `ils_p2_block_default`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1`, while isolated move smoke can use a narrower local-search control with explicit justification.
- `scoped_variant_comparators` Scoped variant comparators available: consult `control_registry.scoped_variant_comparators`; currently `asymmetric_travel_grasp_vnd_r10_b600_b1200` applies only when the local-search move is evaluated inside that exact asymmetric-travel scope and is not a global CaRS baseline.
- `scoped_comparator_use_policy` Scoped comparator use policy: do not treat scoped variant comparators as evidence for the default SBPO-compatible local-search move or as a global CaRS baseline.
- `selected_controls` Current controls selected: `local_search_no_new_move_control`, `ils_p2_block_default_for_later_integration` from queued cycle `local_search_move_ablation_next` orientation_contract in `experiments/protocols/research_cycle_queue_v1.json`.
- `control_relevance` Reason each control is relevant: compare the named move against `local_search_no_new_move_control`; use `ils_p2_block_default` only for later metaheuristic integration, not as the isolated local-search control.
- `exact_reference_artifact` Exact reference artifact: `rust_exact_noneuclidean_upto14` in `experiments/baselines/baseline_manifest.json`, backed by `experiments/runs/rust_exact_noneuclidean_upto14.csv`.
- `omitted_control_justification` If a current control is omitted, justify why: `memetic_p50_lp1` may be omitted from isolated move smoke because it does not isolate the local move; include it only in a later metaheuristic comparison if the move is integrated.

## Validation Set

- `instance_class` Instance class: noneuclidean
- `instance_paths` Instance paths: start with `data/instances/noneuclidean/Mauritania10n.car`, `data/instances/noneuclidean/Colombia11n.car`, and `data/instances/noneuclidean/Angola12n.car`; expand only after unit semantics and isolated smoke pass.
- `max_city_count` Maximum city count: 12 for isolated smoke, 14 for any exact-anchored confirmation.
- `exact_reference_policy` Exact reference policy: use `experiments/runs/rust_exact_noneuclidean_upto14.csv` when exact gaps are reported; do not report exact gaps from heuristic-only evidence.
- `scenario_or_config_path` Scenario/config path, if any: `experiments/protocols/research_cycle_queue_v1.json` queued cycle `local_search_move_ablation_next` orientation_contract; first artifact: one named move definition plus focused toy-instance tests before any integration.
- `skip_exact_policy` Skip-exact policy, if any: do not use `--skip-exact` for the isolated move smoke; if a later heuristic-only integration uses skip_exact, leave exact gap fields blank and do not make exact-gap claims.

## Metrics Contract

- `metrics_contract_report` Metrics contract report: `docs/reproducibility/experiment-metrics-contract.md`
- `metrics_contract_protocol` Metrics contract protocol: `experiments/protocols/experiment_metrics_contract_v1.json`
- `required_metric_families` Required metric families: raw runs; by-instance; summary; pairwise when controlled; instance-class behavior; report.
- `time_to_best_policy` Time-to-best policy: record `time_to_best_s` or `evaluations_to_best` for new stochastic runners when exposed; otherwise record an unavailable reason and do not treat missing values as zero.
- `exact_gap_metric_policy` Exact-gap metric policy: compute `gap_to_exact_percent` only against enabled exact references for the same semantics; leave exact-gap fields blank for heuristic-only or `skip_exact` outputs.
- `statistical_comparison_policy` Statistical comparison policy: include paired direction counts for controlled comparisons; add sign test, confidence interval, or explicit smoke-scale limitation when paired sample size allows.

## Implementation Plan

- `representation` Representation: reuse the existing solution representation and derived rental segments; the move must accept and return a normal validated CaRS solution.
- `operators` New or changed operators: choose exactly one move family first, such as restricted return-point shift, segment-level car swap with repair, or `2-opt`/relocate followed by fixed-route segment reoptimization.
- `parser_evaluator_exact_changes` Parser/evaluator/exact changes: none planned; this is a local-search contribution, not a semantic change.
- `repair_or_infeasibility_handling` Repair or infeasibility handling: reject infeasible moves or repair through existing validation and fixed-route segment reoptimization; authorized return-city constraints remain mandatory.
- `seed_policy` Randomness and seed policy: deterministic move tests first; if stochastic tie-breaking is introduced, use fixed seed base `20260612`.
- `budget_and_stopping` Budget and stopping criterion: use hard `solution_cost_calls` and identical candidate/control budgets for any isolated comparison.
- `expected_outputs` Expected output files: raw: `experiments/runs/local_search_move_ablation_next_runs.csv`; by-instance: `experiments/runs/local_search_move_ablation_next_by_instance.csv`; summary: `experiments/runs/local_search_move_ablation_next_summary.csv`; pairwise runs: `experiments/runs/local_search_move_ablation_next_pairwise_runs.csv`; pairwise by-instance: `experiments/runs/local_search_move_ablation_next_pairwise_by_instance.csv`; pairwise summary: `experiments/runs/local_search_move_ablation_next_pairwise_summary.csv`; plus a report under `docs/reproducibility/`.

## Required Tests

- `unit_tests` Unit tests: add focused toy-instance tests for improvement, no-op, infeasible or repaired move, and preservation of all-cars-available SBPO-compatible semantics.
- `regression_tests` Regression tests: keep existing local-search tests passing and keep existing hard-budget control labels runnable unchanged.
- `readiness_preflight_command` Research-cycle readiness preflight command: python scripts/check_research_cycle_readiness.py docs/reproducibility/research-cycle-local-search-move-ablation-next.md
- `focused_smoke_command` Focused smoke command: define one move label, run `PYTHONPATH=src python -m unittest tests.test_local_search`, then run an exact-anchored isolated ablation against the no-new-move control.
- `full_python_command` Full Python command: PYTHONPATH=src python -m unittest discover -s tests
- `rust_command_or_not_required` Rust command if Rust/parser/exact semantics are touched: not required unless Rust/parser/exact semantics are touched
- `hygiene_validator_command` Hygiene validator command: python scripts/validate_reproducibility_hygiene.py --include-csv --json

## Result Artifacts

- `raw_csv` Raw CSV: planned `experiments/runs/local_search_move_ablation_next_runs.csv`
- `summary_csv` Summary CSV: planned `experiments/runs/local_search_move_ablation_next_summary.csv`
- `pairwise_csv_when_controlled` Pairwise CSV when controlled: planned `experiments/runs/local_search_move_ablation_next_pairwise_runs.csv`, `experiments/runs/local_search_move_ablation_next_pairwise_by_instance.csv`, `experiments/runs/local_search_move_ablation_next_pairwise_summary.csv`
- `report_path` Report path: docs/reproducibility/research-cycle-local-search-move-ablation-next-report.md
- `roadmap_update` Roadmap update: add a decision only after isolated smoke results; this starter is listed as a next-session starting point.
- `artifact_index_update` Artifact-index update: this starter record is listed in `docs/reproducibility/reproducibility-artifact-index.md`.

## Interpretation Boundary

- `allowed_claims_if_successful` Allowed Claims If Successful: if executed and labeled appropriately, claim only isolated diagnostic evidence for the named move on the specified non-Euclidean instances, budgets, seeds, and control.
- `forbidden_claims` What this cycle cannot claim:
  - Do not claim the broad project objective is complete from one cycle record.
  - Do not claim Euclidean reproduction is complete.
  - Do not claim local Euclidean costs below paper values are improvements on the same paper instances.
  - Do not promote a heuristic baseline from a smoke-only cycle.
  - Do not report exact gaps from heuristic-only evidence.
  - Do not label new variant results as SBPO 2025 reproduction.
  - Do not claim the local memetic implementation is the unavailable original SBPO 2025 memetic implementation.
- `exact_gap_policy` How exact gaps are computed or why they are absent: compute exact gaps only against `experiments/runs/rust_exact_noneuclidean_upto14.csv` or enabled non-Euclidean DP references; do not report exact gaps from heuristic-only evidence.
- `euclidean_policy` How Euclidean evidence is handled: diagnostic only unless primary EUC_2D/VECTOR evidence is obtained
- `remaining_hypotheses` Which claims remain hypotheses: value inside ILS, GRASP+VND, memetic search, variants, and Euclidean settings remains unproven until separate integration evidence exists.

## Closeout Checklist

- `commands_recorded` Commands recorded exactly: starter only; execution commands must be recorded in the future report.
- `seeds_budget_scenarios_outputs_recorded` Seeds, budget, scenarios, and output paths recorded: planned seeds, budget policy, smoke instances, and output paths are inherited from the queue orientation_contract; future execution must record exact command arguments.
- `outputs_saved` Raw and processed outputs saved: no, this starter does not execute results.
- `evidence_labels_checked` Evidence labels checked: starter uses `diagnostic_evidence`; future rows must be checked before interpretation.
- `pairwise_comparison_when_controlled` Pairwise comparison included when a control is used: no
- `focused_tests_run` Focused tests run: no
- `full_python_suite_run` Full Python suite run: no
- `rust_tests_run_or_not_required` Rust tests run or explicitly not required: not required
- `hygiene_validator_run` Hygiene validator run: no
- `roadmap_and_artifact_index_updated` Roadmap and artifact index updated: starter record is intended to be listed in both; verify with the hygiene validator.
- `dirty_worktree_scope_listed` Dirty worktree scope listed: partial starter scope listed; execution cycle must refresh from `git status --short`.
