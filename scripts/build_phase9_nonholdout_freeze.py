#!/usr/bin/env python3
"""Build the Phase 9 selected-candidate freeze snapshot.

The generated freeze records the post-closeout non-holdout selection decision
and the artifacts needed to reproduce that decision.  It intentionally does not
unlock final-holdout execution or performance inspection.
"""

from __future__ import annotations

import argparse
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_phase9_readiness import validate_phase9_readiness  # noqa: E402


DEFAULT_FREEZE = ROOT / "experiments" / "configs" / "phase9_nonholdout_freeze_v1.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE9_NONHOLDOUT_FREEZE.md"
DEFAULT_CLOSEOUT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase9_selection_closeout_v1.json"
DEFAULT_CLOSEOUT_REPORT = ROOT / "docs" / "PHASE9_SELECTION_CLOSEOUT.md"
DEFAULT_SUMMARY = ROOT / "experiments" / "runs" / "phase9_selection_closeout_validation_summary.csv"
DEFAULT_PAIRWISE_SUMMARY = (
    ROOT / "experiments" / "runs" / "phase9_selection_closeout_validation_pairwise_summary.csv"
)
DEFAULT_ITERATIVE_PROTOCOL = ROOT / "experiments" / "protocols" / "phase9_iterative_improvement_v1.json"
DEFAULT_PHASE8_FREEZE = ROOT / "experiments" / "configs" / "phase8_nonholdout_freeze_v1.json"

CODE_SNAPSHOT_PATHS = [
    "src/graph_optimization/cars.py",
    "src/graph_optimization/fixed_route.py",
    "src/graph_optimization/local_search.py",
    "src/graph_optimization/ils.py",
    "src/graph_optimization/grasp_vnd.py",
    "scripts/run_hard_budget_sweep.py",
    "scripts/analyze_config_pairwise.py",
    "scripts/validate_phase9_readiness.py",
    "scripts/build_phase9_nonholdout_freeze.py",
    "scripts/validate_phase9_nonholdout_freeze.py",
]
REQUIRED_REPORT_SECTIONS = [
    "Scope and Anti-Claims",
    "Selected Candidate",
    "Validation Mean-Cost Ranking",
    "Pairwise Caveats",
    "Freeze Snapshot",
    "Next Gates",
    "Validation Evidence",
    "Limitations",
]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    model = build_freeze_model(generated_on=args.generated_on)
    report = render_report(model)
    if args.json:
        print(json.dumps(model, indent=2, sort_keys=True))
    if args.dry_run:
        return 0
    write_outputs(model, report, freeze_path=Path(args.freeze_output), report_path=Path(args.report))
    print(f"wrote {_display(Path(args.freeze_output))}")
    print(f"wrote {_display(Path(args.report))}")
    return 0


