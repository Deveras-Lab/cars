# Topology-Dependent Return Costs: ILS Return-Cost b600 Confirmation

Date: 2026-06-12

## Scope

This confirmation expands the `ils_return_cost` candidate from the
three-instance smoke to six non-Euclidean explicit-matrix instances up to 14
cities. It keeps the same three topology-return-cost scenarios and the same
hard budget of 600 `solution_cost_calls`.

This is an original local benchmark result for a changed return-cost objective.
It is not an SBPO 2025 GLPK reproduction result, not Euclidean evidence, and not
evidence about the unavailable original solver environment.

## Artifacts

- Protocol:
  `experiments/protocols/topology_return_cost_ils_return_cost_confirm_b600_v1.json`
- Raw runs:
  `experiments/runs/topology_return_cost_ils_return_cost_confirm_b600.csv`
- Summary:
  `experiments/runs/topology_return_cost_ils_return_cost_confirm_b600_summary.csv`
- Pairwise runs:
  `experiments/runs/topology_return_cost_ils_return_cost_confirm_b600_pairwise.csv`
- Pairwise by instance:
  `experiments/runs/topology_return_cost_ils_return_cost_confirm_b600_pairwise_by_instance.csv`
- Pairwise summary:
  `experiments/runs/topology_return_cost_ils_return_cost_confirm_b600_pairwise_summary.csv`

## Command

```bash
PYTHONPATH=src python scripts/run_topology_return_cost_smoke.py \
  --max-cities 14 \
  --max-states 25000000 \
  --scenario-config experiments/configs/topology_return_cost_smoke_scenarios_v1.json \
  --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car data/instances/noneuclidean/Peru13n.car data/instances/noneuclidean/Libia14n.car data/instances/noneuclidean/BrasilRJ14n.car \
  --protocol-label topology_return_cost_ils_return_cost_confirm_b600_v1 \
  --analysis-scope topology_return_cost_ils_return_cost_confirm_b600 \
  --heuristic grasp_vnd \
  --heuristic ils \
  --heuristic ils_return_cost \
  --heuristic-runs 10 \
  --heuristic-budget 600 \
  --grasp-iterations 100 \
  --grasp-rcl-size 2 \
  --grasp-local-search-passes 1 \
  --ils-iterations 100 \
  --ils-perturbation-strength 2 \
  --ils-local-search-passes 1 \
  --ils-initialization greedy \
  --ils-rcl-size 2 \
  --local-search-passes 1 \
  --output experiments/runs/topology_return_cost_ils_return_cost_confirm_b600.csv \
  --summary-output experiments/runs/topology_return_cost_ils_return_cost_confirm_b600_summary.csv
```

Pairwise command:

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py \
  --input experiments/runs/topology_return_cost_ils_return_cost_confirm_b600.csv \
  --pair return_vs_ils_base:ils_return_cost:base_return_table:ils:base_return_table \
  --pair return_vs_ils_single_return:ils_return_cost:penalize_car1_city1_to_city2_return:ils:penalize_car1_city1_to_city2_return \
  --pair return_vs_ils_witness_returns:ils_return_cost:penalize_smoke_witness_returns:ils:penalize_smoke_witness_returns \
  --pair return_vs_grasp_base:ils_return_cost:base_return_table:grasp_vnd:base_return_table \
  --pair return_vs_grasp_single_return:ils_return_cost:penalize_car1_city1_to_city2_return:grasp_vnd:penalize_car1_city1_to_city2_return \
  --pair return_vs_grasp_witness_returns:ils_return_cost:penalize_smoke_witness_returns:grasp_vnd:penalize_smoke_witness_returns \
  --protocol-label topology_return_cost_ils_return_cost_confirm_b600_pairwise_v1 \
  --evidence-label new_variant_heuristic_result \
  --analysis-scope topology_return_cost_ils_return_cost_confirm_b600_pairwise \
  --output experiments/runs/topology_return_cost_ils_return_cost_confirm_b600_pairwise.csv \
  --instance-output experiments/runs/topology_return_cost_ils_return_cost_confirm_b600_pairwise_by_instance.csv \
  --summary-output experiments/runs/topology_return_cost_ils_return_cost_confirm_b600_pairwise_summary.csv
