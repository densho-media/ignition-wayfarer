"""Render the review stills of REVIEW_DWS.blend (make_review.py); saves nothing into the file. Workbench (the cloud renders in software:
form, fit and state review, not a look review).

    /snap/bin/blender -b runs/dws/REVIEW_DWS.blend --python lab/variants/whole-ship-dust-protection/render_review.py -- --out runs/dws/stills
    python3 lab/variants/whole-ship-dust-protection/figures.py runs/dws/stills
"""
import argparse
import sys
import time
from pathlib import Path

import bpy

a = argparse.ArgumentParser(); a.add_argument('--out', type=Path, required=True); a.add_argument('--size', type=int, nargs=2, default=(1280, 720))
a.add_argument('--only', nargs='*', default=None)
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
scene = bpy.context.scene; r = scene.render
r.resolution_x, r.resolution_y = a.size; r.resolution_percentage = 100; r.engine = 'BLENDER_WORKBENCH'
sh = scene.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.background_type = 'VIEWPORT'
sh.background_color = (0.02, 0.025, 0.035); sh.show_shadows = True; sh.show_cavity = True; sh.cavity_type = 'WORLD'
r.image_settings.file_format = 'PNG'
for o in bpy.data.objects:                       # production display effects (plume glow, field zones) off: hardware and the overlay only
    if ('_FX_' in o.name or o.name.startswith('Field_Zone')) and not o.name.startswith('VAR_DWS'):
        o.hide_render = True
STATES = ['STOWED', 'ACCELERATION', 'COAST', 'SURVEY', 'FLIP', 'BRAKING', 'ENGINE_OUT', 'POWER_LOSS']
JOBS = [('CAM_DWS_SIDE', 1, 'side_before'), ('CAM_DWS_SIDE', 2, 'side_after'),
        ('CAM_DWS_3Q_AFT', 1, '3q_aft_before'), ('CAM_DWS_3Q_AFT', 2, '3q_aft_after'),
        ('CAM_DWS_STERN', 1, 'stern_before'), ('CAM_DWS_STERN', 2, 'stern_after'),
        ('CAM_DWS_SECTION', 1, 'section_before'), ('CAM_DWS_SECTION', 2, 'section_after'),
        ('CAM_DWS_BROW', 1, 'brow_before'), ('CAM_DWS_BROW', 2, 'brow_after')]
JOBS += [('CAM_DWS_STATE', 10 * (i + 1), f'state_{i + 1}_{s.lower()}') for i, s in enumerate(STATES)]
JOBS += [('CAM_DWS_STATE', 110 + 10 * i, f'fiction_{i + 1}_{s.lower()}') for i, s in enumerate(STATES)]
a.out.mkdir(parents=True, exist_ok=True)
for cam, f, tag in JOBS:
    if a.only and not any(tag.startswith(x) for x in a.only):
        continue
    scene.camera = bpy.data.objects[cam]; scene.frame_set(f); scene.render.filepath = str(a.out / f'{tag}.png')
    t = time.time(); bpy.ops.render.render(write_still=True); print('WF_STILL', cam, f, tag, round(time.time() - t, 1), 's')