def build_freeze_model(*, generated_on: str | None = None) -> dict[str, Any]:
    readiness = validate_phase9_readiness()
    if readiness.issue_count:
        raise RuntimeError(f"Phase 9 readiness validation failed: {readiness.issues[:5]}")

    closeout = _read_json(DEFAULT_CLOSEOUT_PROTOCOL)
    if closeout.get("status") != "executed":
        raise RuntimeError("Phase 9 selection closeout protocol must be executed before freezing selection")
    summary_rows = _read_csv(DEFAULT_SUMMARY)
    pairwise_rows = _read_csv(DEFAULT_PAIRWISE_SUMMARY)

    candidate = closeout["retained_candidate"]["label"]
    budgets = [int(value) for value in closeout["budgets"]]
    ranking = _ranking_by_budget(summary_rows, budgets=budgets, selected_config=candidate)
    pairwise = _pairwise_by_budget(pairwise_rows, budgets=budgets, selected_config=candidate)
    selected_rows = [row for row in summary_rows if row["config_label"] == candidate]
    selected_algorithm = selected_rows[0]["algorithm"]
    selected_parameter_signature = selected_rows[0]["parameter_signature"]

    row_counts = {
        "validation_raw_rows": _csv_data_row_count(ROOT / closeout["outputs_after_execution"]["runs"]),
        "validation_by_instance_rows": _csv_data_row_count(ROOT / closeout["outputs_after_execution"]["by_instance"]),
        "validation_summary_rows": len(summary_rows),
        "pairwise_run_rows": _csv_data_row_count(ROOT / closeout["outputs_after_execution"]["pairwise_runs"]),
        "pairwise_by_instance_rows": _csv_data_row_count(
            ROOT / closeout["outputs_after_execution"]["pairwise_by_instance"]
        ),
        "pairwise_summary_rows": len(pairwise_rows),
    }
    expected = closeout.get("execution_summary", {})
    for key, value in row_counts.items():
        if expected.get(key) is not None and expected.get(key) != value:
            raise RuntimeError(f"closeout execution_summary.{key}={expected.get(key)!r}, observed {value!r}")

    config_string = closeout["retained_candidate"]["ils_config"]
    freeze = {
        "schema_version": "phase9_nonholdout_freeze_v1",
        "generated_on": generated_on or date.today().isoformat(),
        "purpose": (
            "Freeze the Phase 9 selected non-holdout candidate after validation closeout. "
            "This artifact does not unlock final holdout execution."
        ),
        "status": "phase9_selected_candidate_frozen_holdout_locked",
        "phase": 9,
        "source_phase8_freeze": _display(DEFAULT_PHASE8_FREEZE),
        "source_phase9_protocol": _display(DEFAULT_ITERATIVE_PROTOCOL),
        "source_closeout_protocol": _display(DEFAULT_CLOSEOUT_PROTOCOL),
        "source_closeout_report": _display(DEFAULT_CLOSEOUT_REPORT),
        "final_holdout_unlocked": False,
        "final_holdout_execution_allowed": False,
        "final_holdout_performance_inspection_allowed": False,
        "final_holdout_unlock_allowed_by_this_freeze": False,
        "phase10_gate_status": "ready_for_generated_instances_and_variations",
        "phase11_gate_status": "ready_for_reproducibility_and_final_report_preparation",
        "final_holdout_gate_status": "locked_requires_separate_unlock_after_code_config_metric_seed_freeze",
        "selected_candidate": {
            "label": candidate,
            "algorithm": selected_algorithm,
            "config": config_string,
            "config_sha256": _sha256_text(config_string),
            "parameter_signature": selected_parameter_signature,
            "source_protocol": closeout["retained_candidate"]["source_protocol"],
            "selection_metric": "validation mean run cost",
            "selection_rule": (
                "Retain the candidate because it ranked first by validation mean run cost "
                "at budgets 600, 1200, and 2400 against all frozen Phase 8 controls."
            ),
        },
        "validation_freeze": {
            "protocol_label": "phase9_selection_closeout_validation_v1",
            "pairwise_protocol_label": "phase9_selection_closeout_validation_pairwise_v1",
            "budgets": budgets,
            "validation_instances": len(closeout["validation_instances"]),
            "runs_per_config_instance_budget": closeout["runs_per_instance_budget_config"],
            "candidate_count": 1,
            "frozen_control_count": len(closeout["frozen_phase8_controls"]),
            "config_count": len(closeout["frozen_phase8_controls"]) + 1,
            "work_units_kind": closeout["work_units_kind"],
            "semantic_profile": closeout["semantic_profile"],
            "returnable_rule": closeout["returnable_rule"],
            "row_counts": row_counts,
            "rankings_by_budget": ranking,
            "pairwise_by_budget": pairwise,
        },
        "statistical_caveats": _statistical_caveats(pairwise),
        "artifact_checksums": _artifact_checksums(closeout),
        "code_snapshot": _code_snapshot(),
        "claim_boundaries": [
            "Non-holdout validation selection evidence only.",
            "Final holdout remains locked, unexecuted, and uninspected.",
            "This freeze does not authorize final-holdout execution or performance inspection.",
            "The selected candidate is not a uniform stochastic dominator.",
            "ALNS and GRASP exact-match advantages at longer budgets must be reported as caveats.",
            "Synthetic euclidean rows are variant evidence, not historical euclidean reproduction.",
            "Exact gaps are limited to compatible exact-reference rows.",
            "No final top-2 or final-holdout performance claim is made by this artifact.",
        ],
        "required_report_sections": REQUIRED_REPORT_SECTIONS,
    }
    freeze["freeze_sha256_without_self"] = _sha256_json_payload(freeze)
    return freeze


