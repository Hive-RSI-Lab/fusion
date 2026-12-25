#!/bin/sh
# The build film. Usage: media/src/fusor_video.sh STL_DIR WORK_DIR OUT.mp4
# STL_DIR comes from export_fusor.py. Run it again to go on from the last pose it drew.
set -e
here=$(cd "$(dirname "$0")" && pwd)
stl=$1 work=$2 out=$3
BLENDER=${BLENDER:-blender}
beats=10            # a second
mkdir -p "$work/poses"
[ -s "$work/film.blend" ] || "$BLENDER" -b --factory-startup -P "$here/fusor_video.py" -- "$stl" "$work/film.blend"
"$BLENDER" -b --factory-startup "$work/film.blend" -o "$work/poses/####" -a -- --cycles-device OPTIX
awk -v b=$beats -v d="$work/poses" '{f = sprintf("file %s/%04d.png", d, NR); print f; print "duration " $1 / b} END {print f}' \
    "$work/film.txt" > "$work/list.txt"
ffmpeg -y -loglevel error -f concat -safe 0 -i "$work/list.txt" -r 30 -c:v libx264 -preset slow -crf 21 -pix_fmt yuv420p \
    -movflags +faststart -map_metadata -1 "$out"
