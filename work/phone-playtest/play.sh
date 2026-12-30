#!/bin/bash
# play.sh JOB.gd WxH [scene] [game args...]
# Plays one job and prints its folder (a new one each run) with the pictures, run.json, log.txt and sheet.png.
# STAGE=<dir> another stage, DENSITY=2 pixels per CSS px, LIMIT_S=560, LINES_MAX=60
K=$(dirname "$(realpath "$0")"); P=${PLAY:-/home/claude/playtest}
S=${STAGE:-$P/stage}
J=$(realpath "$1")
SIZE=$2
SCENE=${3:-res://scenes/eva_ops.tscn}
shift; shift; [ $# -gt 0 ] && shift
D=${DENSITY:-2}
W=${SIZE%x*}; H=${SIZE#*x}
mkdir -p "$P/out"
O=$(mktemp -d "$P/out/$(basename "$J" .gd)_${SIZE}_XXXX")
cd "$S" || exit 1
GODOT=$(readlink -f /snap/bin/godot-4)
cp "$K/play.gd" "$S/play.gd"
/snap/bin/godot-4 --headless --path . --check-only --script "$J" 2>&1 | grep "Parse Error" && exit 2
export XDG_DATA_HOME="$O/visitor" XDG_CONFIG_HOME="$O/visitor"      # a first visit every time: no settings kept from other runs
xvfb-run -a -s "-screen 0 2600x2600x24" timeout -k 5 "${LIMIT_S:-560}" "$GODOT" --path . --fixed-fps 60 \
  --rendering-method gl_compatibility --audio-driver Dummy --resolution $((W*D))x$((H*D)) "$SCENE" \
  -- --play="$J" --out="$O" --density="$D" --touch "$@" > "$O/log.txt" 2>&1
echo "exit $?  $O"
grep -E "^(PLAY|LOOK)|SCRIPT ERROR|Parse Error|Invalid" "$O/log.txt" | head -"${LINES_MAX:-60}"
python3 "$K/sheet.py" "$O" "${SHEET_WIDE:-}"
