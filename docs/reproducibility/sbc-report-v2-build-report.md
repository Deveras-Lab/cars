# SBC Report v2 Build Report

Date: 2026-06-13

## Scope

This build report records the second SBC-template report iteration in
`paper/sbc_cars_report/`. The v2 report keeps the non-Euclidean benchmark from
v1 and adds Euclidean results as valid local benchmark evidence under the
documented `EUC_2D`/`VECTOR` semantics.

Machine-readable protocol:

`experiments/protocols/sbc_report_v2.json`

Boundary:

- v2 is a new local benchmark inspired by the SBPO 2025 CaRS article;
- it does not claim to reproduce the unavailable original GLPK environment;
- Euclidean results are valid for the local formulas documented in the report;
- Euclidean 15-17 results are heuristic-only because no exact local reference
  was generated for those instances in this cycle.

## Executed Benchmarks

Exact-known Euclidean local track:

- 17 Euclidean instances up to 14 cities;
- 5 configurations;
- 3 budgets: 600, 1200, and 2400 `solution_cost_calls`;
- 30 seeds per instance, configuration, and budget;
- 7,650 raw heuristic rows;
- 9,180 paired-comparison rows;
- zero over-budget rows.

Euclidean medium extension:

- 13 Euclidean instances from 15 to 17 cities;
- 5 configurations;
- 3 budgets: 600, 1200, and 2400 `solution_cost_calls`;
- 10 seeds per instance, configuration, and budget;
- 1,950 raw heuristic rows;
- zero over-budget rows.

## Main Observations

Exact-known Euclidean local track:

- at budget 600, `ils_candidate_route_block_regret` has the lowest mean exact
  gap: 7.03%;
- at budget 1200, `ils_p2_block_default` has the lowest mean exact gap: 4.75%;
- at budget 2400, `ils_p2_block_default` has the lowest mean exact gap: 3.72%;
- `grasp_rcl2_lsp1` reaches the largest run-level exact-match count at budget
  2400: 165/510 runs.

Euclidean medium extension:

- `ils_candidate_route_block_regret` has the lowest mean observed cost at all
  three budgets;
- it is best observed in 12/13, 12/13, and 11/13 instances at budgets 600,
  1200, and 2400;
- the table reports observed costs, not exact gaps.

Exact-reference context:

- non-Euclidean exact local references: 17 OK rows, 11 equal to extracted paper
  GLPK minima and 6 below them;
- Euclidean exact local references: 17 OK rows, all below extracted paper GLPK
  minima under the local `EUC_2D`/`VECTOR` formulas.

## Commands

Euclidean exact-known hard-budget suite:

```bash
PYTHONPATH=src python scripts/run_hard_budget_sweep.py --runs 30 --budget 600 --budget 1200 --budget 2400 --seed-base 20260612 --max-cities 14 --instance-class euclidean --protocol-label sbc_report_v2_euclidean_hard_budget --evidence-label new_heuristic_result --analysis-scope sbc_report_v2_euclidean_hard_budget --budget-note hard_solution_cost_call_sbc_report_v2_euclidean --exact-source experiments/runs/rust_exact_euclidean_upto14.csv --grasp-config grasp_rcl2_lsp1:100:2:1 --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert --ils-config ils_gvns_route_segment_order:100:2:1:greedy:2:route_segment_order:improvement:block_reinsert --ils-config ils_candidate_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/sbc_report_v2_euclidean_hard_budget_runs.csv --instance-output experiments/runs/sbc_report_v2_euclidean_hard_budget_by_instance.csv --summary-output experiments/runs/sbc_report_v2_euclidean_hard_budget_summary.csv
```

