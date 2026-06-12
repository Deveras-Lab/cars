# CaRS Original Benchmark Framing

Date: 2026-06-12

Evidence label: `diagnostic_evidence`

## Decision

The active project should be treated as an original CaRS benchmark and research
platform inspired by the SBPO 2025 CaRS paper, not as a full reproduction of the
original computational environment.

The prior-paper artifacts remain important references:

- they define the motivating CaRS variant and terminology;
- they provide extracted benchmark tables used as comparison anchors;
- they motivated the recovered CaRSLIB instance archive and the first local
  parser/evaluator audits;
- they help identify what local results are compatible with the earlier
  reported behavior.

They do not establish identity between this workspace and the original paper
environment.

## Non-Equivalence Sources

The active benchmark is local and original because:

- the original GLPK model files and preprocessing scripts are unavailable;
- the locally installed solver is GNU GLPK 5.0, not a verified copy of the
  original solver environment;
- the original Euclidean `EUC_2D`/`VECTOR` conversion or generation formula is
  not known;
- local Euclidean exact costs can fall below the paper's reported GLPK and
  memetic values, so those rows cannot be interpreted as same-instance
  improvements;
- new metaheuristics, local-search moves, and CaRS variations are workspace
  contributions with their own protocols, seeds, budgets, and result files.

## Track Roles

| Track | Role in the local benchmark | Allowed claim | Forbidden claim |
| --- | --- | --- | --- |
| Non-Euclidean explicit-matrix instances | Primary compatibility and validation anchor | Local parser/evaluator/exact-DP behavior is strongly checked on exact-known subsets. | Full identity with all original experiments. |
| Euclidean `EUC_2D`/`VECTOR` instances | Diagnostic or local-semantics benchmark only | Local algorithms can be studied under the documented local conversion. | Successful reproduction of the paper's Euclidean table. |
| Local GLPK and exact DP checks | Internal baselines and consistency checks | They support local benchmark validation when commands and versions are recorded. | They are the unavailable original GLPK model or environment. |
| New heuristic and variation experiments | Original research contributions | They can be compared against local exact and heuristic controls under fixed protocols. | They reproduce the SBPO 2025 implementation unless primary-source evidence proves it. |

## Reporting Rules

Use this framing in new reports:

- say "original CaRS benchmark inspired by SBPO 2025" for active experiments;
- preserve historical reproduction reports as audit evidence, not as a global
  equivalence claim;
- treat non-Euclidean exact-known results as the strongest validation anchor;
- label Euclidean results as diagnostic or local-semantics results until primary
  evidence for the original conversion exists;
- report the local solver version and command whenever GLPK is mentioned;
- compare new algorithms against the current local baselines, not against an
  implied unavailable original implementation;
- use `validated_compatibility` for new local benchmark anchors;
- keep `paper_claim`, `diagnostic_evidence`, legacy `validated_reproduction`,
  `new_heuristic_result`, and `new_variant_*` labels explicit when interpreting
  older artifacts.

## Practical Interpretation

The project can still cite and discuss the SBPO 2025 paper as the main
motivation and reference point. The safer scientific claim is that this
workspace now defines a traceable benchmark family for the studied CaRS variant
and related variations, with partial compatibility evidence against the earlier
paper on non-Euclidean explicit-matrix cases.
