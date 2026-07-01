#!/usr/bin/env python3
"""Generate a VALID synthetic euclidean CaRS variant using the authentic CaRSLib generation rule.

WHY THIS EXISTS
---------------
The published euclidean optima are NOT reproducible from the historical `.car` files: per the
generation rule (Matheus da Silva Menezes thesis, "Prize Collecting Traveling Car Renter Problem",
supervisor M. C. Goldbarg, section 3.5 "O Banco de Instancias pCaRSLIB", citing Asconavieta 2011),
the per-car edge cost is c_ij^k = round( U[1.1, 2.0] * w_e(i,j) ), an INDEPENDENT per-edge random
draw, where w_e is the primary (euclidean) edge weight. The euclidean `.car` stores only per-node
summaries (EUC_2D / VECTOR), so the n^2 random draws per car are lost (see docs/SD12_EUCLIDEAN_RESOLUTION.md
and docs/SYNTHETIC_EUCLIDEAN_VARIANT.md). The randomness is irrecoverable.

This script does NOT try to reproduce the authors' instances. It builds a NEW, clearly-labelled
synthetic realization that FOLLOWS the authentic rule, reusing the authentic coordinates and only
re-drawing the part that was always random. The output is self-contained EXPLICIT / FULL_MATRIX,
exactly like the historical non-euclidean files, so the existing parser reads it directly.

WHAT IS AUTHENTIC vs CHOSEN
---------------------------
- Authentic (reused): the city coordinates of each historical euclidean instance -> w_e = euclidean distance.
- Authentic (rule, from the thesis): travel c_ij^k = round(U[1.1, 2.0] * w_e(i,j)), symmetric, per-car
  independent draws.
- PROJECT CHOICE (documented, NOT from the source, because the exact return-generation rule is not in the
  text we have): return gamma_ij^k = U_int[RETURN_LO, RETURN_HI], asymmetric, "free" (not topology-associated).

Determinism: a single documented SEED plus a per-instance stream derived from the instance name, so the whole
variant regenerates byte-for-byte.
"""
from __future__ import annotations
import argparse, hashlib, math, os, random, csv
from pathlib import Path

SEED = 20260626          # documented fixed master seed
MULT_LO, MULT_HI = 1.1, 2.0      # authentic travel multiplier range (thesis)
RETURN_LO, RETURN_HI = 1, 25     # PROJECT CHOICE for return fees (matches historical magnitude)
ROOT = Path(__file__).resolve().parents[1]


def read_coords(car_path: Path):
    lines = [l.strip() for l in car_path.read_text(encoding="utf-8", errors="replace").splitlines()]
    headers = {}
    idx = 0
    while idx < len(lines) and lines[idx] not in ("NODE_COORD_SECTION", "EDGE_WEIGHT_SECTION"):
        if ":" in lines[idx]:
            k, v = lines[idx].split(":", 1)
            headers[k.strip()] = v.strip()
        idx += 1
    n = int(headers["DIMENSION"]); n_cars = int(headers["CARS_NUMBER"])
    coords = []
    if idx < len(lines) and lines[idx] == "NODE_COORD_SECTION":
        idx += 1
        for _ in range(n):
            _, x, y = lines[idx].split(); coords.append((float(x), float(y))); idx += 1
    if len(coords) != n:
        raise ValueError(f"{car_path}: expected {n} coordinate rows")
    return n, n_cars, coords, headers


def instance_rng(name: str) -> random.Random:
    # deterministic per-instance stream: master seed + stable hash of the name
    h = int(hashlib.sha256(f"{SEED}:{name}".encode()).hexdigest(), 16) % (2**32)
    return random.Random(h)


def generate_instance(name: str, n: int, n_cars: int, coords):
    rng = instance_rng(name)
    we = [[math.hypot(coords[i][0] - coords[j][0], coords[i][1] - coords[j][1]) for j in range(n)] for i in range(n)]
    travel = {}
    for k in range(n_cars):
        M = [[0] * n for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):              # symmetric: one draw per unordered edge
                c = int(round(rng.uniform(MULT_LO, MULT_HI) * we[i][j]))
                M[i][j] = c; M[j][i] = c
        travel[k] = M
    ret = {}
    for k in range(n_cars):
        R = [[0] * n for _ in range(n)]
        for i in range(n):
            for j in range(n):
                if i != j:
                    R[i][j] = rng.randint(RETURN_LO, RETURN_HI)   # free / not topology-associated
        ret[k] = R
    return travel, ret, we


def write_car(out_path: Path, name: str, n: int, n_cars: int, travel, ret):
    L = [
        f"NAME : {name}",
        "TYPE : CaRS",
        "COMMENT : SYNTHETIC CaRS euclidean variant (NOT an authors' instance). Travel = round(U[1.1,2.0]*euclidean) per the CaRSLib rule (Asconavieta 2011 / Menezes thesis 3.5); return = U_int[1,25] (project choice). Seed-reproducible. See docs/SYNTHETIC_EUCLIDEAN_VARIANT.md.",
        f"DIMENSION : {n}",
        f"CARS_NUMBER : {n_cars}",
        "EDGE_WEIGHT_TYPE : EXPLICIT",
        "EDGE_WEIGHT_FORMAT : FULL_MATRIX",
        "EDGE_WEIGHT_SECTION",
    ]
    for k in range(n_cars):
        L.append(str(k))
        for i in range(n):
            L.append(" ".join(str(travel[k][i][j]) for j in range(n)))
    L.append("RETURN_RATE_SECTION")
    for k in range(n_cars):
        L.append(str(k))
        for i in range(n):
            L.append(" ".join(str(ret[k][i][j]) for j in range(n)))
    L.append("EOF")
    out_path.write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-dir", default=str(ROOT / "data/instances/euclidean"))
    ap.add_argument("--out-dir", default=str(ROOT / "data/synthetic/euclidean"))
    ap.add_argument("--manifest", default=str(ROOT / "data/synthetic/euclidean/MANIFEST.csv"))
    args = ap.parse_args()
    src = Path(args.source_dir); out = Path(args.out_dir); out.mkdir(parents=True, exist_ok=True)
    rows = []
    for car in sorted(src.glob("*.car")):
        base = car.stem
        n, n_cars, coords, _ = read_coords(car)
        synth_name = f"{base}_synth"
        travel, ret, we = generate_instance(synth_name, n, n_cars, coords)
        out_path = out / f"{synth_name}.car"
        write_car(out_path, synth_name, n, n_cars, travel, ret)
        sha = hashlib.sha256(out_path.read_bytes()).hexdigest()
        # sanity: confirm the authentic rule held on every generated edge
        ok = all(MULT_LO * we[i][j] - 1 <= travel[k][i][j] <= MULT_HI * we[i][j] + 1
                 for k in range(n_cars) for i in range(n) for j in range(n) if i != j)
        rows.append({
            "synthetic_instance": synth_name, "source_instance": base, "n_cities": n, "n_cars": n_cars,
            "master_seed": SEED, "mult_lo": MULT_LO, "mult_hi": MULT_HI,
            "return_lo": RETURN_LO, "return_hi": RETURN_HI, "primary_weight": "euclidean(coords)",
            "format": "EXPLICIT/FULL_MATRIX", "rule_holds": ok, "sha256": sha, "label": "synthetic_variant_not_authors_instance",
        })
        print(f"wrote {out_path.name}  n={n} cars={n_cars} rule_ok={ok} sha={sha[:12]}")
    Path(args.manifest).parent.mkdir(parents=True, exist_ok=True)
    with open(args.manifest, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"\nmanifest: {args.manifest} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
