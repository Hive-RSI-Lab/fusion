#!/bin/sh
# Reruns every number in results/. From anywhere: sh <track>/run.sh
# Points are fast (0.2-4 s each); the scan is ~440 points, the window search ~1300. scan.py caches every point in results/scan_cache.json
# and, given a time budget, exits 3 when the budget runs out, so it is rerun until it finishes (fits short `heavy --quick`
# slots on a shared machine). Delete results/scan_cache.json and results/window_cache.json to force a clean recompute.
set -e
TRACK="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$TRACK/../../../.." && pwd)"
PY="$REPO/.envs/sys/bin/python"            # python 3.12 + numpy + scipy
PYC="$REPO/.envs/costingfe/bin/python"     # costingfe venv (the r2 cost model), no scipy
HQ=""; H=""
if command -v heavy >/dev/null 2>&1; then HQ="heavy --quick timeout 295"; H="heavy timeout 7200"; fi
cd "$TRACK/src"
[ -f ../results/hot_K.json ] || $H "$PY" ktable.py     # hot-electron loss table (Monte Carlo), slow; kept if present
$HQ "$PY" bench.py                                         # MINIMARS reproduction + calibration, GAMMA-10, TMX-U -> results/bench.json
$HQ "$PY" anomaly.py                                       # experimental inputs -> results/anomaly.json
n=0
while :; do                                            # design scan -> results/scan.json, results/scan_points.csv
  rc=0; $HQ "$PY" scan.py 4 240 || rc=$?
  [ $rc -eq 3 ] || break
  n=$((n+1)); [ $n -lt 30 ] || { echo "scan did not finish in 30 chunks"; exit 1; }
done
[ $rc -eq 0 ] || exit $rc
n=0
while :; do                                            # full < 100 m window search (attempt 6) -> results/window.json, window_points.csv
  rc=0; $HQ "$PY" window.py 4 240 || rc=$?
  [ $rc -eq 3 ] || break
  n=$((n+1)); [ $n -lt 30 ] || { echo "window did not finish in 30 chunks"; exit 1; }
done
[ $rc -eq 0 ] || exit $rc
$HQ "$PY" calsens.py 4                                 # calibration-factor sensitivity (attempt 6) -> results/calsens.json
cd "$TRACK"
"$PYC" src/costs.py                                    # r2 cost model on the decisive points -> results/costs.json
cd "$TRACK/src"
"$PY" summary.py                                       # decisive numbers and the rule checks -> results/verdict.json
