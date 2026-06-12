# Scored VND Decay Tuning Report

Date: 2026-06-12

## Scope

This report documents a narrow tuning experiment for the score-and-decay VND
ordering policy in the GRASP+VND scaffold.

Evidence label: `new_heuristic_result`.

Analysis scope: `equal_budget_scored_vnd_decay_tuning`.

Validation track: exact-known non-Euclidean instances up to 14 cities.

The Euclidean benchmark rows remain excluded because the original
`EUC_2D`/`VECTOR` semantics are unresolved.

## Hypothesis

The previous default scored policy with `vnd_score_decay=0.75` showed a small
positive signal only at the larger budget. This tuning pass tests whether that
signal is sensitive to the decay value.

## Command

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

Pairwise analysis:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/scored_vnd_decay_tuning_v1_runs.csv \
  --protocol-label scored_vnd_decay_tuning_v1_pairwise \
  --analysis-scope equal_budget_scored_vnd_decay_tuning_pairwise \
  --output experiments/runs/scored_vnd_decay_tuning_v1_pairwise_runs.csv \
  --instance-output experiments/runs/scored_vnd_decay_tuning_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/scored_vnd_decay_tuning_v1_pairwise_summary.csv
```

## Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Instance-best count | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 7/17 | 20/170 | 14.662649% | 8.092567% | 16 | 0 |
| 600 | `grasp_scored_d025` | 7/17 | 20/170 | 14.735501% | 8.092567% | 17 | 0 |
| 600 | `grasp_scored_d050` | 7/17 | 20/170 | 14.715019% | 8.092567% | 17 | 0 |
| 600 | `grasp_scored_d075` | 7/17 | 20/170 | 14.691528% | 8.092567% | 16 | 0 |
| 600 | `grasp_scored_d090` | 7/17 | 20/170 | 14.691528% | 8.092567% | 16 | 0 |
| 600 | `memetic_p50_lp1` | 1/17 | 1/170 | 20.108650% | 14.278814% | 1 | 0 |
| 1200 | `grasp_rcl2_lsp1` | 11/17 | 33/170 | 8.729245% | 1.911556% | 15 | 0 |
| 1200 | `grasp_scored_d025` | 11/17 | 31/170 | 9.025294% | 2.581847% | 15 | 0 |
| 1200 | `grasp_scored_d050` | 12/17 | 34/170 | 8.729208% | 2.386591% | 16 | 0 |
| 1200 | `grasp_scored_d075` | 12/17 | 33/170 | 8.698559% | 1.911556% | 16 | 0 |
| 1200 | `grasp_scored_d090` | 11/17 | 31/170 | 8.685006% | 1.911556% | 15 | 0 |
| 1200 | `memetic_p50_lp1` | 1/17 | 1/170 | 16.397883% | 8.836299% | 1 | 0 |

The instance-best count comes from
`experiments/runs/scored_vnd_decay_tuning_v1_by_instance.csv`; ties are counted
for each configuration.

Scored-order audit:

| Budget | Config | Runs with order update | Mean order updates |
| ---: | --- | ---: | ---: |
| 600 | `grasp_scored_d025` | 82/170 | 0.576471 |
| 600 | `grasp_scored_d050` | 66/170 | 0.447059 |
| 600 | `grasp_scored_d075` | 54/170 | 0.352941 |
| 600 | `grasp_scored_d090` | 53/170 | 0.329412 |
| 1200 | `grasp_scored_d025` | 137/170 | 1.523529 |
| 1200 | `grasp_scored_d050` | 124/170 | 1.258824 |
| 1200 | `grasp_scored_d075` | 101/170 | 0.829412 |
| 1200 | `grasp_scored_d090` | 93/170 | 0.670588 |

## Pairwise Control Comparison

Control baseline: `grasp_rcl2_lsp1`.

| Budget | Candidate | Control better | Candidate better | Ties | Control non-tie win rate | Sign-test p | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_scored_d025` | 12/170 | 11/170 | 147 | 0.521739 | 1.000000e+00 | -0.072851 pp |
| 600 | `grasp_scored_d050` | 8/170 | 10/170 | 152 | 0.444444 | 8.145294e-01 | -0.052370 pp |
| 600 | `grasp_scored_d075` | 5/170 | 4/170 | 161 | 0.555556 | 1.000000e+00 | -0.028879 pp |
| 600 | `grasp_scored_d090` | 5/170 | 4/170 | 161 | 0.555556 | 1.000000e+00 | -0.028879 pp |
| 600 | `memetic_p50_lp1` | 121/170 | 49/170 | 0 | 0.711765 | 3.253171e-08 | -5.446000 pp |
| 1200 | `grasp_scored_d025` | 26/170 | 18/170 | 126 | 0.590909 | 2.912152e-01 | -0.296049 pp |
| 1200 | `grasp_scored_d050` | 22/170 | 15/170 | 133 | 0.594595 | 3.240086e-01 | 0.000037 pp |
| 1200 | `grasp_scored_d075` | 5/170 | 11/170 | 154 | 0.312500 | 2.101135e-01 | 0.030686 pp |
| 1200 | `grasp_scored_d090` | 4/170 | 9/170 | 157 | 0.307692 | 2.668457e-01 | 0.044239 pp |
| 1200 | `memetic_p50_lp1` | 139/170 | 29/170 | 2 | 0.827381 | 1.997715e-18 | -7.668638 pp |

