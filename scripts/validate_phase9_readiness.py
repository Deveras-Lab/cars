#!/usr/bin/env python3
"""Validate Phase 9 train/validation readiness artifacts."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_phase9_train_validation_analysis import REQUIRED_REPORT_SECTIONS  # noqa: E402
from validate_phase8_nonholdout_freeze import validate_freeze  # noqa: E402


DEFAULT_PROTOCOL = ROOT / "experiments" / "protocols" / "phase9_iterative_improvement_v1.json"
DEFAULT_ANALYSIS = ROOT / "experiments" / "runs" / "phase9_train_validation_baseline_analysis.json"
DEFAULT_REPORT = ROOT / "docs" / "PHASE9_ITERATIVE_IMPROVEMENT.md"
ALLOWED_SPLITS = {"train", "validation"}


@dataclass(frozen=True)
class Phase9ReadinessResult:
    issue_count: int
    issues: list[str]
    summary: dict[str, Any]


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    result = validate_phase9_readiness(
        protocol_path=Path(args.protocol),
        analysis_path=Path(args.analysis),
        report_path=Path(args.report),
    )
    payload = {"status": "ok" if result.issue_count == 0 else "failed", **result.summary, "issues": result.issues}
    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(f"phase9 readiness validation {payload['status']}: {result.issue_count} issue(s)")
        for issue in result.issues[: args.max_printed_issues]:
            print(f"- {issue}")
        if result.issue_count > args.max_printed_issues:
            print(f"- ... {result.issue_count - args.max_printed_issues} additional issue(s) omitted")
    return 0 if result.issue_count == 0 else 2


def validate_phase9_readiness(
    *,
    protocol_path: Path = DEFAULT_PROTOCOL,
    analysis_path: Path = DEFAULT_ANALYSIS,
    report_path: Path = DEFAULT_REPORT,
) -> Phase9ReadinessResult:
    issues: list[str] = []
    freeze_result = validate_freeze(check_code_snapshot=False)
    if freeze_result.issue_count:
        issues.append(f"phase8 non-holdout freeze gate failed with {freeze_result.issue_count} issue(s)")
    protocol = _read_json(protocol_path, "protocol", issues)
    analysis = _read_json(analysis_path, "analysis", issues)
    report = _read_text(report_path, "report", issues)
    if protocol is not None:
        _validate_protocol(protocol, protocol_path, issues)
    if analysis is not None:
        _validate_analysis(analysis, analysis_path, protocol, issues)
    if report is not None:
        _validate_report(report, report_path, issues)
    summary = {
        "completion_status": "phase9_train_validation_readiness_validated" if not issues else "not_ready",
        "phase9_gate_status": "ready_for_cycle_1_train_tuning" if not issues else "blocked",
        "final_holdout_unlocked": bool((analysis or {}).get("final_holdout_unlocked")),
        "protocol": _display(protocol_path),
        "analysis": _display(analysis_path),
        "report": _display(report_path),
        "cycle_count": len((protocol or {}).get("candidate_cycles", [])) if isinstance(protocol, dict) else 0,
        "max_hypothesis_cycles": ((protocol or {}).get("selection_policy", {}) or {}).get("max_hypothesis_cycles"),
        "anti_claims": [
            "This validates Phase 9 train/validation readiness only.",
            "The final holdout remains locked.",
            "No Phase 9 candidate has been promoted by this readiness gate.",
        ],
    }
    return Phase9ReadinessResult(len(issues), issues, summary)


def _validate_protocol(protocol: dict[str, Any], path: Path, issues: list[str]) -> None:
    if protocol.get("protocol_label") != "phase9_iterative_improvement_v1":
        issues.append("protocol.protocol_label: expected phase9_iterative_improvement_v1")
    if protocol.get("phase") != 9:
        issues.append("protocol.phase: expected 9")
    if protocol.get("work_units_kind") != "solution_cost_calls":
        issues.append("protocol.work_units_kind: expected solution_cost_calls")
    if set(protocol.get("allowed_input_splits", [])) != ALLOWED_SPLITS:
        issues.append("protocol.allowed_input_splits: expected train and validation")
    if "final_holdout_locked" not in protocol.get("forbidden_input_splits", []):
        issues.append("protocol.forbidden_input_splits: must include final_holdout_locked")
    holdout = protocol.get("final_holdout_policy", {})
    for key in ("locked",):
        if holdout.get(key) is not True:
            issues.append(f"protocol.final_holdout_policy.{key}: expected true")
    for key in ("execution_allowed", "performance_inspection_allowed", "unlock_allowed_by_this_protocol"):
        if holdout.get(key) is not False:
            issues.append(f"protocol.final_holdout_policy.{key}: expected false")
    policy = protocol.get("selection_policy", {})
    if int(policy.get("max_hypothesis_cycles", 0)) > 8:
        issues.append("protocol.selection_policy.max_hypothesis_cycles: must be <= 8")
    if policy.get("train_split") != "train":
        issues.append("protocol.selection_policy.train_split: expected train")
    if policy.get("validation_split") != "validation":
        issues.append("protocol.selection_policy.validation_split: expected validation")
    if "auc" not in str(policy.get("primary_metric", "")).lower():
        issues.append("protocol.selection_policy.primary_metric: must be AUC-based")
    cycles = protocol.get("candidate_cycles", [])
    if not isinstance(cycles, list) or not cycles:
        issues.append("protocol.candidate_cycles: must be a non-empty list")
    elif len(cycles) > int(policy.get("max_hypothesis_cycles", 0)):
        issues.append("protocol.candidate_cycles: exceeds max_hypothesis_cycles")
    for index, cycle in enumerate(cycles if isinstance(cycles, list) else [], start=1):
        if not isinstance(cycle, dict):
            issues.append(f"protocol.candidate_cycles[{index}]: must be an object")
            continue
        for key in ("cycle_id", "candidate_id", "status", "tuning_split", "selection_split", "minimum_evidence"):
            if key not in cycle:
                issues.append(f"protocol.candidate_cycles[{index}].{key}: missing")
        if cycle.get("tuning_split") != "train":
            issues.append(f"protocol.candidate_cycles[{index}].tuning_split: expected train")
        if cycle.get("selection_split") != "validation":
            issues.append(f"protocol.candidate_cycles[{index}].selection_split: expected validation")
    forbidden = " ".join(str(value).lower() for value in protocol.get("forbidden_claims", []))
    for token in ("final_holdout", "validation", "synthetic euclidean", "exact gaps"):
        if token not in forbidden:
            issues.append(f"{_display(path)} forbidden_claims: missing {token!r}")


def _validate_analysis(
    analysis: dict[str, Any],
    path: Path,
    protocol: dict[str, Any] | None,
    issues: list[str],
) -> None:
    if analysis.get("schema_version") != "phase9_train_validation_baseline_analysis_v1":
        issues.append("analysis.schema_version: expected phase9_train_validation_baseline_analysis_v1")
    if analysis.get("status") != "ok":
        issues.append("analysis.status: expected ok")
    if analysis.get("analysis_scope") != "phase9_train_validation_baseline":
        issues.append("analysis.analysis_scope: expected phase9_train_validation_baseline")
    if analysis.get("phase9_gate_status") != "ready_for_cycle_1_train_tuning":
        issues.append("analysis.phase9_gate_status: expected ready_for_cycle_1_train_tuning")
    if analysis.get("final_holdout_rows") != 0:
        issues.append("analysis.final_holdout_rows: expected 0")
    if analysis.get("final_holdout_unlocked") is not False:
        issues.append("analysis.final_holdout_unlocked: expected false")
    if set(analysis.get("splits", [])) != ALLOWED_SPLITS:
        issues.append("analysis.splits: expected train and validation")
    rankings = analysis.get("split_rankings", [])
    if not isinstance(rankings, list) or not rankings:
        issues.append("analysis.split_rankings: must be a non-empty list")
    else:
        for index, row in enumerate(rankings, start=1):
            if row.get("split") not in ALLOWED_SPLITS:
                issues.append(f"analysis.split_rankings[{index}].split: unexpected {row.get('split')!r}")
            if row.get("observed_best_gap_auc_percent") is None:
                issues.append(f"analysis.split_rankings[{index}].observed_best_gap_auc_percent: missing")
            if not row.get("observed_rank"):
                issues.append(f"analysis.split_rankings[{index}].observed_rank: missing")
    if protocol is not None and analysis.get("protocol_label") != protocol.get("protocol_label"):
        issues.append("analysis.protocol_label: does not match protocol")
    hashes = analysis.get("source_artifacts", {})
    if not isinstance(hashes, dict) or not hashes:
        issues.append("analysis.source_artifacts: missing or empty")
    else:
        for name, record in hashes.items():
            if not isinstance(record, dict):
                issues.append(f"analysis.source_artifacts.{name}: must be an object")
                continue
            source_path = ROOT / str(record.get("path", ""))
            if not source_path.exists():
                issues.append(f"analysis.source_artifacts.{name}: missing path {_display(source_path)}")
                continue
            if _sha256_file(source_path) != record.get("sha256"):
                issues.append(f"analysis.source_artifacts.{name}: sha256 mismatch")
    if analysis.get("analysis_sha256_without_self") != _sha256_json_payload(analysis):
        issues.append(f"{_display(path)}: analysis_sha256_without_self mismatch")


def _validate_report(report: str, path: Path, issues: list[str]) -> None:
    for section in REQUIRED_REPORT_SECTIONS:
        if f"## {section}" not in report:
            issues.append(f"{_display(path)}: missing section {section!r}")
    lowered = report.lower()
    for token in ("final holdout remains locked", "train", "validation", "not an exact optimality gap"):
        if token not in lowered:
            issues.append(f"{_display(path)}: missing phrase {token!r}")


def _read_json(path: Path, label: str, issues: list[str]) -> dict[str, Any] | None:
    if not path.exists():
        issues.append(f"{label}: missing artifact {_display(path)}")
        return None
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except json.JSONDecodeError as exc:
        issues.append(f"{label}: invalid JSON at line {exc.lineno}: {exc.msg}")
        return None
    if not isinstance(data, dict):
        issues.append(f"{label}: root must be a JSON object")
        return None
    return data


def _read_text(path: Path, label: str, issues: list[str]) -> str | None:
    if not path.exists():
        issues.append(f"{label}: missing artifact {_display(path)}")
        return None
    return path.read_text(encoding="utf-8")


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


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", default=str(DEFAULT_PROTOCOL))
    parser.add_argument("--analysis", default=str(DEFAULT_ANALYSIS))
    parser.add_argument("--report", default=str(DEFAULT_REPORT))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-printed-issues", type=int, default=20)
    return parser.parse_args(argv)


if __name__ == "__main__":
    raise SystemExit(main())
