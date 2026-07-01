#!/usr/bin/env python3
"""Build the reviewed SBPO 2025 published-results table from extracted CSVs."""

from __future__ import annotations

import argparse
import csv
from hashlib import sha256
from pathlib import Path
import sys
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]

DEFAULT_INPUTS = {
    "euclidean": ROOT / "data" / "processed" / "paper_results_euclidean.csv",
    "noneuclidean": ROOT / "data" / "processed" / "paper_results_noneuclidean.csv",
}
DEFAULT_MANIFEST = ROOT / "data" / "manifests" / "historical_58_instances.csv"
DEFAULT_OUTPUT = ROOT / "data" / "published" / "sbpo2025_results.csv"
PUBLISHED_SEMANTIC_PROFILE = "unknown_published_historical"
EVIDENCE_LABEL = "published_historical_table"

OUTPUT_COLUMNS = [
    "instance_id",
    "class",
    "source_table",
    "source_row",
    "n_cities",
    "n_cars",
    "reported_glpk_incumbent",
    "reported_glpk_time_s",
    "reported_glpk_gap_percent",
    "reported_memetic_best",
    "reported_memetic_mean",
    "reported_memetic_frequency",
    "reported_memetic_time_s",
    "reported_solver",
    "reported_time_limit_s",
    "reported_solver_status",
    "optimality_label",
    "semantic_profile",
    "evidence_label",
    "review_status",
    "source_csv",
    "source_csv_sha256",
    "instance_source_path",
    "instance_source_sha256",
    "normalized_path",
    "normalized_sha256",
]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    manifest_rows = _read_manifest(Path(args.manifest))
    rows = build_published_rows(
        input_paths={
            "euclidean": Path(args.euclidean),
            "noneuclidean": Path(args.noneuclidean),
        },
        manifest_rows=manifest_rows,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    _write_rows(output, rows)
    print(f"wrote {_display(output)} with {len(rows)} rows")
    return 0


def build_published_rows(
    *,
    input_paths: dict[str, Path],
    manifest_rows: dict[str, dict[str, str]],
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    for instance_class in ("euclidean", "noneuclidean"):
        path = input_paths[instance_class]
        source_rows = _read_csv(path)
        if len(source_rows) != 29:
            raise ValueError(f"{_display(path)} must contain 29 rows, found {len(source_rows)}")
        source_sha = _sha256(path)
        for row_index, row in enumerate(source_rows, start=1):
            instance_id = _required(row, "name", path)
            if instance_id in seen:
                raise ValueError(f"duplicate published instance row: {instance_id}")
            seen.add(instance_id)
            manifest = manifest_rows.get(instance_id)
            if manifest is None:
                raise ValueError(f"{instance_id} is absent from historical_58_instances.csv")
            if manifest["class"] != instance_class:
                raise ValueError(
                    f"{instance_id} class mismatch: table {instance_class}, manifest {manifest['class']}"
                )
            _assert_equal(row, "n_cities", manifest["n_cities"], path, instance_id)
            _assert_equal(row, "n_cars", manifest["n_cars"], path, instance_id)
            _validate_numeric_fields(row, path, instance_id)
            rows.append(_published_row(row, manifest, instance_class, path, source_sha, row_index))

    missing = sorted(set(manifest_rows) - seen)
    extra = sorted(seen - set(manifest_rows))
    if missing or extra:
        raise ValueError(f"published/manifest mismatch: missing={missing}, extra={extra}")
    if len(rows) != 58:
        raise ValueError(f"expected 58 published rows, found {len(rows)}")
    return rows


def _published_row(
    row: dict[str, str],
    manifest: dict[str, str],
    instance_class: str,
    source_path: Path,
    source_sha: str,
    source_row: int,
) -> dict[str, str]:
    return {
        "instance_id": row["name"],
        "class": instance_class,
        "source_table": f"paper_results_{instance_class}",
        "source_row": str(source_row),
        "n_cities": row["n_cities"],
        "n_cars": row["n_cars"],
        "reported_glpk_incumbent": row["glpk_min"],
        "reported_glpk_time_s": row["glpk_time_s"],
        "reported_glpk_gap_percent": row["glpk_gap_percent"],
        "reported_memetic_best": row["memetic_min"],
        "reported_memetic_mean": row["memetic_mean"],
        "reported_memetic_frequency": row["memetic_frequency"],
        "reported_memetic_time_s": row["memetic_time_s"],
        "reported_solver": "GLPK 4.55",
        "reported_time_limit_s": "10000",
        "reported_solver_status": "not_reported",
        "optimality_label": "not_certified_status_missing",
        "semantic_profile": PUBLISHED_SEMANTIC_PROFILE,
        "evidence_label": EVIDENCE_LABEL,
        "review_status": "programmatic_58_name_value_manifest_check_passed",
        "source_csv": _display(source_path),
        "source_csv_sha256": source_sha,
        "instance_source_path": manifest["source_path"],
        "instance_source_sha256": manifest["source_sha256"],
        "normalized_path": manifest["normalized_path"],
        "normalized_sha256": manifest["normalized_sha256"],
    }


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--euclidean", default=str(DEFAULT_INPUTS["euclidean"]))
    parser.add_argument("--noneuclidean", default=str(DEFAULT_INPUTS["noneuclidean"]))
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    return parser.parse_args(argv)


def _read_manifest(path: Path) -> dict[str, dict[str, str]]:
    rows = _read_csv(path)
    by_id: dict[str, dict[str, str]] = {}
    for row in rows:
        instance_id = _required(row, "instance_id", path)
        if instance_id in by_id:
            raise ValueError(f"duplicate manifest row: {instance_id}")
        by_id[instance_id] = row
    if len(by_id) != 58:
        raise ValueError(f"{_display(path)} must contain 58 rows, found {len(by_id)}")
    return by_id


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"CSV does not exist: {path}")
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_rows(path: Path, rows: Iterable[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS, extrasaction="raise")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _required(row: dict[str, str], key: str, path: Path) -> str:
    value = row.get(key)
    if value is None or value == "":
        raise ValueError(f"{_display(path)} row is missing required field {key!r}")
    return value


def _assert_equal(
    row: dict[str, str],
    key: str,
    expected: str,
    path: Path,
    instance_id: str,
) -> None:
    actual = _required(row, key, path)
    if actual != expected:
        raise ValueError(f"{instance_id} {key} mismatch in {_display(path)}: {actual} != {expected}")


def _validate_numeric_fields(row: dict[str, str], path: Path, instance_id: str) -> None:
    integer_fields = (
        "n_cities",
        "n_cars",
        "glpk_min",
        "glpk_time_s",
        "memetic_min",
        "memetic_frequency",
    )
    decimal_fields = ("glpk_gap_percent", "memetic_mean", "memetic_time_s")
    for field in integer_fields:
        value = _required(row, field, path)
        try:
            int(value)
        except ValueError as error:
            raise ValueError(f"{instance_id} {field} must be integer: {value!r}") from error
    for field in decimal_fields:
        value = _required(row, field, path)
        try:
            float(value)
        except ValueError as error:
            raise ValueError(f"{instance_id} {field} must be numeric: {value!r}") from error


def _sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
