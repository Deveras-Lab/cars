# Phase 8 Benchmark Protocols

Date: 2026-06-27

Machine-readable protocol:

```text
experiments/protocols/phase8_benchmark_protocols_v1.json
```

## Status

Phase 8 protocol/readiness, official non-holdout execution, and the
non-holdout report/freeze snapshot are complete. No final-holdout benchmark
has been executed by this artifact.

The Phase 4 reproduction gate is already scientific-complete by the
literature true-optima anchor, corrected DP validation, Path C labels, and the
Phase 4 report. The strict 232-cell GLPK ledger remains an operational audit,
not a benchmark or reproduction blocker. Phase 7 is also locally complete:
the mandatory 2018 RVND-VNS-ILS source is identified and a source-mapped smoke
profile exists.

## Benchmark Families

The Phase 8 protocol defines six families required by `docs/GOAL_OBJECTIVE.md`:

- `reproduction`: restates the Phase 4 reproduction split. Non-euclidean rows
  are reproduced under true-optimum and paper-odd anchors; historical
  euclidean rows remain Path C non-reproducible.
- `corrected_exact`: exact corrected anchors where DP/brute force is feasible,
  literature proof for larger historical optima, and solver rows only when
  `OPTIMAL` is certified.
- `heuristics`: local memetic, GRASP/VND, ILS, RVND/VNS/ILS, and ALNS/LNS
  families under equal `solution_cost_calls` budgets.
- `sota`: literature comparison only where semantics and data class are
  compatible.
- `variants`: synthetic euclidean and other generated variation tracks, always
  labeled as variant evidence with their own references.
- `final_holdout`: locked until code, configurations, metrics, seed policy, and
  split manifest are frozen.

## Statistical Contract

The final benchmark requires at least 30 seeds per instance and identical seeds
for paired comparisons. The primary metric is mean per-instance normalized gap
AUC over time. Required reporting includes hierarchical bootstrap intervals,
paired sign/Wilcoxon tests where appropriate, Holm correction, paired effect
sizes, performance profiles, and anytime curves.

Every row must carry `semantic_profile`, `returnable_rule` when applicable,
`evidence_label`, `analysis_scope`, commit SHA, instance checksum, config
checksum, and status. GLPK `TIME_LIMIT` incumbents are never optimality
certificates.

## Readiness Manifests

The instance split manifest contains 80 rows:

- 30 `historical_noneuclidean` rows;
- 50 `synthetic_euclidean_variant` rows;
- 26 rows with compatible exact references;
- 20 `final_holdout_locked` rows.

Historical euclidean rows are excluded by SD-12 Path C. Rows without exact
references explicitly forbid exact-gap claims.

The configuration manifest contains 8 candidate configuration groups with
canonical JSON checksums. These checksums make Phase 8 runs reproducible, but
they do not unlock the final holdout.

## Non-Holdout Runner

The non-holdout execution layer is:

```text
scripts/run_phase8_nonholdout_benchmark.py
```

It reads `phase8_instance_split_manifest_v1.json` and
`phase8_config_manifest_v1.json`, selects only `train` and `validation` rows,
and refuses `final_holdout_locked` before any run plan is created. Every raw
row includes `commit_sha`, `instance_checksum`, `config_checksum`,
`semantic_profile`, `returnable_rule`, `evidence_label`, `analysis_scope`, and
`work_units_kind`.

For non-holdout evidence it writes a run plan, raw rows, by-instance summaries,
configuration summaries, and a statistics JSON. The statistics JSON includes
hierarchical bootstrap intervals where exact gaps are available, paired sign
tests with Holm correction, paired effect-size fields, performance profiles,
and anytime-curve points. The local layer records Wilcoxon status explicitly
rather than inventing a test when the dependency/assumptions are absent.

Raw run CSVs are append-only/resumable: rerunning an already-covered plan key
skips the existing raw row, and increasing the run count appends only the new
keys. Derived by-instance, summary, and statistics files are regenerated from
the combined raw rows.

The result-level validator is:

```text
scripts/validate_phase8_nonholdout_results.py
```

It validates discovered or explicitly supplied non-holdout artifact prefixes
(`*_runs.csv`, `*_by_instance.csv`, `*_summary.csv`, `*_statistics.json`). The
checks cover raw schema, duplicate run keys, train/validation-only splits,
manifest/file/config checksums, `semantic_profile=intended_corrected`,
`returnable_rule=all`, `work_units_kind=solution_cost_calls`, exact-gap
anti-claims, negative exact-gap contradictions, summary/statistics consistency,
append/resume counters, paired tests, Holm fields, performance profiles,
anytime curves, and `final_holdout` absence.

The non-holdout report/freeze layer is:

```text
scripts/build_phase8_nonholdout_report.py
scripts/validate_phase8_nonholdout_freeze.py
docs/PHASE8_NONHOLDOUT_REPORT.md
experiments/configs/phase8_nonholdout_freeze_v1.json
```

It summarizes the completed train/validation evidence, records code/config/
metric/seed checksums for a Phase 9 baseline snapshot, and keeps
`final_holdout_unlocked=false`. This is a Phase 9 readiness artifact, not
final-holdout execution approval.

Current pilot artifacts are non-holdout smoke evidence only:

