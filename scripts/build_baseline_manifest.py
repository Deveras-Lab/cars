#!/usr/bin/env python3
"""Build a canonical manifest of current CaRS baseline artifacts."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.baselines import build_baseline_manifest, write_baseline_manifest  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default="experiments/baselines/baseline_manifest.json",
        help="Manifest path relative to the repository root.",
    )
    args = parser.parse_args()

    output_path = write_baseline_manifest(ROOT, args.output)
    manifest = build_baseline_manifest(ROOT)
    combined = manifest["paper_tables"]["combined"]["summary"]
    print(f"wrote {output_path.relative_to(ROOT)}")
    print(f"paper rows: {combined['count']}")
    print(f"baseline artifacts indexed: {len(manifest['artifacts'])}")
    print("primary validation track: noneuclidean")
    print("unresolved diagnostic track: euclidean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
