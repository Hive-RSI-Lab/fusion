#!/bin/sh
# Track r3/hybrids: reruns every number in results/ with one command.   Usage: sh run.sh [--force]
# --force deletes per-case parts so every case is recomputed; without it, finished parts are reused.
# Each step goes through the shared-machine wrapper `heavy` when present (one core per step except A/B: 4 workers).
# Needs: .envs/sys (python 3.12 + numpy/scipy) and .envs/mctrans (MCTrans++ builds; see README "Install").
set -e
cd "$(dirname "$0")/src"
PY=../../../../../.envs/sys/bin/python
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
Q() { if command -v heavy >/dev/null 2>&1; then heavy --quick timeout 295 "$@"; else "$@"; fi; }
H2() { t=$1; shift; if command -v heavy >/dev/null 2>&1; then heavy timeout "$t" "$@"; else "$@"; fi; }
if [ "$1" = "--force" ]; then rm -f ../results/check_D_split_parts/*.json ../results/hyb_D_parts/*.json ../results/hyb_E_parts/*.json ../results/hyb_F_parts/*.json; fi
mkdir -p ../results

# 0. ledger copy reproduces reactor/plant.py (identity test)
$PY ledger.py
# 1. MCTrans++ benchmark (arXiv 2304.01496 Table 5) and alpha-channel patch check -> results/bench_mctrans.json
H2 3600 $PY cf/bench.py
# 2. A (alpha-channelled centrifugal mirror) and B (tandem with rotating plugs) -> results/hyb_A.json, hyb_B.json
H2 10800 $PY cf/run_ab.py
# 3. C (diamagnetic-bubble GDT with helical plugs) -> results/hyb_C.json
H2 3600 $PY hyb_c_gdt.py
# 4. D (QI stellarator with alpha channelling and ash pumping), one quick slot per case, then merge -> results/hyb_D.json
for k in D_robust D_nominal D_robust_ash_only D_robust_hotion_only D_robust_fren09 D_robust_adv_global_tau \
         D_robust_2000MW parent_QI parent_QI_nominal parent_QI_fren115 parent_QI_2000MW; do
  [ -f ../results/hyb_D_parts/$k.json ] || Q $PY hyb_d_qi.py $k
done
$PY hyb_d_qi.py merge
# 4b. cross-check: parent QI ledger at the fixed published Stellaris point vs round 2 -> results/check_D_stellaris.json
$PY check_d_stellaris.py
$PY check_d_sens.py
# 4c. mechanism check: let Ti/Te float in [0.5, 1.8] for parent and hybrid (does channelling save real ion heating?)
for k in parent_split_2000MW D_split_2000MW parent_split_5000MW; do
  [ -f ../results/check_D_split_parts/$k.json ] || Q $PY check_d_split.py $k
done
$PY check_d_split.py merge
# 5. E (long-column SFS with end-loss direct conversion), per case then merge -> results/hyb_E.json
for k in E_robust_anchor parent_robust_anchor E_nominal_anchor E_robust_anchor_no_wallcap parent_robust_anchor_no_wallcap \
         E_robust_fuze parent_robust_fuze E_robust_meas parent_robust_meas E_robust_meas_no_wallcap; do
  [ -f ../results/hyb_E_parts/$k.json ] || Q $PY hyb_e_sfs.py $k
done
$PY hyb_e_sfs.py merge
# 6. F (plasma-jet liner on a mirror-held magnetised target), per case then merge -> results/hyb_F.json
for k in F_robust F_nominal parent_noB_robust parent_noB_nominal F_closed_ends_nominal F_robust_no_wallcap; do
  [ -f ../results/hyb_F_parts/$k.json ] || Q $PY hyb_f_pjmif.py $k
done
$PY hyb_f_pjmif.py merge
# 7. G (tandem mirror with alpha-channelled plugs) -> results/hyb_G.json
H2 7200 $PY hyb_g_tandem.py
# 7b. G against its parent with a self-consistent confining potential phi_c (free, plug law, no dumped surplus;
#     response to review issues 1, 2 and 4), 107 cases (8 seeds of the base pair, 4 of r2eff) on 4 workers -> results/hyb_G_phic.json
if [ "$1" = "--force" ]; then rm -f ../results/hyb_G_phic_parts/*.json; fi
export NPROC=4
H2 9000 $PY hyb_g_phic.py all
# 8. ranking table -> results/ranking.json, results/ranking.csv
$PY rank.py
# 9. every case as markdown -> results/tables.md
$PY tables.py
