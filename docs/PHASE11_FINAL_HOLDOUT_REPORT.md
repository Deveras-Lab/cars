# Phase 11 Final Holdout Report

Generated: 2026-07-01

## Scope and Anti-Claims

This report records the one-time execution of the locked final holdout and its
read-only analysis. It is the terminal validation step of the pre-registered
selection protocol.

- The holdout was executed exactly once under an explicit human authorization
  artifact; no configuration, metric, seed, split, or candidate was changed
  after inspecting the results (no post-hoc tuning).
- Exact-match / exact-gap statements cover only the 3 holdout instances that
  carry exact anchors.
- Synthetic euclidean instances are original local-variant evidence, not
  historical euclidean reproduction (SD-12 Path C).
- The `rvnd_vns_ils_2018_source_mapped` control remains a diagnostic negative
  under these local settings; its cost is not a claim about the original method.
- Full project-goal completion remains gated by SD-13 (exact requested PDF
  filenames); the holdout validates the selected candidate, it does not close
  the goal-completion audit.

## Verdict

The frozen Phase 9 candidate `phase9_ils_regret_i60_nonworsening` ranked **first
by mean run cost at all three budgets** on the 20 locked holdout instances. The
pre-registered selection (validation mean run cost) held on the untouched
holdout. As anticipated by the Phase 9 closeout, the candidate is **not a
uniform stochastic dominator**: at the largest budget the ALNS and GRASP
controls win the paired instance-by-instance comparison and reach exact optima
more often, while the candidate wins on mean cost by avoiding high-cost
outliers.

## Execution and Integrity

- Candidate: `phase9_ils_regret_i60_nonworsening:60:2:1:greedy:2:default:non_worsening:alns_route_block_regret`.
- Controls: the 8 frozen Phase 8 controls.
- Instances: 20 locked holdout instances (8 historical non-euclidean, 12
  synthetic euclidean variant), in raw manifest order; 3 carry exact anchors
  (`Egito9e_synth`, `Ira13e_synth`, `Mongolia13e_synth`).
- Budgets: 600 / 1200 / 2400 solution-cost calls. Runs: 30 paired seeds.
  Seed base: `20260627`. Semantic profile: `intended_corrected`. Returnable
  rule: `all`.
- Result set: `experiments/runs/phase11_final_holdout_runs.csv` — 16,200 rows
  (20 x 9 x 3 x 30), 0 errors; every instance has 810 runs; every
  (instance, budget, run) cell carries all 9 configs with paired seeds.

### Faithfulness of parallel execution

The holdout ran as 15 parallel run-index windows (`--run-offset`) of the
existing sweep engine. Because seeds use the run *value*
(`seed_base + budget_index*100000 + instance_index*1000 + run`) and each run is
seeded independently, disjoint run windows reproduce a single sequential run
exactly. This was verified against the frozen validation numbers before firing
the holdout:

- Single-invocation reconstruction reproduced frozen validation seed- and
  cost-identical: 243/243 (budget 600, run 0, 27 instances, 9 configs).
- Parallel run-window path reproduced frozen validation: 2187/2187 (runs 0-2,
  all budgets, 9 configs).

Authorization artifact
`experiments/configs/phase11_final_holdout_unlock_authorization.json` validated
(0 issues) before execution.

## Results

### Mean run cost ranking (lower is better)

| Rank | Config | 600 | 1200 | 2400 |
|---:|---|---:|---:|---:|
| — | **phase9_ils_regret_i60_nonworsening (candidate)** | **1901.66 (1)** | **1841.12 (1)** | **1680.83 (1)** |
| | phase8_ils_regret_control | 1905.73 (2) | 1849.94 (2) | 1739.55 (2) |
| | phase8_alns_lns_segment_dp | 1915.81 (3) | 1900.82 (3) | 1823.45 (3) |
| | phase8_ils_block_control | 1927.18 (4) | 1908.16 (4) | 1863.01 (4) |
| | phase8_grasp_vnd_control | 1945.25 (6) | 1927.85 (5) | 1888.99 (5) |
| | phase8_gvns_rvnd_hybrid_control | 1937.46 (5) | 1933.01 (6) | 1900.63 (6) |
| | phase8_rvnd_vns_ils_2018 | 1958.61 (7) | 1945.77 (7) | 1914.70 (7) |
| | phase8_memetic_corrected_profile_default | 2182.75 (8) | 2135.07 (8) | 2100.11 (8) |
| | phase8_rvnd_vns_ils_2018_source_mapped | 7307.41 (9) | 7277.57 (9) | 7232.27 (9) |

### Exact-match runs (over the 3 anchored instances, out of 90 runs each)

| Config | 600 | 1200 | 2400 |
|---|---:|---:|---:|
| candidate | 0 | 0 | 0 |
| phase8_alns_lns_segment_dp | 2 | 6 | 3 |
| phase8_grasp_vnd_control | 2 | 4 | 5 |
| phase8_gvns_rvnd_hybrid_control | 0 | 0 | 1 |
| phase8_rvnd_vns_ils_2018 | 0 | 0 | 3 |