```

## Validation Set

Instances:

- `data/instances/noneuclidean/Mauritania10n.car`
- `data/instances/noneuclidean/Colombia11n.car`
- `data/instances/noneuclidean/Angola12n.car`
- `data/instances/noneuclidean/Peru13n.car`
- `data/instances/noneuclidean/Libia14n.car`
- `data/instances/noneuclidean/BrasilRJ14n.car`

Scenarios:

- `base_return_table`
- `penalize_car1_city1_to_city2_return`
- `penalize_smoke_witness_returns`

The raw file has 558 rows: 18 exact-DP rows and 540 heuristic rows. The
candidate-focused pairwise file has 360 paired run rows.

## Result Summary

| Algorithm | Scenario | Mean Gap to Exact (%) | Exact Matches | Mean Cost | Operator Counts |
| --- | --- | ---: | ---: | ---: | --- |
| `grasp_vnd` | `base_return_table` | 6.4132 | 14/60 | 624.5833 |  |
| `ils` | `base_return_table` | 9.7592 | 1/60 | 642.3167 | generic mixed perturbations |
| `ils_return_cost` | `base_return_table` | 1.4807 | 17/60 | 597.9167 | `return_cost+regret:2996` |
| `grasp_vnd` | `penalize_car1_city1_to_city2_return` | 6.4132 | 14/60 | 624.5833 |  |
| `ils` | `penalize_car1_city1_to_city2_return` | 9.7592 | 1/60 | 642.3167 | generic mixed perturbations |
| `ils_return_cost` | `penalize_car1_city1_to_city2_return` | 1.4807 | 17/60 | 597.9167 | `return_cost+regret:2996` |
| `grasp_vnd` | `penalize_smoke_witness_returns` | 9.3520 | 6/60 | 655.3333 |  |
| `ils` | `penalize_smoke_witness_returns` | 14.8546 | 1/60 | 684.9833 | generic mixed perturbations |
| `ils_return_cost` | `penalize_smoke_witness_returns` | 4.0833 | 6/60 | 625.7833 | `return_cost+regret:3304` |

All `ils_return_cost` rows respected the 600-call hard budget and recorded
`return_cost+regret` operator counts.

## Pairwise Summary

`ils_return_cost` versus generic ILS:

| Scenario | Better | Worse | Ties | Mean Delta Cost | Sign-Test p |
| --- | ---: | ---: | ---: | ---: | ---: |
| `base_return_table` | 50 | 9 | 1 | -44.4000 | 5.2648e-08 |
| `penalize_car1_city1_to_city2_return` | 50 | 9 | 1 | -44.4000 | 5.2648e-08 |
| `penalize_smoke_witness_returns` | 49 | 10 | 1 | -59.2000 | 2.7063e-07 |

`ils_return_cost` versus GRASP+VND:

| Scenario | Better | Worse | Ties | Mean Delta Cost | Sign-Test p |
| --- | ---: | ---: | ---: | ---: | ---: |
| `base_return_table` | 32 | 19 | 9 | -26.6667 | 0.0919 |
| `penalize_car1_city1_to_city2_return` | 32 | 19 | 9 | -26.6667 | 0.0919 |
| `penalize_smoke_witness_returns` | 40 | 19 | 1 | -29.5500 | 0.0086 |

Negative mean delta means the first algorithm, `ils_return_cost`, had lower
cost on average. The sign-test evidence is strong against generic ILS in all
scenarios. Against GRASP+VND, it is favorable in all scenarios, with stronger
paired evidence for the witness-return scenario.

## Interpretation

The six-instance confirmation supports `ils_return_cost` as the current
topology-return-cost-aware candidate for this scoped variation protocol. It
improves mean exact gap over both generic ILS and GRASP+VND on all three tested
scenarios.

This is not a global CaRS baseline claim. The candidate is a reuse of the
existing ILS ALNS return-cost perturbation, exposed as a separate algorithm in
the topology-return-cost runner so that it can be compared and audited directly.

## Limitations

- Six non-Euclidean instances are included; this is not the full exact-known
  non-Euclidean set.
- The witness scenario is targeted diagnostic evidence, not an unbiased sample.
- Only budget 600 is tested here.
- `ils_return_cost` is topology-aware through `instance.return_cost`, but it is
  not an independent algorithm outside the existing ILS ALNS implementation.
- No Euclidean or paper-equivalent claim is made.
- No global CaRS baseline is selected.

## Validation

Commands run for generation:

```bash
PYTHONPATH=src python scripts/run_topology_return_cost_smoke.py ...
PYTHONPATH=src python scripts/analyze_config_pairwise.py ...
```

Closeout validation:

```bash
python - <<'PY'
import csv
from collections import Counter

