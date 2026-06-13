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
- `cycle_owned_files` Files expected to belong to this cycle: `docs/reproducibility/research-cycle-next-metaheuristic-experiment.md`; smoke outputs `experiments/runs/next_metaheuristic_experiment_smoke_runs.csv`, `experiments/runs/next_metaheuristic_experiment_smoke_by_instance.csv`, `experiments/runs/next_metaheuristic_experiment_smoke_summary.csv`; pairwise outputs `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_runs.csv`, `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_by_instance.csv`, `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_summary.csv`; report `docs/reproducibility/next-metaheuristic-experiment-smoke-report.md`.
- `out_of_scope_dirty_entries` Existing dirty worktree entries explicitly out of scope: none before executing smoke commands; post-execution dirty entries belong to this cycle.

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

- `candidate_id` Hypothesis registry candidate id: mh_gvns_route_segment_order
- `hypothesis` Hypothesis: the executable `ils_candidate_route_block_regret` ALNS route-block regret profile is a first operational test for the `mh_gvns_route_segment_order` hypothesis; under the same hard `solution_cost_calls` budget, it should match or improve at least one current control on the three-instance non-Euclidean exact-anchored smoke.
- `expected_mechanism` Expected mechanism: route-block regret removal and repair perturbs the Hamiltonian route at a larger structural scale than scalar ILS acceptance changes, then existing local improvement and route/car evaluation rebuild feasible rental-segment consequences without changing parser, evaluator, exact, or Euclidean semantics.
- `failure_mode` Failure mode: the candidate duplicates the behavior of `ils_p2_block_default`, loses paired runs against all selected controls, worsens exact gaps on the smoke set, or exhausts the hard budget without useful route/segment diversification.
- `falsification_signal` Diagnostic signal that would falsify or weaken the hypothesis: at least two of the three exact-anchored smoke instances favor the selected controls, exact gaps worsen on every paired instance, or the smoke rows miss required status, budget, exact-reference, or output fields.
- `broader_followup_threshold` Minimum result needed to justify a broader follow-up: proceed only if all smoke rows have status `ok`, exact references are present, the candidate wins at least half of non-tie paired runs or does not degrade both mean and median gap against every control, and no evidence boundary is violated.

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
- `scenario_or_config_path` Scenario/config path, if any: `experiments/protocols/research_cycle_queue_v1.json` queued cycle `next_metaheuristic_experiment` execution_template; candidate config `ils_candidate_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret`.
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
- `operators` New or changed operators: use existing ILS ALNS route-block regret perturbation via candidate config `ils_candidate_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret`; this handoff does not claim a complete GVNS implementation and treats the profile as the first structural route-neighborhood test for the registry row.
- `parser_evaluator_exact_changes` Parser/evaluator/exact changes: none planned; any parser, evaluator, or exact-solver semantic change requires a separate theory or variation gate.
- `repair_or_infeasibility_handling` Repair or infeasibility handling: use existing solution validation and fixed-route car/segment reoptimization where possible; rejected or repaired moves must preserve authorized return cities.
- `seed_policy` Randomness and seed policy: fixed seed base `20260612` from the queue execution_template with deterministic per-instance, per-run derivation; 3 runs per instance for smoke and at least 10 runs per instance for confirmation.
- `budget_and_stopping` Budget and stopping criterion: hard `solution_cost_calls` budget(s): 600 for smoke; runs per instance: 3; budget_note: `hard_solution_cost_call_next_metaheuristic_experiment_smoke`; confirmation should include budgets 600 and 1200 unless a stronger documented budget replaces them.
- `expected_outputs` Expected output files: raw `experiments/runs/next_metaheuristic_experiment_smoke_runs.csv`; by-instance `experiments/runs/next_metaheuristic_experiment_smoke_by_instance.csv`; summary `experiments/runs/next_metaheuristic_experiment_smoke_summary.csv`; pairwise runs `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_runs.csv`; pairwise by-instance `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_by_instance.csv`; pairwise summary `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_summary.csv`; plus a report under `docs/reproducibility/`.

## Required Tests

