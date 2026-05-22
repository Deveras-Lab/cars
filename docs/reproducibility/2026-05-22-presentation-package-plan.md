# Reproducibility Presentation Package Plan

Date: 2026-05-22

## Objective

Prepare a rigorous Markdown report package for presenting what this workspace
achieved, what it did not achieve, and what evidence supports each claim.

The original data and source code cannot be guaranteed. The reporting therefore
uses a reproducibility-audit framing rather than a full replication claim.

## Scientific Standard

The reports separate four evidence levels:

1. Direct source evidence: the local paper PDF, extracted paper tables, DOI
   metadata, archived CaRSLIB pages, and recovered instance archives.
2. Executed artifact evidence: local scripts, Rust/Python implementations,
   solver checks, benchmark CSVs, and test output.
3. Cross-paper evidence: state-of-art papers used to interpret model design,
   heuristic choices, and formulation risks.
4. Inference: reasoned conclusions that are not directly asserted by any single
   source and are labeled as such.

## Execution Plan

1. Inventory the local reproducibility workspace.
   - Confirm the extracted paper tables.
   - Confirm recovered instance files and checksums.
   - Summarize Python, Rust, exact-DP, GLPK, and benchmark artifacts.
2. Build a formal reproducibility report set.
   - Executive report for presentation use.
   - Technical audit report for method-level scrutiny.
   - Limitations and threats-to-validity report.
   - Artifact index linking data, code, and outputs.
   - Presentation outline.
3. Build a literature review with at least 30 papers.
   - Separate direct CaRS/TCRP literature from adjacent foundations.
   - Use DOI/Crossref metadata when available.
   - Include each paper's contribution and its relevance to this reproduction.
4. Produce a claims table.
   - Each claim gets evidence, confidence level, and limits.
   - Claims that require author confirmation are marked as unresolved.
5. Validate the workspace after report creation.
   - Run Python tests.
   - Run Rust tests.
   - Confirm Markdown files do not contain placeholder markers.
   - Commit the resulting report package.

## Deliverables

- `docs/reproducibility/reproducibility-executive-report.md`
- `docs/reproducibility/technical-audit-report.md`
- `docs/reproducibility/limitations-and-threats-to-validity.md`
- `docs/reproducibility/reproducibility-artifact-index.md`
- `docs/reproducibility/presentation-outline.md`
- `docs/literature/state-of-art-review.md`
- `docs/literature/literature-ledger.md`
- `docs/literature/claims-table.md`
- `docs/literature/search-log.md`

## Completion Criteria

The package is complete when:

- The reports distinguish reproduced, partially reproduced, and unresolved
  results.
- The literature review includes at least 30 papers and clearly labels direct
  versus adjacent relevance.
- The technical reports are traceable to local artifacts and source URLs.
- Tests pass after the reports are added.
- The final state is committed to git.
