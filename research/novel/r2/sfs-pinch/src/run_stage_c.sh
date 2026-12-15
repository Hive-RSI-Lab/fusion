#!/usr/bin/env bash
# Stage C: six WarpX hybrid-PIC RZ (m=0) runs, each through `heavy` (4 OpenMP threads).
set -u
HERE="$(cd "$(dirname "$0")/.." && pwd)"
PY="$HERE/../../../../.envs/warpx/bin/python"
SCR="${TMPDIR:-$HOME/.cache}/a8917-r2-sfs-pinch/c"
mkdir -p "$SCR" "$HERE/results"
for fB in 1.0 0.7; do
  for Vs in 0.0 0.2 0.4; do
    out="$HERE/results/stageC_fB${fB}_Vs${Vs}.json"
    [ -s "$out" ] && [ "${FORCE:-0}" != 1 ] && { echo "have $out"; continue; }
    ( cd "$SCR" && OMP_NUM_THREADS=4 heavy timeout 1800 "$PY" "$HERE/src/stage_c_warpx.py" \
        --fB "$fB" --Vs "$Vs" --tA 15 --ppc 64 --out "$out" > "$SCR/run_fB${fB}_Vs${Vs}.log" 2>&1 )
    tail -1 "$SCR/run_fB${fB}_Vs${Vs}.log"
  done
done
