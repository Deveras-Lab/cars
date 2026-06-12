# ILS Adaptive ALNS No-Improvement Fallback Diagnostic Report

Date: 2026-06-12

## Scope

This report documents a small tail-risk diagnostic for the Python ILS adaptive
ALNS scaffold.

Evidence class: `new_heuristic_result`.

Validation track: exact-known non-Euclidean instances up to 14 cities. Euclidean
`EUC_2D`/`VECTOR` instances remain excluded because their original conversion
semantics are unresolved.

## Diagnostic Factor

The previous adaptive ALNS reward experiment added
`adaptive_alns_no_improvement_reward`, but tested the relative-improvement rule
only with fallback `0.0`. This diagnostic tests whether a small positive reward
for the selected operator after a non-improving perturbation stabilizes the
adaptive weights.

Tested relative-improvement fallback values:

- `0.0`: previous relative-improvement control;
- `0.02`: small fallback;
- `0.05`: larger fallback.

The fallback is applied only after the global-best check. All operators still
decay by `adaptive_alns_decay=0.9` before the selected operator receives the
fallback reward.

## Command

```bash
python scripts/run_hard_budget_sweep.py \
  --runs 5 \
  --budget 600 \
  --budget 1200 \
  --max-cities 14 \
  --protocol-label ils_adaptive_alns_fallback_v1 \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_adaptive_alns_fallback_v1 \
  --budget-note hard_solution_cost_call_ils_adaptive_alns_fallback_v1 \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config alns_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret \
  --ils-config alns_expensive_best:100:2:1:greedy:2:default:improvement:alns_expensive_edge_best \
  --ils-config alns_adaptive_default:100:2:1:greedy:2:default:improvement:alns_adaptive:1.0:0.9:0.1:5.0 \
  --ils-config alns_adaptive_relative:100:2:1:greedy:2:default:improvement:alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.0 \
  --ils-config alns_relative_fallback_002:100:2:1:greedy:2:default:improvement:alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.02 \
  --ils-config alns_relative_fallback_005:100:2:1:greedy:2:default:improvement:alns_adaptive:0.5:0.9:0.1:5.0:relative_improvement:0.05 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_adaptive_alns_fallback_v1_runs.csv \
  --instance-output experiments/runs/ils_adaptive_alns_fallback_v1_by_instance.csv \
  --summary-output experiments/runs/ils_adaptive_alns_fallback_v1_summary.csv
```

Pairwise command:

```bash
python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_adaptive_alns_fallback_v1_runs.csv \
  --pair fb002_vs_block:ils:alns_relative_fallback_002:ils:ils_p2_block_default \
  --pair fb005_vs_block:ils:alns_relative_fallback_005:ils:ils_p2_block_default \
  --pair fb002_vs_relative0:ils:alns_relative_fallback_002:ils:alns_adaptive_relative \
  --pair fb005_vs_relative0:ils:alns_relative_fallback_005:ils:alns_adaptive_relative \
  --pair fb002_vs_adaptive_default:ils:alns_relative_fallback_002:ils:alns_adaptive_default \
  --pair fb005_vs_adaptive_default:ils:alns_relative_fallback_005:ils:alns_adaptive_default \
  --pair fb002_vs_fb005:ils:alns_relative_fallback_002:ils:alns_relative_fallback_005 \
  --pair fb002_vs_route_regret:ils:alns_relative_fallback_002:ils:alns_route_block_regret \
  --pair fb002_vs_expensive_best:ils:alns_relative_fallback_002:ils:alns_expensive_best \
  --protocol-label ils_adaptive_alns_fallback_v1_pairwise \
  --evidence-label new_heuristic_result \
  --analysis-scope ils_adaptive_alns_fallback_v1 \
  --output experiments/runs/ils_adaptive_alns_fallback_v1_pairwise_runs.csv \
  --instance-output experiments/runs/ils_adaptive_alns_fallback_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_adaptive_alns_fallback_v1_pairwise_summary.csv
```

## Outputs

- `experiments/runs/ils_adaptive_alns_fallback_v1_runs.csv`
- `experiments/runs/ils_adaptive_alns_fallback_v1_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_fallback_v1_summary.csv`
- `experiments/runs/ils_adaptive_alns_fallback_v1_pairwise_runs.csv`
- `experiments/runs/ils_adaptive_alns_fallback_v1_pairwise_by_instance.csv`
- `experiments/runs/ils_adaptive_alns_fallback_v1_pairwise_summary.csv`

