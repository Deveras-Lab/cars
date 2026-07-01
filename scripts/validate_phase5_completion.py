#!/usr/bin/env python3
"""Validate the Phase 5 memetic implementation gate without running heuristics."""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
import json
from pathlib import Path
import sys
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from graph_optimization.cars import INTENDED_CORRECTED, PAPER_ODD_RETURNS  # noqa: E402
from graph_optimization import memetic as memetic_module  # noqa: E402
from graph_optimization.memetic import (  # noqa: E402
    MEMETIC_CORRECTED,
    MEMETIC_PAPER_FAITHFUL,
    MemeticConfig,
    memetic_profile,
)


DEFAULT_REFERENCE_OPTIMA = ROOT / "data" / "processed" / "phase5_corrected_reference_optima.csv"
DEFAULT_PROFILE_SMOKE_PROTOCOL = ROOT / "experiments" / "protocols" / "phase5_memetic_profile_smoke_v1.json"
DEFAULT_BUDGET_PROBE_PROTOCOL = ROOT / "experiments" / "protocols" / "phase5_memetic_budget_probe_v1.json"
DEFAULT_HISTORICAL_ANCHOR_PROTOCOL = ROOT / "experiments" / "protocols" / "phase5_memetic_historical_anchor_30run_v1.json"
DEFAULT_PAPER_ANCHOR_RUNS = ROOT / "experiments" / "runs" / "phase5_memetic_paper_faithful_historical_anchor_30run_runs.csv"
DEFAULT_PAPER_ANCHOR_SUMMARY = ROOT / "experiments" / "runs" / "phase5_memetic_paper_faithful_historical_anchor_30run_summary.csv"
DEFAULT_CORRECTED_ANCHOR_RUNS = ROOT / "experiments" / "runs" / "phase5_memetic_corrected_historical_anchor_30run_runs.csv"
DEFAULT_CORRECTED_ANCHOR_SUMMARY = ROOT / "experiments" / "runs" / "phase5_memetic_corrected_historical_anchor_30run_summary.csv"

HISTORICAL_PROTOCOL_LABEL = "phase5_memetic_historical_anchor_30run_v1"
HISTORICAL_ANALYSIS_SCOPE = "phase5_memetic_historical_anchor_30run"
EVIDENCE_LABEL = "diagnostic_evidence"
DEFAULT_CONFIG = MemeticConfig()

EXPECTED_HISTORICAL_SUMMARIES = {
    ("memetic_paper_faithful", "Mauritania10n"): {
        "semantic_profile": PAPER_ODD_RETURNS,
        "returnable_rule": "paper_odd",
        "class": "noneuclidean",
        "exact_cost": "612.0",
        "paper_memetic_min": "612.0",
    },
    ("memetic_corrected", "Mauritania10n"): {
        "semantic_profile": INTENDED_CORRECTED,
        "returnable_rule": "all",
        "class": "noneuclidean",
        "exact_cost": "571.0",
        "paper_memetic_min": "",
    },
    ("memetic_corrected", "Egito9e_synth"): {
        "semantic_profile": INTENDED_CORRECTED,
        "returnable_rule": "all",
        "class": "synthetic_euclidean",
        "exact_cost": "347.0",
        "paper_memetic_min": "",
    },
}

REQUIRED_RESULT_COLUMNS = {
    "protocol_label",
    "algorithm",
    "algorithm_profile",
    "semantic_profile",
    "returnable_rule",
    "profile_claim_scope",
    "parameter_profile",
    "name",
    "class",
    "path",
    "cities",
    "cars",
    "run",
    "seed",
    "best_cost",
    "exact_cost",
    "gap_to_exact_percent",
    "population_size",
    "recombination_rate",
    "elite_rate",
    "iterations",
    "local_passes",
    "evaluations",
    "iterations_completed",
    "budget_exhausted",
    "budget_note",
    "exact_source",
    "exact_semantic_profile",
    "evidence_label",
    "analysis_scope",
    "status",
}


