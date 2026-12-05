"""Build REVIEW_COUCH.blend: the berth sector of ring A (WF_RING_SECTOR and WF_INTERIOR_HABITATION appended, sector frame) with the two
generated burn couches replaced by the acceleration couch of lab/studies/acceleration-couch (results/couch.json, the same part list the
burn station draws). The old couches are hidden, not deleted. One couch carries an ILLUSTRATIVE crew figure at the 10 G emergency trim.
Opens showing the change from a framed camera; nothing to run. Optionally renders the review views. Nothing in src/ reads it.

  /snap/bin/blender -b --factory-startup --python lab/variants/acceleration-couch/make_review.py -- [--out F] [--render DIR] [--samples N]

Sector frame: +x toward the bow, deck at y = 0, overhead at y = -2.9, z across. Couch frame (couch.json): x across, y out of the back,
z from the head to the feet. Under thrust the couch back faces aft, the head toward the overhead: couch (x, y, z) -> sector (z, x, y),
a proper rotation, with the yoke foot on the old couch's aft face (x = -1.6) and the feet at the deck.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
COUCH = json.loads((ROOT / 'lab/studies/acceleration-couch/results/couch.json').read_text())
a = argparse.ArgumentParser(); a.add_argument('--out', type=Path, default=HERE / 'REVIEW_COUCH.blend')
a.add_argument('--render', type=Path); a.add_argument('--samples', type=int, default=48); a.add_argument('--size', type=int, nargs=2, default=(1600, 1000))
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
COMP = ROOT / 'assets/wayfarer/components'
SEATS = {'1': 0.90, '2': -0.90}                 # the two berth couches of the sector, centred across at z = +-0.9
BASE = Matrix(((0, 1, 0, -1.36), (0, 0, 1, -1.27), (1, 0, 0, 0), (0, 0, 0, 1)))    # couch frame -> sector frame
MATS = {'shell': (0.80, 0.82, 0.84, 1), 'gel': (0.16, 0.22, 0.30, 1), 'pad': (0.11, 0.15, 0.19, 1), 'frame': (0.27, 0.31, 0.36, 1),
        'accent': (0.55, 0.51, 0.77, 1), 'strap': (0.85, 0.64, 0.29, 1), 'sensor': (0.30, 0.72, 0.70, 1), 'screen': (0.05, 0.10, 0.16, 1),
        'suit': (0.56, 0.60, 0.65, 1), 'skin': (0.62, 0.47, 0.38, 1)}


def append(blend, coll):
    with bpy.data.libraries.load(str(blend), link=False) as (src, dst):
        dst.collections = [coll]
    c = dst.collections[0]; bpy.context.scene.collection.children.link(c); return c


def material(role):
    m = bpy.data.materials.get('VAR_COUCH_' + role)
    if m is None:
        m = bpy.data.materials.new('VAR_COUCH_' + role); m.use_nodes = True; m.diffuse_color = MATS[role]
        b = m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = MATS[role]
        b.inputs['Roughness'].default_value = {'frame': 0.45, 'shell': 0.5, 'screen': 0.3}.get(role, 0.8)
        b.inputs['Metallic'].default_value = 0.6 if role == 'frame' else 0.0
        if role == 'screen':
            b.inputs['Emission Color'].default_value = (0.25, 0.55, 0.85, 1); b.inputs['Emission Strength'].default_value = 1.2
    return m


MESH = {}


def mesh(kind):
    if kind not in MESH:
        bm = bpy.data.meshes.new('VAR_COUCH_' + kind)
        if kind == 'box':
            v = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]
            f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
            bm.from_pydata(v, [], f)
        elif kind == 'cyl':
            n = 20; v = [(math.cos(2 * math.pi * i / n), y, math.sin(2 * math.pi * i / n)) for y in (-.5, .5) for i in range(n)]
            f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
            bm.from_pydata(v, [], f)
        else:
            import bmesh
            b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=20, v_segments=12, radius=1.0); b.to_mesh(bm); b.free()
        for p in bm.polygons:
            p.use_smooth = kind != 'box'
        MESH[kind] = bm
    return MESH[kind]


def place(name, kind, pos, size, rot, role, M, coll):
    o = bpy.data.objects.new(name, mesh(kind)); coll.objects.link(o)
    sc = Vector(size)
    local = Matrix.Translation(pos) @ Euler([math.radians(r) for r in rot], 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((*sc, 1))
    o.matrix_world = M @ local
    if not o.data.materials:
        o.data.materials.append(material('shell'))
    o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = material(role); o.color = MATS[role]
    o['wf_owner'] = 'lab.acceleration-couch'
    return o


def couch(tag, z0, trim_deg, coll):
    """One couch. Trim turns it about the trunnion axis (couch x through the trunnions) head-down by trim_deg."""
    piv = Vector((0, -0.18, 0.25))
    T = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-trim_deg), 4, 'X') @ Matrix.Translation(-piv)
    M = Matrix.Translation((0, 0, z0)) @ BASE @ T
    for p in COUCH['parts']:
        place(f'VAR_COUCH_{tag}_{p["name"]}', p['kind'], Vector(p['pos']), p['size'], p['rot_deg'], p['mat'], M, coll)
    return M


def figure(M, coll):
    """ILLUSTRATIVE crew member lying in the couch: capsule limbs in the couch frame, hips and knees near 95 degrees."""
    def seg(name, A, B, r, role):
        A, B = Vector(A), Vector(B); d = B - A; L = d.length
        rot = d.to_track_quat('Y', 'Z').to_matrix().to_4x4()
        o = bpy.data.objects.new('VAR_COUCH_FIG_' + name, mesh('cyl')); coll.objects.link(o)
        o.matrix_world = M @ Matrix.Translation((A + B) / 2) @ rot @ Matrix.Diagonal((r, L, r, 1))
        o.data.materials or o.data.materials.append(material('shell'))
        o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = material(role); o.color = MATS[role]
        for e in (A, B):
            s = bpy.data.objects.new('VAR_COUCH_FIG_' + name + '_j', mesh('sph')); coll.objects.link(s)
            s.matrix_world = M @ Matrix.Translation(e) @ Matrix.Diagonal((r, r, r, 1))
            s.data.materials or s.data.materials.append(material('shell'))
            s.material_slots[0].link = 'OBJECT'; s.material_slots[0].material = material(role); s.color = MATS[role]
    seg('torso', (0, 0.11, -0.36), (0, 0.10, 0.20), 0.15, 'suit')
    seg('neck', (0, 0.10, -0.42), (0, 0.10, -0.52), 0.05, 'skin')
    hd = bpy.data.objects.new('VAR_COUCH_FIG_head', mesh('sph')); coll.objects.link(hd)
    hd.matrix_world = M @ Matrix.Translation((0, 0.10, -0.62)) @ Matrix.Diagonal((0.095, 0.11, 0.12, 1))
    hd.data.materials or hd.data.materials.append(material('shell')); hd.material_slots[0].link = 'OBJECT'; hd.material_slots[0].material = material('skin')
    for sx in (-1, 1):
        seg('thigh%d' % sx, (sx * 0.10, 0.10, 0.30), (sx * 0.12, 0.50, 0.70), 0.075, 'suit')
        seg('shank%d' % sx, (sx * 0.12, 0.50, 0.70), (sx * 0.12, 0.50, 1.14), 0.058, 'suit')
        seg('foot%d' % sx, (sx * 0.12, 0.50, 1.16), (sx * 0.12, 0.62, 1.20), 0.045, 'pad')
        seg('upper%d' % sx, (sx * 0.20, 0.10, -0.26), (sx * 0.30, 0.10, 0.02), 0.05, 'suit')
        seg('fore%d' % sx, (sx * 0.30, 0.10, 0.02), (sx * 0.31, 0.15, 0.36), 0.042, 'suit')


scene = bpy.context.scene; scene.name = 'COUCH_BAY'
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sector = append(COMP / 'WF_RING_SECTOR.blend', 'WF_RING_SECTOR'); hab = append(COMP / 'WF_INTERIOR_HABITATION.blend', 'WF_INTERIOR_HABITATION')
for o in bpy.data.objects:
    if o.name.startswith(('Burn_Couch_', 'Human_', 'HUMAN_', 'Mannequin')):
        o.hide_viewport = True; o.hide_render = True; o.hide_set(True)
var = bpy.data.collections.new('VAR_ACCELERATION_COUCH'); scene.collection.children.link(var); var.color_tag = 'COLOR_07'
fig = bpy.data.collections.new('VAR_ACCELERATION_COUCH_FIGURE'); scene.collection.children.link(fig); fig.color_tag = 'COLOR_07'
trim = COUCH['orientation']['emergency_trim_deg'] - 90
M1 = couch('1', SEATS['1'], trim, var); couch('2', SEATS['2'], 0.0, var); figure(M1, fig)


def camera(name, loc, look, lens):
    cam = bpy.data.cameras.new(name); cam.lens = lens; cam.clip_start = 0.02; cam.clip_end = 60
    ob = bpy.data.objects.new(name, cam); scene.collection.objects.link(ob); ob.location = loc
    ob.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return ob


eye = M1 @ Vector(COUCH['eye'])
cams = {'CAM_COUCH_AISLE': camera('CAM_COUCH_AISLE', (0.35, -1.55, -0.15), (-1.2, -1.0, 0.9), 16),
        'CAM_COUCH_EYE': camera('CAM_COUCH_EYE', tuple(eye), tuple(M1 @ Vector((0, 0.74, 0.40))), 14),
        'CAM_COUCH_SECTION': camera('CAM_COUCH_SECTION', (-0.9, -1.05, 4.6), (-0.9, -1.05, 0.9), 30)}
cams['CAM_COUCH_SECTION'].rotation_euler = (Vector((0, 0, -1))).to_track_quat('-Z', 'X').to_euler()
_f = (M1 @ Vector((0, 0.74, 0.40)) - eye).normalized(); _u = (M1.to_3x3() @ Vector((0, 0.25, -1))).normalized()
_z = -_f; _x = _u.cross(_z).normalized(); _y = _z.cross(_x)
cams['CAM_COUCH_EYE'].matrix_world = Matrix.Translation(eye) @ Matrix((_x, _y, _z)).transposed().to_4x4()   # head end up the frame, as in the station
CUT = ('Sector_Pressure_Envelope', 'Couch_Lockers_1', 'Bunk_4', 'Bunk_5', 'Bunk_6', 'Bunk_Base_4')   # hidden for the section view only
scene.camera = cams['CAM_COUCH_AISLE']
for i, z in enumerate((0.9, -0.9)):      # two area lights over the couches (review lighting, not ship lighting)
    L = bpy.data.lights.new(f'VAR_COUCH_LIGHT_{i}', 'AREA'); L.energy = 180; L.size = 1.2; L.color = (1.0, 0.95, 0.88)
    lo = bpy.data.objects.new(L.name, L); var.objects.link(lo); lo.location = (-0.2, -2.6, z); lo.rotation_euler = (math.radians(90), 0, 0)
world = bpy.data.worlds.new('VAR_COUCH_WORLD'); scene.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.03, 0.04, 0.05, 1); world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
scene.render.resolution_x, scene.render.resolution_y = a.size
scene.render.engine = 'CYCLES'; scene.cycles.samples = a.samples; scene.cycles.use_denoising = True; scene.cycles.device = 'CPU'
scene.view_settings.view_transform = 'AgX'
if a.render:
    a.render.mkdir(parents=True, exist_ok=True)
    for name, ob in cams.items():
        for n in CUT:
            if bpy.data.objects.get(n):
                bpy.data.objects[n].hide_render = name == 'CAM_COUCH_SECTION'
        scene.camera = ob; scene.render.filepath = str(a.render / f'{name}.png'); bpy.ops.render.render(write_still=True)
        print('WF_RENDER', scene.render.filepath, flush=True)
    scene.camera = cams['CAM_COUCH_AISLE']
def aabb(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(v[i] for v in bb) for i in range(3)], [max(v[i] for v in bb) for i in range(3)]


clash = []                       # fit check: couch parts against the berth fittings (bounding boxes, so conservative)
for o in var.objects:
    if o.type != 'MESH':
        continue
    a0, a1 = aabb(o)
    for p in bpy.data.objects:
        if p.type != 'MESH' or p.name.startswith(('VAR_', 'Burn_Couch_', 'Human_', 'Sector_Pressure_Envelope', 'Interior_')) or p.hide_render:
            continue
        b0, b1 = aabb(p)
        ov = min(min(a1[i], b1[i]) - max(a0[i], b0[i]) for i in range(3))
        if ov > 0.005:
            clash.append((o.name, p.name, round(ov, 3)))
print('WF_FIT', 'clear' if not clash else clash, flush=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(a.out), compress=True)
print('WF_REVIEW', a.out, len(bpy.data.objects), 'objects', flush=True)
