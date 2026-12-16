#!/usr/bin/env bash
# Rerun every number in this track: bash run.sh   (from this folder or anywhere)
# Heavy steps go through the shared `heavy` scheduler, one step per call, at most 4 cores.
# Outputs land in results/. Set FORCE=1 to redo the WarpX runs that already have results.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"
PY="$HERE/../../../../.envs/sys/bin/python"      # numpy/scipy/pandas env (see README)
SCR="${TMPDIR:?set TMPDIR}/a8917-r2-sfs-pinch"
mkdir -p "$SCR" results

echo "[1/7] Stage B: Boris alpha tracer, f_dep(L)"
OMP_NUM_THREADS=1 heavy timeout 1500 "$PY" src/stage_b_alpha.py
echo "[2/7] Stage A: 0-D circuit + Bennett + power balance scan (246,400 runs in 8 interleaved parts)"
NP=8
for k in $(seq 0 $((NP - 1))); do
  OMP_NUM_THREADS=4 SFS_PARTS="$SCR/parts" heavy --quick timeout 290 "$PY" src/stage_a_qmap.py --part "$k/$NP"
done
SFS_PARTS="$SCR/parts" "$PY" src/stage_a_qmap.py --merge "$NP"
echo "[3/7] Stage A benchmark vs FuZE / FuZE-Q / Shumlak anchor"
"$PY" src/stage_a_bench.py
echo "[4/7] Stage A analysis: cases, Q_eng map, sensitivity"
OMP_NUM_THREADS=4 heavy --quick timeout 290 "$PY" src/stage_a_analysis.py
for k in 0 1 2 3; do   # yfac scan, 73,920 runs in 4 interleaved parts
  OMP_NUM_THREADS=4 SFS_PARTS="$SCR/parts" heavy --quick timeout 290 "$PY" src/stage_a_yfac.py --part "$k/4"
done
SFS_PARTS="$SCR/parts" "$PY" src/stage_a_yfac.py --merge 4
(cd src && "$PY" stage_a_pressure.py)
OMP_NUM_THREADS=4 heavy timeout 900 "$PY" src/stage_a_edge.py   # edge check: tau to 20 us, ell to 10 m
echo "[5/7] Stage C: WarpX hybrid-PIC RZ m=0 runs (6 + 2 cases, ~10 min each)"
bash src/run_stage_c.sh
bash src/run_stage_c_hi.sh
echo "[6/7] Stage C: growth-rate fits + linear shear model at reactor points"
"$PY" src/stage_c_linear.py
echo "[7/7] Engineering: erosion, end-electrode load, first wall, switches"
"$PY" src/engineering.py
echo "done; see results/"
