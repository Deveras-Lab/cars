# Phase 10 Exact Anchors

Generated: 2026-06-30

## Scope and Anti-Claims

This report records exact-DP anchors for selected Phase 10 generated-variation rows. It is not SBPO reproduction evidence, and the final holdout remains locked.

- Historical `data/instances` files are read-only inputs.
- Generated-variation exact costs are local variant evidence.
- Rows with `status=error` are capped or failed attempts, not certified exact anchors.
- Final-holdout execution and performance inspection are not allowed by this protocol.

## Execution Scope

- Execution suites: `small_certified, tiny_exact`.
- Complete suites: `small_certified, tiny_exact`.
- Last selected manifest rows: `1`.
- Required rows for execution suites: `134`.
- Covered required rows: `134`.
- Small-certified status: `exact_anchors_complete`.

## Result Counts

- Raw rows: `134`.
- OK rows: `134`.
- Error rows: `0`.
- Missing rows: `0`.
- Total DP states: `260925944`.

## Suite Counts

| suite | rows |
|---|---:|
| small_certified | 88 |
| tiny_exact | 46 |

## Axis Counts

| axis | rows |
|---|---:|
| asymmetric_travel | 24 |
| city_car_availability | 36 |
| return_set_variation | 48 |
| reuse_incentive | 2 |
| topology_return_cost | 24 |

## Exact Anchor Outputs

- Raw CSV: `experiments/runs/phase10_exact_anchor_results.csv`
- Summary JSON: `experiments/runs/phase10_exact_anchor_summary.json`
- Protocol: `experiments/protocols/phase10_exact_anchor_execution_v1.json`

## Validation Evidence

- `python scripts/run_phase10_exact_anchors.py --suite tiny_exact --generated-on 2026-06-30 --per-row-timeout-s 60 --force --json`
- `python scripts/run_phase10_exact_anchors.py --suite small_certified --generated-on 2026-06-30 --per-row-timeout-s 120 --json`
- `python scripts/run_phase10_exact_anchors.py --suite small_certified --retry-error-rows --max-states-override 50000000 --per-row-timeout-s 600 --generated-on 2026-06-30 --json`
- `python scripts/validate_phase10_exact_anchors.py --json`

## Remaining Work

- No capped/error rows remain in the `tiny_exact` or `small_certified` exact-anchor suites.
- Keep `medium` and `large` rows diagnostic until compatible exact anchors are created.
- Keep the final holdout locked until a separate unlock gate exists.

Phase 10 exact-anchor status: `tiny_and_small_exact_anchors_complete`.
