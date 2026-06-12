# Next Metaheuristic Experiment Smoke Report

Date: 2026-06-12

## Scope

This report documents the executed smoke for research cycle
`next-metaheuristic-experiment`.

Evidence class: `diagnostic_evidence`.

Validation track: non-Euclidean explicit-matrix instances only. Euclidean
`EUC_2D`/`VECTOR` rows are excluded because the original conversion or
generation semantics remain unresolved.

Benchmark framing: original CaRS benchmark inspired by SBPO 2025. This is not
an original GLPK-environment reproduction result, not a Euclidean result, and
not evidence that the local memetic implementation is the unavailable SBPO 2025
memetic code.

## Candidate

Candidate id: `mh_gvns_route_segment_order`.

Executable configuration:
`ils_candidate_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret`.

The candidate uses the existing ILS implementation with the fixed
`route_block+regret` perturbation profile. It is a first operational test of a
larger route-block neighborhood idea, not a complete GVNS implementation.

Controls:

- `ils_p2_block_default`
- `grasp_rcl2_lsp1`
- `memetic_p50_lp1`

## Commands

Readiness:

```bash
python scripts/check_research_cycle_readiness.py docs/reproducibility/research-cycle-next-metaheuristic-experiment.md --json
```

Smoke:

```bash
PYTHONPATH=src python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car \
  --runs 3 \
  --budget 600 \
  --seed-base 20260612 \
  --exact-source experiments/runs/rust_exact_noneuclidean_upto14.csv \
  --protocol-label next_metaheuristic_experiment_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope next_metaheuristic_experiment_smoke \
  --budget-note hard_solution_cost_call_next_metaheuristic_experiment_smoke \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --ils-config ils_candidate_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret \
  --output experiments/runs/next_metaheuristic_experiment_smoke_runs.csv \
  --instance-output experiments/runs/next_metaheuristic_experiment_smoke_by_instance.csv \
  --summary-output experiments/runs/next_metaheuristic_experiment_smoke_summary.csv
```

Pairwise analysis:

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py \
  --input experiments/runs/next_metaheuristic_experiment_smoke_runs.csv \
  --pair ils_candidate_route_block_regret_vs_ils_p2_block_default:ils:ils_candidate_route_block_regret:ils:ils_p2_block_default \
  --pair ils_candidate_route_block_regret_vs_grasp_rcl2_lsp1:ils:ils_candidate_route_block_regret:grasp_vnd:grasp_rcl2_lsp1 \
  --pair ils_candidate_route_block_regret_vs_memetic_p50_lp1:ils:ils_candidate_route_block_regret:memetic:memetic_p50_lp1 \
  --protocol-label next_metaheuristic_experiment_smoke_pairwise \
  --evidence-label diagnostic_evidence \
  --analysis-scope next_metaheuristic_experiment_smoke_pairwise \
  --output experiments/runs/next_metaheuristic_experiment_smoke_pairwise_runs.csv \
  --instance-output experiments/runs/next_metaheuristic_experiment_smoke_pairwise_by_instance.csv \
  --summary-output experiments/runs/next_metaheuristic_experiment_smoke_pairwise_summary.csv
