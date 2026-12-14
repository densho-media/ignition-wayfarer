"""EC-1 (#105): render the owner's viewer bookmarks and the representative front, stern and habitat-side views on a built vehicle file,
and list the visible objects that crowd the habitat ring bay. Workbench (the cloud renders in software): form and fit stills.

    /snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --python lab/studies/production-integration/owner_views.py -- \
        --out runs/ec1/before [--survey runs/ec1/before/ring_bay.json]

The viewer bookmark #cam=x,y,z,tx,ty,tz is in runtime axes (glTF: +Y up, +Z toward Blender -Y): Blender (x, -z, y).
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

OWNER_BOOKMARKS = {
    'owner_habitat_below': (64.69, -155.21, 134.03, 67.65, 19.59, -11.89),
    'owner_habitat_side': (299.21, -19.67, 150.34, 80.1, 19.36, -14.65),
    'owner_stern': (-382.67, 2.37, 101.54, -21.51, 1.26, 2.06),
}
REPRESENTATIVE = {
    'front': ((330.0, 120.0, 70.0), (150.0, 0.0, 0.0)),
    'stern': ((-330.0, -110.0, 60.0), (-185.0, 0.0, 0.0)),
    'habitat_side': ((67.0, -150.0, 22.0), (67.0, 0.0, 6.0)),
    'whole_three_quarter': ((380.0, -420.0, 230.0), (0.0, 0.0, 0.0)),
}
RING_BAY = dict(x=(55.0, 79.0), r_min=24.0, r_max=40.0)


def runtime_to_blender(x, y, z):
    return Vector((x, -z, y))


def camera(name, loc, target, lens=35.0):
    data = bpy.data.cameras.new(name); data.lens = lens; data.clip_start = 0.5; data.clip_end = 5000.0
    cam = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(cam)
    cam.location = loc; cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
    return cam


def render(cam, path):
    scene = bpy.context.scene; scene.camera = cam; scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True); print('WF_VIEW', path.name)


def ring_bay_survey():
    """Visible evaluated mesh objects whose world bounds enter the ring bay's outer annulus (where the owner sees crowding)."""
    dg = bpy.context.evaluated_depsgraph_get(); rows = []
    for inst in dg.object_instances:
        o = inst.object
        if o.type != 'MESH' or o.hide_render:
            continue
        mw = inst.matrix_world
        pts = [mw @ Vector(c) for c in o.bound_box]
        xs = [p.x for p in pts]; rs = [math.hypot(p.y, p.z) for p in pts]
        if max(xs) < RING_BAY['x'][0] or min(xs) > RING_BAY['x'][1] or max(rs) < RING_BAY['r_min']:
            continue
        src = inst.instance_object.name if inst.is_instance and inst.instance_object else ''
        orig = o.original
        rows.append(dict(name=orig.name, via=src, kind=str(orig.get('kind', '')), component_id=str(orig.get('component_id', '')),
                         role=str(orig.get('role', ''))[:160], x=[round(min(xs), 2), round(max(xs), 2)], r_max=round(max(rs), 2)))
    return sorted(rows, key=lambda r: (r['kind'], r['name']))


def views():
    """Every review camera: name -> (location, target, lens), Blender axes."""
    out = {k: (runtime_to_blender(*v[:3]), runtime_to_blender(*v[3:]), 35.0) for k, v in OWNER_BOOKMARKS.items()}
    out.update({k: (Vector(v[0]), Vector(v[1]), 35.0) for k, v in REPRESENTATIVE.items()})
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--out', type=Path, required=True)
    a.add_argument('--survey', type=Path)
    a.add_argument('--size', type=int, nargs=2, default=(1600, 900))
    a.add_argument('--only', nargs='*')
    a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    scene = bpy.context.scene; r = scene.render
    r.resolution_x, r.resolution_y = a.size; r.resolution_percentage = 100; r.engine = 'BLENDER_WORKBENCH'
    sh = scene.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.background_type = 'VIEWPORT'
    sh.background_color = (0.02, 0.025, 0.035); sh.show_shadows = True; sh.show_cavity = True; sh.cavity_type = 'WORLD'
    r.image_settings.file_format = 'PNG'
    for o in bpy.data.objects:
        if '_FX_' in o.name or o.name.startswith('Field_Zone'):
            o.hide_render = True
    a.out.mkdir(parents=True, exist_ok=True)
    for name, (loc, tgt, lens) in views().items():
        if a.only and name not in a.only:
            continue
        render(camera(f'CAM_EC1_{name}', loc, tgt, lens), a.out / f'{name}.png')
    if a.survey:
        rows = ring_bay_survey()
        a.survey.write_text(json.dumps(dict(ring_bay=RING_BAY, objects=rows), indent=1))
        print('WF_SURVEY', len(rows))


if __name__ == '__main__':
    main()
