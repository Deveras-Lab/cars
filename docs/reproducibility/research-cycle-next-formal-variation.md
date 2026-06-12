# Research Cycle Record: next-formal-variation

Date: 2026-06-12

Evidence class: `diagnostic_evidence` until result rows justify a more specific label.

Machine-readable template contract:

```text
experiments/protocols/research_cycle_record_template_v1.json
```

## Cycle Header

- Owner/session: next-session-starter
- `cycle_label` Cycle label: next-formal-variation
- `date` Date: 2026-06-12
- `research_axis` Research axis: problem_variations
- `gate_followed` Gate followed: docs/reproducibility/problem-variation-formalization-gate.md
- `cycle_owned_files` Files expected to belong to this cycle: this starter record; `docs/theory/topology_dependent_return_costs_variant.md`; focused variant tests; `scripts/run_topology_return_cost_smoke.py`; `experiments/configs/topology_return_cost_smoke_scenarios_v1.json`; `experiments/protocols/topology_return_cost_smoke_v1.json`; `experiments/runs/topology_return_cost_smoke.csv`; `experiments/runs/topology_return_cost_smoke_summary.csv`; `docs/reproducibility/topology-dependent-return-costs-smoke-report.md`; roadmap/index updates.
- `out_of_scope_dirty_entries` Existing dirty worktree entries explicitly out of scope: pre-existing broad project changes and historical experiment outputs not required by this starter record; list exact dirty entries again at execution time.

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

- `candidate_id` Hypothesis registry candidate id: var_topology_dependent_return_costs
- `hypothesis` Hypothesis: topology-dependent return costs can be introduced as a changed-objective CaRS variation while preserving the local SBPO-compatible default through a `base_return_table` scenario and exact-anchor-first validation.
- `expected_mechanism` Expected mechanism: adding an explicit return-cost override matrix or callback changes only the cost of closing rental segments, so the route, per-edge car assignment, return-city feasibility, pickup-availability feasibility, and rental-segment representation can remain unchanged.
- `failure_mode` Failure mode: return-cost semantics cannot be separated cleanly from default SBPO-compatible costs, malformed scenario cases are ambiguous, or toy exact anchors become inconsistent with the documented `h_c(i,j; T)` return-cost function.
- `falsification_signal` Diagnostic signal that would falsify or weaken the hypothesis: the `base_return_table` scenario changes any parsed default return cost, focused evaluator tests cannot isolate one `(car, pickup, dropoff)` override, default SBPO-compatible tests regress, or no justified small non-Euclidean exact anchor can be produced.
- `broader_followup_threshold` Minimum result needed to justify a broader follow-up: `docs/theory/topology_dependent_return_costs_variant.md` exists, default semantics regressions pass, at least one valid and one invalid scenario config are tested, and exact anchors exist for the smallest non-Euclidean cases or a documented limitation explains why not.

## Baselines and Controls

