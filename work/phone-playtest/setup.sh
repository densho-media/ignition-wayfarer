#!/bin/bash
# setup.sh: all a new cloud container needs to play Wayfarer with scripted thumbs (about 10 min): Godot, Blender's module, the built ship.
# PLAY=<dir> is where the built things live (default /home/claude/playtest); nothing is written into the repository.
set -eo pipefail
K=$(dirname "$(realpath "$0")"); R=$(git -C "$K" rev-parse --show-toplevel); P=${PLAY:-/home/claude/playtest}
mkdir -p "$P/ship" "$P/out"
if [ ! -x /snap/bin/godot-4 ]; then
  python3 - "$R" <<'PY'
import sys, zipfile; sys.path.insert(0, sys.argv[1] + '/tools')
import web_play as w
editor = w.CACHE / 'Godot_v4.7.2-stable_linux.x86_64'
if not editor.exists():
    w.CACHE.mkdir(parents=True, exist_ok=True)
    name, digest = w.GODOT['editor']; archive = w.CACHE / name
    w.fetch(w.GODOT['release'] + name, archive)
    if w.sha(archive, 'sha512') != digest: sys.exit(name + ': SHA-512 mismatch')
    zipfile.ZipFile(archive).extract(editor.name, w.CACHE); editor.chmod(0o755); archive.unlink()
PY
  mkdir -p /snap/bin && ln -sf ~/.cache/wayfarer/godot-4.7.2/Godot_v4.7.2-stable_linux.x86_64 /snap/bin/godot-4
fi
[ -x "$P/bpyenv/bin/python" ] || python3 -m venv --system-site-packages "$P/bpyenv"
"$P/bpyenv/bin/python" -c 'import bpy' 2>/dev/null || "$P/bpyenv/bin/pip" install -q bpy==5.2.2      # the version CI pins
cp -r "$R/data" "$P/ship/"; cp -r "$R/godot" "$P/ship/"
echo '{"source_hashes":{},"git_revision":"playtest","git_dirty":true,"build":"playtest"}' > "$P/ship/build_identity.json"
B=("$P/bpyenv/bin/python" "$K/blender.py" --background --factory-startup --python-exit-code 1)
step() { local t=$SECONDS; echo "$1 ..."; shift; "$@" > "$P/setup.log" 2>&1 || { tail -20 "$P/setup.log"; exit 1; }; echo "  $((SECONDS - t)) s"; }
step "ship" "${B[@]}" --python "$R/src/wayfarer/build/build.py" -- --root "$P/ship"
step "export, coasting" "${B[@]}" --python "$R/src/wayfarer/export/godot.py" -- --root "$P/ship"
step "export, docked" "${B[@]}" --python "$R/src/wayfarer/export/godot.py" -- --root "$P/ship" --preset DOCKED
step "stage" "$K/stage.sh"
echo "ready: $K/play.sh $K/jobs/any.gd 390x844 res://scenes/helm.tscn"
