#!/usr/bin/env python3
"""Parallel Phase 11 runner (validation self-check + final holdout).

Splits the paired runs into disjoint --run-offset windows executed in parallel
by scripts/run_hard_budget_sweep.py. Seeds use the run *value*
(seed_base + budget_index*100000 + instance_index*1000 + run), so disjoint run
windows reproduce a single sequential run exactly. Every worker runs the full
frozen 9-config set (overriding the sweep's built-in default configs), the full
instance list in raw manifest order, and all budgets, so instance_index and
budget_index are preserved.

  validate: run a few runs on the 27 validation instances and compare seed +
            best_cost against the frozen closeout CSV (reversible; never touches
            the holdout).
  holdout : run all 30 runs on the 20 locked holdout instances (guarded by a
            valid authorization artifact and --confirm-holdout).
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "experiments/configs/phase8_instance_split_manifest_v1.json"
FROZEN_VALIDATION = ROOT / "experiments/runs/phase9_selection_closeout_validation_runs.csv"

CONFIG_ARGS = [
    "--grasp-config", "phase8_grasp_vnd_control:30:2:1",
    "--memetic-config", "phase8_memetic_corrected_profile_default:150:100:2",
    "--ils-config", "phase9_ils_regret_i60_nonworsening:60:2:1:greedy:2:default:non_worsening:alns_route_block_regret",
    "--ils-config", "phase8_alns_lns_segment_dp:30:2:1:greedy:2:route_dp:threshold:1.5:alns_segment_rebuild_dp",
    "--ils-config", "phase8_gvns_rvnd_hybrid_control:30:2:1:greedy:2:phase6_route_segment_dp:improvement:block_reinsert",
    "--ils-config", "phase8_ils_block_control:30:2:1:greedy:2:default:improvement:block_reinsert",
    "--ils-config", "phase8_ils_regret_control:30:2:1:greedy:2:default:improvement:alns_route_block_regret",
    "--ils-config", "phase8_rvnd_vns_ils_2018:30:2:1:greedy:2:phase7_rvnd_vns_ils_2018:improvement:block_reinsert",
    "--ils-config", "phase8_rvnd_vns_ils_2018_source_mapped:30:2:1:random:2:phase7_rvnd_vns_ils_2018_source_mapped:non_worsening:cars2018_vns",
]


def instances_for(split: str) -> list[str]:
    manifest = json.loads(MANIFEST.read_text())
    if split == "validation":
        rows = [r for r in manifest["instances"] if r.get("split") == "validation"]
    else:
        rows = [r for r in manifest["instances"] if r.get("holdout_locked") is True]
    return [r["path"] for r in rows]  # raw manifest order


def windows(total: int, jobs: int) -> list[tuple[int, int]]:
    base, extra = divmod(total, jobs)
    out, start = [], 0
    for i in range(jobs):
        size = base + (1 if i < extra else 0)
        if size:
            out.append((start, size))
            start += size
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["validate", "holdout"], required=True)
    ap.add_argument("--runs", type=int, required=True)
    ap.add_argument("--jobs", type=int, default=15)
    ap.add_argument("--budget", action="append", type=int, default=[])
    ap.add_argument("--out-prefix", required=True)
    ap.add_argument("--confirm-holdout", action="store_true")
    args = ap.parse_args()

    if args.mode == "holdout":
        if not args.confirm_holdout:
            print("REFUSING: holdout mode requires --confirm-holdout (spends the one-time holdout).")
            return 2
        rc = subprocess.run(
            [sys.executable, "scripts/validate_phase11_holdout_authorization_artifact.py"],
            cwd=ROOT,
        ).returncode
        if rc != 0:
            print("REFUSING: authorization artifact missing or invalid.")
            return 1

    split = "validation" if args.mode == "validate" else "holdout"
    instances = instances_for(split)
    budgets = args.budget or [600, 1200, 2400]
    plan = windows(args.runs, args.jobs)
    print(f"mode={args.mode} instances={len(instances)} budgets={budgets} runs={args.runs} "
          f"jobs={len(plan)} windows={plan}")

    procs, parts = [], []
    for off, size in plan:
        part = f"{args.out_prefix}_off{off}_runs.csv"
        parts.append(ROOT / part)
        cmd = [
            sys.executable, "scripts/run_hard_budget_sweep.py",
            "--protocol-label", f"phase11_{args.mode}_parallel",
            "--seed-base", "20260627",
            "--run-offset", str(off), "--runs", str(size),
            "--semantic-profile", "intended_corrected", "--returnable-rule", "all",
            *CONFIG_ARGS,
            "--instances", *instances,
            "--output", part,
            "--instance-output", f"{args.out_prefix}_off{off}_bi.csv",
            "--summary-output", f"{args.out_prefix}_off{off}_sum.csv",
        ]
        for b in budgets:
            cmd += ["--budget", str(b)]
        procs.append(subprocess.Popen(cmd, cwd=ROOT))
    codes = [p.wait() for p in procs]
    if any(codes):
        print("WORKER FAILURE, return codes:", codes)
        return 3

    header, rows = None, []
    for part in parts:
        with part.open() as f:
            reader = csv.reader(f)
            h = next(reader)
            header = header or h
            rows.extend(list(reader))
    merged = ROOT / f"{args.out_prefix}_runs.csv"
    with merged.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"merged {len(rows)} rows -> {merged.relative_to(ROOT)}")

    if args.mode == "validate":
        return _compare_to_frozen(merged, budgets, args.runs)
    print("HOLDOUT COMPLETE. Raw:", merged.relative_to(ROOT))
    return 0


def _compare_to_frozen(merged: Path, budgets: list[int], runs: int) -> int:
    def load(p):
        with open(p) as f:
            return list(csv.DictReader(f))
    frozen = {
        (r["config_label"], r["name"], r["max_evaluations"], r["run"]): (r["seed"], r["best_cost"])
        for r in load(FROZEN_VALIDATION)
    }
    ver = load(merged)
    ok = miss = bad = 0
    examples = []
    for r in ver:
        key = (r["config_label"], r["name"], r["max_evaluations"], r["run"])
        if key not in frozen:
            miss += 1
            continue
        if (r["seed"], r["best_cost"]) == frozen[key]:
            ok += 1
        else:
            bad += 1
            if len(examples) < 6:
                examples.append((key, (r["seed"], r["best_cost"]), frozen[key]))
    print(f"compare: rows={len(ver)} match={ok} mismatch={bad} not_in_frozen={miss}")
    for e in examples:
        print("  MISMATCH", e)
    faithful = bad == 0 and miss == 0 and ok == len(ver)
    print("VERDICT:", "FAITHFUL - parallel path reproduces frozen validation"
          if faithful else "DIVERGES - do NOT fire the holdout")
    return 0 if faithful else 4


if __name__ == "__main__":
    raise SystemExit(main())
