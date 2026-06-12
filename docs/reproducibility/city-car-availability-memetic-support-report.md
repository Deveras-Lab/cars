# City-Car Availability Memetic Support Report

Date: 2026-06-12

## Scope

This report documents support code for the city-car pickup availability
variation. It is `new_variant_heuristic_support`, not a reproduction result and
not a competitive benchmark.

The supported baseline is the local Python memetic implementation. It is not
the unavailable original SBPO 2025 memetic implementation.

## Change Summary

- Memetic random construction now samples initial and switched cars from the
  pickup city's availability set when possible.
- Memetic greedy construction now starts from a returnable city with available
  cars when possible and only considers pickup-available cars when opening a new
  rental segment.
- Memetic repair now fixes invalid pickup availability at rental-segment
  starts, including the single-segment cyclic case.
- Memetic segment and edge car-neighborhood moves now filter car choices by the
  corresponding pickup city before repair and validation.
- `scripts/run_city_car_availability_smoke.py` now accepts
  `--heuristic memetic` and `--heuristic all_with_memetic`, while preserving the
  historical `--heuristic all` behavior used by previous reports.
- The paired availability protocol now includes the local memetic baseline and
  pairwise comparisons against ILS, GRASP+VND, and local-search-only.

## Validation

Focused tests cover:

- direct `run_memetic` execution on a restricted-availability instance where
  only car 1 is available at every pickup city;
- city-car availability runner execution with `--heuristic memetic` on both
  `all` and `city_1_primary_only` scenarios;
- the paired protocol declaring `memetic` as an included heuristic and using it
  in run and pairwise commands.

Run focused validation with:

```bash
python -m unittest tests.test_memetic tests.test_city_car_availability_smoke tests.test_variants
```

Run full validation with:

```bash
python -m unittest discover -s tests
cargo test --release
```

## Interpretation Rules

- Treat future memetic rows on restricted availability as
  `new_variant_heuristic_result`.
- Do not compare availability-restricted memetic rows to SBPO 2025 paper
  memetic values as reproduction evidence.
- Keep Euclidean rows excluded from availability success claims until the
  original `EUC_2D`/`VECTOR` semantics are resolved.
