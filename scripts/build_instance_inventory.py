#!/usr/bin/env python3
"""Build a CSV inventory for downloaded CaRSLIB instances."""

from __future__ import annotations

import csv
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.parser import read_car_file  # noqa: E402


def main() -> int:
    rows = []
    for path in sorted((ROOT / "data" / "instances").glob("*/*.car")):
        parsed = read_car_file(path)
        rows.append(
            {
                "name": parsed.instance.name,
                "class": path.parent.name,
                "path": str(path.relative_to(ROOT)),
                "n_cities": parsed.instance.n_cities,
                "n_cars": parsed.instance.n_cars,
                "edge_weight_type": parsed.headers["EDGE_WEIGHT_TYPE"],
                "edge_weight_format": parsed.headers["EDGE_WEIGHT_FORMAT"],
                "sha256": sha256(path.read_bytes()).hexdigest(),
            }
        )

    out_path = ROOT / "data" / "processed" / "instance_inventory.csv"
    with out_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {out_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