```

## Outputs

- `experiments/runs/next_metaheuristic_experiment_smoke_runs.csv`
- `experiments/runs/next_metaheuristic_experiment_smoke_by_instance.csv`
- `experiments/runs/next_metaheuristic_experiment_smoke_summary.csv`
- `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_runs.csv`
- `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_by_instance.csv`
- `experiments/runs/next_metaheuristic_experiment_smoke_pairwise_summary.csv`

The smoke produced 36 raw rows, 12 by-instance rows, and 4 summary rows. The
pairwise analysis produced 27 paired raw rows, 9 paired instance rows, and 3
paired summary rows. All raw smoke rows have status `ok`; no over-budget row was
reported. Every run exhausted the hard `solution_cost_calls` cap, so the result
should be interpreted as equal-cap evidence, not convergence evidence.

Metric-family coverage:

- raw runs: `next_metaheuristic_experiment_smoke_runs.csv`;
- by-instance aggregation: `next_metaheuristic_experiment_smoke_by_instance.csv`;
- summary aggregation: `next_metaheuristic_experiment_smoke_summary.csv`;
- controlled pairwise rows: `next_metaheuristic_experiment_smoke_pairwise_*.csv`;
- instance-class behavior: all rows are `noneuclidean`;
- exact gaps: computed only from
  `experiments/runs/rust_exact_noneuclidean_upto14.csv`;
- time-to-best: raw rows record `best_elapsed_s`; no `evaluations_to_best`
  column is exposed by this runner, so no evaluation-to-best claim is made.

## Summary

| Config | Exact-best instances | Exact-match runs | Mean gap | Median gap | Mean cost |
| --- | ---: | ---: | ---: | ---: | ---: |
| `ils_p2_block_default` | 2/3 | 3/9 | 0.272221% | 0.156495% | 642.444444 |
| `ils_candidate_route_block_regret` | 2/3 | 3/9 | 0.635815% | 0.149031% | 644.888889 |
| `grasp_rcl2_lsp1` | 3/3 | 4/9 | 6.813028% | 0.745156% | 684.000000 |
| `memetic_p50_lp1` | 0/3 | 0/9 | 5.943722% | 3.129657% | 678.444444 |

Candidate instance behavior:

- `Mauritania10n`: exact best found; mean gap 0.054466%.
- `Colombia11n`: exact best found; mean gap 0.312989%.
- `Angola12n`: best cost 672 against exact 671; mean gap 1.539990%.

## Pairwise Results

| Pair | Candidate better | Control better | Ties | Mean gap delta | Median gap delta | Sign-test p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| vs `ils_p2_block_default` | 3/9 | 3/9 | 3/9 | 0.363594 pp | 0.000000 pp | 1.000000 |
| vs `grasp_rcl2_lsp1` | 4/9 | 4/9 | 1/9 | -6.177212 pp | 0.000000 pp | 1.000000 |
| vs `memetic_p50_lp1` | 8/9 | 1/9 | 0/9 | -5.307907 pp | -2.660407 pp | 0.0390625 |

Positive gap deltas mean the candidate has a higher exact gap than the control;
negative deltas favor the candidate.

## Interpretation

The smoke validates the execution path and supports keeping
`route_block+regret` as a diagnostic candidate, but it does not promote a new
baseline.

Main observations:

- Against the current ILS control, the candidate is inconclusive: 3 better
  paired runs, 3 worse paired runs, 3 ties, worse mean gap, and equal median
  gap.
- Against GRASP+VND, the candidate has much better mean cost and mean gap, but
  paired directions are exactly split after excluding one tie. The advantage is
  driven by `Colombia11n`; `Angola12n` favors GRASP+VND by best and mean cost.
- Against the local memetic comparator, the candidate is stronger on this
  smoke, with 8/9 paired wins and lower mean and median exact gaps.
- The candidate meets the minimal smoke threshold for a cautious confirmation
  run because all rows are `ok`, exact references are present, and it does not
  degrade both mean and median gap against every control. This is a weak
  go-forward signal, not a baseline-selection result.

Decision: keep `ils_p2_block_default` as the current hard-budget heuristic
control. Treat `ils_candidate_route_block_regret` as a route-block/regret
diversification candidate that may justify a 17-instance non-Euclidean
confirmation, preferably with budgets 600 and 1200 and at least 10 runs per
instance before any stronger claim.

## Limitations

- Smoke scale: 3 instances and 3 runs per instance.
- Exact-gap claims are only for the checked non-Euclidean local benchmark
  semantics.
- All runs exhausted the hard 600-call cap.
- No Euclidean rows were used.
- No parser, evaluator, exact solver, or problem-variation semantics changed.

## Validation

Focused validation before the smoke:

```bash
PYTHONPATH=src python -m unittest tests.test_baselines
PYTHONPATH=src python -m unittest tests.test_hard_budget_sweep
PYTHONPATH=src python -m unittest tests.test_ils
PYTHONPATH=src python -m unittest tests.test_grasp_vnd tests.test_memetic
```

Observed focused results:

- `tests.test_baselines`: 4 tests passed.
- `tests.test_hard_budget_sweep`: 24 tests passed.
- `tests.test_ils`: 39 tests passed.
- `tests.test_grasp_vnd tests.test_memetic`: 22 tests passed.

Closeout validation commands:

```bash
python scripts/check_research_cycle_readiness.py docs/reproducibility/research-cycle-next-metaheuristic-experiment.md --json
python scripts/validate_reproducibility_hygiene.py --include-csv --json
PYTHONPATH=src python -m unittest discover -s tests
git diff --check
```

Observed closeout results:

- readiness: `status=ready`, `issue_count=0`;
- hygiene validator: `status=ok`, `error_count=0`;
- full Python suite: 384 tests passed;
- `git diff --check`: no issues.

Rust tests were not required for this cycle because no Rust code, parser
semantics, evaluator semantics, or exact-solver semantics were touched.
