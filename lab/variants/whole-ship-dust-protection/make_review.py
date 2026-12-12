"""DUST-5 (issue #66): REVIEW_DWS.blend, the whole-ship dust protection candidate on the released ship. Variant, not canon.

    /snap/bin/blender -b --factory-startup --python lab/variants/whole-ship-dust-protection/make_review.py -- \
        --cand runs/brow-closure/FWD_CANDIDATE.blend --out runs/dws/REVIEW_DWS.blend                         (~4 min)

The released vehicle is opened and made local. Production parts are never deleted: the parts a candidate replaces are hidden from frame 2.
Everything the candidate adds is in VAR_DWS (pink in the outliner). The timeline is the review, nothing to run:

    frame 1          BEFORE: the released ship (production, unchanged)
    frame 2          AFTER: the candidate at rest (#57 Crown girder, Brow closure with stowed turrets, Stern Brow, cowl armour, Strike Net)
    frames 10-80     the eight protection states, ship turned to its attitude (velocity stays +X in the world, DUST-3 rule 6):
                     10 STOWED, 20 ACCELERATION, 30 COAST, 40 SURVEY, 50 FLIP, 60 BRAKING, 70 ENGINE_OUT, 80 POWER_LOSS
                     incoming material (grey streaks), velocity (yellow) and thrust (green), uncovered zones (red), plumes per engine
    frames 110-180   the same states with the fiction overlay (dashed pink: Veil, Crown cue, Lance fields, plume umbrella; zero credit)

Cameras: CAM_DWS_SIDE, CAM_DWS_3Q_AFT, CAM_DWS_STERN, CAM_DWS_SECTION (cutaway by clipping), CAM_DWS_BROW, CAM_DWS_STATE (world-fixed).
Clearances of every new part against the built ship (BVH) are written to results/clearances.json.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ARGS = argparse.ArgumentParser()
ARGS.add_argument('--cand', type=Path, default=ROOT / 'runs' / 'brow-closure' / 'FWD_CANDIDATE.blend')
ARGS.add_argument('--out', type=Path, default=ROOT / 'runs' / 'dws' / 'REVIEW_DWS.blend')
ARGS.add_argument('--no-save', action='store_true')
ARGS = ARGS.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

sys.path[:0] = [str(HERE), str(ROOT / 'lab/variants/eye-lance-modes')]
import variant as V  # noqa: E402  (pure: segment layout)
# variant.py imports the lab DUST-4 'architecture' module (and its own helpers); drop those cached lab modules so the production
# spec loader below finds src/wayfarer/architecture.py, not the lab study of the same name. V keeps its own references.
for _n in [n for n, m in list(sys.modules.items()) if n != 'variant' and str(getattr(m, '__file__', '') or '').startswith(str(ROOT / 'lab'))]:
    del sys.modules[_n]

RES = json.loads((HERE / 'results' / 'dws.json').read_text())
ST = json.loads((HERE / 'results' / 'states.json').read_text())['states']
HCB = json.loads((ROOT / 'lab/variants/habitat-crown-bracing/results/hcb.json').read_text())
C0 = next(r for r in HCB['crown'] if r['design'] == 'C' and r['dx'] == 0.0)
CG = json.loads((ROOT / 'lab/variants/brow-eye-closure/results/closure_geometry.json').read_text())
D2 = json.loads((ROOT / 'lab/variants/fiji-exhaust-modes/results/dpa2.json').read_text())
D3 = json.loads((ROOT / 'lab/variants/eye-lance-modes/results/dpa3.json').read_text())
AS3 = {k: v['value'] for k, v in D3['assumptions'].items()}
GEO = RES['geometry']
LAB = 'lab.whole-ship-dust-protection'
BEFORE, AFTER = 1, 2
STATE_FRAMES = {s['id']: 10 * (i + 1) for i, s in enumerate(ST)}
FICTION_OFFSET = 100
ALL_FRAMES = [BEFORE, AFTER] + list(STATE_FRAMES.values()) + [f + FICTION_OFFSET for f in STATE_FRAMES.values()]

bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'assets/wayfarer/WF_WAYFARER_001.blend'))
scene = bpy.context.scene
bpy.ops.object.make_local(type='ALL')
for idt in (bpy.data.meshes, bpy.data.materials, bpy.data.node_groups, bpy.data.curves, bpy.data.images, bpy.data.actions, bpy.data.collections):
    for idb in list(idt):
        if idb.library:
            idb.make_local()
for lib in list(bpy.data.libraries):
    bpy.data.libraries.remove(lib)
OB = bpy.data.objects
PRODUCTION = {o.name for o in OB}

root = bpy.data.collections.new('VAR_DWS'); scene.collection.children.link(root); root.color_tag = 'COLOR_07'
root['wf_owner'] = LAB; root['variant'] = RES['variant']; root['status'] = RES['status']; root['inputs_hash'] = RES['inputs_hash']


def sub(name, parent=root):
    c = bpy.data.collections.new(name); parent.children.link(c); c.color_tag = 'COLOR_07'; c['wf_owner'] = LAB
    return c


def _fcurves(o):
    ad = o.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, 'fcurves'):
        return list(act.fcurves)
    return [fc for L in act.layers for st in L.strips for cb in st.channelbags for fc in cb.fcurves]


def constant(o):
    for fc in _fcurves(o):
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT'


def key_vis(o, on_frames):
    for f in ALL_FRAMES:
        on = f in on_frames
        o.hide_render = not on; o.hide_viewport = not on
        o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
    constant(o)


AFTER_ALL = set(ALL_FRAMES) - {BEFORE}
FICTION_FRAMES = {f + FICTION_OFFSET for f in STATE_FRAMES.values()}


def mat(name, rgb, alpha=1.0, emit=None):
    m = bpy.data.materials.new(name); m.diffuse_color = (*rgb, alpha); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1.0)
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb, 1.0); b.inputs['Emission Strength'].default_value = emit
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
        try:
            m.surface_render_method = 'BLENDED'
        except AttributeError:
            pass
    return m


M_SEG = mat('VAR_DWS_Stern_Segment', (0.36, 0.34, 0.31))          # C/C bumper panel, graphite with a warm cast; worn, never glowing
M_FRAME = mat('VAR_DWS_Frame', (0.62, 0.58, 0.50))                 # edge frames, hoops, spokes: lighter so the segmentation reads
M_ARM = mat('VAR_DWS_Cowl_Armour', (0.30, 0.30, 0.32))             # bolted C/C plates on the fixed cowl ring
M_TILE = mat('VAR_DWS_StrikeNet_Tile', (0.35, 0.62, 0.66))         # plain instrument tiles (sensing role, muted)
M_GIRDER = mat('VAR_DWS_Crown_Girder', (0.86, 0.22, 0.62))         # #57 candidate members in review pink (as REVIEW_HCB)
M_TUR = mat('VAR_DWS_Turret', (0.85, 0.35, 0.65))
M_LID = mat('VAR_DWS_Turret_Lid', (0.45, 0.45, 0.48))
M_LANCE = mat('VAR_DWS_Lance', (0.70, 0.72, 0.76))
M_VEL = mat('VAR_DWS_Velocity', (0.906, 0.784, 0.463), emit=1.5)
M_THR = mat('VAR_DWS_Thrust', (0.561, 0.820, 0.545), emit=1.5)
M_DUST = mat('VAR_DWS_Neutral_Streak', (0.77, 0.77, 0.78), emit=0.6)
M_GAP = mat('VAR_DWS_Uncovered', (0.878, 0.424, 0.424), alpha=0.55, emit=1.0)
M_FIC = mat('VAR_DWS_Fiction', (0.851, 0.604, 0.788), emit=1.2)
M_PN = mat('VAR_DWS_Plume_Narrow', (0.95, 0.97, 1.0), alpha=0.25, emit=3.0)
M_PW = mat('VAR_DWS_Plume_Wide', (0.20, 0.85, 1.0), alpha=0.14, emit=2.0)


def own(o, kind, note=''):
    o['wf_owner'] = LAB; o['kind'] = kind; o['wf_status'] = 'CANDIDATE (DUST-5 variant, not production)'
    if note:
        o['note'] = note
    return o


def mesh_obj(name, vs, fs, m, coll):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in vs], [], fs); me.update(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    return o


def cyl(r0, r1, z0, z1, n=24, cap=True):
    vs = [(r0 * math.cos(2 * math.pi * k / n), r0 * math.sin(2 * math.pi * k / n), z0) for k in range(n)] + \
         [(r1 * math.cos(2 * math.pi * k / n), r1 * math.sin(2 * math.pi * k / n), z1) for k in range(n)]
    fs = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    if cap:
        fs += [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    return vs, fs


def tube(name, p0, p1, r, coll, m, seg=12):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    vs, fs = cyl(r, r, 0.0, d.length, seg)
    o = mesh_obj(name, vs, fs, m, coll)
    o.location = p0; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    o['p0'] = list(p0); o['p1'] = list(p1); o['r'] = r
    return o


def look(o, loc, direction):
    o.rotation_mode = 'QUATERNION'; o.location = Vector(loc)
    o.rotation_quaternion = Vector(direction).normalized().to_track_quat('Z', 'Y')


report = dict(hidden=[], added=[])

# ---------- #57: Crown thrust girder at the released station (as REVIEW_HCB frame 10) ------------------------------------------------
sys.path[:0] = [str(ROOT / 'src' / 'wayfarer'), str(ROOT / 'src')]
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location('hcb_variant', ROOT / 'lab/variants/habitat-crown-bracing/variant.py')
HV = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(HV)     # the #57 variant module: spec loader
import vertex_cluster as vc  # noqa: E402
s0 = HV.load_spec()
prod_seg = [(p['points'][0], p['points'][-1], p['radius']) for p in vc.frame(s0)
            if ('_Thrust_Strut_' in p['name'] or 'Flank_Tie' in p['name'] or p['name'].startswith('CL_Hub_Thrust')) and 'points' in p]
cl = OB['CL_STRUCTURE_structure']


def copy_without(src, segments, name, coll):
    dg = bpy.context.evaluated_depsgraph_get(); ev = src.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev); me.transform(src.matrix_world)
    bm = bmesh.new(); bm.from_mesh(me)

    def inside(v):
        for p0, p1, r in segments:
            p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; t = (v - p0).dot(d) / d.length_squared
            if -0.02 < t < 1.03 and (v - (p0 + d * t)).length <= r * 1.08 + 0.02:
                return True
        return False
    gone = [f for f in bm.faces if all(inside(v.co) for v in f.verts)]
    bmesh.ops.delete(bm, geom=gone, context='FACES_ONLY')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    return o


crown = sub('VAR_DWS_CROWN_57')
kept = copy_without(cl, prod_seg, 'VAR_DWS_Cluster_kept', crown); own(kept, 'crown_kept', '#57: production cluster frame less the replaced struts and ties')
key_vis(cl, {BEFORE}); key_vis(kept, AFTER_ALL); report['hidden'].append(cl.name)
for p in vc.frame(s0):
    if p['name'].startswith('CL_Hub_Thrust') and 'points' in p:
        o = tube(f"VAR_DWS_{p['name']}", p['points'][0], p['points'][-1], p['radius'], crown, cl.active_material or M_FRAME); key_vis(o, AFTER_ALL)
for m in C0['members']:
    o = tube(m['name'].replace('VAR_CT', 'VAR_DWS_CT'), m['p0'], m['p1'], m['r'], crown, M_GIRDER, 20); own(o, 'crown_member', '#57 candidate')
    key_vis(o, AFTER_ALL); report['added'].append(o.name)

# ---------- #51: Brow closure (generator output) and the DPA-3 turrets ----------------------------------------------------------------
GONE = set(CG['removed_names']) | set(CG['modified_names'])
NEW = set(CG['added_names']) | set(CG['modified_names'])
OPTICS = {f'EYE_Facet_{j:02}' for j in range(1, 5)} | {f'EYE_Aperture_{j:02}' for j in range(1, 5)}
for o in [o for o in OB if o.name in GONE or o.name in OPTICS]:
    key_vis(o, {BEFORE}); report['hidden'].append(o.name)
brow = sub('VAR_DWS_BROW_CLOSURE')
with bpy.data.libraries.load(str(ARGS.cand)) as (src, dst):
    dst.objects = [n for n in src.objects if n in NEW]
for o in dst.objects:
    if o is None:
        continue
    o.name = 'VAR_DWS_CLOSE_' + o.name.split('.')[0]; brow.objects.link(o); own(o, 'brow_closure', '#51 Brow closure candidate (gen_closure.py)')
    key_vis(o, AFTER_ALL)
for lib in list(bpy.data.libraries):
    for idt in (bpy.data.meshes, bpy.data.materials, bpy.data.curves):
        for idb in list(idt):
            if idb.library == lib:
                idb.make_local()
    bpy.data.libraries.remove(lib)

import poses as P3  # noqa: E402  (DPA-3 pure pose module)
tur = sub('VAR_DWS_TURRETS')
base = D3['turret']['base']; HX, HR = base['hinge_x'], base['hinge_r']
TURRETS = []
for j, az in enumerate(AS3['eye_azimuths_deg']):
    azr = math.radians(az); radial = Vector((0, math.cos(azr), math.sin(azr))); hinge = Vector((HX, 0, 0)) + radial * HR
    vs, fs = cyl(AS3['pylon_radius_m'], AS3['pylon_radius_m'], 0.0, base['rim_aft_x'] - HX + 0.05, 12)
    py = mesh_obj(f'VAR_DWS_F{j + 1}_PYLON', vs, fs, M_TUR, tur); look(py, hinge, (1, 0, 0)); own(py, 'turret_pylon', 'DPA-3')
    vs, fs = cyl(AS3['arm_radius_m'], AS3['arm_radius_m'], 0.0, AS3['arm_len_m'], 12)
    arm = mesh_obj(f'VAR_DWS_F{j + 1}_ARM', vs, fs, M_TUR, tur); own(arm, 'turret_arm', 'DPA-3')
    vs, fs = cyl(AS3['head_radius_m'], AS3['head_radius_m'], -AS3['head_len_m'] / 2, AS3['head_len_m'] / 2, 24)
    head = mesh_obj(f'VAR_DWS_F{j + 1}_HEAD', vs, fs, M_TUR, tur); own(head, 'turret_head', 'DPA-3: the released EYE telescope moved')
    vs, fs = cyl(AS3['head_radius_m'] * 1.02, AS3['head_radius_m'] * 0.9, 0.0, 0.25, 24)
    lid = mesh_obj(f'VAR_DWS_F{j + 1}_LID', vs, fs, M_LID, tur); own(lid, 'turret_lid', 'armoured lid')
    for o in (py, arm, head, lid):
        key_vis(o, AFTER_ALL)
    TURRETS.append(dict(az=az, hinge=hinge, arm=arm, head=head, lid=lid))


def pose_turret(t, hinge_deg, polar_deg, lid_state, frame):
    hp = P3.head_pose(base, t['az'], hinge_deg, polar_deg)
    c = Vector(hp['centre']); ax = Vector(hp['axis'])
    look(t['arm'], t['hinge'], c - t['hinge']); t['arm'].scale = (1, 1, (c - t['hinge']).length / AS3['arm_len_m'])
    look(t['head'], c, ax)
    open_ = lid_state in ('OPEN', 'OPENING')
    lid_loc = c + ax * (AS3['head_len_m'] / 2) + (Vector((0, math.cos(math.radians(t['az'])), math.sin(math.radians(t['az'])))) * (AS3['head_radius_m'] * 1.6) if open_ else Vector())
    look(t['lid'], lid_loc, ax)
    for o in (t['arm'], t['head'], t['lid']):
        o.keyframe_insert('location', frame=frame); o.keyframe_insert('rotation_quaternion', frame=frame); o.keyframe_insert('scale', frame=frame)


# stern Lance (DPA-3)
lan = sub('VAR_DWS_LANCE')
LN = D3['lance']; LST = []
for stg in LN['stages']:
    vs, fs = cyl(stg['r'], stg['r'], 0.0, stg['len'], 20)
    o = mesh_obj(f'VAR_DWS_LANCE_STAGE_{stg["stage"]}', vs, fs, M_LANCE, lan); own(o, 'lance_stage', 'DPA-3 stern Lance')
    look(o, (stg['aft_stowed'], 0, 0), (1, 0, 0)); key_vis(o, AFTER_ALL); LST.append((o, stg))


def pose_lance(state, frame):
    ext = 1.0 if state in ('DEPLOYED', 'FIELD_ON') else (0.5 if state in ('DEPLOYING', 'RETRACTING', 'POWER_LOSS') else 0.0)
    for o, stg in LST:
        x = stg['aft_stowed'] + ext * (stg['aft_deployed'] - stg['aft_stowed'])
        o.location = (x, 0, 0); o.keyframe_insert('location', frame=frame)


# ---------- DUST-5: the Stern Brow ------------------------------------------------------------------------------------------------
sb = sub('VAR_DWS_STERN_BROW')
X = GEO['stern_x']
d1 = json.loads(V.DPA1.read_text())
engines = V.engine_axes(d1)
segs = V.segments_layout(engines, 11.44)
SEG_OBJS = []
for sg in segs:
    vs, fs, idx = [], [], {}

    def vid(r, a):
        k = (round(r, 4), round(a, 4))
        if k not in idx:
            idx[k] = len(vs); vs.append((X, r * math.cos(math.radians(a)), r * math.sin(math.radians(a))))
        return idx[k]
    for (ra, rb, aa, ab) in sg['cells']:
        fs.append((vid(ra, aa), vid(rb, aa), vid(rb, ab), vid(ra, ab)))
    o = mesh_obj(f'VAR_DWS_{sg["id"]}', vs, fs, M_SEG, sb)
    sol = o.modifiers.new('thickness', 'SOLIDIFY'); sol.thickness = 0.06; sol.offset = 0.0
    own(o, 'stern_segment', f'{sg["family"]} segment, {sg["area_m2"]:.1f} m2: C/C bumper {RES["criterion"]["combined_stern"]["bumper"]["kg_m2"]:.2f} kg/m2 '
        'on an edge frame; one lift; unbolts from its hoops (CANDIDATE)')
    o['area_m2'] = sg['area_m2']; o['family'] = sg['family']
    key_vis(o, AFTER_ALL); SEG_OBJS.append(o); report['added'].append(o.name)

# frame: hub ring, hoops on band boundaries (broken at the ports), four spokes, posts to the Crown hub aft face
port = GEO['port_r']
fr = sub('VAR_DWS_STERN_FRAME')
sup = GEO['supports']['C37K']
FRAME_OBJS = []
o = tube('VAR_DWS_SB_Hub_Ring', (X + 0.35, 0, 0), (X + 0.35, 0, 0), 0.1, fr, M_FRAME)   # placeholder replaced below
bpy.data.objects.remove(o)


def arc_tube(name, r, a0, a1, rad, x):
    pts = []
    n = max(4, int(abs(a1 - a0) / 2.0))
    for k in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * k / n); pts.append(Vector((x, r * math.cos(a), r * math.sin(a))))
    objs = []
    for k in range(n):
        objs.append(tube(f'{name}_{k:03d}', pts[k], pts[k + 1], rad, fr, M_FRAME, 8)); objs[-1]['joint_m'] = 0.0   # a hoop chain: no joint
    return objs


for h in [dict(r=6.5, tube=sup['hub_ring'])] + sup['hoops']:
    r = h['r']; rad = h['tube']['R_m']
    # walk the circle, keep runs outside the ports
    runs, cur = [], None
    for k in range(721):
        a = k * 0.5; y, z = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
        ok = V.r_engine(engines, y, z, X)[0] >= port + rad
        if ok and cur is None:
            cur = a
        if (not ok or k == 720) and cur is not None:
            runs.append((cur, a)); cur = None
    for i, (a0, a1) in enumerate(runs):
        if a1 - a0 > 1.0:
            FRAME_OBJS += arc_tube(f'VAR_DWS_SB_Hoop_r{r:g}_{i}', r, a0, a1, rad, X + 0.35)
spk = sup['spokes']
for k in range(spk['n']):
    a = math.radians(90 * k)
    FRAME_OBJS.append(tube(f'VAR_DWS_SB_Spoke_{k}', (X + 0.35, 6.5 * math.cos(a), 6.5 * math.sin(a)),
                           (X + 0.35, V.PV['bands'][-1] * math.cos(a), V.PV['bands'][-1] * math.sin(a)), spk['R_m'], fr, M_FRAME, 12))
pst = sup['posts']
for k in range(pst['n']):
    a = math.radians(360 * k / pst['n'] + 22.5)
    rp = V.PV['hub_post_r']
    FRAME_OBJS.append(tube(f'VAR_DWS_SB_Post_{k}', (V.X_HUB_AFT - 0.02, rp * math.cos(a), rp * math.sin(a)),
                           (X + 0.35, 6.5 * math.cos(a), 6.5 * math.sin(a)), pst['R_m'], fr, M_FRAME, 10))
# Brow skirt (option C37K): r 36-45 m panels at x 155, hung from the Brow rim girder aft face by 24 struts between the turret pylons
SK = GEO['skirt']; XS = SK['x']
sk = sub('VAR_DWS_BROW_SKIRT')
SKIRT_OBJS = []
for sg in V.segments_layout(engines, 11.44, V.PV['skirt_bands'], XS, 'SKIRT'):
    vs, fs, idx = [], [], {}

    def vid(r, a_):
        k = (round(r, 4), round(a_, 4))
        if k not in idx:
            idx[k] = len(vs); vs.append((XS, r * math.cos(math.radians(a_)), r * math.sin(math.radians(a_))))
        return idx[k]
    for (ra, rb, aa, ab) in sg['cells']:
        fs.append((vid(ra, aa), vid(rb, aa), vid(rb, ab), vid(ra, ab)))
    o = mesh_obj(f'VAR_DWS_{sg["id"]}', vs, fs, M_SEG, sk)
    sol = o.modifiers.new('thickness', 'SOLIDIFY'); sol.thickness = 0.06; sol.offset = 0.0
    own(o, 'skirt_segment', f'Brow skirt segment, {sg["area_m2"]:.1f} m2: shadows the Brow aft face and the stowed turrets engine first (CANDIDATE)')
    o['area_m2'] = sg['area_m2']; o['family'] = 'SKIRT'
    key_vis(o, AFTER_ALL); SKIRT_OBJS.append(o); report['added'].append(o.name)
SKF = []
for h in SK['hoops']:
    SKF += arc_tube(f'VAR_DWS_SK_Hoop_r{h["r"]:g}', h['r'], 0.0, 360.0, h['tube']['R_m'], XS + 0.35)
st = SK['struts']; RIM_AFT = d1['ship']['brow']['rim_aft_x']
for k in range(st['n']):
    a = math.radians(7.5 + 360.0 * k / st['n'])                    # between the turret pylons at 45/135/225/315 deg
    cy, sy = math.cos(a), math.sin(a)
    SKF.append(tube(f'VAR_DWS_SK_Strut_{k:02d}', (RIM_AFT - 0.05, 44.0 * cy, 44.0 * sy), (XS + 0.35, 44.0 * cy, 44.0 * sy), st['R_m'], fr, M_FRAME, 10))
    SKF.append(tube(f'VAR_DWS_SK_Rib_{k:02d}', (XS + 0.35, SK['r'][0] * cy, SK['r'][0] * sy), (XS + 0.35, SK['r'][1] * cy, SK['r'][1] * sy), 0.08, fr, M_FRAME, 8))
for o in SKF:
    own(o, 'skirt_frame', 'Brow skirt support (screening size): hoops, radial ribs and struts to the Brow rim girder aft face'); key_vis(o, AFTER_ALL)
report['added'] += [o.name for o in SKF]
for o in FRAME_OBJS:
    own(o, 'stern_frame', 'Stern Brow support (screening size): hoops, spokes, hub ring, posts to the Crown hub aft face'); key_vis(o, AFTER_ALL)
report['added'] += [o.name for o in FRAME_OBJS]

# engine cowl armour rings (fixed, aft of the L4 aft face) and Crown aft-face armour
cw = sub('VAR_DWS_COWL_ARMOUR')
cowl = GEO['cowl']; t_arm = cowl['thickness_m']
COWL_OBJS = []
crown_face_x = -191.30            # a facing on the DFC shield aft face (x -191.27); the fuel feed passes through
for e in engines:
    for (xp, r0, r1, nm, nplates) in ((cowl['x'], cowl['r_in'], cowl['r_out'], 'COWL', 16), (crown_face_x, 2.15, cowl['r_in'], 'CROWNFACE', 8)):
        cy, cz = V.axis_at(e, xp)
        ax = Vector(e['axis']).normalized()
        for k in range(nplates):
            a0, a1 = 360.0 * k / nplates + 0.6, 360.0 * (k + 1) / nplates - 0.6
            n = 8; vs = []; fs = []
            for i in range(n + 1):
                a = math.radians(a0 + (a1 - a0) * i / n)
                for rr in (r0, r1):
                    for dz in (0.0, -t_arm):
                        vs.append((dz, rr * math.cos(a), rr * math.sin(a)))
            for i in range(n):
                b = 4 * i
                fs += [(b, b + 4, b + 6, b + 2), (b + 1, b + 3, b + 7, b + 5), (b, b + 1, b + 5, b + 4), (b + 2, b + 6, b + 7, b + 3)]
            fs += [(0, 2, 3, 1), (4 * n, 4 * n + 1, 4 * n + 3, 4 * n + 2)]
            o = mesh_obj(f'VAR_DWS_{e["engine"]}_{nm}_{k:02d}', vs, fs, M_ARM, cw)
            M = Matrix.Translation((xp, cy, cz)) @ (ax.to_track_quat('X', 'Z').to_matrix().to_4x4())
            o.matrix_world = M
            own(o, 'cowl_armour' if nm == 'COWL' else 'crown_face_armour',
                f'{t_arm * 1000:.0f} mm C/C plate, bolted to a fixed ring ({nm}); the exhaust bore stays open (CANDIDATE)')
            key_vis(o, AFTER_ALL); COWL_OBJS.append(o)
# cowl lips: bumper-grade rings from the engine envelope to lip_r on each cowl ring (close the port margin)
for e in engines:
    cy, cz = V.axis_at(e, cowl['x'] - 0.05); ax = Vector(e['axis']).normalized()
    vs, fs = [], []
    n = 96
    for i in range(n):
        an = 2 * math.pi * i / n
        vs += [(0.0, cowl['r_out'] * math.cos(an), cowl['r_out'] * math.sin(an)), (0.0, cowl['lip_r'] * math.cos(an), cowl['lip_r'] * math.sin(an))]
    for i in range(n):
        j = (i + 1) % n
        fs.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    o = mesh_obj(f'VAR_DWS_{e["engine"]}_COWL_LIP', vs, fs, M_SEG, cw)
    sol = o.modifiers.new('thickness', 'SOLIDIFY'); sol.thickness = 0.04; sol.offset = 0.0
    o.matrix_world = Matrix.Translation((cowl['x'] - 0.05, cy, cz)) @ (ax.to_track_quat('X', 'Z').to_matrix().to_4x4())
    own(o, 'cowl_lip', f'bumper-grade lip r {cowl["r_out"]:.2f}-{cowl["lip_r"]:.2f} m: closes the port margin between the cowl armour and the '
        'Stern Brow port; leaves aft with the engine (CANDIDATE)')
    key_vis(o, AFTER_ALL); COWL_OBJS.append(o)
report['added'] += [o.name for o in COWL_OBJS]

# Strike Net tiles
sn = sub('VAR_DWS_STRIKE_NET')
TILES = []
for t in GEO['strike_net']:
    vs = [(-0.02, -0.25, -0.25), (-0.02, 0.25, -0.25), (-0.02, 0.25, 0.25), (-0.02, -0.25, 0.25),
          (0.02, -0.25, -0.25), (0.02, 0.25, -0.25), (0.02, 0.25, 0.25), (0.02, -0.25, 0.25)]
    fs = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    o = mesh_obj(f'VAR_DWS_{t["id"]}', vs, fs, M_TILE, sn)
    o.location = t['p']; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(t['n']).to_track_quat('X', 'Z')
    own(o, 'strike_net_tile', f'{t["face"]}: PVDF and impact-plasma tile, measures rate and location, never warns (L06)')
    key_vis(o, AFTER_ALL); TILES.append(o)

# ---------- clearances of every new part against the built ship (frame AFTER: all stowed) -----------------------------------------------
def world_bvh(names):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for inst in dg.object_instances:
        o = inst.object
        if o.type != 'MESH':
            continue
        src = inst.instance_object if inst.is_instance else o
        base_ = src.original if src else o.original
        nm = base_.name if inst.is_instance else o.original.name
        if nm not in names and o.original.name not in names:
            continue
        me = o.to_mesh(); M = inst.matrix_world.copy()
        vs = [M @ v.co for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons]
        o.to_mesh_clear()
        if vs and fs:
            lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
            hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
            out.append((o.original.name, BVHTree.FromPolygons(vs, fs), lo, hi))
    return out


def clearance(new_objs, frame, skip, label):
    scene.frame_set(frame)
    vis = {o.name for o in OB if o.type in ('MESH', 'EMPTY') and not o.hide_viewport and not o.name.startswith('VAR_DWS_SB_')
           and not o.name.startswith(skip) and not o.name.startswith('VAR_DWS_SN_') and '_FX_' not in o.name and not o.name.startswith(('Field_Zone', 'HUMAN_'))}
    vis -= {o.name for o in new_objs}
    trees = world_bvh(vis)
    rows = []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in new_objs:
        me = o.evaluated_get(dg).to_mesh(); M = o.matrix_world
        pts = [M @ v.co for v in me.vertices]; o.evaluated_get(dg).to_mesh_clear()
        if 'p0' in o:                                   # members: sample the tube surface every 0.5 m, ignoring 1 m at each end (joints)
            p0, p1 = Vector(o['p0']), Vector(o['p1']); d = p1 - p0; L = d.length; u = d.normalized()
            e1 = u.orthogonal().normalized(); e2 = u.cross(e1); pts = []
            j = o.get('joint_m', 1.0); t = j
            while t <= L - j + 1e-9:
                for k in range(8):
                    an = 2 * math.pi * k / 8
                    pts.append(p0 + u * t + o['r'] * (math.cos(an) * e1 + math.sin(an) * e2))
                t += 0.5
            if not pts:
                continue
        lo = Vector((min(v.x for v in pts), min(v.y for v in pts), min(v.z for v in pts))) - Vector((3, 3, 3))
        hi = Vector((max(v.x for v in pts), max(v.y for v in pts), max(v.z for v in pts))) + Vector((3, 3, 3))
        best = (1e9, None, None)
        for name, t, a_, b_ in trees:
            if a_.x > hi.x or b_.x < lo.x or a_.y > hi.y or b_.y < lo.y or a_.z > hi.z or b_.z < lo.z:
                continue
            for p in pts:
                h = t.find_nearest(p, 3.0)
                if h[0] is not None and h[3] < best[0]:
                    best = (h[3], name, p)
        rows.append(dict(part=o.name, kind=o.get('kind'), min_clearance_m=round(best[0], 3) if best[1] else None, nearest=best[1],
                         at=None if best[2] is None else [round(best[2].x, 2), round(best[2].y, 2), round(best[2].z, 2)]))
    return rows


CL = {}
CL['stern_segments'] = clearance(SEG_OBJS, AFTER, ('VAR_DWS_CT', 'VAR_DWS_CL_Hub'), 'segments')
CL['stern_frame'] = clearance([o for o in FRAME_OBJS if 'Post' not in o.name and 'Spoke' not in o.name][::4] +
                              [o for o in FRAME_OBJS if 'Post' in o.name or 'Spoke' in o.name], AFTER, ('XXX',), 'frame')
CL['cowl_armour'] = clearance(COWL_OBJS, AFTER, ('XXX',), 'cowl')
CL['brow_skirt'] = clearance(SKIRT_OBJS[::3], AFTER, ('VAR_DWS_SK_',), 'skirt')
CL['skirt_frame'] = clearance([o for o in SKF if 'Strut' in o.name], AFTER, ('VAR_DWS_SK_',), 'skirt_frame')
print('WF_CLEAR', {k: min((r['min_clearance_m'] for r in v if r['min_clearance_m'] is not None), default=None) for k, v in CL.items()})
for k, v in CL.items():
    for r in sorted((r for r in v if r['min_clearance_m'] is not None), key=lambda r: r['min_clearance_m'])[:5]:
        print('WF_CL', k, r)

# ---------- overlays: directions, streaks, uncovered zones, plumes, fiction --------------------------------------------------------
ov = sub('VAR_DWS_OVERLAY'); fic = sub('VAR_DWS_FICTION'); pl = sub('VAR_DWS_PLUMES')


def arrow(name, m, length, coll, shaft=2.4, head=7.0, head_len=18.0):
    vs, fs = cyl(shaft, shaft, 0.0, length - head_len, 16)
    vs2, fs2 = cyl(head, 0.01, length - head_len, length, 16)
    return mesh_obj(name, vs + vs2, fs + [tuple(i + len(vs) for i in f) for f in fs2], m, coll)


# world-fixed: velocity +X (yellow), drawn ahead of the leading end; thrust arrow placed per state
vel = arrow('VAR_DWS_VELOCITY', M_VEL, 90.0, ov); look(vel, (215.0, 0, 70.0), (1, 0, 0)); own(vel, 'velocity')
thr = arrow('VAR_DWS_THRUST', M_THR, 70.0, ov); own(thr, 'thrust')
streaks = []
import random  # noqa: E402
rng = random.Random(5)
for k in range(70):
    r = 60.0 * math.sqrt(rng.random()); a = rng.random() * 2 * math.pi; x0 = 230 + rng.random() * 220
    o = tube(f'VAR_DWS_STREAK_{k:02d}', (x0, r * math.cos(a), r * math.sin(a)), (x0 + 14 + rng.random() * 18, r * math.cos(a), r * math.sin(a)),
             0.18, ov, M_DUST, 6)
    own(o, 'neutral_streak', 'neutral grain moving against the velocity (illustrative density, DUST-3)'); streaks.append(o)
side_streaks = []
for k in range(50):
    x = -190 + rng.random() * 380; z = -40 + rng.random() * 80; y0 = -(60 + rng.random() * 160)
    o = tube(f'VAR_DWS_SSTREAK_{k:02d}', (x, y0, z), (x, y0 - 14 - rng.random() * 14, z), 0.18, ov, M_DUST, 6)
    own(o, 'neutral_streak', 'flip: grains come across the side (illustrative)'); side_streaks.append(o)


def disc(name, centre, normal, r_out, r_in, coll, m, n=48):
    vs = []; fs = []
    for k in range(n):
        a = 2 * math.pi * k / n
        vs += [(r_in * math.cos(a), r_in * math.sin(a), 0.0), (r_out * math.cos(a), r_out * math.sin(a), 0.0)]
    for k in range(n):
        i, j = 2 * k, 2 * ((k + 1) % n)
        fs.append((i, j, j + 1, i + 1))
    o = mesh_obj(name, vs, fs, m, coll); look(o, centre, normal)
    return o


gap_brow = disc('VAR_DWS_GAP_BOW', (179.6, 0, 0), (1, 0, 0), 45.0, 2.0, ov, M_GAP); own(gap_brow, 'uncovered', 'GAP-BOW: bow first the Brow face beyond its 2 m stand-off')
gap_bores = []
for e in engines:
    cy, cz = V.axis_at(e, -200.3)
    o = disc(f'VAR_DWS_GAP_BORE_{e["engine"]}', (-200.3, cy, cz), (-1, 0, 0), cowl['r_in'], 0.0, ov, M_GAP)
    own(o, 'uncovered', 'exhaust bore: the jet path cannot carry armour; the injector ring and lattice ends lead (residual named)'); gap_bores.append(o)
gap_side = []
for k, (x0, x1) in enumerate(((-166.5, 6.0),)):
    vs = [(x0, -38.0, -1.0), (x1, -38.0, -1.0), (x1, -38.0, 1.0), (x0, -38.0, 1.0)]
    o = mesh_obj('VAR_DWS_GAP_SIDE', [(x0, -38.5, -37.0), (x1, -38.5, -37.0), (x1, -38.5, 37.0), (x0, -38.5, 37.0)], [(0, 1, 2, 3)], M_GAP, ov)
    own(o, 'uncovered', 'flip: radiator faces, hull side and shield edge lead for the 300 s turn'); gap_side.append(o)

PLM = {}
for mode, m in (('NARROW', M_PN), ('WIDE', M_PW)):
    p = D2['poses'][mode]
    for e in p['engines']:
        th = math.radians(p['theta_deg'])
        vs, fs = cyl(3.0, 3.0 + 140.0 * math.tan(th), 0.0, 140.0, 32, cap=False)
        o = mesh_obj(f'VAR_DWS_{e["engine"]}_PLUME_{mode}', vs, fs, m, pl); look(o, e['l4_centre'], e['exhaust_dir'])
        own(o, 'plume_display', 'DPA-2 display envelope; WIDE is the proposed FD-DPA-P mode, zero protection credit'); PLM[(e['engine'], mode)] = o


def dashed_ring(name, centre, normal, r, coll, n=36):
    c = Vector(centre); nrm = Vector(normal).normalized(); u = nrm.orthogonal().normalized(); w = nrm.cross(u)
    objs = []
    for k in range(0, n, 2):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p0 = c + r * (math.cos(a0) * u + math.sin(a0) * w); p1 = c + r * (math.cos(a1) * u + math.sin(a1) * w)
        objs.append(tube(f'{name}_{k:02d}', p0, p1, 0.5, coll, M_FIC, 6))
    return objs


def dashed_line(name, p0, p1, coll, n=12, r=0.5):
    p0, p1 = Vector(p0), Vector(p1); objs = []
    for k in range(0, n, 2):
        objs.append(tube(f'{name}_{k:02d}', p0.lerp(p1, k / n), p0.lerp(p1, (k + 1) / n), r, coll, M_FIC, 6))
    return objs


FIC = {}
FIC['L05'] = sum([dashed_ring(f'VAR_DWS_FIC_VEIL_{i}', (330.0 + 25 * i, 0, 0), (1, 0, 0), 55.0 + 4 * i, fic) for i in range(3)], [])
FIC['L08'] = sum([dashed_line(f'VAR_DWS_FIC_CROWN_{k}', (176.0, 43 * math.cos(math.radians(30 * k)), 43 * math.sin(math.radians(30 * k))),
                              (300.0, 20 * math.cos(math.radians(30 * k)), 20 * math.sin(math.radians(30 * k))), fic) for k in range(0, 12, 3)], [])
FIC['L10'] = sum([dashed_ring(f'VAR_DWS_FIC_FWDFIELD_{i}', (192.0 + 6 * i, 0, 0), (1, 0, 0), 7.0 - 1.5 * i, fic, 24) for i in range(4)], [])
FIC['L11'] = sum([dashed_ring(f'VAR_DWS_FIC_STERNFIELD_{i}', (-203.0 - 6 * i, 0, 0), (1, 0, 0), 7.0 - 1.5 * i, fic, 24) for i in range(4)], [])
FIC['L14'] = sum([dashed_ring(f'VAR_DWS_FIC_UMBRELLA_{i}', (-230.0 - 30 * i, 0, 0), (1, 0, 0), 48.0 + 20 * i, fic) for i in range(3)], [])
for k, objs in FIC.items():
    for o in objs:
        own(o, 'fiction', f'{k}: declared Fiction Delta, drawn dashed on request, zero protection credit')

# ---------- the body root: the ship turns, the velocity stays (DUST-3 rule 6) -------------------------------------------------------
body = bpy.data.objects.new('WF_DWS_BODY', None); scene.collection.objects.link(body); body.empty_display_size = 20
body['note'] = 'every ship object is parented here so the flip turns the ship while the velocity arrow stays +X in the world'
OVERLAY_NAMES = {o.name for c in (ov, fic) for o in c.objects}
for o in list(scene.objects):
    if o is body or o.parent is not None or o.name in OVERLAY_NAMES or o.type == 'CAMERA' or o.type == 'LIGHT':
        continue
    mw = o.matrix_world.copy(); o.parent = body; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_world = mw
# overlays that belong to the ship (gaps, plumes, fields) ride with it; streaks and the velocity arrow stay in the world
for o in gap_bores + gap_side + [gap_brow] + [x for k in ('L10', 'L11', 'L14', 'L08') for x in FIC[k]] + list(PLM.values()):
    mw = o.matrix_world.copy(); o.parent = body; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_world = mw

ATT_DEG = {'BOW_FIRST': 0.0, 'BROADSIDE': 90.0, 'ENGINE_FIRST': 180.0}
for f in ALL_FRAMES:
    for o in streaks + side_streaks + [vel, thr, gap_brow] + gap_bores + gap_side + list(PLM.values()):
        o.hide_render = True; o.hide_viewport = True; o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
    for objs in FIC.values():
        for o in objs:
            o.hide_render = True; o.hide_viewport = True; o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
    body.rotation_euler = (0, 0, 0); body.keyframe_insert('rotation_euler', frame=f)
    for t in TURRETS:
        pose_turret(t, 0.0, 180.0, 'CLOSED', f)
    pose_lance('STOWED', f)


def show(o, f):
    o.hide_render = False; o.hide_viewport = False; o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)


for s in ST:
    for f in (STATE_FRAMES[s['id']], STATE_FRAMES[s['id']] + FICTION_OFFSET):
        att = s['attitude'] if s['id'] != 'STOWED' else 'BOW_FIRST'
        rot = ATT_DEG[att] if s['id'] != 'FLIP' else 90.0
        body.rotation_euler = (0, 0, math.radians(rot)); body.keyframe_insert('rotation_euler', frame=f)
        mech = s['mechanisms']
        for t, tm in zip(TURRETS, mech['turrets']):
            pose_turret(t, tm['hinge_deg'], tm['polar_deg'], tm['lid'], f)
        pose_lance(mech['lance'], f)
        if s['id'] != 'STOWED':
            show(vel, f)
            for o in (streaks if att != 'BROADSIDE' else side_streaks):
                show(o, f)
        burning = [p != 'OFF' for p in mech['plumes']]
        if any(burning):
            show(thr, f)
            # thrust on the ship is along the bow: world +X bow first, world -X engine first
            if att == 'ENGINE_FIRST':
                look(thr, (-120.0, 0, 70.0), (-1, 0, 0))
            else:
                look(thr, (120.0, 0, 70.0), (1, 0, 0))
            thr.keyframe_insert('location', frame=f); thr.keyframe_insert('rotation_quaternion', frame=f)
        for e, p in zip(('N1', 'N2', 'N3', 'N4'), mech['plumes']):
            if p in ('NARROW', 'WIDE'):
                show(PLM[(e, p)], f)
        zones = {u['zone'] for u in s['uncovered']}
        if 'GAP-BOW' in zones:
            show(gap_brow, f)
        if 'ENGINE_BORES' in zones:
            for o in gap_bores:
                show(o, f)
        if 'FLIP_SIDE' in zones:
            for o in gap_side:
                show(o, f)
        if f >= FICTION_OFFSET:
            for fl in s['fiction']:
                for o in FIC.get(fl['layer'], []):
                    show(o, f)
for o in [body, vel, thr] + streaks + side_streaks + [gap_brow] + gap_bores + gap_side + list(PLM.values()) + sum(FIC.values(), []) + \
        [x for t in TURRETS for x in (t['arm'], t['head'], t['lid'])] + [x for x, _ in LST]:
    constant(o)
for s in ST:
    scene.timeline_markers.new(s['id'], frame=STATE_FRAMES[s['id']])
    scene.timeline_markers.new(s['id'] + '+FICTION', frame=STATE_FRAMES[s['id']] + FICTION_OFFSET)
scene.timeline_markers.new('BEFORE', frame=BEFORE); scene.timeline_markers.new('AFTER', frame=AFTER)

# ---------- cameras -------------------------------------------------------------------------------------------------------------
cams = sub('VAR_DWS_CAMERAS')


def cam(name, loc, target, lens=35.0, ortho=None, clip=(0.5, 4000.0), parent=None):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start, cd.clip_end = clip
    if ortho:
        cd.type = 'ORTHO'; cd.ortho_scale = ortho
    o = bpy.data.objects.new(name, cd); cams.objects.link(o); o.location = loc
    d = Vector(target) - Vector(loc); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('-Z', 'Y' if abs(d.normalized().z) > 0.99 else 'Z')
    return o


C = dict(SIDE=cam('CAM_DWS_SIDE', (-5, -460, 0), (-5, 0, 0), ortho=420, clip=(1, 3000)),
         THREEQ_AFT=cam('CAM_DWS_3Q_AFT', (-330, -170, 120), (-150, 0, 0), lens=32),
         STERN=cam('CAM_DWS_STERN', (-285, -55, 40), (-190, 0, 0), lens=30),
         SECTION=cam('CAM_DWS_SECTION', (-188, -300, 0), (-188, 0, 0), ortho=95, clip=(300.0, 700.0)),
         BROW=cam('CAM_DWS_BROW', (215, -95, 70), (168, 0, 0), lens=30),
         STATE=cam('CAM_DWS_STATE', (520, -330, 210), (40, 0, 0), lens=30, clip=(1, 5000)))
C['SECTION']['note'] = 'cutaway: the orthographic camera clips everything nearer than the ship axis (clip start 300 m from a camera 300 m off the axis)'
scene.camera = C['THREEQ_AFT']; scene.frame_start, scene.frame_end = 1, max(ALL_FRAMES); scene.frame_set(AFTER)
scene['dws_frames'] = ('1 BEFORE | 2 AFTER at rest | ' + ' | '.join(f'{v} {k}' for k, v in STATE_FRAMES.items()) +
                       ' | +100: the same states with the fiction overlay (dashed, zero credit)')
(HERE / 'results' / 'clearances.json').write_text(json.dumps(dict(report=dict(hidden=sorted(set(report['hidden'])), added=len(report['added'])),
    clearances=CL, note='BVH distance from each new part to the nearest visible built mesh within 3 m at frame 2 (all stowed). Members ignore '
    '1 m at each end (designed joints). Segments skip the #57 members (they sit forward of the plane by design). None = nothing within 3 m.'),
    indent=1))
print('WF_PARTS', len(report['added']), 'hidden', len(set(report['hidden'])))
if not ARGS.no_save:
    ARGS.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(ARGS.out), compress=True)
    print('WF_SAVED', ARGS.out)
