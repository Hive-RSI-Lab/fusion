#!/usr/bin/env bash
# Build Athena++ (open source, BSD-3) with the PJMIF problem generator.
# Exact steps (also in README):
#   git clone https://github.com/PrincetonUniversity/athena .envs/athena
#   git -C .envs/athena checkout 5756e631ad52016aa6b8a27995c7cd955963a145
#   copy src/pjmif_liner.cpp to .envs/athena/src/pgen/
#   python3 configure.py --prob pjmif_liner --coord spherical_polar --eos adiabatic --flux hllc --nscalars 2 -omp
#   make -j4
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../../../.." && pwd)"
ATH="$REPO/.envs/athena"
REV=5756e631ad52016aa6b8a27995c7cd955963a145
if [ ! -d "$ATH/.git" ]; then
  git clone -q https://github.com/PrincetonUniversity/athena "$ATH"
fi
git -C "$ATH" checkout -q "$REV"
BIN="$ATH/bin/athena_pjmif"
if [ -x "$BIN" ] && cmp -s "$HERE/pjmif_liner.cpp" "$ATH/src/pgen/pjmif_liner.cpp"; then
  echo "athena_pjmif up to date"; exit 0
fi
cp "$HERE/pjmif_liner.cpp" "$ATH/src/pgen/pjmif_liner.cpp"
cd "$ATH"
python3 configure.py --prob pjmif_liner --coord spherical_polar --eos adiabatic --flux hllc \
  --nscalars 2 -omp > /dev/null
make clean > /dev/null
make -j4 > build.log 2>&1 || { tail -40 build.log; exit 1; }
cp bin/athena "$BIN.new" && mv -f "$BIN.new" "$BIN"   # atomic: running jobs keep the old inode
echo "built $BIN"