Euclidean exact-known pairwise analysis:

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py --input experiments/runs/sbc_report_v2_euclidean_hard_budget_runs.csv --pair grasp_vs_ils_block:grasp_vnd:grasp_rcl2_lsp1:ils:ils_p2_block_default --pair gvns_order_vs_ils_block:ils:ils_gvns_route_segment_order:ils:ils_p2_block_default --pair route_block_regret_vs_ils_block:ils:ils_candidate_route_block_regret:ils:ils_p2_block_default --pair memetic_vs_ils_block:memetic:memetic_p50_lp1:ils:ils_p2_block_default --pair gvns_order_vs_grasp:ils:ils_gvns_route_segment_order:grasp_vnd:grasp_rcl2_lsp1 --pair route_block_regret_vs_grasp:ils:ils_candidate_route_block_regret:grasp_vnd:grasp_rcl2_lsp1 --protocol-label sbc_report_v2_euclidean_hard_budget_pairwise --evidence-label new_heuristic_result --analysis-scope sbc_report_v2_euclidean_hard_budget_pairwise --output experiments/runs/sbc_report_v2_euclidean_hard_budget_pairwise_runs.csv --instance-output experiments/runs/sbc_report_v2_euclidean_hard_budget_pairwise_by_instance.csv --summary-output experiments/runs/sbc_report_v2_euclidean_hard_budget_pairwise_summary.csv
```

Euclidean medium heuristic-only extension:

```bash
PYTHONPATH=src python scripts/run_hard_budget_sweep.py --runs 10 --budget 600 --budget 1200 --budget 2400 --seed-base 20260612 --protocol-label sbc_report_v2_euclidean_medium_heuristic --evidence-label new_heuristic_result --analysis-scope sbc_report_v2_euclidean_medium_heuristic --budget-note hard_solution_cost_call_sbc_report_v2_euclidean_medium --exact-source experiments/runs/rust_exact_euclidean_upto14.csv --grasp-config grasp_rcl2_lsp1:100:2:1 --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert --ils-config ils_gvns_route_segment_order:100:2:1:greedy:2:route_segment_order:improvement:block_reinsert --ils-config ils_candidate_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret --memetic-config memetic_p50_lp1:50:100:1 --instances data/instances/euclidean/Argelia15e.car data/instances/euclidean/Argentina16e.car data/instances/euclidean/Australia16e.car data/instances/euclidean/Brasil16e.car data/instances/euclidean/BrasilRN16e.car data/instances/euclidean/Canada17e.car data/instances/euclidean/Cazaquistao15e.car data/instances/euclidean/China17e.car data/instances/euclidean/Congo15e.car data/instances/euclidean/EUA17e.car data/instances/euclidean/India16e.car data/instances/euclidean/Russia17e.car data/instances/euclidean/Sudao15e.car --output experiments/runs/sbc_report_v2_euclidean_medium_heuristic_runs.csv --instance-output experiments/runs/sbc_report_v2_euclidean_medium_heuristic_by_instance.csv --summary-output experiments/runs/sbc_report_v2_euclidean_medium_heuristic_summary.csv
```

Report assets:

```bash
MPLCONFIGDIR=/tmp/cars_sbc_report_mplconfig paper/sbc_cars_report/.venv/bin/python scripts/build_sbc_report_assets.py
```

PDF build:

```bash
cd paper/sbc_cars_report && TEXMFHOME=/home/deveras/Master/GraphOptimization/paper/sbc_cars_report/texmf TEXMFVAR=/home/deveras/Master/GraphOptimization/paper/sbc_cars_report/texmf-var TEXMFCONFIG=/home/deveras/Master/GraphOptimization/paper/sbc_cars_report/texmf-config latexmk -pdf -g -interaction=nonstopmode main.tex
```

## Outputs

New v2 result files:

- `experiments/runs/sbc_report_v2_euclidean_hard_budget_runs.csv`
- `experiments/runs/sbc_report_v2_euclidean_hard_budget_by_instance.csv`
- `experiments/runs/sbc_report_v2_euclidean_hard_budget_summary.csv`
- `experiments/runs/sbc_report_v2_euclidean_hard_budget_pairwise_runs.csv`
- `experiments/runs/sbc_report_v2_euclidean_hard_budget_pairwise_by_instance.csv`
- `experiments/runs/sbc_report_v2_euclidean_hard_budget_pairwise_summary.csv`
- `experiments/runs/sbc_report_v2_euclidean_medium_heuristic_runs.csv`
- `experiments/runs/sbc_report_v2_euclidean_medium_heuristic_by_instance.csv`
- `experiments/runs/sbc_report_v2_euclidean_medium_heuristic_summary.csv`

New or regenerated report assets:

- `paper/sbc_cars_report/tables/exact_reference_summary.tex`
- `paper/sbc_cars_report/tables/euclidean_hard_budget_summary.tex`
- `paper/sbc_cars_report/tables/euclidean_hard_budget_pairwise.tex`
- `paper/sbc_cars_report/tables/euclidean_medium_observed.tex`
- `paper/sbc_cars_report/figures/euclidean_mean_gap_by_budget.pdf`
- `paper/sbc_cars_report/figures/euclidean_exact_match_frequency.pdf`
- `paper/sbc_cars_report/figures/euclidean_pairwise_delta_gap.pdf`
