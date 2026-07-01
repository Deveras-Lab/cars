# Phase 11 Environment Snapshot

Generated: 2026-06-30

## Scope and Anti-Claims

This report records a current-host environment snapshot for Phase 11 reproduction. The final holdout remains locked, unexecuted, and uninspected.

- This environment snapshot does not execute or inspect the final holdout.
- This environment snapshot is not final-holdout execution approval.
- This environment snapshot does not verify the historical GLPK 4.55 source tarball hash.
- This environment snapshot does not prove that the host-specific Python lock installs on every machine.

## Interpreter, OS, and CPU Fingerprint

| field | value |
|---|---|
| Python executable | `/usr/bin/python` |
| Python implementation | `CPython` |
| Python version | `Python 3.14.5` |
| Platform | `Linux-6.18.36-1-lts-x86_64-with-glibc2.43` |
| Machine | `x86_64` |
| CPU model | `Intel(R) Core(TM) 7 240H` |
| CPU count | `16` |
| CPU fingerprint SHA-256 | `48907d20c6f39dbbded524a8f23e12f66651a7a66ff1521e86c33df6d40f0717` |

## Tool Versions

| tool | available | version output |
|---|---:|---|
| `pip` | `true` | `pip 26.1.2 from /usr/lib/python3.14/site-packages/pip (python 3.14)` |
| `glpsol` | `true` | `GLPSOL--GLPK LP/MIP Solver 5.0` |
| `rustc` | `true` | `rustc 1.93.1 (01f6ddf75 2026-02-11)` |
| `cargo` | `true` | `cargo 1.93.1 (083ac5135 2025-12-15)` |
| `docker` | `true` | `Docker version 29.5.2, build 79eb04c7d8` |

## Python Lock Snapshot

- Lockfile: `requirements-phase11-lock.txt`.
- Package lines: `83`.
- Non-portable host-specific entries: `1`.
- Lockfile SHA-256: `d79599381828cecdd09b625136943d112089d1bda3a5fc81f529873713f81f9f`.

## Container Artifacts

- Phase 11 container spec: `containers/phase11-reproducibility/Dockerfile`.
- Legacy GLPK 4.55 container spec: `containers/glpk-4.55/Dockerfile`.
- Container build validated by this snapshot: `false`.
- Historical GLPK tarball SHA verified by this snapshot: `false`.

## Holdout Lock

- Final-holdout execution allowed: `false`.
- Final-holdout performance inspection allowed: `false`.
- This snapshot cannot unlock the final holdout.

## Validation Commands

- `python scripts/build_phase11_environment_snapshot.py --generated-on 2026-06-30`
- `python scripts/validate_phase11_environment_snapshot.py --json`
- `python scripts/validate_reproducibility_hygiene.py --include-csv --json`

Environment status: `phase11_environment_snapshot_validated_holdout_locked`.
