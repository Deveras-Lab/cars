# Semantic Decisions - CaRS Variant

Date: 2026-06-24

## Decision Table

| ID | Decision | Status | Rationale |
|---|---|---|---|
| SD-01 | Every executable result must carry `semantic_profile`. | Adopted | The project distinguishes historical reproduction, diagnostics, and corrected semantics. |
| SD-02 | The canonical corrected profile is `intended_corrected`. | Adopted | Matches `PROJECT_SPEC_CARS.md`: cyclic route plus maximal rental segments. |
| SD-03 | `paper_literal` is diagnostic, not a correctness oracle. | Adopted | It preserves the printed cartesian `w=a*e` logic and the missing odd-return restriction. |
| SD-04 | `paper_odd_returns` adds only the odd-return restriction to the literal profile. | Adopted | Isolates the omission identified as C2. |
| SD-05 | `paper_gamma_reversed` changes only the orientation of return fees in the literal objective. | Adopted | Isolates the `gamma`/`w` orientation ambiguity. |
| SD-06 | `paper_single_car_allowed` changes only the single-car exclusion in the literal profile. | Adopted | Isolates defect C3 without correcting other printed-model issues. |
| SD-07 | The canonical solution representation is a cyclic permutation and one car id per edge. | Adopted | This matches existing evaluator code and the specification. |
| SD-08 | Rental segments are maximal cyclic runs of equal car id. | Adopted | Prevents algorithms from defining their own cost semantics. |
| SD-09 | A single-car cycle is valid when a returnable root exists. | Adopted | It is represented as one segment rooted at an admissible city with `gamma[k][r][r]=0`. |
| SD-10 | Historical odd returns use original 1-based odd city ids. | Adopted for historical profile | The article defines odd-indexed return cities. The parser currently maps archive ids to 1-based internal ids and uses odd internal ids for `paper_odd`. |
| SD-11 | Published GLPK rows with positive gap are incumbents, not certified optima. | Adopted | No result is called optimal without solver `OPTIMAL` or independent proof. |
| SD-12 | Euclidean `EUC_2D`/`VECTOR` cost rule is not recoverable from the instance data; euclidean is a labeled non-reproducible variant. | Resolved (Path C) — see [SD12_EUCLIDEAN_RESOLUTION.md](SD12_EUCLIDEAN_RESOLUTION.md) | Exhaustive search (~90+ formulas + parametric SUB scan + non-additive forms) proves the proven true optima are unreachable by any per-node family (e.g. Angola12e 719 sits in the gap a+b=718 .. 2·max=741). Generator is authors-only (LAE 504; instances "by e-mail"). Model validated on non-euclidean (reproduces true optima AND SBPO exactly). Reopen if the authors' euclidean generator/format is obtained. |
| SD-13 | Missing exact requested PDF filenames are a documented provenance limitation, not a goal-completion blocker. | Resolved | The requested filenames `Tema11-3.pdf` and `main_revised-1.pdf` are absent, but validated local substitutes are present and in use: `paper/source/Tema11-1---87f1b3c3-7173-4d5b-9bf2-8fdfe3ec5a74.pdf`, `paper/sbc_cars_report/main_revised.pdf`, and the extracted text `paper/extracted/paper.txt` (used for model-audit and table extraction). The mismatch is a filename/provenance residual, not absence of the source content; it is recorded as a limitation and must not be treated as a completion blocker in the goal-completion audit. Reopen only if exact-named originals with verifiable provenance are later obtained. |
| SD-14 | Availability is unlimited in historical instances unless a variation explicitly changes it. | Adopted | This follows the article prose and existing parser. |
| SD-15 | Generated variations must not overwrite historical data. | Adopted | Historical files are source artifacts; variations need separate manifests/checksums. |
| SD-16 | Published table rows use `unknown_published_historical` as a source semantic label. | Adopted | The original `.mod`, preprocessing code, seeds, and solver logs are unavailable, so the published table must not be assigned to `paper_literal` or `intended_corrected` without evidence. |

## Executable Profile Names

The Python core now recognizes:

```text
intended_corrected
paper_literal
paper_odd_returns
paper_gamma_reversed
paper_single_car_allowed
```

Unknown profile names fail fast with a `ValueError`.

Published source rows in `data/published/sbpo2025_results.csv` use
`unknown_published_historical` to mark the reported table semantics as
unverified historical evidence. This is not an executable solver profile.

## Current Implementation Notes

- `CarsInstance.semantic_profile` defaults to `intended_corrected`.
- `graph_optimization.semantic_profiles` implements diagnostic helpers for the printed model.
- The canonical evaluator in `graph_optimization.cars.solution_cost` remains corrected and segment-based.
- The diagnostic paper-literal objective is separate and should not be used by heuristics as a corrected objective.

## Blocks Before Later Phases

- Add `semantic_profile` to all result rows and protocol outputs.
- Add normalized instance JSON that records original ids, return set materialization, source checksum, parser version, and profile.
- Keep old `data/processed/paper_results_*.csv` unchanged; write combined/reviewed published rows to `data/published/sbpo2025_results.csv`.
- Do not tune heuristics against final holdout results.
