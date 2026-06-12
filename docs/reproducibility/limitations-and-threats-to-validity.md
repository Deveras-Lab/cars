# Limitations and Threats to Validity

Date: 2026-05-22

## Purpose

This report lists what can bias, weaken, or invalidate conclusions from the
local CaRS benchmark workspace. It is intentionally conservative: the goal is to
support a scientifically defensible presentation, not to overstate success.

## Main Limitation

The original experimental environment is not fully recoverable from public
sources.

Missing artifacts:

- Original GLPK model files.
- Original C++ memetic implementation.
- Original random seeds.
- Original Euclidean instance generator or `EUC_2D`/`VECTOR` conversion code.
- Raw solver logs.
- Raw per-run heuristic logs.

Because of this, the historical reproduction trail is an independent audit, not
a source-level replication. Active algorithmic work should be framed as an
original local benchmark inspired by SBPO 2025.

## Data Threats

### Archived Data

The instance archive was recovered from the Internet Archive rather than from a
currently maintained project page. The SHA256 checksum has been recorded, but
there is no independent author-provided checksum.

Impact:

- The archive is plausible and covers all 58 paper rows.
- It cannot prove that the exact files are the same files used by the SBPO 2025
  paper unless the authors confirm it.

Mitigation:

- Keep the archive and checksum in the repo.
- Report the Internet Archive URL explicitly.
- Avoid claiming "original data recovered with certainty."

### Euclidean Conversion

The main historical comparability limit is the Euclidean `EUC_2D`/`VECTOR`
interpretation.

Impact:

- Euclidean local objective values are systematically below the paper values on
  checked small instances.
- Euclidean benchmark comparisons cannot be used as evidence of paper-equivalent
  reproduction.
- This does not block local-semantics Euclidean experiments when they are
  explicitly labeled as original-benchmark diagnostics.

Mitigation:

- Exclude Euclidean rows from paper-equivalence claims.
- Present Euclidean rows as a precisely isolated historical-comparability
  limitation.
- Seek author/source-code confirmation.

### Paper Table Extraction

The paper text was extracted from PDF. CSV tables were derived from that
extraction.

Impact:

- Numeric transcription errors are possible.
- The internal discrepancy between 36 extracted zero-gap rows and the paper's
  conclusion statement of 37 exact GLPK solutions needs confirmation.

Mitigation:

- Keep the extracted text and CSVs traceable.
- Compare table entries against the PDF visually before publication if this is
  used in a formal presentation.

## Implementation Threats

### Independent Implementations

The Python and Rust code are independent implementations. They were not derived
from the authors' source code.

Impact:

- Agreement with paper values is meaningful evidence.
- Disagreement can be caused by local implementation errors, missing model
  details, data mismatch, or paper/reporting issues.

Mitigation:

- Prefer exact checks over heuristic comparisons.
- Use non-Euclidean rows as a control because they avoid Euclidean conversion.
- Keep tests and CSV outputs in the artifact index.

### Exact Solver Scope

The Rust exact dynamic-programming solver is practical only on small instances.
The completed exact audit reaches 14 cities, not the largest benchmark rows.

Impact:

- Exact conclusions are strongest for small rows.
- Larger rows remain evaluated only by heuristic comparison.

Mitigation:

- Label exact coverage clearly.
- Use the Rust code as the base for future pruning/branch-and-bound work if
  larger exact validation is needed.

### Heuristic Parameter Mismatch

The local reduced benchmark used:

- 30 runs.
- Population 50.
- 10 iterations.

The paper reports:

- 30 runs.
- Population 150.
- 100 iterations.

Impact:

- The reduced benchmark is not a full heuristic reproduction.
- Runtime and quality should not be compared directly to the paper's full
  settings.

Mitigation:

- Present the reduced benchmark as an audit run, not the paper's full
  experiment.
- Use exact checks as the primary evidence.

### Randomness

The heuristic runs are stochastic.

Impact:

- A single reduced run may not characterize the implementation's full
  distribution.

Mitigation:

- Preserve output CSVs.
- Add fixed-seed benchmark modes in future work if formal statistical
  comparison is required.

## Literature Review Threats

The literature review includes direct CaRS/TCRP papers and adjacent foundations.
Adjacent papers are necessary for context, but they should not be presented as
papers that directly solve the exact SBPO 2025 variant.

Impact:

- Counting adjacent papers as direct CaRS evidence would overstate the depth of
  variant-specific literature.

Mitigation:

- The literature ledger labels each paper as direct, variant, formulation, or
  adjacent/foundational.
- The state-of-art report explicitly separates direct CaRS claims from broader
  method context.

## Claims That Are Safe

Safe claims:

- The recovered archive contains matching filenames for all 58 paper benchmark
  rows.
- The local Rust exact solver matches all checked non-Euclidean zero-gap paper
  rows up to 14 cities.
- The local Rust exact solver improves six checked non-Euclidean rows where the
  paper GLPK table reports nonzero gaps.
- The current Euclidean interpretation is not reproduced.
- The local work provides a partial reproducibility audit and a clear list of
  missing primary artifacts.

Unsafe claims:

- "The full paper was reproduced."
- "The paper is wrong."
- "The original data was recovered with certainty."
- "The local memetic algorithm is equivalent to the authors' algorithm."
- "Euclidean rows show better solutions than the paper."

The last statement is unsafe because the exact Euclidean mismatch points to a
data/interpretation problem, not a valid improvement.
