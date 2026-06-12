#!/usr/bin/env python3
"""Run deterministic ablations for the public CaRS local-search neighborhoods."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
from statistics import mean
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.baselines import build_baseline_manifest  # noqa: E402
from graph_optimization.local_search import (  # noqa: E402
    DEFAULT_NEIGHBORHOODS,
    EDGE_REASSIGN,
    FIXED_ROUTE_REOPT,
    RELOCATE,
    SEGMENT_REASSIGN,
    SEGMENT_SPLIT_REASSIGN,
    SWAP,
    TWO_OPT,
    LocalSearchConfig,
    run_local_search,
    sequential_solution,
)
from graph_optimization.parser import read_car_file  # noqa: E402


ABLATION_CONFIGS = (
    ("segment_reassign", (SEGMENT_REASSIGN,)),
    ("segment_split_reassign", (SEGMENT_SPLIT_REASSIGN,)),
    ("swap", (SWAP,)),
    ("two_opt", (TWO_OPT,)),
    ("relocate", (RELOCATE,)),
    ("edge_reassign", (EDGE_REASSIGN,)),
    ("fixed_route_reopt", (FIXED_ROUTE_REOPT,)),
    ("route_moves", (SWAP, TWO_OPT, RELOCATE)),
    ("car_moves", (SEGMENT_REASSIGN, SEGMENT_SPLIT_REASSIGN, EDGE_REASSIGN)),
    (
        "car_moves_with_reopt",
        (SEGMENT_REASSIGN, SEGMENT_SPLIT_REASSIGN, EDGE_REASSIGN, FIXED_ROUTE_REOPT),
    ),
    ("default_combo", DEFAULT_NEIGHBORHOODS),
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--passes", type=int, default=2)
    parser.add_argument("--max-evaluations", type=int, default=1_000_000)
    parser.add_argument("--protocol-label", default="local_search_ablation")
    parser.add_argument("--evidence-label", default="new_heuristic_result")
    parser.add_argument("--analysis-scope", default="local_search_ablation")
    parser.add_argument("--budget-note", default="local_search_ablation_unbounded_default")
    parser.add_argument("--run", type=int, default=0)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--output",
        default="experiments/runs/local_search_ablation.csv",
        help="Detailed CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--summary-output",
        default="experiments/runs/local_search_ablation_summary.csv",
        help="Summary CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--instances",
        nargs="*",
        help="Optional instance paths relative to the repository root.",
    )
    args = parser.parse_args()

    manifest = build_baseline_manifest(ROOT)
    instance_paths = args.instances or manifest["recommended_first_research_cycle"]["validation_instances"]
    exact_costs = _read_exact_costs(ROOT / "experiments" / "runs" / "rust_exact_noneuclidean_upto14.csv")

    rows = []
    for relative_path in instance_paths:
        path = ROOT / relative_path
        instance = read_car_file(path).instance
        initial = sequential_solution(instance)
        exact_cost = exact_costs.get(instance.name)
        for label, neighborhoods in ABLATION_CONFIGS:
            result = run_local_search(
                instance,
                initial,
                LocalSearchConfig(
                    neighborhoods=neighborhoods,
                    passes=args.passes,
                    max_evaluations=args.max_evaluations,
                ),
            )
            gap = _gap(result.cost, exact_cost)
            over_budget = result.evaluations > args.max_evaluations
            rows.append(
                {
                    "protocol_label": args.protocol_label,
                    "algorithm": "local_search",
                    "config_label": label,
                    "name": instance.name,
                    "class": "noneuclidean" if instance.name.endswith("n") else "euclidean",
                    "path": relative_path,
                    "run": args.run,
                    "seed": args.seed,
                    "config": label,
                    "neighborhoods": ";".join(neighborhoods),
                    "passes": args.passes,
                    "max_evaluations": args.max_evaluations,
                    "cities": instance.n_cities,
                    "cars": instance.n_cars,
                    "initial_cost": result.initial_cost,
                    "best_cost": result.cost,
                    "improvement": result.initial_cost - result.cost,
                    "exact_cost": "" if exact_cost is None else exact_cost,
                    "gap_to_exact_percent": "" if gap is None else f"{gap:.6f}",
                    "evaluations": result.evaluations,
                    "improvements": result.improvements,
                    "elapsed_s": f"{result.elapsed_s:.6f}",
                    "budget_exhausted": result.budget_exhausted,
                    "over_budget": over_budget,
                    "work_units_kind": "solution_cost_calls",
                    "parameter_signature": (
                        f"max_evaluations={args.max_evaluations};passes={args.passes};"
                        f"neighborhoods={';'.join(neighborhoods)}"
                    ),
                    "evidence_label": args.evidence_label,
                    "analysis_scope": args.analysis_scope,
                    "budget_note": args.budget_note,
                    "status": "ok",
                }
            )
        print(f"{instance.name}: {len(ABLATION_CONFIGS)} local-search configs complete", flush=True)

    summary_rows = _summarize(rows)
    _write_csv(ROOT / args.output, rows)
    _write_csv(ROOT / args.summary_output, summary_rows)
    print(f"wrote {len(rows)} rows to {args.output}")
    print(f"wrote {len(summary_rows)} summary rows to {args.summary_output}")
    return 0


def _read_exact_costs(path: Path) -> dict[str, float]:
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as handle:
        return {
            row["name"]: float(row["cost"])
            for row in csv.DictReader(handle)
            if row.get("status") == "ok"
        }


def _gap(observed: float, reference: float | None) -> float | None:
    if reference is None:
        return None
    return 100.0 * (observed - reference) / reference


def _summarize(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    by_config: dict[str, list[dict[str, object]]] = {}
    for row in rows:
        by_config.setdefault(str(row["config"]), []).append(row)

    summaries = []
    for config, group in by_config.items():
        gaps = [float(row["gap_to_exact_percent"]) for row in group if row["gap_to_exact_percent"] != ""]
        improvements = [float(row["improvement"]) for row in group]
        mean_gap = "" if not gaps else mean(gaps)
        summaries.append(
            {
                "config": config,
                "protocol_label": group[0]["protocol_label"],
                "algorithm": group[0]["algorithm"],
                "config_label": config,
                "max_evaluations": group[0]["max_evaluations"],
                "neighborhoods": group[0]["neighborhoods"],
                "instances": len(group),
                "total_runs": len(group),
                "improved_instances": sum(1 for value in improvements if value > 0),
                "mean_run_cost": mean(float(row["best_cost"]) for row in group),
                "mean_improvement": mean(improvements),
                "mean_run_gap_to_exact_percent": mean_gap,
                "mean_gap_to_exact_percent": mean_gap,
                "best_gap_to_exact_percent": "" if not gaps else min(gaps),
                "mean_evaluations": mean(float(row["evaluations"]) for row in group),
                "mean_time_s": mean(float(row["elapsed_s"]) for row in group),
                "budget_exhausted_runs": sum(1 for row in group if str(row["budget_exhausted"]) == "True"),
                "over_budget_runs": sum(1 for row in group if str(row["over_budget"]) == "True"),
                "work_units_kind": group[0]["work_units_kind"],
                "parameter_signature": group[0]["parameter_signature"],
                "evidence_label": group[0]["evidence_label"],
                "analysis_scope": group[0]["analysis_scope"],
                "budget_note": group[0]["budget_note"],
            }
        )
    return summaries


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    raise SystemExit(main())
