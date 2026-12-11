"""Build REVIEW_DPA5.blend: the DPA-3 review ship (released ship + EYE turrets + stern Dust Lance + DPA-2 plume envelopes) with the
DPA-2 moving engine-end assemblies appended, keyed on the display clock of the DPA-4 reference leg (results/dpa4_film.json via
shots.py). Opens on the whole-ship view; scrub frames 1-1993 (83 display s at 24 fps), markers switch the film cameras. Nothing to run.

  /snap/bin/blender -b --factory-startup --python lab/studies/mission-replay/film/make_scene.py -- \
      --dpa2 runs/dpa5-film/REVIEW_DPA2.blend --dpa3 runs/dpa5-film/REVIEW_DPA3.blend --out runs/dpa5-film/REVIEW_DPA5.blend

What it adds to the two review files (production geometry untouched; every DPA-2/DPA-3 keyframe is replaced by the DPA-4 timeline):
- VAR_DPA5_SHIP_ROOT: one empty at the flip pivot; every top-level ship object rides on it, so the ship turns in the departure frame
  while the velocity stays fixed along world +X (yaw from velocity_body of each row).
- VAR_DPA5_DUST: an illustrative dust stream along world -X (the incoming direction in the departure frame). Speed and streak length
  scale with the ship speed for display only: no grain size, density or flux is drawn to scale.
- VAR_DPA5_CAMERAS: five film cameras (W world-fixed: QUARTER, SIDE, TOP; B riding on the ship: BOW, STERN) beside the DPA-3 and DPA-2
  cameras, switched by timeline markers from shots.SHOTS.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
import shots as S  # noqa: E402

sys.path.insert(0, str(ROOT / 'lab/variants/eye-lance-modes'))
import poses as P3  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument('--dpa2', type=Path, required=True); a.add_argument('--dpa3', type=Path, required=True)
a.add_argument('--out', type=Path, required=True)
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

R3 = json.loads((ROOT / 'lab/variants/eye-lance-modes/results/dpa3.json').read_text())
LAB = 'lab.mission-replay.film'
PIVOT = Vector((-20.0, 0.0, 0.0))          # flip pivot for display (mid-length of the stack); the mass centre is not modelled here
ENGINES = ('N1', 'N2', 'N3', 'N4')

bpy.ops.wm.open_mainfile(filepath=str(a.dpa3))
scene = bpy.context.scene
vl = bpy.context.view_layer

# ---------- append the DPA-2 moving engine ends (and their fixed parts, latches and gauge rings) ----------------------------------
with bpy.data.libraries.load(str(a.dpa2), link=False) as (src, dst):
    dst.collections = ['VAR_DPA2']
v2 = bpy.data.collections['VAR_DPA2']; scene.collection.children.link(v2)
for name in ('VAR_DPA2_PLUMES', 'VAR_DPA2_VECTORS', 'VAR_DPA2_CAPTIONS'):   # DPA-3 already draws plumes and vectors; captions are burnt in
    c = bpy.data.collections.get(name)
    if c:
        for o in list(c.objects):
            bpy.data.objects.remove(o)
        v2.children.unlink(c)
for o in list(bpy.data.collections['VAR_DPA2_CAMERAS'].objects):
    if o.name != 'CAM_DPA2_ENGINE_END':
        bpy.data.objects.remove(o)
vl.layer_collection.children['VAR_DPA2'].children['VAR_DPA2_SOURCE'].exclude = True
for o in bpy.data.objects:                 # DPA-2 replaces the production engine instances (hidden, not deleted)
    if o.name in ('ENGINE_N1', 'ENGINE_N2', 'ENGINE_N3', 'ENGINE_N4'):
        o.hide_render = True; o.hide_viewport = True

# ---------- drop every DPA-2 / DPA-3 keyframe: the DPA-4 timeline replaces them ---------------------------------------------------
for o in bpy.data.objects:
    if o.name.startswith(('VAR_DPA2', 'VAR_DPA3', 'CAM_DPA')):
        o.animation_data_clear()
        if o.type == 'MESH' and o.data.shape_keys:
            o.data.shape_keys.animation_data_clear()
for m in bpy.data.materials:
    if m.name.startswith(('VAR_DPA2', 'VAR_DPA3')) and m.node_tree:
        m.node_tree.animation_data_clear()
for mk in list(scene.timeline_markers):
    scene.timeline_markers.remove(mk)
for o in bpy.data.objects:
    if o.name.startswith('VAR_DPA3_CAPTION'):
        o.hide_render = True; o.hide_viewport = True

top = bpy.data.collections.new('VAR_DPA5'); scene.collection.children.link(top); top.color_tag = 'COLOR_07'
top['wf_owner'] = LAB; top['source'] = 'lab/studies/mission-replay/results/dpa4_film.json'; top['inputs_hash'] = S.FILM['inputs_hash']


def sub(name):
    c = bpy.data.collections.new(name); top.children.link(c); c.color_tag = 'COLOR_07'; return c


def own(o, kind, note=''):
    o['wf_owner'] = LAB; o['kind'] = kind; o['wf_status'] = 'FILM DISPLAY (DPA-5), not production'
    if note:
        o['note'] = note
    return o


# ---------- the ship root: every top-level ship object rides on it --------------------------------------------------------------
rc = sub('VAR_DPA5_RIG')
root = own(bpy.data.objects.new('VAR_DPA5_SHIP_ROOT', None), 'ship_root', 'yaw about +Z in the departure frame from velocity_body')
rc.objects.link(root); root.location = PIVOT; root.empty_display_size = 20.0
WORLD_FIXED = {'VAR_DPA3_VEC_VELOCITY', 'VAR_DPA3_SUN', 'VAR_DPA2_SUN', 'CAM_DPA3_SHIP'}
vl.update()
inv = root.matrix_world.inverted()
riders = [o for o in vl.objects if o.parent is None and o is not root and o.name not in WORLD_FIXED and o.type != 'LIGHT']
for o in riders:                           # parent inverse = root inverse: the basis (ship coordinates) stays as it is; matrix_world of
    o.parent = root; o.matrix_parent_inverse = inv      # objects hidden at save time is never evaluated, so it is not read here
print('WF_DPA5 riders', len(riders))

vel = bpy.data.objects['VAR_DPA3_VEC_VELOCITY']; vel.rotation_mode = 'XYZ'; vel.rotation_euler = (0, 0, 0); vel.location = (-20.0, 0.0, 185.0)
vel['note'] = 'velocity in the departure frame: fixed along +X for the whole leg (the ship turns, the velocity does not)'
thrust = bpy.data.objects['VAR_DPA3_VEC_THRUST_ON_SHIP']
thrust.location = (-20.0, 0.0, 120.0)
thrust['note'] = 'force of the engines on the ship: body +X whenever they burn (turns with the ship)'

# ---------- illustrative dust stream (world frame, flowing -X) ---------------------------------------------------------------------
dc = sub('VAR_DPA5_DUST')
seed = 50021


def rnd():
    global seed
    seed = (seed * 1103515245 + 12345) % 2147483648
    return seed / 2147483648.0


vs, fs, tails = [], [], []
T = S.DUST_TILE_M
for i in range(900):
    x = rnd() * 2 * T; y = (rnd() * 2 - 1) * 320.0; z = (rnd() * 2 - 1) * 320.0
    if math.hypot(y, z) < 30.0:
        continue
    w = 0.35 + 0.5 * rnd(); b = len(vs)
    for dx in (0.0, 1.0):
        for sy in (-1, 1):
            for sz in (-1, 1):
                vs.append((x + dx, y + sy * w, z + sz * w)); tails.append(dx > 0)
    fs += [(b, b + 1, b + 3, b + 2), (b + 4, b + 6, b + 7, b + 5), (b, b + 4, b + 5, b + 1), (b + 2, b + 3, b + 7, b + 6),
           (b, b + 2, b + 6, b + 4), (b + 1, b + 5, b + 7, b + 3)]
me = bpy.data.meshes.new('VAR_DPA5_DUST'); me.from_pydata(vs, [], fs); me.update()
mat = bpy.data.materials.new('VAR_DPA5_DUST'); mat.use_nodes = True; bs = mat.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value = (0.95, 0.88, 0.70, 1); bs.inputs['Emission Color'].default_value = (0.95, 0.88, 0.70, 1)
bs.inputs['Emission Strength'].default_value = 2.0; mat.diffuse_color = (0.95, 0.88, 0.70, 1); me.materials.append(mat)
dust = own(bpy.data.objects.new('VAR_DPA5_DUST', me), 'dust_display',
           'ILLUSTRATIVE incoming dust in the departure frame (along -X). Flow speed and streak length scale with ship speed for display; '
           'grain size, density and flux are not to scale. Exposure numbers are in the HUD (Science Baseline, DPA-4).')
dc.objects.link(dust); dust.visible_shadow = False
dust.shape_key_add(name='BASIS'); k = dust.shape_key_add(name='STREAK', from_mix=False)
for i, tl in enumerate(tails):
    if tl:
        k.data[i].co.x += S.DUST_STREAK_M - 1.0
X0 = -760.0
for f, off, u in S.dust_offsets():
    dust.location = (X0 + off, 0.0, 0.0); dust.keyframe_insert('location', index=0, frame=f)
    kb = dust.data.shape_keys.key_blocks['STREAK']; kb.value = min(1.0, u); kb.keyframe_insert('value', frame=f)
    on = u > 0.002
    dust.hide_render = not on; dust.keyframe_insert('hide_render', frame=f)

# ---------- cameras ----------------------------------------------------------------------------------------------------------------
cc = sub('VAR_DPA5_CAMERAS')


def camera(name, loc, tgt, lens, ride=False):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start, cd.clip_end = 1.0, 8000.0
    ob = own(bpy.data.objects.new(name, cd), 'film_camera', 'rides on the ship' if ride else 'world-fixed (departure frame)')
    cc.objects.link(ob); ob.location = loc; ob.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if ride:
        ob.parent = root; ob.matrix_parent_inverse = inv
    return ob


CAMS = {
    'CAM_DPA5_QUARTER': camera('CAM_DPA5_QUARTER', (260.0, -420.0, 190.0), (-20.0, 0.0, 30.0), 36),
    'CAM_DPA5_SIDE': camera('CAM_DPA5_SIDE', (-20.0, -760.0, 150.0), (-20.0, 0.0, 55.0), 50),
    'CAM_DPA5_TOP': camera('CAM_DPA5_TOP', (-20.0, -360.0, 700.0), (-20.0, 0.0, 0.0), 35),
    'CAM_DPA5_BOW': camera('CAM_DPA5_BOW', (430.0, -240.0, 150.0), (150.0, 0.0, 0.0), 32, ride=True),
    'CAM_DPA5_STERN': camera('CAM_DPA5_STERN', (-390.0, -250.0, 115.0), (-190.0, 0.0, 0.0), 30, ride=True),
}
for c in bpy.data.objects:
    if c.type == 'CAMERA':
        c.data.clip_end = max(c.data.clip_end, 8000.0)

# ---------- the timeline -------------------------------------------------------------------------------------------------------
scene.frame_start, scene.frame_end = 1, S.FRAMES; scene.render.fps = S.FPS
for t0, t1, cam, cap in S.SHOTS:
    m = scene.timeline_markers.new(cam.replace('CAM_', ''), frame=S.frame_of(t0)); m.camera = bpy.data.objects[cam]


def key_vis(o, f, on):
    o.hide_render = not on; o.hide_viewport = not on
    o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)


AS = {k: v['value'] for k, v in R3['assumptions'].items()}
base = R3['turret']['base']
TUR = []
for j, az in enumerate(AS['eye_azimuths_deg']):
    lab = f'F{j + 1}'; azr = math.radians(az)
    radial = Vector((0, math.cos(azr), math.sin(azr))); hinge = Vector((base['hinge_x'], 0, 0)) + radial * base['hinge_r']
    TUR.append(dict(lab=lab, az=az, hinge=hinge, arm=bpy.data.objects[f'VAR_DPA3_{lab}_ARM'],
                    head=bpy.data.objects[f'VAR_DPA3_{lab}_HEAD_PIVOT'], lid=bpy.data.objects[f'VAR_DPA3_{lab}_LID'],
                    beam=bpy.data.objects[f'VAR_DPA3_{lab}_BEAM']))
LST = [(bpy.data.objects[f'VAR_DPA3_LANCE_STAGE_{s["stage"]}'], s) for s in R3['lance']['stages']]
tip = bpy.data.objects['VAR_DPA3_LANCE_TIP']; field = bpy.data.objects['VAR_DPA3_LANCE_FIELD_ZONE']
PL = {(e, m): bpy.data.objects[f'VAR_DPA3_{e}_PLUME_{m}'] for e in ENGINES for m in ('NARROW', 'WIDE')}
CARR = {e: [o for o in bpy.data.collections[f'VAR_DPA2_L4_{e}'].objects if o.type == 'MESH'] for e in ENGINES}
LAMP = {'LATCHED': (0.15, 0.95, 0.35), 'FREE': (1.0, 0.65, 0.1)}
LMAT = {e: bpy.data.materials[f'VAR_DPA2_LATCH_LIGHT_{e}'] for e in ENGINES}


def set_local_world(o, loc, quat):
    """Pose a ship part given in ship (body) coordinates (riders keep ship coordinates as their basis)."""
    o.rotation_mode = 'QUATERNION'; o.location = Vector(loc); o.rotation_quaternion = quat


prev_s = None
for r in S.ROWS:
    f = S.frame_of(r['display_s'])
    root.rotation_mode = 'XYZ'
    for j, t in enumerate(TUR):
        e = r['eye'][t['lab']]
        h = P3.head_pose(base, t['az'], e['hinge_deg'], e['polar_deg']); c = Vector(h['centre'])
        set_local_world(t['arm'], t['hinge'], (c - t['hinge']).normalized().to_track_quat('Z', 'Y'))
        t['arm'].keyframe_insert('location', frame=f); t['arm'].keyframe_insert('rotation_quaternion', frame=f)
        set_local_world(t['head'], c, Vector(h['axis']).normalized().to_track_quat('Z', 'Y'))
        t['head'].keyframe_insert('location', frame=f); t['head'].keyframe_insert('rotation_quaternion', frame=f)
        key_vis(t['lid'], f, e['lid'] == 'CLOSED'); key_vis(t['beam'], f, e['lid'] == 'OPEN')
    ext = r['lance']['extension_frac']
    for o, stg in LST:
        xa = stg['aft_stowed'] + (stg['aft_deployed'] - stg['aft_stowed']) * ext
        o.location = (xa + stg['len'], 0, 0); o.keyframe_insert('location', frame=f)
    last = LST[-1][1]; xt = last['aft_stowed'] + (last['aft_deployed'] - last['aft_stowed']) * ext
    tip.location = (xt, 0, 0); tip.keyframe_insert('location', frame=f)
    key_vis(field, f, r['lance']['field'] == 'ON')
    s = r['l4_stroke_frac']; moving = prev_s is not None and abs(s - prev_s) > 1e-6 or 0.0 < s < 1.0
    for e in ENGINES:
        for m in ('NARROW', 'WIDE'):
            key_vis(PL[(e, m)], f, r['plumes'][e] == m)
        for o in CARR[e]:
            kb = o.data.shape_keys.key_blocks['WIDE']; kb.value = s; kb.keyframe_insert('value', frame=f)
        b = LMAT[e].node_tree.nodes.get('Principled BSDF'); rgb = LAMP['FREE' if moving else 'LATCHED']
        for inp in ('Emission Color', 'Base Color'):
            b.inputs[inp].default_value = (*rgb, 1); b.inputs[inp].keyframe_insert('default_value', frame=f)
    key_vis(thrust, f, any(r['plumes'][e] != 'OFF' for e in ENGINES))
    prev_s = s
for f, y in S.yaw_track():
    root.rotation_euler = (0, 0, math.radians(y)); root.keyframe_insert('rotation_euler', frame=f)

for obj in list(bpy.data.objects) + [k for k in bpy.data.shape_keys] + [m.node_tree for m in bpy.data.materials if m.node_tree]:
    ad = getattr(obj, 'animation_data', None)
    if not (ad and ad.action):
        continue
    curves = getattr(ad.action, 'fcurves', None)
    if curves is None:                          # Blender 5 layered actions
        curves = [fc for layer in ad.action.layers for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]
    for fcu in curves:
        mode = 'CONSTANT' if fcu.data_path.startswith('hide') or (obj is dust and fcu.data_path == 'location') else \
            'LINEAR' if obj is root else None
        if mode:
            for kp in fcu.keyframe_points:
                kp.interpolation = mode

scene.camera = CAMS['CAM_DPA5_SIDE']; scene.frame_set(S.frame_of(62.0))
top['review'] = ('Frames 1-%d are the DPA-4 reference leg on the display clock (time compressed); markers switch the film cameras. '
                 'VAR_DPA5_SHIP_ROOT turns the whole ship; the yellow velocity arrow and the dust stream stay in the departure frame. '
                 'Dust is illustrative; plumes are display envelopes (FD-DPA-P counted nowhere).' % S.FRAMES)
try:
    bpy.ops.file.pack_all()
except Exception as ex:
    print('pack_all:', ex)
bpy.ops.wm.save_as_mainfile(filepath=str(a.out), compress=True, relative_remap=False)
print('WF_SAVED', a.out)
