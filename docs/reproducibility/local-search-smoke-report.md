# Local Search Smoke Report

Date: 2026-06-12

## Scope

This is the first smoke pass for the public Python local-search scaffold. It is
not a competitive algorithmic experiment and should not be compared as a final
metaheuristic contribution. The goal is to verify that named local-search moves
can be run reproducibly on the primary non-Euclidean validation track and emit a
structured result table.

Evidence label: `new_heuristic_result` for the local-search output, with
`validated_compatibility` baselines supplied by the Rust exact DP artifact on
small non-Euclidean instances.

## Implementation

Added local-search support in `src/graph_optimization/local_search.py`:

- deterministic sequential initial solution;
- representation repair using the existing CaRS feasibility semantics;
- segment car reassignment;
- city swap;
- 2-opt-style subroute reversal;
- single-city relocate;
- optional single-edge car reassignment;
- deterministic first-improvement local search with evaluation counts.

The existing parser, evaluator, exact DP, and memetic implementation were not
changed.

## Command

```bash
python scripts/run_local_search_smoke.py
```

Output:

```text
experiments/runs/local_search_smoke.csv
```

Settings:

- passes: 2
- neighborhoods: `segment_reassign`, `swap`, `two_opt`, `relocate`
- instances: six non-Euclidean validation instances listed in the baseline
  manifest
- initialization: deterministic sequential tour with one car, then repair

## Results

| Instance | Initial | Best | Improvement | Exact | Gap to exact |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mauritania10n | 1236 | 1229 | 7 | 612 | 100.816993% |
| Colombia11n | 2471 | 1268 | 1203 | 639 | 98.435055% |
| Angola12n | 2637 | 1062 | 1575 | 671 | 58.271237% |
| Peru13n | 2335 | 2320 | 15 | 707 | 228.147100% |
| Libia14n | 1493 | 1486 | 7 | 744 | 99.731183% |
| BrasilRJ14n | 288 | 266 | 22 | 167 | 59.281437% |

## Interpretation

The scaffold is operational: every row remained feasible, improved or preserved
the deterministic initial solution, and wrote reproducible CSV output. The
quality is intentionally weak because this is a first-improvement smoke run from
a naive initial solution with only two passes.

These results should be used to validate plumbing and move semantics only. The
next research step is to add ablation by neighborhood and then wrap the moves in
ILS or GRASP+VND with a formal experiment configuration.

## Validation

Commands run:

```bash
python -m unittest discover -s tests
cargo test --release
python scripts/build_baseline_manifest.py
python scripts/run_local_search_smoke.py
```

Observed validation status:

- Python unit tests: 15 passed.
- Rust unit tests: 6 passed.
- Baseline manifest regenerated with 58 paper rows and 4 indexed baseline
  artifacts.
- Local-search smoke CSV generated with 6 non-Euclidean rows.

## Limitations

- No stochastic repeated-run protocol is used in this smoke pass.
- No statistical comparison is appropriate yet.
- The Euclidean track is deliberately excluded because `EUC_2D`/`VECTOR`
  semantics remain unresolved.
- The local-search moves use full objective recomputation, not incremental delta
  evaluation.
- The current move order can bias first-improvement behavior; ablation is needed
  before algorithmic conclusions.
