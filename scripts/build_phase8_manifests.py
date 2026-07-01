#!/usr/bin/env python3
"""Build deterministic Phase 8 instance-split and config-checksum manifests."""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INSTANCE_PROFILE = ROOT / "data" / "processed" / "instance_profile.csv"
DEFAULT_REFERENCE_OPTIMA = ROOT / "data" / "processed" / "phase5_corrected_reference_optima.csv"
DEFAULT_SYNTHETIC_MANIFEST = ROOT / "data" / "synthetic" / "euclidean" / "MANIFEST.csv"
DEFAULT_SPLIT_OUTPUT = ROOT / "experiments" / "configs" / "phase8_instance_split_manifest_v1.json"
DEFAULT_CONFIG_OUTPUT = ROOT / "experiments" / "configs" / "phase8_config_manifest_v1.json"
SEED_BASE = 20260627
DATE = "2026-06-27"
FINAL_RUNS_PER_INSTANCE = 30
BUDGET_GRID = [600, 1200, 2400]

HISTORICAL_EXACT_SPLIT = {
    "train": {"Mauritania10n", "Angola12n", "BrasilRJ14n"},
    "validation": {"Colombia11n", "Peru13n", "Libia14n"},
    "final_holdout_locked": {"Congo15n", "Argentina16n", "BrasilRN16n"},
}
ADDITIONAL_HISTORICAL_NONEUCLIDEAN = {
    "BrasilRN16n": {"n_cities": 16, "n_cars": 2},
}


@dataclass(frozen=True)
class SourceFiles:
    instance_profile: Path
    reference_optima: Path
    synthetic_manifest: Path


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    source_files = SourceFiles(
        instance_profile=Path(args.instance_profile),
        reference_optima=Path(args.reference_optima),
        synthetic_manifest=Path(args.synthetic_manifest),
    )
    split_manifest = build_instance_split_manifest(source_files)
    config_manifest = build_config_manifest()
    _write_json(Path(args.split_output), split_manifest)
    _write_json(Path(args.config_output), config_manifest)
    print(f"wrote {_display(Path(args.split_output))}")
    print(f"wrote {_display(Path(args.config_output))}")
    return 0


