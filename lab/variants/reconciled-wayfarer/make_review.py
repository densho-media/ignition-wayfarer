"""DUST-8 (issue #79): REVIEW_RWC.blend, the reconciled Wayfarer candidate on the released ship. Variant, not canon.

    /snap/bin/blender -b --factory-startup --python lab/variants/reconciled-wayfarer/make_review.py -- \
        --cand runs/brow-closure/FWD_CANDIDATE.blend --out runs/rwc/REVIEW_RWC.blend                          (~5 min)

Needs the built assets (src/wayfarer/build/build.py) and the #51 closure (lab/variants/brow-eye-closure/gen_closure.py). The #66 review
builder (lab/variants/whole-ship-dust-protection/make_review.py) runs first, in this process and unchanged, so every #51, #57 and #66 part
is exactly what those entries drew; its one side effect (it rewrites its own results/clearances.json) is undone byte for byte afterwards and
the comparison is recorded. This script then applies the reconciliation (results/reconciled.json, reconcile.py) in VAR_RWC collections:

    A3 collar-leg reroute (#57)           A6 Engine Armour inner edge r 5.0 m, band on the Crown-face facing (#78)
    A7 Stern Shield frame in C/SiC        A8 refractory Strike Net class on the stern and Engine Armour
    A9 EYE turret table (B3): F1 forward and latched in acceleration and coast, power loss stowed

The timeline is the review, nothing to run:

    frame 1          BEFORE: the released ship (production, unchanged)
    frame 2          AFTER: the reconciled candidate at rest
    frame 3          AFTER + PENDING: the same plus the owner-gated items (P1 foil shields, P2 injector guards, P3 LOW tab move ghost)
    frames 10-80     the eight protection states, reconciled (ship turned to its attitude, velocity +X in the world)
    frames 110-180   the same with the fiction overlay (dashed, zero credit)

Cameras: the #66 set (CAM_DWS_*) and CAM_RWC_ENGINE (Engine Armour close-up), CAM_RWC_COLLAR (collar legs at ring A), CAM_RWC_BOW_F1.
"""
import argparse
import json
import math
import runpy
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ARGS = argparse.ArgumentParser()
ARGS.add_argument('--cand', type=Path, default=ROOT / 'runs' / 'brow-closure' / 'FWD_CANDIDATE.blend')
ARGS.add_argument('--out', type=Path, default=ROOT / 'runs' / 'rwc' / 'REVIEW_RWC.blend')
ARGS.add_argument('--no-save', action='store_true')
ARGS = ARGS.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

DWS_DIR = ROOT / 'lab/variants/whole-ship-dust-protection'
DWS_CLEAR = DWS_DIR / 'results' / 'clearances.json'
RWC = json.loads((HERE / 'results' / 'reconciled.json').read_text())
HCB = json.loads((ROOT / 'lab/variants/habitat-crown-bracing/results/hcb.json').read_text())
DET = json.loads((ROOT / 'lab/studies/dust-protection-engine-thermal/results/det.json').read_text())
LAB = 'lab.reconciled-wayfarer'

# ---------- 1. the #66 review, unchanged, in this process ---------------------------------------------------------------------------
before_bytes = DWS_CLEAR.read_bytes()
sys.argv = [sys.argv[0], '--', '--no-save', '--cand', str(ARGS.cand)]
G = runpy.run_path(str(DWS_DIR / 'make_review.py'), run_name='__main__')
after_bytes = DWS_CLEAR.read_bytes()
DWS_CLEAR.write_bytes(before_bytes)                       # predecessor evidence stays read-only
reproduced = before_bytes == after_bytes
print('WF_RWC #66 review rebuilt; its clearances reproduced byte for byte:', reproduced)

OB, scene = G['OB'], G['scene']
key_vis, constant, own66, mesh_obj, tube, mat = G['key_vis'], G['constant'], G['own'], G['mesh_obj'], G['tube'], G['mat']
ALL_FRAMES, AFTER_ALL, BEFORE, AFTER = G['ALL_FRAMES'], G['AFTER_ALL'], G['BEFORE'], G['AFTER']
STATE_FRAMES, FOFF = G['STATE_FRAMES'], G['FICTION_OFFSET']
V, engines, cowl, body = G['V'], G['engines'], G['GEO']['cowl'], G['body']
PENDING = 3

root = bpy.data.collections.new('VAR_RWC'); scene.collection.children.link(root); root.color_tag = 'COLOR_07'
root['wf_owner'] = LAB; root['status'] = RWC['status']; root['inputs_hash'] = RWC['inputs_hash']
bpy.data.collections['VAR_DWS']['note'] = 'the #51, #57 and #66 candidate parts as those entries drew them (make_review.py of #66, unchanged)'


