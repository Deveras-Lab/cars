# GRASP+VND Candidate i40 Report

Date: 2026-06-12

## Scope

This report documents the follow-up GRASP+VND candidate protocol suggested by
the `Arabia14n` sensitivity check. It tests whether increasing the number of
GRASP constructions from 20 to 40 preserves the earlier exact matches and
closes the only residual gap from the first candidate run.

Evidence label: `new_heuristic_result`.

Analysis scope: `candidate_experiment`. This is a reproducible candidate
protocol on the validated non-Euclidean track, not a final tuned benchmark or a
claim about the unresolved Euclidean track.

## Command

```bash
python scripts/run_grasp_vnd_candidate.py \
  --iterations 40 \
  --rcl-size 3 \
  --local-search-passes 1 \
  --runs 10 \
  --protocol-label grasp_vnd_candidate_i40_noneuclidean_upto14 \
  --output experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_runs.csv \
  --summary-output experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_summary.csv
```

Outputs:

```text
experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_runs.csv
experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_summary.csv
```

Settings:

- class: non-Euclidean only;
- instance source: `experiments/runs/rust_exact_noneuclidean_upto14.csv`;
- instances: 17 exact-known instances up to 14 cities;
- runs per instance: 10;
- GRASP constructions per run: 40;
- restricted candidate list size: 3;
- VND local-search passes: 1;
- seed base: 20260612.

## Summary

| Metric | Value |
| --- | ---: |
| Instances | 17 |
| Runs | 170 |
| Instances with exact best found | 17 |
| Run-level exact matches | 133 / 170 |
| Mean best gap to exact | 0.000000% |
| Worst best gap to exact | 0.000000% |
| Mean `solution_cost` calls per run | 42772.8 |

Compared with the first candidate protocol (`iterations=20`), the only changed
best result is `Arabia14n`: `1155` improved to the exact value `1129`.

## Instance Summary

| Instance | Cities | Cars | Best | Exact | Exact-match runs | Mean | Mean time | Mean evaluations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mauritania10n | 10 | 2 | 612 | 612 | 10/10 | 612.0 | 0.440481s | 23358.4 |
| Colombia11n | 11 | 2 | 639 | 639 | 10/10 | 639.0 | 0.451383s | 26311.2 |
| Angola12n | 12 | 2 | 671 | 671 | 10/10 | 671.0 | 0.649433s | 34047.4 |
| Peru13n | 13 | 2 | 707 | 707 | 10/10 | 707.0 | 0.896342s | 45604.6 |
| Libia14n | 14 | 2 | 744 | 744 | 10/10 | 744.0 | 1.231468s | 60561.6 |
| BrasilRJ14n | 14 | 2 | 167 | 167 | 10/10 | 167.0 | 0.988444s | 52410.4 |
| Bolivia10n | 10 | 3 | 825 | 825 | 10/10 | 825.0 | 0.432023s | 23235.4 |
| AfricaSul11n | 11 | 3 | 781 | 781 | 10/10 | 781.0 | 0.553008s | 28159.3 |
| Niger12n | 12 | 3 | 826 | 826 | 9/10 | 826.2 | 0.836181s | 39961.1 |
| Mongolia13n | 13 | 3 | 799 | 799 | 9/10 | 799.8 | 1.203985s | 56032.8 |
| Indonesia14n | 14 | 3 | 843 | 843 | 8/10 | 843.2 | 1.376294s | 63528.3 |
| Etiopia10n | 10 | 4 | 719 | 719 | 6/10 | 719.8 | 0.496907s | 26132.7 |
| Mali11n | 11 | 4 | 841 | 841 | 10/10 | 841.0 | 0.561364s | 27491.1 |
| Chade12n | 12 | 4 | 891 | 891 | 3/10 | 895.7 | 0.992993s | 44223.6 |
| Ira13n | 13 | 4 | 989 | 989 | 5/10 | 1015.6 | 1.317138s | 50662.3 |
| Mexico14n | 14 | 4 | 950 | 950 | 2/10 | 959.2 | 1.554030s | 64941.2 |
| Arabia14n | 14 | 5 | 1129 | 1129 | 1/10 | 1166.6 | 1.775262s | 60475.5 |

## Interpretation

The i40 protocol is the strongest GRASP+VND candidate currently documented in
the workspace. It reaches the exact reference value at least once for all 17
exact-known non-Euclidean instances up to 14 cities, including `Arabia14n`.

The result supports using more GRASP constructions rather than wider RCL or
additional VND passes as the first scaling direction. However, exact-match
frequency drops on harder four- and five-car cases, especially `Mexico14n` and
`Arabia14n`. Future work should improve robustness, not only best-run quality.

Recommended next steps:

- run a paired comparison against the reduced memetic baseline under an equal
  or explicitly documented computational budget;
- test whether 20 or 30 runs improve exact-match frequency for the harder
  cases;
- add an independent holdout set beyond the 17 exact-known small instances;
- keep Euclidean rows excluded or labeled diagnostic until `EUC_2D`/`VECTOR`
  semantics are resolved.

## Scientific Status

This is a new heuristic contribution candidate on the validated non-Euclidean
track. It is not reproduction evidence for the paper's memetic algorithm and it
does not change the unresolved status of the Euclidean track.

## Validation

Commands run in this cycle before report finalization:

```bash
python scripts/run_grasp_vnd_candidate.py --help
python -m unittest tests.test_grasp_vnd_experiment
python scripts/run_grasp_vnd_candidate.py \
  --iterations 40 \
  --rcl-size 3 \
  --local-search-passes 1 \
  --runs 10 \
  --protocol-label grasp_vnd_candidate_i40_noneuclidean_upto14 \
  --output experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_runs.csv \
  --summary-output experiments/runs/grasp_vnd_candidate_i40_noneuclidean_upto14_summary.csv
python -m unittest discover -s tests
cargo test --release
```

Observed outputs:

- GRASP+VND experiment/sensitivity tests: 6 passed;
- raw run rows: 170;
- summary rows: 17;
- best exact matches: 17/17;
- run-level exact matches: 133/170;
- mean evaluations recorded with `work_units_kind=solution_cost_calls`;
- full Python unit suite: 53 passed;
- Rust unit suite: 6 passed.
