#!/usr/bin/env bash
# Reruns every number in README.md. Uses the repo's existing .envs/sys python (numpy only; no install).
set -euo pipefail
cd "$(dirname "$0")"
PY=../../../../.envs/sys/bin/python
mkdir -p results
$PY -I benchmarks.py      # reactivity, Snyder 1994, Mitarai 2005, round-1 critic -> results/benchmarks.*
$PY -I dhe3_st.py         # D-He3 ST two-temperature scan, f_ch, R_w, SyCD -> results/dhe3_*
$PY -I fuels.py           # catalysed D-D scan + He-3 supply (reads dhe3_summary.json) -> results/fuels.json, catdd_scan.csv
$PY -I pb11.py            # laser / avalanche / IEC / thermal p-B -> results/pb11.json, pb11_laser.csv
echo "done: results/ rewritten"
