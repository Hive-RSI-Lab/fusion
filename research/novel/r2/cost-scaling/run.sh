#!/usr/bin/env bash
# Reruns the whole cost-scaling track: ARC benchmark, minimum-unit scans, tornados, thresholds.
# Writes results/cost_scaling.json, results/*.csv and results/digest.txt. Needs the costingfe venv (README, "Install").
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
PY="$REPO/.envs/costingfe/bin/python"
# run from the track folder: costingfe ships a types.py that shadows the stdlib if run from its own dir
cd "$HERE"
mkdir -p results
"$PY" cost_model.py "$@" | tee results/digest.txt
