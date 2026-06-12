# Research Cycle Record: topology_return_cost_route_return_mix

Date: 2026-06-12

Evidence class: `new_variant_heuristic_result` after execution.

Machine-readable template contract:

```text
experiments/protocols/research_cycle_record_template_v1.json
```

## Cycle Header

- Owner/session: next-session-starter
- `cycle_label` Cycle label: topology_return_cost_route_return_mix
- `date` Date: 2026-06-12
- `research_axis` Research axis: metaheuristics
- `gate_followed` Gate followed: docs/reproducibility/metaheuristic-experiment-gate.md
- `cycle_owned_files` Files expected to belong to this cycle: `docs/reproducibility/research-cycle-topology-return-cost-route-return-mix.md`; `src/graph_optimization/ils.py`; `scripts/run_topology_return_cost_smoke.py`; `tests/test_ils.py`; `tests/test_topology_return_cost_smoke.py`; protocol `experiments/protocols/topology_return_cost_route_return_mix_v1.json`; smoke outputs `experiments/runs/topology_return_cost_route_return_mix_b600*.csv` and `experiments/runs/topology_return_cost_route_return_mix_b1200*.csv`; report `docs/reproducibility/topology-return-cost-route-return-mix-report.md`; roadmap and artifact-index updates.
- `out_of_scope_dirty_entries` Existing dirty worktree entries explicitly out of scope: none expected before implementation; post-execution dirty entries must be listed in the report and belong to this cycle.

## Scientific Boundary

- `benchmark_framing_status` Benchmark framing status: original_benchmark_inspired_by_sbpo2025
- `benchmark_framing_report` Benchmark framing report: `docs/reproducibility/original-benchmark-framing.md`; active cycle evidence is local/original benchmark evidence, not original GLPK or Euclidean-environment equivalence
- `sbpo_semantics_touched` Base SBPO-inspired semantics touched: no
- `variation_semantics_touched` New variation semantics touched: no
- `rust_or_exact_semantics_touched` Rust exact/parser semantics touched: no
- `euclidean_use_policy` Euclidean rows used: no / diagnostic-only / evidence-acquisition only
- `primary_validation_track` Primary validation track: noneuclidean_explicit_matrix
- `planned_evidence_label` Evidence label planned for raw rows: new_variant_heuristic_result

## Hypothesis and Failure Mode

- `candidate_id` Hypothesis registry candidate id: mh_topology_route_return_mix
- `hypothesis` Hypothesis: Combining return_cost+regret perturbation with route/block perturbations can preserve the topology-return-cost gains against generic ILS while improving the mixed b1200 evidence against GRASP+VND.
- `expected_mechanism` Expected mechanism: Candidate mechanism from `experiments/protocols/research_hypothesis_registry_v1.json`: Hamiltonian route plus rental-segment labels; perturbation schedule alternates return-cost regret repair with route-block reinsert or route-block regret moves, then reuses the topology-return-cost evaluator.
- `failure_mode` Failure mode: Route/block perturbations dilute the return-cost improvement, increase consumed evaluations without paired gains, or remain mixed against GRASP+VND at b1200.
- `falsification_signal` Diagnostic signal that would falsify or weaken the hypothesis: the mixed candidate loses paired runs against `ils_return_cost` in all three scenarios, fails to improve or explain the b1200 GRASP+VND mixed evidence, worsens mean exact gap against generic ILS, or creates any over-budget or infeasible rows. Observed after execution: the candidate preserved gains against generic ILS, but did not improve b1200 paired direction against GRASP+VND and lost more paired runs than it won against `ils_return_cost`; the hypothesis is only partially supported.
- `broader_followup_threshold` Minimum result needed to justify a broader follow-up: Broader follow-up requires: six-instance non-Euclidean exact-anchored topology-return-cost smoke; paired comparison against ils_return_cost, generic ILS, and GRASP+VND; budget 600 and 1200 solution_cost_calls accounting; separate report before full exact-known expansion

## Baselines and Controls

