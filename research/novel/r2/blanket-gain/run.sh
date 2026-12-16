#!/usr/bin/env bash
# Reruns every number in this track and writes results/. One command:
#   bash research/novel/r2/blanket-gain/run.sh            (full statistics, ~2-3 h of 4-thread runs)
#   QUICK=1 bash research/novel/r2/blanket-gain/run.sh    (smoke run, ~10 min)
# Each heavy step is wrapped in the shared-machine `heavy` scheduler when it
# exists (4 OpenMC threads per run); otherwise it runs directly.
set -euo pipefail
cd "$(dirname "$0")"
source src/env.sh
mkdir -p results "$BG_SCRATCH"
H() { local t=$1; shift; if command -v heavy >/dev/null; then heavy timeout "$t" "$@"; else "$@"; fi; }
if [[ "${QUICK:-0}" == 1 ]]; then
  BP="5000 4"; SP="4000 3"; GP="4000 3"; HP="3000 20 4000 3"; RB="20000 3"
else
  BP="30000 8"; SP="20000 5"; GP="20000 5"; HP="10000 40 20000 5"; RB="100000 10"
fi
H 1800 $PY src/bench.py $BP          # B1 Bae 2022 ARC, B2 Pereslavtsev 2016 HCPB
H 9000 $PY src/scan_sphere.py $SP    # 1-D breeder/multiplier scan
$PY src/pareto.py                    # best M per family under a TBR floor
H 10800 $PY src/scan_geom.py $GP      # sphere / pinch / mirror / torus (10 stacks)
H 3600 $PY src/hybrid.py $HP         # SIDE STUDY: subcritical Th / DU hybrid
$PY src/hybrid_post.py                # SIDE STUDY: inventory, breed time, Q_eng meaning
$PY src/plant.py                     # Q_eng(M) ledgers of the round-1 survivors
$PY src/dd_xs.py                     # garage note: (n,2n) at 2.45 vs 14.06 MeV
# response to REVIEW.md (see README "Response to review")
H 1800 $PY src/review_runs.py be_bench $RB      # C1: Kurchatov Be spheres, VIII.0 vs VII.1 Be-9
H 1800 $PY src/review_runs.py be_lib $GP        # C1: FLiBe+Be spheres with Be-9 from VII.1
H 3600 $PY src/review_runs.py ports $GP         # C4: void-port spheres, 3-D factor per stack
H 7200 $PY src/review_runs.py torus_fit $GP     # C3: torus inboard fitted to ARC's radial space
H 3600 $PY src/review_runs.py seeds $GP $BP     # C6: seed-to-seed scatter (B1, sphere, pinch)
$PY src/review_post.py                          # C2-C8 post-processing -> results/review_*.csv
$PY src/tables.py -q                 # markdown tables of the CSVs (formatting only)
echo "done: results/ written"
