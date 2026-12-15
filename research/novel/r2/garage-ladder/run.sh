#!/usr/bin/env bash
# Rerun the whole garage-ladder track: OpenMC shielding (heavy, 4 threads), then the numpy models.
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$(git rev-parse --show-toplevel)
OMC_PY="$ROOT/.envs/openmc/bin/python"
export PATH="$ROOT/.envs/openmc/bin:$PATH"
export OPENMC_CROSS_SECTIONS="${OPENMC_CROSS_SECTIONS:-$ROOT/.envs/nucdata/endfb-viii.0-hdf5/cross_sections.xml}"
SCR="${TMPDIR:-$PWD/.scratch}/a8917-r2-garage-ladder/omc"
mkdir -p "$SCR" results
H() { local t=$1; shift; if command -v heavy >/dev/null; then heavy timeout "$t" "$@"; else "$@"; fi; }

if [ -x "$OMC_PY" ] && [ -f "$OPENMC_CROSS_SECTIONS" ]; then
  H 900 "$OMC_PY" src/shield_openmc.py "$SCR" results/shield_openmc.json 50000 4
elif [ -f results/shield_openmc.json ]; then
  echo "[run.sh] OpenMC env missing; reusing results/shield_openmc.json" >&2
else
  echo "[run.sh] OpenMC env missing and no results/shield_openmc.json; see README 'Install'" >&2; exit 1
fi

python3 src/main.py
echo "[run.sh] done; results in results/"
