# Asymmetric Travel-Cost r10 b600/b1200 Confirmation Report

Date: 2026-06-12

## Scope

This report documents a six-instance, 10-seed, two-budget confirmation for the
asymmetric travel-cost CaRS variation. This is a new asymmetric-travel variant
result, not an SBPO 2025 reproduction result and not Euclidean reproduction.
Exact DP rows are `new_variant_exact_result` anchors; heuristic comparison
rows are `new_variant_heuristic_result`.

The experiment stays on the primary validation track:

- six non-Euclidean explicit-matrix instances up to 14 cities;
- exact DP references for every included scenario;
- GRASP+VND and ILS as the two heuristic comparators;
- hard budgets of 600 and 1200 `solution_cost_calls`;
- 10 seeds per instance, scenario, heuristic, and budget.

Euclidean rows are not used. The witness-derived scenario remains targeted
diagnostic evidence, not an unbiased scenario sample.

## Commands

Budget 600:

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
  --heuristic-runs 10 \
  --heuristic-budget 600 \
  --grasp-iterations 100 \
  --ils-iterations 100 \
  --analysis-scope asymmetric_travel_confirm_b600_r10 \
  --protocol-label asymmetric_travel_confirm_b600_r10_v1 \
  --output experiments/runs/asymmetric_travel_confirm_b600_r10.csv \
  --summary-output experiments/runs/asymmetric_travel_confirm_b600_r10_summary.csv
```

Budget 1200:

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
  --heuristic-runs 10 \
  --heuristic-budget 1200 \
  --grasp-iterations 100 \
  --ils-iterations 100 \
  --analysis-scope asymmetric_travel_confirm_b1200_r10 \
  --protocol-label asymmetric_travel_confirm_b1200_r10_v1 \
  --output experiments/runs/asymmetric_travel_confirm_b1200_r10.csv \
  --summary-output experiments/runs/asymmetric_travel_confirm_b1200_r10_summary.csv
```

Pairwise commands used the same three scenario-specific pairs for each budget:

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py \
  --input experiments/runs/asymmetric_travel_confirm_b600_r10.csv \
  --pair grasp_vs_ils_paper_matrix:grasp_vnd:paper_matrix:ils:paper_matrix \
  --pair grasp_vs_ils_single_arc:grasp_vnd:penalize_car1_city2_to_city1:ils:penalize_car1_city2_to_city1 \
  --pair grasp_vs_ils_witness_arcs:grasp_vnd:penalize_first_witness_arcs:ils:penalize_first_witness_arcs \
  --protocol-label asymmetric_travel_confirm_b600_r10_pairwise_v1 \
  --evidence-label new_variant_heuristic_result \
  --analysis-scope asymmetric_travel_confirm_b600_r10_pairwise \
  --output experiments/runs/asymmetric_travel_confirm_b600_r10_pairwise.csv \
  --instance-output experiments/runs/asymmetric_travel_confirm_b600_r10_pairwise_by_instance.csv \
  --summary-output experiments/runs/asymmetric_travel_confirm_b600_r10_pairwise_summary.csv
