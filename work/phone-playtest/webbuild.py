"""webbuild.py: the stage as a browser build in web/play (the project's own presets, shell and pinned template)."""
import os, shutil, subprocess, sys, time
from pathlib import Path
P = Path(os.environ.get('PLAY', '/home/claude/playtest')); REPO = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(REPO / 'tools'))
import web_play, shared_json
t = time.monotonic(); stage = P / 'webstage'; out = P / 'web' / time.strftime('build_%H%M%S') / 'play'
shutil.copytree(P / 'stage', stage, dirs_exist_ok=True)
shared_json.stage(stage / 'generated')
tools = web_play.toolchain(False)
export = out.parent / 'export'; export.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
(stage / 'export_presets.cfg').write_text(web_play.export_presets(tools, REPO / 'web/play/shell.html', None, web_play.left_out_of_the_browser(stage)))
r = subprocess.run([str(tools['editor']), '--headless', '--path', str(stage), '--export-release', 'Web', str(export / 'wayfarer.html')], capture_output=True, text=True)
print(r.returncode, '\n'.join(l for l in (r.stdout + r.stderr).splitlines() if 'ERROR' in l)[:1500])
web_play.reuse_deleted_graphics_names(export / 'wayfarer.js')
print(web_play.content_named(export, out, {})); print(out); print('%.0f s' % (time.monotonic() - t), sum(f.stat().st_size for f in out.iterdir()) / 1e6, 'MB')
