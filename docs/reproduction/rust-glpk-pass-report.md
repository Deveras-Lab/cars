# Rust and GLPK Reproduction Pass

Date: 2026-05-22

Current framing note, added 2026-06-12: this report is a historical
reproduction-audit artifact. The active project is now treated as an original
CaRS benchmark and research platform inspired by SBPO 2025. Local GLPK 5.0 is
an internal reference check, not evidence that the unavailable original GLPK
environment was rerun.

## Request

Carlos asked to fix what was needed, install `glpsol`, add a Rust
implementation, analyze suspected problems, execute the work, and leave complete
reports for the plan, implementation, and execution.

## Plan

1. Inspect the existing reproduction workspace, benchmark outputs, Rust
   toolchain, and solver availability.
2. Install `glpsol`; if system package installation required sudo credentials,
   build a user-local GLPK instead.
3. Re-audit the main unresolved issue from the previous pass: Euclidean instance
   values were below the paper's GLPK values, while non-Euclidean checks matched.
4. Implement a Rust path for:
   - CaRSLIB `.car` parsing,
   - CaRS objective evaluation and feasibility validation,
   - exact dynamic-programming validation,
   - reduced memetic benchmarking,
   - command-line execution.
5. Run Python, Rust, GLPK, exact, and benchmark checks.
6. Save execution artifacts and document the result.

## GLPK Installation

System package installation was not possible without a password:

```text
sudo: a password is required
```

Installed GLPK 5.0 locally from the official GNU tarball instead:

- Source: https://ftp.gnu.org/gnu/glpk/glpk-5.0.tar.gz
- Install prefix: `/home/deveras/.local/opt/glpk-5.0`
- Symlink: `/home/deveras/.local/bin/glpsol`
- `glpsol` is now found through the current `PATH`.

The first source build failed because the current GCC defaults expose C23
keywords, and GLPK 5.0's bundled MiniSat header typedefs `bool`. Rebuilding with
an explicit older GNU C dialect fixed it:

```bash
./configure --prefix=/home/deveras/.local/opt/glpk-5.0 CFLAGS='-g -O2 -std=gnu89'
make -j"$(nproc)"
make install
```

Verification:

```bash
glpsol --version
```

Output begins with:

```text
GLPSOL--GLPK LP/MIP Solver 5.0
```

A small MathProg smoke model also solved correctly, returning `x.val = 3`.

## Rust Implementation

Added a Rust crate at the repository root:

- `Cargo.toml`
- `Cargo.lock`
- `rust/src/cars.rs`
- `rust/src/parser.rs`
- `rust/src/exact.rs`
- `rust/src/memetic.rs`
- `rust/src/results.rs`
- `rust/src/bin/cars_exact.rs`
- `rust/src/bin/cars_benchmark.rs`
- `rust/src/bin/cars_inspect.rs`

The Rust implementation uses zero-based internal city and car ids, while the
Python implementation uses one-based ids. Both expose the same interpreted
solution model:

- a Hamiltonian cycle,
- one car per cycle edge,
- maximal same-car edge runs are rental segments,
- each rental segment must end at a returnable city,
- objective = edge travel costs + segment return fees.

The Rust memetic implementation was first added as a shallow smoke heuristic,
then tightened to match the Python structure more closely:

- half greedy, half random initial population,
- repair for invalid car-return boundaries,
- deterministic first-improvement local search,
- city swaps, 2-opt-style reversals, inversion, segment car replacement, and
  single-edge car replacement,
- elite selection,
- recombination against the elite set,
- binary tournament survivor selection.

## Execution

### Tests

Python:

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

Result:

```text
Ran 9 tests
OK
```

Rust:

```bash
cargo fmt --check
cargo test --release
```

Result:

```text
6 passed
```

### Exact DP Checks

Rust exact DP is much faster than the Python validator, so the audit range was
expanded to 14-city paper instances.

Non-Euclidean exact checks:

```bash
cargo run --release --bin cars_exact -- --max-cities 14 --class-filter noneuclidean --max-states 25000000 \
  > experiments/runs/rust_exact_noneuclidean_upto14.csv
```

Results:

- 17 non-Euclidean rows checked.
- 11/17 matched the paper GLPK value.
- 6/17 were below the paper GLPK value; these are rows where the paper GLPK
  table had a nonzero gap.
- 17/17 matched the paper memetic minimum.

Rows where Rust exact improved the paper GLPK feasible value:

- `Libia14n`: 744 vs GLPK 745
- `BrasilRJ14n`: 167 vs GLPK 168
- `Mongolia13n`: 799 vs GLPK 804
- `Indonesia14n`: 843 vs GLPK 848
- `Ira13n`: 989 vs GLPK 1010
- `Mexico14n`: 950 vs GLPK 959

Euclidean exact checks:

