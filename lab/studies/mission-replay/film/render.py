"""Render the DPA-5 film frames (or stills) from REVIEW_DPA5.blend. Saves nothing into the file.

  /snap/bin/blender -b runs/dpa5-film/REVIEW_DPA5.blend --python lab/studies/mission-replay/film/render.py -- --out DIR
        [--frames F0 F1] [--step K] [--stills T [T ...]] [--size W H] [--engine WORKBENCH|EEVEE] [--samples N]

Frames go to DIR/frames/f%04d.png (frame 1 = display 0 s); stills (display seconds) to DIR/stills/. The camera of each frame is the
shot of shots.SHOTS. Software rendering in the cloud: frame times are relative only (evidence class SW).
"""
import argparse
import sys
import time
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import shots as S  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument('--out', type=Path, required=True); a.add_argument('--frames', type=int, nargs=2); a.add_argument('--step', type=int, default=1)
a.add_argument('--stills', type=float, nargs='*'); a.add_argument('--size', type=int, nargs=2, default=(1280, 720))
a.add_argument('--engine', default='WORKBENCH'); a.add_argument('--samples', type=int, default=8)
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

scene = bpy.context.scene
r = scene.render; r.resolution_x, r.resolution_y = a.size; r.resolution_percentage = 100; r.film_transparent = False
r.image_settings.file_format = 'PNG'
if a.engine.upper() == 'WORKBENCH':
    r.engine = 'BLENDER_WORKBENCH'; sh = scene.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.background_type = 'VIEWPORT'; sh.background_color = (0.012, 0.015, 0.024)
    sh.show_shadows = False; sh.show_cavity = True; sh.cavity_type = 'WORLD'; sh.show_specular_highlight = True
    scene.display.render_aa = '8'
else:
    r.engine = 'BLENDER_EEVEE'; scene.eevee.taa_render_samples = a.samples
for o in bpy.data.objects:                         # the DPA-3 review-only label text stays out of the film (the HUD carries it)
    if o.type == 'FONT':
        o.hide_render = True


def render(f, path):
    t = (f - 1) / S.FPS
    scene.camera = bpy.data.objects[S.shot_at(t)[2]]; scene.frame_set(f)
    r.filepath = str(path); bpy.ops.render.render(write_still=True)


if a.stills:
    d = a.out / 'stills'; d.mkdir(parents=True, exist_ok=True)
    for t in a.stills:
        t0 = time.time(); render(S.frame_of(t), d / f's{t:05.1f}.png'); print('WF_STILL', t, round(time.time() - t0, 2), 's')
else:
    d = a.out / 'frames'; d.mkdir(parents=True, exist_ok=True)
    f0, f1 = a.frames or (1, S.FRAMES); t0 = time.time(); n = 0
    for f in range(f0, f1 + 1, a.step):
        p = d / f'f{f:04d}.png'
        if p.exists():
            continue
        render(f, p); n += 1
    print('WF_FRAMES', n, 'rendered', round(time.time() - t0, 1), 's')
