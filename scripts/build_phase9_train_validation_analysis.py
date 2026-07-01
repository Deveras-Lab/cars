#!/usr/bin/env python3
"""Build Phase 9 train/validation baseline metrics from Phase 8 artifacts."""

from __future__ import annotations

import argparse
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys
from statistics import mean
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_phase8_nonholdout_freeze import validate_freeze  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase9_iterative_improvement_v1.json"
DEFAULT_OUTPUT = ROOT / "experiments" / "runs" / "phase9_train_validation_baseline_analysis.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE9_ITERATIVE_IMPROVEMENT.md"
ALLOWED_SPLITS = {"train", "validation"}
REQUIRED_REPORT_SECTIONS = [
    "Scope and Lock",
    "Metric Definitions",
    "Train Validation Baseline",
    "Phase 9 Cycle Queue",
    "Decision Rules",
    "Validation Commands",
]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    protocol = _read_json(Path(args.protocol))
    model = build_analysis_model(protocol, generated_on=args.generated_on)
    rendered_report = render_report(model, protocol)
    if args.json:
        print(json.dumps(model, indent=2, sort_keys=True))
    if args.dry_run:
        return 0
    write_outputs(model, rendered_report, output=Path(args.output), report_path=Path(args.report))
    print(f"wrote {_display(Path(args.output))}")
    print(f"wrote {_display(Path(args.report))}")
    return 0


def build_analysis_model(protocol: dict[str, Any], *, generated_on: str | None = None) -> dict[str, Any]:
    freeze_result = validate_freeze(check_code_snapshot=False)
    if freeze_result.issue_count:
        raise RuntimeError(f"Phase 8 non-holdout freeze is not valid: {freeze_result.issues[:5]}")
    _validate_protocol_shape(protocol)

    rows = _load_input_rows(protocol)
    final_holdout_rows = [row for row in rows if row.get("split") == "final_holdout_locked"]
    if final_holdout_rows:
        raise RuntimeError("Phase 9 analysis refuses final_holdout_locked rows")
    split_values = sorted({row.get("split", "") for row in rows})
    unexpected = sorted(set(split_values) - ALLOWED_SPLITS)
    if unexpected:
        raise RuntimeError(f"Phase 9 analysis saw unexpected split(s): {unexpected}")

    source_hashes = _source_hashes(protocol)
    metric_rows = _build_metric_rows(rows)
    split_rankings = _rank_metric_rows(metric_rows)
    model = {
        "schema_version": "phase9_train_validation_baseline_analysis_v1",
        "generated_on": generated_on or date.today().isoformat(),
        "protocol_label": protocol["protocol_label"],
        "analysis_scope": "phase9_train_validation_baseline",
        "status": "ok",
        "phase8_freeze_gate_status": freeze_result.summary["phase8_gate_status"],
        "phase9_gate_status": "ready_for_cycle_1_train_tuning",
        "train_split": protocol["selection_policy"]["train_split"],
        "validation_split": protocol["selection_policy"]["validation_split"],
        "final_holdout_rows": 0,
        "final_holdout_unlocked": False,
        "row_count": len(rows),
        "families": sorted({row["family"] for row in rows}),
        "splits": split_values,
        "budgets": sorted({int(row["max_evaluations"]) for row in rows}),
        "configs": sorted({row["config_id"] for row in rows}),
        "source_artifacts": source_hashes,
        "metric_definitions": {
            "observed_best_gap_auc_percent": (
                "A budget-normalized trapezoid AUC of percent excess over the best observed mean cost "
                "for the same family, split, instance, and budget. This is a non-holdout selection "
                "surrogate, not an exact optimality gap."
            ),
            "exact_gap_auc_percent": (
                "A budget-normalized trapezoid AUC of gap_to_exact_percent, computed only for rows "
                "where exact references are present under the same semantic profile."
            ),
        },
        "split_rankings": split_rankings,
        "phase9_cycle_queue": _cycle_queue(protocol),
        "selection_observations": _selection_observations(split_rankings),
        "anti_claims": protocol["forbidden_claims"],
    }
    model["analysis_sha256_without_self"] = _sha256_json_payload(model)
    return model