- `baseline_manifest` Baseline manifest consulted: experiments/baselines/baseline_manifest.json
- `global_control_registry` Global control registry: `control_registry.heuristic_controls`: `ils_p2_block_default` (current_best_hard_budget_heuristic_control; current_control; required current control); `grasp_rcl2_lsp1` (historical_grasp_vnd_control; current_control; required current control); `memetic_p50_lp1` (local_memetic_comparator_not_original_sbpo_implementation; local_comparator; required current control)
- `scoped_variant_comparators` Scoped variant comparators available: `control_registry.scoped_variant_comparators`: `asymmetric_travel_grasp_vnd_r10_b600_b1200` (asymmetric_travel_costs; scoped_comparator_not_global_baseline; not a global CaRS baseline); `topology_return_cost_ils_return_cost_b600_b1200` (topology_dependent_return_costs; scoped_comparator_not_global_baseline; not a global CaRS baseline)
- `scoped_comparator_use_policy` Scoped comparator use policy: use `topology_return_cost_ils_return_cost_b600_b1200` only inside the topology-dependent return-cost scope; keep it separate from global local-benchmark controls and never treat it as a global CaRS baseline.
- `selected_controls` Current controls selected: `ils_return_cost`, `grasp_vnd`, `ils` from candidate `mh_topology_route_return_mix` in `experiments/protocols/research_hypothesis_registry_v1.json`
- `control_relevance` Reason each control is relevant: Candidate `mh_topology_route_return_mix` requires controls: `ils_return_cost`, `grasp_vnd`, `ils`
- `exact_reference_artifact` Exact reference artifact: `rust_exact_noneuclidean_upto14` from `control_registry.exact_reference_artifact`
- `omitted_control_justification` If a current control is omitted, justify why: the local memetic global comparator is omitted because the topology-return-cost runner currently supports GRASP+VND, generic ILS, and the scoped `ils_return_cost` candidate; this cycle is variation-specific and must not replace the global CaRS control registry.

## Validation Set

- `instance_class` Instance class: noneuclidean
- `instance_paths` Instance paths: `data/instances/noneuclidean/Mauritania10n.car`, `data/instances/noneuclidean/Colombia11n.car`, `data/instances/noneuclidean/Angola12n.car`, `data/instances/noneuclidean/Peru13n.car`, `data/instances/noneuclidean/Libia14n.car`, and `data/instances/noneuclidean/BrasilRJ14n.car`.
- `max_city_count` Maximum city count: 14
- `exact_reference_policy` Exact reference policy: keep exact references enabled where feasible
- `scenario_or_config_path` Scenario/config path, if any: `experiments/protocols/research_cycle_queue_v1.json` queued cycle `topology_return_cost_route_return_mix` execution_template
- `skip_exact_policy` Skip-exact policy, if any: do not use `--skip-exact`; the six-instance protocol must remain exact-anchored.

## Metrics Contract

- `metrics_contract_report` Metrics contract report: `docs/reproducibility/experiment-metrics-contract.md`
- `metrics_contract_protocol` Metrics contract protocol: `experiments/protocols/experiment_metrics_contract_v1.json`
- `required_metric_families` Required metric families: raw runs; by-instance; summary; pairwise when controlled; instance-class behavior; report
- `time_to_best_policy` Time-to-best policy: record time_to_best_s or evaluations_to_best for new stochastic runners when exposed; otherwise record an unavailable reason and do not treat missing values as zero
- `exact_gap_metric_policy` Exact-gap metric policy: compute gap_to_exact_percent only against enabled exact references for the same semantics; leave exact-gap fields blank for heuristic-only or skip_exact outputs
- `statistical_comparison_policy` Statistical comparison policy: include paired direction counts for controlled comparisons; add sign test, confidence interval, or explicit smoke-scale limitation when paired sample size allows

## Implementation Plan

- `representation` Representation: Hamiltonian route plus rental-segment labels; perturbation schedule alternates return-cost regret repair with route-block reinsert or route-block regret moves, then reuses the topology-return-cost evaluator.
- `operators` New or changed operators: add one mixed ILS perturbation profile that alternates or schedules `return_cost+regret` with route-block reinsert or route-block regret moves; preserve existing `ils_return_cost` and generic ILS labels.
- `parser_evaluator_exact_changes` Parser/evaluator/exact changes: none planned; the cycle reuses the topology-return-cost evaluator and exact anchors already validated for this variation.
- `repair_or_infeasibility_handling` Repair or infeasibility handling: reuse existing solution validation and segment repair; every route/block move must preserve authorized return cities and topology-dependent return-cost accounting.
- `seed_policy` Randomness and seed policy: fixed seed base `20260612` from `experiments/protocols/research_cycle_queue_v1.json` execution_template
- `budget_and_stopping` Budget and stopping criterion: hard `solution_cost_calls` budget(s): 600, 1200; runs per instance: 10
- `expected_outputs` Expected output files: b600 raw `experiments/runs/topology_return_cost_route_return_mix_b600.csv`; b600 summary `experiments/runs/topology_return_cost_route_return_mix_b600_summary.csv`; b600 pairwise `experiments/runs/topology_return_cost_route_return_mix_b600_pairwise.csv`, `experiments/runs/topology_return_cost_route_return_mix_b600_pairwise_by_instance.csv`, and `experiments/runs/topology_return_cost_route_return_mix_b600_pairwise_summary.csv`; b1200 raw `experiments/runs/topology_return_cost_route_return_mix_b1200.csv`; b1200 summary `experiments/runs/topology_return_cost_route_return_mix_b1200_summary.csv`; b1200 pairwise `experiments/runs/topology_return_cost_route_return_mix_b1200_pairwise.csv`, `experiments/runs/topology_return_cost_route_return_mix_b1200_pairwise_by_instance.csv`, and `experiments/runs/topology_return_cost_route_return_mix_b1200_pairwise_summary.csv`.

