"""#57: REVIEW_HCB.blend, the habitat-district and Crown thrust-transfer candidate on the released ship. Variant, not canon.

    /snap/bin/blender -b --factory-startup --python lab/variants/habitat-crown-bracing/make_review.py -- --out runs/hcb/REVIEW_HCB.blend   (~3 min)

The released vehicle is opened and made local. Nothing production is deleted: replaced parts are hidden from frame 10 and kept-but-edited
meshes are shown as VAR copies. The timeline is the comparison, nothing to run:

    frame 1   BEFORE  the released ship (production, unchanged)
    frame 10  AFTER   habitat district opened + Crown thrust girder and A-frames at the released Crown station
    frame 20  AFTER   the same with the Crown moved aft by the shift case named in results/hcb.json review.shift_m (an envelope decision)

Cameras CAM_HCB_SIDE, CAM_HCB_3Q, CAM_HCB_BAY and CAM_HCB_AFT frame the same views in every frame. Clearances of every new part against the
built ship are measured here (BVH) and written to results/clearances.json."""
import argparse
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
a = argparse.ArgumentParser()
a.add_argument('--out', type=Path, default=ROOT / 'runs' / 'hcb' / 'REVIEW_HCB.blend')
a.add_argument('--no-save', action='store_true')
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
RES = json.loads((HERE / 'results' / 'hcb.json').read_text())
P = RES['params']; HAB = RES['habitat']
SHIFT = RES.get('review', {}).get('shift_m', RES['params'].get('review_shift_m', 2.0))
C0 = next(r for r in RES['crown'] if r['design'] == 'C' and r['dx'] == 0.0)
CS = next(r for r in RES['crown'] if r['design'] == 'C' and r['dx'] == SHIFT)
BEFORE, AFTER0, AFTERS = 1, 10, 20
LAB = 'lab.habitat-crown-bracing'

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

root = bpy.data.collections.new('VAR_HCB'); scene.collection.children.link(root); root.color_tag = 'COLOR_07'
root['wf_owner'] = LAB; root['variant'] = RES['variant']; root['status'] = RES['status']; root['inputs_hash'] = RES['inputs_hash']


def sub(name):
    c = bpy.data.collections.new(name); root.children.link(c); c.color_tag = 'COLOR_07'; c['wf_owner'] = LAB
    return c


def _fcurves(o):
    ad = o.animation_data
    if not ad or not ad.action:
        return []
    a = ad.action
    if hasattr(a, 'fcurves'):
        return list(a.fcurves)
    return [fc for L in a.layers for st in L.strips for cb in st.channelbags for fc in cb.fcurves]   # Blender 5 slotted actions


def key_vis(o, on_frames):
    for f in (BEFORE, AFTER0, AFTERS):
        on = f in on_frames
        o.hide_render = not on; o.hide_viewport = not on
        o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
    for fc in _fcurves(o):
        for k in fc.keyframe_points:
            k.interpolation = 'CONSTANT'


def mat(name, rgb, base=None):
    if base and base in bpy.data.materials:
        m = bpy.data.materials[base].copy(); m.name = name
    else:
        m = bpy.data.materials.new(name); m.use_nodes = False
    m.diffuse_color = (*rgb, 1.0)
    return m


M_NEW = mat('VAR_HCB_Structure', (0.86, 0.22, 0.62))      # candidate members in review pink, so the change reads at a glance
M_TAB = mat('VAR_HCB_MovedTab', (0.95, 0.62, 0.85))
M_NODE = mat('VAR_HCB_NodeFitting', (0.22, 0.22, 0.23))
M_TAB = next((o.active_material for o in OB if o.name.startswith('Arch_LOW_Tab') and o.active_material), None)


def tube(name, p0, p1, r, coll, m=M_NEW, seg=20):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=L)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    o.location = (p0 + p1) / 2; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    me.materials.append(m); o['wf_owner'] = LAB; o['hcb_p0'] = list(p0); o['hcb_p1'] = list(p1)
    return o


def ball(name, p, r, coll, m=M_NODE):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.location = p; me.materials.append(m); o['wf_owner'] = LAB
    return o


def copy_without(src, segments, name, coll, shift=0.0):
    """A copy of src's evaluated world mesh with every face whose vertices all lie inside one of the (p0, p1, r) tubes removed."""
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
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); coll.objects.link(o); o.location.x -= shift; o['wf_owner'] = LAB
    return o, len(gone)


report = dict(hidden=[], added=[], removed_faces={})

# ---------- HD: habitat district ---------------------------------------------------------------------------------------------------
hd = sub('VAR_HCB_HABITAT')
dx_tab = HAB['tabs_after']['x'][0] - HAB['tabs_before']['x'][0]
for o in [o for o in OB if o.name.startswith('Arch_LOW_Tab_')]:
    key_vis(o, {BEFORE}); report['hidden'].append(o.name)
    c = o.copy(); c.data = o.data.copy(); c.name = 'VAR_HD_' + o.name; hd.objects.link(c)
    c.matrix_world = o.matrix_world.copy(); c.location.x += dx_tab
    for slot in c.material_slots:
        slot.link = 'OBJECT'; slot.material = M_TAB
    key_vis(c, {AFTER0, AFTERS}); report['added'].append(c.name)
