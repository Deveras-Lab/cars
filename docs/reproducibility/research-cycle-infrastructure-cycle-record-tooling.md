# Research Cycle Record: infrastructure-cycle-record-tooling

Date: 2026-06-12

Evidence class: `diagnostic_evidence` until result rows justify a more specific label.

Machine-readable template contract:

```text
experiments/protocols/research_cycle_record_template_v1.json
```

## Cycle Header

- Owner/session: codex-goal-continuation
- `cycle_label` Cycle label: infrastructure-cycle-record-tooling
- `date` Date: 2026-06-12
- `research_axis` Research axis: experiment_infrastructure
- `gate_followed` Gate followed: docs/reproducibility/research-platform-readiness-audit.md
- `cycle_owned_files` Files expected to belong to this cycle: `scripts/create_research_cycle_record.py`, `tests/test_research_cycle_record_generator.py`, `scripts/validate_reproducibility_hygiene.py`, `tests/test_reproducibility_hygiene.py`, `docs/reproducibility/research-cycle-record-template.md`, `experiments/protocols/research_cycle_record_template_v1.json`, `experiments/protocols/research_platform_readiness_v1.json`, `docs/reproducibility/research-cycle-infrastructure-cycle-record-tooling.md`, `docs/reproducibility/research-platform-readiness-audit.md`, `docs/reproducibility/next-session-roadmap.md`, `docs/reproducibility/reproducibility-hygiene-validator-report.md`, `docs/reproducibility/reproducibility-artifact-index.md`, `README.md`
- `out_of_scope_dirty_entries` Existing dirty worktree entries explicitly out of scope: pre-existing modified algorithm/source/test files and numerous untracked experiment reports/runs shown by `git status --short`; this cycle does not revert or claim ownership of unrelated dirty entries.

## Scientific Boundary

- `benchmark_framing_status` Benchmark framing status: original_benchmark_inspired_by_sbpo2025
- `benchmark_framing_report` Benchmark framing report: `docs/reproducibility/original-benchmark-framing.md`; active cycle evidence is local/original benchmark evidence, not original GLPK or Euclidean-environment equivalence.
- `sbpo_semantics_touched` Base SBPO-inspired semantics touched: no
- `variation_semantics_touched` New variation semantics touched: no
- `rust_or_exact_semantics_touched` Rust exact/parser semantics touched: no
- `euclidean_use_policy` Euclidean rows used: no / diagnostic-only / evidence-acquisition only
- `primary_validation_track` Primary validation track: non-Euclidean explicit-matrix instances
- `planned_evidence_label` Evidence label planned for raw rows: diagnostic_evidence

## Hypothesis and Failure Mode

- `candidate_id` Hypothesis registry candidate id: not_applicable_infrastructure_cycle
- `hypothesis` Hypothesis: A generated, machine-checkable research-cycle record, made mandatory in the minimum next-session gates, will reduce handoff drift by forcing every future metaheuristic, local-search, variation, or infrastructure cycle to declare its axis, gate, evidence boundary, commands, artifacts, and anti-claims before results are interpreted.
- `expected_mechanism` Expected mechanism: The generator reads `experiments/protocols/research_cycle_record_template_v1.json`, emits all required field tokens, assigns the axis-specific gate, and preserves non-Euclidean primary validation plus Euclidean diagnostic boundaries; the hygiene validator then rejects filled records that drop required fields or drift from those boundaries.
- `failure_mode` Failure mode: Future sessions may create records that are mechanically valid but scientifically weak, leave too many fields as `TBD`, or fail to update roadmap/artifact-index entries after execution.
- `falsification_signal` Diagnostic signal that would falsify or weaken the hypothesis: A generated record fails `scripts/validate_reproducibility_hygiene.py`, omits a required anti-claim, points a metaheuristic cycle at the wrong gate, or permits Euclidean reproduction claims without primary evidence.
- `broader_followup_threshold` Minimum result needed to justify a broader follow-up: The generated infrastructure record itself must pass filled-record validation, focused tests, full Python tests, and artifact-index coverage.

## Baselines and Controls