def render_report(model: dict[str, Any]) -> str:
    candidate = model["selected_candidate"]
    validation = model["validation_freeze"]
    rows = validation["row_counts"]
    lines = [
        "# Phase 9 Non-Holdout Freeze",
        "",
        f"Generated: {model['generated_on']}",
        "",
        "## Scope and Anti-Claims",
        "",
        "This freeze records the Phase 9 selected non-holdout candidate after validation closeout. "
        "The final holdout remains locked, unexecuted, and uninspected.",
        "",
    ]
    for claim in model["claim_boundaries"]:
        lines.append(f"- {claim}")
    lines.extend(
        [
            "",
            "## Selected Candidate",
            "",
            f"- Label: `{candidate['label']}`.",
            f"- Algorithm: `{candidate['algorithm']}`.",
            f"- Config: `{candidate['config']}`.",
            f"- Parameter signature: `{candidate['parameter_signature']}`.",
            f"- Config SHA-256: `{candidate['config_sha256']}`.",
            f"- Selection metric: `{candidate['selection_metric']}`.",
            "",
            "## Validation Mean-Cost Ranking",
            "",
            "| budget | selected rank | selected mean cost | next best config | next best mean cost |",
            "|---:|---:|---:|---|---:|",
        ]
    )
    for budget_row in validation["rankings_by_budget"]:
        selected = budget_row["selected"]
        runner_up = budget_row["ranking"][1]
        lines.append(
            f"| {budget_row['budget']} | {selected['rank']} | {selected['mean_run_cost']:.3f} | "
            f"`{runner_up['config_label']}` | {runner_up['mean_run_cost']:.3f} |"
        )
    lines.extend(
        [
            "",
            "## Pairwise Caveats",
            "",
        ]
    )
    for caveat in model["statistical_caveats"]:
        lines.append(f"- {caveat}")
    lines.extend(
        [
            "",
            "These caveats are part of the freeze. The selected candidate wins the primary mean-cost rule, "
            "but the report must not describe it as a uniform stochastic dominator.",
            "",
            "## Freeze Snapshot",
            "",
            f"- Freeze status: `{model['status']}`.",
            f"- Phase 10 gate status: `{model['phase10_gate_status']}`.",
            f"- Phase 11 gate status: `{model['phase11_gate_status']}`.",
            f"- Final-holdout gate status: `{model['final_holdout_gate_status']}`.",
            f"- Validation instances: `{validation['validation_instances']}`.",
            f"- Frozen controls: `{validation['frozen_control_count']}`.",
            f"- Budgets: `{validation['budgets']}`.",
            f"- Raw validation rows: `{rows['validation_raw_rows']}`.",
            f"- Pairwise rows: `{rows['pairwise_run_rows']}`.",
            f"- Git HEAD: `{model['code_snapshot']['git_head']}`.",
            f"- Worktree dirty at snapshot time: `{model['code_snapshot']['worktree_dirty']}`.",
            "",
            "## Next Gates",
            "",
            "- Phase 10 may proceed with generated instances and variations using versioned manifests.",
            "- Phase 11 may prepare reproducibility packaging and the final report with the Phase 9 caveats intact.",
            "- Final holdout execution still requires a separate explicit unlock artifact after code, config, "
            "metric, seed, and split freeze.",
            "",
            "## Validation Evidence",
            "",
            "- `python scripts/build_phase9_nonholdout_freeze.py --generated-on 2026-06-29`",
            "- `python scripts/validate_phase9_nonholdout_freeze.py --json`",
            "- `python scripts/validate_reproducibility_hygiene.py --include-csv --json`",
            "- `python -m unittest tests.test_phase9_nonholdout_freeze`",
            "",
            "## Limitations",
            "",
            "- This freeze uses validation mean run cost as declared in the closeout protocol, not final-holdout "
            "performance.",
            "- Exact-match counts favor ALNS and GRASP on some longer-budget diagnostics; these are secondary "
            "metrics but must be preserved in the final report.",
            "- Synthetic euclidean evidence is a generated variant track and is not evidence for the lost "
            "historical euclidean cost matrices.",
            "- The worktree is dirty; a clean commit or tag remains required before any future final-holdout "
            "unlock.",
            "",
        ]
    )
    return "\n".join(lines)


def write_outputs(
    model: dict[str, Any],
    report: str,
    *,
    freeze_path: Path = DEFAULT_FREEZE,
    report_path: Path = DEFAULT_REPORT,
) -> None:
    freeze_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with freeze_path.open("w", encoding="utf-8") as handle:
        json.dump(model, handle, indent=2, sort_keys=True)
        handle.write("\n")
    report_path.write_text(report, encoding="utf-8")


def _ranking_by_budget(
    rows: list[dict[str, str]],
    *,
    budgets: list[int],
    selected_config: str,
) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for budget in budgets:
        budget_rows = [row for row in rows if int(row["max_evaluations"]) == budget]
        ranked = sorted(budget_rows, key=lambda row: float(row["mean_run_cost"]))
        ranking = [
            {
                "rank": rank,
                "algorithm": row["algorithm"],
                "config_label": row["config_label"],
                "mean_run_cost": float(row["mean_run_cost"]),
                "mean_run_gap_to_exact_percent": _optional_float(row["mean_run_gap_to_exact_percent"]),
                "run_level_exact_matches": int(row["run_level_exact_matches"]),
                "total_runs": int(row["total_runs"]),
            }
            for rank, row in enumerate(ranked, start=1)
        ]
        selected = [row for row in ranking if row["config_label"] == selected_config]
        if len(selected) != 1:
            raise RuntimeError(f"expected one selected row for budget {budget}, got {len(selected)}")
        output.append({"budget": budget, "selected": selected[0], "ranking": ranking})
    return output


