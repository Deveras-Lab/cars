#!/usr/bin/env python3
"""Validate DP-feasible non-euclidean CaRS optima against literature and SBPO values."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.exact import solve_exact_dp  # noqa: E402
from graph_optimization.parser import read_car_file  # noqa: E402


DEFAULT_TRUE_OPTIMA = ROOT / "data" / "published" / "literature_true_optima.csv"
DEFAULT_SBPO = ROOT / "data" / "published" / "sbpo2025_results.csv"
DEFAULT_INSTANCES_DIR = ROOT / "data" / "instances" / "noneuclidean"
DEFAULT_OUTPUT = ROOT / "experiments" / "runs" / "phase4_literature_true_optima_dp_validation.csv"
DEFAULT_MAX_CITIES = 13
DEFAULT_MAX_STATES = 5_000_000
EVIDENCE_LABEL = "validated_reproduction"
PATH_C_EVIDENCE_LABELS = "matches_true_optima_unrestricted;reproduced_paper_odd_returns"
ORACLE = "corrected_exact_dp"

OUTPUT_COLUMNS = [
    "instance",
    "class",
    "n_cities",
    "n_cars",
    "semantic_profile",
    "unrestricted_return_profile",
    "sbpo_return_profile",
    "true_optimum",
    "sbpo2025_value",
    "dp_unrestricted_cost",
    "dp_paper_odd_cost",
    "delta_sbpo_minus_true",
    "all_matches_true_optimum",
    "odd_matches_sbpo2025",
    "source",
    "table",
    "method",
    "proven",
    "oracle",
    "max_states",
    "states_unrestricted",
    "states_paper_odd",
    "elapsed_s_unrestricted",
    "elapsed_s_paper_odd",
    "evidence_label",
    "path_c_evidence_labels",
    "status",
]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    rows = validate_rows(
        true_optima_path=Path(args.true_optima),
        sbpo_path=Path(args.sbpo),
        instances_dir=Path(args.instances_dir),
        max_cities=args.max_cities,
        max_states=args.max_states,
        selected_instances=_split_instances(args.instances),
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    _write_rows(output, rows)
    failed = [row for row in rows if row["status"] != "ok"]
    print(f"wrote {_display(output)} with {len(rows)} rows")
    if failed:
        for row in failed:
            print(f"{row['instance']}: {row['status']}", file=sys.stderr)
        return 2
    return 0


def validate_rows(
    *,
    true_optima_path: Path = DEFAULT_TRUE_OPTIMA,
    sbpo_path: Path = DEFAULT_SBPO,
    instances_dir: Path = DEFAULT_INSTANCES_DIR,
    max_cities: int = DEFAULT_MAX_CITIES,
    max_states: int = DEFAULT_MAX_STATES,
    selected_instances: tuple[str, ...] = (),
) -> list[dict[str, str]]:
    true_rows = _read_csv(true_optima_path)
    sbpo_rows = {row["instance_id"]: row for row in _read_csv(sbpo_path)}
    selected = set(selected_instances)
    rows: list[dict[str, str]] = []
    for true_row in true_rows:
        if true_row["class"] != "noneuclidean":
            continue
        if int(true_row["n_cities"]) > max_cities:
            continue
        instance = true_row["instance"]
        if selected and instance not in selected:
            continue
        published = sbpo_rows.get(instance)
        if published is None:
            raise ValueError(f"{instance} is absent from {_display(sbpo_path)}")
        rows.append(_validate_instance(true_row, published, instances_dir, max_states=max_states))
    if selected and {row["instance"] for row in rows} != selected:
        missing = sorted(selected - {row["instance"] for row in rows})
        raise ValueError(f"selected instance(s) are absent from DP-feasible true optima: {missing}")
    return rows


def _validate_instance(
    true_row: dict[str, str],
    published: dict[str, str],
    instances_dir: Path,
    *,
    max_states: int,
) -> dict[str, str]:
    instance = true_row["instance"]
    true_optimum = int(true_row["true_optimum"])
    sbpo_value = int(published["reported_glpk_incumbent"])
    unrestricted = read_car_file(instances_dir / f"{instance}.car", returnable_rule="all").instance
    paper_odd = read_car_file(instances_dir / f"{instance}.car", returnable_rule="paper_odd").instance
    unrestricted_result = solve_exact_dp(unrestricted, max_states=max_states)
    paper_odd_result = solve_exact_dp(paper_odd, max_states=max_states)
    unrestricted_cost = _integer_cost(unrestricted_result.cost)
    paper_odd_cost = _integer_cost(paper_odd_result.cost)
    all_matches = unrestricted_cost == true_optimum
    odd_matches = paper_odd_cost == sbpo_value
    status = "ok" if all_matches and odd_matches else "failed"
    return {
        "instance": instance,
        "class": true_row["class"],
        "n_cities": true_row["n_cities"],
        "n_cars": true_row["n_cars"],
        "semantic_profile": true_row["semantic_profile"],
        "unrestricted_return_profile": "all",
        "sbpo_return_profile": "paper_odd",
        "true_optimum": str(true_optimum),
        "sbpo2025_value": str(sbpo_value),
        "dp_unrestricted_cost": str(unrestricted_cost),
        "dp_paper_odd_cost": str(paper_odd_cost),
        "delta_sbpo_minus_true": str(sbpo_value - true_optimum),
        "all_matches_true_optimum": str(all_matches).lower(),
        "odd_matches_sbpo2025": str(odd_matches).lower(),
        "source": true_row["source"],
        "table": true_row["table"],
        "method": true_row["method"],
        "proven": true_row["proven"],
        "oracle": ORACLE,
        "max_states": str(max_states),
        "states_unrestricted": str(unrestricted_result.states),
        "states_paper_odd": str(paper_odd_result.states),
        "elapsed_s_unrestricted": f"{unrestricted_result.elapsed_s:.6f}",
        "elapsed_s_paper_odd": f"{paper_odd_result.elapsed_s:.6f}",
        "evidence_label": EVIDENCE_LABEL,
        "path_c_evidence_labels": PATH_C_EVIDENCE_LABELS,
        "status": status,
    }


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--true-optima", default=str(DEFAULT_TRUE_OPTIMA))
    parser.add_argument("--sbpo", default=str(DEFAULT_SBPO))
    parser.add_argument("--instances-dir", default=str(DEFAULT_INSTANCES_DIR))
    parser.add_argument("--max-cities", type=int, default=DEFAULT_MAX_CITIES)
    parser.add_argument("--max-states", type=int, default=DEFAULT_MAX_STATES)
    parser.add_argument("--instances", default="", help="Optional comma-separated instance subset")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    return parser.parse_args(argv)


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"CSV does not exist: {_display(path)}")
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_rows(path: Path, rows: Iterable[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS, extrasaction="raise")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _split_instances(raw: str) -> tuple[str, ...]:
    return tuple(instance.strip() for instance in raw.split(",") if instance.strip())


def _integer_cost(cost: float) -> int:
    rounded = round(cost)
    if abs(cost - rounded) > 1e-9:
        raise ValueError(f"expected integral exact cost, got {cost!r}")
    return int(rounded)


def _display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    raise SystemExit(main())
