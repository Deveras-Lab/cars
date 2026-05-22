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

## Local Saved Web Files

- `literature/sources/cars_page.html`
  - Saved DIMAp page response.
  - The content is a 404 page, so it is not a usable dataset source.
- `literature/sources/proceedings_212586.html`
  - Saved response from the proceedings site.
  - The content is a CAPTCHA challenge, so it is not a reliable source for paper
    extraction.

## Missing Evidence

- Original CaRS instance files.
- Original C++ memetic-algorithm implementation.
- Original GLPK model files.

Until those are obtained, benchmark reruns remain blocked.
