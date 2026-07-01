# Phase 9 Cycle 1 GRASP Car-Aware Train Smoke

Generated: 2026-06-29

## Scope

This is a train-only diagnostic smoke for `phase9_cycle01_grasp_car_aware_construction`.
It does not inspect validation rows and does not execute or inspect `final_holdout_locked`
rows. The final holdout remains locked.

## Candidate

- Candidate config: `phase9_grasp_car_aware`
- Algorithm family: `grasp_vnd`
- Construction profile: `car_aware`
- Control configs: `phase8_grasp_vnd_control`, `phase8_ils_regret_control`
- Train instances: `Mauritania10n`, `AfricaSul11n`, `Angola12n`
- Budgets: `600`, `1200`
- Runs per instance and budget: `1`
- Evidence label: `diagnostic_evidence`

The implementation adds a `car_aware` GRASP construction score that approximates the
two-edge lifecycle cost of continuing a car versus returning it at a returnable
candidate city and switching to a car available at that city. It also records
`construction_profile` in hard-budget sweep parameter signatures.

## Results

Lower cost is better. Positive mean delta means the candidate was worse than the
second config.

| Budget | Pair | Candidate Better | Control Better | Mean Delta Cost | Mean Delta Exact Gap % | Signal |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 600 | `car_aware_vs_grasp_control` | 2 | 1 | 0.667 | -0.983 | mixed |
| 600 | `car_aware_vs_ils_regret` | 1 | 2 | 3.333 | 0.780 | weak negative |
| 1200 | `car_aware_vs_grasp_control` | 0 | 3 | 19.333 | 1.695 | negative |
| 1200 | `car_aware_vs_ils_regret` | 0 | 3 | 25.333 | 1.695 | negative |

At the larger smoke budget, `phase9_grasp_car_aware` lost all paired train
instances against both frozen controls. This is not a credible train signal for
validation replay.

## Decision

Do not promote `phase9_grasp_car_aware` to validation in its current form. The
cycle-1 train smoke falsifies the current scalar lifecycle score as a candidate
for immediate selection. Next Phase 9 work should either redesign the GRASP
construction score with a focused ablation, or move to the planned
`phase9_cycle02_ils_gvns_route_segment_confirmation` train-only hypothesis.

## Artifacts

- Raw runs: `experiments/runs/phase9_cycle01_grasp_car_aware_train_smoke_runs.csv`
- By-instance summary: `experiments/runs/phase9_cycle01_grasp_car_aware_train_smoke_by_instance.csv`
- Summary: `experiments/runs/phase9_cycle01_grasp_car_aware_train_smoke_summary.csv`
- Pairwise runs: `experiments/runs/phase9_cycle01_grasp_car_aware_train_smoke_pairwise_runs.csv`
- Pairwise by-instance summary: `experiments/runs/phase9_cycle01_grasp_car_aware_train_smoke_pairwise_by_instance.csv`
- Pairwise summary: `experiments/runs/phase9_cycle01_grasp_car_aware_train_smoke_pairwise_summary.csv`

## Validation

```text
python -m unittest tests.test_grasp_vnd tests.test_hard_budget_sweep: 53 tests passed
python -m py_compile src/graph_optimization/grasp_vnd.py scripts/run_hard_budget_sweep.py tests/test_grasp_vnd.py tests/test_hard_budget_sweep.py: passed
python scripts/validate_phase8_nonholdout_freeze.py --skip-code-snapshot --json: status ok, final_holdout_unlocked=false
python scripts/validate_phase9_readiness.py --json: status ok, phase9_gate_status=ready_for_cycle_1_train_tuning, final_holdout_unlocked=false
python -m unittest tests.test_phase8_nonholdout_freeze tests.test_phase9_readiness tests.test_grasp_vnd tests.test_hard_budget_sweep: 61 tests passed
python scripts/run_hard_budget_sweep.py ... --protocol-label phase9_cycle01_grasp_car_aware_train_smoke_v1: wrote 30 train-only rows
python scripts/analyze_config_pairwise.py ... --protocol-label phase9_cycle01_grasp_car_aware_train_smoke_pairwise_v1: wrote 12 paired run rows
```
