"""Build REVIEW_DPA2.blend: the whole released ship (WF_WAYFARER_001 and every linked library made local and packed) with the DPA-2
candidate on all four Fiji engines. Opens showing the change from a framed camera; nothing to run. Optionally renders the inspection
stills and the replay frames. Nothing in src/ reads it.

  /snap/bin/blender -b --factory-startup --python lab/variants/fiji-exhaust-modes/make_review.py -- [--out F]     (~2 min)

render_review.py renders the inspection stills and the replay from the saved file.

What it changes, in the review file only:
- ENGINE_N1..N4 (the production engine instances) and the production plume and L4 glow effects are hidden, never deleted.
- VAR_DPA2_ENGINE_FIXED: every engine part that does not move, drawn from fiji_crown.parts with the production family grouping and
  materials (components/vertex.py), instanced four times at the production placements.
- VAR_DPA2_L4_N1..N4: the 39 moving parts per engine (carriage, eight telescoping seat struts, four service lines), one object per part,
  each with a shape key WIDE at the stroke of results/dpa2.json (poses.py); the key value is the carriage position (0 NARROW, 1 WIDE).
- VAR_DPA2_PLUMES (narrow white and wide cyan display envelopes, D6 angles), VAR_DPA2_LATCHES (eight latch housings per engine with a
  state light: green latched, amber free, red fault), VAR_DPA2_VECTORS (thrust on the ship and velocity in the body frame) and
  VAR_DPA2_CAPTIONS (one caption per phase on the replay camera).
- The timeline: frames 1-240 are the replay (acceleration, cut-off, flip with the pose change, braking), frames 250-290 hold the
  fault and safe poses, with markers. Time is compressed and says so on screen.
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
for p in ('src/wayfarer', 'src/wayfarer/build', 'src/wayfarer/components'):
    sys.path.insert(0, str(ROOT / p))
sys.path.insert(0, str(HERE))
import fiji_crown as fc  # noqa: E402
import spec as spec_mod  # noqa: E402
import vertex_cluster as vc  # noqa: E402
import vertex_engine as ve  # noqa: E402
import poses as P  # noqa: E402

a = argparse.ArgumentParser()
a.add_argument('--out', type=Path, default=HERE / 'REVIEW_DPA2.blend'); a.add_argument('--no-save', action='store_true')
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

R = json.loads((HERE / 'results' / 'dpa2.json').read_text())
WIDE = R['stroke']['wide_m']
s = spec_mod.load()[0]
PLS = vc.placements(s)
LAB = 'lab.fiji-exhaust-modes'

# ---------- open the released ship and make it self-contained -------------------------------------------------------------------------
bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'assets/wayfarer/WF_WAYFARER_001.blend'))
scene = bpy.context.scene
# make every linked datablock local (objects, collections, meshes, materials): the file then needs no other file (about 90 s)
bpy.ops.object.make_local(type='ALL')
for idt in (bpy.data.meshes, bpy.data.materials, bpy.data.node_groups, bpy.data.curves, bpy.data.images, bpy.data.actions):
    for idb in list(idt):
        if idb.library:
            idb.make_local()
for lib in list(bpy.data.libraries):
    bpy.data.libraries.remove(lib)

from common import material, tag  # noqa: E402  (after the file is open: materials land in this file)
import vertex as vx  # noqa: E402  (components/vertex.py: family grouping and physical materials)

asm = bpy.data.objects['Assembly_PROPULSION_CLUSTER']
A = asm.matrix_world.copy()


def hide(o):
    o.hide_viewport = True; o.hide_render = True
    try:
        o.hide_set(True)
    except RuntimeError:
        pass


for o in bpy.data.objects:
    if o.name in ('ENGINE_N1', 'ENGINE_N2', 'ENGINE_N3', 'ENGINE_N4') or o.name.endswith(('_FX_PLUME', '_FX_HOT_L4', '_FX_READY_L4')):
        hide(o)

root = bpy.data.collections.new('VAR_DPA2'); scene.collection.children.link(root); root.color_tag = 'COLOR_07'
root['wf_owner'] = LAB; root['variant'] = R['variant']; root['status'] = R['status']; root['inputs_hash'] = R['inputs_hash']


def sub(name, parent=root):
    c = bpy.data.collections.new(name); parent.children.link(c); c.color_tag = 'COLOR_07'; c['wf_owner'] = LAB; return c


def own(o, kind):
    o['wf_owner'] = LAB; o['kind'] = kind; o['wf_status'] = 'CANDIDATE (DPA-2 variant, not production)'; return o


# ---------- the fixed engine: production parts and grouping, minus the moving set -----------------------------------------------------
fixed = sub('VAR_DPA2_ENGINE_FIXED')
src_parent = sub('VAR_DPA2_SOURCE')
ef = bpy.data.collections.new('VAR_DPA2_ENGINE_FIXED_PARTS'); src_parent.children.link(ef); ef['wf_owner'] = LAB
groups = vx.category_groups(ef, 'VAR_DPA2')
parts = fc.parts(s)
fx_parts = [p for p in parts if P.role(p['name']) == 'fixed']
for name, ps in ve.families(fx_parts, prefix='DFC'):
    o = vx.family(groups, name, ps, 'WF.DPA2.ENGINE', 'DPA2', 'candidate'); own(o, 'fixed_engine_part')
for pl in PLS:
    e = bpy.data.objects.new(f'VAR_DPA2_ENGINE_{pl["label"]}', None); fixed.objects.link(e)
    e.instance_type = 'COLLECTION'; e.instance_collection = ef; e.matrix_world = A @ Matrix(vc.matrix(pl)); own(e, 'engine_instance')
    e['engine'] = pl['label']; e['note'] = 'production engine parts that do not move (fiji_crown.parts, family grouping as the production asset)'
lc = bpy.context.view_layer.layer_collection.children['VAR_DPA2'].children['VAR_DPA2_SOURCE']
lc.exclude = True


# ---------- the moving set per engine with a WIDE shape key -------------------------------------------------------------------------
def moved_part(p, dx):
    """Engine-frame vertices of a moving part at stroke dx: the carriage translates, struts and service lines are re-pointed."""
    if P.role(p['name']) == 'carriage':
        return [(v[0] + dx, v[1], v[2]) for v in ve.mesh_of(p)[0]]
    return ve.mesh_of(dict(p, points=P.moved_points(p, dx)))[0]


mov_parts = [p for p in parts if P.role(p['name']) != 'fixed']
CARR = {}
for pl in PLS:
    c = sub(f'VAR_DPA2_L4_{pl["label"]}'); M = A @ Matrix(vc.matrix(pl)); objs = []
    for p in mov_parts:
        v0, f = ve.mesh_of(p)[:2]
        v1 = moved_part(p, WIDE)
        assert len(v0) == len(v1), p['name']
        me = bpy.data.meshes.new(f'VAR_DPA2_{pl["label"]}_{p["name"]}')
        me.from_pydata([tuple(M @ Vector(v)) for v in v0], [], f); me.update()
        if p['shape'] in vx.SMOOTH:
            me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        me.materials.append(vx.physical(p['material']))
        o = bpy.data.objects.new(f'VAR_DPA2_{pl["label"]}_{p["name"]}', me); c.objects.link(o)
        o.shape_key_add(name='NARROW'); k = o.shape_key_add(name='WIDE', from_mix=False)
        for i, v in enumerate(v1):
            k.data[i].co = M @ Vector(v)
        k.slider_min = 0.0; k.slider_max = 1.0
        own(o, 'moving_part'); o['part'] = p['name']; o['role'] = P.role(p['name']); o['engine'] = pl['label']
        o['stroke_wide_m'] = WIDE; o['note'] = p.get('note', '')
        objs.append(o)
    CARR[pl['label']] = objs

# ---------- plumes ---------------------------------------------------------------------------------------------------------------
pc = sub('VAR_DPA2_PLUMES')


def emit_mat(name, rgb, strength, alpha):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Emission Color'].default_value = (*rgb, 1)
    b.inputs['Emission Strength'].default_value = strength; b.inputs['Alpha'].default_value = alpha; b.inputs['Roughness'].default_value = 1.0
    m.diffuse_color = (*rgb, alpha)
    for attr, val in (('blend_method', 'BLEND'), ('surface_render_method', 'BLENDED'), ('use_backface_culling', False)):
        if hasattr(m, attr):
            try:
                setattr(m, attr, val)
            except Exception:
                pass
    m['wf_owner'] = LAB
    return m


MAT_N = emit_mat('VAR_DPA2_PLUME_NARROW', (0.95, 0.97, 1.0), 5.0, 0.22)
MAT_W = emit_mat('VAR_DPA2_PLUME_WIDE', (0.20, 0.85, 1.0), 2.5, 0.10)
PLUMES = {}
for pl in PLS:
    M = A @ Matrix(vc.matrix(pl))
    for mode, mat in (('NARROW', MAT_N), ('WIDE', MAT_W)):
        prof = R['poses'][mode]['plume_profile']
        pd = dict(name='p', shape='plume', profile=[(x, r) for x, r in prof], n=48)
        try:
            vs, fs = ve.mesh_of(pd)[:2]
        except Exception:
            pd = dict(name='p', shape='revolve', profile=[(x, r) for x, r in prof], n=48, closed=False); vs, fs = ve.mesh_of(pd)[:2]
        me = bpy.data.meshes.new(f'VAR_DPA2_{pl["label"]}_PLUME_{mode}'); me.from_pydata([tuple(M @ Vector(v)) for v in vs], [], fs); me.update()
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(mat)
        o = bpy.data.objects.new(me.name, me); pc.objects.link(o); own(o, 'plume_display')
        o['mode'] = mode; o['theta_deg'] = R['poses'][mode]['theta_deg']; o['engine'] = pl['label']
        o['note'] = ('narrow propulsion plume, 10 deg display half-angle' if mode == 'NARROW' else
                     'wide braking plume: proposed Fiction Delta FD-DPA-P (plume-coupled umbrella), 30 deg display half-angle; '
                     'visual envelope only, protection effectiveness OPEN, zero Science Baseline credit')
        o.visible_shadow = False
        PLUMES[(pl['label'], mode)] = o

# ---------- latch housings with a state light -------------------------------------------------------------------------------------
lt = sub('VAR_DPA2_LATCHES')
LAMP = {'LATCHED': (0.15, 0.95, 0.35), 'FREE': (1.0, 0.65, 0.1), 'FAULT': (1.0, 0.12, 0.08), 'OFF': (0.05, 0.05, 0.05)}
LATCH_MAT = {}
for pl in PLS:
    m = emit_mat(f'VAR_DPA2_LATCH_LIGHT_{pl["label"]}', LAMP['LATCHED'], 8.0, 1.0)
    if hasattr(m, 'blend_method'):
        m.blend_method = 'OPAQUE'
    LATCH_MAT[pl['label']] = m
    M = A @ Matrix(vc.matrix(pl))
    for p in [q for q in parts if q['name'].startswith('VTX_Loop_Seat_L4')]:
        f, _, _ = P.strut(p, 0.0)
        az = math.atan2(f[2], f[1]); r = math.hypot(f[1], f[2])
        for nm, (x, rr, size, mat) in {'HOUSING': (f[0] - 0.05, r + 0.42, (0.5, 0.36, 0.36), vx.physical('structure')),
                                       'LIGHT': (f[0] - 0.05, r + 0.64, (0.16, 0.10, 0.10), m)}.items():
            me = bpy.data.meshes.new(f'VAR_DPA2_{pl["label"]}_LATCH_{p["name"][-1]}_{nm}')
            hx, hy, hz = (c / 2 for c in size)
            v = [(x + sx * hx, sy * hy, sz * hz) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
            # box oriented radially at the seat's azimuth: local (x, radial, tangential)
            ca, sa = math.cos(az), math.sin(az)
            v = [(px, (rr + py) * ca - pz * sa, (rr + py) * sa + pz * ca) for px, py, pz in v]
            fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
            me.from_pydata([tuple(M @ Vector(q)) for q in v], [], fs); me.update(); me.materials.append(mat)
            o = bpy.data.objects.new(me.name, me); lt.objects.link(o); own(o, 'latch_' + nm.lower()); o['engine'] = pl['label']
            o['note'] = 'latch pin housing on cage hoop L4 (CANDIDATE): pins carry thrust in NARROW and WIDE; spring-engaged, powered open'


# ---------- stroke gauge: the two latch stations marked just outside cage hoop L4, so the carriage travel reads against them ----------
gc = sub('VAR_DPA2_GAUGE')
st4 = fc.stations(s)
for pl in PLS:
    M = A @ Matrix(vc.matrix(pl))
    for mode, dx, rgb in (('NARROW', 0.0, (0.95, 0.97, 1.0)), ('WIDE', WIDE, (0.2, 0.85, 1.0))):
        x = st4['exit'] + dx; n = 64; r0, r1 = 11.55, 11.75; w = 0.05
        vs = [(x + sx * w, r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for sx in (-1, 1) for r in (r0, r1) for i in range(n)]
        fs = []
        for i in range(n):
            j = (i + 1) % n
            a_, b_, c_, d_ = 0 * n, 1 * n, 2 * n, 3 * n
            fs += [(a_ + i, a_ + j, b_ + j, b_ + i), (c_ + i, d_ + i, d_ + j, c_ + j), (a_ + i, c_ + i, c_ + j, a_ + j), (b_ + i, b_ + j, d_ + j, d_ + i)]
        me = bpy.data.meshes.new(f'VAR_DPA2_{pl["label"]}_GAUGE_{mode}'); me.from_pydata([tuple(M @ Vector(v)) for v in vs], [], fs); me.update()
        mt = emit_mat(f'VAR_DPA2_GAUGE_{mode}', rgb, 3.0, 1.0)
        if hasattr(mt, 'blend_method'):
            mt.blend_method = 'OPAQUE'
        me.materials.append(mt)
        o = bpy.data.objects.new(me.name, me); gc.objects.link(o); own(o, 'stroke_gauge'); o['engine'] = pl['label']
        o['note'] = f'{mode} latch station of the L4 carriage (stroke {dx:.2f} m), drawn as a thin ring outside cage hoop L4 for review only'

# ---------- direction vectors in the body frame ----------------------------------------------------------------------------------
vcoll = sub('VAR_DPA2_VECTORS')


def arrow(name, rgb, length, shaft=1.6, head=4.5, head_len=12.0):
    n = 24; vs = []; fs = []
    L = length - head_len
    for x, r in ((0, shaft), (L, shaft), (L, head), (length, 0.0)):
        for i in range(n):
            t = 2 * math.pi * i / n; vs.append((x, r * math.cos(t), r * math.sin(t)))
    for j in range(3):
        for i in range(n):
            fs.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    fs.append(tuple(range(n))[::-1])
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    me.materials.append(emit_mat(name + '_MAT', rgb, 4.0, 1.0))
    if hasattr(me.materials[0], 'blend_method'):
        me.materials[0].blend_method = 'OPAQUE'
    o = bpy.data.objects.new(name, me); vcoll.objects.link(o); own(o, 'direction_vector'); return o


ANCHOR = Vector((-120.0, 0.0, 95.0))      # above the stern, clear of the radiators, in the body frame
thrust = arrow('VAR_DPA2_VEC_THRUST_ON_SHIP', (0.2, 1.0, 0.35), 110.0, shaft=3.0, head=8.0, head_len=22.0); thrust.location = ANCHOR + Vector((-55, 0, 24))
thrust['note'] = 'force of the engines on the ship: always body +X while thrusting (exhaust leaves along body -X)'
vel = arrow('VAR_DPA2_VEC_VELOCITY', (1.0, 0.85, 0.2), 110.0, shaft=3.0, head=8.0, head_len=22.0); vel.location = ANCHOR - Vector((0, 0, 24))
# the velocity arrow turns about its middle
vel.data.transform(Matrix.Translation((-55.0, 0, 0)))
vel['note'] = 'velocity in the body frame (incoming dust is opposite): +X bow first, -X engine first after the flip'


def label(name, text, loc, size=7.0, rgb=(0.9, 0.95, 1.0), parent=None, coll=vcoll):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = text; cu.size = size; cu.align_x = 'LEFT'
    o = bpy.data.objects.new(name, cu); coll.objects.link(o); o.location = loc
    m = emit_mat(name + '_MAT', rgb, 2.0, 1.0); cu.materials.append(m); own(o, 'label')
    if parent:
        o.parent = parent
    return o


lt_thr = label('VAR_DPA2_LBL_THRUST', 'THRUST ON SHIP (+X whenever the engines burn)', ANCHOR + Vector((-55, 0, 36)), size=12.0, rgb=(0.2, 1.0, 0.35))
lt_vel = label('VAR_DPA2_LBL_VELOCITY', 'VELOCITY (incoming dust runs the other way)', ANCHOR + Vector((-55, 0, -52)), size=12.0, rgb=(1.0, 0.85, 0.2))
for o in (lt_thr, lt_vel):
    o.rotation_euler = (math.pi / 2, 0, 0)

# ---------- cameras ------------------------------------------------------------------------------------------------------------
cams = sub('VAR_DPA2_CAMERAS')


def camera(name, loc, look, lens, clip=(0.5, 4000.0)):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start, cd.clip_end = clip
    ob = bpy.data.objects.new(name, cd); cams.objects.link(ob); ob.location = loc
    ob.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); own(ob, 'review_camera'); return ob


n1 = next(pl for pl in PLS if pl['label'] == 'N1')
l4c = A @ Vector(vc.to_ship(n1, (fc.stations(s)['exit'], 0, 0)))
out_dir = Vector(vc.to_ship(n1, (fc.stations(s)['exit'], 12.0, 0))) - Vector(vc.to_ship(n1, (fc.stations(s)['exit'], 0, 0)))
u = out_dir.normalized(); tng = Vector((0, -u.z, u.y))
ENG_TGT = l4c + Vector((-1.5, 0, 0)) + u * 4.0        # N1's L4 end, outboard half
ENG_DIR = (u * 0.55 + tng * 0.835).normalized()        # side-on, perpendicular to the engine axis
CAM = {
    'CAM_DPA2_ENGINE_END': camera('CAM_DPA2_ENGINE_END', ENG_TGT + ENG_DIR * 36.0 + Vector((-3.0, 0, 0)), ENG_TGT, 38),
    'CAM_DPA2_STERN': camera('CAM_DPA2_STERN', Vector((-206.0, -165.0, 45.0)), Vector((-212.0, 0, 0)), 32),
    'CAM_DPA2_SHIP': camera('CAM_DPA2_SHIP', Vector((-60.0, -640.0, 140.0)), Vector((-70.0, 0, 20.0)), 42, clip=(1.0, 6000.0)),
}
# the engine-end camera keeps the engine axis level on screen (bow to the right)
ce = CAM['CAM_DPA2_ENGINE_END']; fwd = (ENG_TGT - ce.location).normalized(); xc = (Vector((1, 0, 0)) - fwd * fwd.x).normalized()
ce.matrix_world = Matrix((xc, (-fwd).cross(xc), -fwd)).transposed().to_4x4() @ Matrix.Identity(4); ce.location = ENG_TGT + ENG_DIR * 36.0 + Vector((-3.0, 0, 0))
scene.camera = CAM['CAM_DPA2_STERN']

# ---------- the timeline ------------------------------------------------------------------------------------------------------
PH = [(f0, f1, ph, c.format(wide=WIDE)) for f0, f1, ph, c in P.PHASES]
scene.frame_start, scene.frame_end = 1, 290
scene.render.fps = 24
for f0, f1, ph, _ in PH:
    scene.timeline_markers.new(ph, frame=f0)

cc = sub('VAR_DPA2_CAPTIONS')
replay_cam = CAM['CAM_DPA2_STERN']
CAPS = []
for i, (f0, f1, ph, text) in enumerate(PH):
    t = label(f'VAR_DPA2_CAPTION_{i:02d}', text, Vector((-0.36, -0.185, -1.0)), size=0.0105, parent=replay_cam, coll=cc)
    t.data.body = '\n'.join(text[j:j + 110] for j in range(0, len(text), 110)) if len(text) > 110 else text
    CAPS.append((f0, f1, t))
note = label('VAR_DPA2_CAPTION_TIME', 'TIME COMPRESSED: burns of 17-20 days and the 300 s flip shown in seconds. Display envelopes, not '
             'validated protection.  DPA-2 candidate, not production.', Vector((-0.36, 0.19, -1.0)), size=0.0085, rgb=(0.7, 0.75, 0.8),
             parent=replay_cam, coll=cc)


def key_vis(o, frame, on):
    o.hide_render = not on; o.hide_viewport = not on
    o.keyframe_insert('hide_render', frame=frame); o.keyframe_insert('hide_viewport', frame=frame)


KEYF = P.KEYFRAMES
for pl in PLS:
    e = pl['label']
    for f in KEYF:
        v = P.stroke_at(e, f)
        for o in CARR[e]:
            kb = o.data.shape_keys.key_blocks['WIDE']; kb.value = v; kb.keyframe_insert('value', frame=f)
        rgb = LAMP[P.lamp_at(e, f)]; b = LATCH_MAT[e].node_tree.nodes.get('Principled BSDF')
        b.inputs['Emission Color'].default_value = (*rgb, 1); b.inputs['Base Color'].default_value = (*rgb, 1)
        b.inputs['Emission Color'].keyframe_insert('default_value', frame=f); b.inputs['Base Color'].keyframe_insert('default_value', frame=f)
        for mode in ('NARROW', 'WIDE'):
            key_vis(PLUMES[(e, mode)], f, P.plume_at(e, f) == mode)
for f0, f1, t in CAPS:
    key_vis(t, 1, False)
    if f0 > 1:
        key_vis(t, f0 - 1, False)
    key_vis(t, f0, True); key_vis(t, f1, True); key_vis(t, f1 + 1, False)
# thrust arrow on while lit; velocity arrow turns 180 deg about +Z over the flip (frames 61-156)
for f in KEYF:
    key_vis(thrust, f, any(P.plume_at(e, f) != 'OFF' for e in ('N1', 'N2', 'N3', 'N4')))
for f in sorted(set(P.KEYFRAMES) | set(range(P.FLIP[0], P.FLIP[1] + 1, 8)) | {P.FLIP[1]}):
    vel.rotation_euler = (0, 0, math.radians(P.velocity_angle_at(f))); vel.keyframe_insert('rotation_euler', frame=f)
for obj in bpy.data.objects:
    ad = obj.animation_data
    if ad and ad.action and hasattr(ad.action, 'fcurves'):
        for fcu in ad.action.fcurves:
            if fcu.data_path.startswith('hide'):
                for kp in fcu.keyframe_points:
                    kp.interpolation = 'CONSTANT'

# ---------- look -----------------------------------------------------------------------------------------------------------
sun = bpy.data.lights.get('VAR_DPA2_SUN') or bpy.data.lights.new('VAR_DPA2_SUN', 'SUN'); sun.energy = 4.0
so = bpy.data.objects.new('VAR_DPA2_SUN', sun); cams.objects.link(so); so.rotation_euler = (math.radians(55), math.radians(-25), math.radians(-35)); own(so, 'light')
if scene.world and scene.world.use_nodes:
    bg = scene.world.node_tree.nodes.get('Background')
    if bg:
        bg.inputs['Color'].default_value = (0.004, 0.005, 0.008, 1); bg.inputs['Strength'].default_value = 1.0
scene.frame_set(24)
root['review'] = ('Scrub frames 1-240 (replay) and 250-290 (fault and safe poses); markers name the phases. Shape key WIDE on each '
                  'VAR_DPA2_L4_* object is the carriage position. Production engines are hidden (ENGINE_N1..N4), not deleted.')

if not a.no_save:
    try:
        bpy.ops.file.pack_all()
    except Exception as ex:
        print('pack_all:', ex)
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out), compress=True, relative_remap=False)
    print('WF_SAVED', a.out)
print('WF_DPA2 libraries left', [l.filepath for l in bpy.data.libraries])
