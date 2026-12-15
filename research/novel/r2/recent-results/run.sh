#!/usr/bin/env bash
# Rerun every number in this track: evidence table, ISS04 benchmark, Astra B and dipole recompute, family table.
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$(git rev-parse --show-toplevel 2>/dev/null || (cd ../../../.. && pwd))"
PY="${PY:-$ROOT/.envs/sys/bin/python}"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p results
for s in evidence.py iss04.py astra_b.py dipole.py families.py; do
  echo "== $s"
  "$PY" "$s"
done
echo "results written to $(pwd)/results"
