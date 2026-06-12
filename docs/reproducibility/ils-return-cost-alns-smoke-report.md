# ILS Return-Cost ALNS Smoke Report

Date: 2026-06-12

## Scope

This report documents a small metaheuristic diagnostic for the Python ILS
research scaffold. It adds a fixed ALNS removal policy that targets expensive
rental return fees directly.

Evidence class: `diagnostic_evidence`.

Validation track: exact-known non-Euclidean smoke instances only:
`Mauritania10n`, `Colombia11n`, and `Angola12n`. Euclidean `EUC_2D`/`VECTOR`
instances remain excluded because their original conversion semantics are
unresolved.

## Operator

The new perturbation profiles are:

- `alns_return_cost_best`: remove a block from a high-return-fee rental segment
  and repair with block insertion;
- `alns_return_cost_regret`: remove a block from a high-return-fee rental
  segment and repair with regret insertion.

For each rental segment, the removal score is the return fee:

```text
return_cost(car, pickup_city, dropoff_city)
```

Segments with zero return fee or same pickup/dropoff city are ignored. If no
positive return-fee segment is available, the operator falls back to random
route-block destruction. The repaired tour uses the existing cheapest-edge car
assignment, feasibility repair, and local search machinery. Operator counts are
recorded as `return_cost+block_best` or `return_cost+regret`.

This does not change parser semantics, evaluator semantics, exact solvers, Rust
code, instance files, or the Euclidean conversion path.

## Commands

Smoke command:

```bash
PYTHONPATH=src python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car \
  --runs 3 \
  --budget 600 \
  --budget-note hard_solution_cost_call_ils_return_cost_smoke \
  --protocol-label ils_return_cost_alns_smoke \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config ils_return_cost_regret:100:2:1:greedy:2:default:improvement:alns_return_cost_regret \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_return_cost_alns_smoke_runs.csv \
  --instance-output experiments/runs/ils_return_cost_alns_smoke_by_instance.csv \
  --summary-output experiments/runs/ils_return_cost_alns_smoke_summary.csv
```

Pairwise command:

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py \
  --input experiments/runs/ils_return_cost_alns_smoke_runs.csv \
  --pair return_vs_block:ils:ils_return_cost_regret:ils:ils_p2_block_default \
  --pair return_vs_grasp:ils:ils_return_cost_regret:grasp_vnd:grasp_rcl2_lsp1 \
  --pair return_vs_memetic:ils:ils_return_cost_regret:memetic:memetic_p50_lp1 \
  --protocol-label ils_return_cost_alns_smoke_pairwise \
  --analysis-scope ils_return_cost_alns_smoke_pairwise \
  --output experiments/runs/ils_return_cost_alns_smoke_pairwise_runs.csv \
  --instance-output experiments/runs/ils_return_cost_alns_smoke_pairwise_by_instance.csv \
  --summary-output experiments/runs/ils_return_cost_alns_smoke_pairwise_summary.csv
```

## Outputs

- `experiments/protocols/ils_return_cost_alns_smoke_v1.json`
- `experiments/runs/ils_return_cost_alns_smoke_runs.csv`
- `experiments/runs/ils_return_cost_alns_smoke_by_instance.csv`
- `experiments/runs/ils_return_cost_alns_smoke_summary.csv`
- `experiments/runs/ils_return_cost_alns_smoke_pairwise_runs.csv`
- `experiments/runs/ils_return_cost_alns_smoke_pairwise_by_instance.csv`
- `experiments/runs/ils_return_cost_alns_smoke_pairwise_summary.csv`

The smoke produced 36 raw rows, 12 by-instance rows, and 4 summary rows. The
pairwise analysis produced 27 paired run rows, 9 paired instance rows, and 3
paired summary rows.

## Smoke Summary

| Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Over-budget runs |
| --- | ---: | ---: | ---: | ---: | ---: |
| `grasp_rcl2_lsp1` | 3/3 | 4/9 | 6.813028% | 0.745156% | 0 |
| `ils_p2_block_default` | 2/3 | 3/9 | 0.272221% | 0.156495% | 0 |
| `ils_return_cost_regret` | 2/3 | 4/9 | 1.313217% | 0.745156% | 0 |
| `memetic_p50_lp1` | 0/3 | 0/9 | 5.943722% | 3.129657% | 0 |

All rows respected the hard `solution_cost_calls` budget. Every run stopped at
600 observed evaluations.

## Pairwise Summary

Rows compare `ils_return_cost_regret` as the first configuration against each
control. Negative mean deltas favor the return-cost candidate.

| Pair | First better | Second better | Ties | Mean gap delta |
| --- | ---: | ---: | ---: | ---: |
| `return_vs_block` | 2/9 | 4/9 | 3/9 | +1.040995 pp |
| `return_vs_grasp` | 4/9 | 2/9 | 3/9 | -5.499811 pp |
| `return_vs_memetic` | 7/9 | 0/9 | 2/9 | -4.630505 pp |

The negative result against `ils_p2_block_default` is driven by `Colombia11n`,
where the return-cost candidate had mean gap 3.442880% versus 0.156495% for
the block-reinsert control. On `Mauritania10n`, the return-cost candidate
matched the exact value in all three runs. On `Angola12n`, it reached one exact
match and tied the block control by mean cost.

## Interpretation

The operator is feasible, budget-accounted, and CaRS-specific, but the smoke
does not justify baseline promotion or automatic expansion to the full
exact-known set. It is better than the local memetic comparator and mixed but
favorable against the historical GRASP+VND control in this small sample. It is
worse than the current ILS control by mean gap and paired direction.

Decision: keep `ils_return_cost_regret` as diagnostic evidence. A follow-up
should not simply rerun it unchanged; use it only as one component in a mixed
policy that can fall back to `block_reinsert` or route-block regret when return
fees are not the limiting structure.

## Tests

Focused validation run:

```bash
PYTHONPATH=src python -m unittest tests.test_ils tests.test_hard_budget_sweep
```

Result: 63 tests passed.

Rust tests were not run because no Rust, parser, evaluator, or exact-solver
semantics were changed.
