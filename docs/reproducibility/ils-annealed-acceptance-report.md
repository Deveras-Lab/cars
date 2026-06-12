# ILS Annealed Acceptance Diagnostic Report

Date: 2026-06-12

## Scope

This report documents the first simulated-annealing-style ILS acceptance policy
in the Python CaRS research scaffold.

Evidence class:

- three-instance smoke: `diagnostic_evidence`;
- 17-instance tuning diagnostic: `new_heuristic_result`;
- 17-instance 10-run confirmation: `new_heuristic_result`.

Validation track: exact-known non-Euclidean instances up to 14 cities. Euclidean
`EUC_2D`/`VECTOR` instances remain excluded because the original conversion
semantics are unresolved.

## Acceptance Rule

The new ILS mode is `annealed`. It accepts non-worsening post-local-search
candidates deterministically. Worsening candidates are accepted with probability:

```text
exp(-relative_worsening_percent / temperature_percent)
```

The temperature is expressed as a percentage and decays by iteration:

```text
temperature_percent(iteration) =
  initial_temperature_percent * acceptance_decay ^ iteration
```

The best solution returned by ILS remains the best solution seen during the run,
not necessarily the final current state. The hard-budget sweep parser accepts:

```text
label:iterations:perturbation_strength:local_search_passes:
initialization:rcl_size:neighborhood_profile:annealed:
initial_temperature_percent:acceptance_decay[:perturbation_profile]
```

The parser rejects missing temperature/decay fields, negative initial
temperatures, decay values outside `[0, 1]`, and numeric acceptance parameters
for non-threshold/non-annealed modes.

## Smoke Command

```bash
python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --protocol-label ils_annealed_acceptance_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_annealed_acceptance_smoke \
  --budget-note hard_solution_cost_call_ils_annealed_acceptance_smoke \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config ils_p2_nonworse_block:100:2:1:greedy:2:default:non_worsening:block_reinsert \
  --ils-config ils_threshold_2p5_block:100:2:1:greedy:2:default:threshold:2.5:block_reinsert \
  --ils-config ils_anneal_t1_d080_block:100:2:1:greedy:2:default:annealed:1.0:0.80:block_reinsert \
  --ils-config ils_anneal_t2p5_d080_block:100:2:1:greedy:2:default:annealed:2.5:0.80:block_reinsert \
  --ils-config ils_anneal_t2p5_d095_block:100:2:1:greedy:2:default:annealed:2.5:0.95:block_reinsert \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_annealed_acceptance_smoke_runs.csv \
  --instance-output experiments/runs/ils_annealed_acceptance_smoke_by_instance.csv \
  --summary-output experiments/runs/ils_annealed_acceptance_smoke_summary.csv
```

The smoke produced 240 raw rows, 48 by-instance rows, and 16 summary rows.
It had zero over-budget rows. At budget 600, `ils_anneal_t2p5_d095_block`
improved mean gap over `ils_p2_block_default` on the three-instance sample.
At budget 1200, `ils_p2_block_default` remained better in mean gap.

## 17-Instance Tuning Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --max-cities 14 \
  --protocol-label ils_annealed_acceptance_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_annealed_acceptance_v1 \
  --budget-note hard_solution_cost_call_ils_annealed_acceptance_v1 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config ils_p2_nonworse_block:100:2:1:greedy:2:default:non_worsening:block_reinsert \
  --ils-config ils_threshold_2p5_block:100:2:1:greedy:2:default:threshold:2.5:block_reinsert \
  --ils-config ils_anneal_t1_d080_block:100:2:1:greedy:2:default:annealed:1.0:0.80:block_reinsert \
  --ils-config ils_anneal_t2p5_d080_block:100:2:1:greedy:2:default:annealed:2.5:0.80:block_reinsert \
  --ils-config ils_anneal_t2p5_d095_block:100:2:1:greedy:2:default:annealed:2.5:0.95:block_reinsert \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_annealed_acceptance_v1_runs.csv \
  --instance-output experiments/runs/ils_annealed_acceptance_v1_by_instance.csv \
  --summary-output experiments/runs/ils_annealed_acceptance_v1_summary.csv
