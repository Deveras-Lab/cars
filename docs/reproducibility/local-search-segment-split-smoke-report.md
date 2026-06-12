# Local-Search Segment-Split Smoke Report

Date: 2026-06-12

## Scope

This report documents one isolated local-search move for the CaRS research
platform. It follows the local-search move ablation gate and uses only the
primary exact-known non-Euclidean smoke track.

Evidence class: `diagnostic_evidence`.

This is not an SBPO 2025 reproduction result, not a Euclidean result, and not a
promoted local-search default.

## Move

Move name: `segment_split_reassign`.

Family: segment/car move.

For each rental segment, the move considers an internal split city. If the split
city is returnable, the suffix of that segment can be reassigned to a different
car that is available for pickup at the split city.

Preconditions:

- the segment has at least two edges;
- the split city is returnable;
- the replacement car differs from the current segment car;
- the replacement car is available at the split city.

The existing `repair_solution` and `validate_solution` checks remain in the
local-search pipeline. No parser, evaluator, exact solver, Rust code, instance
semantics, or Euclidean conversion logic changed.

## Commands

Smoke command:

```bash
PYTHONPATH=src python scripts/run_local_search_ablation.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car \
  --passes 2 \
  --max-evaluations 600 \
  --protocol-label local_search_segment_split_smoke \
  --evidence-label diagnostic_evidence \
  --analysis-scope local_search_segment_split_smoke \
  --budget-note hard_solution_cost_call_segment_split_smoke \
  --output experiments/runs/local_search_segment_split_smoke_runs.csv \
  --summary-output experiments/runs/local_search_segment_split_smoke_summary.csv
```

Pairwise command:

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py \
  --input experiments/runs/local_search_segment_split_smoke_runs.csv \
  --pair split_vs_segment:local_search:segment_split_reassign:local_search:segment_reassign \
  --pair split_vs_default:local_search:segment_split_reassign:local_search:default_combo \
  --protocol-label local_search_segment_split_smoke_pairwise \
  --evidence-label diagnostic_evidence \
  --analysis-scope local_search_segment_split_smoke_pairwise \
  --output experiments/runs/local_search_segment_split_smoke_pairwise_runs.csv \
  --instance-output experiments/runs/local_search_segment_split_smoke_pairwise_by_instance.csv \
  --summary-output experiments/runs/local_search_segment_split_smoke_pairwise_summary.csv
```

## Outputs

- `experiments/protocols/local_search_segment_split_smoke_v1.json`
- `experiments/runs/local_search_segment_split_smoke_runs.csv`
- `experiments/runs/local_search_segment_split_smoke_summary.csv`
- `experiments/runs/local_search_segment_split_smoke_pairwise_runs.csv`
- `experiments/runs/local_search_segment_split_smoke_pairwise_by_instance.csv`
- `experiments/runs/local_search_segment_split_smoke_pairwise_summary.csv`

The smoke produced 33 local-search rows and 11 summary rows. The pairwise step
produced 6 paired run rows, 6 paired instance rows, and 2 pairwise summary rows.

## Smoke Summary

| Config | Improved instances | Mean improvement | Mean gap to exact | Mean evaluations | Over-budget runs |
| --- | ---: | ---: | ---: | ---: | ---: |
| `segment_reassign` | 2/3 | 924.666667 | 86.428530% | 2.666667 | 0 |
| `segment_split_reassign` | 3/3 | 782.000000 | 107.359422% | 6.000000 | 0 |
| `default_combo` | 3/3 | 928.333333 | 85.841095% | 4.666667 | 0 |
| `fixed_route_reopt` | 3/3 | 1177.333333 | 45.898692% | 48.333333 | 0 |
| `car_moves` | 3/3 | 1177.333333 | 45.898692% | 14.000000 | 0 |

All rows respected the hard `solution_cost_calls` budget of 600.

## Pairwise Summary

Rows compare `segment_split_reassign` as the first configuration. Negative
deltas would favor the new move.

| Pair | First better | Second better | Ties | Mean gap delta |
| --- | ---: | ---: | ---: | ---: |
| `split_vs_segment` | 1/3 | 2/3 | 0/3 | +20.930892 pp |
| `split_vs_default` | 1/3 | 2/3 | 0/3 | +21.518327 pp |

The new move helps `Mauritania10n`, where it reduces cost from 1236 to 1076,
but it is worse than both controls on `Colombia11n` and `Angola12n`.

## Interpretation

`segment_split_reassign` is a valid local-search component: it has focused unit
coverage, preserves return-city feasibility, respects pickup availability, and
is observable in the isolated smoke. It does not pass the isolated decision
threshold for integration or promotion, because both mean and paired evidence
are worse than the no-new-move controls.

Decision: keep `segment_split_reassign` as diagnostic-only. If reused, it should
be tested as part of an explicit move-ordering or combined car-move ablation
where its contribution is isolated from `edge_reassign` and fixed-route
reoptimization.

## Validation

Focused validation:

```bash
PYTHONPATH=src python -m unittest tests.test_local_search
python -m py_compile src/graph_optimization/local_search.py scripts/run_local_search_ablation.py tests/test_local_search.py
```

Observed result: 13 local-search tests passed.

Rust tests were not required because no Rust, parser, evaluator, or exact-solver
semantics were changed.
