# ILS Threshold Acceptance Report

Date: 2026-06-12

## Scope

This report documents a controlled-worsening ILS acceptance experiment after
the ILS acceptance ablation.

Implementation evidence: `new_heuristic_result` capability in the Python ILS
research scaffold.

Smoke evidence label: `diagnostic_evidence`.

Full-run evidence label: `new_heuristic_result`.

Validation track: exact-known non-Euclidean instances only. Euclidean rows
remain excluded because the original `EUC_2D`/`VECTOR` semantics are unresolved.

## Acceptance Rule

The new ILS mode is `threshold`. It accepts a post-local-search candidate as the
new current state when:

```text
candidate_cost <= current_cost * (1 + acceptance_threshold_percent / 100)
```

The best solution returned by ILS is still the best solution seen over the run,
not necessarily the final current state.

The hard-budget sweep parser now accepts:

```text
label:iterations:perturbation_strength:local_search_passes[:initialization][:rcl_size][:neighborhood_profile][:acceptance][:acceptance_threshold_percent]
```

The threshold parameter is required for `threshold` acceptance and rejected for
non-threshold modes.

## Smoke Command

```bash
python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car \
  --runs 5 \
  --budget 300 \
  --budget 600 \
  --protocol-label ils_threshold_acceptance_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_threshold_acceptance_smoke \
  --budget-note hard_solution_cost_call_ils_threshold_acceptance_smoke \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_improve_default:100:2:1:greedy:2:default:improvement \
  --ils-config ils_p2_nonworse_default:100:2:1:greedy:2:default:non_worsening \
  --ils-config ils_p2_threshold_1pct:100:2:1:greedy:2:default:threshold:1.0 \
  --ils-config ils_p2_threshold_2p5pct:100:2:1:greedy:2:default:threshold:2.5 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_threshold_acceptance_smoke_runs.csv \
  --instance-output experiments/runs/ils_threshold_acceptance_smoke_by_instance.csv \
  --summary-output experiments/runs/ils_threshold_acceptance_smoke_summary.csv
```

Smoke companion analyses:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/ils_threshold_acceptance_smoke_runs.csv \
  --protocol-label ils_threshold_acceptance_smoke_pairwise \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_threshold_acceptance_smoke_pairwise \
  --output experiments/runs/ils_threshold_acceptance_smoke_pairwise_runs.csv \
  --instance-output experiments/runs/ils_threshold_acceptance_smoke_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_threshold_acceptance_smoke_pairwise_summary.csv

python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_threshold_acceptance_smoke_runs.csv \
  --pair threshold_1_vs_improve:ils:ils_p2_threshold_1pct:ils:ils_p2_improve_default \
  --pair threshold_2p5_vs_improve:ils:ils_p2_threshold_2p5pct:ils:ils_p2_improve_default \
  --pair threshold_1_vs_nonworse:ils:ils_p2_threshold_1pct:ils:ils_p2_nonworse_default \
  --pair threshold_2p5_vs_nonworse:ils:ils_p2_threshold_2p5pct:ils:ils_p2_nonworse_default \
  --pair threshold_2p5_vs_threshold_1:ils:ils_p2_threshold_2p5pct:ils:ils_p2_threshold_1pct \
  --protocol-label ils_threshold_acceptance_smoke_internal_pairwise \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_threshold_acceptance_smoke_internal_pairwise \
  --output experiments/runs/ils_threshold_acceptance_smoke_internal_pairwise_runs.csv \
  --instance-output experiments/runs/ils_threshold_acceptance_smoke_internal_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_threshold_acceptance_smoke_internal_pairwise_summary.csv
