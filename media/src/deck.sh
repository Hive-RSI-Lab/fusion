#!/usr/bin/env bash
# media/deck/fusion-lab.pdf from media/src/deck.py (it uses the pictures in media/, so draw those first).
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
out=$src/../deck
mkdir -p "$out"
tmp=$(mktemp -d "${TMPDIR:-/tmp}/deck-XXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 "$src/deck.py" "$tmp/deck.html"
timeout 180 google-chrome --headless=new --disable-gpu --user-data-dir="$tmp/profile" \
    --no-pdf-header-footer --print-to-pdf="$out/fusion-lab.pdf" "file://$tmp/deck.html"