```

The five-run tuning diagnostic produced 1,360 raw rows, 272 by-instance rows,
and 16 summary rows. `ils_anneal_t2p5_d095_block` was selected for confirmation
because it had the best budget-1200 mean gap among the annealed settings and
matched or improved exact-match frequency relative to the block-reinsert
control in the five-run sample.

## Confirmation Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 10 \
  --budget 600 \
  --budget 1200 \
  --max-cities 14 \
  --protocol-label ils_annealed_acceptance_confirm_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_annealed_acceptance_confirmation \
  --budget-note hard_solution_cost_call_ils_annealed_acceptance_confirmation \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config ils_p2_nonworse_block:100:2:1:greedy:2:default:non_worsening:block_reinsert \
  --ils-config ils_threshold_2p5_block:100:2:1:greedy:2:default:threshold:2.5:block_reinsert \
  --ils-config ils_anneal_t2p5_d095_block:100:2:1:greedy:2:default:annealed:2.5:0.95:block_reinsert \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_annealed_acceptance_confirm_v1_runs.csv \
  --instance-output experiments/runs/ils_annealed_acceptance_confirm_v1_by_instance.csv \
  --summary-output experiments/runs/ils_annealed_acceptance_confirm_v1_summary.csv
```

Pairwise command:

```bash
python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_annealed_acceptance_confirm_v1_runs.csv \
  --pair anneal_vs_block:ils:ils_anneal_t2p5_d095_block:ils:ils_p2_block_default \
  --pair anneal_vs_nonworse:ils:ils_anneal_t2p5_d095_block:ils:ils_p2_nonworse_block \
  --pair anneal_vs_threshold:ils:ils_anneal_t2p5_d095_block:ils:ils_threshold_2p5_block \
  --pair anneal_vs_grasp:ils:ils_anneal_t2p5_d095_block:grasp_vnd:grasp_rcl2_lsp1 \
  --pair block_vs_grasp:ils:ils_p2_block_default:grasp_vnd:grasp_rcl2_lsp1 \
  --pair anneal_vs_memetic:ils:ils_anneal_t2p5_d095_block:memetic:memetic_p50_lp1 \
  --protocol-label ils_annealed_acceptance_confirm_v1_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_annealed_acceptance_confirmation \
  --output experiments/runs/ils_annealed_acceptance_confirm_v1_pairwise_runs.csv \
  --instance-output experiments/runs/ils_annealed_acceptance_confirm_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_annealed_acceptance_confirm_v1_pairwise_summary.csv
```

## Outputs

- `experiments/runs/ils_annealed_acceptance_smoke_runs.csv`
- `experiments/runs/ils_annealed_acceptance_smoke_by_instance.csv`
- `experiments/runs/ils_annealed_acceptance_smoke_summary.csv`
- `experiments/runs/ils_annealed_acceptance_v1_runs.csv`
- `experiments/runs/ils_annealed_acceptance_v1_by_instance.csv`
- `experiments/runs/ils_annealed_acceptance_v1_summary.csv`
- `experiments/runs/ils_annealed_acceptance_v1_pairwise_runs.csv`
- `experiments/runs/ils_annealed_acceptance_v1_pairwise_by_instance.csv`
- `experiments/runs/ils_annealed_acceptance_v1_pairwise_summary.csv`
- `experiments/runs/ils_annealed_acceptance_confirm_v1_runs.csv`
- `experiments/runs/ils_annealed_acceptance_confirm_v1_by_instance.csv`
- `experiments/runs/ils_annealed_acceptance_confirm_v1_summary.csv`
- `experiments/runs/ils_annealed_acceptance_confirm_v1_pairwise_runs.csv`
- `experiments/runs/ils_annealed_acceptance_confirm_v1_pairwise_by_instance.csv`
- `experiments/runs/ils_annealed_acceptance_confirm_v1_pairwise_summary.csv`

The confirmation run produced 2,040 raw rows, 204 by-instance rows, and 12
summary rows. The pairwise confirmation produced 2,040 paired run rows, 204
paired by-instance rows, and 12 pairwise summary rows. All confirmation
summaries report zero over-budget rows.

## Confirmation Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 7/17 | 20/170 | 14.662649% | 8.092567% | 0 |
| 600 | `ils_anneal_t2p5_d095_block` | 9/17 | 22/170 | 5.566012% | 2.289199% | 0 |
| 600 | `ils_p2_block_default` | 8/17 | 21/170 | 5.338782% | 2.398664% | 0 |
| 600 | `ils_p2_nonworse_block` | 7/17 | 17/170 | 5.846533% | 2.666667% | 0 |
| 600 | `ils_threshold_2p5_block` | 7/17 | 16/170 | 5.428495% | 2.136563% | 0 |
| 600 | `memetic_p50_lp1` | 1/17 | 1/170 | 20.108650% | 14.278814% | 0 |
| 1200 | `grasp_rcl2_lsp1` | 11/17 | 33/170 | 8.729245% | 1.911556% | 0 |
| 1200 | `ils_anneal_t2p5_d095_block` | 9/17 | 44/170 | 3.605257% | 1.203641% | 0 |
| 1200 | `ils_p2_block_default` | 11/17 | 44/170 | 3.919104% | 1.159969% | 0 |
| 1200 | `ils_p2_nonworse_block` | 11/17 | 49/170 | 4.014426% | 1.066218% | 0 |
| 1200 | `ils_threshold_2p5_block` | 8/17 | 22/170 | 3.676252% | 1.513317% | 0 |
| 1200 | `memetic_p50_lp1` | 1/17 | 1/170 | 16.397883% | 8.836299% | 0 |

