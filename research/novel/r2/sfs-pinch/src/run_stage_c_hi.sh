#!/usr/bin/env bash
# Stage C extra pair: the same 3 mm D column at 10x density (n0 = 1e24 m^-3), so B is 3.2x higher
# and a/rho_i ~ 9 instead of ~3 (closer to the reactor points' 5-30). Purpose: an unsheared baseline
# with weaker FLR stabilisation, then the same column with Vs = 0.4 v_A shear.
set -u
HERE="$(cd "$(dirname "$0")/.." && pwd)"
PY="$HERE/../../../../.envs/warpx/bin/python"
SCR="${TMPDIR:-$HOME/.cache}/a8917-r2-sfs-pinch/c"
mkdir -p "$SCR" "$HERE/results"
for Vs in 0.0 0.4; do
  out="$HERE/results/stageC_fB1.0_Vs${Vs}_n1e24.json"
  [ -s "$out" ] && [ "${FORCE:-0}" != 1 ] && { echo "have $out"; continue; }
  ( cd "$SCR" && OMP_NUM_THREADS=4 heavy timeout 1800 "$PY" "$HERE/src/stage_c_warpx.py" \
      --fB 1.0 --Vs "$Vs" --n0 1e24 --tA 15 --ppc 64 --out "$out" > "$SCR/run_fB1.0_Vs${Vs}_n1e24.log" 2>&1 )
  tail -1 "$SCR/run_fB1.0_Vs${Vs}_n1e24.log"
done
