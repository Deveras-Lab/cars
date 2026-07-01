# Phase 11 Target-Machine Handoff

Generated: 2026-06-30

## Scope and Anti-Claims

This report is a target-machine reproducibility handoff for the Phase 11 non-holdout closeout. It is not an external-machine certification, and the final holdout remains locked.

- This handoff does not certify an external target machine.
- This handoff does not execute or inspect the final holdout.
- This handoff does not authorize final-holdout execution.
- This handoff does not prove the host-specific Python lock installs on every machine.
- This handoff does not verify historical GLPK 4.55 source tarball provenance.

## Current-Host Prerequisites

- Current-host prerequisites passed: `true`.

| prerequisite | passed | status | evidence |
|---|---:|---|---|
| `phase11_reproducibility_package` | `true` | `reproducibility_package_ready_holdout_locked` | `docs/PHASE11_REPRODUCIBILITY_PACKAGE.md`<br>`experiments/protocols/phase11_reproducibility_package_v1.json` |
| `phase11_final_technical_report` | `true` | `final_reviewed_holdout_locked` | `docs/PHASE11_FINAL_TECHNICAL_REPORT.md`<br>`experiments/protocols/phase11_final_technical_report_v1.json` |
| `phase11_environment_snapshot` | `true` | `phase11_environment_snapshot_validated_holdout_locked` | `docs/PHASE11_ENVIRONMENT_SNAPSHOT.md`<br>`experiments/protocols/phase11_environment_snapshot_v1.json` |
| `phase11_container_build_certification` | `true` | `phase11_container_build_certified_holdout_locked` | `docs/PHASE11_CONTAINER_BUILD_CERTIFICATION.md`<br>`experiments/runs/phase11_container_build_certification.json` |
| `phase11_holdout_unlock_gate` | `true` | `phase11_holdout_locked_no_unlock_authorization` | `docs/PHASE11_HOLDOUT_UNLOCK_GATE.md`<br>`experiments/protocols/phase11_holdout_unlock_gate_v1.json` |

## Target-Machine Execution

- External target-machine rerun performed: `false`.
- External target-machine certified: `false`.
- Target-machine certificate path: `experiments/runs/phase11_target_machine_certification.json`.
- Reason: This artifact is a handoff bundle, not evidence that a separate target machine has executed it.

## External Certification Contract

- Contract schema: `phase11_target_machine_certification_v1`.
- Contract artifact path: `experiments/runs/phase11_target_machine_certification.json`.
- Safe template path: `docs/templates/phase11_target_machine_certification.template.json`.
- Safe template builder: `scripts/build_phase11_future_artifact_templates.py`.
- Future artifact validator: `scripts/validate_phase11_target_machine_certification_artifact.py`.
- Future validation command: `python scripts/validate_phase11_target_machine_certification_artifact.py --artifact experiments/runs/phase11_target_machine_certification.json --json`.
- Template validation expected status: `not_ready` until placeholders are replaced and `template_only` is removed.
- This handoff records the contract only; it does not create or validate an external certificate.
- Required fields: `schema_version`, `certificate_id`, `certified_by`, `certified_on_utc`, `target_machine_label`, `target_machine_os`, `target_machine_cpu`, `repository_commit`, `phase11_handoff_protocol_path`, `phase11_handoff_protocol_sha256`, `phase11_reproduction_manifest_path`, `phase11_reproduction_manifest_sha256`, `all_phase11_commands_reran`, `all_phase11_validators_passed`, `final_holdout_unlocked`, `external_target_machine_certified`, `notes`.
- Required true fields: `all_phase11_commands_reran`, `all_phase11_validators_passed`, `external_target_machine_certified`.
- Required false fields: `final_holdout_unlocked`.

## Target-Machine Commands

- `python scripts/build_phase11_environment_snapshot.py --generated-on 2026-06-30`
- `python scripts/build_phase11_container_certification.py --generated-on 2026-06-30 --tag graphopt-phase11-repro:phase11-20260630`
- `python scripts/build_phase11_holdout_unlock_gate.py --generated-on 2026-06-30`
- `python scripts/build_phase11_target_machine_handoff.py --generated-on 2026-06-30`
- `python scripts/reproduce_phase11_outputs.py --generated-on 2026-06-30`
- `python scripts/validate_phase11_reproduction_manifest.py --json`
- `python scripts/validate_phase11_target_machine_handoff.py --json`
- `python scripts/validate_phase11_closeout_audit.py --json`
- `python scripts/validate_reproducibility_hygiene.py --include-csv --json`

## Reproduction Runner Plan

- Runner command count: `18`.
- Runner labels: `build_reproducibility_package, build_final_report, build_environment_snapshot, prevalidate_container_certification, build_holdout_unlock_gate, build_target_machine_handoff, build_future_artifact_templates, validate_holdout_authorization_template_negative_control, validate_target_machine_certification_template_negative_control, build_closeout_audit, validate_reproducibility_package, validate_final_report, validate_environment_snapshot, validate_container_certification, validate_holdout_unlock_gate, validate_target_machine_handoff, validate_closeout_audit, validate_hygiene`.

## Holdout Lock

- Final holdout remains locked.
- Final-holdout execution allowed: `false`.
- Final-holdout performance inspection allowed: `false`.
- This handoff cannot unlock the final holdout.

## Handoff Status

Handoff status: `phase11_target_machine_handoff_ready_holdout_locked`.
Overall goal complete: `false`.
Reason: This artifact validates the target-machine handoff only. It does not prove an external target machine has rerun the package, and it does not authorize final-holdout execution.
