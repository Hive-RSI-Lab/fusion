#!/bin/sh
# Rerun every number of the qi-stellarator track. Writes results/.
# Usage: sh run.sh            (full; reactor scans run as chunked `heavy --quick` steps if heavy exists)
#        RESUME=1 sh run.sh   (keep finished scan chunks in results/parts)
#        EPS=1 sh run.sh      (also run the DESC effective-ripple check; needs the DESC env, see README)
set -e
cd "$(dirname "$0")"
ROOT=$(cd ../../../.. && pwd)
PY=${PY:-$ROOT/.envs/sys/bin/python}
DESC_PY=${DESC_PY:-$ROOT/.envs/desc/bin/python}
export PY
mkdir -p results
H() { if command -v heavy >/dev/null 2>&1; then heavy timeout 3600 "$@"; else "$@"; fi; }
Q() { if command -v heavy >/dev/null 2>&1; then heavy --quick "$@"; else "$@"; fi; }
(cd src && "$PY" checks.py ../results/checks.json)
(cd src && "$PY" bench_ntss.py ../results/bench_ntss.json)
(cd src && H env OMP_NUM_THREADS=4 "$PY" bench_ntss_solver.py ../results/bench_ntss_solver.json > ../results/log_bench_solver.txt)
(cd src && H env OMP_NUM_THREADS=4 "$PY" w7x.py ../results/w7x.json > ../results/log_w7x.txt)
if [ "${EPS:-0}" = 1 ]; then
  Q env OMP_NUM_THREADS=4 "$DESC_PY" src/eps_eff_desc.py results/eps_eff_w7x.json
fi
# W7-X recalibration with the DESC effective ripple (and 0.009, 0.018) in place of the assumed 0.009
if [ -e results/eps_eff_w7x.json ]; then
  (cd src && Q env OMP_NUM_THREADS=1 "$PY" eps_sens.py ../results/eps_eff_w7x.json ../results/eps_sens.json)
fi
[ "${RESUME:-0}" = 1 ] || rm -rf results/parts
mkdir -p results/parts
# prescribed post-pellet peaked density (3 chunks) and the beta-targeted peaked size scan (4 chunks)
for i in 0 1 2; do
  [ -e "results/parts/peak_00$i.json" ] || (cd src && Q env OMP_NUM_THREADS=1 NPROC=4 "$PY" reactor.py ../results full peak $i 3)
done
for i in 0 1 2 3; do
  [ -e "results/parts/szpk_00$i.json" ] || (cd src && Q env OMP_NUM_THREADS=1 NPROC=4 "$PY" reactor.py ../results full szpk $i 4)
done
# main scan (6 chunks) and Sudo-density size scan (10 chunks), then merge of every group
sh src/run_chunks.sh ../results 6 10
# check: chi_e/chi_i sensitivity with C_an refitted on W7-X for each value
(cd src && Q env OMP_NUM_THREADS=1 NPROC=4 "$PY" cei_recal.py ../results/cei_recal.json > /dev/null)
(cd src && "$PY" ledger.py)
(cd src && "$PY" verdict.py > /dev/null)
