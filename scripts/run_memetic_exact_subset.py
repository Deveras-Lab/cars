#!/usr/bin/env python3
"""Run Python memetic heuristic on exact-known non-Euclidean CaRS instances."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.memetic import MEMETIC_PROFILES  # noqa: E402
from graph_optimization.memetic_experiment import (  # noqa: E402
    MemeticExperimentConfig,
    instance_paths_from_exact_source,
    write_memetic_experiment,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=10)
    parser.add_argument(
        "--population",
        type=int,
        default=None,
        help="Population size override. Defaults to the selected memetic profile.",
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=None,
        help="Iteration-count override. Defaults to the selected memetic profile.",
    )
    parser.add_argument(
        "--local-passes",
        type=int,
        default=None,
        help="Local-search pass override. Defaults to the selected memetic profile.",
    )
    parser.add_argument(
        "--max-evaluations",
        type=int,
        default=None,
        help="Optional solution-cost-call budget per run.",
    )
    parser.add_argument(
        "--budget-note",
        default="unbounded_profile_run",
        help="Budget/protocol note written to output rows.",
    )
    parser.add_argument("--seed-base", type=int, default=20260612)
    parser.add_argument("--max-cities", type=int, default=14)
    parser.add_argument(
        "--instance-class",
        choices=("noneuclidean", "euclidean", "synthetic_euclidean"),
        default="noneuclidean",
        help="Instance class to infer from --exact-source when --instances is omitted.",
    )
    parser.add_argument(
        "--memetic-profile",
        choices=sorted(MEMETIC_PROFILES),
        default="memetic_paper_faithful",
        help="Semantic memetic profile written to output rows.",
    )
    parser.add_argument(
        "--protocol-label",
        default=None,
        help="Protocol label written to output rows.",
    )
    parser.add_argument(
        "--exact-source",
        default="experiments/runs/rust_exact_noneuclidean_upto14.csv",
        help="Exact-reference CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--exact-semantic-profile",
        default="paper_odd_returns",
        help="Semantic profile of --exact-source; mismatches leave exact gaps blank.",
    )
    parser.add_argument(
        "--evidence-label",
        default="baseline_reference",
        help="Evidence label written to output rows.",
    )
    parser.add_argument(
        "--analysis-scope",
        default="run_level_baseline",
        help="Analysis-scope label written to output rows.",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Raw run CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--summary-output",
        default=None,
        help="Aggregate CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--instances",
        nargs="*",
        help="Optional instance paths relative to the repository root.",
    )
    args = parser.parse_args()
    default_stem = f"{args.memetic_profile}_exact_subset"
    protocol_label = args.protocol_label or default_stem
    output_path = args.output or f"experiments/runs/{default_stem}_runs.csv"
    summary_output_path = args.summary_output or f"experiments/runs/{default_stem}_summary.csv"

    config = MemeticExperimentConfig(
        runs=args.runs,
        population_size=args.population,
        iterations=args.iterations,
        local_passes=args.local_passes,
        seed_base=args.seed_base,
        protocol_label=protocol_label,
        exact_source=args.exact_source,
        exact_semantic_profile=args.exact_semantic_profile,
        evidence_label=args.evidence_label,
        analysis_scope=args.analysis_scope,
        memetic_profile_label=args.memetic_profile,
        max_cities=args.max_cities,
        instance_class=args.instance_class,
        max_evaluations=args.max_evaluations,
        budget_note=args.budget_note,
    )
    instance_paths = args.instances or instance_paths_from_exact_source(
        ROOT,
        exact_source=config.exact_source,
        max_cities=config.max_cities,
        instance_class=config.instance_class,
    )
    output, summary_output, run_count, summary_count = write_memetic_experiment(
        ROOT,
        output_path,
        summary_output_path,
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
