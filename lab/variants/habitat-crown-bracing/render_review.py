"""Render the before/after stills of REVIEW_HCB.blend (make_review.py); saves nothing into the file. Workbench (cloud software rendering:
a form and fit review, not a look review).

    /snap/bin/blender -b runs/hcb/REVIEW_HCB.blend --python lab/variants/habitat-crown-bracing/render_review.py -- --out runs/hcb/stills
    python3 lab/variants/habitat-crown-bracing/figures.py runs/hcb/stills          (side-by-side figures into figures/)
"""
import argparse
import sys
import time
from pathlib import Path

import bpy

a = argparse.ArgumentParser(); a.add_argument('--out', type=Path, required=True); a.add_argument('--size', type=int, nargs=2, default=(1280, 720))
a.add_argument('--cams', nargs='*', default=['CAM_HCB_SIDE', 'CAM_HCB_3Q', 'CAM_HCB_BAY', 'CAM_HCB_AFT'])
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
    for f, tag in ((1, 'before'), (10, 'after'), (20, 'after_shift')):
        scene.frame_set(f); scene.render.filepath = str(a.out / f'{cam[8:].lower()}_{tag}.png')
        t = time.time(); bpy.ops.render.render(write_still=True); print('WF_STILL', cam, tag, round(time.time() - t, 1), 's')
