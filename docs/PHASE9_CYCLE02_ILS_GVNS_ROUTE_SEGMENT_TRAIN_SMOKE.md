# Phase 9 Cycle 2 ILS GVNS Route-Segment Train Smoke

Generated: 2026-06-29

## Scope

This is a train-only diagnostic smoke for
`phase9_cycle02_ils_gvns_route_segment_confirmation`. It uses no validation rows
and does not execute or inspect `final_holdout_locked` rows. The final holdout
remains locked.

## Candidate

- Candidate config: `phase9_gvns_route_segment_order`
- Algorithm family: `ils`
- Neighborhood profile: `gvns_route_segment_order`
- Perturbation profile: `block_reinsert`
- Controls: `phase8_ils_regret_control`, `phase8_ils_block_control`,
  `phase8_gvns_rvnd_hybrid_control`
- Train instances: `Mauritania10n`, `AfricaSul11n`, `Angola12n`,
  `Mauritania10e_synth`, `AfricaSul11e_synth`, `Angola12e_synth`
- Budgets: `600`, `1200`, `2400`
- Runs per instance and budget: `3`
- Evidence label: `diagnostic_evidence`

The candidate isolates local-search neighborhood ordering relative to the
route/segment DP control: it keeps greedy initialization and block-reinsert
perturbation, but uses the `gvns_route_segment_order` local-search profile.

## Results

Lower cost is better. Positive mean delta means the candidate was worse than the
second config.

| Budget | Pair | Candidate Better | Control Better | Ties | Mean Delta Cost | Mean Delta Exact Gap % | Signal |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 600 | `gvns_order_vs_route_dp_control` | 5 | 0 | 13 | -3.556 | -1.124 | weak positive ablation |
| 1200 | `gvns_order_vs_route_dp_control` | 6 | 1 | 11 | -3.944 | -1.104 | weak positive ablation |
| 2400 | `gvns_order_vs_route_dp_control` | 3 | 2 | 13 | -0.556 | -0.577 | near tie |
| 600 | `gvns_order_vs_ils_block` | 5 | 4 | 9 | -7.222 | -2.551 | mixed positive |
| 1200 | `gvns_order_vs_ils_block` | 5 | 3 | 10 | -1.667 | -0.263 | mixed |
| 2400 | `gvns_order_vs_ils_block` | 6 | 4 | 8 | -11.778 | -4.118 | mixed positive |
| 600 | `gvns_order_vs_ils_regret` | 8 | 7 | 3 | 5.278 | 0.380 | mixed negative |
| 1200 | `gvns_order_vs_ils_regret` | 7 | 8 | 3 | 3.500 | 0.606 | mixed negative |
| 2400 | `gvns_order_vs_ils_regret` | 4 | 7 | 7 | 8.278 | 0.931 | negative |

The route/segment ordering change improves or matches the older route-DP control
on this train smoke, but it does not beat the Phase 8 train-leading
`phase8_ils_regret_control`. The larger budget remains negative against
ILS-regret.

## Decision

Do not promote `phase9_gvns_route_segment_order` to validation as a selection
candidate in its current form. Keep it as ablation evidence that neighborhood
ordering can improve the route/segment DP control, but the candidate does not
clear the required train-control comparison against ILS-regret. Next Phase 9 work
should either target the ILS-regret mechanism directly or define a frozen
parameter-racing search space around the current train-leading family before any
validation replay.

## Artifacts

- Raw runs: `experiments/runs/phase9_cycle02_ils_gvns_route_segment_train_smoke_runs.csv`
- By-instance summary: `experiments/runs/phase9_cycle02_ils_gvns_route_segment_train_smoke_by_instance.csv`
- Summary: `experiments/runs/phase9_cycle02_ils_gvns_route_segment_train_smoke_summary.csv`
- Pairwise runs: `experiments/runs/phase9_cycle02_ils_gvns_route_segment_train_smoke_pairwise_runs.csv`
- Pairwise by-instance summary: `experiments/runs/phase9_cycle02_ils_gvns_route_segment_train_smoke_pairwise_by_instance.csv`
- Pairwise summary: `experiments/runs/phase9_cycle02_ils_gvns_route_segment_train_smoke_pairwise_summary.csv`

## Validation

```text
python scripts/run_hard_budget_sweep.py ... --protocol-label phase9_cycle02_ils_gvns_route_segment_train_smoke_v1: wrote 378 train-only rows
python scripts/analyze_config_pairwise.py ... --protocol-label phase9_cycle02_ils_gvns_route_segment_train_smoke_pairwise_v1: wrote 162 paired run rows
```
