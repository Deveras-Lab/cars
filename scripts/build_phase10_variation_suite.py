#!/usr/bin/env python3
"""Build the Phase 10 generated-variation suite manifest and witnesses.

Phase 10 is an original local-variation track.  This builder creates versioned
metadata and tiny exact witnesses without modifying historical CaRSLib files.
"""

from __future__ import annotations

import argparse
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from graph_optimization.cars import CarsInstance, Solution, rental_segments, solution_cost  # noqa: E402
from graph_optimization.exact import solve_exact_bruteforce, solve_exact_dp_with_solution  # noqa: E402
from graph_optimization.parser import read_car_file  # noqa: E402
from validate_phase9_nonholdout_freeze import validate_freeze as validate_phase9_freeze  # noqa: E402


DEFAULT_OUT_DIR = ROOT / "data" / "generated" / "phase10_variations"
DEFAULT_SCENARIO_CONFIG = ROOT / "experiments" / "configs" / "phase10_variation_scenarios_v1.json"
DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase10_generated_variation_suite_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE10_GENERATED_VARIATIONS.md"
DEFAULT_EXACT_ANCHOR_SUMMARY = ROOT / "experiments" / "runs" / "phase10_exact_anchor_summary.json"
DEFAULT_EXACT_ANCHOR_RAW = ROOT / "experiments" / "runs" / "phase10_exact_anchor_results.csv"
MASTER_SEED = 20260629
WITNESS_NAME = "phase10_reuse_r_witness"
REQUIRED_SUITES = ("tiny_exact", "small_certified", "medium", "large")
REQUIRED_AXES = (
    "return_set_variation",
    "city_car_availability",
    "asymmetric_travel",
    "topology_return_cost",
    "reuse_incentive",
)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    model = build_phase10_suite(generated_on=args.generated_on)
    if args.json:
        print(json.dumps(model, indent=2, sort_keys=True))
    if args.dry_run:
        return 0
    write_outputs(
        model,
        out_dir=Path(args.out_dir),
        scenario_config_path=Path(args.scenario_config),
        protocol_path=Path(args.protocol),
        report_path=Path(args.report),
    )
    print(f"wrote {_display(Path(args.out_dir) / 'phase10_variation_suite_manifest.csv')}")
    print(f"wrote {_display(Path(args.out_dir) / 'phase10_exact_witnesses.json')}")
    print(f"wrote {_display(Path(args.out_dir) / f'{WITNESS_NAME}.car')}")
    print(f"wrote {_display(Path(args.scenario_config))}")
    print(f"wrote {_display(Path(args.protocol))}")
    print(f"wrote {_display(Path(args.report))}")
    return 0