```text
experiments/runs/phase8_nonholdout_pilot_heuristics_runs.csv
experiments/runs/phase8_nonholdout_pilot_heuristics_statistics.json
experiments/runs/phase8_nonholdout_pilot_variants_runs.csv
experiments/runs/phase8_nonholdout_pilot_variants_statistics.json
```

They do not replace the planned 30-seed benchmark and do not unlock the final
holdout.

Official append/resume non-holdout benchmark artifacts are now complete:

```text
experiments/runs/phase8_corrected_heuristic_benchmark_runs.csv
experiments/runs/phase8_corrected_heuristic_benchmark_statistics.json
experiments/runs/phase8_variant_benchmark_runs.csv
experiments/runs/phase8_variant_benchmark_statistics.json
```

The current official non-holdout coverage covers 30 paired seeds and all 8 candidate
configs. Heuristics cover budgets 600, 1200, and 2400 on all
twenty-two historical non-holdout instances (15,840 validated raw rows);
exact-gap fields
are populated only for the four DP-validated `n<=13` anchors
(`Mauritania10n`, `Colombia11n`, `Angola12n`, `Peru13n`). The added
`AfricaSul11n`, `Chade12n`, `Mongolia13n`, `Niger12n`, `Ira13n`,
`Arabia14n`, `BrasilRJ14n`, `Indonesia14n`, `Libia14n`, `Argelia15n`,
`Cazaquistao15n`, `Sudao15n`, `Australia16n`, `Brasil16n`, `India16n`,
`China17n`, `EUA17n`, and `Russia17n` rows are kept as heuristic
observations with exact gaps forbidden;
for `BrasilRJ14n` and `Libia14n`, valid local solutions below the transcribed
literature values were observed under the common corrected evaluator. Variants
cover budgets 600, 1200, and 2400 on all thirty-eight synthetic euclidean non-holdout
instances (27,360 validated raw rows), including the four matching small anchors plus
`Bolivia10e_synth`, `Etiopia10e_synth`, `Mali11e_synth`,
`AfricaSul11e_synth`, `Chade12e_synth`, `Niger12e_synth`,
`Arabia14e_synth`, `BrasilRJ14e_synth`, `Indonesia14e_synth`, `Libia14e_synth`,
`Mexico14e_synth`, `Sudao15e_synth`, `Argelia15e_synth`,
`Cazaquistao15e_synth`, `Congo15e_synth`, `Argentina16e_synth`,
`Australia16e_synth`, `Brasil16e_synth`, `BrasilRN16e_synth`, and
`China17e_synth`, `Canada17e_synth`, `EUA17e_synth`, `BrasilPR25e_synth`,
`BrasilMG30e_synth`, `BrasilSP32e_synth`, `BrasilCO40e_synth`,
`BrasilNO45e_synth`, `att48eA_synth`, `BrasilNE50e_synth`,
`berlin52eA_synth`, `st70eB_synth`, `eil76eB_synth`, and
`Vitoria100e_synth`, and `Belem300e_synth`. It is complete official
non-holdout evidence, not final-holdout evidence, and it does not unlock
the final holdout.
`scripts/validate_phase8_nonholdout_results.py --json` reports this explicitly
as `phase8_execution_status=complete_nonholdout_execution` with planned-vs-covered
official coverage: 43,200/43,200 raw rows covered, leaving 0 rows pending.

`scripts/validate_phase8_nonholdout_freeze.py --json` validates the generated
report/freeze snapshot as
`phase8_gate_status=nonholdout_report_freeze_validated_holdout_locked` and
`phase9_gate_status=ready_for_train_validation_improvement_cycle`.

## Holdout Lock

The final holdout is materialized only as a locked checksum split manifest:

```text
experiments/configs/phase8_instance_split_manifest_v1.json
```

The configuration checksum manifest is:

```text
experiments/configs/phase8_config_manifest_v1.json
```

These manifests do not authorize holdout execution. The holdout may be unlocked
only after:

- code is frozen;
- algorithm configurations are frozen;
- primary and secondary metrics are frozen;
- seed policy is frozen;
- the instance split manifest is created;
- the configuration checksum manifest is created;
- `scripts/validate_phase8_benchmark_protocols.py` passes;
- reproducibility hygiene passes.

Before unlock, do not run final-holdout algorithms, inspect final-holdout
performance, tune parameters from final-holdout outcomes, or add/drop instances
based on final-holdout outcomes.

## Validation

```bash
PYTHONPATH=src python scripts/validate_phase8_benchmark_protocols.py --json
PYTHONPATH=src python scripts/validate_phase8_nonholdout_results.py --json
PYTHONPATH=src python scripts/validate_phase8_nonholdout_freeze.py --json
PYTHONPATH=src python scripts/run_phase8_nonholdout_benchmark.py --dry-run --family heuristics --split train --split validation
PYTHONPATH=src python -m unittest tests.test_phase8_benchmark_protocols
PYTHONPATH=src python -m unittest tests.test_phase8_nonholdout_benchmark
PYTHONPATH=src python -m unittest tests.test_phase8_nonholdout_results
PYTHONPATH=src python -m unittest tests.test_phase8_nonholdout_freeze
PYTHONPATH=src python scripts/validate_reproducibility_hygiene.py --include-csv --json
```
