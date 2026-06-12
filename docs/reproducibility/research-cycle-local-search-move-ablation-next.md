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
- `cycle_owned_files` Files expected to belong to this cycle: `docs/reproducibility/research-cycle-local-search-move-ablation-next.md`; implementation files `src/graph_optimization/local_search.py`, `src/graph_optimization/__init__.py`, and `scripts/run_local_search_ablation.py`; focused tests `tests/test_local_search.py` and `tests/test_local_search_ablation_runner.py`; smoke outputs `experiments/runs/local_search_move_ablation_next_runs.csv`, `experiments/runs/local_search_move_ablation_next_by_instance.csv`, and `experiments/runs/local_search_move_ablation_next_summary.csv`; pairwise outputs `experiments/runs/local_search_move_ablation_next_pairwise_runs.csv`, `experiments/runs/local_search_move_ablation_next_pairwise_by_instance.csv`, and `experiments/runs/local_search_move_ablation_next_pairwise_summary.csv`; report `docs/reproducibility/local-search-two-opt-segment-reopt-smoke-report.md`.
- `out_of_scope_dirty_entries` Existing dirty worktree entries explicitly out of scope: none before cycle execution; post-execution dirty entries belong to this cycle.

## Scientific Boundary

- `benchmark_framing_status` Benchmark framing status: original_benchmark_inspired_by_sbpo2025
- `benchmark_framing_report` Benchmark framing report: `docs/reproducibility/original-benchmark-framing.md`; active cycle evidence is local/original benchmark evidence, not original GLPK or Euclidean-environment equivalence.
- `sbpo_semantics_touched` Base SBPO-inspired semantics touched: no
- `variation_semantics_touched` New variation semantics touched: no
- `rust_or_exact_semantics_touched` Rust exact/parser semantics touched: no
- `euclidean_use_policy` Euclidean rows used: no Euclidean rows for the starter; diagnostic-only, local-semantics-only, or evidence-acquisition only in future work unless primary-source evidence establishes paper-equivalent `EUC_2D`/`VECTOR` semantics.
- `primary_validation_track` Primary validation track: non-Euclidean explicit-matrix instances
- `planned_evidence_label` Evidence label planned for raw rows: diagnostic_evidence

## Hypothesis and Failure Mode

- `candidate_id` Hypothesis registry candidate id: ls_two_opt_segment_reopt
- `hypothesis` Hypothesis: a route 2-opt move followed immediately by fixed-route car/segment reoptimization can reduce exact gap versus a route-only 2-opt local-search control on the three-instance non-Euclidean exact-anchored smoke, without changing SBPO-compatible semantics.
- `expected_mechanism` Expected mechanism: reversing a route subsequence changes edge order, and fixed-route DP then reoptimizes car and rental-segment assignments for the changed route. This exposes route-car improvements that route-only 2-opt leaves hidden.
- `failure_mode` Failure mode: the fixed-route DP reoptimization may consume substantially more `solution_cost_calls`, may still leave large exact gaps, or may improve only the deterministic sequential-start smoke without transferring to metaheuristic integration.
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
- `operators` New or changed operators: add `two_opt_segment_reopt`, a composite local-search neighborhood that applies each public `two_opt` route candidate and then calls fixed-route car/segment reoptimization through the existing DP helper before candidate evaluation.
- `parser_evaluator_exact_changes` Parser/evaluator/exact changes: none planned; this is a local-search contribution, not a semantic change.
- `repair_or_infeasibility_handling` Repair or infeasibility handling: reject infeasible moves or repair through existing validation and fixed-route segment reoptimization; authorized return-city constraints remain mandatory.
- `seed_policy` Randomness and seed policy: deterministic move and runner tests; raw smoke rows record fixed seed `20260612` for contract compatibility, but no stochastic choice is used.
- `budget_and_stopping` Budget and stopping criterion: hard `solution_cost_calls` budget `600`, `passes=2`, identical candidate/control budget, deterministic one-run smoke per instance/configuration.
- `expected_outputs` Expected output files: raw: `experiments/runs/local_search_move_ablation_next_runs.csv`; by-instance: `experiments/runs/local_search_move_ablation_next_by_instance.csv`; summary: `experiments/runs/local_search_move_ablation_next_summary.csv`; pairwise runs: `experiments/runs/local_search_move_ablation_next_pairwise_runs.csv`; pairwise by-instance: `experiments/runs/local_search_move_ablation_next_pairwise_by_instance.csv`; pairwise summary: `experiments/runs/local_search_move_ablation_next_pairwise_summary.csv`; report: `docs/reproducibility/local-search-two-opt-segment-reopt-smoke-report.md`.

## Required Tests