def build_phase10_suite(*, generated_on: str | None = None) -> dict[str, Any]:
    phase9 = validate_phase9_freeze(check_code_snapshot=False)
    if phase9.issue_count:
        raise RuntimeError(f"Phase 9 freeze must validate before Phase 10 suite build: {phase9.issues[:5]}")

    witness_instance = _witness_instance(returnable_cities=frozenset(range(1, 5)))
    all_result = solve_exact_dp_with_solution(witness_instance, max_states=100_000)
    all_brute = solve_exact_bruteforce(witness_instance)
    paper_odd_instance = _witness_instance(returnable_cities=frozenset({1, 3}))
    paper_odd_result = solve_exact_dp_with_solution(paper_odd_instance, max_states=100_000)
    paper_odd_brute = solve_exact_bruteforce(paper_odd_instance)
    if all_result.cost != all_brute.cost:
        raise RuntimeError("reuse witness DP/bruteforce mismatch")
    if paper_odd_result.cost != paper_odd_brute.cost:
        raise RuntimeError("return-restriction witness DP/bruteforce mismatch")
    if all_result.solution is None or paper_odd_result.solution is None:
        raise RuntimeError("witness exact solution missing")

    witness = {
        "schema_version": "phase10_exact_witnesses_v1",
        "witness_instance": f"data/generated/phase10_variations/{WITNESS_NAME}.car",
        "reuse_same_type_witness": {
            "returnable_cities": [1, 2, 3, 4],
            "exact_cost": all_result.cost,
            "bruteforce_cost": all_brute.cost,
            "solution_tour": list(all_result.solution.tour),
            "solution_cars": list(all_result.solution.cars),
            "segment_signature": _segment_signature(all_result.solution),
            "same_type_reused": _has_reused_car_type(all_result.solution),
            "verification": "DP and brute force agree on the exact optimum.",
        },
        "return_set_restriction_witness": {
            "relaxed_returnable_cities": [1, 2, 3, 4],
            "restricted_returnable_cities": [1, 3],
            "relaxed_exact_cost": all_result.cost,
            "restricted_exact_cost": paper_odd_result.cost,
            "delta_restricted_minus_relaxed": paper_odd_result.cost - all_result.cost,
            "restricted_solution_tour": list(paper_odd_result.solution.tour),
            "restricted_solution_cars": list(paper_odd_result.solution.cars),
            "restricted_segment_signature": _segment_signature(paper_odd_result.solution),
            "restriction_alters_optimum": paper_odd_result.cost > all_result.cost,
            "verification": "DP and brute force agree for both return sets.",
        },
    }

    scenario_config = _scenario_contract()
    rows = _manifest_rows()
    protocol = _protocol_model(generated_on or date.today().isoformat(), rows, witness)
    report = _render_report(generated_on or date.today().isoformat(), rows, witness, protocol)
    return {
        "generated_on": generated_on or date.today().isoformat(),
        "witness_car_text": _render_witness_car(),
        "witnesses": witness,
        "scenario_config": scenario_config,
        "manifest_rows": rows,
        "protocol": protocol,
        "report": report,
    }


