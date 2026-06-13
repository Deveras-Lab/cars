# Local-Search 2-Opt Segment-Reoptimization Confirmation Report

Date: 2026-06-12

## Scope

This report confirms the isolated `two_opt_segment_reopt` local-search move on
the current exact-known non-Euclidean benchmark track.

Evidence class: `diagnostic_evidence`.

Validation track: 17 exact-known non-Euclidean explicit-matrix instances up to
14 cities. Euclidean `EUC_2D`/`VECTOR` rows are excluded because
paper-equivalent conversion semantics remain unresolved.

Benchmark framing: original CaRS benchmark inspired by SBPO 2025. This is not
an original GLPK-environment reproduction, not a Euclidean result, and not a
promoted local-search default.

Protocol:

```text
experiments/protocols/local_search_two_opt_segment_reopt_confirm_v1.json
```

## Move

Candidate id: `ls_two_opt_segment_reopt`.

Move label: `two_opt_segment_reopt`.

Family: composite route-car/segment move.

For each public 2-opt route reversal candidate, the move calls the existing
fixed-route DP to reoptimize car and rental-segment assignments for the changed
route before candidate comparison.

Control: `local_search_no_new_move_control`, implemented as route-only
`two_opt`.

No parser, evaluator, Rust, exact-solver, instance-format, or Euclidean
conversion semantics changed.

## Commands

Confirmation:

```bash
PYTHONPATH=src python scripts/run_local_search_ablation.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car data/instances/noneuclidean/Peru13n.car data/instances/noneuclidean/Libia14n.car data/instances/noneuclidean/BrasilRJ14n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/AfricaSul11n.car data/instances/noneuclidean/Niger12n.car data/instances/noneuclidean/Mongolia13n.car data/instances/noneuclidean/Indonesia14n.car data/instances/noneuclidean/Etiopia10n.car data/instances/noneuclidean/Mali11n.car data/instances/noneuclidean/Chade12n.car data/instances/noneuclidean/Ira13n.car data/instances/noneuclidean/Mexico14n.car data/instances/noneuclidean/Arabia14n.car \
  --passes 2 \
  --max-evaluations 600 \
  --protocol-label local_search_two_opt_segment_reopt_confirm_v1 \
  --evidence-label diagnostic_evidence \
  --analysis-scope local_search_two_opt_segment_reopt_confirm_v1 \
  --budget-note hard_solution_cost_call_local_search_two_opt_segment_reopt_confirm_v1 \
  --run 0 \
  --seed 20260612 \
  --config local_search_no_new_move_control \
  --config two_opt_segment_reopt \
  --output experiments/runs/local_search_two_opt_segment_reopt_confirm_v1_runs.csv \
  --instance-output experiments/runs/local_search_two_opt_segment_reopt_confirm_v1_by_instance.csv \
  --summary-output experiments/runs/local_search_two_opt_segment_reopt_confirm_v1_summary.csv
```

Pairwise:

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py \
  --input experiments/runs/local_search_two_opt_segment_reopt_confirm_v1_runs.csv \
  --pair two_opt_segment_reopt_vs_local_search_no_new_move_control:local_search:two_opt_segment_reopt:local_search:local_search_no_new_move_control \
  --protocol-label local_search_two_opt_segment_reopt_confirm_v1_pairwise \
  --evidence-label diagnostic_evidence \
  --analysis-scope local_search_two_opt_segment_reopt_confirm_v1_pairwise \
  --output experiments/runs/local_search_two_opt_segment_reopt_confirm_v1_pairwise_runs.csv \
  --instance-output experiments/runs/local_search_two_opt_segment_reopt_confirm_v1_pairwise_by_instance.csv \
  --summary-output experiments/runs/local_search_two_opt_segment_reopt_confirm_v1_pairwise_summary.csv
```

Instance-class behavior:

```bash
PYTHONPATH=src python scripts/analyze_instance_class_behavior.py \
  --input experiments/runs/local_search_two_opt_segment_reopt_confirm_v1_runs.csv \
  --output experiments/runs/local_search_two_opt_segment_reopt_confirm_v1_instance_class_behavior.csv \
  --protocol-label local_search_two_opt_segment_reopt_confirm_v1_class_behavior