```

## Smoke Result

| Budget | Config | Mean run gap | Median run gap | Exact-best instances | Run exact matches | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 300 | `grasp_rcl2_lsp1` | 7.655024% | 2.384501% | 1/3 | 1/15 | 0 |
| 300 | `ils_p2_improve_default` | 20.519489% | 23.856209% | 0/3 | 0/15 | 0 |
| 300 | `ils_p2_nonworse_default` | 20.519489% | 23.856209% | 0/3 | 0/15 | 0 |
| 300 | `ils_p2_threshold_1pct` | 23.784665% | 25.818182% | 0/3 | 0/15 | 0 |
| 300 | `ils_p2_threshold_2p5pct` | 21.074440% | 12.418301% | 0/3 | 0/15 | 0 |
| 300 | `memetic_p50_lp1` | 8.015606% | 3.129657% | 0/3 | 0/15 | 0 |
| 600 | `grasp_rcl2_lsp1` | 1.536543% | 0.000000% | 3/3 | 9/15 | 0 |
| 600 | `ils_p2_improve_default` | 9.085626% | 2.980626% | 1/3 | 1/15 | 0 |
| 600 | `ils_p2_nonworse_default` | 9.539027% | 2.980626% | 1/3 | 1/15 | 0 |
| 600 | `ils_p2_threshold_1pct` | 9.771353% | 3.878788% | 1/3 | 1/15 | 0 |
| 600 | `ils_p2_threshold_2p5pct` | 5.214501% | 2.086438% | 1/3 | 1/15 | 0 |
| 600 | `memetic_p50_lp1` | 9.344667% | 6.060606% | 0/3 | 0/15 | 0 |

Smoke interpretation: `threshold_2p5` was worse at budget 300 but better than
the existing ILS acceptance controls at budget 600. That was enough to justify
a full non-Euclidean diagnostic for the 2.5% setting only.

## Full Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --protocol-label ils_threshold_acceptance_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_threshold_acceptance \
  --budget-note hard_solution_cost_call_ils_threshold_acceptance \
  --budget 600 \
  --budget 1200 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_improve_default:100:2:1:greedy:2:default:improvement \
  --ils-config ils_p2_nonworse_default:100:2:1:greedy:2:default:non_worsening \
  --ils-config ils_p2_threshold_2p5pct:100:2:1:greedy:2:default:threshold:2.5 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_threshold_acceptance_v1_runs.csv \
  --instance-output experiments/runs/ils_threshold_acceptance_v1_by_instance.csv \
  --summary-output experiments/runs/ils_threshold_acceptance_v1_summary.csv
```

Full companion analyses:

```bash
python scripts/analyze_equal_budget_replication.py \
  --input experiments/runs/ils_threshold_acceptance_v1_runs.csv \
  --protocol-label ils_threshold_acceptance_v1_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_threshold_acceptance_pairwise \
  --output experiments/runs/ils_threshold_acceptance_v1_pairwise_runs.csv \
  --instance-output experiments/runs/ils_threshold_acceptance_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_threshold_acceptance_v1_pairwise_summary.csv

python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_threshold_acceptance_v1_runs.csv \
  --pair threshold_2p5_vs_improve:ils:ils_p2_threshold_2p5pct:ils:ils_p2_improve_default \
  --pair threshold_2p5_vs_nonworse:ils:ils_p2_threshold_2p5pct:ils:ils_p2_nonworse_default \
  --pair nonworse_vs_improve:ils:ils_p2_nonworse_default:ils:ils_p2_improve_default \
  --protocol-label ils_threshold_acceptance_v1_internal_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_threshold_acceptance_internal_pairwise \
  --output experiments/runs/ils_threshold_acceptance_v1_internal_pairwise_runs.csv \
  --instance-output experiments/runs/ils_threshold_acceptance_v1_internal_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_threshold_acceptance_v1_internal_pairwise_summary.csv
```