def write_outputs(
    model: dict[str, Any],
    *,
    out_dir: Path = DEFAULT_OUT_DIR,
    scenario_config_path: Path = DEFAULT_SCENARIO_CONFIG,
    protocol_path: Path = DEFAULT_PROTOCOL,
    report_path: Path = DEFAULT_REPORT,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    scenario_config_path.parent.mkdir(parents=True, exist_ok=True)
    protocol_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    witness_car = out_dir / f"{WITNESS_NAME}.car"
    witness_json = out_dir / "phase10_exact_witnesses.json"
    manifest = out_dir / "phase10_variation_suite_manifest.csv"

    witness_car.write_text(model["witness_car_text"], encoding="utf-8")
    with witness_json.open("w", encoding="utf-8") as handle:
        json.dump(model["witnesses"], handle, indent=2, sort_keys=True)
        handle.write("\n")
    _write_csv(manifest, model["manifest_rows"])
    with scenario_config_path.open("w", encoding="utf-8") as handle:
        json.dump(model["scenario_config"], handle, indent=2, sort_keys=True)
        handle.write("\n")

    protocol = dict(model["protocol"])
    protocol["artifact_checksums"] = {
        "manifest": {"path": _display(manifest), "sha256": _sha256_file(manifest)},
        "exact_witnesses": {"path": _display(witness_json), "sha256": _sha256_file(witness_json)},
        "reuse_r_witness_car": {"path": _display(witness_car), "sha256": _sha256_file(witness_car)},
        "scenario_config": {
            "path": _display(scenario_config_path),
            "sha256": _sha256_file(scenario_config_path),
        },
    }
    protocol["phase10_suite_sha256_without_self"] = _sha256_json_payload(
        protocol,
        self_key="phase10_suite_sha256_without_self",
    )
    with protocol_path.open("w", encoding="utf-8") as handle:
        json.dump(protocol, handle, indent=2, sort_keys=True)
        handle.write("\n")
    report_path.write_text(model["report"], encoding="utf-8")


def _manifest_rows() -> list[dict[str, Any]]:
    suite_instances = {
        "tiny_exact": [
            f"data/generated/phase10_variations/{WITNESS_NAME}.car",
            "data/instances/noneuclidean/Mauritania10n.car",
            "data/instances/noneuclidean/Colombia11n.car",
            "data/instances/noneuclidean/Angola12n.car",
        ],
        "small_certified": [
            "data/instances/noneuclidean/Mauritania10n.car",
            "data/instances/noneuclidean/Colombia11n.car",
            "data/instances/noneuclidean/Angola12n.car",
            "data/instances/noneuclidean/Peru13n.car",
            "data/synthetic/euclidean/Bolivia10e_synth.car",
            "data/synthetic/euclidean/Colombia11e_synth.car",
            "data/synthetic/euclidean/BrasilRJ14e_synth.car",
            "data/synthetic/euclidean/Cazaquistao15e_synth.car",
        ],
        "medium": [
            "data/instances/noneuclidean/Libia14n.car",
            "data/instances/noneuclidean/Argelia15n.car",
            "data/instances/noneuclidean/Australia16n.car",
            "data/instances/noneuclidean/India16n.car",
            "data/synthetic/euclidean/BrasilPR25e_synth.car",
            "data/synthetic/euclidean/BrasilMG30e_synth.car",
        ],
        "large": [
            "data/synthetic/euclidean/BrasilNO45e_synth.car",
            "data/synthetic/euclidean/att48eA_synth.car",
            "data/synthetic/euclidean/berlin52eA_synth.car",
            "data/instances/noneuclidean/EUA17n.car",
            "data/instances/noneuclidean/China17n.car",
            "data/instances/noneuclidean/Russia17n.car",
        ],
    }
    axis_scenarios = {
        "return_set_variation": [
            ("paper_odd", "named_default"),
            ("all", "named_default"),
            ("start_only", "named_default"),
            ("odd_plus_city_2", "experiments/protocols/return_set_variation_explicit_v1.json"),
        ],
        "city_car_availability": [
            ("all", "named_default"),
            ("even_primary_only", "experiments/protocols/city_car_availability_dynamic_v1.json"),
            ("last_city_primary_only", "experiments/protocols/city_car_availability_dynamic_v1.json"),
        ],
        "asymmetric_travel": [
            ("paper_matrix", "experiments/configs/asymmetric_travel_smoke_scenarios_v1.json"),
            ("penalize_car1_city2_to_city1", "experiments/configs/asymmetric_travel_smoke_scenarios_v1.json"),
        ],
        "topology_return_cost": [
            ("base_return_table", "experiments/configs/topology_return_cost_smoke_scenarios_v1.json"),
            (
                "penalize_car1_city1_to_city2_return",
                "experiments/configs/topology_return_cost_smoke_scenarios_v1.json",
            ),
        ],
        "reuse_incentive": [
            ("all_return_reuse_optimum", "data/generated/phase10_variations/phase10_exact_witnesses.json"),
            ("paper_odd_restricts_reuse", "data/generated/phase10_variations/phase10_exact_witnesses.json"),
        ],
    }
    rows: list[dict[str, Any]] = []
    for suite, instances in suite_instances.items():
        for axis, scenarios in axis_scenarios.items():
            if suite in {"medium", "large"} and axis == "reuse_incentive":
                continue
            for instance_path in instances:
                if axis == "reuse_incentive" and not instance_path.endswith(f"{WITNESS_NAME}.car"):
                    continue
                for scenario_name, scenario_source in scenarios:
                    exact_policy = _exact_policy(suite, instance_path, axis)
                    rows.append(
                        {
                            "schema_version": "phase10_variation_suite_manifest_v1",
                            "suite": suite,
                            "axis": axis,
                            "scenario": scenario_name,
                            "scenario_source": scenario_source,
                            "instance_path": instance_path,
                            "n_cities": _instance_n_cities(instance_path),
                            "n_cars": _instance_n_cars(instance_path),
                            "seed_base": MASTER_SEED,
                            "split_role": "generated_variation_suite",
                            "exact_policy": exact_policy,
                            "max_states": _max_states_for_suite(suite),
                            "heuristic_budget": _heuristic_budget_for_suite(suite),
                            "runs_per_instance": _runs_for_suite(suite),
                            "evidence_label": "new_variant_exact_result" if exact_policy == "required" else "new_variant_heuristic_result",
                            "claim_scope": "Phase 10 original local variation evidence; not SBPO reproduction; no final holdout.",
                        }
                    )
    return rows


def _protocol_model(generated_on: str, rows: list[dict[str, Any]], witness: dict[str, Any]) -> dict[str, Any]:
    suites = sorted({row["suite"] for row in rows})
    axes = sorted({row["axis"] for row in rows})
    return {
        "protocol_label": "phase10_generated_variation_suite_v1",
        "date": generated_on,
        "status": "executed",
        "phase": 10,
        "evidence_label": "new_variant_exact_result",
        "work_units_kind": "dp_states",
        "purpose": "Define versioned Phase 10 generated variation suites, scenarios, seeds, and tiny exact witnesses.",
        "validation_track": {
            "primary_track": "phase10_generated_variation_suite",
            "instance_class": "generated_witness_historical_noneuclidean_and_synthetic_euclidean_variant",
            "suite_roles": list(REQUIRED_SUITES),
            "euclidean_status": "historical euclidean excluded/unresolved; synthetic euclidean is diagnostic variant evidence only",
        },
        "source_phase9_freeze": "experiments/configs/phase9_nonholdout_freeze_v1.json",
        "final_holdout_policy": {
            "locked": True,
            "execution_allowed": False,
            "performance_inspection_allowed": False,
            "unlock_allowed_by_this_protocol": False,
        },
        "historical_instance_policy": "Historical data/instances files are read-only inputs and are not overwritten.",
        "master_seed": MASTER_SEED,
        "suite_names": suites,
        "variation_axes": axes,
        "manifest_rows": len(rows),
        "outputs_after_execution": {
            "manifest": "data/generated/phase10_variations/phase10_variation_suite_manifest.csv",
            "exact_witnesses": "data/generated/phase10_variations/phase10_exact_witnesses.json",
            "reuse_r_witness_car": f"data/generated/phase10_variations/{WITNESS_NAME}.car",
            "scenario_config": "experiments/configs/phase10_variation_scenarios_v1.json",
            "report": "docs/PHASE10_GENERATED_VARIATIONS.md",
        },
        "witness_summary": {
            "same_type_reused": witness["reuse_same_type_witness"]["same_type_reused"],
            "restriction_alters_optimum": witness["return_set_restriction_witness"]["restriction_alters_optimum"],
            "relaxed_exact_cost": witness["return_set_restriction_witness"]["relaxed_exact_cost"],
            "restricted_exact_cost": witness["return_set_restriction_witness"]["restricted_exact_cost"],
        },
        "forbidden_claims": [
            "Do not claim Phase 10 variations reproduce SBPO 2025.",
            "Do not overwrite historical instances.",
            "Do not report final-holdout performance from this suite.",
            "Do not report exact gaps for medium or large rows unless a compatible exact anchor is created.",
            "Do not compare changed-variation rows to historical paper optima as if the semantics were unchanged.",
        ],
        "recommended_commands": [
            "python scripts/build_phase10_variation_suite.py --generated-on 2026-06-30",
            "python scripts/validate_phase10_variation_suite.py --json",
        ],
        "required_phases": [
            {
                "name": "suite_manifest_generation",
                "required": True,
                "minimum_evidence": [
                    "tiny_exact, small_certified, medium, and large suites declared",
                    "return-set, availability, asymmetry, topology-return, and reuse axes declared",
                    "seed policy recorded",
                    "historical instances are referenced only as inputs",
                ],
            },
            {
                "name": "tiny_exact_witnesses",
                "required": True,
                "minimum_evidence": [
                    "brute force and DP agree on tiny witness exact costs",
                    "same car type reuse is present in an exact optimum",
                    "return-set restriction changes the exact optimum",
                ],
            },
        ],
    }


def _scenario_contract() -> dict[str, Any]:
    return {
        "schema_version": "phase10_variation_scenarios_v1",
        "master_seed": MASTER_SEED,
        "description": "Phase 10 generated variation scenario registry. Existing low-level configs remain authoritative for their runner-specific syntax.",
        "axes": {
            "return_set_variation": {
                "runner": "scripts/run_return_set_variation_smoke.py",
                "scenarios": ["paper_odd", "all", "start_only", "odd_plus_city_2", "odd_without_last"],
                "external_config": "experiments/protocols/return_set_variation_explicit_v1.json",
            },
            "city_car_availability": {
                "runner": "scripts/run_city_car_availability_smoke.py",
                "scenarios": ["all", "even_primary_only", "last_city_primary_only"],
                "external_config": "experiments/protocols/city_car_availability_dynamic_v1.json",
            },
            "asymmetric_travel": {
                "runner": "scripts/run_asymmetric_travel_smoke.py",
                "scenarios": ["paper_matrix", "penalize_car1_city2_to_city1", "penalize_first_witness_arcs"],
                "external_config": "experiments/configs/asymmetric_travel_smoke_scenarios_v1.json",
            },
            "topology_return_cost": {
                "runner": "scripts/run_topology_return_cost_smoke.py",
                "scenarios": [
                    "base_return_table",
                    "penalize_car1_city1_to_city2_return",
                    "penalize_smoke_witness_returns",
                ],
                "external_config": "experiments/configs/topology_return_cost_smoke_scenarios_v1.json",
            },
            "reuse_incentive": {
                "runner": "scripts/build_phase10_variation_suite.py",
                "scenarios": ["all_return_reuse_optimum", "paper_odd_restricts_reuse"],
                "external_config": "data/generated/phase10_variations/phase10_exact_witnesses.json",
            },
        },
    }


def _render_report(
    generated_on: str,
    rows: list[dict[str, Any]],
    witness: dict[str, Any],
    protocol: dict[str, Any],
) -> str:
    suite_counts = {suite: sum(1 for row in rows if row["suite"] == suite) for suite in REQUIRED_SUITES}
    axis_counts = {axis: sum(1 for row in rows if row["axis"] == axis) for axis in REQUIRED_AXES}
    return "\n".join(
        [
            "# Phase 10 Generated Variation Suites",
            "",
            f"Generated: {generated_on}",
            "",
            "## Scope and Anti-Claims",
            "",
            "This artifact defines Phase 10 original local variation suites. It does not overwrite historical "
            "instances and does not unlock or inspect the final holdout.",
            "",
            "- Historical `data/instances` files remain intact and are referenced only as inputs.",
            "- Synthetic and generated rows are variant evidence, not SBPO 2025 reproduction evidence.",
            "- Medium and large rows are heuristic/diagnostic until compatible exact anchors are created.",
            "- The final holdout remains locked.",
            "",
            "## Suites",
            "",
            "| suite | manifest rows | role |",
            "|---|---:|---|",
            f"| tiny_exact | {suite_counts['tiny_exact']} | brute-force/DP witnesses and tiny exact checks |",
            f"| small_certified | {suite_counts['small_certified']} | exact-small certified anchors where feasible |",
            f"| medium | {suite_counts['medium']} | scaling and heuristic diagnostics |",
            f"| large | {suite_counts['large']} | large heuristic diagnostics only |",
            "",
            "## Variation Axes",
            "",
            "| axis | manifest rows |",
            "|---|---:|",
            *[f"| {axis} | {axis_counts[axis]} |" for axis in REQUIRED_AXES],
            "",
            "## Exact Witnesses",
            "",
            f"- Reuse witness exact cost: `{witness['reuse_same_type_witness']['exact_cost']}`.",
            f"- Reuse witness solution cars: `{witness['reuse_same_type_witness']['solution_cars']}`.",
            f"- Same type reused: `{witness['reuse_same_type_witness']['same_type_reused']}`.",
            f"- Return-set relaxed exact cost: `{witness['return_set_restriction_witness']['relaxed_exact_cost']}`.",
            f"- Return-set restricted exact cost: `{witness['return_set_restriction_witness']['restricted_exact_cost']}`.",
            f"- Restriction alters optimum: `{witness['return_set_restriction_witness']['restriction_alters_optimum']}`.",
            "",
            "## Outputs",
            "",
            "- `data/generated/phase10_variations/phase10_variation_suite_manifest.csv`",
            "- `data/generated/phase10_variations/phase10_exact_witnesses.json`",
            f"- `data/generated/phase10_variations/{WITNESS_NAME}.car`",
            "- `experiments/configs/phase10_variation_scenarios_v1.json`",
            "- `experiments/protocols/phase10_generated_variation_suite_v1.json`",
            "",
            *_exact_anchor_execution_section(),
            "## Validation Evidence",
            "",
            f"- `python scripts/build_phase10_variation_suite.py --generated-on {generated_on}`",
            "- `python scripts/validate_phase10_variation_suite.py --json`",
            *_exact_anchor_validation_lines(),
            "- `python -m unittest tests.test_phase10_exact_anchors tests.test_phase10_variation_suite tests.test_exact_bruteforce tests.test_exact`",
            "",
            "## Next Steps",
            "",
            *_exact_anchor_next_step_lines(),
            "- Use the Phase 9 selected candidate only as a non-holdout comparator; do not inspect final holdout.",
            "- Carry the reuse/R-restriction witnesses into the Phase 11 final report as exact constructed examples.",
            "",
            f"Protocol status: `{protocol['status']}`.",
            "",
        ]
    )


def _exact_anchor_execution_section() -> list[str]:
    summary = _read_exact_anchor_summary()
    if not summary:
        return []
    rows = _read_exact_anchor_rows(summary)
    error_type_counts = _error_type_counts(rows)
    lines = [
        "## Exact-Anchor Execution",
        "",
        "- Exact-anchor ledger rows: "
        f"`{summary.get('covered_required_rows')}/{summary.get('required_rows_for_execution_suites')}` required "
        "`tiny_exact` + `small_certified` rows covered.",
        f"- Certified exact rows: `{summary.get('ok_rows')}`.",
        f"- Explicit capped/error rows: `{summary.get('error_rows')}` with `status=error`.",
    ]
    if error_type_counts:
        lines.append(f"- Exact-anchor error types: {_format_error_type_counts(error_type_counts)}.")
    for suite in ("tiny_exact", "small_certified"):
        suite_rows = [row for row in rows if row.get("suite") == suite]
        if not suite_rows:
            continue
        ok_rows = [row for row in suite_rows if row.get("status") == "ok"]
        capped_rows = [row for row in suite_rows if row.get("status") != "ok"]
        states = sum(int(row["states"]) for row in ok_rows if row.get("states"))
        label = "total DP states" if suite == "tiny_exact" else "certified-row DP states"
        lines.append(
            f"- `{suite}`: `{len(ok_rows)}/{len(suite_rows)}` certified, "
            f"`{len(capped_rows)}` capped, {label} `{states}`."
        )
    lines.extend(
        [
            "- Capped rows are not exact-gap anchors and must not be reported as optima.",
            "- Exact-anchor report: `docs/PHASE10_EXACT_ANCHORS.md`.",
            "- Exact-anchor raw ledger: `experiments/runs/phase10_exact_anchor_results.csv`.",
            "- Exact-anchor summary: `experiments/runs/phase10_exact_anchor_summary.json`.",
            "",
        ]
    )
    return lines


def _exact_anchor_validation_lines() -> list[str]:
    summary = _read_exact_anchor_summary()
    if not summary:
        return []
    generated_on = summary.get("date", "2026-06-30")
    return [
        f"- `python scripts/run_phase10_exact_anchors.py --suite tiny_exact --generated-on {generated_on} --per-row-timeout-s 60 --force --json`",
        f"- `python scripts/run_phase10_exact_anchors.py --suite small_certified --generated-on {generated_on} --per-row-timeout-s 120 --json`",
        f"- `python scripts/run_phase10_exact_anchors.py --suite small_certified --retry-error-rows --max-states-override 50000000 --per-row-timeout-s 600 --generated-on {generated_on} --json`",
        "- `python scripts/validate_phase10_exact_anchors.py --json`",
    ]


def _exact_anchor_next_step_lines() -> list[str]:
    if not _read_exact_anchor_summary():
        return ["- Run exact-anchor protocols on `tiny_exact` and `small_certified` rows before any broad heuristic claim."]
    return ["- Revisit capped `small_certified` rows only with `--retry-error-rows`, a larger DP cap, or an improved exact solver."]


def _read_exact_anchor_summary() -> dict[str, Any] | None:
    if not DEFAULT_EXACT_ANCHOR_SUMMARY.exists():
        return None
    with DEFAULT_EXACT_ANCHOR_SUMMARY.open(encoding="utf-8") as handle:
        data = json.load(handle)
    return data if isinstance(data, dict) else None


def _read_exact_anchor_rows(summary: dict[str, Any]) -> list[dict[str, str]]:
    raw_display = str(summary.get("raw_results") or _display(DEFAULT_EXACT_ANCHOR_RAW))
    raw_path = Path(raw_display)
    if not raw_path.is_absolute():
        raw_path = ROOT / raw_path
    if not raw_path.exists():
        return []
    with raw_path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _error_type_counts(rows: list[dict[str, str]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        if row.get("status") == "ok":
            continue
        error_type = row.get("error_type", "")
        if not error_type:
            continue
        counts[error_type] = counts.get(error_type, 0) + 1
    return counts


def _format_error_type_counts(counts: dict[str, int]) -> str:
    parts = [
        f"`{error_type}`={count}"
        for error_type, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    ]
    return ", ".join(parts)


def _witness_instance(*, returnable_cities: frozenset[int]) -> CarsInstance:
    car1 = [
        [0, 34, 23, 10],
        [32, 0, 9, 13],
        [60, 14, 0, 16],
        [3, 16, 59, 0],
    ]
    car2 = [
        [0, 14, 5, 26],
        [60, 0, 2, 1],
        [27, 42, 0, 21],
        [36, 2, 3, 0],
    ]
    zero = [[0, 0, 0, 0] for _ in range(4)]
    return CarsInstance(
        name=WITNESS_NAME,
        n_cities=4,
        n_cars=2,
        travel_cost={1: car1, 2: car2},
        return_fee={1: zero, 2: zero},
        returnable_cities=returnable_cities,
    )


def _render_witness_car() -> str:
    instance = _witness_instance(returnable_cities=frozenset(range(1, 5)))
    lines = [
        f"NAME : {WITNESS_NAME}",
        "TYPE : CaRS",
        "COMMENT : Phase 10 generated tiny witness. Exact optimum under all returns reuses car types; paper-odd return restriction changes the optimum. See phase10_exact_witnesses.json.",
        "DIMENSION : 4",
        "CARS_NUMBER : 2",
        "EDGE_WEIGHT_TYPE : EXPLICIT",
        "EDGE_WEIGHT_FORMAT : FULL_MATRIX",
        "EDGE_WEIGHT_SECTION",
    ]
    for car in range(1, instance.n_cars + 1):
        lines.append(str(car - 1))
        for row in instance.travel_cost[car]:
            lines.append(" ".join(str(int(value)) for value in row))
    lines.append("RETURN_RATE_SECTION")
    for car in range(1, instance.n_cars + 1):
        lines.append(str(car - 1))
        for row in instance.return_fee[car]:
            lines.append(" ".join(str(int(value)) for value in row))
    lines.append("EOF")
    return "\n".join(lines) + "\n"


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


def _exact_policy(suite: str, instance_path: str, axis: str) -> str:
    if axis == "reuse_incentive":
        return "required"
    if suite == "tiny_exact":
        return "required"
    if suite == "small_certified":
        return "required"
    return "optional_unavailable_until_anchor_created"


def _max_states_for_suite(suite: str) -> int:
    return {
        "tiny_exact": 5_000_000,
        "small_certified": 25_000_000,
        "medium": 0,
        "large": 0,
    }[suite]


def _heuristic_budget_for_suite(suite: str) -> int:
    return {
        "tiny_exact": 600,
        "small_certified": 1200,
        "medium": 2400,
        "large": 4800,
    }[suite]


def _runs_for_suite(suite: str) -> int:
    return {
        "tiny_exact": 3,
        "small_certified": 10,
        "medium": 30,
        "large": 30,
    }[suite]


def _instance_n_cities(instance_path: str) -> int:
    if instance_path.endswith(f"{WITNESS_NAME}.car"):
        return 4
    return read_car_file(ROOT / instance_path).instance.n_cities


def _instance_n_cars(instance_path: str) -> int:
    if instance_path.endswith(f"{WITNESS_NAME}.car"):
        return 2
    return read_car_file(ROOT / instance_path).instance.n_cars


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError("cannot write empty Phase 10 manifest")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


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


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generated-on", default=None)
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--scenario-config", default=str(DEFAULT_SCENARIO_CONFIG))
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
