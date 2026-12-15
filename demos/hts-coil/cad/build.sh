#!/usr/bin/env bash
# One command: build every part, the assembly, drawings and renders, then run the checks.
#   ./build.sh            full build
#   ./build.sh --quick    STEP/STL only, then checks
set -euo pipefail
cd "$(dirname "$0")"
MECH=${MECH:-$HOME/modules/mech/bin/mech}
"$MECH" python build.py "$@"
"$MECH" python -m pytest -q tests