def sub(name):
    c = bpy.data.collections.new(name); root.children.link(c); c.color_tag = 'COLOR_07'; c['wf_owner'] = LAB
    return c


def own(o, kind, change, note=''):
    o['wf_owner'] = LAB; o['kind'] = kind; o['rwc_change'] = change
    o['wf_status'] = 'CANDIDATE (reconciled variant #79, not production)' if change.startswith('A') else 'PENDING owner decision (frame 3 only)'
    if note:
        o['note'] = note
    return o


def ride(objs):
    """parent to the ship body so the states turn them (frame 2: body at rest)"""
    scene.frame_set(AFTER)
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = body; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_world = mw


def key_pending(o):
    for f in ALL_FRAMES + [PENDING]:
        on = f == PENDING
        o.hide_render = not on; o.hide_viewport = not on
        o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
    constant(o)


M_LEG = mat('VAR_RWC_Collar_Leg', (0.86, 0.22, 0.62))
M_ARM = bpy.data.materials['VAR_DWS_Cowl_Armour']
M_CSIC = mat('VAR_RWC_CSiC_Frame', (0.42, 0.44, 0.47))                 # C/SiC: darker grey ceramic composite, no CFRP sheen
M_REFR = mat('VAR_RWC_Refractory_Sensor', (0.80, 0.55, 0.30))           # refractory acoustic/impact-plasma sensor class
M_PEND = mat('VAR_RWC_Pending', (0.98, 0.85, 0.20), alpha=0.55, emit=0.8)
report = dict(removed=[], added=[], restyled=[], rekeyed=[])

# ---------- A3: collar-leg reroute (#57, accepted H2 leg part) -------------------------------------------------------------------------
col = sub('VAR_RWC_COLLAR')
collar = OB['Arch_collar_14']
legs = [(l['old_foot'], l['head'], l['r']) for l in HCB['habitat']['legs']]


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
    return o, len(gone)


scene.frame_set(AFTER)
was_parent = collar.parent
kept, nf = copy_without(collar, legs, 'VAR_RWC_Arch_collar_14_kept', col)
own(kept, 'collar_kept', 'A3', f'#57: production collar:14 less the twelve ring-side legs ({nf} faces); chords and other legs unchanged')
key_vis(collar, {BEFORE}); key_vis(kept, AFTER_ALL); report['removed'].append(collar.name + ' (hidden from frame 2)')
LEGS = [kept]
for i, l in enumerate(HCB['habitat']['legs']):
    t = tube(f'VAR_RWC_Collar_Leg_{i:02}', l['new_foot'], l['head'], l['r'], col, M_LEG, 16)
    own(t, 'collar_leg', 'A3', f'Al-Li r {l["r"]:.3f} m, t {l["t"] * 1000:.0f} mm; foot on the x 55.51 node; collar:15-21 stiffened x1.10 '
        '(A4, not drawn: +0.08 m radius)'); key_vis(t, AFTER_ALL); LEGS.append(t); report['added'].append(t.name)
ride(LEGS)

# ---------- A6: Engine Armour inner edge to r 5.0 m; the band joins the Crown-face facing ----------------------------------------------
for o in [o for o in OB if o.name.startswith('VAR_DWS_N') and ('_COWL_' in o.name and '_LIP' not in o.name or '_CROWNFACE_' in o.name)]:
    report['removed'].append(o.name); bpy.data.objects.remove(o, do_unlink=True)
ea = sub('VAR_RWC_ENGINE_ARMOUR')
R_IN = DET['cowl_alt']['r_in_m']; T_ARM = cowl['thickness_m']; X_FACE = -191.30
ARMOUR = []


def plates(e, xp, r0, r1, nplates, tag, coll, m, t=T_ARM, dz0=0.0):
    out = []
    cy, cz = V.axis_at(e, xp); ax = Vector(e['axis']).normalized()
    for k in range(nplates):
        a0, a1 = 360.0 * k / nplates + 0.6, 360.0 * (k + 1) / nplates - 0.6
        n = 8; vs = []; fs = []
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            for rr in (r0, r1):
                for dz in (dz0, dz0 - t):
                    vs.append((dz, rr * math.cos(a), rr * math.sin(a)))
        for i in range(n):
            b = 4 * i
            fs += [(b, b + 4, b + 6, b + 2), (b + 1, b + 3, b + 7, b + 5), (b, b + 1, b + 5, b + 4), (b + 2, b + 6, b + 7, b + 3)]
        fs += [(0, 2, 3, 1), (4 * n, 4 * n + 1, 4 * n + 3, 4 * n + 2)]
        o = mesh_obj(f'VAR_RWC_{e["engine"]}_{tag}_{k:02d}', vs, fs, m, coll)
        o.matrix_world = Matrix.Translation((xp, cy, cz)) @ (ax.to_track_quat('X', 'Z').to_matrix().to_4x4())
        out.append(o)
    return out