def _pairwise_by_budget(
    rows: list[dict[str, str]],
    *,
    budgets: list[int],
    selected_config: str,
) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for row in rows:
        if row["first_config_label"] != selected_config:
            raise RuntimeError(f"unexpected first_config_label {row['first_config_label']!r}")
    for budget in budgets:
        budget_rows = [row for row in rows if int(row["max_evaluations"]) == budget]
        output.append(
            {
                "budget": budget,
                "pairs": [
                    {
                        "pair_label": row["pair_label"],
                        "control_config_label": row["second_config_label"],
                        "first_better_runs": int(row["first_better_runs"]),
                        "second_better_runs": int(row["second_better_runs"]),
                        "tie_runs": int(row["tie_runs"]),
                        "mean_delta_cost_first_minus_second": float(row["mean_delta_cost_first_minus_second"]),
                        "two_sided_sign_test_p": float(row["two_sided_sign_test_p"]),
                        "first_exact_match_runs": int(row["first_exact_match_runs"]),
                        "second_exact_match_runs": int(row["second_exact_match_runs"]),
                    }
                    for row in sorted(budget_rows, key=lambda item: item["pair_label"])
                ],
            }
        )
    return output


def _statistical_caveats(pairwise_by_budget: list[dict[str, Any]]) -> list[str]:
    caveats: list[str] = []
    for budget_row in pairwise_by_budget:
        budget = budget_row["budget"]
        for pair in budget_row["pairs"]:
            control = pair["control_config_label"]
            if pair["second_better_runs"] > pair["first_better_runs"]:
                caveats.append(
                    f"At budget {budget}, `{control}` wins more paired runs "
                    f"({pair['second_better_runs']} vs {pair['first_better_runs']}) despite the candidate's "
                    f"lower mean cost delta ({pair['mean_delta_cost_first_minus_second']:.3f})."
                )
            if pair["second_exact_match_runs"] > pair["first_exact_match_runs"]:
                caveats.append(
                    f"At budget {budget}, `{control}` has more exact-match runs "
                    f"({pair['second_exact_match_runs']} vs {pair['first_exact_match_runs']})."
                )
    return caveats or ["No secondary paired-run or exact-match caveats were detected."]


def _artifact_checksums(closeout: dict[str, Any]) -> dict[str, dict[str, str]]:
    paths = {
        "phase8_nonholdout_freeze": _display(DEFAULT_PHASE8_FREEZE),
        "phase9_iterative_protocol": _display(DEFAULT_ITERATIVE_PROTOCOL),
        "phase9_selection_closeout_protocol": _display(DEFAULT_CLOSEOUT_PROTOCOL),
        "phase9_selection_closeout_report": _display(DEFAULT_CLOSEOUT_REPORT),
    }
    for key, path in closeout["outputs_after_execution"].items():
        paths[f"phase9_selection_closeout_{key}"] = path
    checksums: dict[str, dict[str, str]] = {}
    for name, relative in sorted(paths.items()):
        path = ROOT / relative
        checksums[name] = {"path": relative, "sha256": _sha256_file(path)}
    return checksums


def _code_snapshot() -> dict[str, Any]:
    return {
        "git_head": _run_text(["git", "rev-parse", "HEAD"]) or "unknown",
        "worktree_dirty": bool(_run_text(["git", "status", "--short"])),
        "worktree_status_sha256": _sha256_text(_run_text(["git", "status", "--short"]) or ""),
        "snapshot_policy": (
            "Checksum snapshot for selected Phase 9 non-holdout candidate. A clean commit/tag remains "
            "required before any final-holdout execution approval."
        ),
        "source_files": {
            relative: {
                "exists": (ROOT / relative).exists(),
                "sha256": _sha256_file(ROOT / relative) if (ROOT / relative).exists() else None,
            }
            for relative in CODE_SNAPSHOT_PATHS
        },
    }


def _read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise RuntimeError(f"{_display(path)} must contain a JSON object")
    return data


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _csv_data_row_count(path: Path) -> int:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        next(reader, None)
        return sum(1 for _ in reader)


def _optional_float(value: str) -> float | None:
    return float(value) if value else None


def _sha256_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_text(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def _sha256_json_payload(payload: dict[str, Any]) -> str:
    clone = dict(payload)
    clone.pop("freeze_sha256_without_self", None)
    serialized = json.dumps(clone, sort_keys=True, separators=(",", ":"))
    return sha256(serialized.encode("utf-8")).hexdigest()


def _run_text(cmd: list[str]) -> str | None:
    try:
        completed = subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True, text=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return completed.stdout.strip()


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generated-on", default=None)
    parser.add_argument("--freeze-output", default=str(DEFAULT_FREEZE))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
