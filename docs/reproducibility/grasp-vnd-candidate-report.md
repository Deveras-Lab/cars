# GRASP+VND Candidate Experiment Report

Date: 2026-06-12

## Scope

This report documents the first GRASP+VND candidate experiment beyond the
six-instance smoke set. It uses the non-Euclidean validation track and all
instances with available Rust exact-DP references up to 14 cities.

Evidence label: `new_heuristic_result`.

Analysis scope: `candidate_experiment`. This is stronger than the smoke check,
but it is still not a tuned competitive study or a state-of-the-art claim.

## Algorithm

The experiment uses `src/graph_optimization/grasp_vnd.py` through the reusable
runner in `src/graph_optimization/grasp_vnd_experiment.py`.

The algorithm components are unchanged from the smoke report:

- greedy-randomized route construction;
- exact fixed-route car/segment reoptimization after construction;
- VND over route moves plus fixed-route reoptimization;
- existing CaRS evaluator for objective and feasibility semantics.

## Command

```bash
python scripts/run_grasp_vnd_candidate.py
```

Default outputs:

```text
experiments/runs/grasp_vnd_candidate_noneuclidean_upto14_runs.csv
experiments/runs/grasp_vnd_candidate_noneuclidean_upto14_summary.csv
```

Default settings:

- class: non-Euclidean only;
- instance source: `experiments/runs/rust_exact_noneuclidean_upto14.csv`;
- instances: 17 exact-known instances up to 14 cities;
- runs per instance: 10;
- GRASP constructions per run: 20;
- restricted candidate list size: 3;
- VND local-search passes: 1;
- seed base: 20260612.

## Summary

| Metric | Value |
| --- | ---: |
| Instances | 17 |
| Runs | 170 |
| Instances with exact best found | 16 |
| Run-level exact matches | 112 / 170 |
| Mean best gap to exact | 0.135466% |
| Worst best gap to exact | 2.302923% |

Only `Arabia14n` did not reach the exact reference in this protocol.
The follow-up sensitivity is documented in
`docs/reproducibility/grasp-vnd-arabia-sensitivity-report.md`.
The full `iterations=40` follow-up protocol is documented in
`docs/reproducibility/grasp-vnd-candidate-i40-report.md` and reaches the exact
reference on all 17 instances by best run.

| Instance | Cities | Cars | Best | Exact | Gap | Exact-match runs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mauritania10n | 10 | 2 | 612 | 612 | 0.000000% | 10/10 |
| Colombia11n | 11 | 2 | 639 | 639 | 0.000000% | 9/10 |
| Angola12n | 12 | 2 | 671 | 671 | 0.000000% | 10/10 |
| Peru13n | 13 | 2 | 707 | 707 | 0.000000% | 10/10 |
| Libia14n | 14 | 2 | 744 | 744 | 0.000000% | 10/10 |
| BrasilRJ14n | 14 | 2 | 167 | 167 | 0.000000% | 9/10 |
| Bolivia10n | 10 | 3 | 825 | 825 | 0.000000% | 9/10 |
| AfricaSul11n | 11 | 3 | 781 | 781 | 0.000000% | 8/10 |
| Niger12n | 12 | 3 | 826 | 826 | 0.000000% | 8/10 |
| Mongolia13n | 13 | 3 | 799 | 799 | 0.000000% | 6/10 |
| Indonesia14n | 14 | 3 | 843 | 843 | 0.000000% | 6/10 |
| Etiopia10n | 10 | 4 | 719 | 719 | 0.000000% | 3/10 |
| Mali11n | 11 | 4 | 841 | 841 | 0.000000% | 8/10 |
| Chade12n | 12 | 4 | 891 | 891 | 0.000000% | 2/10 |
| Ira13n | 13 | 4 | 989 | 989 | 0.000000% | 2/10 |
| Mexico14n | 14 | 4 | 950 | 950 | 0.000000% | 2/10 |
| Arabia14n | 14 | 5 | 1155 | 1129 | 2.302923% | 0/10 |

## Interpretation

GRASP+VND is now the leading candidate metaheuristic in this workspace for the
validated non-Euclidean track. The result suggests that the combination of
route construction and fixed-route car/segment reoptimization is substantially
more effective than the earlier local-search and ILS smoke configurations.

The failure on `Arabia14n` is informative. It is the largest exact-known case
in this protocol by car count and one of the harder small instances. The next
cycle should focus on this case before scaling claims:

- test larger `iterations` and `runs`;
- test `rcl_size` sensitivity;
- increase VND/local-search passes;
- add route perturbation or path-relinking after construction;
- compare against the reduced memetic baseline under equal run budgets.

## Scientific Status

This is a new heuristic result, not reproduction evidence. It depends on the
local parser/evaluator semantics already validated on non-Euclidean explicit
matrices. It does not address the unresolved Euclidean `EUC_2D`/`VECTOR`
semantics.

## Validation

Commands run in this cycle:

```bash
python -m unittest tests.test_grasp_vnd_experiment
python scripts/run_grasp_vnd_candidate.py --help
python scripts/run_grasp_vnd_candidate.py
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- GRASP+VND experiment tests: 3 passed;
- selected instances: 17;
- raw run rows: 170;
- summary rows: 17.
- full Python unit suite: 40 passed;
- Rust unit suite: 6 passed.