- `baseline_manifest` Baseline manifest consulted: experiments/baselines/baseline_manifest.json
- `global_control_registry` Global control registry: referenced only to keep generated cycle-record fields synchronized with `control_registry.heuristic_controls`; current labels are `ils_p2_block_default`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1`; no heuristic comparison is run.
- `scoped_variant_comparators` Scoped variant comparators available: referenced only as contract text from `control_registry.scoped_variant_comparators`; `asymmetric_travel_grasp_vnd_r10_b600_b1200` is not selected for this infrastructure cycle and is not a global CaRS baseline.
- `scoped_comparator_use_policy` Scoped comparator use policy: infrastructure updates must not promote scoped comparators or global controls; never treat a scoped comparator as a global CaRS baseline.
- `selected_controls` Current controls selected: none; this is infrastructure tooling and does not compare heuristics.
- `control_relevance` Reason each control is relevant: not applicable for a non-benchmark infrastructure cycle.
- `exact_reference_artifact` Exact reference artifact: `rust_exact_noneuclidean_upto14` remains the registry reference, but it is not applied here because no objective values or exact gaps are produced.
- `omitted_control_justification` If a current control is omitted, justify why: all heuristic controls are omitted because the cycle only changes handoff tooling and structural validation.

## Validation Set

- `instance_class` Instance class: noneuclidean
- `instance_paths` Instance paths: not used; no benchmark instances are read in this infrastructure cycle.
- `max_city_count` Maximum city count: not applicable.
- `exact_reference_policy` Exact reference policy: not applicable to tooling-only validation; exact references remain required for future algorithmic cycles where feasible.
- `scenario_or_config_path` Scenario/config path, if any: `experiments/protocols/research_cycle_record_template_v1.json`
- `skip_exact_policy` Skip-exact policy, if any: exact solving is skipped because there are no algorithmic result rows; no exact gaps are reported.

## Metrics Contract

- `metrics_contract_report` Metrics contract report: `docs/reproducibility/experiment-metrics-contract.md`
- `metrics_contract_protocol` Metrics contract protocol: `experiments/protocols/experiment_metrics_contract_v1.json`
- `required_metric_families` Required metric families: raw runs; by-instance; summary; pairwise when controlled; instance-class behavior; report.
- `time_to_best_policy` Time-to-best policy: not applicable to this deterministic infrastructure cycle; future stochastic runners must record `time_to_best_s` or `evaluations_to_best` when exposed, otherwise record an unavailable reason.
- `exact_gap_metric_policy` Exact-gap metric policy: no exact gaps are computed in this tooling cycle; future cycles compute `gap_to_exact_percent` only against enabled exact references for the same semantics and leave exact-gap fields blank for heuristic-only or `skip_exact` outputs.
- `statistical_comparison_policy` Statistical comparison policy: not applicable to this tooling cycle; future controlled comparisons must include paired direction counts and add sign test, confidence interval, or explicit smoke-scale limitation when paired sample size allows.

## Implementation Plan

- `representation` Representation: Markdown cycle records generated from a JSON template contract, with canonical field tokens in backticks for validator parsing.
- `operators` New or changed operators: none; no CaRS move, construction, perturbation, or exact-search operator is changed.
- `parser_evaluator_exact_changes` Parser/evaluator/exact changes: none.
- `repair_or_infeasibility_handling` Repair or infeasibility handling: not applicable to CaRS solutions; invalid handoff records are repaired by restoring required fields, gates, labels, and anti-claims.
- `seed_policy` Randomness and seed policy: deterministic tooling; no RNG seed required.
- `budget_and_stopping` Budget and stopping criterion: structural validation only; no `solution_cost_calls` budget is consumed.
- `expected_outputs` Expected output files: `docs/reproducibility/research-cycle-infrastructure-cycle-record-tooling.md`, updated validator/generator tests, updated README, updated artifact index, updated hygiene validator report, updated readiness audit, updated roadmap, and synchronized protocol manifests.

## Required Tests

- `unit_tests` Unit tests: `PYTHONPATH=src python -m unittest tests.test_research_cycle_record_generator`
- `regression_tests` Regression tests: `PYTHONPATH=src python -m unittest tests.test_reproducibility_hygiene`
- `readiness_preflight_command` Research-cycle readiness preflight command: python scripts/check_research_cycle_readiness.py docs/reproducibility/research-cycle-infrastructure-cycle-record-tooling.md
- `focused_smoke_command` Focused smoke command: `python scripts/create_research_cycle_record.py --cycle-label demo-cycle --axis metaheuristics --date 2026-06-12 --dry-run`
- `full_python_command` Full Python command: PYTHONPATH=src python -m unittest discover -s tests
- `rust_command_or_not_required` Rust command if Rust/parser/exact semantics are touched: not required unless Rust/parser/exact semantics are touched
- `hygiene_validator_command` Hygiene validator command: python scripts/validate_reproducibility_hygiene.py --include-csv --json

## Result Artifacts

- `raw_csv` Raw CSV: not generated; this is not a benchmark cycle.
- `summary_csv` Summary CSV: not generated.
- `pairwise_csv_when_controlled` Pairwise CSV when controlled: not generated.
- `report_path` Report path: `docs/reproducibility/research-cycle-infrastructure-cycle-record-tooling.md`
- `roadmap_update` Roadmap update: not required; this cycle extends the reusable infrastructure documented in README and validator report.
- `artifact_index_update` Artifact-index update: add `docs/reproducibility/research-cycle-infrastructure-cycle-record-tooling.md`.

## Interpretation Boundary

- `allowed_claims_if_successful` Allowed Claims If Successful: the workspace has a deterministic cycle-record generator and structural hygiene checks for generated records; this is `diagnostic_evidence` for handoff quality only.
- `forbidden_claims` What this cycle cannot claim:
  - Do not claim the broad project objective is complete from one cycle record.
  - Do not claim Euclidean reproduction is complete.
  - Do not claim local Euclidean costs below paper values are improvements on the same paper instances.
  - Do not promote a heuristic baseline from a smoke-only cycle.
  - Do not report exact gaps from heuristic-only evidence.
  - Do not label new variant results as SBPO 2025 reproduction.
  - Do not claim the local memetic implementation is the unavailable original SBPO 2025 memetic implementation.
- `exact_gap_policy` How exact gaps are computed or why they are absent: no exact gaps are computed because no algorithmic results are produced; do not report exact gaps from heuristic-only evidence.
- `euclidean_policy` How Euclidean evidence is handled: diagnostic only unless primary EUC_2D/VECTOR evidence is obtained
- `remaining_hypotheses` Which claims remain hypotheses: whether filled cycle records improve future session quality remains a workflow hypothesis until future algorithmic cycles use them consistently.

## Closeout Checklist

- `commands_recorded` Commands recorded exactly: yes; commands are recorded in this cycle record and final handoff.
- `seeds_budget_scenarios_outputs_recorded` Seeds, budget, scenarios, and output paths recorded: deterministic tooling; no seeds, no `solution_cost_calls` budget, output path is this Markdown record.
- `outputs_saved` Raw and processed outputs saved: yes; Markdown record and documentation/test updates are saved locally.
- `evidence_labels_checked` Evidence labels checked: yes; planned evidence label is `diagnostic_evidence`.
- `pairwise_comparison_when_controlled` Pairwise comparison included when a control is used: not applicable; no heuristic control is used.
- `focused_tests_run` Focused tests run: yes; `PYTHONPATH=src python -m unittest tests.test_research_platform_readiness tests.test_reproducibility_hygiene tests.test_research_cycle_record_generator` ran 80 tests OK.
- `full_python_suite_run` Full Python suite run: yes; `PYTHONPATH=src python -m unittest discover -s tests` ran 258 tests OK after the canonical gate/test contract update.
- `rust_tests_run_or_not_required` Rust tests run or explicitly not required: not required
- `hygiene_validator_run` Hygiene validator run: yes; `python scripts/validate_reproducibility_hygiene.py --include-csv --json` returned `status: ok`, `error_count: 0`, `checked_research_cycle_records: 1`.
- `roadmap_and_artifact_index_updated` Roadmap and artifact index updated: artifact index updated for this record; roadmap not required for tooling-only cycle.
- `dirty_worktree_scope_listed` Dirty worktree scope listed: yes.
