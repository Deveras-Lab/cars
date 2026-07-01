#!/usr/bin/env python3
"""Read-only analysis of the Phase 11 final-holdout results.

Reads experiments/runs/phase11_final_holdout_runs.csv and reports, per budget:
the candidate vs the 8 frozen controls by mean run cost and exact-match runs,
plus candidate-vs-control paired deltas (W/L/T, mean delta, two-sided sign test).

This script only READS results. It does not tune, re-run, or modify anything.
Exact references come from the frozen split manifest (only 3 holdout instances
have exact anchors), so exact-match counts are over that small subset.
"""
from __future__ import annotations

import argparse
import csv
import json
from math import comb
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "experiments/runs/phase11_final_holdout_runs.csv"
MANIFEST = ROOT / "experiments/configs/phase8_instance_split_manifest_v1.json"

CANDIDATE = "phase9_ils_regret_i60_nonworsening"
CONTROLS = [
    "phase8_ils_regret_control",
    "phase8_alns_lns_segment_dp",
    "phase8_grasp_vnd_control",
    "phase8_ils_block_control",
    "phase8_gvns_rvnd_hybrid_control",
    "phase8_rvnd_vns_ils_2018",
    "phase8_memetic_corrected_profile_default",
    "phase8_rvnd_vns_ils_2018_source_mapped",
]


def two_sided_sign_test_p(a: int, b: int) -> float:
    n = a + b
    if n == 0:
        return 1.0
    k = min(a, b)
    return min(1.0, 2.0 * sum(comb(n, i) for i in range(k + 1)) / (2 ** n))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=str(RUNS))
    args = ap.parse_args()
    rows = list(csv.DictReader(open(args.runs)))
    ok = [r for r in rows if r.get("status", "ok") == "ok"]

    manifest = json.loads(MANIFEST.read_text())
    exact = {
        r["instance"]: float(r["exact_reference_cost"])
        for r in manifest["instances"]
        if r.get("holdout_locked") is True and r.get("exact_reference_cost") is not None
    }

    instances = sorted({r["name"] for r in ok})
    configs = sorted({r["config_label"] for r in ok})
    budgets = sorted({int(r["max_evaluations"]) for r in ok})
    print(f"# Phase 11 Final Holdout - Read-Only Analysis\n")
    print(f"- rows: {len(rows)} (ok: {len(ok)})  expected 16200")
    print(f"- instances: {len(instances)}  configs: {len(configs)}  budgets: {budgets}")
    print(f"- exact anchors on holdout: {sorted(exact)}\n")

    # cost[(budget, config, instance)] = list of run costs
    cost: dict[tuple[int, str, str], list[float]] = {}
    for r in ok:
        cost.setdefault((int(r["max_evaluations"]), r["config_label"], r["name"]), []).append(float(r["best_cost"]))

    for b in budgets:
        print(f"## Budget {b}\n")
        # mean run cost + exact matches per config
        table = []
        for cfg in [CANDIDATE] + CONTROLS:
            per_run = [c for inst in instances for c in cost.get((b, cfg, inst), [])]
            if not per_run:
                continue
            matches = 0
            for inst, ref in exact.items():
                for c in cost.get((b, cfg, inst), []):
                    if c == ref:
                        matches += 1
            table.append((cfg, mean(per_run), matches, len(per_run)))
        table.sort(key=lambda x: x[1])
        print("| rank | config | mean run cost | exact-match runs | runs |")
        print("|---:|---|---:|---:|---:|")
        for i, (cfg, mc, m, n) in enumerate(table, 1):
            tag = " **(candidate)**" if cfg == CANDIDATE else ""
            print(f"| {i} | {cfg}{tag} | {mc:.3f} | {m} | {n} |")
        print()

        # candidate vs each control paired over instances (mean cost per instance)
        print("Candidate vs control (paired over instances; negative delta = candidate cheaper):\n")
        print("| control | W/L/T | mean delta | sign-test p |")
        print("|---|---:|---:|---:|")
        for ctrl in CONTROLS:
            deltas = []
            for inst in instances:
                cc = cost.get((b, CANDIDATE, inst))
                kk = cost.get((b, ctrl, inst))
                if cc and kk:
                    deltas.append(mean(cc) - mean(kk))
            if not deltas:
                continue
            w = sum(1 for d in deltas if d < 0)
            l = sum(1 for d in deltas if d > 0)
            t = sum(1 for d in deltas if d == 0)
            p = two_sided_sign_test_p(w, l)
            print(f"| {ctrl} | {w}/{l}/{t} | {mean(deltas):.3f} | {p:.4g} |")
        print()

    print("## Notes\n")
    print("- Read-only: no tuning or re-running was performed after inspection.")
    print("- Exact-match counts cover only the 3 holdout instances with exact anchors.")
    print("- The candidate is not expected to be a uniform stochastic dominator; "
          "watch exact-match and paired W/L/T vs ALNS and GRASP at high budgets.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
