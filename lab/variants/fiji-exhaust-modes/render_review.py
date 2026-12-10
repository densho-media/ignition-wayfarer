"""Render the DPA-2 inspection stills and the replay frames from REVIEW_DPA2.blend (make_review.py). Saves nothing into the file.

  /snap/bin/blender -b REVIEW_DPA2.blend --python lab/variants/fiji-exhaust-modes/render_review.py -- --out DIR
        [--stills] [--replay] [--replay-camera CAM] [--frames F0 F1] [--size W H] [--engine EEVEE|WORKBENCH|CYCLES] [--samples N]
        [--step K] [--only NAME ...]

The replay frames are joined into an MP4 with ffmpeg (see NOTES.md). Software rendering in the cloud: frame times are relative only.
"""
import argparse
import sys
import time
from pathlib import Path

import bpy

a = argparse.ArgumentParser()
a.add_argument('--out', type=Path, required=True); a.add_argument('--stills', action='store_true'); a.add_argument('--replay', action='store_true')
a.add_argument('--size', type=int, nargs=2, default=(1280, 720)); a.add_argument('--engine', default='EEVEE')
a.add_argument('--samples', type=int, default=16); a.add_argument('--step', type=int, default=1)
a.add_argument('--only', nargs='*'); a.add_argument('--replay-camera', default='CAM_DPA2_STERN')
a.add_argument('--frames', type=int, nargs=2, help='replay: first and last frame (default the whole timeline)')
a.add_argument('--fast', action='store_true', help='Workbench without shadows and cavity (about 5x faster; replays)')
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

scene = bpy.context.scene
STILLS = [('CAM_DPA2_ENGINE_END', 24, 'narrow'), ('CAM_DPA2_ENGINE_END', 100, 'transit'), ('CAM_DPA2_ENGINE_END', 200, 'wide'),
          ('CAM_DPA2_ENGINE_END', 258, 'fault_held'), ('CAM_DPA2_STERN', 24, 'narrow'), ('CAM_DPA2_STERN', 100, 'transit'),
          ('CAM_DPA2_STERN', 200, 'wide'), ('CAM_DPA2_STERN', 258, 'fault_held'), ('CAM_DPA2_STERN', 280, 'safe'),
          ('CAM_DPA2_SHIP', 24, 'acceleration'), ('CAM_DPA2_SHIP', 200, 'braking')]
CAPS = [o for o in bpy.data.objects if o.name.startswith('VAR_DPA2_CAPTION')]
VECS = [o for o in bpy.data.objects if o.name.startswith(('VAR_DPA2_VEC_', 'VAR_DPA2_LBL_'))]


def setup():
    r = scene.render; r.resolution_x, r.resolution_y = a.size; r.resolution_percentage = 100; r.film_transparent = False
    e = a.engine.upper()
    if e == 'WORKBENCH':
        r.engine = 'BLENDER_WORKBENCH'; scene.display.shading.light = 'STUDIO'; scene.display.shading.color_type = 'MATERIAL'
        scene.display.shading.background_type = 'VIEWPORT'; scene.display.shading.background_color = (0.02, 0.025, 0.035)
        scene.display.shading.show_shadows = not a.fast; scene.display.shading.show_cavity = not a.fast; scene.display.shading.cavity_type = 'WORLD'
    elif e == 'CYCLES':
        r.engine = 'CYCLES'; scene.cycles.samples = a.samples; scene.cycles.device = 'CPU'; scene.cycles.use_denoising = True
    else:
        r.engine = 'BLENDER_EEVEE'
        scene.eevee.taa_render_samples = a.samples
    r.image_settings.file_format = 'PNG'


def use(cam):
    scene.camera = bpy.data.objects[cam]
    for o in CAPS:                     # captions are burnt in by make_film.py (readable, outside the 3D scene)
        o.hide_render = True
        if o.animation_data:
            o.animation_data.action = None
    for o in VECS:                     # the body-frame vectors sit above mid-ship: shown in the whole-ship view only
        if cam != 'CAM_DPA2_SHIP':
            if o.animation_data:
                o.animation_data.action = None
            o.hide_render = True


setup(); a.out.mkdir(parents=True, exist_ok=True)
if a.stills:
    for cam, f, tag in STILLS:
        name = f'{cam[9:].lower()}_{f:03d}_{tag}'
        if a.only and name not in a.only and tag not in a.only:
            continue
        use(cam); scene.frame_set(f); scene.render.filepath = str(a.out / f'{name}.png')
        t = time.time(); bpy.ops.render.render(write_still=True); print('WF_STILL', name, round(time.time() - t, 1), 's')
if a.replay:
    use(a.replay_camera); rp = a.out / f'replay_{a.replay_camera[9:].lower()}'; rp.mkdir(exist_ok=True); t = time.time(); n = 0
    f0, f1 = a.frames or (1, scene.frame_end)
    for f in range(f0, f1 + 1, a.step):
        if 241 <= f < 250:
            continue
        scene.frame_set(f); scene.render.filepath = str(rp / f'f{f:04d}.png'); bpy.ops.render.render(write_still=True); n += 1
    print('WF_REPLAY', n, 'frames', round(time.time() - t, 1), 's')
