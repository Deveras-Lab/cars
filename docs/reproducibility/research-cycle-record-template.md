# Research-Cycle Record Template

Date: 2026-06-12

## Scope

Use this template at the start of each CaRS research cycle before implementing
or reporting a new metaheuristic, local-search move, or problem variation.

It is a planning and handoff artifact. It is not a benchmark result, not an
algorithmic contribution, and not evidence of Euclidean reproduction.

Evidence class: `diagnostic_evidence` until the cycle writes result rows with a
more specific evidence label.

Machine-readable contract:

```text
experiments/protocols/research_cycle_record_template_v1.json
```

Minimum metrics contract:

```text
docs/reproducibility/experiment-metrics-contract.md
experiments/protocols/experiment_metrics_contract_v1.json
```

## Cycle Header

- `cycle_label` Cycle label:
- `date` Date:
- Owner/session:
- `research_axis` Research axis: `metaheuristics`, `local_search`, `problem_variations`, or
  `experiment_infrastructure`
- `gate_followed` Gate followed:
- `cycle_owned_files` Files expected to belong to this cycle:
- `out_of_scope_dirty_entries` Existing dirty worktree entries that are explicitly out of scope:

## Scientific Boundary

- `benchmark_framing_status` Benchmark framing status: original_benchmark_inspired_by_sbpo2025
- `benchmark_framing_report` Benchmark framing report:
  `docs/reproducibility/original-benchmark-framing.md`; active cycle evidence
  is local/original benchmark evidence, not original GLPK or Euclidean-environment
  equivalence.
- `sbpo_semantics_touched` Base SBPO-inspired semantics touched: yes/no
- `variation_semantics_touched` New variation semantics touched: yes/no
- `rust_or_exact_semantics_touched` Rust exact/parser semantics touched: yes/no
- `euclidean_use_policy` Euclidean rows used: no / diagnostic-only / evidence-acquisition only
- `primary_validation_track` Primary validation track: non-Euclidean explicit-matrix instances
- `planned_evidence_label` Evidence label planned for raw rows:
- Claims that must remain forbidden:

## Hypothesis and Failure Mode

- `candidate_id` Hypothesis registry candidate id:
  choose one row from `experiments/protocols/research_hypothesis_registry_v1.json`
  before execution, or use `not_applicable_infrastructure_cycle` only for
  infrastructure-only records.
- `hypothesis` Hypothesis:
- `expected_mechanism` Expected mechanism:
- `failure_mode` Failure mode:
- `falsification_signal` Diagnostic signal that would falsify or weaken the hypothesis:
- `broader_followup_threshold` Minimum result needed to justify a broader follow-up:

## Baselines and Controls

- `baseline_manifest` Baseline manifest consulted:
  `experiments/baselines/baseline_manifest.json`
- `global_control_registry` Global control registry:
  `control_registry.heuristic_controls`; use for base local-benchmark/global
  metaheuristic controls.
- `scoped_variant_comparators` Scoped variant comparators available:
  `control_registry.scoped_variant_comparators`; use only when the variation
  scope matches.
- `scoped_comparator_use_policy` Scoped comparator use policy:
  scoped comparators are not global CaRS baselines.
- `selected_controls` Current controls selected:
- `control_relevance` Reason each control is relevant:
- `exact_reference_artifact` Exact reference artifact:
- `omitted_control_justification` If a current control is omitted, justify why:

## Validation Set

- `instance_class` Instance class:
- `instance_paths` Instance paths:
- `max_city_count` Maximum city count:
- `exact_reference_policy` Exact reference policy:
- `scenario_or_config_path` Scenario/config path, if any:
- `skip_exact_policy` Skip-exact policy, if any:

## Metrics Contract

- `metrics_contract_report` Metrics contract report:
  `docs/reproducibility/experiment-metrics-contract.md`
- `metrics_contract_protocol` Metrics contract protocol:
  `experiments/protocols/experiment_metrics_contract_v1.json`
- `required_metric_families` Required metric families:
  raw runs, by-instance, summary, pairwise when controlled, instance-class
  behavior, and report.
- `time_to_best_policy` Time-to-best policy:
- `exact_gap_metric_policy` Exact-gap metric policy:
- `statistical_comparison_policy` Statistical comparison policy:

## Implementation Plan

- `representation` Representation:
- `operators` New or changed operators:
- `parser_evaluator_exact_changes` Parser/evaluator/exact changes:
- Local-search component:
- `repair_or_infeasibility_handling` Repair or infeasibility handling:
- `seed_policy` Randomness and seed policy:
- `budget_and_stopping` Budget and stopping criterion:
- `expected_outputs` Expected output files:

## Required Tests

- `unit_tests` Unit tests:
- `regression_tests` Regression tests:
- `readiness_preflight_command` Research-cycle readiness preflight command:
- `focused_smoke_command` Focused smoke command:
- `full_python_command` Full Python command:
- `rust_command_or_not_required` Rust command if Rust/parser/exact semantics are touched:
- `hygiene_validator_command` Hygiene validator command:

## Result Artifacts

- `raw_csv` Raw CSV:
- By-instance CSV:
- `summary_csv` Summary CSV:
- `pairwise_csv_when_controlled` Pairwise CSV when controlled:
- Pairwise summary CSV:
- Diagnostic CSV:
- `report_path` Report path:
- `roadmap_update` Roadmap update:
- `artifact_index_update` Artifact-index update:

## Interpretation Boundary

- `allowed_claims_if_successful` What this cycle can claim if successful:
- `forbidden_claims` What this cycle cannot claim:
- `exact_gap_policy` How exact gaps are computed or why they are absent:
- `euclidean_policy` How Euclidean evidence is handled:
- `remaining_hypotheses` Which claims remain hypotheses:

## Closeout Checklist

- `commands_recorded` Commands recorded exactly.
- `seeds_budget_scenarios_outputs_recorded` Seeds, budget, scenarios, and output paths recorded.
- `outputs_saved` Raw and processed outputs saved.
- `evidence_labels_checked` Evidence labels checked.
- `pairwise_comparison_when_controlled` Pairwise comparison included when a control is used.
- `focused_tests_run` Focused tests run.
- `full_python_suite_run` Full Python suite run.
- `rust_tests_run_or_not_required` Rust tests run or explicitly not required.
- `hygiene_validator_run` `python scripts/validate_reproducibility_hygiene.py --include-csv --json`
  run after result CSVs exist.
- `roadmap_and_artifact_index_updated` Roadmap and artifact index updated.
- `dirty_worktree_scope_listed` Dirty worktree scope listed.
