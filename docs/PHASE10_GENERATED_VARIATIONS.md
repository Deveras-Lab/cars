# Phase 10 Generated Variation Suites

Generated: 2026-06-30

## Scope and Anti-Claims

This artifact defines Phase 10 original local variation suites. It does not overwrite historical instances and does not unlock or inspect the final holdout.

- Historical `data/instances` files remain intact and are referenced only as inputs.
- Synthetic and generated rows are variant evidence, not SBPO 2025 reproduction evidence.
- Medium and large rows are heuristic/diagnostic until compatible exact anchors are created.
- The final holdout remains locked.

## Suites

| suite | manifest rows | role |
|---|---:|---|
| tiny_exact | 46 | brute-force/DP witnesses and tiny exact checks |
| small_certified | 88 | exact-small certified anchors where feasible |
| medium | 66 | scaling and heuristic diagnostics |
| large | 66 | large heuristic diagnostics only |

## Variation Axes

| axis | manifest rows |
|---|---:|
| return_set_variation | 96 |
| city_car_availability | 72 |
| asymmetric_travel | 48 |
| topology_return_cost | 48 |
| reuse_incentive | 2 |

## Exact Witnesses

- Reuse witness exact cost: `23.0`.
- Reuse witness solution cars: `[2, 1, 2, 1]`.
- Same type reused: `True`.
- Return-set relaxed exact cost: `23.0`.
- Return-set restricted exact cost: `35.0`.
- Restriction alters optimum: `True`.

## Outputs

- `data/generated/phase10_variations/phase10_variation_suite_manifest.csv`
- `data/generated/phase10_variations/phase10_exact_witnesses.json`
- `data/generated/phase10_variations/phase10_reuse_r_witness.car`
- `experiments/configs/phase10_variation_scenarios_v1.json`
- `experiments/protocols/phase10_generated_variation_suite_v1.json`

## Exact-Anchor Execution

- Exact-anchor ledger rows: `134/134` required `tiny_exact` + `small_certified` rows covered.
- Certified exact rows: `134`.
- Explicit capped/error rows: `0` with `status=error`.
- `tiny_exact`: `46/46` certified, `0` capped, total DP states `13691989`.
- `small_certified`: `88/88` certified, `0` capped, certified-row DP states `247233955`.
- Capped rows are not exact-gap anchors and must not be reported as optima.
- Exact-anchor report: `docs/PHASE10_EXACT_ANCHORS.md`.
- Exact-anchor raw ledger: `experiments/runs/phase10_exact_anchor_results.csv`.
- Exact-anchor summary: `experiments/runs/phase10_exact_anchor_summary.json`.

## Validation Evidence

- `python scripts/build_phase10_variation_suite.py --generated-on 2026-06-30`
- `python scripts/validate_phase10_variation_suite.py --json`
- `python scripts/run_phase10_exact_anchors.py --suite tiny_exact --generated-on 2026-06-30 --per-row-timeout-s 60 --force --json`
- `python scripts/run_phase10_exact_anchors.py --suite small_certified --generated-on 2026-06-30 --per-row-timeout-s 120 --json`
- `python scripts/run_phase10_exact_anchors.py --suite small_certified --retry-error-rows --max-states-override 50000000 --per-row-timeout-s 600 --generated-on 2026-06-30 --json`
- `python scripts/validate_phase10_exact_anchors.py --json`
- `python -m unittest tests.test_phase10_exact_anchors tests.test_phase10_variation_suite tests.test_exact_bruteforce tests.test_exact`

## Next Steps

- Revisit capped `small_certified` rows only with `--retry-error-rows`, a larger DP cap, or an improved exact solver.
- Use the Phase 9 selected candidate only as a non-holdout comparator; do not inspect final holdout.
- Carry the reuse/R-restriction witnesses into the Phase 11 final report as exact constructed examples.

Protocol status: `executed`.
