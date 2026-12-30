#!/usr/bin/env bash
# The start page's ignition film from finished light passes, in four parallel slices (about ten minutes each on four cores):
#   for v in home home-tall; do /snap/bin/blender -b --python src/wayfarer/presentation/home_light_passes.py -- --out runs/ignite/$v --view $v; done
#   tools/home_ignition_film.sh runs/ignite/home web/ignition/wide.mp4 1920 && tools/home_ignition_film.sh runs/ignite/home-tall web/ignition/upright.mp4 810
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd); parts=$(mktemp -d); trap 'rm -rf "$parts"' EXIT
for k in 0 1 2 3; do
  /snap/bin/blender -b --threads 1 --python "$root/src/wayfarer/presentation/home_ignition.py" -- --passes "$1" --out "$parts" --film $k 4 >"$parts/$k.log" 2>&1 &
done
wait
for k in 0 1 2 3; do echo "file '$parts/part_$k.mkv'"; done >"$parts/list.txt"
ffmpeg -y -loglevel error -f concat -safe 0 -i "$parts/list.txt" -c:v libx264 -profile:v high -preset slow -crf "${4:-22}" -pix_fmt yuv420p \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -vf "scale=${3:-1920}:-2:out_color_matrix=bt709" -movflags +faststart "$2"