The mean gap delta is:

```text
control GRASP gap to exact - candidate gap to exact
```

Positive values favor the scored VND candidate.

## Interpretation

Decay tuning did not produce a robust replacement for the deterministic
control. At budget 600 every scored decay has worse mean gap than
`grasp_rcl2_lsp1`. At budget 1200, decays `0.75` and `0.90` are slightly better
in mean gap, but the paired comparisons are dominated by ties and do not show a
strong effect.

The current decision is:

- keep `grasp_rcl2_lsp1` as the equal-budget GRASP+VND control;
- keep `scored` as an experimental mechanism, not a baseline;
- stop tuning decay alone;
- if continuing scored VND, test a changed rule that includes penalties for
  failed neighborhoods or reward normalization alternatives;
- otherwise move to a more structural mechanism such as ILS perturbation or
  ALNS destroy/repair.

## Limits

- This tests decay only: `0.25`, `0.50`, `0.75`, and `0.90`.
- It does not test failed-neighborhood penalties, bandit selection, or adaptive
  RCL construction.
- The work budget counts complete `solution_cost` calls only.
- The Euclidean benchmark rows remain excluded.
- Sign-test p-values are descriptive evidence for this finite local experiment,
  not proof of global algorithmic dominance.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_grasp_vnd tests.test_hard_budget_sweep
python scripts/run_hard_budget_sweep.py --instances data/instances/noneuclidean/Mauritania10n.car --runs 1 --budget 120 --grasp-config g_scored05:100:2:1:scored:0.5 --output /tmp/scored_decay_raw.csv --instance-output /tmp/scored_decay_by_instance.csv --summary-output /tmp/scored_decay_summary.csv
python scripts/run_hard_budget_sweep.py --runs 10 --protocol-label scored_vnd_decay_tuning_v1 --evidence-label new_heuristic_result --analysis-scope equal_budget_scored_vnd_decay_tuning --budget-note hard_solution_cost_call_scored_vnd_decay_tuning --budget 600 --budget 1200 --grasp-config grasp_rcl2_lsp1:100:2:1 --grasp-config grasp_scored_d025:100:2:1:scored:0.25 --grasp-config grasp_scored_d050:100:2:1:scored:0.50 --grasp-config grasp_scored_d075:100:2:1:scored:0.75 --grasp-config grasp_scored_d090:100:2:1:scored:0.90 --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/scored_vnd_decay_tuning_v1_runs.csv --instance-output experiments/runs/scored_vnd_decay_tuning_v1_by_instance.csv --summary-output experiments/runs/scored_vnd_decay_tuning_v1_summary.csv
python scripts/analyze_equal_budget_replication.py --input experiments/runs/scored_vnd_decay_tuning_v1_runs.csv --protocol-label scored_vnd_decay_tuning_v1_pairwise --analysis-scope equal_budget_scored_vnd_decay_tuning_pairwise --output experiments/runs/scored_vnd_decay_tuning_v1_pairwise_runs.csv --instance-output experiments/runs/scored_vnd_decay_tuning_v1_pairwise_by_instance.csv --summary-output experiments/runs/scored_vnd_decay_tuning_v1_pairwise_summary.csv
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- focused Python tests: 18 passed;
- full Python tests: 75 passed;
- Rust tests: 6 passed;
- decay parsing smoke rows: 3;
- raw rows: 2040;
- by-instance rows: 204;
- summary rows: 12;
- paired run rows: 1700;
- paired by-instance rows: 170;
- paired summary rows: 10;
- over-budget runs: 0.