- `unit_tests` Unit tests: run focused support tests `PYTHONPATH=src python -m unittest tests.test_baselines`, `PYTHONPATH=src python -m unittest tests.test_hard_budget_sweep`, `PYTHONPATH=src python -m unittest tests.test_ils`, `PYTHONPATH=src python -m unittest tests.test_grasp_vnd`, and `PYTHONPATH=src python -m unittest tests.test_memetic`.
- `regression_tests` Regression tests: preserve existing labels `ils_p2_block_default`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1` in the same smoke command, plus pairwise comparisons against all three controls.
- `readiness_preflight_command` Research-cycle readiness preflight command: python scripts/check_research_cycle_readiness.py docs/reproducibility/research-cycle-next-metaheuristic-experiment.md
- `focused_smoke_command` Focused smoke command: `PYTHONPATH=src python scripts/inspect_research_cycle_queue.py --cycle-label next_metaheuristic_experiment --candidate-algorithm ils --candidate-config ils_candidate_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret`; emitted smoke command: `PYTHONPATH=src python scripts/run_hard_budget_sweep.py --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car --runs 3 --budget 600 --seed-base 20260612 --exact-source experiments/runs/rust_exact_noneuclidean_upto14.csv --protocol-label next_metaheuristic_experiment_smoke --evidence-label diagnostic_evidence --analysis-scope next_metaheuristic_experiment_smoke --budget-note hard_solution_cost_call_next_metaheuristic_experiment_smoke --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert --grasp-config grasp_rcl2_lsp1:100:2:1 --memetic-config memetic_p50_lp1:50:100:1 --ils-config ils_candidate_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret --output experiments/runs/next_metaheuristic_experiment_smoke_runs.csv --instance-output experiments/runs/next_metaheuristic_experiment_smoke_by_instance.csv --summary-output experiments/runs/next_metaheuristic_experiment_smoke_summary.csv`; emitted pairwise command: `PYTHONPATH=src python scripts/analyze_config_pairwise.py --input experiments/runs/next_metaheuristic_experiment_smoke_runs.csv --pair ils_candidate_route_block_regret_vs_ils_p2_block_default:ils:ils_candidate_route_block_regret:ils:ils_p2_block_default --pair ils_candidate_route_block_regret_vs_grasp_rcl2_lsp1:ils:ils_candidate_route_block_regret:grasp_vnd:grasp_rcl2_lsp1 --pair ils_candidate_route_block_regret_vs_memetic_p50_lp1:ils:ils_candidate_route_block_regret:memetic:memetic_p50_lp1 --protocol-label next_metaheuristic_experiment_smoke_pairwise --evidence-label diagnostic_evidence --analysis-scope next_metaheuristic_experiment_smoke_pairwise --output experiments/runs/next_metaheuristic_experiment_smoke_pairwise_runs.csv --instance-output experiments/runs/next_metaheuristic_experiment_smoke_pairwise_by_instance.csv --summary-output experiments/runs/next_metaheuristic_experiment_smoke_pairwise_summary.csv`.
- `full_python_command` Full Python command: PYTHONPATH=src python -m unittest discover -s tests
- `rust_command_or_not_required` Rust command if Rust/parser/exact semantics are touched: not required unless Rust/parser/exact semantics are touched
- `hygiene_validator_command` Hygiene validator command: python scripts/validate_reproducibility_hygiene.py --include-csv --json

## Result Artifacts

- `raw_csv` Raw CSV: `experiments/runs/next_metaheuristic_experiment_smoke_runs.csv`
- `summary_csv` Summary CSV: `experiments/runs/next_metaheuristic_experiment_smoke_summary.csv`
- `pairwise_csv_when_controlled` Pairwise CSV when controlled: `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_runs.csv`, `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_by_instance.csv`, and `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_summary.csv`
- `report_path` Report path: docs/reproducibility/next-metaheuristic-experiment-smoke-report.md
- `roadmap_update` Roadmap update: executed smoke decision added to `docs/reproducibility/next-session-roadmap.md`.
- `artifact_index_update` Artifact-index update: report and output CSVs added to `docs/reproducibility/reproducibility-artifact-index.md`.

## Executed Smoke Summary

- `raw_rows` Raw run rows: 36
- `by_instance_rows` By-instance rows: 12
- `summary_rows` Summary rows: 4
- `pairwise_run_rows` Pairwise run rows: 27
- `pairwise_instance_rows` Pairwise instance rows: 9
- `pairwise_summary_rows` Pairwise summary rows: 3
- `status_summary` Status summary: all raw smoke rows are `ok`; no over-budget row was reported; all runs exhausted the hard 600-call cap.
- `candidate_vs_current_control` Candidate vs `ils_p2_block_default`: 3 candidate wins, 3 control wins, and 3 ties; candidate mean gap is worse by 0.363594 percentage points and median gap is tied.
- `candidate_vs_grasp` Candidate vs `grasp_rcl2_lsp1`: 4 candidate wins, 4 control wins, and 1 tie; candidate mean gap is better by 6.177212 percentage points and median gap is tied.
- `candidate_vs_memetic` Candidate vs `memetic_p50_lp1`: 8 candidate wins, 1 control win, and no ties; candidate mean gap is better by 5.307907 percentage points.
- `decision` Decision: keep `ils_p2_block_default` as the current hard-budget heuristic control; treat `ils_candidate_route_block_regret` as a weak positive diagnostic candidate for cautious 17-instance non-Euclidean confirmation, not as a promoted baseline.

## Follow-Up Confirmation and GVNS Profile Smoke

- `route_block_regret_confirmation` Follow-up confirmation: executed as
  `next_metaheuristic_route_block_regret_confirm_v1` on 17 exact-known
  non-Euclidean instances, budgets 600 and 1200, 10 runs per instance, with
  `ils_p2_block_default`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1` as controls.
  The proxy beats GRASP+VND and the local memetic comparator by mean gap and
  paired direction, but it does not replace `ils_p2_block_default` because mean
  exact gap is worse at both budgets.