## Full Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Instance-best count | Mean evaluations | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 7/17 | 20/170 | 14.662649% | 8.092567% | 15 | 600.000000 | 0 |
| 600 | `ils_p2_improve_default` | 1/17 | 1/170 | 19.062087% | 13.506933% | 2 | 598.341176 | 0 |
| 600 | `ils_p2_nonworse_default` | 1/17 | 1/170 | 19.197162% | 13.851797% | 2 | 598.188235 | 0 |
| 600 | `ils_p2_threshold_2p5pct` | 2/17 | 2/170 | 19.419056% | 15.712974% | 5 | 598.264706 | 0 |
| 600 | `memetic_p50_lp1` | 1/17 | 1/170 | 20.108650% | 14.278814% | 1 | 600.000000 | 0 |
| 1200 | `grasp_rcl2_lsp1` | 11/17 | 33/170 | 8.729245% | 1.911556% | 15 | 1200.000000 | 0 |
| 1200 | `ils_p2_improve_default` | 4/17 | 8/170 | 14.494762% | 10.523070% | 8 | 964.947059 | 0 |
| 1200 | `ils_p2_nonworse_default` | 7/17 | 12/170 | 14.184291% | 10.352559% | 11 | 960.676471 | 0 |
| 1200 | `ils_p2_threshold_2p5pct` | 2/17 | 2/170 | 15.094831% | 9.451436% | 5 | 880.505882 | 0 |
| 1200 | `memetic_p50_lp1` | 1/17 | 1/170 | 16.397883% | 8.836299% | 1 | 1200.000000 | 0 |

The instance-best count comes from
`experiments/runs/ils_threshold_acceptance_v1_by_instance.csv`; ties are
counted for each configuration.

## Full Pairwise Control Comparison

Control baseline: `grasp_rcl2_lsp1`.

| Budget | Candidate | Control better | Candidate better | Ties | Control non-tie win rate | Sign-test p | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 600 | `ils_p2_improve_default` | 120/170 | 44/170 | 6 | 0.731707 | 2.461226e-09 | -4.399438 pp |
| 600 | `ils_p2_nonworse_default` | 119/170 | 42/170 | 9 | 0.739130 | 1.011353e-09 | -4.534513 pp |
| 600 | `ils_p2_threshold_2p5pct` | 121/170 | 41/170 | 8 | 0.746914 | 2.321868e-10 | -4.756407 pp |
| 600 | `memetic_p50_lp1` | 121/170 | 49/170 | 0 | 0.711765 | 3.253171e-08 | -5.446000 pp |
| 1200 | `ils_p2_improve_default` | 129/170 | 25/170 | 16 | 0.837662 | 4.330781e-18 | -5.765517 pp |
| 1200 | `ils_p2_nonworse_default` | 124/170 | 27/170 | 19 | 0.821192 | 4.685814e-16 | -5.455046 pp |
| 1200 | `ils_p2_threshold_2p5pct` | 136/170 | 25/170 | 9 | 0.844720 | 1.116825e-19 | -6.365586 pp |
| 1200 | `memetic_p50_lp1` | 139/170 | 29/170 | 2 | 0.827381 | 1.997715e-18 | -7.668638 pp |

The mean gap delta is:

```text
control GRASP gap to exact - candidate gap to exact
```

Negative values favor the control.

## ILS Internal Pair Counts

Source:
`experiments/runs/ils_threshold_acceptance_v1_internal_pairwise_summary.csv`.

| Budget | Comparison | First better | Second better | Ties | Mean gap delta |
| ---: | --- | ---: | ---: | ---: | ---: |
| 600 | `threshold_2p5` vs `improve` | 61/170 | 70/170 | 39 | 0.356969 pp |
| 600 | `threshold_2p5` vs `nonworse` | 61/170 | 66/170 | 43 | 0.221894 pp |
| 600 | `nonworse` vs `improve` | 19/170 | 25/170 | 126 | 0.135075 pp |
| 1200 | `threshold_2p5` vs `improve` | 67/170 | 84/170 | 19 | 0.600069 pp |
| 1200 | `threshold_2p5` vs `nonworse` | 59/170 | 87/170 | 24 | 0.910540 pp |
| 1200 | `nonworse` vs `improve` | 38/170 | 24/170 | 108 | -0.310471 pp |