The sweep produced 1,530 raw rows: 17 instances, 2 budgets, 9 configurations,
and 5 fixed-seed runs per instance/configuration/budget. The summary reports
zero over-budget rows for every configuration.

## Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_rcl2_lsp1` | 5/17 | 9/85 | 15.650915% | 11.789474% | 0 |
| 600 | `alns_adaptive_default` | 9/17 | 17/85 | 5.845516% | 1.696970% | 0 |
| 600 | `alns_adaptive_relative` | 8/17 | 19/85 | 6.004601% | 2.615933% | 0 |
| 600 | `alns_relative_fallback_002` | 6/17 | 16/85 | 6.092199% | 2.615933% | 0 |
| 600 | `alns_relative_fallback_005` | 9/17 | 20/85 | 5.322897% | 2.252816% | 0 |
| 600 | `alns_expensive_best` | 5/17 | 10/85 | 5.290586% | 2.970297% | 0 |
| 600 | `alns_route_block_regret` | 9/17 | 20/85 | 6.132623% | 2.666667% | 0 |
| 600 | `ils_p2_block_default` | 6/17 | 10/85 | 5.389944% | 2.377972% | 0 |
| 600 | `memetic_p50_lp1` | 0/17 | 0/85 | 21.742699% | 18.022528% | 0 |
| 1200 | `grasp_rcl2_lsp1` | 8/17 | 15/85 | 8.941743% | 2.666667% | 0 |
| 1200 | `alns_adaptive_default` | 8/17 | 19/85 | 2.817686% | 1.452785% | 0 |
| 1200 | `alns_adaptive_relative` | 9/17 | 24/85 | 2.918002% | 0.672043% | 0 |
| 1200 | `alns_relative_fallback_002` | 10/17 | 27/85 | 2.776059% | 0.896287% | 0 |
| 1200 | `alns_relative_fallback_005` | 9/17 | 23/85 | 3.523985% | 1.696970% | 0 |
| 1200 | `alns_expensive_best` | 9/17 | 18/85 | 4.617465% | 1.197605% | 0 |
| 1200 | `alns_route_block_regret` | 12/17 | 31/85 | 4.338061% | 0.896287% | 0 |
| 1200 | `ils_p2_block_default` | 10/17 | 23/85 | 3.858416% | 0.968523% | 0 |
| 1200 | `memetic_p50_lp1` | 0/17 | 0/85 | 15.927355% | 8.837772% | 0 |

## Pairwise Highlights

Source: `experiments/runs/ils_adaptive_alns_fallback_v1_pairwise_summary.csv`.

Positive mean gap deltas mean the fallback variant has a higher mean gap than
the comparator. Negative values favor the fallback variant.

| Budget | Pair | First better | Second better | Ties | Mean gap delta | Sign-test p |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `fallback_002` vs `block_reinsert` | 39/85 | 34/85 | 12 | 0.702255 pp | 0.6399729 |
| 600 | `fallback_005` vs `block_reinsert` | 41/85 | 29/85 | 15 | -0.067047 pp | 0.1882162 |
| 600 | `fallback_002` vs `relative_0` | 14/85 | 15/85 | 56 | 0.087598 pp | 1.0000000 |
| 600 | `fallback_005` vs `relative_0` | 24/85 | 17/85 | 44 | -0.681705 pp | 0.3488889 |
| 600 | `fallback_002` vs `fallback_005` | 11/85 | 19/85 | 55 | 0.769303 pp | 0.2004884 |
| 1200 | `fallback_002` vs `block_reinsert` | 35/85 | 24/85 | 26 | -1.082357 pp | 0.1925265 |
| 1200 | `fallback_005` vs `block_reinsert` | 31/85 | 31/85 | 23 | -0.334430 pp | 1.0000000 |
| 1200 | `fallback_002` vs `relative_0` | 14/85 | 17/85 | 54 | -0.141943 pp | 0.7201001 |
| 1200 | `fallback_005` vs `relative_0` | 15/85 | 29/85 | 41 | 0.605983 pp | 0.0487668 |
| 1200 | `fallback_002` vs `fallback_005` | 28/85 | 10/85 | 47 | -0.747926 pp | 0.0050976 |

## Operator Diagnostics

Summary-level adaptive operator counts for the fallback variants:

