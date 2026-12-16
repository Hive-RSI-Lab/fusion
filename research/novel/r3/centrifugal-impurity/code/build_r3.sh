#!/bin/sh
# Copy the round-2 checkout (already built; see r2/centrifugal-mirror/code/build_mctrans.sh) and add the r3 switches.
set -eu
cd "$(dirname "$0")/../../../../.."
SRC=.envs/mctrans/MCTrans-r2; DST=.envs/mctrans/MCTrans-r3
[ -x "$SRC/MCTrans++" ] || sh research/novel/r2/centrifugal-mirror/code/build_mctrans.sh
[ -d "$DST" ] || cp -a "$SRC" "$DST"
python3 research/novel/r3/centrifugal-impurity/code/patch_r3.py "$DST"
make -C "$DST" -j4 MCTrans++
