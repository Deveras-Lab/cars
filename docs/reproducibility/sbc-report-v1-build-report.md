# SBC Report v1 Build Report

Date: 2026-06-13

## Scope

This build report records the article package in
`paper/sbc_cars_report/`. The article is a technical report for the original
local CaRS benchmark inspired by SBPO 2025. It is not a rerun of the original
GLPK environment and it does not resolve the Euclidean `EUC_2D`/`VECTOR`
semantics.

Machine-readable protocol:

`experiments/protocols/sbc_report_v1.json`

Revision note, 2026-06-13:

- the related-work section was restored with CaRS/TCRP, TSP, GRASP, ILS,
  VNS/VND, memetic-computation, and formulation references already present in
  the local BibTeX file;
- the article text was expanded with a formal semantic model for the local
  CaRS variant, including sets, parameters, objective, feasibility constraints,
  and the relation between the base variant and modeled variations;
- the GRASP+VND, ILS, local-search, and memetic-comparator descriptions were
  expanded with implementation-level details tied to the workspace code;
- seven in-text pseudocode blocks were added, covering exact DP, fixed-route
  segment DP, GRASP+VND, configurable ILS variants, first-improvement local
  search, the local memetic comparator, and the variation-evaluation protocol;
- bibliography metadata was expanded and corrected for GRASP, ILS, VNS,
  CaRS/TCRP formulations, and CaRS/TCRP ILS context;
- the rebuilt `paper/sbc_cars_report/main.pdf` has 16 A4 pages.

## Template Provenance

The SBC template ZIP was downloaded from:

`https://www.sbc.org.br/wp-content/uploads/2024/07/modelosparapublicaodeartigos.zip`

The downloaded archive is preserved at:

`paper/sbc_cars_report/template/modelosparapublicaodeartigos.zip`

SHA-256:

`2c4524a43fa1a6cc20b2f444448bb74ba42a3d33d56e9c8a4aba4654fdc6731a`

The report uses the official LaTeX files copied from the archive:

- `paper/sbc_cars_report/sbc-template.sty`
- `paper/sbc_cars_report/sbc.bst`

Template extraction details are recorded in:

`paper/sbc_cars_report/template/PROVENANCE.md`

## Executed Benchmark

The report tables and figures use a hard-budget suite with:

- 17 exact-known non-Euclidean instances up to 14 cities;
- 5 configurations;
- 3 budgets: 600, 1200, and 2400 `solution_cost_calls`;
- 30 seeds per instance, configuration, and budget;
- 7,650 raw hard-budget rows;
- 9,180 paired-comparison rows;
- zero over-budget rows.

Main hard-budget result:

- `ils_p2_block_default` has the lowest mean exact gap at all three budgets:
  5.71% at 600, 3.82% at 1200, and 2.93% at 2400.
- `ils_candidate_route_block_regret` often increases exact-match frequency,
  but it does not reduce mean gap relative to `ils_p2_block_default`.
- `grasp_rcl2_lsp1` improves with larger budget, but remains behind
  `ils_p2_block_default` by mean gap in this protocol.
- `memetic_p50_lp1` is a local comparator and is not the unavailable SBPO
  implementation.

Local-search confirmation included in the report:

- `two_opt_segment_reopt` improves the deterministic 2-opt route control in
  17 of 17 instances;
- the mean exact gap drops from 199.11% to 53.27%;
- the result is isolated local-search evidence and does not promote the move
  as a default component inside every metaheuristic.

## Commands

Hard-budget suite:

