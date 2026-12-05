"""Build lab/variants/fortress/REVIEW_FORTRESS.blend: the approved ship (WSI-1.1) appended, the Fortress-F additions in VAR_FORTRESS
collections, a framed camera; opens showing the change, nothing to run. Optionally renders the review views. Nothing in src/ reads it.

  /snap/bin/blender -b --factory-startup --python lab/variants/fortress/make_review.py -- [--render DIR] [--samples N] [--workbench]

Scenes: FORTRESS_F (ship + VAR_FORTRESS) and WSI_1_1 (the ship alone). The saved file hides the body casing (not deleted) in both, so the core shows.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import fortress_geometry as fg  # noqa: E402

a = argparse.ArgumentParser(); a.add_argument('--out', type=Path, default=HERE / 'REVIEW_FORTRESS.blend')
a.add_argument('--render', type=Path); a.add_argument('--samples', type=int, default=24); a.add_argument('--workbench', action='store_true')
a.add_argument('--size', type=int, nargs=2, default=(1920, 1080))
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
SHIP = ROOT / 'assets/wayfarer/WF_WAYFARER_001.blend'
HIDE = ('Hull_Aft_Body', 'Hull_Forward_Collar', 'Prod_SP_CASING', 'Casing_Seams', 'Casing_Collar_Seams', 'Arch_Casing_Sleeves')   # the body casing
GROUPS = {   # collection, viewport colour (RGBA), outliner tag: pink family for lab work, core in structure brown tones for reading
    'CORE_STRUTS': ('VAR_FORTRESS_CORE_STRUTS', (0.95, 0.45, 0.78, 1), 'COLOR_07'),
    'CORE_NODES': ('VAR_FORTRESS_CORE_NODES', (1.0, 0.85, 0.35, 1), 'COLOR_07'),
    'CORE_BATTENS': ('VAR_FORTRESS_CORE_BATTENS', (0.85, 0.55, 0.9, 1), 'COLOR_07'),
    'CORE_STAYS': ('VAR_FORTRESS_CORE_STAYS', (0.75, 0.75, 0.95, 1), 'COLOR_07'),
    'TANK_BULKHEADS': ('VAR_FORTRESS_TANK_BULKHEADS', (0.4, 0.85, 0.95, 1), 'COLOR_07'),
    'RING_BURN_STAYS': ('VAR_FORTRESS_RING_BURN_STAYS', (0.55, 0.95, 0.55, 1), 'COLOR_07'),
}


def append(blend, coll):
    with bpy.data.libraries.load(str(blend), link=False) as (src, dst):
        dst.collections = [coll]
    return dst.collections[0]


def make_all_local():
    """The vehicle links its subsystem files: make everything local so the review file opens on its own (packed, nothing to run)."""
    for _ in range(5):
        n = 0
        for attr in ('collections', 'objects', 'meshes', 'curves', 'materials', 'node_groups', 'actions', 'images', 'texts', 'lights', 'cameras', 'fonts'):
            for idb in list(getattr(bpy.data, attr)):
                if idb.library is not None:
                    try:
                        idb.make_local(); n += 1
                    except Exception:
                        pass
        if n == 0:
            break
    for lib in list(bpy.data.libraries):
        try:
            bpy.data.libraries.remove(lib)
        except Exception:
            pass


def hide_helpers(coll):
    for c in coll.children_recursive:
        if c.name.split('.')[0] in ('40_SIM_RIG', '30_CAMERAS', '20_HUMAN_SCALE'):
            c.hide_viewport = True; c.hide_render = True


def material(name, rgba):
    m = bpy.data.materials.new(name); m.diffuse_color = rgba
    m.use_nodes = True; b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = rgba; b.inputs['Roughness'].default_value = 0.45; b.inputs['Metallic'].default_value = 0.3
    return m


def rod(name, A, B, r, coll, mat, seg=12):
    A, B = Vector(A), Vector(B); d = B - A
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=d.length, location=(A + B) / 2)
    o = bpy.context.object; o.name = name; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return finish(o, coll, mat)


def finish(o, coll, mat):
    for c in o.users_collection:
        c.objects.unlink(o)
    coll.objects.link(o); o.data.materials.append(mat); o.color = mat.diffuse_color; o['wf_owner'] = 'lab.fortress'
    return o


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene; scene.name = 'FORTRESS_F'
ship = append(SHIP, 'WF_WAYFARER_001'); ship.name = 'WSI_1_1_SHIP'
if not a.render:
    make_all_local()
top = bpy.data.collections.new('VAR_FORTRESS'); top.color_tag = 'COLOR_07'; scene.collection.children.link(top)
scene.collection.children.link(ship); hide_helpers(ship)
hidden = []


def casing(hide):
    """The casing objects live in the linked subsystem files (instanced), so hiding is per object for the whole file, not per scene."""
    for o in bpy.data.objects:
        if o.name.startswith(HIDE):
            o.hide_viewport = hide; o.hide_render = hide
            if hide and o.name not in hidden:
                hidden.append(o.name)

def x_range(prefix):
    dg = bpy.context.evaluated_depsgraph_get(); lo, hi = 1e9, -1e9
    for inst in dg.object_instances:
        if inst.object.type == 'MESH' and inst.object.name.split('.')[0].startswith(prefix):
            for c in inst.object.bound_box:
                x = (inst.matrix_world @ Vector(c)).x; lo, hi = min(lo, x), max(hi, x)
    return lo, hi


w_json = fg.load()[0]
shift = x_range('Fuel_Tank_')[0] - min(v['x'][0] for v in w_json['tanks']['vessels'])     # built datum vs WSI study datum
rings = [sum(x_range(f'Ring_{k}_Hoop_Outer')) / 2 for k in (1, 2)]
P, meta = fg.parts(shift, rings)
colls, mats = {}, {}
for k, (cn, rgba, tag) in GROUPS.items():
    c = bpy.data.collections.new(cn); c.color_tag = tag; top.children.link(c); colls[k] = c; mats[k] = material(f'VAR_FX_{k}', rgba)
for p in P:
    c, m = colls[p['group']], mats[p['group']]
    if p['kind'] == 'rod':
        rod(p['name'], p['a'], p['b'], p['r'], c, m, 16 if p['group'] == 'CORE_STRUTS' else 8)
    elif p['kind'] == 'sphere':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=p['r'], location=p['c']); o = bpy.context.object; o.name = p['name']; finish(o, c, m)
    elif p['kind'] == 'disk':
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=p['r'], depth=p['t'], location=p['c'], rotation=(0, math.pi / 2, 0))
        o = bpy.context.object; o.name = p['name']; finish(o, c, m)

before = bpy.data.scenes.new('WSI_1_1'); before.collection.children.link(ship)

# lights, world, cameras
sun = bpy.data.lights.new('Review_Sun', 'SUN'); sun.energy = 3.0; so = bpy.data.objects.new('Review_Sun', sun)
so.rotation_euler = (-Vector((-0.5, 0.6, 0.6)).normalized()).to_track_quat('-Z', 'Y').to_euler()
fill = bpy.data.lights.new('Review_Fill', 'SUN'); fill.energy = 0.6; fo = bpy.data.objects.new('Review_Fill', fill)
fo.rotation_euler = (-Vector((0.4, -0.7, -0.3)).normalized()).to_track_quat('-Z', 'Y').to_euler()


def camera(name, loc, look, lens, ortho=None):
    cam = bpy.data.cameras.new(name); ob = bpy.data.objects.new(name, cam); ob.location = loc
    d = Vector(look) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y' if abs(d.normalized().z) < 0.95 else 'X').to_euler(); cam.lens = lens; cam.clip_start = 0.1; cam.clip_end = 6000
    if ortho:
        cam.type = 'ORTHO'; cam.ortho_scale = ortho
    return ob


xm = (meta['x0'] + 210) / 2
CAMS = {
    'CAM_FX_OVERVIEW': camera('CAM_FX_OVERVIEW', (xm + 260, -420, 210), (xm, 0, 0), 50),
    # dorsal views down the gap between the 30 and 150 deg blades, casing hidden: the whole core, then three bays at the farm deck
    'CAM_FX_CORE': camera('CAM_FX_CORE', ((meta['x0'] + meta['x1']) / 2, 0, 120), ((meta['x0'] + meta['x1']) / 2, 0, 0), 50, ortho=(meta['x1'] - meta['x0']) * 1.08),
    'CAM_FX_BAYS': camera('CAM_FX_BAYS', (meta['x1'] - 1.6 * meta['bay_m'], 0, 120), (meta['x1'] - 1.6 * meta['bay_m'], 0, 0), 50, ortho=4 * meta['bay_m']),
    'CAM_FX_FARM': camera('CAM_FX_FARM', (meta['x1'] - 25, -60, 45), (meta['x1'] + 10, 0, 0), 28),
}
for sc in (scene, before):
    sc.world = bpy.data.worlds.get('WF_Review') or bpy.data.worlds.new('WF_Review'); sc.world.use_nodes = True
    bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (.004, .004, .006, 1)
    sc.collection.objects.link(so); sc.collection.objects.link(fo)
    for ob in CAMS.values():
        sc.collection.objects.link(ob)
    sc.camera = CAMS['CAM_FX_OVERVIEW']
    sc.render.resolution_x, sc.render.resolution_y = a.size
    if a.workbench:
        sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'OBJECT'; sh.show_cavity = True
        sc.view_settings.view_transform = 'Standard'
    else:
        sc.render.engine = 'CYCLES'; sc.cycles.samples = a.samples; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
        sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = 0.3

casing(True); casing(False)
readme = bpy.data.texts.new('README_FORTRESS')
readme.write((HERE / 'NOTES.md').read_text() + '\n\n## Body casing, hidden in the saved file (not deleted)\n\n' + ', '.join(sorted(set(hidden))) + '\n\n## Geometry\n\n'
             + json.dumps({k: v for k, v in meta.items()}, indent=1) + '\n')
print('WF_FORTRESS parts', len(P), 'casing objects', len(hidden), flush=True)

if a.render:
    a.render.mkdir(parents=True, exist_ok=True)
    for name, ob in CAMS.items():
        casing(name != 'CAM_FX_OVERVIEW')
        for sc, tag in ((scene, ''), (before, '__wsi')):
            if tag and name != 'CAM_FX_OVERVIEW':
                continue
            sc.camera = ob; sc.render.filepath = str(a.render / f'{name}{tag}.png')
            bpy.ops.render.render(write_still=True, scene=sc.name); print('WF_RENDER', sc.render.filepath, flush=True)
    scene.camera = CAMS['CAM_FX_OVERVIEW']
else:
    casing(True)
    bpy.context.window.scene = scene if bpy.context.window else None
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out), compress=True)
    print('WF_REVIEW saved', a.out, flush=True)
