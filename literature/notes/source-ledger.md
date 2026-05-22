# Source Ledger

## Primary Local Sources

- `paper/source/Tema11-1---87f1b3c3-7173-4d5b-9bf2-8fdfe3ec5a74.pdf`
  - Local PDF for the SBPO 2025 paper.
  - DOI shown in the extracted text: `10.59254/sbpo-2025-212586`.
- `paper/extracted/paper.txt`
  - OCR/text extraction from the PDF.
  - Used to create theory notes and benchmark CSVs.

## Web Sources Checked

- Public paper page:
  - `https://proceedings.science/sbpo-2025/papers/mathematical-model-and-memetic-algorithm-for-a-variant-of-the-clerk-problem?lang=en`
  - Confirms title/abstract-level metadata and DOI.
- DOI:
  - `https://doi.org/10.59254/sbpo-2025-212586`
- Paper-stated data URL:
  - `http://www.dimap.ufrn.br/lae/en/projects/CaRS.php`
- Internet Archive capture of old LAE/DIMAp data page:
  - `https://web.archive.org/web/20220305013803/https://dimap.ufrn.br/lae/en/projects/CaRS.php`
- Recovered CaRSLIB archive:
  - `https://web.archive.org/web/20250621005338/https://www.dimap.ufrn.br/lae/downloads/Instancias-CaRS.zip`
  - Local path: `data/raw/Instancias-CaRS.zip`
  - SHA256: `c8ca066e29f11f6f737a020d6521595b8f0009401d1414de10a3b2e8bd24169b`
- CaRSLIB format reference:
  - `https://livrozilla.com/doc/1530853/universidade-federal-do-rio-grande-do-norte-departamento-de`
  - Used for the `.car` file format and EUC_2D VECTOR cost formula.
- GNU GLPK source:
  - `https://www.gnu.org/software/glpk/`
  - `https://ftp.gnu.org/gnu/glpk/glpk-5.0.tar.gz`
  - Used for the local user-level `glpsol` installation in
    `/home/deveras/.local/opt/glpk-5.0`.

## Local Saved Web Files

- `literature/sources/cars_page.html`
  - Saved DIMAp page response.
  - The content is a 404 page, so it is not a usable dataset source.
- `literature/sources/proceedings_212586.html`
  - Saved response from the proceedings site.
  - The content is a CAPTCHA challenge, so it is not a reliable source for paper
    extraction.

## Missing Evidence

- Original C++ memetic-algorithm implementation.
- Original GLPK model files.

Full exact GLPK benchmark reruns remain blocked by missing model files, not by
solver installation. GLPK 5.0 is now installed locally as `glpsol`; see
`docs/reproduction/rust-glpk-pass-report.md`.

## Literature Review Sources

The presentation package adds a DOI-backed literature ledger and state-of-art
review:

- `docs/literature/literature-ledger.md`
- `docs/literature/state-of-art-review.md`
- `docs/literature/search-log.md`

Crossref DOI metadata and the target paper bibliography were used to verify the
majority of cited papers. Semantic Scholar title discovery was used sparingly
and not as the sole basis for DOI-verified entries.