```

The b1200 command replaced the input, labels, scope, and output paths with the
`asymmetric_travel_confirm_b1200_r10*` names.

## Outputs

- `experiments/runs/asymmetric_travel_confirm_b600_r10.csv`
- `experiments/runs/asymmetric_travel_confirm_b600_r10_summary.csv`
- `experiments/runs/asymmetric_travel_confirm_b600_r10_pairwise.csv`
- `experiments/runs/asymmetric_travel_confirm_b600_r10_pairwise_by_instance.csv`
- `experiments/runs/asymmetric_travel_confirm_b600_r10_pairwise_summary.csv`
- `experiments/runs/asymmetric_travel_confirm_b1200_r10.csv`
- `experiments/runs/asymmetric_travel_confirm_b1200_r10_summary.csv`
- `experiments/runs/asymmetric_travel_confirm_b1200_r10_pairwise.csv`
- `experiments/runs/asymmetric_travel_confirm_b1200_r10_pairwise_by_instance.csv`
- `experiments/runs/asymmetric_travel_confirm_b1200_r10_pairwise_summary.csv`

## Exact Anchors

The exact anchors are unchanged across budgets.

| Scenario | Instances | Mean exact cost | Mean delta vs base | Max delta vs base | Total DP states |
| --- | ---: | ---: | ---: | ---: | ---: |
| `paper_matrix` | 6 | 590.000000 | 0.000000 | 0.000000 | 7014711 |
| `penalize_car1_city2_to_city1` | 6 | 590.333333 | 0.333333 | 2.000000 | 7016157 |
| `penalize_first_witness_arcs` | 6 | 590.833333 | 0.833333 | 3.000000 | 7013563 |

## Heuristic Summary

| Budget | Algorithm | Scenario | Runs | Mean cost | Mean exact gap | Exact matches | Budget exhausted |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_vnd` | `paper_matrix` | 60 | 624.583333 | 6.413186% | 14 | 60 |
| 600 | `grasp_vnd` | `penalize_car1_city2_to_city1` | 60 | 637.633333 | 8.103849% | 8 | 60 |
| 600 | `grasp_vnd` | `penalize_first_witness_arcs` | 60 | 633.633333 | 7.701536% | 10 | 60 |
| 600 | `ils` | `paper_matrix` | 60 | 642.316667 | 9.759215% | 1 | 56 |
| 600 | `ils` | `penalize_car1_city2_to_city1` | 60 | 646.516667 | 10.411594% | 1 | 56 |
| 600 | `ils` | `penalize_first_witness_arcs` | 60 | 648.350000 | 10.523229% | 2 | 57 |
| 1200 | `grasp_vnd` | `paper_matrix` | 60 | 606.950000 | 3.073350% | 24 | 60 |
| 1200 | `grasp_vnd` | `penalize_car1_city2_to_city1` | 60 | 610.466667 | 3.382074% | 17 | 60 |
| 1200 | `grasp_vnd` | `penalize_first_witness_arcs` | 60 | 607.266667 | 3.083925% | 20 | 60 |
| 1200 | `ils` | `paper_matrix` | 60 | 629.600000 | 7.507820% | 4 | 19 |
| 1200 | `ils` | `penalize_car1_city2_to_city1` | 60 | 632.366667 | 7.915184% | 3 | 22 |
| 1200 | `ils` | `penalize_first_witness_arcs` | 60 | 632.850000 | 7.906488% | 4 | 18 |

## Pairwise Summary

Rows compare GRASP+VND as the first algorithm. Negative gap deltas favor
GRASP+VND.

| Budget | Pair | First better | Second better | Ties | Mean gap delta | Sign-test p |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 600 | `grasp_vs_ils_paper_matrix` | 46 | 9 | 5 | -3.346029 pp | 4.336383e-07 |
| 600 | `grasp_vs_ils_single_arc` | 41 | 14 | 5 | -2.307746 pp | 0.000355 |
| 600 | `grasp_vs_ils_witness_arcs` | 46 | 11 | 3 | -2.821693 pp | 3.311885e-06 |
| 1200 | `grasp_vs_ils_paper_matrix` | 48 | 9 | 3 | -4.434469 pp | 1.520195e-07 |
| 1200 | `grasp_vs_ils_single_arc` | 47 | 7 | 6 | -4.533109 pp | 2.291864e-08 |
| 1200 | `grasp_vs_ils_witness_arcs` | 48 | 8 | 4 | -4.822563 pp | 4.688184e-08 |

## Interpretation

- In this six-instance exact-known non-Euclidean asymmetric-travel protocol,
  GRASP+VND is the stronger comparator than the current ILS configuration at
  both budgets and in all three scenarios by mean exact gap and paired
  direction.
- The b1200 results strengthen the b600 signal: GRASP+VND mean exact gaps fall
  near 3.1% to 3.4%, while ILS remains near 7.5% to 7.9%.
- This supports using GRASP+VND as the scoped asymmetric-travel comparator for
  these three scenarios and six exact-known non-Euclidean instances.
- This is an equal-cap comparison, not an equal-consumed-evaluations
  comparison: GRASP+VND exhausted all 60 runs at both budgets, while ILS often
  stopped before the cap, especially at b1200.
- The supported claim is about mean exact gaps and paired direction. It is not
  a claim that GRASP+VND has the best observed cost in every scenario.
- This does not promote GRASP+VND as a global CaRS baseline, does not replace
  the current SBPO-compatible hard-budget control, and does not establish
  paper-equivalent Euclidean `EUC_2D`/`VECTOR` semantics.
- The witness-derived scenario is useful stress evidence, but it should remain
  separate from unbiased scenario sampling.

## Validation

Observed result counts:

- b600 raw confirmation: 378 rows.
- b600 summary: 9 rows.
- b600 pairwise runs: 180 rows.
- b600 pairwise by instance: 18 rows.
- b600 pairwise summary: 3 rows.
- b1200 raw confirmation: 378 rows.
- b1200 summary: 9 rows.
- b1200 pairwise runs: 180 rows.
- b1200 pairwise by instance: 18 rows.
- b1200 pairwise summary: 3 rows.

## Next Step

Keep this as the current scoped asymmetric-travel comparator evidence. A later
cycle should either broaden the asymmetric scenario generator beyond targeted
arc overrides or run a larger non-Euclidean instance set before making any
stronger baseline statement.
