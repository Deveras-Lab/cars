#!/usr/bin/env bash
# Phase 11 FINAL HOLDOUT execution -- ONE-TIME, IRREVERSIBLE.
#
# This is the Step A-verified command (which reproduced the frozen validation
# numbers seed-for-seed and cost-for-cost) with the 27 validation instances
# replaced by the 20 locked holdout instances, in RAW MANIFEST ORDER.
#
# Guards before it runs:
#   1. The live authorization artifact must validate (status ok).
#   2. You must confirm explicitly: pass --confirm OR set CONFIRM_ONE_TIME_HOLDOUT=yes
#      This spends the one-time holdout. There is no re-do after tuning.
set -euo pipefail
cd "$(dirname "$0")/.."

# --- Guard 1: authorization must be valid -----------------------------------
if ! python3 scripts/validate_phase11_holdout_authorization_artifact.py >/dev/null 2>&1; then
  echo "REFUSING: authorization artifact is missing or invalid."
  echo "Run: python3 scripts/validate_phase11_holdout_authorization_artifact.py"
  exit 1
fi

# --- Guard 2: explicit human confirmation -----------------------------------
if [[ "${1:-}" != "--confirm" && "${CONFIRM_ONE_TIME_HOLDOUT:-}" != "yes" ]]; then
  echo "This runs the ONE-TIME, IRREVERSIBLE final holdout (20 instances x 9 configs"
  echo "x 3 budgets x 30 runs = 16,200 runs). It cannot be re-done after tuning."
  echo
  echo "Authorization is valid. To proceed, re-run with:"
  echo "    bash scripts/run_phase11_final_holdout.sh --confirm"
  echo "Consider running under nohup/background; it can take a long time."
  exit 2
fi

echo "Authorization valid and confirmation given. Executing final holdout..."

python3 scripts/run_hard_budget_sweep.py \
  --protocol-label phase11_final_holdout_v1 \
  --seed-base 20260627 --runs 30 \
  --budget 600 --budget 1200 --budget 2400 \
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
    data/instances/noneuclidean/Bolivia10n.car \
    data/instances/noneuclidean/Etiopia10n.car \
    data/instances/noneuclidean/Mali11n.car \
    data/instances/noneuclidean/Mexico14n.car \
    data/instances/noneuclidean/Congo15n.car \
    data/instances/noneuclidean/Argentina16n.car \
    data/instances/noneuclidean/Canada17n.car \
    data/instances/noneuclidean/BrasilRN16n.car \
    data/synthetic/euclidean/Egito9e_synth.car \
    data/synthetic/euclidean/Ira13e_synth.car \
    data/synthetic/euclidean/Mongolia13e_synth.car \
    data/synthetic/euclidean/India16e_synth.car \
    data/synthetic/euclidean/Russia17e_synth.car \
    data/synthetic/euclidean/BrasilAM26e_synth.car \
    data/synthetic/euclidean/BrasilRS32e_synth.car \
    data/synthetic/euclidean/rat99eB_synth.car \
    data/synthetic/euclidean/Betim100e_synth.car \
    data/synthetic/euclidean/rd100eB_synth.car \
    data/synthetic/euclidean/Cuiaba200e_synth.car \
    data/synthetic/euclidean/PortoVelho200e_synth.car \
  --output          experiments/runs/phase11_final_holdout_runs.csv \
  --instance-output experiments/runs/phase11_final_holdout_by_instance.csv \
  --summary-output  experiments/runs/phase11_final_holdout_summary.csv

echo "Final holdout execution complete. Raw: experiments/runs/phase11_final_holdout_runs.csv"
