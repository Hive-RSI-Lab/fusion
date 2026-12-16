#!/bin/sh
# Fast-neutron coil runs (coil_fast.py): the benchmark, then each scan case
# named on the command line. Finished cases are skipped, so a run cut off by
# a time limit is resumed by giving the same command again. Each failure is
# printed as it happens and the cases still missing are listed at the end.
# usage: run_coil_fast.sh SCRATCHDIR case [case ...]
S=$1; shift
case "$S" in /*) ;; *) S="$(pwd)/$S" ;; esac   # scratch stays valid after the cd
cd "$(dirname "$0")" || exit 1
PY=../../.envs/openmc/bin/python
missing=""
one() {  # case.json scratch results_dir
  [ -s "$3/coil_fast.json" ] && return
  mkdir -p "$3"
  if $PY coil_fast.py "$1" "$2" --particles 20000 --batches 30 \
      --ww-particles 20000 --ww-batches 5 && cp "$2/coil_fast.json" "$3/"; then
    :
  else
    echo "FAILED: $1 (see $2)" >&2
    missing="$missing $1"
  fi
}
one cases/bae2022.json "$S/bae2022" runs/bae2022
for c in "$@"; do one "runs/scan/$c/case.json" "$S/$c" "runs/scan/$c"; done
if [ -n "$missing" ]; then
  echo "missing coil_fast.json for:$missing" >&2
  exit 1
fi
echo "all coil runs present"
