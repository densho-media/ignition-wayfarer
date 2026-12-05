"""Reads the built hardening parts for the WSI hardening mass step: casing-sleeve estimates (ledger_estimate_kg) and the hub-service
element lengths and sections (first-order linear densities applied in harden.py mass).

    /snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --python work/wayfarer-systems-integration/wsi/hardening_mass_dump.py
"""
import json
from pathlib import Path
import bpy

ROOT = Path(bpy.path.abspath('//')).resolve().parents[1] if bpy.data.filepath else Path.cwd()
out = dict(sleeves={}, hub_services={})
for it in bpy.context.evaluated_depsgraph_get().object_instances:
    o = it.object
    if o.get('family') == 'casing_sleeve':
        out['sleeves'][o.name] = dict(n=o.get('sleeves'), kg=o.get('ledger_estimate_kg'))
    elif o.get('family') == 'hub_services':
        mw = it.matrix_world; v = [mw @ q.co for q in o.data.vertices]
        out['hub_services'][o.name] = dict(lo=[min(p[i] for p in v) for i in range(3)], hi=[max(p[i] for p in v) for i in range(3)])
p = Path.cwd()/'work/wayfarer-systems-integration/results/hardening/mass_inputs.json'
p.write_text(json.dumps(out, indent=1)); print('WF_MASS_DUMP', p, len(out['sleeves']), len(out['hub_services']))
