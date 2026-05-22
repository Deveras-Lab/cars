# Claims Table

Date: 2026-05-22

This table maps report claims to evidence and confidence. It is designed for
scientific presentation preparation.

| Claim | Evidence | Confidence | Limits |
| --- | --- | --- | --- |
| The workspace contains the target paper PDF and extracted text. | `paper/source/`, `paper/extracted/paper.txt` | High | PDF extraction should still be visually checked before formal publication. |
| The target paper DOI is `10.59254/sbpo-2025-212586`. | Extracted paper text and DOI resolver link | High | DOI metadata does not validate benchmark values. |
| The paper benchmark tables were converted to CSV. | `data/processed/paper_results_euclidean.csv`, `data/processed/paper_results_noneuclidean.csv` | High | Potential transcription/extraction errors remain possible. |
| The paper has 58 benchmark rows in the extracted tables. | CSV row counts | High | Depends on table extraction correctness. |
| The extracted tables contain 36 zero-gap GLPK rows. | CSV gap counts: 25 Euclidean, 11 non-Euclidean | High | The paper conclusion states 37; discrepancy unresolved. |
| The original data URL is not directly available from the current page. | `literature/notes/source-ledger.md`, saved 404/CAPTCHA pages | High | Current availability can change later. |
| The benchmark archive was recovered from the Internet Archive. | `data/raw/Instancias-CaRS.zip`, source ledger, checksum | High | Archive identity is plausible but not author-checksummed. |
| All 58 paper rows have matching local instance files. | `data/processed/instance_inventory.csv` and benchmark scripts | High | Filename match does not prove exact original generation settings. |
| The local non-Euclidean model path is strongly validated. | Rust exact checks: 11/17 zero-gap matches, 6/17 nonzero-gap improvements | High for checked rows | Exact validation only covers rows up to 14 cities. |
| The local Euclidean model path is not reproduced. | Rust exact Euclidean checks: 0/17 matches, 17/17 below paper GLPK | High for checked rows | Root cause is not proven; conversion mismatch is the best current explanation. |
| A simple alternate `EUC_2D`/`VECTOR` interpretation explains the Euclidean mismatch. | `docs/reproducibility/euc2d-vector-semantics-sweep-report.md`; best broad sweep matched 1/9 rows | Not supported | More complex hidden generator/model differences remain possible. |
| The likely unresolved issue is `EUC_2D`/`VECTOR` conversion. | Non-Euclidean explicit matrices validate; Euclidean derived costs fail systematically | Medium-high | Requires original generator/source or author confirmation. |
| The paper is wrong. | None sufficient | Not supported | Current evidence also fits local conversion/data-interpretation mismatch. |
| The local implementation improves the Euclidean paper results. | Exact Euclidean values are lower | Not supported | Lower values are invalid until Euclidean conversion is resolved. |
| The local Rust implementation is useful for future audit. | Runtime and exact/benchmark outputs | High | It is independent, not original source. |
| The local reduced heuristic benchmark reproduces the full paper memetic experiment. | Reduced benchmark outputs | Low | Local settings are reduced and code is independent. |
| The local reduced heuristic benchmark provides useful audit evidence. | Comparison CSVs over all 58 rows | Medium | Secondary evidence; exact checks are stronger. |
| The literature contains an active direct CaRS/TCRP line. | 21 direct/variant papers in `literature-ledger.md` | High | Ledger is targeted, not exhaustive. |
| Formulation correctness is a recurring CaRS/TCRP theme. | Integer-programming, corrected-formulation, and efficient-formulation papers | High | Does not identify the exact target-paper issue by itself. |
| Original author artifacts are needed for full reproduction. | Missing GLPK model, source code, seeds, generator | High | Could be bypassed only if independent source evidence is found. |

## Presentation-Safe Summary Claim

> We achieved a strong partial reproduction audit: data recovery, independent
> Python/Rust implementations, exact validation of the non-Euclidean path, and a
> precise unresolved blocker in Euclidean instance interpretation.

## Claims to Avoid

- "The full paper is reproduced."
- "The paper is wrong."
- "Our Euclidean results are better."
- "The recovered archive is certainly the original archive."
- "Our memetic algorithm is equivalent to the authors' implementation."
