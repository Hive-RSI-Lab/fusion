#!/usr/bin/env bash
# Rerun every calculation of the killed-second-look track and rewrite results/ (JSON, CSV, run.log).
# Usage (from anywhere): bash research/novel/r2/killed-second-look/run.sh
set -euo pipefail
TRACK="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$TRACK/../../../.." && pwd)"
PY="$REPO/.envs/sys/bin/python"
[ -x "$PY" ] || PY="$(command -v python3)"
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 PYTHONUNBUFFERED=1
# CPU-heavy steps go through the lab's `heavy` queue when it exists (at most 4 cores per run).
# Each step takes 1-3 minutes, so HEAVY_QUICK=1 uses the short-job lane (heavy --quick, under 5 min).
if command -v heavy >/dev/null 2>&1; then
  if [ "${HEAVY_QUICK:-0}" = 1 ]; then RUN=(heavy --quick timeout 290); else RUN=(heavy timeout 900); fi
else RUN=(); fi
mkdir -p "$TRACK/results"
exec > >(tee "$TRACK/results/run.log") 2>&1
echo "start $(date -Iseconds)"
cd "$TRACK/src"
for step in tandem pops sqwell_qi lihf; do
  echo "=== $step ==="
  t0=$(date +%s)
  "${RUN[@]}" "$PY" "$step.py"
  echo "=== $step done in $(( $(date +%s) - t0 )) s ==="
done
echo "end $(date -Iseconds); results written to research/novel/r2/killed-second-look/results"
ls -1 "$TRACK/results"