## Required Tests

- `unit_tests` Unit tests: add focused tests for mixed route-return perturbation accounting, plus run `PYTHONPATH=src python -m unittest tests.test_topology_return_cost_smoke tests.test_ils tests.test_grasp_vnd`.
- `regression_tests` Regression tests: preserve existing `grasp_vnd`, `ils`, and `ils_return_cost` topology-return-cost rows and operator-count fields; run `PYTHONPATH=src python -m unittest tests.test_baselines tests.test_research_hypothesis_registry tests.test_research_cycle_queue_inspector tests.test_next_session_preflight`.
- `readiness_preflight_command` Research-cycle readiness preflight command: python scripts/check_research_cycle_readiness.py docs/reproducibility/research-cycle-topology-return-cost-route-return-mix.md
- `focused_smoke_command` Focused smoke command: after adding the `ils_route_return_mix` runner label, run `PYTHONPATH=src python scripts/run_topology_return_cost_smoke.py --max-cities 14 --max-states 25000000 --scenario-config experiments/configs/topology_return_cost_smoke_scenarios_v1.json --heuristic grasp_vnd --heuristic ils --heuristic ils_return_cost --heuristic ils_route_return_mix --heuristic-runs 10 --heuristic-budget 600 --protocol-label topology_return_cost_route_return_mix_b600_v1 --analysis-scope topology_return_cost_route_return_mix_b600 --output experiments/runs/topology_return_cost_route_return_mix_b600.csv --summary-output experiments/runs/topology_return_cost_route_return_mix_b600_summary.csv`; then run the same `PYTHONPATH=src python scripts/run_topology_return_cost_smoke.py` command with `--heuristic-budget 1200`, `--protocol-label topology_return_cost_route_return_mix_b1200_v1`, `--analysis-scope topology_return_cost_route_return_mix_b1200`, `--output experiments/runs/topology_return_cost_route_return_mix_b1200.csv`, and `--summary-output experiments/runs/topology_return_cost_route_return_mix_b1200_summary.csv`; then run `PYTHONPATH=src python scripts/analyze_config_pairwise.py` for the b600 and b1200 outputs with evidence label `new_variant_heuristic_result` and the pair specs listed in `experiments/protocols/research_cycle_queue_v1.json`.
- `full_python_command` Full Python command: PYTHONPATH=src python -m unittest discover -s tests
- `rust_command_or_not_required` Rust command if Rust/parser/exact semantics are touched: not required unless Rust/parser/exact semantics are touched
- `hygiene_validator_command` Hygiene validator command: python scripts/validate_reproducibility_hygiene.py --include-csv --json

## Result Artifacts

