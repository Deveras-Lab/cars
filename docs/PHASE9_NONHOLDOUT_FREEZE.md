# Phase 9 Non-Holdout Freeze

Generated: 2026-06-29

## Scope and Anti-Claims

This freeze records the Phase 9 selected non-holdout candidate after validation closeout. The final holdout remains locked, unexecuted, and uninspected.

- Non-holdout validation selection evidence only.
- Final holdout remains locked, unexecuted, and uninspected.
- This freeze does not authorize final-holdout execution or performance inspection.
- The selected candidate is not a uniform stochastic dominator.
- ALNS and GRASP exact-match advantages at longer budgets must be reported as caveats.
- Synthetic euclidean rows are variant evidence, not historical euclidean reproduction.
- Exact gaps are limited to compatible exact-reference rows.
- No final top-2 or final-holdout performance claim is made by this artifact.

## Selected Candidate

- Label: `phase9_ils_regret_i60_nonworsening`.
- Algorithm: `ils`.
- Config: `phase9_ils_regret_i60_nonworsening:60:2:1:greedy:2:default:non_worsening:alns_route_block_regret`.
- Parameter signature: `max_evaluations=600;iterations=60;perturbation_strength=2;local_search_passes=1;initialization=greedy;rcl_size=2;neighborhood_profile=default;acceptance=non_worsening;perturbation_profile=alns_route_block_regret;local_search_order_policy=fixed_vnd_order`.
- Config SHA-256: `75a42da2ba855fdaab90cd2d69a71c5c0603d467dc0f7d162cd55cd2e41912e1`.
- Selection metric: `validation mean run cost`.

## Validation Mean-Cost Ranking

| budget | selected rank | selected mean cost | next best config | next best mean cost |
|---:|---:|---:|---|---:|
| 600 | 1 | 3497.377 | `phase8_ils_regret_control` | 3508.579 |
| 1200 | 1 | 3178.273 | `phase8_ils_regret_control` | 3206.788 |
| 2400 | 1 | 3111.101 | `phase8_ils_regret_control` | 3162.383 |

## Pairwise Caveats

- At budget 1200, `phase8_alns_lns_segment_dp` wins more paired runs (421 vs 360) despite the candidate's lower mean cost delta (-266.823).
- At budget 1200, `phase8_alns_lns_segment_dp` has more exact-match runs (50 vs 31).
- At budget 1200, `phase8_grasp_vnd_control` has more exact-match runs (38 vs 31).
- At budget 1200, `phase8_ils_regret_control` has more exact-match runs (33 vs 31).
- At budget 2400, `phase8_alns_lns_segment_dp` wins more paired runs (477 vs 296) despite the candidate's lower mean cost delta (-259.812).
- At budget 2400, `phase8_alns_lns_segment_dp` has more exact-match runs (87 vs 37).
- At budget 2400, `phase8_grasp_vnd_control` wins more paired runs (408 vs 367) despite the candidate's lower mean cost delta (-617.777).
- At budget 2400, `phase8_grasp_vnd_control` has more exact-match runs (85 vs 37).
- At budget 2400, `phase8_ils_regret_control` has more exact-match runs (38 vs 37).

These caveats are part of the freeze. The selected candidate wins the primary mean-cost rule, but the report must not describe it as a uniform stochastic dominator.

## Freeze Snapshot

- Freeze status: `phase9_selected_candidate_frozen_holdout_locked`.
- Phase 10 gate status: `ready_for_generated_instances_and_variations`.
- Phase 11 gate status: `ready_for_reproducibility_and_final_report_preparation`.
- Final-holdout gate status: `locked_requires_separate_unlock_after_code_config_metric_seed_freeze`.
- Validation instances: `27`.
- Frozen controls: `8`.
- Budgets: `[600, 1200, 2400]`.
- Raw validation rows: `21870`.
- Pairwise rows: `19440`.
- Git HEAD: `554ba09bfd3304957b9065a2dbceff6b4f1f06f0`.
- Worktree dirty at snapshot time: `True`.

## Next Gates

- Phase 10 may proceed with generated instances and variations using versioned manifests.
- Phase 11 may prepare reproducibility packaging and the final report with the Phase 9 caveats intact.
- Final holdout execution still requires a separate explicit unlock artifact after code, config, metric, seed, and split freeze.

## Validation Evidence

- `python scripts/build_phase9_nonholdout_freeze.py --generated-on 2026-06-29`: wrote the freeze JSON and report.
- `python scripts/validate_phase9_nonholdout_freeze.py --json`: status `ok`, selected candidate
  `phase9_ils_regret_i60_nonworsening`, final_holdout_unlocked `false`.
- `python scripts/validate_phase9_readiness.py --json`: status `ok`, final_holdout_unlocked `false`.
- `python scripts/validate_reproducibility_hygiene.py --include-csv --json`: status `ok`, error_count `0`.
- `python -m unittest tests.test_phase9_nonholdout_freeze tests.test_phase9_readiness`: 9 tests passed.

## Limitations

- This freeze uses validation mean run cost as declared in the closeout protocol, not final-holdout performance.
- Exact-match counts favor ALNS and GRASP on some longer-budget diagnostics; these are secondary metrics but must be preserved in the final report.
- Synthetic euclidean evidence is a generated variant track and is not evidence for the lost historical euclidean cost matrices.
- The worktree is dirty; a clean commit or tag remains required before any future final-holdout unlock.
