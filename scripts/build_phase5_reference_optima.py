#!/usr/bin/env python3
"""Build corrected-optimum reference rows for Phase 5 experiments."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import INTENDED_CORRECTED  # noqa: E402

DEFAULT_TRUE_OPTIMA = ROOT / "data" / "published" / "literature_true_optima.csv"
DEFAULT_SYNTHETIC_OPTIMA = ROOT / "data" / "synthetic" / "euclidean" / "SYNTHETIC_OPTIMA.csv"
DEFAULT_OUTPUT = ROOT / "data" / "processed" / "phase5_corrected_reference_optima.csv"

FIELDNAMES = [
    "name",
    "class",
    "benchmark_track",
    "path",
    "n_cities",
    "n_cars",
    "semantic_profile",
    "returnable_rule",
    "cost",
    "reference_kind",
    "source",
    "source_table",
    "method",
    "proven",
    "status",
    "note",
]

DP_VALIDATED_HISTORICAL_NONEUCLIDEAN = {
    "Mauritania10n",
    "Colombia11n",
    "Angola12n",
    "Peru13n",
}


def build_rows(
    *,
    root: Path = ROOT,
    true_optima_path: Path = DEFAULT_TRUE_OPTIMA,
    synthetic_optima_path: Path = DEFAULT_SYNTHETIC_OPTIMA,
) -> list[dict[str, Any]]:
    """Return Phase 5 corrected-reference rows from certified sources."""

    rows: list[dict[str, Any]] = []
    rows.extend(_literature_noneuclidean_rows(root, true_optima_path))
    rows.extend(_synthetic_euclidean_rows(root, synthetic_optima_path))
    return sorted(rows, key=lambda row: (row["benchmark_track"], int(row["n_cities"]), row["name"]))


def write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def _literature_noneuclidean_rows(root: Path, path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for row in _read_csv(path):
        if row["class"] != "noneuclidean":
            continue
        if row["instance"] not in DP_VALIDATED_HISTORICAL_NONEUCLIDEAN:
            continue
        if row["semantic_profile"] != INTENDED_CORRECTED or row["proven"] != "true":
            raise ValueError(f"invalid literature true-optimum row: {row}")
        instance_path = Path("data") / "instances" / "noneuclidean" / f"{row['instance']}.car"
        _require_exists(root / instance_path)
        rows.append(
            {
                "name": row["instance"],
                "class": "noneuclidean",
                "benchmark_track": "historical_noneuclidean",
                "path": instance_path.as_posix(),
                "n_cities": row["n_cities"],
                "n_cars": row["n_cars"],
                "semantic_profile": INTENDED_CORRECTED,
                "returnable_rule": "all",
                "cost": row["true_optimum"],
                "reference_kind": "literature_true_optimum",
                "source": row["source"],
                "source_table": row["table"],
                "method": row["method"],
                "proven": "true",
                "status": "ok",
                "note": "historical non-euclidean corrected optimum; DP-validated Phase 5 corrected reference",
            }
        )
    return rows


def _synthetic_euclidean_rows(root: Path, path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for row in _read_csv(path):
        if row["semantic_profile"] != INTENDED_CORRECTED or row["proven"] != "true":
            raise ValueError(f"invalid synthetic optimum row: {row}")
        instance_path = Path("data") / "synthetic" / "euclidean" / f"{row['synthetic_instance']}.car"
        _require_exists(root / instance_path)
        rows.append(
            {
                "name": row["synthetic_instance"],
                "class": "synthetic_euclidean",
                "benchmark_track": "synthetic_euclidean",
                "path": instance_path.as_posix(),
                "n_cities": row["n_cities"],
                "n_cars": row["n_cars"],
                "semantic_profile": INTENDED_CORRECTED,
                "returnable_rule": "all",
                "cost": row["opt_unrestricted"],
                "reference_kind": "synthetic_corrected_exact_dp",
                "source": "data/synthetic/euclidean/SYNTHETIC_OPTIMA.csv",
                "source_table": "",
                "method": row["oracle"],
                "proven": "true",
                "status": "ok",
                "note": "synthetic euclidean corrected optimum; not comparable to published euclidean values",
            }
        )
    return rows


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _require_exists(path: Path) -> None:
    if not path.exists():
        raise FileNotFoundError(path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--true-optima", default=str(DEFAULT_TRUE_OPTIMA))
    parser.add_argument("--synthetic-optima", default=str(DEFAULT_SYNTHETIC_OPTIMA))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    args = parser.parse_args()

    rows = build_rows(
        root=ROOT,
        true_optima_path=Path(args.true_optima),
        synthetic_optima_path=Path(args.synthetic_optima),
    )
    write_rows(Path(args.output), rows)
    print(f"wrote {len(rows)} Phase 5 corrected reference rows to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