def build_instance_split_manifest(source_files: SourceFiles) -> dict[str, Any]:
    reference_by_name = _read_reference_optima(source_files.reference_optima)
    profile_rows = _read_csv(source_files.instance_profile)
    synthetic_rows = _read_csv(source_files.synthetic_manifest)

    instances: list[dict[str, Any]] = []
    historical_euclidean_excluded = 0
    seen_historical: set[str] = set()
    for row in sorted(profile_rows, key=lambda item: (item["class"], _as_int(item["n_cities"]), item["instance_id"])):
        instance_class = row["class"]
        if instance_class == "euclidean":
            historical_euclidean_excluded += 1
            continue
        if instance_class != "noneuclidean":
            continue
        name = row["instance_id"]
        seen_historical.add(name)
        path = ROOT / "data" / "instances" / "noneuclidean" / f"{name}.car"
        reference = reference_by_name.get(name)
        split = _historical_split(name)
        instances.append(
            _instance_row(
                name=name,
                path=path,
                benchmark_track="historical_noneuclidean",
                instance_class="noneuclidean",
                n_cities=_as_int(row["n_cities"]),
                n_cars=_as_int(row["n_cars"]),
                split=split,
                source_sha256=row.get("source_sha256", ""),
                exact_reference=reference,
                allowed_phase8_families=["reproduction", "corrected_exact", "heuristics", "sota"],
            )
        )

    for name, reference in sorted(reference_by_name.items(), key=lambda item: (_as_int(item[1]["n_cities"]), item[0])):
        if reference.get("benchmark_track") != "historical_noneuclidean" or name in seen_historical:
            continue
        path = ROOT / reference["path"]
        instances.append(
            _instance_row(
                name=name,
                path=path,
                benchmark_track="historical_noneuclidean",
                instance_class="noneuclidean",
                n_cities=_as_int(reference["n_cities"]),
                n_cars=_as_int(reference["n_cars"]),
                split=_historical_split(name),
                source_sha256=_sha256_file(path),
                exact_reference=reference,
                allowed_phase8_families=["reproduction", "corrected_exact", "heuristics", "sota"],
            )
        )
        seen_historical.add(name)

    for name, metadata in sorted(ADDITIONAL_HISTORICAL_NONEUCLIDEAN.items()):
        if name in seen_historical:
            continue
        path = ROOT / "data" / "instances" / "noneuclidean" / f"{name}.car"
        instances.append(
            _instance_row(
                name=name,
                path=path,
                benchmark_track="historical_noneuclidean",
                instance_class="noneuclidean",
                n_cities=int(metadata["n_cities"]),
                n_cars=int(metadata["n_cars"]),
                split=_historical_split(name),
                source_sha256=_sha256_file(path),
                exact_reference=None,
                allowed_phase8_families=["reproduction", "corrected_exact", "heuristics", "sota"],
            )
        )
        seen_historical.add(name)

    for row in sorted(synthetic_rows, key=lambda item: (_as_int(item["n_cities"]), item["synthetic_instance"])):
        name = row["synthetic_instance"]
        path = ROOT / "data" / "synthetic" / "euclidean" / f"{name}.car"
        reference = reference_by_name.get(name)
        instances.append(
            _instance_row(
                name=name,
                path=path,
                benchmark_track="synthetic_euclidean_variant",
                instance_class="synthetic_euclidean",
                n_cities=_as_int(row["n_cities"]),
                n_cars=_as_int(row["n_cars"]),
                split=_hashed_split(name, "synthetic_euclidean_variant"),
                source_sha256=row.get("sha256", ""),
                exact_reference=reference,
                allowed_phase8_families=["variants"],
            )
        )

    return {
        "protocol_label": "phase8_instance_split_manifest_v1",
        "date": DATE,
        "status": "active",
        "seed_base": SEED_BASE,
        "split_policy": {
            "historical_exact_anchor_policy": "Historical non-euclidean literature rows are split deterministically, but exact-gap claims are exposed only for the four DP-validated n<=13 anchors; n>=14 literature values remain source transcriptions until reconciled with a completed local oracle.",
            "historical_nonexact_policy": "Remaining historical non-euclidean instances are assigned by sha256(seed_base, track, instance) to train, validation, or locked final holdout; exact gaps remain forbidden when references are unavailable.",
            "synthetic_variant_policy": "Rule-faithful synthetic euclidean instances are assigned separately as variant evidence and never used as historical euclidean reproduction targets.",
            "final_holdout_policy": "Final-holdout rows are materialized for checksum freeze only; performance execution and inspection remain forbidden until the Phase 8 freeze checklist passes.",
        },
        "final_holdout": {
            "locked": True,
            "lock_status": "materialized_locked_not_executed",
            "execution_allowed_before_unlock": False,
            "performance_inspection_allowed_before_unlock": False,
            "minimum_runs_per_instance_after_unlock": FINAL_RUNS_PER_INSTANCE,
        },
        "source_files": {
            "instance_profile": _source_file_record(source_files.instance_profile),
            "reference_optima": _source_file_record(source_files.reference_optima),
            "synthetic_manifest": _source_file_record(source_files.synthetic_manifest),
        },
        "excluded_tracks": [
            {
                "track": "historical_euclidean",
                "row_count": historical_euclidean_excluded,
                "reason": "SD-12 Path C: historical euclidean cost matrices are generator-unavailable and excluded from reproduction/benchmark claims.",
            }
        ],
        "row_contract": [
            "instance",
            "path",
            "benchmark_track",
            "class",
            "split",
            "holdout_locked",
            "n_cities",
            "n_cars",
            "semantic_profile",
            "returnable_rule",
            "instance_sha256",
            "exact_reference_status",
            "allowed_phase8_families",
        ],
        "summary": _split_summary(instances),
        "instances": instances,
        "forbidden_claims": [
            "Do not execute or inspect final_holdout performance before the freeze checklist passes.",
            "Do not report exact gaps for rows with exact_reference_status=unavailable.",
            "Do not use synthetic euclidean rows as historical euclidean reproduction evidence.",
            "Do not treat historical euclidean rows as Phase 8 benchmark rows.",
        ],
    }


