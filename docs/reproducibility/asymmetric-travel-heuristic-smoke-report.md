# Asymmetric Travel-Cost Heuristic Smoke Report

Date: 2026-06-12

## Scope

This report documents the first exact-anchored heuristic smoke for the
asymmetric travel-cost CaRS variation. It is a
`new_variant_heuristic_result`, not a reproduction result from the SBPO 2025
paper and not a final baseline selection.

The experiment stays on the primary validation track:

- non-Euclidean explicit-matrix instances;
- exact DP references for every included scenario;
- existing GRASP+VND, ILS, and local-search-only comparators;
- hard budget of 300 `solution_cost_calls` for heuristic rows.

Euclidean rows are not used.

## Command

```bash
PYTHONPATH=src python scripts/run_asymmetric_travel_smoke.py \
  --scenario-config experiments/configs/asymmetric_travel_smoke_scenarios_v1.json \
  --instances data/instances/noneuclidean/Mauritania10n.car \
    data/instances/noneuclidean/Colombia11n.car \
    data/instances/noneuclidean/Angola12n.car \
  --heuristic all \
  --heuristic-runs 3 \
  --heuristic-budget 300 \
  --grasp-iterations 20 \
  --ils-iterations 50 \
  --analysis-scope asymmetric_travel_heuristic_smoke \
  --protocol-label asymmetric_travel_heuristic_smoke_v1 \
  --output experiments/runs/asymmetric_travel_heuristic_smoke.csv \
  --summary-output experiments/runs/asymmetric_travel_heuristic_smoke_summary.csv
```

Pairwise command:

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py \
  --input experiments/runs/asymmetric_travel_heuristic_smoke.csv \
  --pair grasp_vs_ils_paper_matrix:grasp_vnd:paper_matrix:ils:paper_matrix \
  --pair grasp_vs_ils_single_arc:grasp_vnd:penalize_car1_city2_to_city1:ils:penalize_car1_city2_to_city1 \
  --pair grasp_vs_ils_witness_arcs:grasp_vnd:penalize_first_witness_arcs:ils:penalize_first_witness_arcs \
  --pair local_vs_ils_paper_matrix:local_search:paper_matrix:ils:paper_matrix \
  --pair local_vs_ils_single_arc:local_search:penalize_car1_city2_to_city1:ils:penalize_car1_city2_to_city1 \
  --pair local_vs_ils_witness_arcs:local_search:penalize_first_witness_arcs:ils:penalize_first_witness_arcs \
  --protocol-label asymmetric_travel_heuristic_smoke_pairwise_v1 \
  --evidence-label new_variant_heuristic_result \
  --analysis-scope asymmetric_travel_heuristic_smoke_pairwise \
  --output experiments/runs/asymmetric_travel_heuristic_smoke_pairwise.csv \
  --instance-output experiments/runs/asymmetric_travel_heuristic_smoke_pairwise_by_instance.csv \
  --summary-output experiments/runs/asymmetric_travel_heuristic_smoke_pairwise_summary.csv
```

Outputs:

- `experiments/runs/asymmetric_travel_heuristic_smoke.csv`
- `experiments/runs/asymmetric_travel_heuristic_smoke_summary.csv`
- `experiments/runs/asymmetric_travel_heuristic_smoke_pairwise.csv`
- `experiments/runs/asymmetric_travel_heuristic_smoke_pairwise_by_instance.csv`
- `experiments/runs/asymmetric_travel_heuristic_smoke_pairwise_summary.csv`

## Summary

Mean exact gap by heuristic and scenario:

| Algorithm | Scenario | Runs | Best cost | Mean cost | Mean exact gap | Exact matches | Budget exhausted |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `grasp_vnd` | `paper_matrix` | 9 | 612 | 695.333333 | 8.322832% | 1 | 9 |
| `grasp_vnd` | `penalize_car1_city2_to_city1` | 9 | 624 | 696.666667 | 8.540697% | 0 | 9 |
| `grasp_vnd` | `penalize_first_witness_arcs` | 9 | 612 | 717.666667 | 11.610039% | 1 | 9 |
| `ils` | `paper_matrix` | 9 | 618 | 734.888889 | 14.732254% | 0 | 9 |
| `ils` | `penalize_car1_city2_to_city1` | 9 | 641 | 742.777778 | 16.021288% | 0 | 9 |
| `ils` | `penalize_first_witness_arcs` | 9 | 618 | 727.444444 | 13.193205% | 0 | 8 |
| `local_search` | `paper_matrix` | 9 | 1063 | 1188.666667 | 86.210665% | 0 | 0 |
| `local_search` | `penalize_car1_city2_to_city1` | 9 | 1063 | 1189.000000 | 86.265132% | 0 | 0 |
| `local_search` | `penalize_first_witness_arcs` | 9 | 1063 | 1189.000000 | 85.823218% | 0 | 0 |

Pairwise summary:

| Pair | First better | Second better | Ties | Mean gap delta |
| --- | ---: | ---: | ---: | ---: |
| `grasp_vs_ils_paper_matrix` | 9 | 0 | 0 | -6.409422 pp |
| `grasp_vs_ils_single_arc` | 9 | 0 | 0 | -7.480591 pp |
| `grasp_vs_ils_witness_arcs` | 7 | 2 | 0 | -1.583166 pp |
| `local_vs_ils_paper_matrix` | 0 | 9 | 0 | +71.478411 pp |
| `local_vs_ils_single_arc` | 0 | 9 | 0 | +70.243843 pp |
| `local_vs_ils_witness_arcs` | 0 | 9 | 0 | +72.630013 pp |

Negative gap delta favors the first algorithm in the pair.

## Interpretation

- GRASP+VND is the strongest comparator in this three-instance smoke by mean
  exact gap and paired direction.
- ILS remains a required comparator; the witness-arc scenario is less decisive
  than the two other scenarios, with GRASP+VND winning 7 of 9 paired rows.
- Local-search-only is not competitive here, but it remains useful as a
  deterministic scaffold and sanity baseline.
- The witness-arc scenario is targeted using previous exact witnesses. Report
  it separately from unbiased scenario samples.
- This smoke does not promote a final asymmetric-travel heuristic baseline.

## Validation

Commands run:

```bash
python -m py_compile scripts/run_asymmetric_travel_smoke.py tests/test_asymmetric_travel_smoke.py
PYTHONPATH=src python -m unittest tests.test_asymmetric_travel_smoke
PYTHONPATH=src python scripts/run_asymmetric_travel_smoke.py ... --heuristic all ...
PYTHONPATH=src python scripts/analyze_config_pairwise.py ...
```

Observed results:

- Runner integration test: 1 test OK.
- Raw smoke: 90 rows.
- Summary: 12 rows.
- Pairwise runs: 54 rows.
- Pairwise by instance: 18 rows.
- Pairwise summary: 6 rows.

## Next Step

The six-instance b600 confirmation has been executed and is recorded in
`docs/reproducibility/asymmetric-travel-confirm-b600-report.md`. Keep
`paper_matrix`, `penalize_car1_city2_to_city1`, and
`penalize_first_witness_arcs` separate in all future paired tables.
