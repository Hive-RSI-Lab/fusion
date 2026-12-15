#!/usr/bin/env bash
# Reruns every number in this track. Usage (from the repo root): bash research/novel/r2/focus-jets-ct/run.sh
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
PY="${PY:-$REPO/.envs/sys/bin/python}"
[ -x "$PY" ] || PY=python3
mkdir -p "$HERE/results"
cd "$HERE/src"
for s in dpf_fit lee_model pjmif ct_compress ct_review new_concept garage; do
  echo "=== $s"
  if command -v heavy >/dev/null 2>&1; then heavy --quick timeout 280 "$PY" "$s.py"; else "$PY" "$s.py"; fi
done
echo "results in $HERE/results:"; ls "$HERE/results"
