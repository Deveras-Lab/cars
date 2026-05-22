# Literature Search Log

Date: 2026-05-22

## Search Goals

1. Identify direct CaRS/TCRP literature and variants.
2. Identify formulation and linearization papers relevant to GLPK/MIP
   reproducibility.
3. Identify metaheuristic foundations needed to classify the paper's memetic
   approach.
4. Build a review with at least 30 papers while keeping direct and adjacent
   sources separate.

## Seed Sources

Primary seed:

- The bibliography extracted from `paper/extracted/paper.txt`.

Important seed references from the target paper:

- Goldbarg et al. on memetic and transgenetic CaRS/TCRP algorithms.
- da Silva and Ochi on efficient hybrid algorithms.
- Goldbarg et al. on integer programming models and linearizations.
- Lacroix et al. on efficient formulations and the quota variant.
- Rios et al. on corrected formulations.
- Glover and Woolsey, Liberti, and MTZ as linearization/formulation background.

## Search Queries Used

Representative web and bibliographic queries:

- `Traveling Car Renter Problem`
- `Car Renter Salesman Problem`
- `Traveling Car Renter Problem memetic algorithm`
- `Traveling Car Renter with Passengers`
- `quota traveling car renter problem`
- `Corrected formulations Traveling Car Renter Problem`
- `Integer programming models and linearizations traveling car renter problem`
- `Efficient formulations traveling car renter problem quota variant`
- `Hybrid Meta-heuristics Traveling Car Renter Salesman Problem`
- `Evolutionary computation plus Mathematical Programming Traveling Car Renter`
- `ACOCaRS Ant Colony Optimization Algorithm Traveling Car Renter Problem`
- `Feillet Dejax Gendreau Traveling Salesman Problems with Profits`
- `Memetic Computation Past Present Future Ong Lim Chen`
- `Variable neighborhood search principles and applications`

## Sources Queried

- Paper bibliography from the extracted PDF text.
- Crossref API title/DOI metadata.
- Semantic Scholar API for title discovery, with limited use because later
  requests hit rate limits.
- DOI resolver links.
- Publisher/proceedings pages when available from DOI metadata.

## Inclusion Criteria

Included as direct:

- Papers explicitly about Car Renter Salesman, Traveling Car Renter Problem,
  TCRP/CaRS, or close variants such as quota, passengers, prize-collecting, and
  the target SBPO 2025 variant.

Included as adjacent:

- Papers required to understand modeling, linearization, exact routing,
  memetic search, ACO, ILS, VNS, hybrid metaheuristics, and automatic algorithm
  configuration.

Excluded:

- Non-scholarly market reports.
- Search snippets without stable bibliographic metadata.
- Papers whose DOI/title match was clearly unrelated.

## Issues Encountered

- Several direct CaRS papers are conference or book-chapter entries, so metadata
  sometimes appears under series titles rather than journal names.
- Semantic Scholar produced useful title discovery but hit HTTP 429 rate limits.
- Some guessed DOIs were wrong; only verified DOI/title pairs were retained in
  the ledger.
- The exact "Car Renter Salesman Problem: An Algorithmic Study" item appeared
  in scholarly search but did not have a DOI in the metadata retrieved during
  this pass; it was not needed to reach the 30-paper threshold.

## Review Boundary

The literature review is not a complete systematic review of every rich vehicle
routing or TSP variant. It is a targeted state-of-art review for interpreting
this reproducibility package.