def render_report(model: dict[str, Any], protocol: dict[str, Any]) -> str:
    lines = [
        "# Phase 9 Iterative Improvement Plan",
        "",
        f"Generated: {model['generated_on']}",
        "",
        "## Scope and Lock",
        "",
        "Phase 9 starts from the Phase 8 non-holdout freeze and uses only train and validation rows. "
        "The final holdout remains locked, unexecuted, and uninspected.",
        "",
    ]
    for claim in model["anti_claims"]:
        lines.append(f"- {claim}")
    lines.extend(
        [
            "",
            "## Metric Definitions",
            "",
            f"- Primary metric: `{protocol['selection_policy']['primary_metric']}`.",
            "- `observed_best_gap_auc_percent`: percent excess over the best observed mean non-holdout cost "
            "at the same split, instance, and budget; this is not an exact optimality gap.",
            "- `exact_gap_auc_percent`: exact-gap AUC only where compatible exact references exist.",
            "- Train is for tuning; validation is for selection after settings are frozen.",
            "",
            "## Train Validation Baseline",
            "",
            f"- Rows analyzed: `{model['row_count']}`.",
            f"- Families: `{', '.join(model['families'])}`.",
            f"- Budgets: `{model['budgets']}`.",
            "",
        ]
    )
    for family in model["families"]:
        for split in ("train", "validation"):
            rows = [
                row for row in model["split_rankings"]
                if row["family"] == family and row["split"] == split
            ]
            if not rows:
                continue
            lines.extend(
                [
                    f"### {family} / {split}",
                    "",
                    "| Observed Rank | Config | Observed AUC % | Exact AUC % | Exact refs | Instances | Rows |",
                    "| ---: | --- | ---: | ---: | ---: | ---: | ---: |",
                ]
            )
            for row in rows:
                lines.append(
                    "| {rank} | `{config}` | {obs:.3f} | {exact} | {exact_n} | {inst} | {rows} |".format(
                        rank=row["observed_rank"],
                        config=row["config_id"],
                        obs=row["observed_best_gap_auc_percent"],
                        exact=_format_optional_float(row["exact_gap_auc_percent"]),
                        exact_n=row["exact_reference_instance_count"],
                        inst=row["instance_count"],
                        rows=row["row_count"],
                    )
                )
            lines.append("")
    lines.extend(
        [
            "## Phase 9 Cycle Queue",
            "",
        ]
    )
    for cycle in model["phase9_cycle_queue"]:
        lines.append(
            f"- `{cycle['cycle_id']}`: `{cycle['candidate_id']}`; status `{cycle['status']}`; "
            f"train `{cycle['tuning_split']}`, validation `{cycle['selection_split']}`."
        )
    lines.extend(
        [
            "",
            "## Decision Rules",
            "",
            f"- Maximum hypothesis cycles: `{protocol['selection_policy']['max_hypothesis_cycles']}`.",
            f"- Promotion rule: {protocol['selection_policy']['promotion_rule']}",
            f"- Removal rule: {protocol['selection_policy']['removal_rule']}",
            "- Any Phase 9 candidate remains non-holdout evidence until a separate final-holdout unlock and execution exists.",
            "",
            "## Validation Commands",
            "",
            "- `python scripts/validate_phase8_nonholdout_freeze.py --json`",
            "- `python scripts/build_phase9_train_validation_analysis.py --generated-on 2026-06-29`",
            "- `python scripts/validate_phase9_readiness.py --json`",
            "",
        ]
    )
    return "\n".join(lines)


def write_outputs(
    model: dict[str, Any],
    rendered_report: str,
    *,
    output: Path = DEFAULT_OUTPUT,
    report_path: Path = DEFAULT_REPORT,
) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        json.dump(model, handle, indent=2, sort_keys=True)
        handle.write("\n")
    report_path.write_text(report_text(rendered_report), encoding="utf-8")


def report_text(value: str) -> str:
    return value if value.endswith("\n") else value + "\n"


