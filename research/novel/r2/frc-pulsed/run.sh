#!/usr/bin/env bash
# Rerun every number in this track: benchmarks, reactor scans, garage bench,
# README tables. Uses the repo's shared Python env (numpy, scipy).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../../../.." && pwd)"
PY="${PY:-$ROOT/.envs/sys/bin/python}"
[ -x "$PY" ] || PY=python3
cd "$HERE/scripts"
"$PY" benchmarks.py
"$PY" scan_reactor.py        # ~15-20 min on 4 cores (FRC_NPROC to change)
"$PY" garage_bench.py
"$PY" tables.py