def build_config_manifest() -> dict[str, Any]:
    configurations = [_config_record(spec) for spec in _config_specs()]
    return {
        "protocol_label": "phase8_config_manifest_v1",
        "date": DATE,
        "status": "active",
        "seed_base": SEED_BASE,
        "configuration_freeze_status": "checksum_manifest_created_final_selection_not_yet_frozen",
        "budget_grid": BUDGET_GRID,
        "runs_per_instance_final": FINAL_RUNS_PER_INSTANCE,
        "paired_seed_policy": "same_seeds_per_instance_config_pair",
        "work_units_kind": "solution_cost_calls",
        "row_contract": [
            "config_id",
            "phase8_candidate_group",
            "algorithm",
            "config_label",
            "semantic_profile",
            "returnable_rule",
            "config_spec",
            "config_sha256",
            "source_protocols",
        ],
        "configurations": configurations,
        "final_holdout_policy": {
            "locked": True,
            "configs_frozen_for_final_holdout": False,
            "reason": "The manifest creates reproducible config checksums for Phase 8 readiness, but final-holdout execution still requires explicit code/config/metric freeze.",
        },
        "forbidden_claims": [
            "Do not treat this manifest as final-holdout execution approval.",
            "Do not compare configs under unequal work_units_kind.",
            "Do not change a config after reporting its config_sha256 without creating a new config_id or manifest version.",
        ],
    }


def _instance_row(
    *,
    name: str,
    path: Path,
    benchmark_track: str,
    instance_class: str,
    n_cities: int,
    n_cars: int,
    split: str,
    source_sha256: str,
    exact_reference: dict[str, str] | None,
    allowed_phase8_families: list[str],
) -> dict[str, Any]:
    exact_status = "available" if exact_reference is not None else "unavailable"
    return {
        "instance": name,
        "path": _display(path),
        "benchmark_track": benchmark_track,
        "class": instance_class,
        "split": split,
        "holdout_locked": split == "final_holdout_locked",
        "n_cities": n_cities,
        "n_cars": n_cars,
        "semantic_profile": "intended_corrected",
        "returnable_rule": "all",
        "instance_sha256": _sha256_file(path),
        "source_sha256": source_sha256,
        "exact_reference_status": exact_status,
        "exact_reference_cost": _as_int(exact_reference["cost"]) if exact_reference else None,
        "exact_reference_kind": exact_reference.get("reference_kind") if exact_reference else None,
        "exact_reference_source": exact_reference.get("source") if exact_reference else None,
        "allowed_phase8_families": allowed_phase8_families,
        "forbidden_exact_gap_claim": exact_reference is None,
    }


def _historical_split(name: str) -> str:
    for split, names in HISTORICAL_EXACT_SPLIT.items():
        if name in names:
            return split
    return _hashed_split(name, "historical_noneuclidean")


def _hashed_split(name: str, track: str) -> str:
    digest = sha256(f"{SEED_BASE}:{track}:{name}".encode("utf-8")).digest()[0]
    bucket = digest % 5
    if bucket == 0:
        return "final_holdout_locked"
    if bucket in {1, 2}:
        return "validation"
    return "train"


