#!/bin/bash
# stage.sh [repo]: that worktree's godot/ plus the built ship package, imported. STAGE=<dir> for a second stage. Run again after every edit.
K=$(dirname "$(realpath "$0")"); P=${PLAY:-/home/claude/playtest}; R=${1:-$(git -C "$K" rev-parse --show-toplevel)}; S=${STAGE:-$P/stage}
mkdir -p $S/generated
(cd $S && find . -mindepth 1 -maxdepth 1 ! -name .godot ! -name generated -exec rm -rf {} +)
cp -r --preserve=timestamps $R/godot/. $S/
cp -ru --preserve=timestamps $P/ship/godot/generated/. $S/generated/
cp $R/data/simulations/*.json $S/generated/
cp $K/play.gd $S/
sed -i 's#^WfSound=.*#&\nPlaytest="*res://play.gd"#' $S/project.godot
cd $S && timeout ${IMPORT_S:-580} /snap/bin/godot-4 --headless --path . --editor --import 2>&1 | grep -iE "error|Parse" | grep -v "ALSA\|No loader" | head -20 || true
