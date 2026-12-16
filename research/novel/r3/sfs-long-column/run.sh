#!/bin/bash
# Reruns everything for round-3 sfs-long-column: benchmarks, the 144,200-run scan (8 parts), the summary, the
# grid-edge probe, the adiabat / pulse-length / current-on-time sweeps, the plant layer, the measured-state
# checks and the cross-check with the round-2 revision. Writes results/*.json, results/*.csv. The merged per-run table (~20 MB) goes to scratch, not the repo.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
PY="${PY:-$REPO/.envs/sys/bin/python}"            # numpy + scipy; any python3 with both works
[ -x "$PY" ] || PY=python3
if [ -n "${TMPDIR:-}" ]; then DEF_SCR="$TMPDIR/a8917-r3-sfs-long-column/scan"; else DEF_SCR="$HERE/scratch"; fi
export SFS_SCRATCH="${SFS_SCRATCH:-$DEF_SCR}" OMP_NUM_THREADS=1
mkdir -p "$SFS_SCRATCH"
# use the shared-machine job wrapper when present (each step is < 5 min)
if command -v heavy >/dev/null 2>&1; then H="heavy --quick"; else H=""; fi
cd "$HERE/src"
$H "$PY" bench.py                                  # benchmarks -> results/bench.json, traj_fuze_like.csv
N=8
rm -f "$SFS_SCRATCH"/scan_part*of$N.csv            # so a failed part cannot be merged from an old run
for k in 0 2 4 6; do                               # 4 lanes x 1 core
  ( $H "$PY" scan.py --part $k/$N && $H "$PY" scan.py --part $((k+1))/$N ) > "$SFS_SCRATCH/log$k.txt" 2>&1 &
done
wait
"$PY" scan.py --merge $N                           # -> $SFS_SCRATCH/scan_all.csv.gz
$H "$PY" analyze.py                                # -> results/scan_summary.json, best_by_ell.csv
$H "$PY" layers.py                                 # -> results/layers.json, plant.csv
$H "$PY" edge.py                                   # -> results/edge_probe.json
T="heavy timeout 3600"; command -v heavy >/dev/null 2>&1 || T=""
$T "$PY" kscan.py                                  # adiabat sweep -> kscan.*
$T "$PY" taus.py                                   # flat-top sweep -> taus.*
$T "$PY" durations.py                              # current-on-time caps -> durations.*
$T "$PY" states.py                                 # K of measured states, flow, blanket, garage shot -> states.*
$T "$PY" advbest.py                                # adverse-best and gate count over all designs -> advbest.*
$H "$PY" crosscheck.py                             # r2 second-revision points (1.215, 1.83) -> crosscheck.json
echo "done; results in $HERE/results"
