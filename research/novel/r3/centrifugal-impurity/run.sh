#!/bin/sh
# Round 3, centrifugal mirror on impurities: rerun every number in results/ with one command.
#   sh run.sh            -> checks, benchmarks, profiles, critical concentrations, sources, realistic mixes, report (~30-60 min on a shared box)
#   RUN_SCANS=1 sh run.sh -> also regenerate results/scan_*.csv.gz and results/optimum.json (several hours)
# Needs the MCTrans++ r3 binary at .envs/mctrans/MCTrans-r3/MCTrans++ (built by code/build_r3.sh from the round-2 build).
# CPU-heavy steps go through `heavy` when it exists (shared-machine wrapper); at most 4 processes per step.
set -eu
cd "$(dirname "$0")/code"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 SCAN_PROCS=4
H=""; command -v heavy >/dev/null 2>&1 && H="heavy timeout 3600"
[ -x ../../../../../.envs/mctrans/MCTrans-r3/MCTrans++ ] || sh build_r3.sh
mkdir -p ../results
python3 benchmark.py                     # r3 binary identical to r2/pristine with the new switches off -> benchmark_patch_identity.json
$H python3 checks.py                     # Braginskii transport check, r2 point with r2 physics, each new term alone -> checks.json
python3 transport.py                     # multi-species classical coefficients (prints the Braginskii comparison)
python3 sputter.py                       # sputter yields vs Eckstein fits (prints the comparison)
python3 insulator.py                     # end-insulator leakage table (prints)
python3 civ.py                           # critical-ionisation-velocity estimate (prints)
$H python3 profiles.py                   # rotating-frame axial + radial impurity profiles, Kolmes benchmarks -> profiles.json
if [ "${RUN_SCANS:-0}" = 1 ]; then
  $H python3 scan.py floor floor_nopick floor_noash trace tmx tmx_nopick psp2 O3 Ar3 O3_r2phys Ar3_r2phys tmx_r2phys   # -> scan_*.csv.gz
  $H python3 optimise.py optimum         # multi-start Nelder-Mead best Q_p per light mix -> optimum.json
fi
# critical concentration per species (Q_p = 4), 4 jobs per call
: > ../results/critgrid.jsonl
set -- $(python3 critgrid.py list)
while [ $# -gt 0 ]; do
  B=""; for i in 1 2 3 4; do [ $# -gt 0 ] && { B="$B $1"; shift; }; done
  $H python3 critgrid.py run $B
done
python3 critgrid.py collect               # -> critical.json
$H python3 sources.py                     # impurity sources x transport -> sources.json
: > ../results/realmix.jsonl
set -- $(python3 realmix.py list)
while [ $# -gt 0 ]; do
  B=""; for i in 1 2 3 4; do [ $# -gt 0 ] && { B="$B $1"; shift; }; done
  $H python3 realmix.py run $B
done
python3 realmix.py collect                # -> realmix.json (MCTrans++ Q_p for each realistic impurity mix)
python3 report.py | grep -v "^heavy:" > ../results/report_digest.txt   # -> report.json (verdict numbers: plant ledger, pumping, argon, neutrals)
