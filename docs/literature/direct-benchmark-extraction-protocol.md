# Direct Benchmark Extraction Protocol

Date: 2026-06-12

## Purpose

This protocol prepares a benchmark-review layer for the 21 direct CaRS/TCRP
sources in `docs/literature/literature-ledger.md`. It is a planning and
extraction guardrail, not an extracted benchmark review and not evidence that
any literature method is a baseline for the SBPO 2025 variant.

Review type: `benchmark`.

Work unit: `literature_source_rows`.

Evidence label: `diagnostic_evidence`.

## Evidence Base

- `docs/literature/literature-ledger.md`
- `docs/literature/literature-method-matrix.csv`
- `docs/literature/algorithmic-research-agenda.md`
- `docs/literature/literature-to-experiment-traceability.md`
- `docs/literature/claims-table.md`
- `experiments/protocols/direct_benchmark_extraction_v1.json`
- `docs/literature/direct-benchmark-extraction-template.csv`

No new external search was executed for this protocol. The template uses the
local ledger and method matrix only. All benchmark fields remain
`not_extracted` unless full text or an explicit local artifact supports them.

## Scope

Included sources:

- `direct_source_1` through `direct_source_21`.
- Support type: `direct_cars_tcrp_or_variant`.

Excluded sources:

- `adjacent_source_22` through `adjacent_source_38`.
- Adjacent sources remain method vocabulary or modeling context only. They must
  not be used as direct CaRS/TCRP benchmark-performance evidence.

## Priority Order

| Priority | Meaning | Sources |
| --- | --- | --- |
| P0 | Target paper and local reproduction anchor | `direct_source_21` |
| P1 | Formulation, corrected-formulation, and exact-anchor context to read before semantic changes | `direct_source_11`, `direct_source_15`, `direct_source_17` |
| P2 | Direct algorithmic comparators for the next metaheuristic cycles | `direct_source_8`, `direct_source_9`, `direct_source_10`, `direct_source_14`, `direct_source_16`, `direct_source_18`, `direct_source_19` |
| P3 | Direct CaRS variant context for future problem-variation cycles | `direct_source_6`, `direct_source_7`, `direct_source_12`, `direct_source_13` |
| P4 | Historical baseline and diversification context | `direct_source_1`, `direct_source_2`, `direct_source_3`, `direct_source_4`, `direct_source_5`, `direct_source_20` |

The priority order is operational. It does not rank scientific quality and does
not rank expected performance.

## Extraction Fields

For each source, extract only fields supported by full text or explicit local
artifacts:

- full-text status and path or unavailable reason;
- evidence location for every non-`not_extracted` field;
- benchmark instance sets and any CaRSLIB overlap;
- instance generation or conversion rules;
- baselines and comparison controls;
- objective metrics and feasibility handling;
- stopping criteria, seeds, runs, time limits, and hardware;
- solver, algorithm, package, or code-version details;
- code and data availability;
- statistical tests, confidence intervals, or absence of statistical reporting;
- exact-reference type or lower-bound source.

Missing details stay `not_extracted`. They are limitations, not negative
evidence about a paper's quality.

## Inspector

List the extraction queue:

```bash
python scripts/inspect_direct_benchmark_extraction.py --list
```

Inspect the next direct algorithmic comparator layer:

```bash
python scripts/inspect_direct_benchmark_extraction.py --priority P1
```

Inspect the target paper row in machine-readable form:

```bash
python scripts/inspect_direct_benchmark_extraction.py --source-key direct_source_21 --json
```

The inspector reports priority counts, extraction status counts,
full-text-status counts, and the number of fields that remain `not_extracted`.
It does not extract papers and does not promote any benchmark claim.

## Required Guardrails

- Do not claim a source reports a benchmark field unless a full-text or
  artifact evidence location is recorded.
- Do not treat adjacent method papers as direct CaRS/TCRP benchmark evidence.
- Do not promote any literature algorithm as a local baseline without local
  non-Euclidean exact-anchored evidence.
- Do not claim Euclidean reproduction is complete.
- Do not claim original SBPO 2025 source code or GLPK artifacts are available
  from the local workspace.

## Next Extraction Tasks

1. Extract the SBPO 2025 target paper row from `paper/extracted/paper.txt`,
   keeping original-code and GLPK-artifact availability as unavailable unless
   new evidence appears.
2. Extract the P1 formulation rows before changing parser, evaluator, exact DP,
   or Euclidean-conversion semantics.
3. Extract the P2 algorithmic comparator rows from full text before using them
   to refine ILS, GRASP/VND, hybrid, or ACO research-cycle hypotheses.
4. Extract P3 variation rows before claiming benchmark context for quota,
   prize-collecting, passenger, or other changed-semantics CaRS variants.

## Validation

Run:

```bash
PYTHONPATH=src python -m unittest tests.test_direct_benchmark_extraction
python scripts/validate_reproducibility_hygiene.py --include-csv --json
PYTHONPATH=src python -m unittest discover -s tests
```

The protocol is ready for extraction only when those checks pass and the Git
worktree records the exact changes.
