#!/bin/sh
# Reviewer reruns (from review/). Writes review/results/. Each python step takes under 5 minutes, so it goes
# through `heavy --quick` when heavy exists.
#   power_balance.py: steady-state energy balance of src/transport.py as is and with the exchange fix
#   fix_rerun.py:     recalibrate on W7-X and rerun the decisive reactor cases, FIX=0 (control, must reproduce the
#                     track) and FIX=1 (exchange made energy-conserving)
#   bench_fixed.py:   the track's NTSS solver benchmark with the fix
#   size_fixed.py:    the full peaked-density size scan (80 rows) with the fix, 4 chunks then merge
#   quick_probe.py:   W7-X gas calibration plus one size row, both ways (fast cross-check)
#   recompute.py:     independent Bosch-Hale / ISS04 recomputation of f_ren, beta, P_fus from the track's profiles
set -e
cd "$(dirname "$0")"
PY=${PY:-../../../../../.envs/sys/bin/python}
mkdir -p results/parts
Q() { if command -v heavy >/dev/null 2>&1; then heavy --quick timeout 295 "$@"; else "$@"; fi; }
"$PY" power_balance.py results/power_balance.json
Q env OMP_NUM_THREADS=1 FIX=0 "$PY" fix_rerun.py results/fix_rerun_control.json 4
Q env OMP_NUM_THREADS=1 FIX=1 "$PY" fix_rerun.py results/fix_rerun.json 4
Q env OMP_NUM_THREADS=4 FIX=1 "$PY" bench_fixed.py results/bench_ntss_solver_fixed.json
Q env OMP_NUM_THREADS=1 FIX=0 "$PY" quick_probe.py results/quick_fix0.json
Q env OMP_NUM_THREADS=1 FIX=1 "$PY" quick_probe.py results/quick_fix1.json
for c in 0 1 2 3; do Q env OMP_NUM_THREADS=1 FIX=1 "$PY" size_fixed.py $c 4; done
FIX=1 "$PY" size_fixed.py merge > results/size_scan_fix1.txt
"$PY" recompute.py results/recompute.json