def _config_specs() -> list[dict[str, Any]]:
    return [
        {
            "config_id": "phase8_memetic_corrected_profile_default",
            "phase8_candidate_group": "memetic_corrected",
            "algorithm": "memetic",
            "config_label": "memetic_corrected",
            "semantic_profile": "intended_corrected",
            "returnable_rule": "all",
            "runner": "scripts/run_memetic_exact_subset.py",
            "source_protocols": ["experiments/protocols/phase5_memetic_historical_anchor_30run_v1.json"],
            "config_spec": {
                "memetic_profile": "memetic_corrected",
                "population_size": 150,
                "recombination_rate": 0.4,
                "elite_rate": 0.3,
                "iterations": 100,
                "local_passes": 2,
                "max_evaluations": "phase8_budget_grid",
            },
        },
        {
            "config_id": "phase8_grasp_vnd_control",
            "phase8_candidate_group": "grasp_vnd",
            "algorithm": "grasp_vnd",
            "config_label": "phase7_grasp_vnd_control",
            "semantic_profile": "intended_corrected",
            "returnable_rule": "all",
            "runner": "scripts/run_hard_budget_sweep.py",
            "source_protocols": ["experiments/protocols/phase7_additional_algorithms_smoke_v1.json"],
            "config_spec": {
                "cli_config": "phase7_grasp_vnd_control:30:2:1",
                "iterations": 30,
                "rcl_size": 2,
                "local_passes": 1,
            },
        },
        {
            "config_id": "phase8_ils_block_control",
            "phase8_candidate_group": "ils_block",
            "algorithm": "ils",
            "config_label": "phase7_ils_block_control",
            "semantic_profile": "intended_corrected",
            "returnable_rule": "all",
            "runner": "scripts/run_hard_budget_sweep.py",
            "source_protocols": ["experiments/protocols/phase7_additional_algorithms_smoke_v1.json"],
            "config_spec": {
                "cli_config": "phase7_ils_block_control:30:2:1:greedy:2:default:improvement:block_reinsert",
                "iterations": 30,
                "local_passes": 1,
                "initialization": "greedy",
                "perturbation_size": 2,
                "neighborhood_profile": "default",
                "acceptance": "improvement",
                "perturbation_profile": "block_reinsert",
            },
        },
        {
            "config_id": "phase8_ils_regret_control",
            "phase8_candidate_group": "ils_regret",
            "algorithm": "ils",
            "config_label": "phase6_ils_regret",
            "semantic_profile": "intended_corrected",
            "returnable_rule": "all",
            "runner": "scripts/run_hard_budget_sweep.py",
            "source_protocols": ["experiments/protocols/phase6_grasp_ils_telemetry_smoke_v1.json"],
            "config_spec": {
                "cli_config": "phase6_ils_regret:30:2:1:greedy:2:default:improvement:alns_route_block_regret",
                "iterations": 30,
                "local_passes": 1,
                "initialization": "greedy",
                "perturbation_size": 2,
                "neighborhood_profile": "default",
                "acceptance": "improvement",
                "perturbation_profile": "alns_route_block_regret",
            },
        },
        {
            "config_id": "phase8_gvns_rvnd_hybrid_control",
            "phase8_candidate_group": "gvns_rvnd_hybrid",
            "algorithm": "ils",
            "config_label": "phase6_ils_route_segment_dp",
            "semantic_profile": "intended_corrected",
            "returnable_rule": "all",
            "runner": "scripts/run_hard_budget_sweep.py",
            "source_protocols": ["experiments/protocols/phase6_grasp_ils_telemetry_smoke_v1.json"],
            "config_spec": {
                "cli_config": "phase6_ils_route_segment_dp:30:2:1:greedy:2:phase6_route_segment_dp:improvement:block_reinsert",
                "iterations": 30,
                "local_passes": 1,
                "initialization": "greedy",
                "perturbation_size": 2,
                "neighborhood_profile": "phase6_route_segment_dp",
                "acceptance": "improvement",
                "perturbation_profile": "block_reinsert",
            },
        },
        {
            "config_id": "phase8_rvnd_vns_ils_2018",
            "phase8_candidate_group": "phase7_rvnd_vns_ils_2018",
            "algorithm": "rvnd_vns_ils",
            "config_label": "phase7_rvnd_vns_ils_2018",
            "semantic_profile": "intended_corrected",
            "returnable_rule": "all",
            "runner": "scripts/run_hard_budget_sweep.py",
            "source_protocols": ["experiments/protocols/phase7_additional_algorithms_smoke_v1.json"],
            "config_spec": {
                "cli_config": "phase7_rvnd_vns_ils_2018:30:2:1:greedy:2:phase7_rvnd_vns_ils_2018:improvement:block_reinsert",
                "iterations": 30,
                "local_passes": 1,
                "initialization": "greedy",
                "perturbation_size": 2,
                "neighborhood_profile": "phase7_rvnd_vns_ils_2018",
                "acceptance": "improvement",
                "perturbation_profile": "block_reinsert",
            },
        },
        {
            "config_id": "phase8_rvnd_vns_ils_2018_source_mapped",
            "phase8_candidate_group": "phase7_rvnd_vns_ils_2018_source_mapped",
            "algorithm": "rvnd_vns_ils",
            "config_label": "phase7_rvnd_vns_ils_2018_source_mapped",
            "semantic_profile": "intended_corrected",
            "returnable_rule": "all",
            "runner": "scripts/run_hard_budget_sweep.py",
            "source_protocols": ["experiments/protocols/phase7_rvnd_vns_ils_2018_source_mapped_smoke_v1.json"],
            "config_spec": {
                "cli_config": "phase7_rvnd_vns_ils_2018_source_mapped:30:3:1:random:2:phase7_rvnd_vns_ils_2018_source_mapped:non_worsening:cars2018_vns",
                "iterations": 30,
                "local_passes": 1,
                "initialization": "random",
                "perturbation_size": 2,
                "neighborhood_profile": "phase7_rvnd_vns_ils_2018_source_mapped",
                "acceptance": "non_worsening",
                "perturbation_profile": "cars2018_vns",
            },
        },
        {
            "config_id": "phase8_alns_lns_segment_dp",
            "phase8_candidate_group": "phase7_alns_lns_segment_dp",
            "algorithm": "alns_lns",
            "config_label": "phase7_alns_lns_segment_dp",
            "semantic_profile": "intended_corrected",
            "returnable_rule": "all",
            "runner": "scripts/run_hard_budget_sweep.py",
            "source_protocols": ["experiments/protocols/phase7_additional_algorithms_smoke_v1.json"],
            "config_spec": {
                "cli_config": "phase7_alns_lns_segment_dp:30:2:1:greedy:2:route_dp:threshold:1.5:alns_segment_rebuild_dp",
                "iterations": 30,
                "local_passes": 1,
                "initialization": "greedy",
                "perturbation_size": 2,
                "neighborhood_profile": "route_dp",
                "acceptance": "threshold:1.5",
                "perturbation_profile": "alns_segment_rebuild_dp",
            },
        },
    ]