for e in engines:
    for o in plates(e, cowl['x'], R_IN, cowl['r_out'], 16, 'ARMOUR', ea, M_ARM):
        own(o, 'engine_armour', 'A6', f'{T_ARM * 1000:.1f} mm C/C on the fixed cowl ring, inner edge r {R_IN:.1f} m (hottest band 2,225 K Track F, WIDE '
            'plume margin 18.6 deg); leaves aft with the engine'); ARMOUR.append(o)
    for o in plates(e, X_FACE, 2.15, R_IN, 10, 'FACING', ea, M_ARM):
        own(o, 'crown_face_armour', 'A6', f'Crown-face facing r 2.15-{R_IN:.1f} m: takes the band moved from the cowl, shaded from the column by the '
            'crown body; injector feeds pass through insulated cut-outs (detail stage)'); ARMOUR.append(o)
for o in ARMOUR:
    key_vis(o, AFTER_ALL); report['added'].append(o.name)
ride(ARMOUR)

# ---------- A7, A8: C/SiC stern frame, refractory stern and Engine Armour sensors -----------------------------------------------------
for o in G['FRAME_OBJS']:
    o.data.materials.clear(); o.data.materials.append(M_CSIC); o['material_class'] = 'C/SiC (#78 R1; CFRP not tenable at about 1,590 K)'
    o['rwc_change'] = 'A7'; report['restyled'].append(o.name)
moved = []
for o in G['TILES']:
    face = o.get('note', '')
    if 'Stern Brow' in face or 'engine cowl' in face:
        o.data = o.data.copy(); o.data.materials.clear(); o.data.materials.append(M_REFR)
        o['note'] = face.split(':')[0] + ': refractory impact sensor (acoustic emission, impact-plasma grid), rate and location only, never warns (A8)'
        o['rwc_change'] = 'A8'; report['restyled'].append(o.name)
        if 'engine cowl' in face:                          # tiles that sat on the removed r 4.35-5.0 m band move onto the plate
            scene.frame_set(AFTER)
            for e in engines:
                cy, cz = V.axis_at(e, cowl['x']); d = Vector((0, o.matrix_world.translation.y - cy, o.matrix_world.translation.z - cz))
                if d.length < 11.6 and d.length < R_IN + 0.3:
                    loc = o.matrix_world.translation.copy(); n = d.normalized()
                    loc.y, loc.z = cy + n.y * (R_IN + 0.5), cz + n.z * (R_IN + 0.5)
                    mw = o.matrix_world.copy(); mw.translation = loc; o.matrix_world = mw; moved.append(o.name)
print('WF_RWC tiles moved off the removed band:', len(moved))

# ---------- A9: EYE turret table (B3) -------------------------------------------------------------------------------------------
T = G['TURRETS']; pose = G['pose_turret']
for sid in ('ACCELERATION', 'COAST'):
    for f in (STATE_FRAMES[sid], STATE_FRAMES[sid] + FOFF):
        pose(T[0], 180.0, 0.0, 'CLOSED', f); report['rekeyed'].append(f'F1 FORWARD latched, lid closed @ {f}')
for f in (STATE_FRAMES['POWER_LOSS'], STATE_FRAMES['POWER_LOSS'] + FOFF):
    for t in T:
        pose(t, 0.0, 180.0, 'CLOSED', f)
    report['rekeyed'].append(f'all STOWED, lids closed @ {f}')
for t in T:
    for o in (t['arm'], t['head'], t['lid']):
        constant(o)

# ---------- pending (frame 3 only) -----------------------------------------------------------------------------------------------
pe = sub('VAR_RWC_PENDING')
PEND = []
for e in engines:
    for o in plates(e, cowl['x'], R_IN, cowl['r_out'], 8, 'FOIL', pe, M_PEND, t=0.012, dz0=0.08):
        own(o, 'pending_foil', 'P1', 'two-foil refractory shield between the Engine Armour and the L4 cryostat (+0.9 t for four engines); T1'); PEND.append(o)
    for o in plates(e, X_FACE, 1.95, 2.64, 6, 'INJGUARD', pe, M_PEND):
        own(o, 'pending_guard', 'P2', 'injector-ring guard (+1.37 t, removes 0.40 of the bore residual; twelve injector ports); T4'); PEND.append(o)
