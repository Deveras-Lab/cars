# State-of-Art Review for CaRS/TCRP Reproducibility

Date: 2026-05-22

## Scope and Method

This review supports the reproducibility audit of the SBPO 2025 paper
`Mathematical model and memetic algorithm for a variant of the Traveling Car
Renter Problem`.

The review covers 38 papers listed in `docs/literature/literature-ledger.md`.
It separates:

- direct CaRS/TCRP papers,
- CaRS/TCRP variants,
- formulation and linearization papers,
- adjacent routing and metaheuristic foundations.

This distinction matters scientifically. Adjacent TSP, orienteering, memetic,
ACO, ILS, VNS, and linearization papers explain methods and vocabulary, but
they are not direct evidence about the specific SBPO 2025 variant.

## Executive Synthesis

The CaRS/TCRP literature has three major lines:

1. Metaheuristic construction and improvement.
2. Mathematical formulations and linearizations.
3. Problem variants that add quota, prize, passenger, or modified rental/return
   restrictions.

The earliest direct work around 2011 emphasized memetic and evolutionary
algorithms. Later work added transgenetic algorithms, hybrid methods,
iterated-local-search methods, ant-colony approaches, and exact/heuristic
combinations. In parallel, several papers revisited mathematical models,
linearizations, and corrected formulations. That modeling thread is directly
important for this reproduction because the target paper reports GLPK results
and because the local audit found a precise data/model interpretation issue in
the Euclidean instances.

The state of the art is therefore not a single best algorithm. It is a pattern:
CaRS/TCRP papers often combine problem-specific modeling with tailored
metaheuristics, and formulation details are central enough that corrections and
linearization improvements have become their own publication line.

## Direct CaRS/TCRP Literature

The early CaRS line used evolutionary and memetic computation. The 2011 memetic
and evolutionary papers established the basic practice of combining population
search with problem-specific route/car improvements. The experimental memetic
paper in Memetic Computing strengthened this direction by treating algorithmic
behavior empirically rather than only proposing a model.

The 2013 transgenetic paper broadened the evolutionary family. Its importance
for this reproduction is not that transgenetic search is required here, but
that it confirms CaRS as a difficult combinatorial benchmark where specialized
operators matter.

The 2014 scientific-algorithms paper and the 2014 prize-collecting variant show
two branches: algorithmic comparison and variant design. The prize-collecting
paper is especially relevant because it changes the base problem by adding
selection/profit structure, much as the SBPO 2025 paper changes the base problem
through its own rental/return assumptions.

The 2016 quota paper and the 2016 efficient hybrid algorithm mark a stronger
model-plus-algorithm phase. The quota paper explicitly pairs a model with an
evolutionary algorithm, while the hybrid paper focuses on a practical algorithm
for the base TCRP. This resembles the target paper's structure: mathematical
model plus memetic algorithm.

The 2017 hybrid and corrected-formulation papers are especially important for
scientific caution. They show that previous formulations needed correction or
improvement. This weakens any assumption that a CaRS formulation can be treated
as obvious from the problem statement alone.

The 2017/2021 formulation papers by Goldbarg/Lacroix/Rios and coauthors are
the most relevant background for GLPK-side reproducibility. They emphasize
integer-programming models, linearizations, corrected formulations, and efficient
formulations. A reproduction that cannot access the original GLPK model must
therefore be careful: matching the objective on small cases is strong evidence,
but it is not equivalent to rerunning the original model.

The passenger, quota, prize-collecting, ACO, ILS, DNA-computing, and
evolutionary-plus-mathematical-programming papers show that CaRS/TCRP continues
to be used as a benchmark for variants and hybrid optimization. This supports
using exact solvers as validators for heuristic papers, which is the strategy
used in this workspace.

## Formulations and Linearizations

The exact-model thread is grounded in classic TSP and binary-linearization
literature:

- Dantzig, Fulkerson, and Johnson provide the historical exact TSP foundation.
- MTZ gives a compact TSP integer-programming formulation.
- Glover and Woolsey, plus Liberti, provide binary-product linearization
  background.

The direct CaRS formulation papers build on this foundation but are not mere
applications of TSP models. CaRS adds rental choices, return costs, and segment
structure. That makes linearization and corrected formulation work central.