- `unit_tests` Unit tests: focused tests cover `two_opt_segment_reopt` candidate generation, fixed-route reoptimization evaluation accounting, zero-DP-budget no-op behavior, public-neighborhood execution on a non-Euclidean instance, and selected-config runner output.
- `regression_tests` Regression tests: existing local-search tests pass; `scripts/run_local_search_ablation.py` still defaults to historical all-config output while adding selected-config and by-instance support.
- `readiness_preflight_command` Research-cycle readiness preflight command: python scripts/check_research_cycle_readiness.py docs/reproducibility/research-cycle-local-search-move-ablation-next.md
- `focused_smoke_command` Focused smoke command: first run `PYTHONPATH=src python -m unittest tests.test_local_search tests.test_local_search_ablation_runner`; then run the exact-anchored isolated ablation against the no-new-move control with `PYTHONPATH=src python scripts/run_local_search_ablation.py --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car --passes 2 --max-evaluations 600 --protocol-label local_search_move_ablation_next --evidence-label diagnostic_evidence --analysis-scope local_search_move_ablation_next --budget-note hard_solution_cost_call_local_search_move_ablation_next --run 0 --seed 20260612 --config local_search_no_new_move_control --config two_opt_segment_reopt --output experiments/runs/local_search_move_ablation_next_runs.csv --instance-output experiments/runs/local_search_move_ablation_next_by_instance.csv --summary-output experiments/runs/local_search_move_ablation_next_summary.csv`; emitted pairwise command: `PYTHONPATH=src python scripts/analyze_config_pairwise.py --input experiments/runs/local_search_move_ablation_next_runs.csv --pair two_opt_segment_reopt_vs_local_search_no_new_move_control:local_search:two_opt_segment_reopt:local_search:local_search_no_new_move_control --protocol-label local_search_move_ablation_next_pairwise --evidence-label diagnostic_evidence --analysis-scope local_search_move_ablation_next_pairwise --output experiments/runs/local_search_move_ablation_next_pairwise_runs.csv --instance-output experiments/runs/local_search_move_ablation_next_pairwise_by_instance.csv --summary-output experiments/runs/local_search_move_ablation_next_pairwise_summary.csv`.
- `full_python_command` Full Python command: PYTHONPATH=src python -m unittest discover -s tests
- `rust_command_or_not_required` Rust command if Rust/parser/exact semantics are touched: not required unless Rust/parser/exact semantics are touched
- `hygiene_validator_command` Hygiene validator command: python scripts/validate_reproducibility_hygiene.py --include-csv --json

## Result Artifacts

- `raw_csv` Raw CSV: `experiments/runs/local_search_move_ablation_next_runs.csv`
- `summary_csv` Summary CSV: `experiments/runs/local_search_move_ablation_next_summary.csv`
- `pairwise_csv_when_controlled` Pairwise CSV when controlled: `experiments/runs/local_search_move_ablation_next_pairwise_runs.csv`, `experiments/runs/local_search_move_ablation_next_pairwise_by_instance.csv`, `experiments/runs/local_search_move_ablation_next_pairwise_summary.csv`
- `report_path` Report path: docs/reproducibility/local-search-two-opt-segment-reopt-smoke-report.md
- `roadmap_update` Roadmap update: executed local-search smoke decision added to `docs/reproducibility/next-session-roadmap.md`.
- `artifact_index_update` Artifact-index update: report, script/test files, and output CSVs added to `docs/reproducibility/reproducibility-artifact-index.md`.

## Executed Smoke Summary

- `raw_rows` Raw run rows: 6
- `by_instance_rows` By-instance rows: 6
- `summary_rows` Summary rows: 2
- `pairwise_run_rows` Pairwise run rows: 3
- `pairwise_instance_rows` Pairwise instance rows: 3
- `pairwise_summary_rows` Pairwise summary rows: 1
- `status_summary` Status summary: all rows are `ok`; no over-budget or budget-exhausted row was reported.
- `candidate_vs_control` Candidate `two_opt_segment_reopt` vs `local_search_no_new_move_control`: 3 candidate wins, 0 control wins, 0 ties; mean exact-gap delta is -190.120255 percentage points and median exact-gap delta is -212.050079 percentage points.
- `candidate_cost_summary` Candidate mean cost is 825.0 with mean exact gap 28.373247%; control mean cost is 2059.0 with mean exact gap 218.493502%.
- `evaluation_overhead` Candidate uses more evaluations than the control: mean 154.0 vs 7.333333 `solution_cost_calls`.
- `decision` Decision: keep `two_opt_segment_reopt` as a positive isolated local-search candidate for confirmation, but do not promote it into ILS, GRASP+VND, memetic search, or a default local-search bundle from this three-instance deterministic smoke.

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

- `commands_recorded` Commands recorded exactly: yes; focused tests, smoke command, pairwise command, readiness command, hygiene validator, and full Python suite command are recorded in this cycle record or report.
- `seeds_budget_scenarios_outputs_recorded` Seeds, budget, scenarios, and output paths recorded: yes; deterministic seed field `20260612`, hard budget `600`, `passes=2`, three non-Euclidean smoke instances, exact reference source, raw output, by-instance output, summary output, and pairwise outputs are recorded.
- `outputs_saved` Raw and processed outputs saved: yes; raw, by-instance, summary, pairwise raw, pairwise by-instance, and pairwise summary CSVs were generated.
- `evidence_labels_checked` Evidence labels checked: yes; smoke and pairwise rows use `diagnostic_evidence`.
- `pairwise_comparison_when_controlled` Pairwise comparison included when a control is used: yes; candidate `two_opt_segment_reopt` is compared against `local_search_no_new_move_control`.
- `focused_tests_run` Focused tests run: yes; `PYTHONPATH=src python -m unittest tests.test_local_search tests.test_local_search_ablation_runner` passed.
- `full_python_suite_run` Full Python suite run: yes; `PYTHONPATH=src python -m unittest discover -s tests` passed after report creation.
- `rust_tests_run_or_not_required` Rust tests run or explicitly not required: not required
- `hygiene_validator_run` Hygiene validator run: yes; `python scripts/validate_reproducibility_hygiene.py --include-csv --json` passed after report creation.
- `roadmap_and_artifact_index_updated` Roadmap and artifact index updated: yes; local-search decision, report, and output CSVs are listed.
- `dirty_worktree_scope_listed` Dirty worktree scope listed: yes; all post-execution dirty entries belong to this cycle before commit.