@dataclass(frozen=True)
class Phase5CompletionResult:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_completion(
        reference_optima=Path(args.reference_optima),
        profile_smoke_protocol=Path(args.profile_smoke_protocol),
        budget_probe_protocol=Path(args.budget_probe_protocol),
        historical_anchor_protocol=Path(args.historical_anchor_protocol),
        paper_anchor_runs=Path(args.paper_anchor_runs),
        paper_anchor_summary=Path(args.paper_anchor_summary),
        corrected_anchor_runs=Path(args.corrected_anchor_runs),
        corrected_anchor_summary=Path(args.corrected_anchor_summary),
    )
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase5 completion {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
        if result.issue_count > args.max_printed_issues:
            print(f"- ... {result.issue_count - args.max_printed_issues} additional issue(s) omitted")
    return 0 if result.issue_count == 0 else 2


def validate_completion(
    *,
    reference_optima: Path = DEFAULT_REFERENCE_OPTIMA,
    profile_smoke_protocol: Path = DEFAULT_PROFILE_SMOKE_PROTOCOL,
    budget_probe_protocol: Path = DEFAULT_BUDGET_PROBE_PROTOCOL,
    historical_anchor_protocol: Path = DEFAULT_HISTORICAL_ANCHOR_PROTOCOL,
    paper_anchor_runs: Path = DEFAULT_PAPER_ANCHOR_RUNS,
    paper_anchor_summary: Path = DEFAULT_PAPER_ANCHOR_SUMMARY,
    corrected_anchor_runs: Path = DEFAULT_CORRECTED_ANCHOR_RUNS,
    corrected_anchor_summary: Path = DEFAULT_CORRECTED_ANCHOR_SUMMARY,
) -> Phase5CompletionResult:
    issues: list[str] = []
    implementation = _validate_implementation_contracts(issues)
    references = _validate_reference_optima(reference_optima, issues)
    protocols = _validate_protocols(
        profile_smoke_protocol=profile_smoke_protocol,
        budget_probe_protocol=budget_probe_protocol,
        historical_anchor_protocol=historical_anchor_protocol,
        issues=issues,
    )
    historical_anchor = _validate_historical_anchor_outputs(
        paper_runs=paper_anchor_runs,
        paper_summary=paper_anchor_summary,
        corrected_runs=corrected_anchor_runs,
        corrected_summary=corrected_anchor_summary,
        issues=issues,
    )
    passed = not issues
    summary = {
        "completion_status": "phase5_memetic_complete" if passed else "not_complete",
        "phase5_gate_status": "passed" if passed else "not_passed",
        "phase6_gate_status": "unblocked" if passed else "blocked",
        "implementation_contracts": implementation,
        "reference_optima": references,
        "protocols": protocols,
        "historical_anchor": historical_anchor,
        "anti_claims": [
            "This validator checks the local Phase 5 memetic implementation and diagnostic anchor artifacts.",
            "It does not claim access to, or equivalence with, the unavailable SBPO 2025 authors' memetic code.",
            "It does not run the final Phase 8 benchmark or unlock the final holdout.",
            "Synthetic euclidean rows are checked only against synthetic exact optima, never against historical euclidean published values.",
        ],
    }
    return Phase5CompletionResult(len(issues), issues, summary)


def _validate_implementation_contracts(issues: list[str]) -> dict[str, Any]:
    paper = memetic_profile(MEMETIC_PAPER_FAITHFUL)
    corrected = memetic_profile(MEMETIC_CORRECTED)
    expected_profiles = {
        MEMETIC_PAPER_FAITHFUL: {
            "semantic_profile": PAPER_ODD_RETURNS,
            "returnable_rule": "paper_odd",
            "claim_scope": "published_parameter_local_reimplementation_not_authors_code",
        },
        MEMETIC_CORRECTED: {
            "semantic_profile": INTENDED_CORRECTED,
            "returnable_rule": "all",
            "claim_scope": "corrected_semantics_local_memetic",
        },
    }
    for profile in (paper, corrected):
        expected = expected_profiles[profile.label]
        for key, expected_value in expected.items():
            observed = getattr(profile, key)
            if observed != expected_value:
                issues.append(f"implementation: {profile.label}.{key}={observed!r}; expected {expected_value!r}")
        _validate_default_config(profile.label, profile.default_config, issues)
    required_helpers = (
        "_audit_result_solution",
        "_replace_saving_car_neighbors",
        "_invert_solution",
        "_crossover",
        "_binary_tournament_next",
        "_deduplicate_solutions",
    )
    for helper in required_helpers:
        if not callable(getattr(memetic_module, helper, None)):
            issues.append(f"implementation: missing callable helper {helper}")
    return {
        "profiles": [paper.label, corrected.label],
        "default_config": _config_summary(DEFAULT_CONFIG),
        "required_helpers": list(required_helpers),
    }


def _validate_default_config(label: str, config: MemeticConfig, issues: list[str]) -> None:
    expected = _config_summary(DEFAULT_CONFIG)
    observed = _config_summary(config)
    for key, expected_value in expected.items():
        if observed[key] != expected_value:
            issues.append(f"implementation: {label} default {key}={observed[key]!r}; expected {expected_value!r}")


def _validate_reference_optima(path: Path, issues: list[str]) -> dict[str, Any]:
    label = "phase5 reference optima"
    if not path.exists():
        issues.append(f"{label}: missing artifact: {_display(path)}")
        return {"path": _display(path), "exists": False}
    rows = _read_csv_checked(path, issues, label)
    by_name = {row.get("name", ""): row for row in rows if row.get("name")}
    if len(rows) < 26:
        issues.append(f"{label}: row_count={len(rows)}; expected at least 26 corrected reference rows")
    if len(by_name) != len(rows):
        issues.append(f"{label}: duplicate or blank name rows found")
    class_counts = _counts(row.get("benchmark_track", "") for row in rows)
    if int(class_counts.get("historical_noneuclidean", 0)) != 4:
        issues.append(f"{label}: historical_noneuclidean count={class_counts.get('historical_noneuclidean', 0)}; expected 4")
    if int(class_counts.get("synthetic_euclidean", 0)) < 22:
        issues.append(f"{label}: synthetic_euclidean count={class_counts.get('synthetic_euclidean', 0)}; expected at least 22")
    for row in rows:
        name = row.get("name", "<blank>")
        expected_values = {
            "semantic_profile": INTENDED_CORRECTED,
            "returnable_rule": "all",
            "status": "ok",
            "proven": "true",
        }
        for key, expected in expected_values.items():
            if row.get(key) != expected:
                issues.append(f"{label}: {name} {key}={row.get(key)!r}; expected {expected!r}")
        if row.get("benchmark_track") == "historical_euclidean":
            issues.append(f"{label}: historical euclidean row is not a compatible Phase 5 corrected reference: {name}")
    for required_name in ("Mauritania10n", "Egito9e_synth"):
        if required_name not in by_name:
            issues.append(f"{label}: missing required anchor {required_name}")
    return {
        "path": _display(path),
        "exists": True,
        "row_count": len(rows),
        "benchmark_track_counts": class_counts,
    }


def _validate_protocols(
    *,
    profile_smoke_protocol: Path,
    budget_probe_protocol: Path,
    historical_anchor_protocol: Path,
    issues: list[str],
) -> dict[str, Any]:
    profile_smoke = _validate_light_protocol(
        profile_smoke_protocol,
        label="profile smoke protocol",
        expected_label="phase5_memetic_profile_smoke_v1",
        allowed_statuses={"active", "executed"},
        expected_runs=None,
        issues=issues,
    )
    budget_probe = _validate_light_protocol(
        budget_probe_protocol,
        label="budget probe protocol",
        expected_label="phase5_memetic_budget_probe_v1",
        allowed_statuses={"active", "executed"},
        expected_runs=3,
        issues=issues,
    )
    historical_anchor = _validate_historical_anchor_protocol(historical_anchor_protocol, issues)
    return {
        "profile_smoke": profile_smoke,
        "budget_probe": budget_probe,
        "historical_anchor": historical_anchor,
    }


def _validate_light_protocol(
    path: Path,
    *,
    label: str,
    expected_label: str,
    allowed_statuses: set[str],
    expected_runs: int | None,
    issues: list[str],
) -> dict[str, Any]:
    if not path.exists():
        issues.append(f"{label}: missing artifact: {_display(path)}")
        return {"path": _display(path), "exists": False}
    data = _read_json_checked(path, issues, label)
    if data.get("protocol_label") != expected_label:
        issues.append(f"{label}: protocol_label={data.get('protocol_label')!r}; expected {expected_label!r}")
    if data.get("status") not in allowed_statuses:
        issues.append(f"{label}: status={data.get('status')!r}; expected one of {sorted(allowed_statuses)}")
    if data.get("evidence_label") != EVIDENCE_LABEL:
        issues.append(f"{label}: evidence_label={data.get('evidence_label')!r}; expected {EVIDENCE_LABEL!r}")
    if expected_runs is not None and data.get("runs") != expected_runs:
        issues.append(f"{label}: runs={data.get('runs')!r}; expected {expected_runs!r}")
    _validate_protocol_profiles(data, label, issues)
    return {
        "path": _display(path),
        "exists": True,
        "protocol_label": data.get("protocol_label"),
        "status": data.get("status"),
        "profile_count": len(data.get("profiles", [])) if isinstance(data.get("profiles"), list) else 0,
    }


def _validate_historical_anchor_protocol(path: Path, issues: list[str]) -> dict[str, Any]:
    label = "historical 30-run protocol"
    if not path.exists():
        issues.append(f"{label}: missing artifact: {_display(path)}")
        return {"path": _display(path), "exists": False}
    data = _read_json_checked(path, issues, label)
    expected_scalars = {
        "protocol_label": HISTORICAL_PROTOCOL_LABEL,
        "status": "executed",
        "phase": "phase5_memetic",
        "evidence_label": EVIDENCE_LABEL,
        "analysis_scope": HISTORICAL_ANALYSIS_SCOPE,
        "runs": 30,
        "parameter_policy": "profile_default_parameters",
        "work_units_kind": "solution_cost_calls",
    }
    for key, expected in expected_scalars.items():
        if data.get(key) != expected:
            issues.append(f"{label}: {key}={data.get(key)!r}; expected {expected!r}")
    defaults = data.get("parameter_defaults", {})
    if not isinstance(defaults, dict):
        issues.append(f"{label}: parameter_defaults must be an object")
        defaults = {}
    expected_defaults = _config_summary(DEFAULT_CONFIG)
    for key, expected in expected_defaults.items():
        observed = defaults.get(key)
        if observed != expected:
            issues.append(f"{label}: parameter_defaults.{key}={observed!r}; expected {expected!r}")
    _validate_protocol_profiles(data, label, issues)
    commands = data.get("recommended_commands", [])
    if not isinstance(commands, list) or len(commands) != 2:
        issues.append(f"{label}: recommended_commands must contain exactly 2 commands")
    else:
        for command in commands:
            command_text = str(command)
            for required in ("--runs 30", "--protocol-label " + HISTORICAL_PROTOCOL_LABEL, "--seed-base 20260627"):
                if required not in command_text:
                    issues.append(f"{label}: command missing {required!r}: {command_text}")
    return {
        "path": _display(path),
        "exists": True,
        "protocol_label": data.get("protocol_label"),
        "status": data.get("status"),
        "runs": data.get("runs"),
        "parameter_defaults": defaults,
    }


def _validate_protocol_profiles(data: dict[str, Any], label: str, issues: list[str]) -> None:
    profiles = data.get("profiles", [])
    if not isinstance(profiles, list) or len(profiles) != 2:
        issues.append(f"{label}: profiles must contain paper-faithful and corrected entries")
        return
    seen = {str(profile.get("algorithm_profile", "")): profile for profile in profiles if isinstance(profile, dict)}
    expected = {
        MEMETIC_PAPER_FAITHFUL: (PAPER_ODD_RETURNS, "paper_odd"),
        MEMETIC_CORRECTED: (INTENDED_CORRECTED, "all"),
    }
    for profile_label, (semantic_profile, returnable_rule) in expected.items():
        profile = seen.get(profile_label)
        if profile is None:
            issues.append(f"{label}: missing profile {profile_label}")
            continue
        if profile.get("semantic_profile") != semantic_profile:
            issues.append(f"{label}: {profile_label} semantic_profile={profile.get('semantic_profile')!r}; expected {semantic_profile!r}")
        if profile.get("returnable_rule") != returnable_rule:
            issues.append(f"{label}: {profile_label} returnable_rule={profile.get('returnable_rule')!r}; expected {returnable_rule!r}")
        outputs = profile.get("outputs", {})
        if isinstance(outputs, dict):
            for key in ("raw_runs", "summary"):
                if not outputs.get(key):
                    issues.append(f"{label}: {profile_label} outputs.{key} is missing")
        else:
            issues.append(f"{label}: {profile_label} outputs must be an object")


def _validate_historical_anchor_outputs(
    *,
    paper_runs: Path,
    paper_summary: Path,
    corrected_runs: Path,
    corrected_summary: Path,
    issues: list[str],
) -> dict[str, Any]:
    paper_run_rows = _validate_run_rows(
        paper_runs,
        label="paper-faithful historical 30-run raw",
        expected_row_count=30,
        expected_profile=MEMETIC_PAPER_FAITHFUL,
        expected_semantic=PAPER_ODD_RETURNS,
        expected_returnable="paper_odd",
        expected_names={"Mauritania10n"},
        issues=issues,
    )
    corrected_run_rows = _validate_run_rows(
        corrected_runs,
        label="corrected historical 30-run raw",
        expected_row_count=60,
        expected_profile=MEMETIC_CORRECTED,
        expected_semantic=INTENDED_CORRECTED,
        expected_returnable="all",
        expected_names={"Mauritania10n", "Egito9e_synth"},
        issues=issues,
    )
    paper_summary_rows = _validate_summary_rows(
        paper_summary,
        label="paper-faithful historical 30-run summary",
        expected_row_count=1,
        issues=issues,
    )
    corrected_summary_rows = _validate_summary_rows(
        corrected_summary,
        label="corrected historical 30-run summary",
        expected_row_count=2,
        issues=issues,
    )
    return {
        "paper_runs": {"path": _display(paper_runs), "row_count": len(paper_run_rows)},
        "corrected_runs": {"path": _display(corrected_runs), "row_count": len(corrected_run_rows)},
        "paper_summary": {"path": _display(paper_summary), "row_count": len(paper_summary_rows)},
        "corrected_summary": {"path": _display(corrected_summary), "row_count": len(corrected_summary_rows)},
        "expected_anchor_count": len(EXPECTED_HISTORICAL_SUMMARIES),
    }


def _validate_run_rows(
    path: Path,
    *,
    label: str,
    expected_row_count: int,
    expected_profile: str,
    expected_semantic: str,
    expected_returnable: str,
    expected_names: set[str],
    issues: list[str],
) -> list[dict[str, str]]:
    if not path.exists():
        issues.append(f"{label}: missing artifact: {_display(path)}")
        return []
    rows = _read_csv_checked(path, issues, label)
    if len(rows) != expected_row_count:
        issues.append(f"{label}: row_count={len(rows)}; expected {expected_row_count}")
    if not rows or not REQUIRED_RESULT_COLUMNS <= set(rows[0]):
        missing = sorted(REQUIRED_RESULT_COLUMNS - set(rows[0])) if rows else sorted(REQUIRED_RESULT_COLUMNS)
        issues.append(f"{label}: missing required columns: {missing}")
    names = {row.get("name", "") for row in rows}
    if names != expected_names:
        issues.append(f"{label}: names={sorted(names)}; expected {sorted(expected_names)}")
    runs_by_name: dict[str, set[int]] = {}
    seed_offsets_by_name: dict[str, set[int]] = {}
    seeds_by_name: dict[str, set[int]] = {}
    for row in rows:
        name = row.get("name", "<blank>")
        expected_values = {
            "protocol_label": HISTORICAL_PROTOCOL_LABEL,
            "algorithm": "memetic",
            "algorithm_profile": expected_profile,
            "semantic_profile": expected_semantic,
            "returnable_rule": expected_returnable,
            "parameter_profile": "profile_default_parameters",
            "population_size": str(DEFAULT_CONFIG.population_size),
            "recombination_rate": str(DEFAULT_CONFIG.recombination_rate),
            "elite_rate": str(DEFAULT_CONFIG.elite_rate),
            "iterations": str(DEFAULT_CONFIG.iterations),
            "local_passes": str(DEFAULT_CONFIG.local_passes),
            "max_evaluations": "",
            "iterations_completed": str(DEFAULT_CONFIG.iterations),
            "budget_exhausted": "False",
            "budget_note": "unbounded_profile_run",
            "evidence_label": EVIDENCE_LABEL,
            "analysis_scope": HISTORICAL_ANALYSIS_SCOPE,
            "status": "ok",
        }
        for key, expected in expected_values.items():
            if row.get(key) != expected:
                issues.append(f"{label}: {name} run={row.get('run')} {key}={row.get(key)!r}; expected {expected!r}")
        if row.get("best_cost") != row.get("exact_cost"):
            issues.append(f"{label}: {name} run={row.get('run')} best_cost={row.get('best_cost')}; exact_cost={row.get('exact_cost')}")
        if row.get("gap_to_exact_percent") != "0.000000":
            issues.append(f"{label}: {name} run={row.get('run')} gap_to_exact_percent={row.get('gap_to_exact_percent')!r}; expected '0.000000'")
        evaluations = _int_or_none(row.get("evaluations", ""))
        if evaluations is None or evaluations <= 0:
            issues.append(f"{label}: {name} run={row.get('run')} evaluations={row.get('evaluations')!r}; expected positive integer")
        run = _int_or_none(row.get("run", ""))
        seed = _int_or_none(row.get("seed", ""))
        if run is not None:
            runs_by_name.setdefault(name, set()).add(run)
        if seed is not None:
            seeds_by_name.setdefault(name, set()).add(seed)
        if run is not None and seed is not None:
            seed_offsets_by_name.setdefault(name, set()).add(seed - run)
    for name in expected_names:
        expected_runs = set(range(30))
        if runs_by_name.get(name, set()) != expected_runs:
            issues.append(f"{label}: {name} run ids={sorted(runs_by_name.get(name, set()))}; expected 0..29")
        seeds = seeds_by_name.get(name, set())
        if len(seeds) != 30:
            issues.append(f"{label}: {name} seed count={len(seeds)}; expected 30 unique deterministic seeds")
        offsets = seed_offsets_by_name.get(name, set())
        if len(offsets) != 1:
            issues.append(f"{label}: {name} seed-run offsets={sorted(offsets)}; expected one constant offset")
        elif next(iter(offsets)) < 20260627:
            issues.append(f"{label}: {name} seed-run offset={next(iter(offsets))}; expected >= 20260627")
    return rows


def _validate_summary_rows(
    path: Path,
    *,
    label: str,
    expected_row_count: int,
    issues: list[str],
) -> list[dict[str, str]]:
    if not path.exists():
        issues.append(f"{label}: missing artifact: {_display(path)}")
        return []
    rows = _read_csv_checked(path, issues, label)
    if len(rows) != expected_row_count:
        issues.append(f"{label}: row_count={len(rows)}; expected {expected_row_count}")
    for row in rows:
        key = (row.get("algorithm_profile", ""), row.get("name", ""))
        expected = EXPECTED_HISTORICAL_SUMMARIES.get(key)
        if expected is None:
            issues.append(f"{label}: unexpected summary row {key}")
            continue
        expected_values = {
            "protocol_label": HISTORICAL_PROTOCOL_LABEL,
            "algorithm": "memetic",
            "semantic_profile": expected["semantic_profile"],
            "returnable_rule": expected["returnable_rule"],
            "class": expected["class"],
            "parameter_profile": "profile_default_parameters",
            "runs": "30",
            "population_size": str(DEFAULT_CONFIG.population_size),
            "recombination_rate": str(DEFAULT_CONFIG.recombination_rate),
            "elite_rate": str(DEFAULT_CONFIG.elite_rate),
            "iterations": str(DEFAULT_CONFIG.iterations),
            "local_passes": str(DEFAULT_CONFIG.local_passes),
            "max_evaluations": "",
            "best": expected["exact_cost"],
            "mean": expected["exact_cost"],
            "median": expected["exact_cost"],
            "frequency": "30",
            "exact_match_runs": "30",
            "budget_exhausted_runs": "0",
            "budget_note": "unbounded_profile_run",
            "exact_cost": expected["exact_cost"],
            "gap_to_exact_percent": "0.000000",
            "paper_memetic_min": expected["paper_memetic_min"],
            "evidence_label": EVIDENCE_LABEL,
            "analysis_scope": HISTORICAL_ANALYSIS_SCOPE,
        }
        for field, expected_value in expected_values.items():
            if row.get(field) != expected_value:
                issues.append(f"{label}: {key} {field}={row.get(field)!r}; expected {expected_value!r}")
        if _float_or_none(row.get("mean_evaluations", "")) is None:
            issues.append(f"{label}: {key} mean_evaluations must be numeric")
    return rows


def _read_json_checked(path: Path, issues: list[str], label: str) -> dict[str, Any]:
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as error:
        issues.append(f"{label}: invalid JSON in {_display(path)}: {error}")
        return {}
    if not isinstance(data, dict):
        issues.append(f"{label}: JSON root must be an object")
        return {}
    return data


def _read_csv_checked(path: Path, issues: list[str], label: str) -> list[dict[str, str]]:
    try:
        with path.open(newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))
    except csv.Error as error:
        issues.append(f"{label}: invalid CSV in {_display(path)}: {error}")
        return []


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference-optima", default=str(DEFAULT_REFERENCE_OPTIMA))
    parser.add_argument("--profile-smoke-protocol", default=str(DEFAULT_PROFILE_SMOKE_PROTOCOL))
    parser.add_argument("--budget-probe-protocol", default=str(DEFAULT_BUDGET_PROBE_PROTOCOL))
    parser.add_argument("--historical-anchor-protocol", default=str(DEFAULT_HISTORICAL_ANCHOR_PROTOCOL))
    parser.add_argument("--paper-anchor-runs", default=str(DEFAULT_PAPER_ANCHOR_RUNS))
    parser.add_argument("--paper-anchor-summary", default=str(DEFAULT_PAPER_ANCHOR_SUMMARY))
    parser.add_argument("--corrected-anchor-runs", default=str(DEFAULT_CORRECTED_ANCHOR_RUNS))
    parser.add_argument("--corrected-anchor-summary", default=str(DEFAULT_CORRECTED_ANCHOR_SUMMARY))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


def _config_summary(config: MemeticConfig) -> dict[str, Any]:
    return {
        "population_size": config.population_size,
        "recombination_rate": config.recombination_rate,
        "elite_rate": config.elite_rate,
        "iterations": config.iterations,
        "local_passes": config.local_passes,
        "max_evaluations": config.max_evaluations,
    }


def _display(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _counts(values: Iterable[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))


def _int_or_none(value: str) -> int | None:
    try:
        return int(value)
    except ValueError:
        return None


def _float_or_none(value: str) -> float | None:
    try:
        return float(value)
    except ValueError:
        return None


if __name__ == "__main__":
    raise SystemExit(main())
