"""Build REVIEW_DPA3.blend: the whole released ship (WF_WAYFARER_001 and every linked library made local and packed) with the DPA-3
candidate EYE turrets and stern Dust Lance. Opens showing the change from a framed camera; nothing to run. Nothing in src/ reads it.

  /snap/bin/blender -b --factory-startup --python lab/variants/eye-lance-modes/make_review.py -- [--out F]     (~2 min)

What it adds, in the review file only (production geometry untouched, the Brow wells stay):
- VAR_DPA3_TURRETS: four turrets (pylon, cradle cowl, arm, optical head with window and armoured lid), animated from poses.eye_at.
- VAR_DPA3_LANCE: the four telescoping stages and the tip cartridge on the cluster axis, animated from poses.lance_at, and the field
  zone display (visible only while the field is ON; strength OPEN, no protection credit).
- VAR_DPA3_PLUMES: the DPA-2 narrow and wide display envelopes per engine, keyed from poses.plume_at.
- VAR_DPA3_VIEW: a thin line-of-sight beam from each head while its lid is open; VAR_DPA3_VECTORS: thrust on the ship and velocity in
  the body frame; VAR_DPA3_CAMERAS. Timeline frames 1-290 with phase markers. Time is compressed.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in ('src/wayfarer', 'src/wayfarer/build', 'src/wayfarer/components'):
    sys.path.insert(0, str(ROOT / p))
sys.path.insert(0, str(HERE))
import vertex_engine as ve  # noqa: E402
import poses as P  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument('--out', type=Path, default=HERE / 'REVIEW_DPA3.blend'); a.add_argument('--no-save', action='store_true')
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

R = json.loads((HERE / 'results' / 'dpa3.json').read_text())
D2 = json.loads((ROOT / 'lab/variants/fiji-exhaust-modes/results/dpa2.json').read_text())
AS = {k: v['value'] for k, v in R['assumptions'].items()}
LAB = 'lab.eye-lance-modes'

bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'assets/wayfarer/WF_WAYFARER_001.blend'))
scene = bpy.context.scene
bpy.ops.object.make_local(type='ALL')
for idt in (bpy.data.meshes, bpy.data.materials, bpy.data.node_groups, bpy.data.curves, bpy.data.images, bpy.data.actions):
    for idb in list(idt):
        if idb.library:
            idb.make_local()
for lib in list(bpy.data.libraries):
    bpy.data.libraries.remove(lib)
import vertex as vx  # noqa: E402  (components/vertex.py physical materials, after the file is open)


def hide(o):
    o.hide_viewport = True; o.hide_render = True


for o in bpy.data.objects:                     # the production plume glow is replaced by the DPA-2 display envelopes
    if o.name.endswith(('_FX_PLUME', '_FX_HOT_L4', '_FX_READY_L4')):
        hide(o)

root = bpy.data.collections.new('VAR_DPA3'); scene.collection.children.link(root); root.color_tag = 'COLOR_07'
root['wf_owner'] = LAB; root['variant'] = R['variant']; root['status'] = R['status']; root['inputs_hash'] = R['inputs_hash']


def sub(name):
    c = bpy.data.collections.new(name); root.children.link(c); c.color_tag = 'COLOR_07'; c['wf_owner'] = LAB; return c


def own(o, kind, note=''):
    o['wf_owner'] = LAB; o['kind'] = kind; o['wf_status'] = 'CANDIDATE (DPA-3 variant, not production)'
    if note:
        o['note'] = note
    return o


def emit_mat(name, rgb, strength, alpha, opaque=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Emission Color'].default_value = (*rgb, 1)
    b.inputs['Emission Strength'].default_value = strength; b.inputs['Alpha'].default_value = alpha; b.inputs['Roughness'].default_value = 1.0
    m.diffuse_color = (*rgb, alpha)
    if not opaque:
        for attr, val in (('blend_method', 'BLEND'), ('surface_render_method', 'BLENDED'), ('use_backface_culling', False)):
            if hasattr(m, attr):
                try:
                    setattr(m, attr, val)
                except Exception:
                    pass
    m['wf_owner'] = LAB
    return m


def solid_mat(name, rgb, metal=0.6, rough=0.45):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    m.diffuse_color = (*rgb, 1); m['wf_owner'] = LAB; return m


M_STRUCT = vx.physical('structure')
M_ARM = solid_mat('VAR_DPA3_ARM', (0.32, 0.34, 0.37), 0.2, 0.5)
M_HEAD = solid_mat('VAR_DPA3_HEAD', (0.78, 0.74, 0.62), 0.5, 0.35)          # EYE head: warm white casing
M_LID = solid_mat('VAR_DPA3_LID', (0.55, 0.22, 0.12), 0.4, 0.5)            # armour lid: oxide red
M_COWL = solid_mat('VAR_DPA3_COWL', (0.46, 0.44, 0.40), 0.3, 0.6)
M_GLASS = emit_mat('VAR_DPA3_WINDOW', (0.25, 0.55, 0.95), 1.5, 1.0, opaque=True)
M_LANCE = solid_mat('VAR_DPA3_LANCE', (0.55, 0.57, 0.60), 0.7, 0.35)
M_TIP = solid_mat('VAR_DPA3_LANCE_TIP', (0.85, 0.55, 0.15), 0.5, 0.4)


def mesh_obj(name, vs, fs, mat, coll, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in vs], [], fs); me.update()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); coll.objects.link(o); return o


def cyl(r0, r1, z0, z1, n=32, cap=True):
    """Frustum along local +Z from z0 (radius r0) to z1 (radius r1)."""
    vs = [(r0 * math.cos(2 * math.pi * i / n), r0 * math.sin(2 * math.pi * i / n), z0) for i in range(n)]
    vs += [(r1 * math.cos(2 * math.pi * i / n), r1 * math.sin(2 * math.pi * i / n), z1) for i in range(n)]
    fs = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    if cap:
        fs += [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    return vs, fs


def box(c, size):
    hx, hy, hz = (s / 2 for s in size)
    vs = [(c[0] + sx * hx, c[1] + sy * hy, c[2] + sz * hz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    return vs, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def look(o, loc, direction):
    """Place o at loc with local +Z along direction."""
    o.rotation_mode = 'QUATERNION'; o.location = Vector(loc)
    o.rotation_quaternion = Vector(direction).normalized().to_track_quat('Z', 'Y')


base = R['turret']['base']; HX, HR, L = base['hinge_x'], base['hinge_r'], AS['arm_len_m']
hr, hl, ap = AS['head_radius_m'], AS['head_len_m'], AS['aperture_m']

# ---------- turrets ----------------------------------------------------------------------------------------------------------------
tc = sub('VAR_DPA3_TURRETS'); bc = sub('VAR_DPA3_VIEW')
TUR = []
BEAM = emit_mat('VAR_DPA3_BEAM', (0.35, 1.0, 0.5), 4.0, 0.35)
for j, az in enumerate(AS['eye_azimuths_deg']):
    lab = f'F{j + 1}'; azr = math.radians(az)
    radial = Vector((0, math.cos(azr), math.sin(azr)))
    hinge = Vector((HX, 0, 0)) + radial * HR
    # pylon: Brow aft face -> hinge, along -X
    vs, fs = cyl(AS['pylon_radius_m'], AS['pylon_radius_m'], 0.0, R['ship']['brow']['rim_aft_x'] - HX + 0.05, 16)
    py = mesh_obj(f'VAR_DPA3_{lab}_PYLON', vs, fs, M_STRUCT, tc); look(py, hinge, (1, 0, 0))
    own(py, 'pylon', 'pylon from the Brow aft face (under Crown housing partition at this azimuth) to the hinge: CANDIDATE')
    # hinge barrel (tangential axis)
    tang = Vector((0, -math.sin(azr), math.cos(azr)))
    vs, fs = cyl(0.55, 0.55, -0.7, 0.7, 20)
    hb = mesh_obj(f'VAR_DPA3_{lab}_HINGE', vs, fs, M_STRUCT, tc); look(hb, hinge, tang); own(hb, 'hinge')
    # cradle cowl at the stowed station: open-ended half shell on the outboard and aft side
    st = P.head_pose(base, az, 0.0, 180.0)
    n = 24; vs = []; fs = []
    R0 = hr + 0.25
    for k in range(n + 1):
        t = math.pi * (k / n) - math.pi / 2           # outboard half (+radial)
        for z in (-hl / 2 - 0.3, hl / 2 + 0.2):
            vs.append((R0 * math.cos(t), R0 * math.sin(t), z))
    for k in range(n):
        fs.append((2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1))
    cw = mesh_obj(f'VAR_DPA3_{lab}_COWL', vs, fs, M_COWL, tc)
    cw.rotation_mode = 'QUATERNION'; cw.location = Vector(st['centre'])
    # local x -> radial outward, local z -> -X (the head axis when stowed)
    zx = Vector((-1, 0, 0)); xx = radial; yx = zx.cross(xx)
    cw.rotation_quaternion = Matrix((xx, yx, zx)).transposed().to_quaternion()
    own(cw, 'cradle_cowl', 'stowed cradle cowl: sacrificial bumper and backing on the outboard and aft side (CANDIDATE, 20-40 kg/m2)')
    # arm (child of an empty at the hinge, rotated about the tangential axis)
    arm_e = bpy.data.objects.new(f'VAR_DPA3_{lab}_ARM_PIVOT', None); tc.objects.link(arm_e); arm_e.empty_display_size = 0.5; own(arm_e, 'pivot')
    vs, fs = cyl(AS['arm_radius_m'], AS['arm_radius_m'] * 0.85, 0.0, L, 16)
    arm = mesh_obj(f'VAR_DPA3_{lab}_ARM', vs, fs, M_ARM, tc); own(arm, 'arm', '5 m CFRP arm, 0.4 m radius, hinge to gimbal centre')
    # head: casing (open front ring), window disc, lid, gimbal yoke
    head_e = bpy.data.objects.new(f'VAR_DPA3_{lab}_HEAD_PIVOT', None); tc.objects.link(head_e); head_e.empty_display_size = 0.5; own(head_e, 'pivot')
    vs, fs = cyl(hr, hr, -hl / 2, hl / 2, 32, cap=False)
    vs2, fs2 = cyl(hr * 0.98, hr * 0.98, -hl / 2, -hl / 2 + 0.01, 32)
    head = mesh_obj(f'VAR_DPA3_{lab}_HEAD', vs + vs2, fs + [tuple(i + len(vs) for i in f) for f in fs2], M_HEAD, tc)
    head.parent = head_e; own(head, 'optical_head', 'released EYE telescope moved to a turret head: 2.5 m aperture; mass, FOV OPEN')
    vs, fs = cyl(ap / 2, ap / 2, hl / 2 - 0.35, hl / 2 - 0.3, 32)
    win = mesh_obj(f'VAR_DPA3_{lab}_WINDOW', vs, fs, M_GLASS, tc); win.parent = head_e; own(win, 'window')
    vs, fs = cyl(hr * 1.02, hr * 0.9, hl / 2, hl / 2 + 0.25, 32)
    lid = mesh_obj(f'VAR_DPA3_{lab}_LID', vs, fs, M_LID, tc); lid.parent = head_e; own(lid, 'lid', 'armoured lid (40-80 kg/m2, CANDIDATE); spring-closed')
    vs, fs = cyl(0.02, 0.9, hl / 2, hl / 2 + 300.0, 12, cap=False)
    beam = mesh_obj(f'VAR_DPA3_{lab}_BEAM', vs, fs, BEAM, bc); beam.parent = head_e; beam.visible_shadow = False
    own(beam, 'line_of_sight', 'pointing direction while the lid is open (display)')
    TUR.append(dict(lab=lab, az=az, radial=radial, tang=tang, hinge=hinge, arm=arm, head_e=head_e, lid=lid, beam=beam))

# ---------- stern Dust Lance --------------------------------------------------------------------------------------------------------
lc = sub('VAR_DPA3_LANCE')
LN = R['lance']; LST = []
for stg in LN['stages']:
    vs, fs = cyl(stg['r'], stg['r'], 0.0, stg['len'], 24)
    o = mesh_obj(f'VAR_DPA3_LANCE_STAGE_{stg["stage"]}', vs, fs, M_LANCE, lc); own(o, 'lance_stage', f'telescoping stage {stg["stage"]} (r {stg["r"]} m)')
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((-1, 0, 0)).to_track_quat('Z', 'Y')
    LST.append((o, stg))
vs, fs = cyl(AS['lance_tip_r_m'], 0.05, 0.0, AS['lance_tip_m'], 20)
tip = mesh_obj('VAR_DPA3_LANCE_TIP', vs, fs, M_TIP, lc); own(tip, 'lance_tip', 'replaceable 1.5 m tip cartridge (the forward Lance cartridge)')
tip.rotation_mode = 'QUATERNION'; tip.rotation_quaternion = Vector((-1, 0, 0)).to_track_quat('Z', 'Y')
# root plate on the hub aft face
vs, fs = cyl(3.2, 3.2, 0.0, 0.4, 32)
rp = mesh_obj('VAR_DPA3_LANCE_ROOT_SPIDER', vs, fs, M_STRUCT, lc); own(rp, 'lance_root', 'root plate across the hub aft opening (hub annulus r 3.4-5.6 m)')
rp.rotation_mode = 'QUATERNION'; rp.rotation_quaternion = Vector((-1, 0, 0)).to_track_quat('Z', 'Y'); rp.location = (LN['root_x'], 0, 0)
FIELD = emit_mat('VAR_DPA3_FIELD', (0.75, 0.35, 1.0), 2.0, 0.12)
prof = [(0.0, 0.0)] + [(-i * 1.0, 6.0 * math.sin(math.pi * i / 30.0) ** 0.8) for i in range(1, 30)] + [(-30.0, 0.0)]
vs, fs = ve.mesh_of(dict(name='f', shape='revolve', profile=prof, n=40, closed=False))[:2]
field = mesh_obj('VAR_DPA3_LANCE_FIELD_ZONE', vs, fs, FIELD, lc); field.visible_shadow = False
field.location = (LN['deployed_tip_x'] + 18.0, 0, 0)
own(field, 'field_display', 'elongated axial zone around and behind the tip (canon forward-Lance topology mirrored): charged and ionised matter '
    'only; strength OPEN (OD-018); display volume, no protection credit')

# ---------- plumes (DPA-2 display envelopes) -------------------------------------------------------------------------------------
pc = sub('VAR_DPA3_PLUMES')
MAT_N = emit_mat('VAR_DPA3_PLUME_NARROW', (0.95, 0.97, 1.0), 5.0, 0.22)
MAT_W = emit_mat('VAR_DPA3_PLUME_WIDE', (0.20, 0.85, 1.0), 2.5, 0.10)
PLUMES = {}
for mode, mat in (('NARROW', MAT_N), ('WIDE', MAT_W)):
    p = D2['poses'][mode]
    for e in p['engines']:
        c = Vector(e['l4_centre']); ax = Vector(e['exhaust_dir']).normalized(); th = math.radians(p['theta_deg'])
        vs, fs = cyl(3.0, 3.0 + 140.0 * math.tan(th), 0.0, 140.0, 40, cap=False)
        o = mesh_obj(f'VAR_DPA3_{e["engine"]}_PLUME_{mode}', vs, fs, mat, pc); look(o, c, ax); o.visible_shadow = False
        own(o, 'plume_display', 'DPA-2 display envelope (D6 angle); wide = proposed FD-DPA-P, effectiveness OPEN, zero credit')
        PLUMES[(e['engine'], mode)] = o

# ---------- vectors and cameras ------------------------------------------------------------------------------------------------
vcoll = sub('VAR_DPA3_VECTORS')


def arrow(name, rgb, length, shaft=3.0, head=8.0, head_len=22.0):
    n = 24; vs = []; fs = []; Lh = length - head_len
    for x, r in ((0, shaft), (Lh, shaft), (Lh, head), (length, 0.0)):
        for i in range(n):
            t = 2 * math.pi * i / n; vs.append((x - length / 2, r * math.cos(t), r * math.sin(t)))
    for jj in range(3):
        for i in range(n):
            fs.append((jj * n + i, jj * n + (i + 1) % n, (jj + 1) * n + (i + 1) % n, (jj + 1) * n + i))
    fs.append(tuple(range(n))[::-1])
    return own(mesh_obj(name, vs, fs, emit_mat(name + '_MAT', rgb, 4.0, 1.0, opaque=True), vcoll, smooth=False), 'direction_vector')


ANCHOR = Vector((-40.0, 0.0, 110.0))
thrust = arrow('VAR_DPA3_VEC_THRUST_ON_SHIP', (0.2, 1.0, 0.35), 110.0); thrust.location = ANCHOR + Vector((0, 0, 22))
vel = arrow('VAR_DPA3_VEC_VELOCITY', (1.0, 0.85, 0.2), 110.0); vel.location = ANCHOR - Vector((0, 0, 22))
thrust['note'] = 'force of the engines on the ship: body +X whenever they burn'; vel['note'] = 'velocity in the body frame; incoming dust is opposite'

cams = sub('VAR_DPA3_CAMERAS')


def camera(name, loc, tgt, lens, clip=(0.5, 6000.0)):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start, cd.clip_end = clip
    ob = bpy.data.objects.new(name, cd); cams.objects.link(ob); ob.location = loc
    ob.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); own(ob, 'review_camera'); return ob


f1 = TUR[0]
brow_tgt = Vector((HX - 1.0, 0, 0)) + f1['radial'] * 43.0
CAM = {
    'CAM_DPA3_BROW': camera('CAM_DPA3_BROW', brow_tgt + Vector((-34.0, 0, 0)) + f1['radial'] * 8.0 + f1['tang'] * 24.0, brow_tgt, 30),
    'CAM_DPA3_BROW_WIDE': camera('CAM_DPA3_BROW_WIDE', Vector((92.0, 0.0, 118.0)), Vector((170.0, 0.0, 30.0)), 30),
    'CAM_DPA3_STERN': camera('CAM_DPA3_STERN', Vector((-205.0, -118.0, 6.0)), Vector((-192.0, 0.0, 0.0)), 34),
    'CAM_DPA3_SHIP': camera('CAM_DPA3_SHIP', Vector((-10.0, -720.0, 160.0)), Vector((-20.0, 0, 20.0)), 40),
}
scene.camera = CAM['CAM_DPA3_BROW_WIDE']

# ---------- timeline ------------------------------------------------------------------------------------------------------------
scene.frame_start, scene.frame_end = 1, P.PHASES[-1][1]; scene.render.fps = P.FPS
for f0, f1_, ph, _ in P.PHASES:
    scene.timeline_markers.new(ph, frame=f0)


def key_vis(o, frame, on):
    o.hide_render = not on; o.hide_viewport = not on
    o.keyframe_insert('hide_render', frame=frame); o.keyframe_insert('hide_viewport', frame=frame)


for f in P.KEYFRAMES:
    for j, t in enumerate(TUR):
        hinge_deg, polar, _, lidst = P.eye_at(j, f)
        h = P.head_pose(base, t['az'], hinge_deg, polar)
        c = Vector(h['centre'])
        look(t['arm'], t['hinge'], c - t['hinge']); t['arm'].keyframe_insert('location', frame=f); t['arm'].keyframe_insert('rotation_quaternion', frame=f)
        look(t['head_e'], c, h['axis']); t['head_e'].keyframe_insert('location', frame=f); t['head_e'].keyframe_insert('rotation_quaternion', frame=f)
        key_vis(t['lid'], f, lidst == 'CLOSED'); key_vis(t['beam'], f, lidst == 'OPEN')
    ext, fld = P.lance_at(f)
    for o, stg in LST:
        xa = stg['aft_stowed'] + (stg['aft_deployed'] - stg['aft_stowed']) * ext
        o.location = (xa + stg['len'], 0, 0); o.keyframe_insert('location', frame=f)
    last = LST[-1][1]
    xt = last['aft_stowed'] + (last['aft_deployed'] - last['aft_stowed']) * ext
    tip.location = (xt, 0, 0); tip.keyframe_insert('location', frame=f)
    key_vis(field, f, fld == 'ON')
    for e in ('N1', 'N2', 'N3', 'N4'):
        for mode in ('NARROW', 'WIDE'):
            key_vis(PLUMES[(e, mode)], f, P.plume_at(e, f) == mode)
    key_vis(thrust, f, any(P.plume_at(e, f) != 'OFF' for e in ('N1', 'N2', 'N3', 'N4')))
    vel.rotation_mode = 'XYZ'; vel.rotation_euler = (0, 0, math.radians(P.velocity_angle_at(f))); vel.keyframe_insert('rotation_euler', frame=f)
for obj in bpy.data.objects:
    ad = obj.animation_data
    if ad and ad.action and hasattr(ad.action, 'fcurves'):
        for fcu in ad.action.fcurves:
            if fcu.data_path.startswith('hide'):
                for kp in fcu.keyframe_points:
                    kp.interpolation = 'CONSTANT'

sun = bpy.data.lights.new('VAR_DPA3_SUN', 'SUN'); sun.energy = 4.0
so = bpy.data.objects.new('VAR_DPA3_SUN', sun); cams.objects.link(so); so.rotation_euler = (math.radians(55), math.radians(-25), math.radians(-35)); own(so, 'light')
scene.frame_set(70)
root['review'] = ('Scrub frames 1-290; markers name the phases. VAR_DPA3_TURRETS F1-F4 and VAR_DPA3_LANCE are the candidate; the Brow wells '
                  'and every production object are unchanged. Plumes are the DPA-2 display envelopes (the L4 motion itself is in REVIEW_DPA2).')
if not a.no_save:
    try:
        bpy.ops.file.pack_all()
    except Exception as ex:
        print('pack_all:', ex)
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out), compress=True, relative_remap=False)
    print('WF_SAVED', a.out)
print('WF_DPA3 libraries left', [l.filepath for l in bpy.data.libraries])
