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
    TWO_OPT_SEGMENT_REOPT,
    LocalSearchConfig,
    run_local_search,
    sequential_solution,
)
from graph_optimization.parser import read_car_file  # noqa: E402


ABLATION_CONFIGS = (
    ("local_search_no_new_move_control", (TWO_OPT,)),
    ("segment_reassign", (SEGMENT_REASSIGN,)),
    ("segment_split_reassign", (SEGMENT_SPLIT_REASSIGN,)),
    ("swap", (SWAP,)),
    ("two_opt", (TWO_OPT,)),
    ("two_opt_segment_reopt", (TWO_OPT_SEGMENT_REOPT,)),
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
        "--config",
        action="append",
        help=(
            "Ablation config label to run. Can be repeated. "
            "Defaults to all registered configs."
        ),
    )
    parser.add_argument(
        "--output",
        default="experiments/runs/local_search_ablation.csv",
        help="Detailed CSV path relative to the repository root.",
    )
    parser.add_argument(
        "--instance-output",
        default="experiments/runs/local_search_ablation_by_instance.csv",
        help="By-instance CSV path relative to the repository root.",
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
    ablation_configs = _select_configs(args.config)

    rows = []
    for relative_path in instance_paths:
        path = ROOT / relative_path
        instance = read_car_file(path).instance
        initial = sequential_solution(instance)
        exact_cost = exact_costs.get(instance.name)
        for label, neighborhoods in ablation_configs:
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
                    "complete_evaluations": result.complete_evaluations,
                    "fixed_route_dp_calls": result.fixed_route_dp_calls,
                    "fixed_route_dp_states": result.fixed_route_dp_states,
                    "fixed_route_dp_wall_s": f"{result.fixed_route_dp_wall_s:.6f}",
                    "fixed_route_dp_cpu_s": f"{result.fixed_route_dp_cpu_s:.6f}",
                    "fixed_route_dp_objective_evaluations": result.fixed_route_dp_objective_evaluations,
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
        print(f"{instance.name}: {len(ablation_configs)} local-search configs complete", flush=True)

    instance_rows = _summarize_by_instance(rows)
    summary_rows = _summarize(rows)
    _write_csv(ROOT / args.output, rows)
    _write_csv(ROOT / args.instance_output, instance_rows)
    _write_csv(ROOT / args.summary_output, summary_rows)
    print(f"wrote {len(rows)} rows to {args.output}")
    print(f"wrote {len(instance_rows)} instance rows to {args.instance_output}")
    print(f"wrote {len(summary_rows)} summary rows to {args.summary_output}")
    return 0


def _select_configs(labels: list[str] | None) -> tuple[tuple[str, tuple[str, ...]], ...]:
    if not labels:
        return ABLATION_CONFIGS
    by_label = {label: (label, neighborhoods) for label, neighborhoods in ABLATION_CONFIGS}
    unknown = [label for label in labels if label not in by_label]
    if unknown:
        available = ", ".join(sorted(by_label))
        raise ValueError(f"unknown local-search ablation config(s): {', '.join(unknown)}; available: {available}")
    return tuple(by_label[label] for label in labels)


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


def _summarize_by_instance(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    grouped: dict[tuple[str, str], list[dict[str, object]]] = {}
    for row in rows:
        grouped.setdefault((str(row["config"]), str(row["name"])), []).append(row)

    summaries = []
    for (config, _name), group in sorted(grouped.items()):
        gaps = [float(row["gap_to_exact_percent"]) for row in group if row["gap_to_exact_percent"] != ""]
        costs = [float(row["best_cost"]) for row in group]
        improvements = [float(row["improvement"]) for row in group]
        first = group[0]
        summaries.append(
            {
                "protocol_label": first["protocol_label"],
                "algorithm": first["algorithm"],
                "config_label": config,
                "name": first["name"],
                "class": first["class"],
                "path": first["path"],
                "cities": first["cities"],
                "cars": first["cars"],
                "runs": len(group),
                "exact_cost": first["exact_cost"],
                "best_cost": min(costs),
                "mean_cost": mean(costs),
                "mean_improvement": mean(improvements),
                "best_gap_to_exact_percent": "" if not gaps else min(gaps),
                "mean_gap_to_exact_percent": "" if not gaps else mean(gaps),
                "mean_evaluations": mean(float(row["evaluations"]) for row in group),
                "mean_complete_evaluations": mean(float(row.get("complete_evaluations", 0)) for row in group),
                "mean_fixed_route_dp_calls": mean(float(row.get("fixed_route_dp_calls", 0)) for row in group),
                "mean_fixed_route_dp_states": mean(float(row.get("fixed_route_dp_states", 0)) for row in group),
                "mean_fixed_route_dp_wall_s": mean(float(row.get("fixed_route_dp_wall_s", 0)) for row in group),
                "mean_fixed_route_dp_cpu_s": mean(float(row.get("fixed_route_dp_cpu_s", 0)) for row in group),
                "mean_fixed_route_dp_objective_evaluations": mean(
                    float(row.get("fixed_route_dp_objective_evaluations", 0)) for row in group
                ),
                "mean_time_s": mean(float(row["elapsed_s"]) for row in group),
                "budget_exhausted_runs": sum(1 for row in group if str(row["budget_exhausted"]) == "True"),
                "over_budget_runs": sum(1 for row in group if str(row["over_budget"]) == "True"),
                "work_units_kind": first["work_units_kind"],
                "parameter_signature": first["parameter_signature"],
                "evidence_label": first["evidence_label"],
                "analysis_scope": first["analysis_scope"],
                "budget_note": first["budget_note"],
            }
        )
    return summaries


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
                "mean_complete_evaluations": mean(float(row.get("complete_evaluations", 0)) for row in group),
                "mean_fixed_route_dp_calls": mean(float(row.get("fixed_route_dp_calls", 0)) for row in group),
                "mean_fixed_route_dp_states": mean(float(row.get("fixed_route_dp_states", 0)) for row in group),
                "mean_fixed_route_dp_wall_s": mean(float(row.get("fixed_route_dp_wall_s", 0)) for row in group),
                "mean_fixed_route_dp_cpu_s": mean(float(row.get("fixed_route_dp_cpu_s", 0)) for row in group),
                "mean_fixed_route_dp_objective_evaluations": mean(
                    float(row.get("fixed_route_dp_objective_evaluations", 0)) for row in group
                ),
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
