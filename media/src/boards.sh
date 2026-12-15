#!/usr/bin/env bash
# Top and 3D views of the KiCad boards (ray-traced by kicad-cli, from a copy; design files are never touched).
# usage: media/src/boards.sh OUT_DIR board [board ...]
set -euo pipefail
repo=$(cd "$(dirname "$0")/../.." && pwd)
kicad=${KICAD_DIR:-$HOME/tools/hive-tools/kicad-10.0.6}
export KICAD10_3DMODEL_DIR=$kicad/usr/share/kicad/3dmodels
out=$1; shift
mkdir -p "$out"
work=$(mktemp -d "${TMPDIR:-/tmp}/boards-XXXXXX")
trap 'rm -rf "$work"' EXIT
for b in "$@"; do
    cp -r "$repo/fusor/pcb/$b" "$work/$b"
    pcb=$work/$b/kicad/$b.kicad_pcb
    "$kicad/bin/kicad-cli" pcb render --quality high --side top --width 1800 --height 1400 \
        --background opaque -o "$out/${b}_top.png" "$pcb"
    case $b in                       # zoom that keeps the whole board in frame and large
        cw-bleeder) zoom=0.62 ;;
        hv-metering) zoom=1.15 ;;
        *) zoom=0.85 ;;
    esac
    "$kicad/bin/kicad-cli" pcb render --quality high --side top --rotate '-42,0,28' --perspective --floor \
        --zoom $zoom --width 1800 --height 1400 --background opaque -o "$out/${b}_3d.png" "$pcb"
done