Positive mean gap deltas mean the first configuration has a higher mean gap
than the second. Negative values favor the first configuration in mean gap.

## Worsening Acceptance Diagnostics

| Config | Mean worsening acceptances per run | Max | Runs with worsening acceptance |
| --- | ---: | ---: | ---: |
| `ils_p2_improve_default` | 0.000 | 0 | 0/340 |
| `ils_p2_nonworse_default` | 0.000 | 0 | 0/340 |
| `ils_p2_threshold_2p5pct` | 4.832 | 27 | 313/340 |

## Interpretation

Static threshold acceptance is not selected as a new baseline. The 2.5% setting
looked promising in the three-instance smoke at budget 600, but that signal did
not generalize to the 17-instance protocol. It increased exact-best instances
and instance-best ties at budget 600, but it worsened mean and median gaps
relative to `improvement` and `non_worsening` at both budgets.

The result is still useful: controlled worsening is better than unconditional
`always` acceptance, but a fixed static threshold is too blunt. If acceptance
diversification is revisited, it should use a decaying or annealed schedule, or
be coupled to structured destroy/repair so that worse moves are accepted only
after a meaningful neighborhood change.

Decision for the current platform:

- keep deterministic `grasp_rcl2_lsp1` as the equal-budget control;
- keep `ils_p2_nonworse_default` as the better ILS diagnostic control at budget
  1200;
- do not promote `ils_p2_threshold_2p5pct` to baseline;
- move the next algorithmic cycle to structured destroy/repair or annealed
  acceptance, not another static-threshold grid.

## Limits

- This experiment uses exact-known non-Euclidean instances only.
- Only static thresholds of 1.0% and 2.5% were smoke-tested; only 2.5% was run
  on the full 17-instance subset.
- The work budget counts complete `solution_cost` calls only.
- The p-values are descriptive for this finite local experiment, not proof of
  global algorithmic dominance.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_ils tests.test_hard_budget_sweep
