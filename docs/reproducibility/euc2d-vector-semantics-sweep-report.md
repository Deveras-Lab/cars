# EUC_2D/VECTOR Semantics Sweep Report

Date: 2026-05-22

## Question

Can a plausible alternate interpretation of CaRSLIB `EUC_2D`/`VECTOR` data
reproduce the paper's Euclidean GLPK values?

## Verdict

No tested conversion semantics reproduced the paper's Euclidean exact values.

The best broad conversion candidate matched only 1 of the 9 checked Euclidean
rows up to 12 cities. A reduced structural-control probe, testing fixed-start
and no-car-reuse variants on the 10-city rows, matched 0 of 3 rows.

Therefore, the production parser should not be changed based on this sweep.
The evidence still points to a missing primary artifact rather than a simple
rounding, parity, direction, or return-rate interpretation error.

## Source Evidence

The CaRSLIB format source used in this pass:

- https://livrozilla.com/doc/1530853/universidade-federal-do-rio-grande-do-norte-departamento-de

Relevant extraction:

- `NODE_COORD_SECTION` defines coordinates for Euclidean distance.
- For `EUC_2D` with `VECTOR`, the source describes edge weights as:
  `((vetor[i]*2+vetor[j]*3)/3)+(dist[i][j])`.

The current production parser already implements this documented edge formula
with TSPLIB-style nearest-integer Euclidean distance and integer division for
the vector term. The ambiguous part remains the full conversion semantics around
rounding, return rates, city parity, and whether the paper used exactly this
archived Euclidean data.

## Harness

Added an experimental Rust binary:

- `rust/src/bin/euc_semantics_sweep.rs`

It does not change the production parser. It reparses Euclidean `.car` files,
constructs candidate `CarsInstance` tensors, and scores each candidate with the
Rust exact dynamic-programming solver.

Run ledger:

- `experiments/euc2d_vector_semantics_2026-05-22/RUN.md`

Outputs:

- `experiments/euc2d_vector_semantics_2026-05-22/primary_focus_summary.csv`
- `experiments/euc2d_vector_semantics_2026-05-22/primary_focus_details.csv`
- `experiments/euc2d_vector_semantics_2026-05-22/orientation_focus_summary.csv`
- `experiments/euc2d_vector_semantics_2026-05-22/orientation_focus_details.csv`
- `experiments/euc2d_vector_semantics_2026-05-22/broad_focus_summary.csv`
- `experiments/euc2d_vector_semantics_2026-05-22/broad_focus_details.csv`
- `experiments/euc2d_vector_semantics_2026-05-22/structural_core_10_summary.csv`
- `experiments/euc2d_vector_semantics_2026-05-22/structural_core_10_details.csv`

## Tested Hypothesis Families

### Primary

Candidate count:

- 648 generated.
- 120 best screened candidates scored on 9 rows up to 12 cities.

Tested:

- documented weighted source-target edge formula,
- distance rounding by nearest/floor/ceil,
- edge-vector rounding by floor/nearest/ceil,
- return-rate formula variants,
- returnable-city conventions.

Best candidate:

```text
dist=ceil;edge=weighted_st:floor;return=weighted_st_plus_dist:floor;returnable=all
```

Result:

- Matches: 1/9.
- Total absolute difference: 273.
- Max absolute difference: 63.

Best-candidate row differences:

| Instance | Paper GLPK | Candidate cost | Difference |
| --- | ---: | ---: | ---: |
| Mauritania10e | 622 | 590 | -32 |
| Colombia11e | 620 | 670 | 50 |
| Angola12e | 714 | 714 | 0 |
| Bolivia10e | 739 | 676 | -63 |
| AfricaSul11e | 679 | 697 | 18 |
| Niger12e | 854 | 849 | -5 |
| Etiopia10e | 631 | 644 | 13 |
| Mali11e | 673 | 618 | -55 |
| Chade12e | 859 | 896 | 37 |

### Orientation

Candidate count:

- 1296 generated.
- 120 best screened candidates scored on 9 rows up to 12 cities.

Additional tested idea:

- reverse the directional edge vector formula.

Best candidate:

```text
dist=ceil;edge=weighted_ts:nearest;return=weighted_st_plus_dist:floor;returnable=all
```

Result:

- Matches: 1/9.
- Total absolute difference: 270.
- Max absolute difference: 61.

Best-candidate row differences:

| Instance | Paper GLPK | Candidate cost | Difference |
| --- | ---: | ---: | ---: |
| Mauritania10e | 622 | 592 | -30 |
| Colombia11e | 620 | 670 | 50 |
| Angola12e | 714 | 715 | 1 |
| Bolivia10e | 739 | 678 | -61 |
| AfricaSul11e | 679 | 700 | 21 |
| Niger12e | 854 | 854 | 0 |
| Etiopia10e | 631 | 647 | 16 |
| Mali11e | 673 | 624 | -49 |
| Chade12e | 859 | 901 | 42 |

### Broad

Candidate count:

- 3240 generated.
- 150 best screened candidates scored on 9 rows up to 12 cities.

Additional tested ideas:

- average edge vector term,
- source-only edge vector term,
- target-only edge vector term.

Best candidate:

```text
dist=ceil;edge=weighted_ts:nearest;return=weighted_st_plus_dist:floor;returnable=all
```

Result:

- Matches: 1/9.
- Total absolute difference: 270.
- Max absolute difference: 61.

The broad sweep did not improve over the orientation sweep. This makes a simple
edge-formula reinterpretation unlikely.

### Structural Control

This was not a pure conversion-semantic test. It was included to check whether a
route-level assumption could masquerade as a conversion problem.

Candidate count:

- 384 generated.
- 20 best screened candidates scored on 3 rows up to 10 cities.

Additional tested ideas:

- fixed start at city 0,
- free returnable start,
- allow car reuse,
- forbid car reuse.

Best candidate:

```text
dist=ceil;edge=weighted_st:nearest;return=weighted_st_plus_dist:floor;returnable=all;start=returnable;reuse=allow
```

Result:

- Matches: 0/3.
- Total absolute difference: 104.
- Max absolute difference: 60.

Best-candidate row differences:

| Instance | Paper GLPK | Candidate cost | Difference |
| --- | ---: | ---: | ---: |
| Mauritania10e | 622 | 594 | -28 |
| Bolivia10e | 739 | 679 | -60 |
| Etiopia10e | 631 | 647 | 16 |

## Interpretation

The explored conversion families cover the obvious sources of implementation
variance:

- Euclidean distance rounding.
- Vector-term rounding.
- Source-target versus target-source direction.
- Return-rate vector formulas.
- Adding Euclidean distance to return fees.
- Returnable-city parity.
- All-city returnability.
- Fixed start.
- No car reuse.

None explains the Euclidean paper table.

This strengthens the earlier conclusion: the remaining blocker is probably not
a small local parser bug. The likely unresolved evidence is one of:

- a missing original Euclidean generator,
- a hidden transformation not described by the accessible CaRSLIB source,
- a different Euclidean archive than the one recovered,
- original model/input files that encode costs differently from the archived
  `.car` vectors,
- or a paper-table issue.

The last possibility should not be asserted without author/source evidence.

## Scientific Decision

Do not change the production parser.

Keep the current parser as the documented-source implementation and continue to
label Euclidean reproduction as unresolved.

The next rigorous action is to obtain primary artifacts:

- original Euclidean generator,
- original `.car` files used by the paper,
- original GLPK `.mod`/`.dat` or generated `.lp` files,
- raw GLPK logs,
- author confirmation of `EUC_2D`/`VECTOR` and `RETURN_RATE_SECTION` semantics.