| Budget | Config | Operator counts | Best-update counts | Mean final weights |
| ---: | --- | --- | --- | --- |
| 600 | `fallback_002` | `expensive_edge+block_best:1431`; `expensive_edge+regret:563`; `route_block+block_best:1525`; `route_block+regret:1371` | `expensive_edge+block_best:222`; `expensive_edge+regret:112`; `route_block+block_best:220`; `route_block+regret:280` | `expensive_edge+block_best:0.806714`; `expensive_edge+regret:0.589522`; `route_block+block_best:0.914154`; `route_block+regret:1.195938` |
| 600 | `fallback_005` | `expensive_edge+block_best:1427`; `expensive_edge+regret:542`; `route_block+block_best:1540`; `route_block+regret:1469` | `expensive_edge+block_best:219`; `expensive_edge+regret:100`; `route_block+block_best:227`; `route_block+regret:298` | `expensive_edge+block_best:0.972975`; `expensive_edge+regret:0.624591`; `route_block+block_best:0.974356`; `route_block+regret:1.271825` |
| 1200 | `fallback_002` | `expensive_edge+block_best:2208`; `expensive_edge+regret:1390`; `route_block+block_best:2980`; `route_block+regret:2292` | `expensive_edge+block_best:225`; `expensive_edge+regret:159`; `route_block+block_best:341`; `route_block+regret:341` | `expensive_edge+block_best:0.308086`; `expensive_edge+regret:0.339991`; `route_block+block_best:0.489667`; `route_block+regret:0.689239` |
| 1200 | `fallback_005` | `expensive_edge+block_best:2321`; `expensive_edge+regret:1324`; `route_block+block_best:3064`; `route_block+regret:2173` | `expensive_edge+block_best:226`; `expensive_edge+regret:148`; `route_block+block_best:334`; `route_block+regret:314` | `expensive_edge+block_best:0.482300`; `expensive_edge+regret:0.482756`; `route_block+block_best:0.705717`; `route_block+regret:0.712289` |

The positive fallback keeps more operators above the lower weight bound. The
larger fallback `0.05` increases final weights more strongly, which appears
useful at budget 600 but harmful at budget 1200.

## Interpretation

The no-improvement fallback is useful as a risk-control diagnostic, but it is
not selected as a new baseline.

Main observations:

- At budget 600, `fallback_005` has the best exact-match count among adaptive
  relative variants and slightly improves mean gap over `block_reinsert`, but
  the paired evidence is weak and the improvement does not persist at budget
  1200.
- At budget 1200, `fallback_002` has the best adaptive mean gap, improves over
  `block_reinsert` by 1.082357 percentage points in mean gap, and reaches
  27/85 exact matches, but it still has fewer exact matches than
  `alns_route_block_regret` and does not dominate the zero-fallback relative
  rule pairwise.
- `fallback_005` is too aggressive for budget 1200: it is significantly worse
  than the zero-fallback relative rule by the paired sign test reported in this
  diagnostic (`p=0.0487668`), while also having a worse mean gap.
- The fallback grid changes adaptive weight dynamics, but the 5-run protocol
  remains below the evidence threshold required to change the project baseline.

Decision: keep `ils_p2_block_default` as the current best hard-budget heuristic
control on the exact-known non-Euclidean track. Keep
`alns_relative_fallback_002` as the most promising fallback candidate for future
risk-control tuning, especially at budget 1200. Do not promote
`alns_relative_fallback_005`.

This is not a Euclidean reproduction claim, not a claim of global algorithmic
dominance, and not evidence that the original paper's Euclidean rows have been
resolved.

## Validation

The experiment completed with:

- 17 exact-known non-Euclidean instances up to 14 cities;
- 5 fixed-seed runs per instance/configuration/budget;
- budgets `600` and `1200` measured in `solution_cost_calls`;
- zero over-budget runs in the generated summary.

Automated test validation for this documentation cycle:

```bash
python -m unittest tests.test_next_session_roadmap
python -m unittest discover -s tests
cargo test --release
```

Results:

- roadmap reference test: 2 tests passed;
- Python full suite: 113 tests passed;
- Rust release suite: 6 tests passed.

## Next Work

The next adaptive ALNS step should test an actual negative feedback mechanism,
not only positive fallback reward:

1. add an operator penalty when the selected operator leads to a candidate local
   optimum above a configured gap or cost-delta threshold;
2. keep `fallback_002`, `adaptive_relative`, `adaptive_default`, and
   `block_reinsert` in the comparison set;
3. keep output labels as `new_heuristic_result`;
4. preserve exact-known non-Euclidean instances as the primary validation
   track.