```bash
cargo run --release --bin cars_exact -- --max-cities 14 --class-filter euclidean --max-states 25000000 \
  > experiments/runs/rust_exact_euclidean_upto14.csv
```

Results:

- 17 Euclidean rows checked.
- 0/17 matched the paper GLPK value.
- 17/17 were below the paper GLPK value.
- 0/17 matched the paper memetic minimum.

This confirms the earlier suspicion: the non-Euclidean parser/objective path is
consistent with the paper, but the Euclidean VECTOR conversion is not yet
aligned with the cost construction used for the paper tables.

### Rust Benchmark

Reduced benchmark matching the earlier Python benchmark settings:

```bash
cargo run --release --bin cars_benchmark -- \
  --runs 30 \
  --iterations 10 \
  --population 50 \
  --output experiments/runs/rust_memetic_p50_i10_r30.csv
```

Comparison:

```bash
PYTHONPATH=src python scripts/compare_benchmark.py \
  experiments/runs/rust_memetic_p50_i10_r30.csv \
  --output experiments/runs/comparison_rust_memetic_p50_i10_r30.csv
```

Results:

- Rust runtime: 25.91 seconds.
- Previous Python runtime for same reduced settings: 696.49 seconds.
- Rust observed best <= paper memetic minimum on 47/58 rows.
- Python observed best <= paper memetic minimum on 50/58 rows.
- Rust observed best <= paper GLPK value on 53/58 rows.
- Python observed best <= paper GLPK value on 53/58 rows.
- Rust matched paper GLPK on 12 rows.
- Python matched paper GLPK on 11 rows.

Per class:

- Euclidean: Rust <= paper memetic on 29/29 rows, but this is not evidence of
  successful Euclidean reproduction because exact costs are also below the paper
  table.
- Non-Euclidean: Rust <= paper memetic on 18/29 rows and <= paper GLPK on 24/29
  rows.

## Suspected Issue Analysis

The strongest evidence is directional:

1. The non-Euclidean `.car` files use explicit full matrices.
2. Rust exact DP and Python exact DP match the paper GLPK values on the
   non-Euclidean rows where GLPK reached zero gap.
3. Rust exact DP also matches the paper memetic minima for all non-Euclidean
   rows up to 14 cities, including rows where GLPK timed out with a nonzero gap.
4. Therefore the model interpretation, returnable-city rule, and exact DP logic
   are probably correct.
5. The Euclidean `.car` files use `EUC_2D` plus `VECTOR` sections.
6. Under the currently implemented VECTOR conversion, exact Euclidean costs are
   below both the paper GLPK and paper memetic values on every checked row up to
   14 cities.
7. Therefore the remaining problem is most likely the Euclidean VECTOR-to-matrix
   conversion, not the high-level CaRS objective or return-city restriction.

Candidate causes that were checked:

- Fixed start/base city: not enough to explain the mismatch.
- Returnable city parity: `paper_odd` is validated by the non-Euclidean rows;
  `source_odd` and `all` break known non-Euclidean matches.
- Car reuse restriction: adding a no-reuse constraint did not change the small
  checked values.
- Adding Euclidean distance to return-rate vectors moves some values toward the
  paper values but overshoots others, so it is not a complete explanation.

Most likely unresolved point:

- The archived CaRSLIB page explains the general CaRS problem but not the exact
  `EUC_2D`/`VECTOR` conversion. A separate format-reference page was cited in
  the previous pass from search snippets, but a direct re-fetch currently returns
  a Cloudflare challenge. The exact formula for both travel vectors and return
  vectors still needs either an accessible primary source, old source code, or
  author confirmation.

## Artifacts

New execution outputs:

- `experiments/runs/rust_exact_noneuclidean_upto12.csv`
- `experiments/runs/rust_exact_noneuclidean_upto13.csv`
- `experiments/runs/rust_exact_noneuclidean_upto14.csv`
- `experiments/runs/rust_exact_euclidean_upto10.csv`
- `experiments/runs/rust_exact_euclidean_upto14.csv`
- `experiments/runs/rust_memetic_smoke_r3_i5_p30_l10.csv`
- `experiments/runs/rust_memetic_p50_i10_r30.csv`
- `experiments/runs/comparison_rust_memetic_p50_i10_r30.csv`

The attempted direct re-fetch of the external format reference produced only a
Cloudflare challenge page. It was moved out of the repo to:

```text
/home/deveras/.openclaw/workspace/trash/GraphOptimization/cars_format_livrozilla_cf_challenge_2026-05-22.html
```

## Verdict

Adopt the Rust implementation for exact validation and benchmark iteration. It
is fast enough to expand the exact audit boundary and to iterate on heuristic
changes quickly.

Do not claim the Euclidean paper results are reproduced yet. The non-Euclidean
side is the strongest anchored validation track; the Euclidean side is blocked
on source evidence for the `EUC_2D`/`VECTOR` conversion.