collar = OB['Arch_collar_14']
legs = [(l['old_foot'], l['head'], l['r']) for l in HAB['legs']]
kept, nf = copy_without(collar, legs, 'VAR_HD_Arch_collar_14_kept', hd)
report['removed_faces']['Arch_collar_14'] = nf
key_vis(collar, {BEFORE}); key_vis(kept, {AFTER0, AFTERS}); report['hidden'].append(collar.name)
for i, l in enumerate(HAB['legs']):
    t = tube(f'VAR_HD_Collar_Leg_{i:02}', l['new_foot'], l['head'], l['r'], hd, m=M_NEW)
    key_vis(t, {AFTER0, AFTERS}); report['added'].append(t.name)
    b = ball(f'VAR_HD_Leg_Foot_{i:02}', l['new_foot'], l['r'] * 1.35, hd); key_vis(b, {AFTER0, AFTERS})

# ---------- CT: Crown thrust transfer ----------------------------------------------------------------------------------------------
cl = OB['CL_STRUCTURE_structure']
prod_seg = []
sys.path[:0] = [str(HERE), str(ROOT / 'src' / 'wayfarer'), str(ROOT / 'src')]
import variant as V  # noqa: E402
import vertex_cluster as vc  # noqa: E402
s0 = V.load_spec()
for p in vc.frame(s0):
    n = p['name']
    if ('_Thrust_Strut_' in n or 'Flank_Tie' in n or n.startswith('CL_Hub_Thrust')) and 'points' in p:
        prod_seg.append((p['points'][0], p['points'][-1], p['radius']))
ctk = sub('VAR_HCB_CROWN_KEPT')
kept0, nf = copy_without(cl, prod_seg, 'VAR_CT_Cluster_kept', ctk); report['removed_faces']['CL_STRUCTURE_structure'] = nf
keptS, _ = copy_without(cl, prod_seg, f'VAR_CT_Cluster_kept_shift{SHIFT:g}', ctk, shift=SHIFT)
key_vis(cl, {BEFORE}); key_vis(kept0, {AFTER0}); key_vis(keptS, {AFTERS}); report['hidden'].append(cl.name)
# the whole cluster instance (engines, hub, services) moves aft in the shifted frame
inst = OB['Assembly_PROPULSION_CLUSTER']
for f, x in ((BEFORE, 0.0), (AFTER0, 0.0), (AFTERS, -SHIFT)):
    inst.location.x = x; inst.keyframe_insert('location', index=0, frame=f)
for fc in _fcurves(inst):
    for k in fc.keyframe_points:
        k.interpolation = 'CONSTANT'
# hub thrust struts (fixed thrust ring to the moved hub) redrawn per frame
for tag, row, frame in (('0', C0, AFTER0), (f'S{SHIFT:g}', CS, AFTERS)):
    coll = sub(f'VAR_HCB_CROWN_{tag}')
    s = V.shifted(s0, row['dx'])
    for p in vc.frame(s):
        if p['name'].startswith('CL_Hub_Thrust') and 'points' in p:
            o = tube(f"VAR_CT_{tag}_{p['name']}", p['points'][0], p['points'][-1], p['radius'], coll, m=cl.active_material or M_NODE); key_vis(o, {frame})
    for m in row['members']:
        o = tube(f"{m['name']}_{tag}", m['p0'], m['p1'], m['r'], coll); key_vis(o, {frame}); report['added'].append(o.name)
    ends = {}
    for m in row['members']:
        for q in (m['p0'], m['p1']):
            ends[tuple(round(v, 2) for v in q)] = max(ends.get(tuple(round(v, 2) for v in q), 0.0), m['r'])
    for i, (q, r) in enumerate(ends.items()):
        o = ball(f'VAR_CT_{tag}_Node_{i:03}', q, r * 1.45, coll); key_vis(o, {frame})
print('WF_REVIEW_PARTS', len(report['added']), 'hidden', len(report['hidden']), report['removed_faces'])

# ---------- clearances of every new part against the built ship (frame-wise) --------------------------------------------------------
def world_bvh(objs):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for inst_ in dg.object_instances:
        o = inst_.object
        if o.type != 'MESH':
            continue
        src = inst_.instance_object if inst_.is_instance else o
        base = src.original if src else o.original
        if base.name not in objs:
            continue
        me = o.to_mesh(); M = inst_.matrix_world.copy()
        vs = [M @ v.co for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons]
        o.to_mesh_clear()
        if vs and fs:
            lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))); hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
            out.append((base.name, BVHTree.FromPolygons(vs, fs), lo, hi))
    return out


