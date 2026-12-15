#!/bin/sh
# Reviewer's independent recheck of max Q_p at <= 3 MV. Run from the repo root after the track's run.sh.
# Part A: recompute from the track's scan CSV. Part B: extended 3 MV grid. Part C: low density and variants.
set -e
D=research/novel/r2/centrifugal-mirror
if command -v heavy >/dev/null 2>&1; then H="heavy --quick timeout 290"; else H="timeout 290"; fi
S=$D/results/scan_bh_O.csv.gz
O=$D/review/results
rm -f $O/recheck_qp.json
REVIEW_PROCS=4 $H python3 $D/review/recheck_qp.py $S $O --no-runs
REVIEW_PROCS=4 $H python3 $D/review/recheck_qp.py $S $O --only-b
REVIEW_PROCS=4 $H python3 $D/review/recheck_qp.py $S $O --only-c
