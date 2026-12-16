#!/bin/bash
# PJMIF round-3 track: rebuild, rerun and re-score everything that feeds the verdict.
#   ./run.sh          all stages (the jet3d stage is long: hours on 4 cores; cached cases are skipped)
#   ./run.sh quick    rebuild + 1-D model + ledger from the cached jet3d results in results/*.json
# Needs: g++ with OpenMP, python3 with numpy. Heavy stages run under `heavy` when it exists.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
export PJMIF_SCRATCH="${PJMIF_SCRATCH:-${TMPDIR:-/var/tmp}/a8917-r3-pjmif}"
export LH17_BIN="$PJMIF_SCRATCH/lh17"
PY="${PY:-$HERE/../../../../.envs/sys/bin/python}"; [ -x "$PY" ] || PY=python3
# run "$@" under the shared-machine scheduler when it exists, with a time cap of $1 seconds
hv(){ local t=$1; shift; if command -v heavy >/dev/null; then heavy timeout "$t" "$@"; else timeout "$t" "$@"; fi; }
mkdir -p "$PJMIF_SCRATCH/j3" "$HERE/results"
g++ -O3 -march=native -fopenmp -o "$PJMIF_SCRATCH/jet3d" "$HERE/src/jet3d.cpp"
g++ -O3 -march=native -o "$PJMIF_SCRATCH/lh17" "$HERE/src/lh17.cpp"
cd "$HERE"
if [ "${1:-all}" != quick ]; then
  # jet3d: 1-D shells, resolution study, merging scans, target compression, benchmarks (cases cached per json)
  export NPAR=4 NTH=1
  JTIMEOUT=7200  hv 14400 "$PY" src/runs.py shell conv   # (group merge = same scan at nt10 nr160, optional)
  JTIMEOUT=3000  hv 7200  "$PY" src/runs.py mergeq mergeq2  # jet-count scan at nt6 nr80 (quadrant rms; see conv for its grid dependence)
  JTIMEOUT=9000  hv 14400 "$PY" src/runs.py target targetlo target1d
  JTIMEOUT=12000 hv 18000 "$PY" src/runs.py bench_sam bench_yates
fi
"$PY" src/lh17_runs.py          # 1-D target burn: benchmark, gain vs thickness, gain on delivered profiles
"$PY" src/bench_report.py       # jet3d benchmarks against Samulyak 2015 and Yates 2020
"$PY" src/athena_xcheck.py || true   # open-code cross-check: Athena++ cone runs from src/simA.py (skipped if absent)
"$PY" src/qeng.py               # plant ledger, cases, jitter, jet count, operations -> results/qeng.json