def clearance(new_objs, frame, skip_prefix, end_zone=1.2):
    """Nearest visible built mesh within 3 m of each new part. For a member the 'span' value ignores its end fittings
    (end_zone metres from either end, where a joint is designed); 'ends' is the closest approach at the fittings, with its location."""
    scene.frame_set(frame)
    vis = {o.name for o in OB if o.type == 'MESH' and not o.hide_viewport and not o.name.startswith(skip_prefix)}
    trees = world_bvh(vis)
    rows = []
    for o in new_objs:
        me = o.data; M = o.matrix_world
        pts = [M @ v.co for v in me.vertices]
        if 'hcb_p0' in o:
            a, b = Vector(o['hcb_p0']), Vector(o['hcb_p1']); ab = b - a
            span = [p for p in pts if end_zone < (p - a).dot(ab) / ab.length < ab.length - end_zone]
        else:
            span = pts
        lo = Vector((min(v.x for v in pts), min(v.y for v in pts), min(v.z for v in pts))) - Vector((3, 3, 3))
        hi = Vector((max(v.x for v in pts), max(v.y for v in pts), max(v.z for v in pts))) + Vector((3, 3, 3))
        best = {'span': (1e9, None, None), 'all': (1e9, None, None)}
        span_ids = {id(p) for p in span}
        for name, t, a_, b_ in trees:
            if a_.x > hi.x or b_.x < lo.x or a_.y > hi.y or b_.y < lo.y or a_.z > hi.z or b_.z < lo.z:
                continue
            for p in pts:
                hit = t.find_nearest(p, 3.0)
                if hit[0] is None:
                    continue
                if hit[3] < best['all'][0]:
                    best['all'] = (hit[3], name, p)
                if id(p) in span_ids and hit[3] < best['span'][0]:
                    best['span'] = (hit[3], name, p)
        def loc(p):
            return None if p is None else dict(x=round(p.x, 2), r=round(math.hypot(p.y, p.z), 2), az=round(math.degrees(math.atan2(p.z, p.y)) % 360, 1))
        rows.append(dict(part=o.name,
                         min_clearance_m=round(best['span'][0], 3) if best['span'][1] else None, nearest=best['span'][1], at=loc(best['span'][2]),
                         ends_clearance_m=round(best['all'][0], 3) if best['all'][1] else None, ends_nearest=best['all'][1], ends_at=loc(best['all'][2])))
    return rows


cl_rows = {}
hab_new = [o for o in hd.objects if o.name.startswith(('VAR_HD_Arch_LOW', 'VAR_HD_Collar_Leg'))]
cl_rows['habitat'] = clearance(hab_new, AFTER0, ('VAR_HD_', 'VAR_CT_', 'Arch_collar_14', 'Arch_Node_Fittings'))
for tag, frame in (('0', AFTER0), (f'S{SHIFT:g}', AFTERS)):
    objs = [o for o in bpy.data.collections[f'VAR_HCB_CROWN_{tag}'].objects if '_Node_' not in o.name]
    cl_rows[f'crown_{tag}'] = clearance(objs, frame, ('VAR_CT_', 'CL_STRUCTURE', 'Thrust_Node', 'Thrust_Ring', 'Ring_Web', 'Arch_trans', 'Arch_Node', 'Arch_ring', 'Hub_Web', 'Central_Thrust'))
(HERE / 'results' / 'clearances.json').write_text(json.dumps(dict(report=report, clearances=cl_rows,
    note='BVH distance from each new part\'s surface vertices to the nearest visible built mesh within 3 m: min_clearance_m along the member span (1.2 m end fittings excluded), ends_* including the fittings; members ending on the thrust ring, '
         'cradles and collar nodes skip those parts (their contact is the designed joint). None = nothing within 3 m.'), indent=1))
print('WF_CLEAR', {k: min((r['min_clearance_m'] for r in v if r['min_clearance_m'] is not None), default=None) for k, v in cl_rows.items()})
for k, v in cl_rows.items():
    for r in sorted((r for r in v if r['min_clearance_m'] is not None), key=lambda r: r['min_clearance_m'])[:6]:
        print('WF_CL', k, r)

# ---------- cameras -------------------------------------------------------------------------------------------------------------
def cam(name, loc, target, lens=35.0, ortho=None):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 3000
    if ortho:
        cd.type = 'ORTHO'; cd.ortho_scale = ortho
    o = bpy.data.objects.new(name, cd); root.objects.link(o); o.location = loc
    d = Vector(target) - Vector(loc); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('-Z', 'Z')
    return o


cams = dict(SIDE=cam('CAM_HCB_SIDE', (-5, -420, 0), (-5, 0, 0), ortho=410),
            THREEQ=cam('CAM_HCB_3Q', (-310, -260, 190), (-20, 0, 0), lens=40),
            BAY=cam('CAM_HCB_BAY', (40, -95, 48), (67, 0, 8), lens=30),
            AFT=cam('CAM_HCB_AFT', (-215, -62, 44), (-172, 0, 0), lens=30))
scene.camera = cams['THREEQ']; scene.frame_start, scene.frame_end = 1, 20; scene.frame_set(AFTER0)
scene['hcb_frames'] = 'frame 1 BEFORE (released) | frame 10 AFTER at the released Crown station | frame 20 AFTER with the Crown %.1f m aft' % SHIFT
if not a.no_save:
    a.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out), compress=True)
    print('WF_SAVED', a.out)