def _config_record(spec: dict[str, Any]) -> dict[str, Any]:
    record = dict(spec)
    record["config_sha256"] = _sha256_json(spec["config_spec"])
    record["budget_grid"] = BUDGET_GRID
    record["runs_per_instance_final"] = FINAL_RUNS_PER_INSTANCE
    record["frozen_for_final_holdout"] = False
    return record


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _read_reference_optima(path: Path) -> dict[str, dict[str, str]]:
    rows = _read_csv(path)
    return {row["name"]: row for row in rows}


def _split_summary(instances: list[dict[str, Any]]) -> dict[str, Any]:
    by_track = Counter(row["benchmark_track"] for row in instances)
    by_split = Counter(row["split"] for row in instances)
    by_track_split = Counter((row["benchmark_track"], row["split"]) for row in instances)
    exact_status = Counter(row["exact_reference_status"] for row in instances)
    return {
        "row_count": len(instances),
        "by_track": dict(sorted(by_track.items())),
        "by_split": dict(sorted(by_split.items())),
        "by_track_split": {
            f"{track}/{split}": count for (track, split), count in sorted(by_track_split.items())
        },
        "exact_reference_status": dict(sorted(exact_status.items())),
    }


def _source_file_record(path: Path) -> dict[str, Any]:
    return {"path": _display(path), "sha256": _sha256_file(path)}


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_json(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(payload).hexdigest()


def _as_int(value: Any) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return int(value.strip())
    return int(value)


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
        handle.write("\n")


def _display(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instance-profile", default=str(DEFAULT_INSTANCE_PROFILE))
    parser.add_argument("--reference-optima", default=str(DEFAULT_REFERENCE_OPTIMA))
    parser.add_argument("--synthetic-manifest", default=str(DEFAULT_SYNTHETIC_MANIFEST))
    parser.add_argument("--split-output", default=str(DEFAULT_SPLIT_OUTPUT))
    parser.add_argument("--config-output", default=str(DEFAULT_CONFIG_OUTPUT))
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
