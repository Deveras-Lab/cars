# Local-Search 2-Opt Segment-Reoptimization Smoke Report

Date: 2026-06-12

## Scope

This report documents the executed local-search move ablation cycle
`local-search-move-ablation-next`.

Evidence class: `diagnostic_evidence`.

Validation track: non-Euclidean explicit-matrix instances only. Euclidean
`EUC_2D`/`VECTOR` rows are excluded because the original conversion or
generation semantics remain unresolved.

Benchmark framing: original CaRS benchmark inspired by SBPO 2025. This is not
an SBPO 2025 reproduction result, not a Euclidean result, and not a promoted
local-search default.

## Move

Candidate id: `ls_two_opt_segment_reopt`.

Move label: `two_opt_segment_reopt`.

Family: composite route-car/segment move.

For each 2-opt route reversal candidate, the move calls the existing fixed-route
DP to reoptimize car and rental-segment assignments for the changed route before
the candidate is compared. The move reuses the existing evaluator,
`validate_solution`, and authorized-return-city semantics.

Control: `local_search_no_new_move_control`, implemented as route-only
`two_opt`.

No parser, evaluator, Rust, exact-solver, instance-format, or Euclidean
conversion semantics changed.

## Commands

Focused tests:

```bash
PYTHONPATH=src python -m unittest tests.test_local_search tests.test_local_search_ablation_runner
python -m py_compile src/graph_optimization/local_search.py src/graph_optimization/__init__.py scripts/run_local_search_ablation.py tests/test_local_search.py tests/test_local_search_ablation_runner.py
```

Smoke:

```bash
PYTHONPATH=src python scripts/run_local_search_ablation.py \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car \
  --passes 2 \
  --max-evaluations 600 \
  --protocol-label local_search_move_ablation_next \
  --evidence-label diagnostic_evidence \
  --analysis-scope local_search_move_ablation_next \
  --budget-note hard_solution_cost_call_local_search_move_ablation_next \
  --run 0 \
  --seed 20260612 \
  --config local_search_no_new_move_control \
  --config two_opt_segment_reopt \
  --output experiments/runs/local_search_move_ablation_next_runs.csv \
  --instance-output experiments/runs/local_search_move_ablation_next_by_instance.csv \
  --summary-output experiments/runs/local_search_move_ablation_next_summary.csv
```

Pairwise:

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py \
  --input experiments/runs/local_search_move_ablation_next_runs.csv \
  --pair two_opt_segment_reopt_vs_local_search_no_new_move_control:local_search:two_opt_segment_reopt:local_search:local_search_no_new_move_control \
  --protocol-label local_search_move_ablation_next_pairwise \
  --evidence-label diagnostic_evidence \
  --analysis-scope local_search_move_ablation_next_pairwise \
  --output experiments/runs/local_search_move_ablation_next_pairwise_runs.csv \
  --instance-output experiments/runs/local_search_move_ablation_next_pairwise_by_instance.csv \
  --summary-output experiments/runs/local_search_move_ablation_next_pairwise_summary.csv
```

## Outputs

- `experiments/runs/local_search_move_ablation_next_runs.csv`
- `experiments/runs/local_search_move_ablation_next_by_instance.csv`
- `experiments/runs/local_search_move_ablation_next_summary.csv`
- `experiments/runs/local_search_move_ablation_next_pairwise_runs.csv`
- `experiments/runs/local_search_move_ablation_next_pairwise_by_instance.csv`
- `experiments/runs/local_search_move_ablation_next_pairwise_summary.csv`

The smoke produced 6 raw rows, 6 by-instance rows, and 2 summary rows. The
pairwise analysis produced 3 paired raw rows, 3 paired instance rows, and 1
paired summary row. All rows are `ok`; no over-budget or budget-exhausted row
was reported.

Metric-family coverage:

- raw runs: `local_search_move_ablation_next_runs.csv`;
- by-instance aggregation: `local_search_move_ablation_next_by_instance.csv`;
- summary aggregation: `local_search_move_ablation_next_summary.csv`;
- controlled pairwise rows: `local_search_move_ablation_next_pairwise_*.csv`;
- instance-class behavior: all rows are `noneuclidean`;
- exact gaps: computed only from
  `experiments/runs/rust_exact_noneuclidean_upto14.csv`;
- time-to-best: not exposed by this deterministic runner, so no time-to-best or
  evaluation-to-best claim is made.

## Summary

| Config | Improved instances | Mean cost | Mean exact gap | Mean evaluations | Over-budget runs |
| --- | ---: | ---: | ---: | ---: | ---: |
| `local_search_no_new_move_control` | 3/3 | 2059.000000 | 218.493502% | 7.333333 | 0 |
| `two_opt_segment_reopt` | 3/3 | 825.000000 | 28.373247% | 154.000000 | 0 |

Candidate by instance:

| Instance | Exact | Candidate cost | Candidate gap | Control cost | Control gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| `Mauritania10n` | 612 | 632 | 3.267974% | 1226 | 100.326797% |
| `Colombia11n` | 639 | 963 | 50.704225% | 2318 | 262.754304% |
| `Angola12n` | 671 | 880 | 31.147541% | 2633 | 292.399404% |

## Pairwise Results

Rows compare `two_opt_segment_reopt` as the first configuration. Negative
deltas favor the candidate.

| Pair | Candidate better | Control better | Ties | Mean gap delta | Median gap delta | Sign-test p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| vs `local_search_no_new_move_control` | 3/3 | 0/3 | 0/3 | -190.120255 pp | -212.050079 pp | 0.25 |

## Interpretation

The move passes the isolated smoke threshold for a cautious confirmation: all
rows are `ok`, exact references are present, and both mean and median exact gap
improve over the no-new-move control on the three checked instances.

This is still smoke-scale evidence. The candidate remains far from exact on
`Colombia11n` and `Angola12n`, and it uses more evaluations than route-only
2-opt. The result supports confirming `two_opt_segment_reopt` on a broader
non-Euclidean exact-known set before any integration into ILS, GRASP+VND, or
memetic search.

Decision: keep `two_opt_segment_reopt` as a positive isolated local-search
candidate. Do not promote it to a default local-search bundle or metaheuristic
component from this three-instance deterministic smoke.

## Validation

Focused validation before the smoke:

```bash
PYTHONPATH=src python -m unittest tests.test_local_search tests.test_local_search_ablation_runner
python -m py_compile src/graph_optimization/local_search.py src/graph_optimization/__init__.py scripts/run_local_search_ablation.py tests/test_local_search.py tests/test_local_search_ablation_runner.py
```

Observed focused results:

- local-search and runner tests: 16 tests passed;
- py-compile: passed.

Closeout validation commands:

```bash
python scripts/check_research_cycle_readiness.py docs/reproducibility/research-cycle-local-search-move-ablation-next.md --json
python scripts/validate_reproducibility_hygiene.py --include-csv --json
PYTHONPATH=src python -m unittest discover -s tests
git diff --check
```

Observed closeout results:

- readiness: `status=ready`, `issue_count=0`;
- hygiene validator: `status=ok`, `error_count=0`;
- full Python suite: 388 tests passed;
- `git diff --check`: no issues.

Rust tests were not required for this cycle because no Rust code, parser
semantics, evaluator semantics, or exact-solver semantics were touched.
