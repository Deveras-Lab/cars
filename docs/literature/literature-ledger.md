# Literature Ledger

Date: 2026-05-22

Scope:

- Direct CaRS/TCRP literature and variants.
- Adjacent foundations needed to interpret exact formulations, linearizations,
  and metaheuristics.

Counting rule:

- Papers 1-21 are direct CaRS/TCRP papers or direct variants.
- Papers 22-38 are adjacent/foundational papers used to interpret the field.
- The review therefore covers 38 papers total, including at least 30 scholarly
  sources with DOI links.

## Direct CaRS/TCRP and Variant Papers

| # | Year | Paper | Source | What it says / contribution | Relevance |
| --- | --- | --- | --- | --- | --- |
| 1 | 2011 | A Memetic Algorithm for the Car Renter Salesman Problem | https://doi.org/10.5772/15909 | Presents a memetic-algorithm treatment of the early Car Renter Salesman formulation. | Establishes memetic search as an early core approach for CaRS-like problems. |
| 2 | 2011 | Evolutionary algorithm for the Car Renter Salesman | https://doi.org/10.1109/CEC.2011.5949673 | Studies evolutionary search for the Car Renter Salesman problem. | Shows the field's early reliance on evolutionary computation. |
| 3 | 2011 | Memetic algorithm for the Traveling Car Renter Problem: an experimental investigation | https://doi.org/10.1007/s12293-011-0070-y | Provides an experimental study of memetic search for TCRP. | Important baseline for comparing later memetic variants. |
| 4 | 2013 | A transgenetic algorithm applied to the Traveling Car Renter Problem | https://doi.org/10.1016/j.eswa.2013.05.072 | Applies a transgenetic algorithm to TCRP. | Expands the metaheuristic family beyond standard GA/memetic methods. |
| 5 | 2014 | Scientific algorithms for the Car Renter Salesman Problem | https://doi.org/10.1109/CEC.2014.6900556 | Compares scientific-computing algorithmic strategies for CaRS. | Gives context for non-memetic search alternatives. |
| 6 | 2014 | A memetic algorithm for the prize-collecting Traveling Car Renter Problem | https://doi.org/10.1109/CEC.2014.6900337 | Adds a prize-collecting variant and a memetic algorithm. | Shows early variant expansion and profit/selection structure. |
| 7 | 2016 | Quota traveling car renter problem: Model and evolutionary algorithm | https://doi.org/10.1016/j.ins.2016.05.027 | Introduces a quota variant with a mathematical model and evolutionary algorithm. | Relevant because the target paper is also a CaRS variant with altered constraints. |
| 8 | 2016 | An efficient hybrid algorithm for the Traveling Car Renter Problem | https://doi.org/10.1016/j.eswa.2016.07.038 | Proposes a hybrid algorithm for TCRP. | Supports the trend toward combining constructive/local/exact components. |
| 9 | 2017 | A hybrid metaheuristic using a corrected formulation for the Traveling Car Renter Salesman Problem | https://doi.org/10.1109/CEC.2017.7969584 | Combines a hybrid metaheuristic with a corrected formulation. | Directly relevant to this audit because formulation correctness recurs as a theme. |
| 10 | 2017 | A Hybrid Metaheuristic for the Traveling Car Renter Salesman Problem | https://doi.org/10.1109/BRACIS.2017.20 | Presents another hybrid metaheuristic for the CaRS/TCRS setting. | Shows independent hybrid-search development around the same problem family. |
| 11 | 2017 | Integer programming models and linearizations for the traveling car renter problem | https://doi.org/10.1007/s11590-017-1138-5 | Studies integer-programming formulations and linearizations for TCRP. | Central to interpreting GLPK/MIP reproducibility claims. |
| 12 | 2020 | Models and linearizations for the Traveling Car Renter with Passengers | https://doi.org/10.1007/s11590-020-01585-0 | Extends modeling and linearization work to a passenger variant. | Shows that variant-specific modeling remains nontrivial. |
| 13 | 2020 | Evolutionary algorithms for the Traveling Car Renter with Passengers | https://doi.org/10.1109/CEC48606.2020.9185693 | Applies evolutionary algorithms to the passenger variant. | Useful comparator for variant-oriented heuristic design. |
| 14 | 2021 | An ILS-based heuristic applied to the car renter salesman problem | https://doi.org/10.1051/ro/2020053 | Uses Iterated Local Search for CaRS/TCRS. | Provides a local-search baseline family beyond memetic algorithms. |
| 15 | 2021 | Corrected Formulations for the Traveling Car Renter Problem | https://doi.org/10.1007/978-3-030-92121-7_27 | Presents corrected mathematical formulations. | Strong evidence that formulation details are a known source of error in this literature. |
| 16 | 2021 | Hybrid Meta-heuristics for the Traveling Car Renter Salesman Problem | https://doi.org/10.1007/978-3-030-92121-7_28 | Discusses hybrid metaheuristics for TCRS. | Connects corrected formulations with heuristic search. |
| 17 | 2021 | Efficient formulations for the traveling car renter problem and its quota variant | https://doi.org/10.1007/s11590-021-01699-z | Develops efficient formulations for TCRP and the quota variant. | Important state-of-art source for exact formulation work. |
| 18 | 2022 | Evolutionary computation plus Mathematical Programming for the Traveling Car Renter Salesman Problem | https://doi.org/10.1109/CLEI56649.2022.9959924 | Combines evolutionary computation with mathematical programming. | Supports using exact validators alongside heuristics in reproduction. |
| 19 | 2022 | ACOCaRS: Ant Colony Optimization Algorithm for Traveling Car Renter Problem | https://doi.org/10.1007/978-3-031-21094-5_3 | Applies Ant Colony Optimization to TCRP. | Shows continuing metaheuristic diversification. |
| 20 | 2024 | Exploring Potential of DNA Computing for Complex Big Data Problems: A Case Study on TCRP | https://doi.org/10.1109/TNB.2024.3396142 | Uses TCRP as a case study for DNA-computing-inspired methods. | Demonstrates that TCRP remains a live testbed for nonclassical optimization ideas. |
| 21 | 2025 | Mathematical model and memetic algorithm for a variant of the Traveling Car Renter Problem | https://doi.org/10.59254/sbpo-2025-212586 | Target paper; proposes a model and memetic algorithm for a CaRS variant with altered base/return restrictions. | The direct object of this reproducibility audit. |

