# Return-Set Variation Full17 Statistical Addendum

Date: 2026-06-12

## Scope

This addendum analyzes the paired GRASP+VND versus ILS rows from the full
17-instance arbitrary return-city-set protocol. It adds minimal statistical
evidence to the descriptive report:

- exact two-sided sign tests on same instance/scenario/seed pairs;
- Holm correction across all 10 budget-scenario tests;
- deterministic percentile bootstrap 95% confidence intervals for the mean
  paired gap delta.

The analysis is still limited to the local non-Euclidean exact-known protocol.
It is not a Euclidean reproduction claim and it is not evidence for every
possible CaRS return-set variant.

## Command

```bash
python scripts/analyze_return_set_statistics.py \
  --output experiments/runs/return_set_variation_full17_statistical_summary.csv \
  --analysis-scope return_set_variation_full17_statistics \
  --bootstrap-samples 2000 \
  --bootstrap-seed 20260612
```

Output:

- `experiments/runs/return_set_variation_full17_statistical_summary.csv`

The script reads:

- `experiments/runs/return_set_variation_grasp_ils_17inst_r10_b600_pairwise.csv`
- `experiments/runs/return_set_variation_grasp_ils_17inst_r10_b1200_pairwise.csv`

## Method

Rows are paired by instance, scenario, and seed. The reported delta is
GRASP+VND minus ILS:

- positive mean delta gap means ILS has lower mean gap;
- negative mean delta gap means GRASP+VND has lower mean gap.

The sign test excludes exact ties. Holm correction is applied across all
10 budget-scenario sign tests in this addendum. The bootstrap confidence
interval uses 2000 deterministic resamples per budget/scenario group.

## Statistical Summary

| Budget | Scenario | Directional support | Mean gap delta | Bootstrap 95% CI | Holm-adjusted p | Paired wins |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 600 | `all` | ILS lower gap | +7.832998 pp | [+6.136842, +9.633781] | 2.938730e-10 | 38 vs 120 |
| 600 | `odd_plus_city_2` | ILS lower gap | +7.584633 pp | [+5.756133, +9.695119] | 3.305374e-05 | 50 vs 105 |
| 600 | `odd_without_last` | ILS lower gap | +13.189624 pp | [+10.480910, +16.026058] | 2.494621e-12 | 34 vs 124 |
| 600 | `paper_odd` | ILS lower gap | +9.930753 pp | [+7.656745, +12.237734] | 7.394343e-10 | 38 vs 117 |
| 600 | `start_only` | GRASP+VND lower gap | -3.386347 pp | [-4.462445, -2.457687] | 1.378701e-17 | 131 vs 25 |
| 1200 | `all` | ILS lower gap | +5.743613 pp | [+4.463511, +7.100318] | 3.852791e-10 | 34 vs 112 |
| 1200 | `odd_plus_city_2` | ILS lower gap | +4.250596 pp | [+2.970041, +5.702588] | 5.851398e-04 | 51 vs 93 |
| 1200 | `odd_without_last` | ILS lower gap | +7.853581 pp | [+5.841671, +10.025964] | 5.637401e-08 | 40 vs 109 |
| 1200 | `paper_odd` | ILS lower gap | +5.908081 pp | [+4.211892, +7.642465] | 3.305374e-05 | 45 vs 98 |
| 1200 | `start_only` | GRASP+VND lower gap | -4.108397 pp | [-5.070403, -3.237441] | 2.332933e-30 | 140 vs 9 |

`Paired wins` is shown as GRASP+VND wins versus ILS wins; ties are omitted from
that column but retained in the CSV.

## Interpretation

- The statistical addendum supports the descriptive full17 result: ILS has
  stronger paired evidence on flexible and near-paper return sets.
- GRASP+VND has stronger paired evidence on the strongly restricted
  `start_only` scenario.
- The bootstrap intervals and Holm-adjusted sign tests agree in direction for
  every reported budget-scenario comparison.
- These results justify scenario-specific reporting in future return-set
  studies. They still do not justify a universal heuristic baseline.

## Validation

Commands run after adding the analyzer, this report, traceability updates, and
generated CSV:

```bash
python -m py_compile scripts/analyze_return_set_statistics.py tests/test_return_set_statistics.py tests/test_next_session_roadmap.py
python -m unittest tests.test_return_set_statistics tests.test_next_session_roadmap
python scripts/analyze_return_set_statistics.py --output /tmp/return_set_variation_full17_statistical_summary_check.csv --analysis-scope return_set_variation_full17_statistics_check --bootstrap-samples 200 --bootstrap-seed 20260612
python -m unittest discover -s tests
cargo test --release
```

Observed results:

- Syntax check: OK.
- Focused return-set statistics and roadmap tests: 3 tests OK.
- Analyzer smoke reproduction: 10 statistical summary rows written.
- Full Python suite: 132 tests OK.
- Rust release suite: 6 tests OK.