For this reproduction, the implication is concrete:

- Non-Euclidean explicit-matrix instances are easier to validate because costs
  are directly encoded.
- Euclidean `EUC_2D`/`VECTOR` instances require a conversion layer before the
  optimization model is even evaluated.
- A mismatch in that conversion can produce exact values that look "better" but
  are scientifically invalid.

The local audit's Euclidean mismatch is therefore plausible within the literature
context: CaRS formulations and encodings are detail-sensitive.

## Metaheuristic Methods

The direct CaRS papers repeatedly use memetic, evolutionary, hybrid,
transgenetic, ILS, and ACO methods. The adjacent metaheuristic papers explain
why:

- Memetic computation combines population search with local improvement.
- Hybrid metaheuristics combine complementary search mechanisms.
- ILS relies on local optima, perturbation, and acceptance logic.
- VNS systematically changes neighborhoods to escape local optima.
- ACO constructs routes using pheromone-guided probabilistic decisions.
- Automatic configuration methods such as irace are relevant because stochastic
  heuristic performance depends heavily on parameter choices.

The target paper's memetic algorithm is therefore aligned with the literature.
However, alignment does not mean reproducibility. A memetic method's behavior
depends on:

- population size,
- initialization method,
- crossover/recombination details,
- mutation/local-search neighborhoods,
- repair operators,
- elitism/survivor policy,
- stopping criteria,
- random seeds,
- implementation-level tie breaking.

The local implementation approximates the paper's algorithmic family but cannot
claim source-level equivalence without the original code.

## Relation to the Local Results

The literature supports three interpretations of the local audit.

First, exact validation is scientifically appropriate. CaRS papers repeatedly
combine exact formulations and heuristics, and corrected formulation work is a
recognized part of the field.

Second, partial reproduction is meaningful. The non-Euclidean exact matches show
that the recovered data, parser, objective, and rental-segment model can recover
the paper's exact small-instance results.

Third, the Euclidean failure should be treated as a reproducibility gap, not as
evidence that the paper is wrong. The field's history of formulation and
encoding subtleties makes a data-conversion mismatch a credible explanation.

## What the Literature Does Not Resolve

The literature review does not answer the exact `EUC_2D`/`VECTOR` conversion
used for the target paper's Euclidean benchmark rows. That requires one of:

- original source code,
- original generator code,
- a primary format specification accessible without ambiguity,
- author confirmation,
- raw GLPK input/output files.

The literature also does not prove that the target paper's memetic algorithm was
implemented correctly. It only shows that the method family is well established
for CaRS/TCRP.

For a planning-oriented synthesis of how this literature maps to the next
metaheuristic, local-search, matheuristic, tuning, and variation cycles, see
`docs/literature/algorithmic-research-agenda.md`.

## Scientific Conclusion

The state of the art supports a careful conclusion:

> The SBPO 2025 work sits within a specialized but active CaRS/TCRP literature
> that uses mathematical models, corrected linearizations, and tailored
> metaheuristics. The local reproduction audit successfully validates the
> non-Euclidean benchmark path and exposes an unresolved Euclidean encoding
> issue. The correct scientific stance is partial reproducibility with an
> explicit data/encoding blocker, not full replication and not a claim that the
> paper is wrong.

## Recommended Citations for Presentation

Use a small subset of the full ledger in slides:

- Target paper: https://doi.org/10.59254/sbpo-2025-212586
- Early memetic CaRS: https://doi.org/10.1007/s12293-011-0070-y
- Transgenetic CaRS: https://doi.org/10.1016/j.eswa.2013.05.072
- Efficient hybrid algorithm: https://doi.org/10.1016/j.eswa.2016.07.038
- Integer programming models: https://doi.org/10.1007/s11590-017-1138-5
- Corrected formulations: https://doi.org/10.1007/978-3-030-92121-7_27
- Efficient formulations/quota: https://doi.org/10.1007/s11590-021-01699-z
- Memetic-computation context: https://doi.org/10.1109/mci.2010.936309
- Hybrid-metaheuristic taxonomy: https://doi.org/10.1023/A:1016540724870