def _load_input_rows(protocol: dict[str, Any]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for artifact in protocol.get("input_artifacts", []):
        path = ROOT / str(artifact["raw"])
        with path.open(newline="", encoding="utf-8") as handle:
            rows.extend(csv.DictReader(handle))
    return rows


def _source_hashes(protocol: dict[str, Any]) -> dict[str, dict[str, str]]:
    output = {
        "protocol": {"path": _display(DEFAULT_PROTOCOL), "sha256": _sha256_file(DEFAULT_PROTOCOL)},
        "phase8_freeze": {
            "path": str(protocol["phase8_freeze"]),
            "sha256": _sha256_file(ROOT / str(protocol["phase8_freeze"])),
        },
    }
    for artifact in protocol.get("input_artifacts", []):
        for key in ("raw", "statistics"):
            path = ROOT / str(artifact[key])
            output[f"{artifact['family']}_{key}"] = {"path": _display(path), "sha256": _sha256_file(path)}
    return output


def _build_metric_rows(rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    grouped_costs: dict[tuple[str, str, str, str, int], list[float]] = {}
    grouped_exact_gaps: dict[tuple[str, str, str, str, int], list[float]] = {}
    raw_counts: dict[tuple[str, str, str], int] = {}
    for row in rows:
        if row.get("status") != "ok":
            continue
        family = row["family"]
        split = row["split"]
        config = row["config_id"]
        name = row["name"]
        budget = int(row["max_evaluations"])
        grouped_costs.setdefault((family, split, config, name, budget), []).append(float(row["best_cost"]))
        raw_counts[(family, split, config)] = raw_counts.get((family, split, config), 0) + 1
        gap = _float_or_none(row.get("gap_to_exact_percent"))
        if gap is not None:
            grouped_exact_gaps.setdefault((family, split, config, name, budget), []).append(gap)

    mean_cost = {key: mean(values) for key, values in grouped_costs.items()}
    mean_exact_gap = {key: mean(values) for key, values in grouped_exact_gaps.items()}
    best_cost: dict[tuple[str, str, str, int], float] = {}
    for (family, split, _config, name, budget), value in mean_cost.items():
        key = (family, split, name, budget)
        best_cost[key] = min(best_cost.get(key, value), value)

    observed_gap: dict[tuple[str, str, str, str, int], float] = {}
    for (family, split, config, name, budget), value in mean_cost.items():
        baseline = best_cost[(family, split, name, budget)]
        observed_gap[(family, split, config, name, budget)] = 100.0 * (value - baseline) / baseline if baseline else 0.0

    configs = sorted({(family, split, config) for family, split, config, _name, _budget in mean_cost})
    output = []
    for family, split, config in configs:
        instance_names = sorted(
            {
                name
                for f, s, c, name, _budget in mean_cost
                if f == family and s == split and c == config
            }
        )
        observed_aucs = []
        exact_aucs = []
        for name in instance_names:
            observed_points = {
                budget: observed_gap[(family, split, config, name, budget)]
                for f, s, c, n, budget in observed_gap
                if f == family and s == split and c == config and n == name
            }
            if observed_points:
                observed_aucs.append(_budget_auc(observed_points))
            exact_points = {
                budget: mean_exact_gap[(family, split, config, name, budget)]
                for f, s, c, n, budget in mean_exact_gap
                if f == family and s == split and c == config and n == name
            }
            if exact_points:
                exact_aucs.append(_budget_auc(exact_points))
        output.append(
            {
                "family": family,
                "split": split,
                "config_id": config,
                "instance_count": len(instance_names),
                "exact_reference_instance_count": len(exact_aucs),
                "row_count": raw_counts.get((family, split, config), 0),
                "observed_best_gap_auc_percent": mean(observed_aucs) if observed_aucs else None,
                "exact_gap_auc_percent": mean(exact_aucs) if exact_aucs else None,
            }
        )
    return output


def _rank_metric_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    output = [dict(row) for row in rows]
    for family in sorted({row["family"] for row in output}):
        for split in sorted({row["split"] for row in output if row["family"] == family}):
            group = [row for row in output if row["family"] == family and row["split"] == split]
            group.sort(key=lambda row: (row["observed_best_gap_auc_percent"], row["config_id"]))
            for rank, row in enumerate(group, start=1):
                row["observed_rank"] = rank
            exact_group = [row for row in group if row["exact_gap_auc_percent"] is not None]
            exact_group.sort(key=lambda row: (row["exact_gap_auc_percent"], row["config_id"]))
            for rank, row in enumerate(exact_group, start=1):
                row["exact_rank"] = rank
            for row in group:
                row.setdefault("exact_rank", None)
    output.sort(key=lambda row: (row["family"], row["split"], row["observed_rank"], row["config_id"]))
    return output


def _selection_observations(rows: list[dict[str, Any]]) -> list[str]:
    observations = []
    for family in sorted({row["family"] for row in rows}):
        train = _best_row(rows, family, "train")
        validation = _best_row(rows, family, "validation")
        if train:
            observations.append(
                f"{family} train observed-AUC leader is {train['config_id']} "
                f"({train['observed_best_gap_auc_percent']:.3f}%)."
            )
        if validation:
            observations.append(
                f"{family} validation observed-AUC leader is {validation['config_id']} "
                f"({validation['observed_best_gap_auc_percent']:.3f}%)."
            )
        if train and validation and train["config_id"] != validation["config_id"]:
            observations.append(
                f"{family} train and validation leaders differ; Phase 9 must avoid selecting from train alone."
            )
    observations.append("Final holdout remains locked; these observations cannot be used as final-test claims.")
    return observations


def _best_row(rows: list[dict[str, Any]], family: str, split: str) -> dict[str, Any] | None:
    candidates = [row for row in rows if row["family"] == family and row["split"] == split]
    if not candidates:
        return None
    return min(candidates, key=lambda row: (row["observed_rank"], row["config_id"]))


def _cycle_queue(protocol: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "cycle_id": row["cycle_id"],
            "candidate_id": row["candidate_id"],
            "status": row["status"],
            "target_config_family": row["target_config_family"],
            "tuning_split": row["tuning_split"],
            "selection_split": row["selection_split"],
            "goal": row["goal"],
        }
        for row in protocol["candidate_cycles"]
    ]


def _budget_auc(points: dict[int, float]) -> float:
    ordered = sorted(points.items())
    if not ordered:
        return 0.0
    if len(ordered) == 1:
        return ordered[0][1]
    min_budget = ordered[0][0]
    max_budget = ordered[-1][0]
    if max_budget == min_budget:
        return mean(value for _budget, value in ordered)
    auc = 0.0
    for (left_budget, left_value), (right_budget, right_value) in zip(ordered, ordered[1:]):
        width = (right_budget - left_budget) / (max_budget - min_budget)
        auc += width * (left_value + right_value) / 2.0
    return auc


def _validate_protocol_shape(protocol: dict[str, Any]) -> None:
    if protocol.get("protocol_label") != "phase9_iterative_improvement_v1":
        raise ValueError("protocol_label must be phase9_iterative_improvement_v1")
    if protocol.get("phase") != 9:
        raise ValueError("phase must be 9")
    if protocol.get("final_holdout_policy", {}).get("locked") is not True:
        raise ValueError("final_holdout_policy.locked must be true")
    if protocol.get("final_holdout_policy", {}).get("execution_allowed") is not False:
        raise ValueError("final_holdout_policy.execution_allowed must be false")
    if set(protocol.get("allowed_input_splits", [])) != ALLOWED_SPLITS:
        raise ValueError("allowed_input_splits must be train and validation")
    if "final_holdout_locked" not in protocol.get("forbidden_input_splits", []):
        raise ValueError("forbidden_input_splits must include final_holdout_locked")
    policy = protocol.get("selection_policy", {})
    if int(policy.get("max_hypothesis_cycles", 0)) > 8:
        raise ValueError("selection_policy.max_hypothesis_cycles must be at most 8")
    for token in ("train", "validation"):
        if token not in json.dumps(policy).lower():
            raise ValueError(f"selection_policy must mention {token}")


def _read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{_display(path)} must contain a JSON object")
    return data


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_json_payload(payload: dict[str, Any]) -> str:
    clone = dict(payload)
    clone.pop("analysis_sha256_without_self", None)
    serialized = json.dumps(clone, sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


def _float_or_none(value: Any) -> float | None:
    if value in {None, ""}:
        return None
    return float(value)


def _format_optional_float(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.3f}"


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--generated-on", default=None)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