dx_tab = HCB['habitat']['tabs_after']['x'][0] - HCB['habitat']['tabs_before']['x'][0]
for o in [o for o in OB if o.name.startswith('Arch_LOW_Tab_')]:
    c = o.copy(); c.data = o.data.copy(); c.name = 'VAR_RWC_PENDING_' + o.name; pe.objects.link(c)
    c.matrix_world = o.matrix_world.copy(); c.location.x += dx_tab; c.animation_data_clear()
    for slot in c.material_slots:
        slot.link = 'OBJECT'; slot.material = M_PEND
    own(c, 'pending_tab', 'P3', f'LOW tab moved {dx_tab:.2f} m forward over the farm (430 m2 kept): only after the WSI thermal check (H2, G4)'); PEND.append(c)
for o in PEND:
    key_pending(o); report['added'].append(o.name)
ride([o for o in PEND if o.parent is None])

# ---------- clearances of the reconciled parts against the built ship (frame 2) ---------------------------------------------------
CL = dict(engine_armour=G['clearance'](ARMOUR, AFTER, ('VAR_RWC_N', 'VAR_DWS_N'), 'armour'),
          collar_legs=G['clearance'](LEGS[1:], AFTER, ('VAR_RWC_Arch',), 'legs'))
scene.frame_set(PENDING)
CL['pending'] = G['clearance']([o for o in PEND if 'FOIL' in o.name or 'INJGUARD' in o.name], PENDING, ('VAR_RWC_N',), 'pending')
summary = {k: min((r['min_clearance_m'] for r in v if r['min_clearance_m'] is not None), default=None) for k, v in CL.items()}
print('WF_RWC_CLEAR', summary)
for k, v in CL.items():
    for r in sorted((r for r in v if r['min_clearance_m'] is not None), key=lambda r: r['min_clearance_m'])[:4]:
        print('WF_RWC_CL', k, r)

# ---------- cameras, markers, scene notes ---------------------------------------------------------------------------------------
cams = bpy.data.collections['VAR_DWS_CAMERAS']
e1 = engines[0]; cy, cz = V.axis_at(e1, cowl['x'])
leg0 = HCB['habitat']['legs'][0]; head = Vector(leg0['head']); radial = Vector((0, head.y, head.z)).normalized()
NEW_CAMS = dict(ENGINE=G['cam']('CAM_RWC_ENGINE', (cowl['x'] - 30.0, cy + 14.0 * (1 if cy > 0 else -1), cz + 20.0), (cowl['x'] + 4.0, cy, cz), lens=30),
                COLLAR=G['cam']('CAM_RWC_COLLAR', tuple(Vector((46.0, 0, 0)) + radial * 52.0 + Vector((0, 0, 4))), (58.5, head.y * 0.45, head.z * 0.45), lens=28),
                BOW_F1=G['cam']('CAM_RWC_BOW_F1', (206.0, 66.0, 58.0), (173.0, 30.0, 30.0), lens=32))
scene.timeline_markers.new('AFTER+PENDING', frame=PENDING)
scene['rwc_frames'] = ('1 BEFORE (production) | 2 AFTER reconciled | 3 AFTER + PENDING (yellow, owner-gated) | 10-80 reconciled states | '
                       '+100 the same with the fiction overlay (dashed, zero credit)')
scene['rwc_changes'] = '; '.join(f"{a['id']} {a['what'][:70]}" for a in RWC['applied'])
scene.camera = OB['CAM_DWS_3Q_AFT']; scene.frame_set(AFTER)
(HERE / 'results' / 'clearances.json').write_text(json.dumps(dict(
    dws_review_reproduced=reproduced, report=dict(removed=len(report['removed']), added=len(report['added']), restyled=len(report['restyled']),
                                                  rekeyed=report['rekeyed'], tiles_moved=moved),
    summary=summary, clearances=CL,
    note='BVH distance from each reconciled part to the nearest visible built mesh within 3 m at frame 2 (pending parts at frame 3). Members ignore 1 m '
         'at each end (designed joints). None = nothing within 3 m. The #51, #57 and #66 parts keep the clearances their own entries recorded.'), indent=1))
print('WF_RWC parts: removed', len(report['removed']), 'added', len(report['added']), 'restyled', len(report['restyled']))
if not ARGS.no_save:
    ARGS.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(ARGS.out), compress=True)
    print('WF_SAVED', ARGS.out)
