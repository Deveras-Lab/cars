# Local Search Ablation Report

Date: 2026-06-12

## Scope

This report documents a deterministic smoke-scale ablation of the public
local-search neighborhoods. It uses the primary non-Euclidean validation track
and a fixed deterministic initial solution. The goal is to identify which move
families are worth prioritizing in the next ILS or GRASP+VND cycle.

Evidence label: `new_heuristic_result`. This is not a statistical comparison
and not a final local-search contribution.

## Command

```bash
python scripts/run_local_search_ablation.py
```

Outputs:

```text
experiments/runs/local_search_ablation.csv
experiments/runs/local_search_ablation_summary.csv
```

Settings:

- instances: six non-Euclidean validation instances from the baseline manifest;
- passes: 2;
- initial solution: deterministic sequential tour with one car, then repair;
- exact reference: `experiments/runs/rust_exact_noneuclidean_upto14.csv`.

## Configurations

The ablation tested:

- `segment_reassign`;
- `swap`;
- `two_opt`;
- `relocate`;
- `edge_reassign`;
- `fixed_route_reopt`;
- `route_moves`: `swap`, `two_opt`, `relocate`;
- `car_moves`: `segment_reassign`, `edge_reassign`;
- `car_moves_with_reopt`: `segment_reassign`, `edge_reassign`,
  `fixed_route_reopt`;
- `default_combo`: `segment_reassign`, `swap`, `two_opt`, `relocate`.

## Summary Results

| Config | Improved instances | Mean improvement | Mean gap to exact | Best gap to exact |
| --- | ---: | ---: | ---: | ---: |
| segment_reassign | 3/6 | 463.50 | 110.281894% | 58.420268% |
| swap | 6/6 | 38.67 | 173.260231% | 59.281437% |
| two_opt | 6/6 | 32.67 | 175.117924% | 67.065868% |
| relocate | 6/6 | 54.67 | 172.233405% | 68.862275% |
| edge_reassign | 6/6 | 487.33 | 107.767878% | 4.901961% |
| fixed_route_reopt | 6/6 | 845.50 | 51.024882% | 4.901961% |
| route_moves | 6/6 | 38.67 | 173.260231% | 59.281437% |
| car_moves | 6/6 | 673.00 | 78.091682% | 4.901961% |
| car_moves_with_reopt | 6/6 | 673.00 | 78.091682% | 4.901961% |
| default_combo | 6/6 | 471.50 | 107.447168% | 58.271237% |

## Interpretation

On this deterministic smoke setup, car-oriented neighborhoods produce the
largest average improvement from the naive initial solution. The new
`fixed_route_reopt` operator achieves the best mean gap among tested
configurations, while route-only moves produce smaller improvements and remain
far from exact costs.

This should be treated as an operational hypothesis for the next cycle:
prioritize fixed-route car/segment intensification after route-changing moves,
then combine it with stronger route construction or route perturbation. It does
not prove that car moves dominate in general, because the initial solution, move
order, and small instance set bias the outcome.

## Validation

Commands run:

```bash
python -m unittest discover -s tests
python scripts/run_local_search_ablation.py
```

Observed status during this ablation cycle:

- Python unit tests: 24 passed after adding fixed-route DP tests.
- Detailed ablation table: 60 rows.
- Summary table: 10 rows.

## Limitations

- Only one deterministic initial solution was used.
- Only two first-improvement passes were used.
- The move order affects combined configurations.
- No paired statistical test is appropriate at this scale.
- The Euclidean track is deliberately excluded because `EUC_2D`/`VECTOR`
  semantics remain unresolved.
- Route neighborhoods are not tuned and use full objective recomputation.