- `baseline_manifest` Baseline manifest consulted: experiments/baselines/baseline_manifest.json
- `global_control_registry` Global control registry: use `control_registry.heuristic_controls` only after the new variation has exact anchors and a heuristic-adaptation protocol; current controls are `ils_p2_block_default`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1`.
- `scoped_variant_comparators` Scoped variant comparators available: consult `control_registry.scoped_variant_comparators`; currently `asymmetric_travel_grasp_vnd_r10_b600_b1200` applies only if its `variation`, scenario/config, instance class, and budget scope match the new cycle, and it is not a global CaRS baseline.
- `scoped_comparator_use_policy` Scoped comparator use policy: if a scoped comparator is reused, keep it labeled as variation-specific evidence and not as a global CaRS baseline.
- `selected_controls` Current controls selected: `exact_anchor_before_heuristic_controls`, `ils_p2_block_default_or_grasp_rcl2_lsp1_after_formalization` from queued cycle `next_formal_variation` orientation_contract in `experiments/protocols/research_cycle_queue_v1.json`.
- `control_relevance` Reason each control is relevant: use exact/reference rows before heuristic controls; after formalization, adapt only controls whose semantics match the variation.
- `exact_reference_artifact` Exact reference artifact: use the SBPO-compatible `rust_exact_noneuclidean_upto14` only for default-regression comparison; variation-specific exact rows must be generated and labeled separately.
- `omitted_control_justification` If a current control is omitted, justify why: heuristic controls are intentionally omitted until formal scope, input contract, evaluator tests, and exact anchors exist.

## Validation Set

- `instance_class` Instance class: noneuclidean
- `instance_paths` Instance paths: start with `data/instances/noneuclidean/Mauritania10n.car`, `data/instances/noneuclidean/Colombia11n.car`, and `data/instances/noneuclidean/Angola12n.car` as the orientation smoke set after parser/evaluator tests pass.
- `max_city_count` Maximum city count: 12 for first exact-anchor smoke; 14 only after exact runtime is known.
- `exact_reference_policy` Exact reference policy: create variation-specific exact anchors before heuristic adaptation; use SBPO-compatible `rust_exact_noneuclidean_upto14` only for default-regression comparison.
- `scenario_or_config_path` Scenario/config path, if any: `docs/theory/topology_dependent_return_costs_variant.md` defines the first scenario schema; `experiments/protocols/research_cycle_queue_v1.json` queued cycle `next_formal_variation` orientation_contract remains the planning source; first artifact: theory document under docs/theory/ before parser, evaluator, exact, or heuristic changes.
- `skip_exact_policy` Skip-exact policy, if any: do not run the first variation smoke as heuristic-only; if exact anchors are infeasible, document the limitation and leave exact gap fields blank.

## Metrics Contract

- `metrics_contract_report` Metrics contract report: `docs/reproducibility/experiment-metrics-contract.md`
- `metrics_contract_protocol` Metrics contract protocol: `experiments/protocols/experiment_metrics_contract_v1.json`
- `required_metric_families` Required metric families: raw runs; by-instance; summary; pairwise when controlled; instance-class behavior; report.
- `time_to_best_policy` Time-to-best policy: record `time_to_best_s` or `evaluations_to_best` for new stochastic runners when exposed; otherwise record an unavailable reason and do not treat missing values as zero.
- `exact_gap_metric_policy` Exact-gap metric policy: compute `gap_to_exact_percent` only against enabled exact references for the same semantics; leave exact-gap fields blank for heuristic-only or `skip_exact` outputs.
- `statistical_comparison_policy` Statistical comparison policy: include paired direction counts for controlled comparisons; add sign test, confidence interval, or explicit smoke-scale limitation when paired sample size allows.

## Implementation Plan

- `representation` Representation: preserve the route, per-edge car assignment, and rental-segment solution representation; add scenario-level topology-dependent return-cost data for `h_c(i,j; T)`.
- `operators` New or changed operators: none in this scaffold; first heuristic adaptation should reuse one existing heuristic after evaluator tests and exact anchors exist.
- `parser_evaluator_exact_changes` Parser/evaluator/exact changes: expected only after the theory document and minimal input contract exist; preserve the SBPO-compatible default path.
- `repair_or_infeasibility_handling` Repair or infeasibility handling: define variation-specific infeasibility explicitly in the theory document, then enforce it in `validate_solution` or the variation helper before heuristic adaptation.
- `seed_policy` Randomness and seed policy: deterministic theory, parser, evaluator, and exact-anchor tests first; fixed seeds only become relevant for stochastic heuristic adaptation.
- `budget_and_stopping` Budget and stopping criterion: exact anchors before heuristic-only expansion; any later heuristic comparison must use `solution_cost_calls` with equal budgets against controls.
- `expected_outputs` Expected output files: theory doc `docs/theory/topology_dependent_return_costs_variant.md`; raw exact-smoke CSV: `experiments/runs/next_formal_variation_exact_smoke.csv`; summary exact-smoke CSV: `experiments/runs/next_formal_variation_exact_smoke_summary.csv`; heuristic raw/summary/pairwise CSVs only after exact anchors.

## Required Tests

- `unit_tests` Unit tests: add parser/config tests if input syntax changes, evaluator tests for valid and invalid variation solutions, and exact-anchor tests when feasible.
- `regression_tests` Regression tests: prove the unchanged SBPO-compatible default still works for parser, evaluator, validation, and existing heuristic controls.
- `readiness_preflight_command` Research-cycle readiness preflight command: python scripts/check_research_cycle_readiness.py docs/reproducibility/research-cycle-next-formal-variation.md
- `focused_smoke_command` Focused smoke command: use `docs/theory/topology_dependent_return_costs_variant.md` before parser/evaluator feasibility tests and small non-Euclidean exact anchors before heuristic adaptation; python scripts/inspect_research_hypotheses.py --candidate-id var_topology_dependent_return_costs; python scripts/check_research_cycle_readiness.py docs/reproducibility/research-cycle-next-formal-variation.md; python scripts/validate_reproducibility_hygiene.py --include-csv --json
- `full_python_command` Full Python command: PYTHONPATH=src python -m unittest discover -s tests
- `rust_command_or_not_required` Rust command if Rust/parser/exact semantics are touched: not required unless Rust/parser/exact semantics are touched
- `hygiene_validator_command` Hygiene validator command: python scripts/validate_reproducibility_hygiene.py --include-csv --json

## Result Artifacts

- `raw_csv` Raw CSV: planned `experiments/runs/next_formal_variation_exact_smoke.csv` for exact anchors; heuristic raw path to be declared only after exact anchors.
- `summary_csv` Summary CSV: planned `experiments/runs/next_formal_variation_exact_smoke_summary.csv`
- `pairwise_csv_when_controlled` Pairwise CSV when controlled: planned only for the first heuristic adaptation after exact anchors.
- `report_path` Report path: docs/reproducibility/topology-dependent-return-costs-smoke-report.md
- `roadmap_update` Roadmap update: record that `var_topology_dependent_return_costs` now has a model scaffold plus three-instance exact smoke; do not claim heuristic results yet.
- `artifact_index_update` Artifact-index update: this starter record, theory artifact, smoke protocol, config, outputs, runner, and reports are listed in `docs/reproducibility/reproducibility-artifact-index.md`.

## Interpretation Boundary

- `allowed_claims_if_successful` Allowed Claims If Successful: if executed and labeled appropriately, claim only labels supported by the orientation_contract evidence_label_policy: starter_or_gate=`diagnostic_evidence`; theory_or_scaffold=`new_variant_model_scaffold`; exact_anchor=`new_variant_exact_result`; heuristic_adaptation=`new_variant_heuristic_result`.
- `forbidden_claims` What this cycle cannot claim:
  - Do not claim the broad project objective is complete from one cycle record.
  - Do not claim Euclidean reproduction is complete.
  - Do not claim local Euclidean costs below paper values are improvements on the same paper instances.
  - Do not promote a heuristic baseline from a smoke-only cycle.
  - Do not report exact gaps from heuristic-only evidence.
  - Do not label new variant results as SBPO 2025 reproduction.
  - Do not claim the local memetic implementation is the unavailable original SBPO 2025 memetic implementation.
- `exact_gap_policy` How exact gaps are computed or why they are absent: compute exact gaps only for variation rows with variation-specific exact anchors; use SBPO-compatible `rust_exact_noneuclidean_upto14` only for default-regression comparison; do not report exact gaps from heuristic-only evidence.
- `euclidean_policy` How Euclidean evidence is handled: diagnostic only unless primary EUC_2D/VECTOR evidence is obtained
- `remaining_hypotheses` Which claims remain hypotheses: parser/evaluator correctness, exact-anchor feasibility, heuristic adaptation value, and transfer beyond the topology-dependent return-cost scaffold remain hypotheses; evidence_label_policy: starter_or_gate=`diagnostic_evidence`; theory_or_scaffold=`new_variant_model_scaffold`; exact_anchor=`new_variant_exact_result`; heuristic_adaptation=`new_variant_heuristic_result`.

## Closeout Checklist

- `commands_recorded` Commands recorded exactly: yes; candidate inspection, readiness preflight, and hygiene commands are recorded in `focused_smoke_command`.
- `seeds_budget_scenarios_outputs_recorded` Seeds, budget, scenarios, and output paths recorded: deterministic exact scaffold has no random seed; non-Euclidean smoke instances, scenario config, `max_states=2000000`, raw output, and summary output are recorded.
- `outputs_saved` Raw and processed outputs saved: yes; `experiments/runs/topology_return_cost_smoke.csv` and `experiments/runs/topology_return_cost_smoke_summary.csv`.
- `evidence_labels_checked` Evidence labels checked: starter uses `diagnostic_evidence`; theory scaffold uses `new_variant_model_scaffold`; exact rows use `new_variant_exact_result`; heuristic rows remain future work.
- `pairwise_comparison_when_controlled` Pairwise comparison included when a control is used: no
- `focused_tests_run` Focused tests run: yes; `PYTHONPATH=src python -m unittest tests.test_research_cycle_readiness tests.test_next_session_preflight tests.test_next_session_roadmap` passed.
- `full_python_suite_run` Full Python suite run: yes; `PYTHONPATH=src python -m unittest discover -s tests` passed with 388 tests.
- `rust_tests_run_or_not_required` Rust tests run or explicitly not required: not required
- `hygiene_validator_run` Hygiene validator run: yes; `python scripts/validate_reproducibility_hygiene.py --include-csv --json` passed with `error_count: 0`.
- `roadmap_and_artifact_index_updated` Roadmap and artifact index updated: selected scaffold and theory artifact are recorded for this cycle.
- `dirty_worktree_scope_listed` Dirty worktree scope listed: cycle scope is this record, `docs/theory/topology_dependent_return_costs_variant.md`, roadmap/index updates, and associated readiness tests.