## Adjacent and Foundational Papers

| # | Year | Paper | Source | What it says / contribution | Relevance |
| --- | --- | --- | --- | --- | --- |
| 22 | 1954 | Solution of a Large-Scale Traveling-Salesman Problem | https://doi.org/10.1287/opre.2.4.393 | Classic cutting-plane/exact work for TSP. | Historical foundation for exact routing formulations. |
| 23 | 1958 | A Method for Solving Traveling-Salesman Problems | https://doi.org/10.1287/opre.6.6.791 | Introduces the 2-opt local-search idea. | Relevant because CaRS memetic methods rely on route-local changes. |
| 24 | 1960 | Integer Programming Formulation of Traveling Salesman Problems | https://doi.org/10.1145/321043.321046 | Presents MTZ-style TSP formulation. | Foundational for compact routing MIP formulations. |
| 25 | 1974 | Converting the 0-1 Polynomial Programming Problem to a 0-1 Linear Program | https://doi.org/10.1287/opre.22.1.180 | Provides binary-product linearization ideas. | Relevant to CaRS model linearizations. |
| 26 | 2007 | Compact linearization for binary quadratic problems | https://doi.org/10.1007/s10288-006-0015-3 | Studies compact linearization of binary quadratic models. | Context for formulation size and linearization quality. |
| 27 | 2005 | Traveling Salesman Problems with Profits | https://doi.org/10.1287/trsc.1030.0079 | Surveys/problematizes TSP variants with profit collection. | Relevant to prize/selection variants of CaRS. |
| 28 | 2011 | The orienteering problem: A survey | https://doi.org/10.1016/j.ejor.2010.03.045 | Reviews a major profit-routing problem class. | Provides adjacent context for prize-collecting CaRS variants. |
| 29 | 2014 | The tourist trip design problem: A survey | https://doi.org/10.1007/s10732-014-9242-5 | Surveys routing with profits/time constraints in trip planning. | Helps place CaRS among rich routing variants. |
| 30 | 2002 | A taxonomy of hybrid metaheuristics | https://doi.org/10.1023/A:1016540724870 | Defines ways metaheuristics can hybridize. | Useful for classifying CaRS hybrid algorithms. |
| 31 | 2003 | Metaheuristics in combinatorial optimization: Overview and conceptual comparison | https://doi.org/10.1145/937503.937505 | Broad conceptual comparison of metaheuristics. | Provides rigorous vocabulary for heuristic comparison. |
| 32 | 2010 | Memetic Computation - Past, Present & Future | https://doi.org/10.1109/mci.2010.936309 | Reviews the memetic-computation paradigm. | Helps interpret why CaRS papers use population plus local search. |
| 33 | 1997 | Ant colony system: A cooperative learning approach to the traveling salesman problem | https://doi.org/10.1109/4235.585892 | Foundational Ant Colony Optimization paper for TSP. | Background for ACOCaRS. |
| 34 | 2000 | MAX-MIN Ant System | https://doi.org/10.1016/S0167-739X(00)00043-1 | Develops an influential ACO variant. | Background for pheromone-limited ant methods. |
| 35 | 2010 | Iterated Local Search: Framework and Applications | https://doi.org/10.1007/978-1-4419-1665-5_12 | Formalizes ILS as a metaheuristic framework. | Background for ILS-based CaRS work. |
| 36 | 2016 | The irace package: Iterated racing for automatic algorithm configuration | https://doi.org/10.1016/j.orp.2016.09.002 | Describes automatic configuration by racing. | Relevant to reproducible tuning of stochastic CaRS heuristics. |
| 37 | 2001 | Variable neighborhood search: Principles and applications | https://doi.org/10.1016/S0377-2217(00)00100-4 | Defines and illustrates VNS. | Background for multi-neighborhood local search in memetic methods. |
| 38 | 2002 | The Traveling Salesman Problem and Its Variations | Springer book | Edited volume on TSP and variants. | Broad reference for routing-variant structure and formulation choices. |

## Quality Notes

- DOI links were preferred over search-result pages.
- Crossref metadata was used to verify DOI/title/year for most entries.
- The direct CaRS set is much smaller than the total ledger; this is expected
  because CaRS is a specialized problem family.
- Adjacent papers should be cited as methodological context, not as direct
  evidence about the SBPO 2025 variant.
