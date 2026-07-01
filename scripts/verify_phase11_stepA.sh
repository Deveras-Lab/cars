#!/usr/bin/env bash
# Phase 11 Step A: verify the reconstructed holdout command against the frozen
# Phase 9 validation numbers. Reversible: runs the sweep on the 27 VALIDATION
# instances at budget 600 / run 0 into temp CSVs and compares seed + best_cost
# against experiments/runs/phase9_selection_closeout_validation_runs.csv.
# It never touches the 20 locked holdout instances.
# Instance order is the RAW manifest order (recovered from the frozen seeds).
set -euo pipefail
cd "$(dirname "$0")/.."

python3 scripts/run_hard_budget_sweep.py \
  --protocol-label verifyA_validation_smoke \
  --seed-base 20260627 --runs 1 --budget 600 \
  --semantic-profile intended_corrected --returnable-rule all \
  --grasp-config   phase8_grasp_vnd_control:30:2:1 \
  --memetic-config phase8_memetic_corrected_profile_default:150:100:2 \
  --ils-config phase9_ils_regret_i60_nonworsening:60:2:1:greedy:2:default:non_worsening:alns_route_block_regret \
  --ils-config phase8_alns_lns_segment_dp:30:2:1:greedy:2:route_dp:threshold:1.5:alns_segment_rebuild_dp \
  --ils-config phase8_gvns_rvnd_hybrid_control:30:2:1:greedy:2:phase6_route_segment_dp:improvement:block_reinsert \
  --ils-config phase8_ils_block_control:30:2:1:greedy:2:default:improvement:block_reinsert \
  --ils-config phase8_ils_regret_control:30:2:1:greedy:2:default:improvement:alns_route_block_regret \
  --ils-config phase8_rvnd_vns_ils_2018:30:2:1:greedy:2:phase7_rvnd_vns_ils_2018:improvement:block_reinsert \
  --ils-config phase8_rvnd_vns_ils_2018_source_mapped:30:2:1:random:2:phase7_rvnd_vns_ils_2018_source_mapped:non_worsening:cars2018_vns \
  --instances \
    data/instances/noneuclidean/Colombia11n.car \
    data/instances/noneuclidean/Chade12n.car \
    data/instances/noneuclidean/Niger12n.car \
    data/instances/noneuclidean/Mongolia13n.car \
    data/instances/noneuclidean/Peru13n.car \
    data/instances/noneuclidean/Arabia14n.car \
    data/instances/noneuclidean/Indonesia14n.car \
    data/instances/noneuclidean/Libia14n.car \
    data/instances/noneuclidean/Argelia15n.car \
    data/instances/noneuclidean/Australia16n.car \
    data/instances/noneuclidean/India16n.car \
    data/synthetic/euclidean/Bolivia10e_synth.car \
    data/synthetic/euclidean/Etiopia10e_synth.car \
    data/synthetic/euclidean/Colombia11e_synth.car \
    data/synthetic/euclidean/Mali11e_synth.car \
    data/synthetic/euclidean/BrasilRJ14e_synth.car \
    data/synthetic/euclidean/Argelia15e_synth.car \
    data/synthetic/euclidean/Cazaquistao15e_synth.car \
    data/synthetic/euclidean/Congo15e_synth.car \
    data/synthetic/euclidean/Argentina16e_synth.car \
    data/synthetic/euclidean/Canada17e_synth.car \
    data/synthetic/euclidean/EUA17e_synth.car \
    data/synthetic/euclidean/BrasilPR25e_synth.car \
    data/synthetic/euclidean/BrasilMG30e_synth.car \
    data/synthetic/euclidean/BrasilNO45e_synth.car \
    data/synthetic/euclidean/att48eA_synth.car \
    data/synthetic/euclidean/berlin52eA_synth.car \
  --output          experiments/runs/_verifyA_runs.csv \
  --instance-output experiments/runs/_verifyA_by_instance.csv \
  --summary-output  experiments/runs/_verifyA_summary.csv

python3 - <<'PY'
import csv
def load(p):
    with open(p) as f: return list(csv.DictReader(f))
froz={ (r["config_label"], r["name"]): (r["seed"], r["best_cost"])
       for r in load("experiments/runs/phase9_selection_closeout_validation_runs.csv")
       if r.get("max_evaluations")=="600" and r.get("run")=="0" }
ver=load("experiments/runs/_verifyA_runs.csv")
ok=miss=seed_bad=cost_bad=0
mism=[]
for r in ver:
    k=(r["config_label"], r["name"])
    if k not in froz: miss+=1; continue
    s,c=froz[k]
    if r["seed"]!=s: seed_bad+=1; mism.append((k,"seed",r["seed"],s))
    elif r["best_cost"]!=c: cost_bad+=1; mism.append((k,"cost",r["best_cost"],c))
    else: ok+=1
print(f"verify rows={len(ver)}  match={ok}  seed_mismatch={seed_bad}  cost_mismatch={cost_bad}  not_in_frozen={miss}")
for m in mism[:8]: print("  MISMATCH", m)
faithful = ok==len(ver) and seed_bad==cost_bad==miss==0
print("VERDICT:", "FAITHFUL - holdout command is trustworthy" if faithful
      else "DIVERGES - do NOT fire the holdout; fix ordering/parsing/exact-source first")
PY