```bash
PYTHONPATH=src python scripts/run_hard_budget_sweep.py --runs 30 --budget 600 --budget 1200 --budget 2400 --seed-base 20260612 --max-cities 14 --protocol-label sbc_report_v1_hard_budget --evidence-label new_heuristic_result --analysis-scope sbc_report_v1_hard_budget --budget-note hard_solution_cost_call_sbc_report_v1 --exact-source experiments/runs/rust_exact_noneuclidean_upto14.csv --grasp-config grasp_rcl2_lsp1:100:2:1 --ils-config ils_p2_block_default:100:2:1:greedy:2:default:improvement:block_reinsert --ils-config ils_gvns_route_segment_order:100:2:1:greedy:2:route_segment_order:improvement:block_reinsert --ils-config ils_candidate_route_block_regret:100:2:1:greedy:2:default:improvement:alns_route_block_regret --memetic-config memetic_p50_lp1:50:100:1 --output experiments/runs/sbc_report_v1_hard_budget_runs.csv --instance-output experiments/runs/sbc_report_v1_hard_budget_by_instance.csv --summary-output experiments/runs/sbc_report_v1_hard_budget_summary.csv
```

Pairwise analysis:

```bash
PYTHONPATH=src python scripts/analyze_config_pairwise.py --input experiments/runs/sbc_report_v1_hard_budget_runs.csv --pair grasp_vs_ils_block:grasp_vnd:grasp_rcl2_lsp1:ils:ils_p2_block_default --pair gvns_order_vs_ils_block:ils:ils_gvns_route_segment_order:ils:ils_p2_block_default --pair route_block_regret_vs_ils_block:ils:ils_candidate_route_block_regret:ils:ils_p2_block_default --pair memetic_vs_ils_block:memetic:memetic_p50_lp1:ils:ils_p2_block_default --pair gvns_order_vs_grasp:ils:ils_gvns_route_segment_order:grasp_vnd:grasp_rcl2_lsp1 --pair route_block_regret_vs_grasp:ils:ils_candidate_route_block_regret:grasp_vnd:grasp_rcl2_lsp1 --protocol-label sbc_report_v1_hard_budget_pairwise --evidence-label new_heuristic_result --analysis-scope sbc_report_v1_hard_budget_pairwise --output experiments/runs/sbc_report_v1_hard_budget_pairwise_runs.csv --instance-output experiments/runs/sbc_report_v1_hard_budget_pairwise_by_instance.csv --summary-output experiments/runs/sbc_report_v1_hard_budget_pairwise_summary.csv
```

Class behavior table:

```bash
PYTHONPATH=src python scripts/analyze_instance_class_behavior.py --input experiments/runs/sbc_report_v1_hard_budget_runs.csv --output experiments/runs/sbc_report_v1_hard_budget_instance_class_behavior.csv --protocol-label sbc_report_v1_hard_budget_class_behavior_b1200 --max-evaluations 1200
```

Local-search confirmation:

```bash
PYTHONPATH=src python scripts/run_local_search_ablation.py --instances data/instances/noneuclidean/Mauritania10n.car data/instances/noneuclidean/Colombia11n.car data/instances/noneuclidean/Angola12n.car data/instances/noneuclidean/Peru13n.car data/instances/noneuclidean/Libia14n.car data/instances/noneuclidean/BrasilRJ14n.car data/instances/noneuclidean/Bolivia10n.car data/instances/noneuclidean/AfricaSul11n.car data/instances/noneuclidean/Niger12n.car data/instances/noneuclidean/Mongolia13n.car data/instances/noneuclidean/Indonesia14n.car data/instances/noneuclidean/Etiopia10n.car data/instances/noneuclidean/Mali11n.car data/instances/noneuclidean/Chade12n.car data/instances/noneuclidean/Ira13n.car data/instances/noneuclidean/Mexico14n.car data/instances/noneuclidean/Arabia14n.car --passes 2 --max-evaluations 600 --protocol-label sbc_report_v1_local_search --evidence-label diagnostic_evidence --analysis-scope sbc_report_v1_local_search --budget-note hard_solution_cost_call_sbc_report_v1_local_search --run 0 --seed 20260612 --config local_search_no_new_move_control --config two_opt_segment_reopt --output experiments/runs/sbc_report_v1_local_search_runs.csv --instance-output experiments/runs/sbc_report_v1_local_search_by_instance.csv --summary-output experiments/runs/sbc_report_v1_local_search_summary.csv
```

