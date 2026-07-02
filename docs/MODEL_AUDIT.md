# Model Audit - CaRS Variant

Date: 2026-06-24
Primary local evidence: `paper/extracted/paper.txt`
Specification used: `PROJECT_SPEC_CARS.md`

## Scope

This audit separates three objects that must not be conflated:

- `paper_literal`: the model as printed in the SBPO 2025 paper.
- diagnostic repairs: narrow variants that isolate one suspected omission or orientation issue.
- `intended_corrected`: the segment-based semantics defined in `PROJECT_SPEC_CARS.md`.

Published GLPK values are historical incumbents/bounds reported by the paper. They are not certified optima unless the solver status is `OPTIMAL` or an independent exact proof is available.

## Printed Formulation Transcription

The extracted paper defines a complete directed graph `G=(V,A)`, car set `C`, travel cost `d_ij^c`, and return fee `gamma_ij^c`. The binary variables are:

- `f_ij^c = 1` if car `c` traverses arc `(i,j)`.
- `w_ij^c = 1` if car `c` is rented in city `j` and returned in city `i`.
- `a_i^c = 1` if car `c` is rented in city `i`.
- `e_i^c = 1` if car `c` is returned in city `i`.

The printed model is:

```text
min sum_{c in C} sum_{i,j in V} f_ij^c d_ij^c
  + sum_{c in C} sum_{i,j in V} gamma_ij^c w_ij^c                         (1)

sum_{c in C} sum_{j in V} f_ij^c = 1                         for all i in V (2)

sum_{c in C} sum_{i in V} f_ij^c = 1                         for all j in V (3)

a_i^c =
  (sum_{j in V} f_ij^c)
  (sum_{x in C, x != c} sum_{h in V} f_hi^x)       for all c in C, i in V (4)

e_i^c =
  (sum_{j in V} f_ji^c)
  (sum_{x in C, x != c} sum_{h in V} f_ih^x)       for all c in C, i in V (5)

w_ij^c = a_j^c e_i^c                               for all c in C, i in V (6)

sum_{c in C} sum_{i in V} a_i^c >= 1                                      (7)

2 <= u_i <= n                                            for i = 2,...,n (8)

u_i - u_j + 1 <= (n - 1)(1 - sum_{c in C} f_ij^c)
                                                   for i,j = 2,...,n     (9)

f_ij^c, d_ij^c, a_ij^c, e_ij^c in {0,1}                                  (10)

v_i in N                                                                  (11)
```

The paper then states the usual binary product linearization:

```text
z = x y
z <= x
z <= y
z >= x + y - 1
z, x, y in [0,1]
```

## Critical Defect C1 - Cartesian Pairing of Reused Car Types

The printed relation `w_ij^c = a_j^c e_i^c` pairs every start of car `c` with every end of car `c`.

This is only valid if each car type appears in at most one segment. The variant explicitly permits renting the same type more than once. With reuse, the model charges the cartesian product of starts and ends, not the real segment endpoints.

Automated microinstance:

- Test: `tests/test_model_audit.py::ModelAuditMicroinstances::test_c1_cartesian_pairing_overcounts_reused_car_type`
- Route: `(1,2,3,4)`
- Cars by edge: `(1,2,1,2)`
- Corrected car-1 segments: `1 -> 2` and `3 -> 4`
- Corrected car-1 return cost: `10 + 20 = 30`
- Diagnostic `paper_literal` car-1 pairs: `1 -> 2`, `1 -> 4`, `3 -> 2`, `3 -> 4`
- Diagnostic `paper_literal` objective in the test: `330`

Conclusion: the printed objective is not equivalent to the intended segment semantics when a type is reused.

## Critical Defect C2 - Missing Odd-Return Constraint

The prose says a rented car can be returned only in cities with odd indices. The printed equations shown above do not impose:

```text
e_i^c = 0 for even-index cities i
```

nor an equivalent restriction on segment endpoints or `w`.

Automated microinstance:

- Test: `tests/test_model_audit.py::ModelAuditMicroinstances::test_c2_paper_literal_accepts_even_return_blocked_by_corrected_profile`
- Route: `(1,2,3,4)`
- Cars by edge: `(1,2,2,1)`
- Corrected maximal segments drop at cities `4` and `2`, both non-returnable when `R={1,3}`.
- `intended_corrected` rejects the solution.
- `paper_literal` accepts the representation because it does not enforce the odd-return rule.
- `paper_odd_returns` rejects it, isolating the omitted restriction.

Conclusion: `paper_literal` and `intended_corrected` have different feasible sets.

## Critical Defect C3 - Single-Car Cycle Excluded

In a cycle using one car on every edge, there is no car-change boundary. Therefore all printed `a_i^c` and `e_i^c` values induced by equations (4) and (5) are zero. Constraint (7):

```text
sum_{c in C} sum_{i in V} a_i^c >= 1
```

then excludes the all-one-car cycle.

This conflicts with the problem definition and with the NP-hardness reduction intuition, because TSP is the special case where only one car is used.

Automated microinstance:

- Test: `tests/test_model_audit.py::ModelAuditMicroinstances::test_c3_single_car_cycle_is_corrected_feasible_but_printed_model_excludes_it`
- Route: `(1,2,3,4)`
- Cars by edge: `(1,1,1,1)`
- `intended_corrected` accepts the cycle and charges zero return fee for the canonical single segment `r -> r`.
- `paper_literal` rejects it by `sum(a)>=1`.
- `paper_single_car_allowed` accepts it, isolating only this repair.

Conclusion: the printed model excludes a valid class of solutions.

## Other Formal Issues

These issues are not the Phase 0 gate but remain audit items:

- Return-fee orientation is ambiguous: prose defines `gamma_ij^c` as rent in `i`, return in `j`, while `w_ij^c` is described as rent in `j`, return in `i`.
- Equation (10) appears to list `d_ij^c` as binary and omits `w_ij^c`.
- The prose around equations (8)-(11) mixes `u_i` and `v_i`.
- The domain of equation (6) is incomplete in the extracted text.
- Self-arcs are not explicitly excluded in the printed formulation.
- The memetic pseudocode still contains legacy language about base city and selecting unused cars, which conflicts with the new variant.

## Audit Decision

The project must keep `paper_literal` and `intended_corrected` as separate semantic profiles. Agreement with a published value is reproduction evidence only for the profile that produced it. A corrected value below a published GLPK incumbent is not a contradiction unless the published row has a certified optimal status under the same data and semantics.
