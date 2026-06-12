# Asymmetric Travel-Cost b600 Confirmation Report

Date: 2026-06-12

## Scope

This report documents the first six-instance exact-anchored confirmation for
the asymmetric travel-cost CaRS variation. It is a
`new_variant_heuristic_result` at the protocol level, not a reproduction result
from the SBPO 2025 paper and not a final baseline decision. Exact DP rows are
`new_variant_exact_result` anchors; GRASP+VND/ILS comparison rows are
`new_variant_heuristic_result`.

The experiment stays on the primary validation track:

- six non-Euclidean explicit-matrix instances up to 14 cities;
- exact DP references for every included scenario;
- GRASP+VND and ILS as the two heuristic comparators;
- hard budget of 600 `solution_cost_calls`;
- five seeds per instance, scenario, and heuristic.

Euclidean rows are not used.

## Command

```bash
PYTHONPATH=src python scripts/run_asymmetric_travel_smoke.py \
  --max-cities 14 \
  --max-states 25000000 \
  --scenario-config experiments/configs/asymmetric_travel_smoke_scenarios_v1.json \
  --instances data/instances/noneuclidean/Mauritania10n.car \
    data/instances/noneuclidean/Colombia11n.car \
    data/instances/noneuclidean/Angola12n.car \
    data/instances/noneuclidean/Peru13n.car \
    data/instances/noneuclidean/Libia14n.car \
    data/instances/noneuclidean/BrasilRJ14n.car \
  --heuristic grasp_vnd \
  --heuristic ils \
  --heuristic-runs 5 \
  --heuristic-budget 600 \
  --grasp-iterations 100 \
  --ils-iterations 100 \
  --analysis-scope asymmetric_travel_confirm_b600 \
  --protocol-label asymmetric_travel_confirm_b600_v1 \
  --output experiments/runs/asymmetric_travel_confirm_b600.csv \
  --summary-output experiments/runs/asymmetric_travel_confirm_b600_summary.csv
```

Pairwise command:

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py \
  --input experiments/runs/asymmetric_travel_confirm_b600.csv \
  --pair grasp_vs_ils_paper_matrix:grasp_vnd:paper_matrix:ils:paper_matrix \
  --pair grasp_vs_ils_single_arc:grasp_vnd:penalize_car1_city2_to_city1:ils:penalize_car1_city2_to_city1 \
  --pair grasp_vs_ils_witness_arcs:grasp_vnd:penalize_first_witness_arcs:ils:penalize_first_witness_arcs \
  --protocol-label asymmetric_travel_confirm_b600_pairwise_v1 \
  --evidence-label new_variant_heuristic_result \
  --analysis-scope asymmetric_travel_confirm_b600_pairwise \
  --output experiments/runs/asymmetric_travel_confirm_b600_pairwise.csv \
  --instance-output experiments/runs/asymmetric_travel_confirm_b600_pairwise_by_instance.csv \
  --summary-output experiments/runs/asymmetric_travel_confirm_b600_pairwise_summary.csv
```

Outputs:

- `experiments/runs/asymmetric_travel_confirm_b600.csv`
- `experiments/runs/asymmetric_travel_confirm_b600_summary.csv`
- `experiments/runs/asymmetric_travel_confirm_b600_pairwise.csv`
- `experiments/runs/asymmetric_travel_confirm_b600_pairwise_by_instance.csv`
- `experiments/runs/asymmetric_travel_confirm_b600_pairwise_summary.csv`

## Exact Anchors

| Scenario | Instances | Mean exact cost | Mean delta vs base | Max delta vs base |
| --- | ---: | ---: | ---: | ---: |
| `paper_matrix` | 6 | 590.000000 | 0.000000 | 0.000000 |
| `penalize_car1_city2_to_city1` | 6 | 590.333333 | 0.333333 | 2.000000 |
| `penalize_first_witness_arcs` | 6 | 590.833333 | 0.833333 | 3.000000 |

The exact anchor used `max_states=25000000`. Total DP states were 7014711,
7016157, and 7013563 by scenario, respectively.

## Heuristic Summary

| Algorithm | Scenario | Runs | Best cost | Mean cost | Mean exact gap | Exact matches | Budget exhausted |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `grasp_vnd` | `paper_matrix` | 30 | 169 | 631.666667 | 6.768244% | 5 | 30 |
| `grasp_vnd` | `penalize_car1_city2_to_city1` | 30 | 169 | 653.766667 | 9.806190% | 1 | 30 |
| `grasp_vnd` | `penalize_first_witness_arcs` | 30 | 169 | 644.666667 | 8.613726% | 5 | 30 |
| `ils` | `paper_matrix` | 30 | 182 | 649.933333 | 10.847548% | 0 | 28 |
| `ils` | `penalize_car1_city2_to_city1` | 30 | 182 | 653.933333 | 11.294601% | 0 | 28 |
| `ils` | `penalize_first_witness_arcs` | 30 | 182 | 654.566667 | 11.714681% | 1 | 27 |

## Pairwise Summary

Rows compare GRASP+VND as the first algorithm. Negative gap deltas favor
GRASP+VND.

| Pair | First better | Second better | Ties | Mean gap delta | Sign-test p |
| --- | ---: | ---: | ---: | ---: | ---: |
| `grasp_vs_ils_paper_matrix` | 22 | 6 | 2 | -4.079304 pp | 0.003719 |
| `grasp_vs_ils_single_arc` | 19 | 9 | 2 | -1.488411 pp | 0.087159 |
| `grasp_vs_ils_witness_arcs` | 22 | 6 | 2 | -3.100955 pp | 0.003719 |

## Interpretation

- Within this six-instance b600 confirmation, GRASP+VND has lower mean exact
  gap than ILS in all three scenarios.
- Pairwise direction also favors GRASP+VND in all three scenarios.
- The single-arc scenario is the least decisive: its paired sign-test p-value
  is not below 0.05 and the mean cost delta is small, even though mean exact
  gap still favors GRASP+VND.
- The witness-derived scenario remains a targeted stress scenario and should
  not be mixed with unbiased scenario sampling.
- This confirmation still does not select a final asymmetric-travel baseline.
  A 10-run or larger b600/b1200 protocol would be needed before promotion.

## Validation

Commands run:

```bash
PYTHONPATH=src python scripts/run_asymmetric_travel_smoke.py ... --heuristic grasp_vnd --heuristic ils ...
PYTHONPATH=src python scripts/analyze_config_pairwise.py ...
```

Observed results:

- Raw confirmation: 198 rows.
- Summary: 9 rows.
- Pairwise runs: 90 rows.
- Pairwise by instance: 18 rows.
- Pairwise summary: 3 rows.

## Next Step

If this variation remains a priority, run a 10-seed confirmation at budgets
600 and 1200 before any baseline promotion. Keep `paper_matrix`, the
single-arc penalty, and the witness-derived scenario separate.
