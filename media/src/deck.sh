#!/usr/bin/env bash
# media/deck/fusion-lab.pdf from media/src/deck.html (images come from media/, so render those first).
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
out=$src/../deck
mkdir -p "$out"
profile=$(mktemp -d "${TMPDIR:-/tmp}/deck-XXXXXX")
trap 'rm -rf "$profile"' EXIT
timeout 180 google-chrome --headless=new --disable-gpu --user-data-dir="$profile" \
    --no-pdf-header-footer --print-to-pdf="$out/fusion-lab.pdf" "file://$src/deck.html"
