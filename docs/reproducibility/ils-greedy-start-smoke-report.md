# ILS Greedy-Start Smoke Report

Date: 2026-06-12

## Scope

This report documents a narrow ILS initialization improvement after the first
equal-budget ILS protocol showed that random-start improvement-only ILS was not
competitive.

Evidence label: `diagnostic_evidence`.

Analysis scope: `ils_greedy_start_smoke`.

Validation track: three exact-known non-Euclidean instances:
`Mauritania10n`, `Bolivia10n`, and `Angola12n`.

The Euclidean benchmark rows remain excluded because the original
`EUC_2D`/`VECTOR` semantics are unresolved.

## Hypothesis

The random-start ILS was dominated because it spent much of the budget repairing
and improving weak random tours. A car-aware greedy-randomized start followed by
fixed-route car/segment reoptimization should give ILS a better starting point
under the same `solution_cost_calls` budget.

## Implementation

Added a second ILS initialization mode:

- `initialization=random`: previous repaired random tour and random cars;
- `initialization=greedy`: greedy-randomized route construction with a
  restricted candidate list, followed by exact fixed-route car/segment
  reoptimization.

The fixed-route construction work is counted through
`ILSResult.construction_evaluations`. The sweep script accepts the optional ILS
format:

```text
--ils-config label:iterations:perturbation_strength:local_search_passes[:initialization][:rcl_size]
```

The four-field format remains valid and defaults to `initialization=random` and
`rcl_size=2`.

## Command

```bash
python scripts/run_hard_budget_sweep.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car \
  --runs 5 \
  --budget 300 \
  --budget 600 \
  --protocol-label ils_greedy_start_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope ils_greedy_start_smoke \
  --budget-note hard_solution_cost_call_ils_greedy_start_smoke \
  --grasp-config grasp_rcl2_lsp1:100:2:1 \
  --ils-config ils_random_i100_p2_lp1:100:2:1 \
  --ils-config ils_greedy_i100_p2_lp1:100:2:1:greedy:2 \
  --memetic-config memetic_p50_lp1:50:100:1 \
  --output experiments/runs/ils_greedy_start_smoke_runs.csv \
  --instance-output experiments/runs/ils_greedy_start_smoke_by_instance.csv \
  --summary-output experiments/runs/ils_greedy_start_smoke_summary.csv
```

## Summary

| Budget | Config | Exact-best instances | Run exact matches | Mean run gap | Median run gap | Mean evaluations | Over-budget runs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 300 | `grasp_rcl2_lsp1` | 1/3 | 1/15 | 7.655024% | 2.384501% | 300.000000 | 0 |
| 300 | `ils_greedy_i100_p2_lp1` | 0/3 | 0/15 | 20.519489% | 23.856209% | 300.000000 | 0 |
| 300 | `ils_random_i100_p2_lp1` | 0/3 | 0/15 | 59.901402% | 54.098361% | 300.000000 | 0 |
| 300 | `memetic_p50_lp1` | 0/3 | 0/15 | 8.015606% | 3.129657% | 300.000000 | 0 |
| 600 | `grasp_rcl2_lsp1` | 3/3 | 9/15 | 1.536543% | 0.000000% | 600.000000 | 0 |
| 600 | `ils_greedy_i100_p2_lp1` | 1/3 | 1/15 | 9.085626% | 2.980626% | 600.000000 | 0 |
| 600 | `ils_random_i100_p2_lp1` | 1/3 | 1/15 | 31.600321% | 26.825633% | 582.466667 | 0 |
| 600 | `memetic_p50_lp1` | 0/3 | 0/15 | 9.344667% | 6.060606% | 600.000000 | 0 |

Greedy-start construction evaluations:

| Config | Min | Max | Mean |
| --- | ---: | ---: | ---: |
| `ils_greedy_i100_p2_lp1` | 20 | 30 | 24.667 |
| `ils_random_i100_p2_lp1` | 0 | 0 | 0.000 |

Run-level pair counts:

| Budget | Comparison | First better | Second better | Ties |
| ---: | --- | ---: | ---: | ---: |
| 300 | greedy ILS vs random ILS | 11/15 | 4/15 | 0 |
| 600 | greedy ILS vs random ILS | 11/15 | 4/15 | 0 |
| 300 | GRASP control vs greedy ILS | 13/15 | 2/15 | 0 |
| 600 | GRASP control vs greedy ILS | 13/15 | 1/15 | 1 |

## Interpretation

Greedy initialization is a useful structural improvement for ILS: it sharply
reduces the mean gap versus random-start ILS in this smoke subset. At budget
600, greedy ILS also becomes comparable to the local memetic configuration in
mean gap on these three instances.

This is still not a competitive replacement for the deterministic
`grasp_rcl2_lsp1` control. The control wins most paired runs and reaches more
exact matches. The next ILS experiment should keep greedy initialization but
change the post-perturbation intensification, for example by enabling
fixed-route reoptimization after perturbations or by using larger
destroy/repair perturbations.

## Limits

- This is a smoke experiment on three non-Euclidean instances, not a full
  equal-budget protocol.
- Only `rcl_size=2`, `perturbation_strength=2`, and one local-search pass were
  tested.
- The work budget counts complete `solution_cost` calls only.
- The Euclidean benchmark rows remain excluded.

## Validation

Commands run before report finalization:

```bash
python -m unittest tests.test_ils tests.test_hard_budget_sweep
python scripts/run_hard_budget_sweep.py --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/Angola12n.car --runs 5 --budget 300 --budget 600 --protocol-label ils_greedy_start_smoke --evidence-label diagnostic_evidence --analysis-scope ils_greedy_start_smoke --budget-note hard_solution_cost_call_ils_greedy_start_smoke --grasp-config grasp_rcl2_lsp1:100:2:1 --ils-config ils_random_i100_p2_lp1:100:2:1 --ils-config ils_greedy_i100_p2_lp1:100:2:1:greedy:2 --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/ils_greedy_start_smoke_runs.csv --instance-output experiments/runs/ils_greedy_start_smoke_by_instance.csv --summary-output experiments/runs/ils_greedy_start_smoke_summary.csv
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- focused Python tests: 15 passed;
- smoke rows: 120 raw, 24 by-instance, 8 summary;
- over-budget runs: 0;
- full Python tests: 80 passed;
- Rust tests: 6 passed.
