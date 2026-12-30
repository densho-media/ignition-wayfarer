#!/usr/bin/env bash
# make_film.sh <passes dir> <out.mp4> [crf]: the ignition film from finished light passes, in four parallel slices.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); parts=$(mktemp -d); trap 'rm -rf "$parts"' EXIT
for k in 0 1 2 3; do
  /snap/bin/blender -b --threads 1 --python "$here/ignition.py" -- --passes "$1" --out "$parts" --film $k 4 >"$parts/$k.log" 2>&1 &
done
wait
for k in 0 1 2 3; do echo "file '$parts/part_$k.mkv'"; done >"$parts/list.txt"
ffmpeg -y -loglevel error -f concat -safe 0 -i "$parts/list.txt" -c:v libx264 -profile:v high -preset slow -crf "${3:-23}" -pix_fmt yuv420p \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -vf "scale=out_color_matrix=bt709" -movflags +faststart "$2"