- `gvns_route_segment_order_profile` Implementation follow-up: added the
  `gvns_route_segment_order` ILS neighborhood profile
  `swap > two_opt > relocate > fixed_route_reopt > segment_reassign`, exposed
  it through `--ils-config`, and ran a three-instance exact-anchored smoke as
  `gvns_route_segment_order_smoke_v1`.
- `gvns_route_segment_order_decision` Decision: treat the profile smoke as weak
  positive diagnostic evidence only. The next metaheuristic step is a
  17-instance non-Euclidean confirmation of `ils_gvns_route_segment_order`, not
  baseline promotion.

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

- `commands_recorded` Commands recorded exactly: yes; the queue inspector command, emitted hard-budget smoke command, emitted pairwise analysis command, readiness command, full Python command, and hygiene command are recorded in this handoff.
- `seeds_budget_scenarios_outputs_recorded` Seeds, budget, scenarios, and output paths recorded: yes; seed base `20260612`, budget `600` `solution_cost_calls`, three non-Euclidean smoke instances, queue scenario, candidate config, exact source, raw output, by-instance output, summary output, and pairwise output paths are recorded.
- `outputs_saved` Raw and processed outputs saved: yes; raw, by-instance, summary, pairwise raw, pairwise by-instance, and pairwise summary CSVs were generated.
- `evidence_labels_checked` Evidence labels checked: yes; smoke and pairwise commands use `diagnostic_evidence`, and interpretation must remain diagnostic until result rows and a report exist.
- `pairwise_comparison_when_controlled` Pairwise comparison included when a control is used: yes; the emitted `analyze_config_pairwise.py` command records pairwise comparisons against `ils_p2_block_default`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1`.
- `focused_tests_run` Focused tests run: yes; `tests.test_baselines` (4 tests), `tests.test_hard_budget_sweep` (24 tests), `tests.test_ils` (39 tests), and `tests.test_grasp_vnd tests.test_memetic` (22 tests) passed before smoke execution.
- `full_python_suite_run` Full Python suite run: yes; `PYTHONPATH=src python -m unittest discover -s tests` passed after report creation.
- `rust_tests_run_or_not_required` Rust tests run or explicitly not required: not required
- `hygiene_validator_run` Hygiene validator run: yes; `python scripts/validate_reproducibility_hygiene.py --include-csv --json` passed after report creation.
- `roadmap_and_artifact_index_updated` Roadmap and artifact index updated: yes; smoke decision, report, and output CSVs are listed.
- `dirty_worktree_scope_listed` Dirty worktree scope listed: yes; all post-execution dirty entries belong to this cycle before commit.
