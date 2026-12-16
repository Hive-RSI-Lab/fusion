#!/bin/sh
# Render the assembly video. Usage: media/src/fusor_video.sh STL_DIR FRAMES_DIR OUT.mp4
# STL_DIR comes from export_fusor.py. Missing frames only, one heavy job per chunk; re-run to resume.
set -e
here=$(cd "$(dirname "$0")" && pwd)
stl=$1 frames=$2 out=$3
BLENDER=${BLENDER:-$HOME/.cache/hive-video/blender-5.2.3-linux-x64/blender}
font=/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf
mkdir -p "$frames"
total=768   # END * FPS in fusor_video.py
first=0
while [ $first -lt $total ]; do
    todo=""
    f=$first
    while [ $f -lt $((first + 96)) ] && [ $f -lt $total ]; do
        [ -s "$frames/$(printf 'f%04d.png' $f)" ] || todo="$todo $f"
        f=$((f + 1))
    done
    if [ -n "$todo" ]; then
        # shellcheck disable=SC2086
        heavy timeout 3600 "$BLENDER" -b -P "$here/fusor_video.py" -- "$stl" "$frames" $todo > "$frames/chunk$first.log" 2>&1
        echo "chunk $first done"
    fi
    first=$((first + 96))
done
text="fontfile=$font:fontcolor=white@0.85:fontsize=34:x=(w-text_w)/2:y=h-70"
heavy timeout 900 ffmpeg -y -loglevel error -framerate 24 -i "$frames/f%04d.png" \
    -vf "drawtext=$text:text='D-D fusor, assembled in build order from the CAD model':enable='lt(t,4)',drawtext=$text:text='Glow shows where fusion happens. Illustration, not a simulation':enable='gte(t,26)'" \
    -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p -movflags +faststart -map_metadata -1 "$out"