python scripts/run_hard_budget_sweep.py --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car --runs 5 --budget 300 --budget 600 --protocol-label ils_threshold_acceptance_smoke --evidence-label diagnostic_evidence --analysis-scope ils_threshold_acceptance_smoke --budget-note hard_solution_cost_call_ils_threshold_acceptance_smoke --grasp-config grasp_rcl2_lsp1:100:2:1 --ils-config ils_p2_improve_default:100:2:1:greedy:2:default:improvement --ils-config ils_p2_nonworse_default:100:2:1:greedy:2:default:non_worsening --ils-config ils_p2_threshold_1pct:100:2:1:greedy:2:default:threshold:1.0 --ils-config ils_p2_threshold_2p5pct:100:2:1:greedy:2:default:threshold:2.5 --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/ils_threshold_acceptance_smoke_runs.csv --instance-output experiments/runs/ils_threshold_acceptance_smoke_by_instance.csv --summary-output experiments/runs/ils_threshold_acceptance_smoke_summary.csv
python scripts/analyze_equal_budget_replication.py --input experiments/runs/ils_threshold_acceptance_smoke_runs.csv --protocol-label ils_threshold_acceptance_smoke_pairwise --evidence-label diagnostic_evidence --analysis-scope ils_threshold_acceptance_smoke_pairwise --output experiments/runs/ils_threshold_acceptance_smoke_pairwise_runs.csv --instance-output experiments/runs/ils_threshold_acceptance_smoke_pairwise_by_instance.csv --summary-output experiments/runs/ils_threshold_acceptance_smoke_pairwise_summary.csv
python scripts/analyze_config_pairwise.py --input experiments/runs/ils_threshold_acceptance_smoke_runs.csv --pair threshold_1_vs_improve:ils:ils_p2_threshold_1pct:ils:ils_p2_improve_default --pair threshold_2p5_vs_improve:ils:ils_p2_threshold_2p5pct:ils:ils_p2_improve_default --pair threshold_1_vs_nonworse:ils:ils_p2_threshold_1pct:ils:ils_p2_nonworse_default --pair threshold_2p5_vs_nonworse:ils:ils_p2_threshold_2p5pct:ils:ils_p2_nonworse_default --pair threshold_2p5_vs_threshold_1:ils:ils_p2_threshold_2p5pct:ils:ils_p2_threshold_1pct --protocol-label ils_threshold_acceptance_smoke_internal_pairwise --evidence-label diagnostic_evidence --analysis-scope ils_threshold_acceptance_smoke_internal_pairwise --output experiments/runs/ils_threshold_acceptance_smoke_internal_pairwise_runs.csv --instance-output experiments/runs/ils_threshold_acceptance_smoke_internal_pairwise_by_instance.csv --summary-output experiments/runs/ils_threshold_acceptance_smoke_internal_pairwise_summary.csv
python scripts/run_hard_budget_sweep.py --runs 10 --protocol-label ils_threshold_acceptance_v1 --evidence-label new_heuristic_result --analysis-scope ils_threshold_acceptance --budget-note hard_solution_cost_call_ils_threshold_acceptance --budget 600 --budget 1200 --grasp-config grasp_rcl2_lsp1:100:2:1 --ils-config ils_p2_improve_default:100:2:1:greedy:2:default:improvement --ils-config ils_p2_nonworse_default:100:2:1:greedy:2:default:non_worsening --ils-config ils_p2_threshold_2p5pct:100:2:1:greedy:2:default:threshold:2.5 --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/ils_threshold_acceptance_v1_runs.csv --instance-output experiments/runs/ils_threshold_acceptance_v1_by_instance.csv --summary-output experiments/runs/ils_threshold_acceptance_v1_summary.csv
python scripts/analyze_equal_budget_replication.py --input experiments/runs/ils_threshold_acceptance_v1_runs.csv --protocol-label ils_threshold_acceptance_v1_pairwise --evidence-label new_heuristic_result --analysis-scope ils_threshold_acceptance_pairwise --output experiments/runs/ils_threshold_acceptance_v1_pairwise_runs.csv --instance-output experiments/runs/ils_threshold_acceptance_v1_pairwise_by_instance.csv --summary-output experiments/runs/ils_threshold_acceptance_v1_pairwise_summary.csv
python scripts/analyze_config_pairwise.py --input experiments/runs/ils_threshold_acceptance_v1_runs.csv --pair threshold_2p5_vs_improve:ils:ils_p2_threshold_2p5pct:ils:ils_p2_improve_default --pair threshold_2p5_vs_nonworse:ils:ils_p2_threshold_2p5pct:ils:ils_p2_nonworse_default --pair nonworse_vs_improve:ils:ils_p2_nonworse_default:ils:ils_p2_improve_default --protocol-label ils_threshold_acceptance_v1_internal_pairwise --evidence-label new_heuristic_result --analysis-scope ils_threshold_acceptance_internal_pairwise --output experiments/runs/ils_threshold_acceptance_v1_internal_pairwise_runs.csv --instance-output experiments/runs/ils_threshold_acceptance_v1_internal_pairwise_by_instance.csv --summary-output experiments/runs/ils_threshold_acceptance_v1_internal_pairwise_summary.csv
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- focused Python tests before experiments: 26 passed;
- smoke rows: 180 raw, 36 by-instance, 12 summary;
- smoke paired rows: 150 control-paired and 150 internal-paired;
- full rows: 1700 raw, 170 by-instance, 10 summary;
- full paired rows: 1360 control-paired and 1020 internal-paired;
- over-budget runs: 0;
- focused Python tests after implementation: 28 passed;
- full Python tests: 94 passed;
- Rust tests: 6 passed.