- `raw_csv` Raw CSV: `experiments/runs/topology_return_cost_route_return_mix_b600.csv` and `experiments/runs/topology_return_cost_route_return_mix_b1200.csv`
- `summary_csv` Summary CSV: `experiments/runs/topology_return_cost_route_return_mix_b600_summary.csv` and `experiments/runs/topology_return_cost_route_return_mix_b1200_summary.csv`
- `pairwise_csv_when_controlled` Pairwise CSV when controlled: `experiments/runs/topology_return_cost_route_return_mix_b600_pairwise.csv`, `experiments/runs/topology_return_cost_route_return_mix_b600_pairwise_by_instance.csv`, `experiments/runs/topology_return_cost_route_return_mix_b600_pairwise_summary.csv`, `experiments/runs/topology_return_cost_route_return_mix_b1200_pairwise.csv`, `experiments/runs/topology_return_cost_route_return_mix_b1200_pairwise_by_instance.csv`, and `experiments/runs/topology_return_cost_route_return_mix_b1200_pairwise_summary.csv`
- `report_path` Report path: docs/reproducibility/topology-return-cost-route-return-mix-report.md
- `roadmap_update` Roadmap update: add executed decision and limitations to `docs/reproducibility/next-session-roadmap.md`.
- `artifact_index_update` Artifact-index update: add protocol/report/output references to `docs/reproducibility/reproducibility-artifact-index.md`.
- `executed_decision` Executed decision: keep `ils_return_cost` as the scoped topology-return-cost-aware comparator; treat `ils_route_return_mix` as diagnostic mixed-policy evidence, not as a baseline or expansion candidate.

## Interpretation Boundary

- `allowed_claims_if_successful` Allowed Claims If Successful: claim only that the tested mixed candidate produced local `new_variant_heuristic_result` evidence on the topology-dependent return-cost variation, specified non-Euclidean instances, budgets, seeds, controls, and scenarios.
- `forbidden_claims` What this cycle cannot claim:
  - Do not claim the broad project objective is complete from one cycle record.
  - Do not claim the active workspace is a full reproduction of the original SBPO 2025 benchmark.
  - Do not claim Euclidean reproduction is complete.
  - Do not claim local Euclidean costs below paper values are improvements on the same paper instances.
  - Do not claim local GNU GLPK 5.0 is the original GLPK environment.
  - Do not report exact gaps from heuristic-only evidence.
  - Do not promote a heuristic baseline from a smoke-only cycle.
  - Do not label new variant results as SBPO 2025 reproduction.
  - Do not claim the local memetic implementation is the unavailable original SBPO 2025 memetic implementation.
  - Do not claim this is a global CaRS baseline.
  - Do not claim this resolves Euclidean comparability.
  - Do not treat the witness-return scenario as an unbiased scenario sample.
  - Do not compare changed return-cost outputs as SBPO 2025 reproduction.
- `exact_gap_policy` How exact gaps are computed or why they are absent: exact gaps are computed only against the topology-return-cost exact-DP rows for the same scenario; do not reuse default SBPO-compatible exact costs for changed return-cost scenarios.
- `euclidean_policy` How Euclidean evidence is handled: diagnostic only unless primary EUC_2D/VECTOR evidence is obtained
- `remaining_hypotheses` Which claims remain hypotheses: global baseline promotion, Euclidean transfer, full exact-known expansion, and dominance over GRASP+VND remain hypotheses until separate evidence exists.

## Closeout Checklist

- `commands_recorded` Commands recorded exactly: yes; see `docs/reproducibility/topology-return-cost-route-return-mix-report.md`.
- `seeds_budget_scenarios_outputs_recorded` Seeds, budget, scenarios, and output paths recorded: yes; seed base `20260612`, budgets `600` and `1200` `solution_cost_calls`, topology-return-cost scenario config, six non-Euclidean instances, and b600/b1200 output paths are recorded in this starter.
- `outputs_saved` Raw and processed outputs saved: yes; b600 and b1200 raw, summary, pairwise, pairwise-by-instance, and pairwise-summary CSVs exist.
- `evidence_labels_checked` Evidence labels checked: yes; exact rows use `new_variant_exact_result`, heuristic and pairwise rows use `new_variant_heuristic_result`.
- `pairwise_comparison_when_controlled` Pairwise comparison included when a control is used: yes; `ils_route_return_mix` is compared against `ils_return_cost`, generic `ils`, and `grasp_vnd` for each topology-return-cost scenario at b600 and b1200.
- `focused_tests_run` Focused tests run: yes; `PYTHONPATH=src python -m unittest tests.test_ils tests.test_topology_return_cost_smoke` passed with 49 tests.
- `full_python_suite_run` Full Python suite run: yes; `PYTHONPATH=src python -m unittest discover -s tests` passed with 403 tests.
- `rust_tests_run_or_not_required` Rust tests run or explicitly not required: not required
- `hygiene_validator_run` Hygiene validator run: yes; `python scripts/validate_reproducibility_hygiene.py --include-csv --json` returned `status: ok`.
- `roadmap_and_artifact_index_updated` Roadmap and artifact index updated: yes.
- `dirty_worktree_scope_listed` Dirty worktree scope listed: yes; dirty entries belong to this cycle until committed.