Report assets:

```bash
MPLCONFIGDIR=/tmp/cars_sbc_report_mplconfig paper/sbc_cars_report/.venv/bin/python scripts/build_sbc_report_assets.py
```

PDF build command:

```bash
cd paper/sbc_cars_report && TEXMFHOME=/home/deveras/Master/GraphOptimization/paper/sbc_cars_report/texmf TEXMFVAR=/home/deveras/Master/GraphOptimization/paper/sbc_cars_report/texmf-var TEXMFCONFIG=/home/deveras/Master/GraphOptimization/paper/sbc_cars_report/texmf-config latexmk -pdf -g -interaction=nonstopmode main.tex
```

## Outputs

Core result files:

- `experiments/runs/sbc_report_v1_hard_budget_runs.csv`
- `experiments/runs/sbc_report_v1_hard_budget_by_instance.csv`
- `experiments/runs/sbc_report_v1_hard_budget_summary.csv`
- `experiments/runs/sbc_report_v1_hard_budget_pairwise_runs.csv`
- `experiments/runs/sbc_report_v1_hard_budget_pairwise_by_instance.csv`
- `experiments/runs/sbc_report_v1_hard_budget_pairwise_summary.csv`
- `experiments/runs/sbc_report_v1_hard_budget_instance_class_behavior.csv`
- `experiments/runs/sbc_report_v1_local_search_runs.csv`
- `experiments/runs/sbc_report_v1_local_search_by_instance.csv`
- `experiments/runs/sbc_report_v1_local_search_summary.csv`
- `experiments/runs/sbc_report_v1_local_search_pairwise_runs.csv`
- `experiments/runs/sbc_report_v1_local_search_pairwise_by_instance.csv`
- `experiments/runs/sbc_report_v1_local_search_pairwise_summary.csv`

Article source and generated assets:

- `paper/sbc_cars_report/main.tex`
- `paper/sbc_cars_report/main.pdf`
- `paper/sbc_cars_report/references.bib`
- `paper/sbc_cars_report/tables/*.tex`
- `paper/sbc_cars_report/figures/*.pdf`

## Local TeX Bootstrap

The host TeX installation had `texlive-basic`, `texlive-bin`, and
`texlive-binextra`, but it was missing the LaTeX base format and several
packages required by the SBC template. The PDF was built with a temporary
user-mode TeX tree under `paper/sbc_cars_report/texmf/`; that tree is ignored
by Git and is not part of the committed artifact.

Equivalent bootstrap commands:

```bash
tlmgr init-usertree --usertree paper/sbc_cars_report/texmf
tlmgr --usermode --verify-repo=none --usertree paper/sbc_cars_report/texmf --repository https://ctan.math.illinois.edu/systems/texlive/tlnet install latex latex-fonts l3kernel l3packages geometry caption graphics graphics-cfg graphics-def url amsmath babel babel-portuges l3backend psnfss courier helvetic etoolbox epstopdf-pkg grfext kvoptions kvsetkeys kvdefinekeys ltxcmds pdftexcmds
TEXMFHOME=/home/deveras/Master/GraphOptimization/paper/sbc_cars_report/texmf TEXMFVAR=/home/deveras/Master/GraphOptimization/paper/sbc_cars_report/texmf-var TEXMFCONFIG=/home/deveras/Master/GraphOptimization/paper/sbc_cars_report/texmf-config pdftex -ini -etex -jobname=pdflatex -progname=pdflatex -interaction=nonstopmode latex.ltx
```

## Conclusion Boundary

This article package supports the statement that the workspace has achieved
substantial, executable progress on the three future-work directions from the
SBPO 2025 paper: alternative metaheuristics, adapted local searches, and CaRS
variations. The safer conclusion is that these directions were addressed in a
new reproducible benchmark platform. They are not exhausted, and the Euclidean
track remains diagnostic until primary evidence about the original instance
semantics is available.