The candidate never reaches the exact optimum on the anchored instances; ALNS
and GRASP do. This is the mechanism behind the "risk reducer vs peak finder"
reading below.

### Candidate vs control, paired over instances (negative delta = candidate cheaper)

Budget 600:

| Control | W/L/T | Mean delta | Sign-test p |
|---|---:|---:|---:|
| phase8_ils_regret_control | 13/2/5 | -4.07 | 0.0074 |
| phase8_alns_lns_segment_dp | 11/4/5 | -14.15 | 0.119 |
| phase8_grasp_vnd_control | 11/4/5 | -43.59 | 0.119 |
| phase8_ils_block_control | 12/3/5 | -25.52 | 0.035 |
| phase8_gvns_rvnd_hybrid_control | 15/0/5 | -35.80 | 6.1e-05 |
| phase8_rvnd_vns_ils_2018 | 14/1/5 | -56.94 | 0.00098 |
| phase8_memetic_corrected_profile_default | 19/1/0 | -281.08 | 4.0e-05 |
| phase8_rvnd_vns_ils_2018_source_mapped | 20/0/0 | -5405.75 | 1.9e-06 |

Budget 1200:

| Control | W/L/T | Mean delta | Sign-test p |
|---|---:|---:|---:|
| phase8_ils_regret_control | 12/2/6 | -8.82 | 0.013 |
| phase8_alns_lns_segment_dp | 8/10/2 | -59.70 | 0.815 |
| phase8_grasp_vnd_control | 11/7/2 | -86.73 | 0.481 |
| phase8_ils_block_control | 13/3/4 | -67.05 | 0.021 |
| phase8_gvns_rvnd_hybrid_control | 16/2/2 | -91.89 | 0.0013 |
| phase8_rvnd_vns_ils_2018 | 17/1/2 | -104.65 | 0.00015 |
| phase8_memetic_corrected_profile_default | 18/2/0 | -293.95 | 0.00040 |
| phase8_rvnd_vns_ils_2018_source_mapped | 20/0/0 | -5436.46 | 1.9e-06 |

Budget 2400:

| Control | W/L/T | Mean delta | Sign-test p |
|---|---:|---:|---:|
| phase8_ils_regret_control | 13/2/5 | -58.72 | 0.0074 |
| phase8_alns_lns_segment_dp | 6/13/1 | -142.62 | 0.167 |
| phase8_grasp_vnd_control | 8/12/0 | -208.17 | 0.503 |
| phase8_ils_block_control | 14/2/4 | -182.19 | 0.0042 |
| phase8_gvns_rvnd_hybrid_control | 15/4/1 | -219.81 | 0.019 |
| phase8_rvnd_vns_ils_2018 | 16/4/0 | -233.88 | 0.012 |
| phase8_memetic_corrected_profile_default | 17/3/0 | -419.28 | 0.0026 |
| phase8_rvnd_vns_ils_2018_source_mapped | 20/0/0 | -5551.45 | 1.9e-06 |

## Interpretation

- **Selection confirmed on the holdout.** The candidate is first by the
  declared primary metric (mean run cost) at every budget, and it beats its own
  family control `phase8_ils_regret_control` with significant paired sign tests
  at every budget (p = 0.0074 / 0.013 / 0.0074). The Cycle 9 improvement is real
  and holds out of sample.
- **Not a uniform dominator.** At budget 2400 the paired comparison inverts
  against `alns_lns_segment_dp` (6/13) and `grasp_vnd_control` (8/12), and those
  sign tests are not significant (p = 0.167, 0.503). ALNS and GRASP also reach
  exact optima where the candidate never does.
- **Risk reducer, not peak finder.** The candidate wins on mean cost by avoiding
  high-cost outliers, while ALNS and GRASP win more individual instances and hit
  the optimum more often. Reporting must present the mean-cost win together with
  these paired-win and exact-match caveats; it must not be described as
  stochastic dominance.

## Provenance

- Frozen state: commit `5bf9cc8`, tag `phase11-holdout-freeze-20260630`.
- Execution commit: `a0bfd55`.
- Authorization: `experiments/configs/phase11_final_holdout_unlock_authorization.json`.
- Raw results: `experiments/runs/phase11_final_holdout_runs.csv` (append-only evidence).
- Runner: `scripts/run_phase11_final_holdout.sh` /
  `scripts/phase11_parallel_holdout.py` (guarded by authorization + confirmation).
- Analysis: `scripts/phase11_holdout_readonly_analysis.py` (read-only).

## Limitations

- Exact anchors exist for only 3 of 20 holdout instances; exact-match evidence
  is over that subset, and broader claims rely on paired cost comparisons.
- Wilcoxon is not computed (no SciPy); paired two-sided sign tests are reported.
- Synthetic euclidean instances are variant evidence, not historical euclidean
  reproduction.
- This report does not assert full project-goal completion; SD-13 remains a
  documented completion gate.
