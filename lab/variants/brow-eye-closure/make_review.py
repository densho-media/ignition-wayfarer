"""DPA-6 (issue #51): REVIEW_BROW_CLOSURE.blend, the Brow EYE closure candidate on the released ship. Variant, not canon.

    /snap/bin/blender -b --factory-startup --python lab/variants/brow-eye-closure/make_review.py -- \
        --cand runs/brow-closure/FWD_CANDIDATE.blend --out runs/brow-closure/REVIEW_BROW_CLOSURE.blend          (~3 min)

The released vehicle is opened and made local; the candidate's added and replaced forward-shield parts (gen_closure.py) are appended into
VAR_BROW_CLOSURE; the replaced production parts and the four EYE telescopes in the wells are hidden, never deleted; the DPA-3 turrets are drawn
stowed and deployed in VAR_BROW_CLOSURE_TURRETS. The timeline shows the comparison, nothing to run:

    frame 1   BEFORE: the released Brow with its four EYE wells (production, unchanged)
    frame 10  AFTER: closed Brow, telescopes on the four DPA-3 turrets, stowed
    frame 20  AFTER: closed Brow, turrets deployed and pointing forward (bow-first survey)
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
a = argparse.ArgumentParser()
a.add_argument('--cand', type=Path, default=ROOT / 'runs' / 'brow-closure' / 'FWD_CANDIDATE.blend')
a.add_argument('--out', type=Path, default=ROOT / 'runs' / 'brow-closure' / 'REVIEW_BROW_CLOSURE.blend')
a.add_argument('--no-save', action='store_true')
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

G = json.loads((HERE / 'results' / 'closure_geometry.json').read_text())
R = json.loads((HERE / 'results' / 'closure.json').read_text())
D3 = json.loads((ROOT / 'lab/variants/eye-lance-modes/results/dpa3.json').read_text())
A3 = {k: v['value'] for k, v in D3['assumptions'].items()}
LAB = 'lab.brow-eye-closure'
GONE = set(G['removed_names']) | set(G['modified_names'])
NEW = set(G['added_names']) | set(G['modified_names'])
OPTICS = {f'EYE_Facet_{j:02}' for j in range(1, 5)} | {f'EYE_Aperture_{j:02}' for j in range(1, 5)}
BEFORE, STOWED, DEPLOYED = 1, 10, 20

bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'assets/wayfarer/WF_WAYFARER_001.blend'))
scene = bpy.context.scene
bpy.ops.object.make_local(type='ALL')
for idt in (bpy.data.meshes, bpy.data.materials, bpy.data.node_groups, bpy.data.curves, bpy.data.images, bpy.data.actions):
    for idb in list(idt):
        if idb.library:
            idb.make_local()
for lib in list(bpy.data.libraries):
    bpy.data.libraries.remove(lib)

root = bpy.data.collections.new('VAR_BROW_CLOSURE'); scene.collection.children.link(root); root.color_tag = 'COLOR_07'
root['wf_owner'] = LAB; root['variant'] = R['variant']; root['status'] = R['status']; root['inputs_hash'] = R['inputs_hash']


def sub(name):
    c = bpy.data.collections.new(name); root.children.link(c); c.color_tag = 'COLOR_07'; c['wf_owner'] = LAB
    return c


def key_vis(o, frame, on):
    o.hide_render = not on; o.hide_viewport = not on
    o.keyframe_insert('hide_render', frame=frame); o.keyframe_insert('hide_viewport', frame=frame)


# ---------- replaced production parts: visible BEFORE, hidden AFTER (never deleted) ------------------------------------------------
replaced = [o for o in bpy.data.objects if o.name in GONE or o.name in OPTICS]
for o in replaced:
    o['dpa6_closure'] = 'replaced by the candidate (hidden from frame 10, not deleted)'
    key_vis(o, BEFORE, True); key_vis(o, STOWED, False); key_vis(o, DEPLOYED, False)
print('WF_REPLACED', len(replaced))

# ---------- candidate parts from the generator: hidden BEFORE, visible AFTER ----------------------------------------------------------
cc = sub('VAR_BROW_CLOSURE_SHIELD')
with bpy.data.libraries.load(str(a.cand)) as (src, dst):
    dst.objects = [n for n in src.objects if n in NEW]
for o in dst.objects:
    if o is None:
        continue
    base = o.name.split('.')[0]
    o.name = f'VAR_CLOSE_{base}'; cc.objects.link(o)
    o['wf_owner'] = LAB; o['dpa6_role'] = 'replaced' if base in G['modified_names'] else 'restored'
    o['dpa6_note'] = 'forward generator output with the Brow EYE wells answered away (gen_closure.py); CANDIDATE, not production'
    key_vis(o, BEFORE, False); key_vis(o, STOWED, True); key_vis(o, DEPLOYED, True)
for lib in list(bpy.data.libraries):
    for idt in (bpy.data.meshes, bpy.data.materials, bpy.data.curves):
        for idb in list(idt):
            if idb.library == lib:
                idb.make_local()
    bpy.data.libraries.remove(lib)
print('WF_CANDIDATE', len(cc.objects))

# ---------- DPA-3 turrets carrying the moved telescopes ------------------------------------------------------------------------------
tc = sub('VAR_BROW_CLOSURE_TURRETS')


def mat(name, rgb):
    m = bpy.data.materials.new(name); m.diffuse_color = (*rgb, 1.0)
    m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*rgb, 1.0)
    return m


M_STRUCT, M_HEAD, M_GLASS = mat('VAR_CLOSE_STRUCT', (0.85, 0.35, 0.65)), mat('VAR_CLOSE_HEAD', (0.95, 0.45, 0.75)), mat('VAR_CLOSE_WINDOW', (0.2, 0.8, 0.9))


def cyl(name, r, z0, z1, m, n=24):
    vs = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for z in (z0, z1) for k in range(n)]
    fs = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); tc.objects.link(o); o['wf_owner'] = LAB
    return o


def place(o, loc, direction):
    o.rotation_mode = 'QUATERNION'; o.location = Vector(loc)
    o.rotation_quaternion = Vector(direction).normalized().to_track_quat('Z', 'Y')


base = D3['turret']['base']; HX, HR, L = base['hinge_x'], base['hinge_r'], A3['arm_len_m']
hr, hl, ap = A3['head_radius_m'], A3['head_len_m'], A3['aperture_m']
for j, az in enumerate(A3['eye_azimuths_deg']):
    lab = f'F{j + 1}'; q = math.radians(az); radial = Vector((0, math.cos(q), math.sin(q)))
    hinge = Vector((HX, 0, 0)) + radial * HR
    py = cyl(f'VAR_CLOSE_{lab}_PYLON', A3['pylon_radius_m'], 0.0, base['rim_aft_x'] - HX + 0.05, M_STRUCT); place(py, hinge, (1, 0, 0))
    key_vis(py, BEFORE, False); key_vis(py, STOWED, True); key_vis(py, DEPLOYED, True)
    for state, hinge_deg, polar, frame in (('STOWED', 0.0, 180.0, STOWED), ('FORWARD', 180.0, 0.0, DEPLOYED)):
        ph = math.radians(hinge_deg)
        c = Vector((HX - L * math.sin(ph), 0, 0)) + radial * (HR - L * math.cos(ph))
        axis = Vector((math.cos(math.radians(polar)), 0, 0)) + radial * math.sin(math.radians(polar))
        arm = cyl(f'VAR_CLOSE_{lab}_ARM_{state}', A3['arm_radius_m'], 0.0, (c - hinge).length, M_STRUCT, 16); place(arm, hinge, c - hinge)
        head = cyl(f'VAR_CLOSE_{lab}_HEAD_{state}', hr, -hl / 2, hl / 2, M_HEAD, 32); place(head, c, axis)
        head['dpa6_note'] = 'released EYE telescope moved from its Brow well to the DPA-3 turret head (2.5 m aperture; mass, FOV OPEN)'
        win = cyl(f'VAR_CLOSE_{lab}_WINDOW_{state}', ap / 2, hl / 2, hl / 2 + 0.03, M_GLASS, 32); place(win, c, axis)
        for o in (arm, head, win):
            key_vis(o, BEFORE, False); key_vis(o, STOWED, state == 'STOWED'); key_vis(o, DEPLOYED, state == 'FORWARD')

for obj in bpy.data.objects:
    ad = obj.animation_data
    if ad and ad.action and hasattr(ad.action, 'fcurves'):
        for fcu in ad.action.fcurves:
            if fcu.data_path.startswith('hide'):
                for kp in fcu.keyframe_points:
                    kp.interpolation = 'CONSTANT'

# ---------- cameras and markers ---------------------------------------------------------------------------------------------------
cams = sub('VAR_BROW_CLOSURE_CAMERAS')
w1 = R['wells'][0]
face_x = w1['x_mouth']


def camera(name, loc, tgt, lens):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.5; cd.clip_end = 6000.0
    o = bpy.data.objects.new(name, cd); cams.objects.link(o); o.location = Vector(loc)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y'); o['wf_owner'] = LAB
    return o


wy, wz = w1['y'], w1['z']
camera('CAM_CLOSE_BROW', (face_x + 120.0, 70.0, 60.0), (face_x - 4.0, 0.0, 0.0), 32.0)
camera('CAM_CLOSE_F1', (face_x + 22.0, wy * 1.15 + 6.0, wz * 1.15 + 7.0), (face_x, wy, wz), 45.0)
camera('CAM_CLOSE_AFT', (face_x - 40.0, wy * 1.55, wz * 1.55), (face_x - 3.0, wy * 0.75, wz * 0.75), 30.0)
camera('CAM_CLOSE_SHIP', (420.0, 260.0, 150.0), (40.0, 0.0, 0.0), 30.0)
scene.camera = bpy.data.objects['CAM_CLOSE_BROW']
for f, t in ((BEFORE, 'BEFORE released Brow with EYE wells'), (STOWED, 'AFTER closed Brow, turrets stowed'), (DEPLOYED, 'AFTER turrets deployed forward')):
    scene.timeline_markers.new(t, frame=f)
scene.frame_start, scene.frame_end = BEFORE, DEPLOYED + 5
sun = bpy.data.lights.new('VAR_CLOSE_SUN', 'SUN'); sun.energy = 4.0
so = bpy.data.objects.new('VAR_CLOSE_SUN', sun); cams.objects.link(so); so.rotation_euler = (math.radians(55), math.radians(-25), math.radians(-35))
scene.frame_set(STOWED)
root['review'] = ('Frame 1 BEFORE (released Brow and wells), frame 10 AFTER (closed Brow, telescopes on stowed turrets), frame 20 AFTER (turrets '
                  'deployed forward). Replaced production parts are hidden from frame 10, never deleted (custom property dpa6_closure). '
                  'Cameras CAM_CLOSE_BROW, _F1, _AFT, _SHIP. Candidate only: production geometry is unchanged.')
if not a.no_save:
    try:
        bpy.ops.file.pack_all()
    except Exception as ex:
        print('pack_all:', ex)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out), compress=True, relative_remap=False)
    print('WF_SAVED', a.out)
print('WF_LIBS', [l.filepath for l in bpy.data.libraries])