raw = "experiments/runs/topology_return_cost_ils_return_cost_confirm_b600.csv"
pair = "experiments/runs/topology_return_cost_ils_return_cost_confirm_b600_pairwise.csv"
summary = "experiments/runs/topology_return_cost_ils_return_cost_confirm_b600_summary.csv"
pair_summary = "experiments/runs/topology_return_cost_ils_return_cost_confirm_b600_pairwise_summary.csv"
with open(raw, newline="", encoding="utf-8") as handle:
    rows = list(csv.DictReader(handle))
with open(summary, newline="", encoding="utf-8") as handle:
    summary_rows = list(csv.DictReader(handle))
with open(pair, newline="", encoding="utf-8") as handle:
    pair_rows = list(csv.DictReader(handle))
with open(pair_summary, newline="", encoding="utf-8") as handle:
    pair_summary_rows = list(csv.DictReader(handle))
assert len(rows) == 558
assert Counter(row["algorithm"] for row in rows) == Counter(
    {"grasp_vnd": 180, "ils": 180, "ils_return_cost": 180, "exact_dp": 18}
)
assert Counter(row["evidence_label"] for row in rows) == Counter(
    {"new_variant_heuristic_result": 540, "new_variant_exact_result": 18}
)
assert {row["class"] for row in rows} == {"noneuclidean"}
heuristic_rows = [row for row in rows if row["algorithm"] != "exact_dp"]
assert max(int(row["evaluations"]) for row in heuristic_rows) <= 600
return_rows = [row for row in rows if row["algorithm"] == "ils_return_cost"]
assert len(return_rows) == 180
assert all("return_cost+regret" in row["perturbation_operator_counts"] for row in return_rows)
assert len(summary_rows) == 12
assert len(pair_rows) == 360
assert len(pair_summary_rows) == 6
assert set(Counter(row["pair_label"] for row in pair_rows).values()) == {60}
assert {row["source_protocol_label"] for row in pair_rows} == {
    "topology_return_cost_ils_return_cost_confirm_b600_v1"
}
assert {row["evidence_label"] for row in pair_rows} == {"new_variant_heuristic_result"}
print("csv_confirmation_checks=ok")
PY
python -m json.tool experiments/protocols/topology_return_cost_ils_return_cost_confirm_b600_v1.json
PYTHONPATH=src python -m unittest tests.test_topology_return_cost_smoke tests.test_next_session_roadmap
python scripts/validate_reproducibility_hygiene.py --include-csv --json
git diff --check
PYTHONPATH=src python -m unittest discover -s tests
```

Observed status:

- CSV confirmation checks: `csv_confirmation_checks=ok`;
- JSON validity: passed;
- focused tests: 10 tests passed;
- reproducibility hygiene: `status: ok`, `error_count: 0`;
- whitespace check: passed;
- full Python suite: 398 tests passed;
- Rust tests were not required because no Rust code, parser, evaluator, or exact
  semantics changed in this cycle.

## Next Steps

1. Use
   `docs/reproducibility/topology-dependent-return-costs-ils-return-cost-budget-sensitivity-report.md`
   as the budget-sensitivity follow-up for this b600 confirmation.
2. Test a mixed policy combining `return_cost+regret` with the strongest
   route/block perturbations.
3. If the candidate remains strong, expand to the 17-instance exact-known
   non-Euclidean set.
