#!/bin/sh
# Run the reactor scan and size scan in chunks, one heavy --quick step per chunk (each under 5 min), then merge.
# Usage: sh src/run_chunks.sh RESULTS_DIR [NSCAN NSIZE]
set -e
cd "$(dirname "$0")"
OUT=${1:-../results}; NS=${2:-6}; NZ=${3:-10}
PY=${PY:-../../../../../.envs/sys/bin/python}
run() { if command -v heavy >/dev/null 2>&1; then heavy --quick "$@"; else "$@"; fi; }
i=0; while [ $i -lt "$NS" ]; do
  [ -e "$OUT/parts/scan_$(printf %03d $i).json" ] || run env OMP_NUM_THREADS=1 NPROC=4 "$PY" reactor.py "$OUT" full scan $i "$NS"
  i=$((i+1)); done
i=0; while [ $i -lt "$NZ" ]; do
  [ -e "$OUT/parts/size_$(printf %03d $i).json" ] || run env OMP_NUM_THREADS=1 NPROC=4 "$PY" reactor.py "$OUT" full size $i "$NZ"
  i=$((i+1)); done
"$PY" reactor.py "$OUT" full merge
