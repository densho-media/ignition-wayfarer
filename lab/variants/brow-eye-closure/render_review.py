"""Render the before/after stills of REVIEW_BROW_CLOSURE.blend (make_review.py); saves nothing into the file. Workbench (cloud software
rendering: a form and fit review, not a look review).

    /snap/bin/blender -b runs/brow-closure/REVIEW_BROW_CLOSURE.blend --python lab/variants/brow-eye-closure/render_review.py -- --out runs/brow-closure/stills
    python3 lab/variants/brow-eye-closure/figures.py runs/brow-closure/stills          (side-by-side figures into figures/)
"""
import argparse
import sys
import time
from pathlib import Path

import bpy

a = argparse.ArgumentParser(); a.add_argument('--out', type=Path, required=True); a.add_argument('--size', type=int, nargs=2, default=(1280, 720))
a.add_argument('--cams', nargs='*', default=['CAM_CLOSE_BROW', 'CAM_CLOSE_F1', 'CAM_CLOSE_AFT', 'CAM_CLOSE_SHIP'])
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
scene = bpy.context.scene; r = scene.render
r.resolution_x, r.resolution_y = a.size; r.resolution_percentage = 100; r.engine = 'BLENDER_WORKBENCH'
sh = scene.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.background_type = 'VIEWPORT'
sh.background_color = (0.02, 0.025, 0.035); sh.show_shadows = True; sh.show_cavity = True; sh.cavity_type = 'WORLD'
r.image_settings.file_format = 'PNG'
for o in bpy.data.objects:                       # display effects (plume glow, field zone) off: hardware only
    if '_FX_' in o.name or o.name.startswith('Field_Zone'):
        o.hide_render = True
a.out.mkdir(parents=True, exist_ok=True)
for cam in a.cams:
    scene.camera = bpy.data.objects[cam]
    for f, tag in ((1, 'before'), (10, 'after_stowed'), (20, 'after_deployed')):
        scene.frame_set(f); scene.render.filepath = str(a.out / f'{cam[10:].lower()}_{tag}.png')
        t = time.time(); bpy.ops.render.render(write_still=True); print('WF_STILL', cam, tag, round(time.time() - t, 1), 's')
