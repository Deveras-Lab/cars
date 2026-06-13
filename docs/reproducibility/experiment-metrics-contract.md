# CaRS Experiment Metrics Contract

Date: 2026-06-12

This document defines the minimum metric surface for new CaRS algorithmic
experiments. It is not a new benchmark result and does not change any existing
algorithm, evaluator, or exact reference. Its machine-readable companion is
`experiments/protocols/experiment_metrics_contract_v1.json`.

## Scope

The contract applies to new metaheuristic experiments, local-search move
ablations, and problem-variation studies. It preserves the current scientific
boundary:

- exact-gap claims use exact-known non-Euclidean explicit-matrix instances when
  available;
- Euclidean `EUC_2D`/`VECTOR` results remain diagnostic while the original
  conversion semantics are unresolved;
- heuristic-only or `--skip-exact` outputs must leave exact-gap fields blank;
- hard-budget heuristic comparisons use `solution_cost_calls`.
- hard-budget heuristic rows must record both the configured
  `max_evaluations` and an explicit boolean-like `over_budget` field; summary
  tables should aggregate this as `over_budget_runs`.

Legacy CSVs may keep historical names such as `best`, `mean`, `stdev`,
`median`, `frequency`, `mean_time_s`, and `mean_evaluations`. New reports must
map those names to the contract when using older tables.

## Required Output Families

New experiments should produce these families when applicable:

| Family | Minimum content |
| --- | --- |
| Raw runs | `protocol_label`, algorithm/config label, instance identity, run, seed, `best_cost`, status, `elapsed_s`, `evaluations`, `max_evaluations`, `over_budget`, `work_units_kind`, evidence label, analysis scope |
| By instance | best, mean, standard deviation, median, best-solution frequency, average time, average evaluations, exact-match count, budget/status counts, exact gap when enabled |
| Summary | aggregate best, mean, standard deviation, median, mean/median/best/worst gap when enabled, average time, average evaluations, exact-match frequency, budget-exhausted and over-budget counts, work-unit kind |
| Pairwise | paired-run count, first/second/tie counts, mean and median cost deltas, mean and median exact-gap deltas when enabled, time/evaluation deltas, relation by best cost |
| Class behavior | instance class, size band, car-count band, scenario split for variations, and the same core cost/gap/time/evaluation metrics |
| Report | hypothesis, representation or move/variant scope, validation set, exact policy, seeds/budget, output paths, metric tables, limitations, commands, validation |

For new stochastic runners, record `time_to_best_s` or `evaluations_to_best`
when the implementation can expose it. If the current runner cannot expose
either value, the report must state that the value is unavailable and explain
why. Missing time-to-best must never be interpreted as zero.

## Statistical Policy

For smoke-scale experiments, paired direction counts are mandatory when a
control is present, but statistical claims should remain descriptive. For larger
paired samples, include at least one uncertainty summary such as a sign-test
p-value, bootstrap confidence interval for cost or exact-gap deltas, or an
explicit effect-size/direction-count summary. Any test must state the paired
unit, sample size, and whether exact gaps were available.

## Claim Boundaries

The following claims are forbidden from this contract alone:

- full Euclidean reproduction;
- exact-gap statements from heuristic-only or `--skip-exact` outputs;
- baseline promotion from a three-instance smoke;
- equal-budget claims when compared rows use different `work_units_kind`;
- treating local costs below paper Euclidean values as improvements on the same
  paper instances.

## Validation

Use these checks after changing the contract or adding new experiment protocols:

```bash
python -m json.tool experiments/protocols/experiment_metrics_contract_v1.json
PYTHONPATH=src python -m unittest tests.test_experiment_metrics_contract
python scripts/validate_reproducibility_hygiene.py --include-csv
```