## Pairwise Highlights

Source:
`experiments/runs/ils_annealed_acceptance_confirm_v1_pairwise_summary.csv`.
Positive mean gap deltas mean `ils_anneal_t2p5_d095_block` has a higher mean gap
than the comparator. Negative values favor the annealed variant.

| Budget | Pair | Annealed better | Comparator better | Ties | Mean gap delta | Sign-test p |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | vs `ils_p2_block_default` | 73/170 | 78/170 | 19 | 0.227230 pp | 0.744914 |
| 600 | vs `ils_p2_nonworse_block` | 80/170 | 74/170 | 16 | -0.280521 pp | 0.687149 |
| 600 | vs `ils_threshold_2p5_block` | 83/170 | 73/170 | 14 | 0.137516 pp | 0.471286 |
| 600 | vs `grasp_rcl2_lsp1` | 105/170 | 45/170 | 20 | -9.096637 pp | 1.058855e-06 |
| 1200 | vs `ils_p2_block_default` | 66/170 | 63/170 | 41 | -0.313847 pp | 0.860311 |
| 1200 | vs `ils_p2_nonworse_block` | 63/170 | 63/170 | 44 | -0.409169 pp | 1.000000 |
| 1200 | vs `ils_threshold_2p5_block` | 91/170 | 47/170 | 32 | -0.070995 pp | 0.000225 |
| 1200 | vs `grasp_rcl2_lsp1` | 104/170 | 41/170 | 25 | -5.123988 pp | 1.696777e-07 |

## Interpretation

The annealed acceptance mechanism is implemented and validated as a diagnostic
ILS capability, but it is not selected as a new baseline.

Main observations:

- At budget 600, `ils_anneal_t2p5_d095_block` improves exact-best instance
  count and run exact matches over `ils_p2_block_default`, but has a worse mean
  gap and loses the paired win count against the block-reinsert control.
- At budget 1200, `ils_anneal_t2p5_d095_block` improves mean gap over
  `ils_p2_block_default`, but has fewer exact-best instances, equal run exact
  matches, and no strong paired sign-test evidence against the block control.
- Annealed acceptance strongly outperforms the current Python memetic
  hard-budget baseline and GRASP+VND in this confirmation, but the active
  decision criterion is replacement of `ils_p2_block_default`, not only beating
  weaker controls.
- `ils_p2_nonworse_block` still has the highest run exact-match count at budget
  1200 among the confirmation controls, but its mean gap remains worse than the
  annealed and block-reinsert variants.

Decision: keep `ils_p2_block_default` as the current hard-budget heuristic
control on the exact-known non-Euclidean track. Keep
`ils_anneal_t2p5_d095_block` as a diagnostic acceptance candidate only.

This is not a Euclidean reproduction claim, not a claim of global algorithmic
dominance, and not evidence that the original paper's Euclidean rows have been
resolved.

## Limits

- The confirmation uses exact-known non-Euclidean instances only.
- Only three annealed parameter settings were screened before the 10-run
  confirmation.
- The work budget counts complete `solution_cost` calls only.
- The p-values are descriptive for this finite local experiment, not proof of
  global algorithmic dominance.
- The annealed schedule is coupled here to `block_reinsert`; it has not been
  tested across all perturbation families.

## Validation

Commands run after report drafting:

```bash
python -m py_compile src/graph_optimization/ils.py scripts/run_hard_budget_sweep.py
python -m unittest tests.test_ils tests.test_hard_budget_sweep tests.test_next_session_roadmap
python -m unittest discover -s tests
cargo test --release
```

Results:

- Python compile check: passed.
- Focused Python tests: 55 tests passed.
- Full Python suite: 121 tests passed.
- Rust release suite: 6 tests passed.

## Next Work

The next algorithmic cycle should move to a structurally different mechanism
instead of another acceptance-temperature grid. Recommended small targets:

1. Add a new car-aware destroy/repair operator and compare it against
   `ils_p2_block_default`, `grasp_rcl2_lsp1`, and `memetic_p50_lp1`.
2. Or return to the arbitrary return-city variation and adapt one heuristic to
   explicit return-set configuration files.
