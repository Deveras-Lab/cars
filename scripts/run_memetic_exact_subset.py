#!/usr/bin/env python3
"""Run Python memetic heuristic on exact-known non-Euclidean CaRS instances."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.grasp_vnd_experiment import exact_noneuclidean_instance_paths  # noqa: E402
from graph_optimization.memetic_experiment import MemeticExperimentConfig, write_memetic_experiment  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=10)
    parser.add_argument("--population", type=int, default=50)
    parser.add_argument("--iterations", type=int, default=10)
    parser.add_argument("--local-passes", type=int, default=2)
    parser.add_argument("--seed-base", type=int, default=20260612)
    parser.add_argument("--max-cities", type=int, default=14)
    parser.add_argument(
        "--protocol-label",
        default="memetic_p50_i10_r10_exact_noneuclidean",
        help="Protocol label written to output rows.",
    )
    parser.add_argument(
        "--exact-source",
        default="experiments/runs/rust_exact_noneuclidean_upto14.csv",
        help="Exact-reference CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--output",
        default="experiments/runs/memetic_p50_i10_r10_exact_noneuclidean_runs.csv",
        help="Raw run CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--summary-output",
        default="experiments/runs/memetic_p50_i10_r10_exact_noneuclidean_summary.csv",
        help="Aggregate CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--instances",
        nargs="*",
        help="Optional instance paths relative to the repository root.",
    )
    args = parser.parse_args()

    config = MemeticExperimentConfig(
        runs=args.runs,
        population_size=args.population,
        iterations=args.iterations,
        local_passes=args.local_passes,
        seed_base=args.seed_base,
        protocol_label=args.protocol_label,
        exact_source=args.exact_source,
        max_cities=args.max_cities,
    )
    instance_paths = args.instances or exact_noneuclidean_instance_paths(
        ROOT,
        exact_source=config.exact_source,
        max_cities=config.max_cities,
    )
    output, summary_output, run_count, summary_count = write_memetic_experiment(
        ROOT,
        args.output,
        args.summary_output,
        config,
        instance_paths=instance_paths,
    )
    output_label = output.relative_to(ROOT) if output.is_relative_to(ROOT) else output
    summary_label = summary_output.relative_to(ROOT) if summary_output.is_relative_to(ROOT) else summary_output
    print(f"instances: {len(instance_paths)}")
    print(f"wrote {run_count} run rows to {output_label}")
    print(f"wrote {summary_count} summary rows to {summary_label}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
