#!/usr/bin/env python3
"""Execute Phase 10 exact-anchor rows from the generated variation manifest."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import csv
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import signal
import subprocess
import sys
from time import perf_counter
from typing import Any, Iterator


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from graph_optimization.cars import CarsInstance, Solution, rental_segments, solution_cost, validate_solution  # noqa: E402
from graph_optimization.exact import solve_exact_dp_with_solution  # noqa: E402
from graph_optimization.parser import read_car_file  # noqa: E402
from graph_optimization.variants import (  # noqa: E402
    apply_asymmetric_travel_definition,
    apply_city_car_availability_definition,
    apply_return_set_definition,
    apply_topology_return_cost_definition,
    asymmetric_travel_scenario_from_mapping,
    city_car_availability_scenario,
    return_set_scenario,
    return_set_scenario_from_mapping,
    topology_return_cost_scenario_from_mapping,
    with_returnable_cities,
)
from validate_phase10_variation_suite import DEFAULT_MANIFEST, validate_phase10_suite  # noqa: E402


DEFAULT_RAW = ROOT / "experiments" / "runs" / "phase10_exact_anchor_results.csv"
DEFAULT_SUMMARY = ROOT / "experiments" / "runs" / "phase10_exact_anchor_summary.json"
DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase10_exact_anchor_execution_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE10_EXACT_ANCHORS.md"
PROTOCOL_LABEL = "phase10_exact_anchor_execution_v1"
SCHEMA_VERSION = "phase10_exact_anchor_results_v1"
DEFAULT_EXECUTION_SUITES = ("tiny_exact",)

FIELDNAMES = [
    "schema_version",
    "protocol_label",
    "analysis_scope",
    "suite",
    "axis",
    "scenario",
    "scenario_source",
    "instance_path",
    "instance_name",
    "cities",
    "cars",
    "exact_policy",
    "max_states",
    "returnable_count",
    "returnable_cities_json",
    "restricted_availability_city_count",
    "scenario_override_count",
    "status",
    "error_type",
    "error_message",
    "exact_cost",
    "states",
    "elapsed_s",
    "wall_time_s",
    "solution_tour_json",
    "solution_cars_json",
    "segment_count",
    "same_type_reused",
    "segment_signature_json",
    "work_units_kind",
    "evidence_label",
    "claim_scope",
    "final_holdout_unlocked",
    "commit_sha",
]


@dataclass(frozen=True)
class AnchorExecution:
    raw_rows: list[dict[str, str]]
    selected_manifest_rows: list[dict[str, str]]
    summary: dict[str, Any]
    protocol: dict[str, Any]
    report: str


class RowTimeoutError(RuntimeError):
    """Raised when one exact-anchor row exceeds the requested wall-clock cap."""


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = run_phase10_exact_anchors(
        manifest_path=Path(args.manifest),
        suites=tuple(args.suite),
        axes=tuple(args.axis),
        scenarios=tuple(args.scenario),
        instances=tuple(args.instance),
        limit_rows=args.limit_rows,
        raw_path=Path(args.output),
        summary_path=Path(args.summary),
        protocol_path=Path(args.protocol),
        report_path=Path(args.report),
        generated_on=args.generated_on,
        per_row_timeout_s=args.per_row_timeout_s,
        retry_error_rows=args.retry_error_rows,
        max_states_override=args.max_states_override,
        force=args.force,
        dry_run=args.dry_run,
    )
    if args.json:
        print(json.dumps(result.summary, indent=2, sort_keys=True))
    elif args.dry_run:
        print(f"phase10 exact-anchor dry-run selected rows: {len(result.selected_manifest_rows)}")
    else:
        print(f"wrote {len(result.raw_rows)} raw rows to {_display(Path(args.output))}")
        print(f"wrote summary to {_display(Path(args.summary))}")
        print(f"wrote protocol to {_display(Path(args.protocol))}")
        print(f"wrote report to {_display(Path(args.report))}")
        if result.summary["error_rows"]:
            print(f"warning: {result.summary['error_rows']} row(s) ended with status=error")
    return 0 if not result.summary["error_rows"] else 2


def run_phase10_exact_anchors(
    *,
    manifest_path: Path = DEFAULT_MANIFEST,
    suites: tuple[str, ...] = DEFAULT_EXECUTION_SUITES,
    axes: tuple[str, ...] = (),
    scenarios: tuple[str, ...] = (),
    instances: tuple[str, ...] = (),
    limit_rows: int | None = None,
    raw_path: Path = DEFAULT_RAW,
    summary_path: Path = DEFAULT_SUMMARY,
    protocol_path: Path = DEFAULT_PROTOCOL,
    report_path: Path = DEFAULT_REPORT,
    generated_on: str | None = None,
    per_row_timeout_s: int = 0,
    retry_error_rows: bool = False,
    max_states_override: int | None = None,
    force: bool = False,
    dry_run: bool = False,
) -> AnchorExecution:
    suite_validation = validate_phase10_suite(manifest_path=manifest_path)
    if suite_validation.issue_count:
        raise RuntimeError(
            "Phase 10 variation suite must validate before exact-anchor execution: "
            + "; ".join(suite_validation.issues[:5])
        )

    manifest_rows = _read_csv(manifest_path)
    selected = select_manifest_rows(manifest_rows, suites=suites, axes=axes, scenarios=scenarios, instances=instances)
    existing_rows = _read_csv_if_exists(raw_path)
    existing_by_key = {_row_key(row): row for row in existing_rows}
    if retry_error_rows and not force:
        selected = _select_existing_error_rows(selected, existing_by_key)
    if limit_rows is not None:
        selected = selected[:limit_rows]
    if not selected:
        raise ValueError("no Phase 10 exact-anchor manifest rows selected")

    if dry_run:
        summary = _summary_model(
            raw_rows=[],
            selected_rows=selected,
            manifest_rows=manifest_rows,
            generated_on=generated_on or date.today().isoformat(),
            manifest_path=manifest_path,
            raw_path=raw_path,
        )
        protocol = _protocol_model(summary, manifest_path=manifest_path, raw_path=raw_path, summary_path=summary_path, report_path=report_path)
        return AnchorExecution([], selected, summary, protocol, _render_report(summary))

    commit_sha = _commit_sha()
    new_rows: list[dict[str, str]] = []
    rerun_keys: set[tuple[str, str, str, str]] = set()
    for index, row in enumerate(selected, start=1):
        key = _row_key(row)
        existing_row = existing_by_key.get(key)
        should_retry_error = retry_error_rows and existing_row is not None and existing_row.get("status") != "ok"
        if existing_row is not None and not force and not should_retry_error:
            continue
        executed = execute_manifest_row(
            row,
            analysis_scope="phase10_exact_anchor_execution",
            commit_sha=commit_sha,
            per_row_timeout_s=per_row_timeout_s,
            max_states_override=max_states_override,
            warm_start_rows=existing_rows + new_rows,
        )
        new_rows.append(executed)
        rerun_keys.add(key)
        print(
            f"[{index}/{len(selected)}] {executed['suite']} {executed['axis']} "
            f"{executed['scenario']} {executed['instance_name']}: {executed['status']} "
            f"{executed['exact_cost'] or executed['error_type']}",
            flush=True,
        )

    selected_keys = {_row_key(row) for row in selected}
    preserved_rows = [
        row for row in existing_rows
        if _row_key(row) not in selected_keys
    ]
    resumed_rows = [
        row for row in existing_rows
        if not force and _row_key(row) in selected_keys and _row_key(row) not in rerun_keys
    ]
    raw_rows = preserved_rows + resumed_rows + new_rows
    raw_rows.sort(key=lambda row: (row["suite"], row["axis"], row["scenario"], row["instance_path"]))

    raw_path.parent.mkdir(parents=True, exist_ok=True)
    _write_csv(raw_path, raw_rows)
    summary = _summary_model(
        raw_rows=raw_rows,
        selected_rows=selected,
        manifest_rows=manifest_rows,
        generated_on=generated_on or date.today().isoformat(),
        manifest_path=manifest_path,
        raw_path=raw_path,
    )
    protocol = _protocol_model(
        summary,
        manifest_path=manifest_path,
        raw_path=raw_path,
        summary_path=summary_path,
        report_path=report_path,
    )
    report = _render_report(summary)

    summary_path.parent.mkdir(parents=True, exist_ok=True)
    protocol_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    _write_json(summary_path, summary)
    protocol["artifact_checksums"] = {
        "manifest": {"path": _display(manifest_path), "sha256": _sha256_file(manifest_path)},
        "raw_results": {"path": _display(raw_path), "sha256": _sha256_file(raw_path)},
        "summary": {"path": _display(summary_path), "sha256": _sha256_file(summary_path)},
    }
    protocol["phase10_exact_anchor_sha256_without_self"] = _sha256_json_payload(
        protocol,
        self_key="phase10_exact_anchor_sha256_without_self",
    )
    _write_json(protocol_path, protocol)
    report_path.write_text(report, encoding="utf-8")
    return AnchorExecution(raw_rows, selected, summary, protocol, report)


def select_manifest_rows(
    rows: list[dict[str, str]],
    *,
    suites: tuple[str, ...] = DEFAULT_EXECUTION_SUITES,
    axes: tuple[str, ...] = (),
    scenarios: tuple[str, ...] = (),
    instances: tuple[str, ...] = (),
) -> list[dict[str, str]]:
    suite_filter = set(suites or DEFAULT_EXECUTION_SUITES)
    axis_filter = set(axes)
    scenario_filter = set(scenarios)
    instance_filter = set(instances)
    selected = [
        row
        for row in rows
        if row.get("exact_policy") == "required"
        and row.get("suite") in suite_filter
        and (not axis_filter or row.get("axis") in axis_filter)
        and (not scenario_filter or row.get("scenario") in scenario_filter)
        and (not instance_filter or row.get("instance_path") in instance_filter or Path(row.get("instance_path", "")).stem in instance_filter)
    ]
    selected.sort(key=lambda row: (row["suite"], row["axis"], row["scenario"], row["instance_path"]))
    return selected


def _select_existing_error_rows(
    rows: list[dict[str, str]],
    existing_by_key: dict[tuple[str, str, str, str], dict[str, str]],
) -> list[dict[str, str]]:
    selected: list[dict[str, str]] = []
    for row in rows:
        existing = existing_by_key.get(_row_key(row))
        if existing is not None and existing.get("status") != "ok":
            selected.append(row)
    return selected


def execute_manifest_row(
    row: dict[str, str],
    *,
    analysis_scope: str,
    commit_sha: str,
    per_row_timeout_s: int = 0,
    max_states_override: int | None = None,
    warm_start_rows: list[dict[str, str]] | None = None,
) -> dict[str, str]:
    started = perf_counter()
    effective_max_states = int(max_states_override) if max_states_override is not None else int(row["max_states"])
    base_row = _base_output_row(
        row,
        analysis_scope=analysis_scope,
        commit_sha=commit_sha,
        max_states=effective_max_states,
    )
    try:
        variant, metadata = variant_for_manifest_row(row)
        base_row.update(
            {
                "instance_name": variant.name,
                "cities": str(variant.n_cities),
                "cars": str(variant.n_cars),
                "returnable_count": str(len(variant.returnable_cities or frozenset())),
                "returnable_cities_json": json.dumps(sorted(variant.returnable_cities or frozenset())),
                "restricted_availability_city_count": str(_restricted_availability_city_count(variant)),
                "scenario_override_count": str(metadata.get("scenario_override_count", 0)),
            }
        )
        warm_start = _warm_start_solution_for_variant(
            variant,
            instance_path=row["instance_path"],
            rows=warm_start_rows or [],
        )
        with _row_time_limit(per_row_timeout_s):
            result = solve_exact_dp_with_solution(
                variant,
                max_states=effective_max_states,
                initial_solution=warm_start,
            )
        if result.solution is None:
            raise RuntimeError("exact DP returned no solution")
        errors = validate_solution(variant, result.solution)
        if errors:
            raise RuntimeError("exact DP returned infeasible solution: " + "; ".join(errors))
        checked_cost = solution_cost(variant, result.solution)
        if abs(checked_cost - result.cost) > 1e-9:
            raise RuntimeError(f"solution cost mismatch: solution={checked_cost}, exact={result.cost}")
        segments = rental_segments(result.solution)
        base_row.update(
            {
                "status": "ok",
                "exact_cost": _format_number(result.cost),
                "states": str(result.states),
                "elapsed_s": f"{result.elapsed_s:.6f}",
                "wall_time_s": f"{perf_counter() - started:.6f}",
                "solution_tour_json": json.dumps(list(result.solution.tour)),
                "solution_cars_json": json.dumps(list(result.solution.cars)),
                "segment_count": str(len(segments)),
                "same_type_reused": str(_has_reused_car_type(result.solution)).lower(),
                "segment_signature_json": json.dumps(_segment_signature(result.solution), sort_keys=True),
            }
        )
    except RowTimeoutError as error:
        base_row.update(_error_fields("row_timeout", str(error), started))
    except Exception as error:  # noqa: BLE001 - row-level execution must record failures and continue.
        base_row.update(_error_fields(type(error).__name__, str(error), started))
    return base_row


def _warm_start_solution_for_variant(
    variant: CarsInstance,
    *,
    instance_path: str,
    rows: list[dict[str, str]],
) -> Solution | None:
    best_solution: Solution | None = None
    best_cost = float("inf")
    for row in rows:
        if row.get("status") != "ok" or row.get("instance_path") != instance_path:
            continue
        try:
            tour = tuple(int(city) for city in json.loads(row.get("solution_tour_json", "")))
            cars = tuple(int(car) for car in json.loads(row.get("solution_cars_json", "")))
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
        candidate = Solution(tour=tour, cars=cars)
        if validate_solution(variant, candidate):
            continue
        cost = solution_cost(variant, candidate)
        if cost < best_cost:
            best_cost = cost
            best_solution = candidate
    return best_solution


def variant_for_manifest_row(row: dict[str, str]) -> tuple[CarsInstance, dict[str, Any]]:
    instance_path = ROOT / row["instance_path"]
    base = read_car_file(instance_path).instance
    axis = row["axis"]
    scenario = row["scenario"]
    if axis == "return_set_variation":
        definition = _return_set_definition(base, scenario)
        return apply_return_set_definition(base, definition), {"scenario_override_count": 0}
    if axis == "city_car_availability":
        definition = city_car_availability_scenario(base, scenario)
        return apply_city_car_availability_definition(base, definition), {"scenario_override_count": 0}
    if axis == "asymmetric_travel":
        definition = asymmetric_travel_scenario_from_mapping(
            base,
            _selected_scenario_mapping(ROOT / row["scenario_source"], scenario),
            source=row["scenario_source"],
        )
        return apply_asymmetric_travel_definition(base, definition), {
            "scenario_override_count": definition.override_count,
        }
    if axis == "topology_return_cost":
        definition = topology_return_cost_scenario_from_mapping(
            base,
            _selected_scenario_mapping(ROOT / row["scenario_source"], scenario),
            source=row["scenario_source"],
        )
        return apply_topology_return_cost_definition(base, definition), {
            "scenario_override_count": definition.override_count,
        }
    if axis == "reuse_incentive":
        if scenario == "all_return_reuse_optimum":
            return (
                with_returnable_cities(base, range(1, base.n_cities + 1), name_suffix=scenario),
                {"scenario_override_count": 0},
            )
        if scenario == "paper_odd_restricts_reuse":
            return (
                with_returnable_cities(base, range(1, base.n_cities + 1, 2), name_suffix=scenario),
                {"scenario_override_count": 0},
            )
        raise ValueError(f"unknown reuse_incentive scenario: {scenario}")
    raise ValueError(f"unknown Phase 10 axis: {axis}")


def _return_set_definition(instance: CarsInstance, scenario: str) -> Any:
    try:
        return return_set_scenario(instance, scenario)
    except ValueError:
        return return_set_scenario_from_mapping(
            instance,
            {
                "name": scenario,
                "returnable_rule": scenario,
                "description": f"Dynamic return-set rule {scenario}.",
            },
        )


def _selected_scenario_mapping(path: Path, scenario: str) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    for item in data.get("scenarios", []):
        if isinstance(item, dict) and item.get("name") == scenario:
            return item
    raise ValueError(f"scenario {scenario!r} not found in {_display(path)}")


def _base_output_row(
    row: dict[str, str],
    *,
    analysis_scope: str,
    commit_sha: str,
    max_states: int | None = None,
) -> dict[str, str]:
    return {
        "schema_version": SCHEMA_VERSION,
        "protocol_label": PROTOCOL_LABEL,
        "analysis_scope": analysis_scope,
        "suite": row["suite"],
        "axis": row["axis"],
        "scenario": row["scenario"],
        "scenario_source": row["scenario_source"],
        "instance_path": row["instance_path"],
        "instance_name": Path(row["instance_path"]).stem,
        "cities": row.get("n_cities", ""),
        "cars": row.get("n_cars", ""),
        "exact_policy": row["exact_policy"],
        "max_states": str(max_states if max_states is not None else row["max_states"]),
        "returnable_count": "",
        "returnable_cities_json": "",
        "restricted_availability_city_count": "",
        "scenario_override_count": "",
        "status": "error",
        "error_type": "",
        "error_message": "",
        "exact_cost": "",
        "states": "",
        "elapsed_s": "",
        "wall_time_s": "",
        "solution_tour_json": "",
        "solution_cars_json": "",
        "segment_count": "",
        "same_type_reused": "",
        "segment_signature_json": "",
        "work_units_kind": "dp_states",
        "evidence_label": "new_variant_exact_result",
        "claim_scope": "Phase 10 exact anchors for generated variation rows; no final holdout.",
        "final_holdout_unlocked": "false",
        "commit_sha": commit_sha,
    }


def _error_fields(error_type: str, error_message: str, started: float) -> dict[str, str]:
    return {
        "status": "error",
        "error_type": error_type,
        "error_message": error_message[:500],
        "wall_time_s": f"{perf_counter() - started:.6f}",
    }


def _summary_model(
    *,
    raw_rows: list[dict[str, str]],
    selected_rows: list[dict[str, str]],
    manifest_rows: list[dict[str, str]],
    generated_on: str,
    manifest_path: Path,
    raw_path: Path,
) -> dict[str, Any]:
    execution_suites = tuple(sorted({row["suite"] for row in raw_rows} or {row["suite"] for row in selected_rows}))
    required_rows = select_manifest_rows(manifest_rows, suites=execution_suites)
    required_keys = {_row_key(row) for row in required_rows}
    raw_keys = {_row_key(row) for row in raw_rows}
    ok_rows = [row for row in raw_rows if row.get("status") == "ok"]
    error_rows = [row for row in raw_rows if row.get("status") != "ok"]
    error_type_counts = _count_by([row for row in error_rows if row.get("error_type")], "error_type")
    missing = required_keys - raw_keys
    total_states = sum(int(row["states"]) for row in ok_rows if row.get("states"))
    complete_suites = _complete_suites(required_rows, raw_rows)
    pending_by_suite = _pending_required_rows_by_suite(required_rows, raw_rows)
    error_by_suite = _error_rows_by_suite(raw_rows)
    if {"tiny_exact", "small_certified"} <= set(complete_suites):
        status = "tiny_and_small_exact_anchors_complete"
    elif "tiny_exact" in complete_suites and ("small_certified" in pending_by_suite or error_by_suite.get("small_certified", 0)):
        status = "tiny_exact_complete_small_certified_partial"
    elif complete_suites == ["tiny_exact"]:
        status = "tiny_exact_anchor_execution_validated_small_certified_pending"
    elif raw_rows:
        status = "partial_or_failed"
    else:
        status = "not_executed"
    small_missing = pending_by_suite.get("small_certified", 0)
    small_errors = error_by_suite.get("small_certified", 0)
    small_ok = sum(1 for row in ok_rows if row.get("suite") == "small_certified")
    if "small_certified" in complete_suites:
        small_status = "exact_anchors_complete"
    elif small_ok or small_errors or small_missing:
        small_status = "partial_or_capped_exact_anchor_ledger"
    else:
        small_status = "pending_not_executed_by_this_protocol"
    return {
        "schema_version": "phase10_exact_anchor_summary_v1",
        "protocol_label": PROTOCOL_LABEL,
        "date": generated_on,
        "execution_suites": list(execution_suites),
        "complete_suites": complete_suites,
        "selected_manifest_rows": len(selected_rows),
        "required_rows_for_execution_suites": len(required_rows),
        "covered_required_rows": len(required_keys & raw_keys),
        "raw_rows": len(raw_rows),
        "ok_rows": len(ok_rows),
        "error_rows": len(error_rows),
        "missing_rows": len(missing),
        "pending_required_rows_by_suite": pending_by_suite,
        "error_rows_by_suite": error_by_suite,
        "error_type_counts": error_type_counts,
        "error_row_details": _error_row_details(error_rows),
        "total_dp_states": total_states,
        "suite_counts": _count_by(raw_rows, "suite"),
        "axis_counts": _count_by(raw_rows, "axis"),
        "status_counts": _count_by(raw_rows, "status"),
        "phase10_exact_anchor_status": status,
        "small_certified_status": small_status,
        "manifest": _display(manifest_path),
        "raw_results": _display(raw_path),
        "manifest_sha256": _sha256_file(manifest_path),
        "final_holdout_unlocked": False,
        "anti_claims": [
            "These are Phase 10 generated-variation exact anchors, not SBPO reproduction rows.",
            "The final holdout remains locked and uninspected.",
            "Rows with status=error are capped/failed attempts, not certified exact anchors.",
            "Missing rows remain pending unless a later resumable run covers them.",
        ],
    }


def _protocol_model(
    summary: dict[str, Any],
    *,
    manifest_path: Path,
    raw_path: Path,
    summary_path: Path,
    report_path: Path,
) -> dict[str, Any]:
    return {
        "protocol_label": PROTOCOL_LABEL,
        "date": summary["date"],
        "status": "executed",
        "phase": 10,
        "purpose": "Execute exact-DP anchors for selected required rows in the Phase 10 generated variation manifest.",
        "claim_scope": "generated-variation exact-anchor evidence only; no final-holdout execution or inspection",
        "evidence_label": "new_variant_exact_result",
        "validation_track": {
            "primary_track": "phase10_generated_variation_suite",
            "instance_class": "generated_witness_historical_noneuclidean_and_synthetic_euclidean_variant",
            "euclidean_status": "historical euclidean excluded/unresolved; synthetic euclidean is diagnostic variant evidence only",
        },
        "work_units_kind": "dp_states",
        "source_protocol": "experiments/protocols/phase10_generated_variation_suite_v1.json",
        "execution_suites": summary["execution_suites"],
        "exact_reference_policy": {
            "skip_exact": False,
            "selected_manifest_rows": summary["selected_manifest_rows"],
            "covered_required_rows": summary["covered_required_rows"],
            "small_certified_status": summary["small_certified_status"],
            "forbidden_claims": [
                "Do not report final-holdout performance.",
                "Do not claim pending suites have exact gaps.",
                "Do not compare generated-variation rows to SBPO optima as reproduced historical evidence.",
            ],
        },
        "final_holdout_policy": {
            "locked": True,
            "execution_allowed": False,
            "performance_inspection_allowed": False,
            "unlock_allowed_by_this_protocol": False,
        },
        "outputs_after_execution": {
            "raw_results": _display(raw_path),
            "summary": _display(summary_path),
            "report": _display(report_path),
        },
        "execution_summary": {
            "phase10_exact_anchor_status": summary["phase10_exact_anchor_status"],
            "raw_rows": summary["raw_rows"],
            "ok_rows": summary["ok_rows"],
            "error_rows": summary["error_rows"],
            "missing_rows": summary["missing_rows"],
            "complete_suites": summary["complete_suites"],
            "pending_required_rows_by_suite": summary["pending_required_rows_by_suite"],
            "error_rows_by_suite": summary["error_rows_by_suite"],
            "error_type_counts": summary.get("error_type_counts", {}),
            "error_row_details": summary.get("error_row_details", []),
            "total_dp_states": summary["total_dp_states"],
            "final_holdout_status": "locked_unexecuted_uninspected",
        },
        "recommended_commands": [
            f"python scripts/run_phase10_exact_anchors.py --suite tiny_exact --generated-on {summary['date']} --per-row-timeout-s 60 --force",
            f"python scripts/run_phase10_exact_anchors.py --suite small_certified --generated-on {summary['date']} --per-row-timeout-s 120",
            f"python scripts/run_phase10_exact_anchors.py --suite small_certified --retry-error-rows --max-states-override 50000000 --per-row-timeout-s 600 --generated-on {summary['date']}",
            "python scripts/validate_phase10_exact_anchors.py --json",
        ],
        "required_phases": [
            {
                "name": "selected_exact_anchor_execution",
                "required": True,
                "minimum_evidence": [
                    "all selected manifest rows have one raw ledger row",
                    "status=ok rows validate solution costs under the scenario variant",
                    "status=error rows carry error_type/error_message and no exact-cost claim",
                    "final holdout remains locked",
                ],
            },
            {
                "name": "small_certified_followup",
                "required": "covered_if_in_execution_suites",
                "minimum_evidence": [
                    "run or explicitly cap small_certified rows in a later resumable protocol",
                    "do not claim small-certified exact gaps until included rows are ok",
                ],
            },
        ],
        "inputs": {
            "manifest": _display(manifest_path),
        },
    }


def _render_report(summary: dict[str, Any]) -> str:
    suite_counts = summary.get("suite_counts", {})
    axis_counts = summary.get("axis_counts", {})
    error_type_counts = summary.get("error_type_counts", {})
    lines = [
        "# Phase 10 Exact Anchors",
        "",
        f"Generated: {summary['date']}",
        "",
        "## Scope and Anti-Claims",
        "",
        "This report records exact-DP anchors for selected Phase 10 generated-variation rows. "
        "It is not SBPO reproduction evidence, and the final holdout remains locked.",
        "",
        "- Historical `data/instances` files are read-only inputs.",
        "- Generated-variation exact costs are local variant evidence.",
        "- Rows with `status=error` are capped or failed attempts, not certified exact anchors.",
        "- Final-holdout execution and performance inspection are not allowed by this protocol.",
        "",
        "## Execution Scope",
        "",
        f"- Execution suites: `{', '.join(summary['execution_suites'])}`.",
        f"- Complete suites: `{', '.join(summary['complete_suites']) if summary['complete_suites'] else 'none'}`.",
        f"- Last selected manifest rows: `{summary['selected_manifest_rows']}`.",
        f"- Required rows for execution suites: `{summary['required_rows_for_execution_suites']}`.",
        f"- Covered required rows: `{summary['covered_required_rows']}`.",
        f"- Small-certified status: `{summary['small_certified_status']}`.",
        "",
        "## Result Counts",
        "",
        f"- Raw rows: `{summary['raw_rows']}`.",
        f"- OK rows: `{summary['ok_rows']}`.",
        f"- Error rows: `{summary['error_rows']}`.",
        f"- Missing rows: `{summary['missing_rows']}`.",
        f"- Total DP states: `{summary['total_dp_states']}`.",
        "",
    ]
    if error_type_counts:
        lines.extend(
            [
                "### Error Type Counts",
                "",
                "| error_type | rows |",
                "|---|---:|",
            ]
        )
        lines.extend(
            f"| `{error_type}` | {count} |" for error_type, count in sorted(error_type_counts.items())
        )
        lines.append("")
    if summary.get("error_row_details"):
        lines.extend(
            [
                "### Residual Error Rows",
                "",
                "| suite | axis | scenario | instance | error_type | max_states | wall_time_s | message |",
                "|---|---|---|---|---|---:|---:|---|",
            ]
        )
        for row in summary["error_row_details"]:
            lines.append(
                "| "
                + " | ".join(
                    [
                        _markdown_cell(row["suite"]),
                        _markdown_cell(row["axis"]),
                        _markdown_cell(row["scenario"]),
                        _markdown_cell(row["instance_name"]),
                        _markdown_cell(row["error_type"]),
                        _markdown_cell(str(row["max_states"])),
                        _markdown_cell(str(row["wall_time_s"])),
                        _markdown_cell(row["error_message"]),
                    ]
                )
                + " |"
            )
        lines.append("")
    lines.extend(
        [
            "## Suite Counts",
        "",
        "| suite | rows |",
        "|---|---:|",
        ]
    )
    lines.extend(f"| {suite} | {count} |" for suite, count in sorted(suite_counts.items()))
    lines.extend(["", "## Axis Counts", "", "| axis | rows |", "|---|---:|"])
    lines.extend(f"| {axis} | {count} |" for axis, count in sorted(axis_counts.items()))
    lines.extend(
        [
            "",
            "## Exact Anchor Outputs",
            "",
            f"- Raw CSV: `{summary['raw_results']}`",
            "- Summary JSON: `experiments/runs/phase10_exact_anchor_summary.json`",
            "- Protocol: `experiments/protocols/phase10_exact_anchor_execution_v1.json`",
            "",
            "## Validation Evidence",
            "",
            f"- `python scripts/run_phase10_exact_anchors.py --suite tiny_exact --generated-on {summary['date']} --per-row-timeout-s 60 --force --json`",
            f"- `python scripts/run_phase10_exact_anchors.py --suite small_certified --generated-on {summary['date']} --per-row-timeout-s 120 --json`",
            f"- `python scripts/run_phase10_exact_anchors.py --suite small_certified --retry-error-rows --max-states-override 50000000 --per-row-timeout-s 600 --generated-on {summary['date']} --json`",
            "- `python scripts/validate_phase10_exact_anchors.py --json`",
            "",
            "## Remaining Work",
            "",
        ]
    )
    if summary["error_rows"] or summary["missing_rows"]:
        lines.append(
            "- Revisit capped or missing `small_certified` rows only with `--retry-error-rows`, "
            "a larger exact-DP cap, or an improved exact solver."
        )
    else:
        lines.append("- No capped/error rows remain in the `tiny_exact` or `small_certified` exact-anchor suites.")
    lines.extend(
        [
            "- Keep `medium` and `large` rows diagnostic until compatible exact anchors are created.",
            "- Keep the final holdout locked until a separate unlock gate exists.",
            "",
            f"Phase 10 exact-anchor status: `{summary['phase10_exact_anchor_status']}`.",
            "",
        ]
    )
    return "\n".join(lines)


def _restricted_availability_city_count(instance: CarsInstance) -> int:
    return sum(
        1
        for city in range(1, instance.n_cities + 1)
        if len(instance.available_cars(city)) < instance.n_cars
    )


def _has_reused_car_type(solution: Solution) -> bool:
    counts: dict[int, int] = {}
    for segment in rental_segments(solution):
        counts[segment.car] = counts.get(segment.car, 0) + 1
    return any(count >= 2 for count in counts.values())


def _segment_signature(solution: Solution) -> list[dict[str, int]]:
    return [
        {
            "car": segment.car,
            "pickup_city": segment.pickup_city,
            "dropoff_city": segment.dropoff_city,
            "edge_count": segment.edge_count,
        }
        for segment in rental_segments(solution)
    ]


@contextmanager
def _row_time_limit(seconds: int) -> Iterator[None]:
    if seconds <= 0:
        yield
        return

    def _handle_timeout(_signum: int, _frame: Any) -> None:
        raise RowTimeoutError(f"row exceeded per_row_timeout_s={seconds}")

    previous = signal.signal(signal.SIGALRM, _handle_timeout)
    signal.setitimer(signal.ITIMER_REAL, float(seconds))
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0.0)
        signal.signal(signal.SIGALRM, previous)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _read_csv_if_exists(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    return _read_csv(path)


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")


def _row_key(row: dict[str, str]) -> tuple[str, str, str, str]:
    return (row["suite"], row["axis"], row["scenario"], row["instance_path"])


def _count_by(rows: list[dict[str, str]], field: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        key = row.get(field, "")
        counts[key] = counts.get(key, 0) + 1
    return counts


def _error_row_details(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    return [
        {
            "suite": row.get("suite", ""),
            "axis": row.get("axis", ""),
            "scenario": row.get("scenario", ""),
            "instance_path": row.get("instance_path", ""),
            "instance_name": row.get("instance_name", ""),
            "max_states": row.get("max_states", ""),
            "error_type": row.get("error_type", ""),
            "error_message": row.get("error_message", ""),
            "wall_time_s": row.get("wall_time_s", ""),
        }
        for row in rows
    ]


def _markdown_cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def _complete_suites(required_rows: list[dict[str, str]], raw_rows: list[dict[str, str]]) -> list[str]:
    raw_by_key = {_row_key(row): row for row in raw_rows}
    complete: list[str] = []
    for suite in sorted({row["suite"] for row in required_rows}):
        suite_required = [row for row in required_rows if row["suite"] == suite]
        if suite_required and all(raw_by_key.get(_row_key(row), {}).get("status") == "ok" for row in suite_required):
            complete.append(suite)
    return complete


def _pending_required_rows_by_suite(
    required_rows: list[dict[str, str]],
    raw_rows: list[dict[str, str]],
) -> dict[str, int]:
    raw_keys = {_row_key(row) for row in raw_rows}
    counts: dict[str, int] = {}
    for row in required_rows:
        if _row_key(row) not in raw_keys:
            counts[row["suite"]] = counts.get(row["suite"], 0) + 1
    return counts


def _error_rows_by_suite(raw_rows: list[dict[str, str]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in raw_rows:
        if row.get("status") != "ok":
            counts[row["suite"]] = counts.get(row["suite"], 0) + 1
    return counts


def _format_number(value: float) -> str:
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return f"{value:.12g}"


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_json_payload(payload: dict[str, Any], *, self_key: str) -> str:
    clone = dict(payload)
    clone.pop(self_key, None)
    serialized = json.dumps(clone, sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _commit_sha() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    parser.add_argument("--suite", action="append", default=[], help="Suite to execute. Defaults to tiny_exact.")
    parser.add_argument("--axis", action="append", default=[], help="Optional axis filter.")
    parser.add_argument("--scenario", action="append", default=[], help="Optional scenario filter.")
    parser.add_argument("--instance", action="append", default=[], help="Optional instance path or stem filter.")
    parser.add_argument("--limit-rows", type=int, default=None)
    parser.add_argument("--per-row-timeout-s", type=int, default=0, help="0 disables per-row wall-clock timeout.")
    parser.add_argument(
        "--retry-error-rows",
        action="store_true",
        help="When resuming, recompute selected existing rows whose current status is not ok.",
    )
    parser.add_argument(
        "--max-states-override",
        type=int,
        default=None,
        help="Override manifest max_states for newly executed rows; useful for capped residual retries.",
    )
    parser.add_argument("--output", default=str(DEFAULT_RAW))
    parser.add_argument("--summary", default=str(DEFAULT_SUMMARY))
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--generated-on", default=None)
    parser.add_argument("--force", action="store_true", help="Recompute selected rows instead of resuming.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if not args.suite:
        args.suite = list(DEFAULT_EXECUTION_SUITES)
    if args.limit_rows is not None and args.limit_rows < 1:
        parser.error("--limit-rows must be >= 1")
    if args.per_row_timeout_s < 0:
        parser.error("--per-row-timeout-s must be >= 0")
    if args.max_states_override is not None and args.max_states_override < 1:
        parser.error("--max-states-override must be >= 1")
    return args


if __name__ == "__main__":
    raise SystemExit(main())