```

## Outputs

- `experiments/runs/local_search_two_opt_segment_reopt_confirm_v1_runs.csv`
- `experiments/runs/local_search_two_opt_segment_reopt_confirm_v1_by_instance.csv`
- `experiments/runs/local_search_two_opt_segment_reopt_confirm_v1_summary.csv`
- `experiments/runs/local_search_two_opt_segment_reopt_confirm_v1_pairwise_runs.csv`
- `experiments/runs/local_search_two_opt_segment_reopt_confirm_v1_pairwise_by_instance.csv`
- `experiments/runs/local_search_two_opt_segment_reopt_confirm_v1_pairwise_summary.csv`
- `experiments/runs/local_search_two_opt_segment_reopt_confirm_v1_instance_class_behavior.csv`

Observed rows:

- raw runs: 34;
- by-instance rows: 34;
- summary rows: 2;
- pairwise run rows: 17;
- pairwise by-instance rows: 17;
- pairwise summary rows: 1;
- instance-class behavior rows: 32.

All raw rows have status `ok`. No `over_budget` or `budget_exhausted` row was
reported. The largest observed evaluation count was 457 under the hard cap of
600 `solution_cost_calls`.

Metric-family coverage:

- raw runs: `local_search_two_opt_segment_reopt_confirm_v1_runs.csv`;
- by-instance aggregation:
  `local_search_two_opt_segment_reopt_confirm_v1_by_instance.csv`;
- summary aggregation:
  `local_search_two_opt_segment_reopt_confirm_v1_summary.csv`;
- controlled pairwise rows:
  `local_search_two_opt_segment_reopt_confirm_v1_pairwise_*.csv`;
- instance-class behavior:
  `local_search_two_opt_segment_reopt_confirm_v1_instance_class_behavior.csv`;
  all rows are `noneuclidean`, with exact city-count and car-count bands;
- exact gaps: computed only from
  `experiments/runs/rust_exact_noneuclidean_upto14.csv`;
- time-to-best: not exposed by this deterministic runner, so no time-to-best or
  evaluation-to-best claim is made.

## Summary

| Config | Improved instances | Mean cost | Mean exact gap | Mean evaluations | Mean time | Over-budget runs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `local_search_no_new_move_control` | 17/17 | 2366.117647 | 199.108249% | 9.882353 | 0.002134 s | 0 |
| `two_opt_segment_reopt` | 17/17 | 1202.470588 | 53.265318% | 133.294118 | 0.052911 s | 0 |

## Pairwise Results

Rows compare `two_opt_segment_reopt` as the first configuration. Negative
deltas favor the candidate.

| Pair | Candidate better | Control better | Ties | Mean cost delta | Median cost delta | Mean gap delta | Median gap delta | Sign-test p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| vs `local_search_no_new_move_control` | 17/17 | 0/17 | 0/17 | -1163.647059 | -1171.000000 | -145.842932 pp | -126.217892 pp | 1.525879e-05 |

Neither configuration reached an exact match on this deterministic one-run
confirmation.

## Interpretation

The broader confirmation supports the isolated value of the composite move
against route-only 2-opt. On all 17 exact-known non-Euclidean instances, the
candidate found a lower cost than the control under the same hard evaluation
cap, and the aggregate exact-gap reduction is large.

This is still not evidence for default integration. The candidate uses about
13.5 times more objective evaluations on average than route-only 2-opt, remains
far from exact on several instances, and was tested as a deterministic isolated
move rather than inside ILS, GRASP+VND, memetic search, or a variant-specific
heuristic.

Decision: keep `two_opt_segment_reopt` as a positive isolated local-search
candidate. It may be used in a future gated integration experiment, but it is
not promoted into any default local-search bundle or metaheuristic component by
this confirmation.

## Validation

Execution validation:

```text
raw rows: 34
by-instance rows: 34
summary rows: 2
pairwise run rows: 17
pairwise by-instance rows: 17
pairwise summary rows: 1
raw statuses: ok
raw over-budget rows: 0
raw budget-exhausted rows: 0
max observed evaluations: 457
configured max evaluations: 600
```

Closeout validation is recorded in the commit that adds this report, the
protocol, and the CSV outputs.

Rust tests were not required because no Rust code, parser semantics, evaluator
semantics, or exact-solver semantics changed.

## Limits

- Only exact-known non-Euclidean instances up to 14 cities are included.
- Euclidean rows remain diagnostic and excluded.
- The comparison is deterministic and uses one run per instance/configuration.
- The control is route-only 2-opt, not the current ILS, GRASP+VND, or memetic
  heuristic control.
- Equal hard caps do not imply equal consumed evaluations.
- This confirmation does not prove that the move improves integrated
  metaheuristics.
