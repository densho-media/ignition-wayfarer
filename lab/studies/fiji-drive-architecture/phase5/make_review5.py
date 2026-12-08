"""Build lab/studies/fiji-drive-architecture/REVIEW_FDA5_DISTRIBUTED_CROWN.blend: FDA Phase V, the refined Distributed Fiji Crown (Concept D,
treatment D2, owner-selected 2026-12-05) on the approved WSI-1.1 ship (opens showing it, nothing to run), and with --render its stills.
Work helper; nothing in src/ reads it. Production geometry is not touched: the approved ship is appended once, made local, and shown
through collection instances; engines and hub are engine5.py part lists drawn here.

  /snap/bin/blender -b --factory-startup --python lab/studies/fiji-drive-architecture/phase5/make_review5.py -- [--render DIR] [--samples N] [--only ...]

Scenes
- FDA5_D2_DISTRICT (opens first): WSI-1.1 without its Vertex cluster + the refined D2 district with the preferred blade root R3 (9 m shields,
  25 m sweep), the developed hub, the MRU rail extension and the garage.
- FDA5_ROOT_R1_SWEPT55, FDA5_ROOT_R2_PRESERVED, FDA5_ROOT_R3_REDUCED25: the three blade-root alternatives with the same camera and light
  (R1: 7 m shields and the Phase IV 55 m sweep; R2: 11 m shields, no sweep, 3,000 K guard tiles on the root; R3: 9 m shields, 25 m sweep).
  Pink triangles mark the HOT area removed by the sweep; orange plates mark R2 guard tiles.
- FDA5_ENGINE: one refined D2 engine at human scale; FDA5_ENGINE_CUTAWAY: a quadrant removed (burn, FT-13 curtain, lattice, seed rings,
  field-dump ring, crown and rim fins, injector ring, nozzle loops).
- FDA5_DISTRICT_CUTAWAY: the district with N2 withdrawn (as for a shipyard exchange) and the hub cut open (decks, charging banks, manifold
  halves, isolation blocks, headers, ring rail, boom, garage).
- FDA5_COMPARE_SHIPS: WSI-1.1 and D2/R3 side by side; WSI_1_1_APPROVED: the approved ship, unchanged (same cameras as the D2 scene).
Collections: WORK_FDA5_* (pink) hold the change; replaced production parts are not shown, never deleted.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
import mathutils

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
import engine5                     # noqa: E402
import vertex_engine as ve         # noqa: E402  (engine4 put src/wayfarer on the path)

A = argparse.ArgumentParser(); A.add_argument('--out', type=Path, default=TASK/'REVIEW_FDA5_DISTRIBUTED_CROWN.blend')
A.add_argument('--render', type=Path); A.add_argument('--samples', type=int, default=16); A.add_argument('--size', type=int, nargs=2, default=(1600, 900))
A.add_argument('--only', nargs='*')
A = A.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
J = json.loads((HERE/'results/fda5.json').read_text())
G = J['geometry']
J3 = json.loads((TASK/'phase3/results/fda3.json').read_text()); ST = J3['reference']['stations_prod']
SHIP_BLEND = ROOT/'assets/wayfarer/WF_WAYFARER_001.blend'
STATUS = ('PROTOTYPE Track F concept geometry (FDA Phase V Distributed Fiji Crown, D2, lab/studies/fiji-drive-architecture/phase5); owner-preferred '
          'fictional propulsion, not production, not canon')
OWNER = 'work.fiji_drive_architecture.phase5'
BLADE_PHI = (30.0, 150.0, 270.0); BLADE_R = (6.5, 37.0)
KEEP_CL = ('CL_STRUCTURE', 'CL_SERVICE', 'CL_INSTRUMENTATION', 'CL_HOT_THERMAL', 'CL_CRYOGENIC', 'CL_ELECTRICAL', 'CL_FUEL')
ROOTS = {'R1': dict(R=7.0, sweep=55.0, guard=0.0, scene='FDA5_ROOT_R1_SWEPT55'), 'R2': dict(R=11.0, sweep=0.0, guard=5068.0, scene='FDA5_ROOT_R2_PRESERVED'),
         'R3': dict(R=9.0, sweep=25.0, guard=0.0, scene='FDA5_ROOT_R3_REDUCED25')}

MATS = {}
EXTRA = {   # base colour, roughness, metallic, emission
    'plasma': ((1.0, 0.55, 0.92), 0.5, 0.0, 9.0), 'lattice': ((0.40, 0.24, 0.58), 0.28, 0.85, 0.0), 'hoop': ((0.24, 0.32, 0.46), 0.35, 0.8, 0.0),
    'rim': ((0.85, 0.36, 0.14), 0.5, 0.3, 0.5), 'jacket': ((0.46, 0.44, 0.40), 0.55, 0.6, 0.0), 'sweep': ((1.0, 0.45, 0.75), 0.5, 0.0, 0.3),
    'human': ((0.95, 0.75, 0.2), 0.6, 0.0, 0.4),
    'curtain': ((0.35, 0.65, 1.0), 0.3, 0.0, 1.2), 'deck': ((0.30, 0.31, 0.32), 0.7, 0.6, 0.0), 'rail': ((0.85, 0.70, 0.15), 0.45, 0.7, 0.0),
    'robot': ((0.95, 0.55, 0.10), 0.5, 0.2, 0.0), 'pickup': ((0.95, 0.25, 0.10), 0.5, 0.5, 0.2), 'guard': ((1.0, 0.30, 0.05), 0.5, 0.3, 1.5),
    'mru': ((0.85, 0.70, 0.15), 0.45, 0.7, 0.0),
}


def mat(key):
    if key in MATS:
        return MATS[key]
    rgb, rough, metal, emit = EXTRA.get(key) or ve.MATERIALS.get(key) or ve.MATERIALS['sensor']
    m = bpy.data.materials.new('FDA5_'+key); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb, 1); b.inputs['Emission Strength'].default_value = emit
    if key in ('sweep', 'curtain'):
        b.inputs['Alpha'].default_value = 0.2 if key == 'sweep' else 0.35
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    m.diffuse_color = (*rgb, 1); MATS[key] = m
    return m


def coll(name, parent, color=None):
    c = bpy.data.collections.new(name)
    if parent is not None:
        parent.children.link(c)
    if color:
        c.color_tag = color
    return c


def P(x, r, phi):
    return (x, r*math.cos(phi), r*math.sin(phi))


def mesh_of(p):
    if p['shape'] == 'revolve_arc':
        return ve._revolve(p['profile'], p.get('n', 32), p.get('closed', False), p['arc'])
    return ve.mesh_of(p)


def make_mesh(name, vs, fs, material, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.validate(); me.update()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    me.materials.append(mat(material))
    return me


def obj(name, me, c, props=None):
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    o['wf_status'] = STATUS; o['wf_owner'] = OWNER
    for k, v in (props or {}).items():
        o[k] = v
    return o


def draw_parts(parts, top, prefix, cut=None):
    """One object per (category, material) family, in one sub-collection per category; part names travel in wf_parts.
    cut: (y_sign, z_sign) quadrant removed (cutaway); the plasma column is kept whole."""
    groups = {}; fam = {}
    for p in parts:
        fam.setdefault((p['category'], p['material']), []).append(p)
    for (cat, m), ps in sorted(fam.items()):
        if cat not in groups:
            groups[cat] = coll(f'{prefix}_{cat}', top)
        vs, fs = [], []
        for p in ps:
            v, f = mesh_of(p)[:2]
            fs += [tuple(i+len(vs) for i in face) for face in f]; vs += [tuple(map(float, x)) for x in v]
        me = make_mesh(f'{prefix}_{cat}_{m}', vs, fs, m, smooth=p['shape'] != 'box')
        if cut and m != 'plasma':
            quadrant_cut(me, cut)
        o = obj(f'{prefix}_{cat}_{m}', me, groups[cat], dict(wf_category=cat, wf_material=m, wf_units=len(ps),
                                                         wf_parts=', '.join(x['name'] for x in ps)[:4000],
                                                         wf_note=' | '.join(sorted({x['note'] for x in ps}))[:4000]))
    return groups


def quadrant_cut(me, cut):
    ys, zs = cut
    bm = bmesh.new(); bm.from_mesh(me)
    for nrm in ((0, 1, 0), (0, 0, 1)):
        geom = bm.verts[:]+bm.edges[:]+bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=nrm)
    kill = [f for f in bm.faces if f.calc_center_median().y*ys > 1e-4 and f.calc_center_median().z*zs > 1e-4]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(me); bm.free()


def tri_plate(p0, p1, p2, t, phi):
    n = (0, -math.sin(phi)*t/2, math.cos(phi)*t/2)
    vs = [tuple(a+s*b for a, b in zip(p, n)) for s in (-1, 1) for p in (p0, p1, p2)]
    return vs, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]


def camera(name, c, loc, target, lens=35, ortho=None):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 8000; cd.clip_start = 0.3
    if ortho:
        cd.type = 'ORTHO'; cd.ortho_scale = ortho
    o = bpy.data.objects.new(name, cd); c.objects.link(o); o.location = loc
    o.rotation_euler = (mathutils.Vector(target)-mathutils.Vector(loc)).to_track_quat('-Z', 'Z').to_euler()
    return o


def world(scene, strength=0.3):
    w = bpy.data.worlds.new(f'{scene.name}_WORLD'); w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.012, 0.014, 0.02, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = strength
    scene.world = w


def setup(scene, samples, lights):
    scene.render.engine = 'CYCLES'; scene.cycles.samples = samples; scene.cycles.device = 'CPU'; scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = A.size; scene.render.film_transparent = False
    items = [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items]
    scene.view_settings.view_transform = 'AgX' if 'AgX' in items else 'Filmic'
    world(scene)
    for l in lights:
        scene.collection.objects.link(l)


def layer_hide(scene, c, hide=True):
    def walk(lc):
        if lc is None:
            return False
        if lc.collection == c:
            lc.exclude = hide
            return True
        return any(walk(ch) for ch in lc.children)
    for vl in scene.view_layers:
        vl.update()
        if not walk(vl.layer_collection):
            print('WARN layer_hide: not found', scene.name, c.name)


def append_approved():
    with bpy.data.libraries.load(str(SHIP_BLEND), link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c == 'GEN_WF_WAYFARER_001']
    gen = dst.collections[0]
    make_all_local()
    return gen


def make_all_local():
    for _ in range(6):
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


def base_without_cluster(gen):
    base = bpy.data.collections.new('FDA5_BASE_WSI_1_1_WITHOUT_CLUSTER'); base.color_tag = 'NONE'
    ship = [c for c in gen.children_recursive if c.name.split('.')[0] == '10_SHIP'][0]
    for grp in ship.children:
        for o in grp.objects:
            if o.instance_collection and o.instance_collection.name.split('.')[0] != 'WF_PROPULSION_CLUSTER':
                e = bpy.data.objects.new('BASE_'+o.name, None); e.instance_type = 'COLLECTION'; e.instance_collection = o.instance_collection
                e.matrix_world = o.matrix_world.copy(); base.objects.link(e)
    return base


def instance(coll_, name, loc, parent, mw=None):
    e = bpy.data.objects.new(name, None); e.instance_type = 'COLLECTION'; e.instance_collection = coll_
    if mw is not None:
        e.matrix_world = mw
    else:
        e.location = loc
    parent.objects.link(e)
    return e


def human(c, at, name='HUMAN_SCALE_1_8M'):
    """A 1.8 m standing figure proxy (capsule) for scale."""
    vs, fs = ve.tube_mesh([(at[0], at[1], at[2]), (at[0], at[1], at[2]+1.8)], 0.25, 12)
    return obj(name, make_mesh(name, vs, fs, 'human'), c, dict(fda_role='human scale 1.8 m'))




# ------------------------------------------------------------------------------------------------------------------------------------

def build_engine(lib, R, cut=None, tag=''):
    top = coll(f"WORK_FDA5_ENGINE_R{R:.0f}{'_CUTAWAY' if cut else ''}{tag}", lib, 'COLOR_06')
    draw_parts(engine5.d5_parts(engine5.with_shield(G, R)), top, f"E{R:.0f}{'C' if cut else ''}", cut)
    top['wf_status'] = STATUS; top['frame'] = 'engine frame: origin at the forward face, +X forward (production Vertex frame)'
    top['shield_outer_radius_m'] = R
    return top


def blade_plates(c, rid, r):
    """Pink: HOT area removed by the sweep. Orange: R2 guard tiles (both faces of each blade's aft strip)."""
    hx0 = ST['hot_x'][0]
    for b, ph in enumerate(BLADE_PHI):
        phi = math.radians(ph)
        if r['sweep'] > 0:
            vs, fs = tri_plate(P(hx0, BLADE_R[0], phi), P(hx0, BLADE_R[1], phi), P(hx0+r['sweep'], BLADE_R[1], phi), 0.6, phi)
            obj(f'{rid}_BLADE_SWEEP_{b+1}', make_mesh(f'{rid}_BLADE_SWEEP_{b+1}', vs, fs, 'sweep', False), c,
                dict(fda_role=f'HOT blade aft-outer sweep removed ({r["sweep"]:.0f} m)'))
        if r['guard'] > 0:
            L = r['guard']/3/2/(BLADE_R[1]-BLADE_R[0])
            for s in (-1, 1):
                n = (0, -math.sin(phi)*s*0.45, math.cos(phi)*s*0.45)
                quad = [P(hx0, BLADE_R[0], phi), P(hx0+L, BLADE_R[0], phi), P(hx0+L, BLADE_R[1], phi), P(hx0, BLADE_R[1], phi)]
                vs = [tuple(a+b for a, b in zip(p, n)) for p in quad]
                obj(f'{rid}_GUARD_TILES_{b+1}_{"AB"[s > 0]}', make_mesh(f'{rid}_GUARD_{b+1}_{s}', vs, [(0, 1, 2, 3)], 'guard', False), c,
                    dict(fda_role=f'R2 guard tiles, 3,000 K, {L:.1f} m x 30.5 m each face'))


def build_district(lib, eng, eng_mw, rid, hub):
    """Concept D in the ship frame: four engines at the production poses, the kept cluster parts, the hub, the blade-root treatment."""
    r = ROOTS[rid]
    top = coll(f'WORK_FDA5_D2_{rid}', lib, 'COLOR_06')
    engs = coll(f'WORK_FDA5_D2_{rid}_12_DRIVE_ENGINES', top, 'COLOR_01')
    for k, mw in enumerate(eng_mw):
        e = instance(eng, f'D2_{rid}_ENGINE_N{k+1}', None, engs, mw)
        e['fda_role'] = 'Distributed Fiji Crown engine (Vertex evolution: own fusion region, curtain, lattice, crown, nozzle)'; e['wf_status'] = STATUS
    kept = coll(f'WORK_FDA5_D2_{rid}_12_DRIVE_CLUSTER_KEPT', top, 'COLOR_01')
    for n in KEEP_CL:
        src = bpy.data.collections.get(n)
        if src:
            e = instance(src, f'D2_{rid}_{n}_KEPT', (0, 0, 0), kept); e['fda_role'] = f'production {n} kept'
    instance(hub, f'D2_{rid}_HUB', (0, 0, 0), top)
    therm = coll(f'WORK_FDA5_D2_{rid}_13_THERMAL_ROOT', top, 'COLOR_02')
    blade_plates(therm, rid, r)
    top['blade_root'] = rid; top['shield_outer_radius_m'] = r['R']; top['sweep_m'] = r['sweep']
    return top


def mru_extension(c, scene, az=90.0, x_from=-125.9, x_to=-168.2, step=1.5):
    """MRU rail extension along the built hull at the dorsal azimuth (between blades 1 and 2), found by ray cast; stand-off 0.6 m."""
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    phi = math.radians(az); pts = []; x = x_from
    while x >= x_to:
        o = mathutils.Vector((x, 60*math.cos(phi), 60*math.sin(phi))); d = mathutils.Vector((0, -math.cos(phi), -math.sin(phi)))
        hit, loc, *_ = scene.ray_cast(dg, o, d)
        rr = (loc.y**2+loc.z**2)**0.5 if hit else None
        if rr is not None and rr < 30:
            pts.append((x, rr+0.6))
        x -= step
    if not pts:
        print('WARN MRU ray cast found no hull; rail at r 6.4'); pts = [(x_from, 6.4), (x_to, 6.4)]
    # the rail is a smooth run: take the outer envelope of the hits (it bridges gaps) and end at the hub ring rail
    rs = [p[1] for p in pts]; r_run = max(rs)
    path = [P(x_from, r_run, phi), P(x_to, r_run, phi), P(-169.6, 7.4, phi)]
    for side in (-0.9, 0.9):
        off = mathutils.Vector((0, -math.sin(phi)*side, math.cos(phi)*side))
        vs, fs = ve.tube_mesh([tuple(mathutils.Vector(p)+off) for p in path], 0.12, 8)
        obj(f'MRU_RAIL_EXTENSION_{"LR"[side > 0]}', make_mesh(f'MRU_RAIL_EXT_{side}', vs, fs, 'mru'), c,
            dict(fda_role='MRU rail extension (WSI -92.7 to the hub garage, 42.5 m), stand-off from the built hull', hull_hits=len(pts),
                 rail_radius_m=r_run))
    n = 0; x = x_from
    while x > x_to:
        vs, fs = ve.tube_mesh([P(x, r_run-0.6, phi), P(x, r_run, phi)], 0.08, 6)
        obj(f'MRU_RAIL_STAND_{n:02}', make_mesh(f'MRU_STAND_{n}', vs, fs, 'structure'), c); n += 1; x -= 4.0
    vs, fs = ve.box_mesh(P(-150.0, r_run+0.7, phi), (3.2, 1.2, 1.8), az) if hasattr(ve, 'box_mesh') else ve.mesh_of(
        engine5._p('MRU', 'SERVICE', 'box', 'robot', '', center=P(-150.0, r_run+0.7, phi), size=(3.2, 1.2, 1.8), az=az))[:2]
    obj('MRU_ON_EXTENSION', make_mesh('MRU_ON_EXTENSION', vs, fs, 'robot', False), c, dict(fda_role='heavy MRU on the extension (proxy)'))
    return r_run


def main():
    for s in list(bpy.data.scenes)[1:]:
        bpy.data.scenes.remove(s)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    first = bpy.data.scenes[0]
    gen = append_approved()
    eng_mw = [bpy.data.objects[f'ENGINE_N{i}'].matrix_basis.copy() for i in (1, 2, 3, 4)]   # matrix_world is stale before a depsgraph update
    base = base_without_cluster(gen)
    lib = bpy.data.collections.new('WORK_FDA5_LIBRARY'); lib.use_fake_user = True; base.use_fake_user = True
    cams = bpy.data.collections.new('WORK_FDA5_CAMERAS'); cams.use_fake_user = True
    sun_d = bpy.data.lights.new('FDA5_SUN', 'SUN'); sun_d.energy = 4.0
    sun = bpy.data.objects.new('FDA5_SUN', sun_d); sun.rotation_euler = (math.radians(55), math.radians(-30), math.radians(40))
    fill_d = bpy.data.lights.new('FDA5_FILL', 'SUN'); fill_d.energy = 0.8
    fill = bpy.data.objects.new('FDA5_FILL', fill_d); fill.rotation_euler = (math.radians(-60), math.radians(150), math.radians(-20))
    L = (sun, fill)
    eng = {rid: build_engine(lib, r['R']) for rid, r in ROOTS.items()}
    cut = build_engine(lib, 9.0, cut=(-1, 1))
    hub = coll('WORK_FDA5_HUB', lib, 'COLOR_06'); draw_parts(engine5.hub5_parts(G, hot_x0=ST['hot_x'][0]), hub, 'HUB5')
    hubcut = coll('WORK_FDA5_HUB_CUTAWAY', lib, 'COLOR_06'); draw_parts(engine5.hub5_parts(G, hot_x0=ST['hot_x'][0]), hubcut, 'HUB5C', cut=(-1, 1))
    dist = {rid: build_district(lib, eng[rid], eng_mw, rid, hub) for rid in ROOTS}
    # maintenance: MRU extension by ray cast on the approved hull (base only in the first scene for the cast)
    first.collection.children.link(base)
    maint = coll('WORK_FDA5_16_SERVICE_MRU_EXTENSION', lib, 'COLOR_06')
    r_mru = mru_extension(maint, first)
    first.collection.children.unlink(base)
    for d in dist.values():
        instance(maint, f'{d.name}_MRU', (0, 0, 0), d)
    renders = []
    aft = G['aft_x']; ring = ST['thrust_ring']; xc = 0.5*(aft+ring); hx0 = ST['hot_x'][0]
    lo = G['local']; mid_e = 0.5*(lo['shield'][0]+lo['crown'][0])
    views = dict(aft3q=((aft-95, -120, 70), (xc+6, 0, -4), 35, None), side=((-25, -900, 0), (-25, 0, 0), 35, 480),
                 rear=((aft-260, -40, 30), (aft+20, 0, 0), 40, None), district=((xc-38, -62, 34), (xc+2, 0, 0), 30, None))
    sc = first; sc.name = 'FDA5_D2_DISTRICT'
    setup(sc, A.samples, L); sc.collection.children.link(base); sc.collection.children.link(dist['R3'])
    for v, (loc, tgt, lens, ortho) in views.items():
        c = camera(f'CAM_FDA5_D2_{v.upper()}', cams, loc, tgt, lens=lens, ortho=ortho); renders.append((sc, c, f'fda5_d2_{v}'))
    sc.camera = renders[0][1]
    cm = camera('CAM_FDA5_MAINTENANCE', cams, (-150, -30, 34), (-170, 0, 6), lens=28); renders.append((sc, cm, 'fda5_maintenance'))
    # blade-root alternatives: one scene each, the same camera
    root_cam = ((hx0-70, -95, 80), (hx0+12, 0, 8), 30)
    for rid, r in ROOTS.items():
        s = bpy.data.scenes.new(r['scene']); setup(s, A.samples, L); s.collection.children.link(base); s.collection.children.link(dist[rid])
        c = camera(f'CAM_FDA5_ROOT_{rid}', cams, *root_cam[:2], lens=root_cam[2]); s.camera = c
        renders.append((s, c, f'fda5_root_{rid.lower()}'))
        cs = camera(f'CAM_FDA5_ROOT_{rid}_SIDE', cams, (hx0+10, 0, 400), (hx0+10, 0, 0), ortho=150)
        cs.rotation_euler = (0, 0, 0)
        renders.append((s, cs, f'fda5_root_{rid.lower()}_top'))
    # engine and cutaways
    se = bpy.data.scenes.new('FDA5_ENGINE'); setup(se, A.samples, L); se.collection.children.link(eng['R3'])
    hs = coll('FDA5_HUMAN_SCALE', None); se.collection.children.link(hs); human(hs, (lo['collar'][1]-0.6, -6.2, -1.0))
    ce = camera('CAM_FDA5_ENGINE', cams, (mid_e-50, -46, 22), (mid_e-5, 0, 0), lens=35); se.camera = ce; renders.append((se, ce, 'fda5_engine'))
    sx = bpy.data.scenes.new('FDA5_ENGINE_CUTAWAY'); setup(sx, A.samples, L); sx.collection.children.link(cut)
    hs2 = coll('FDA5_HUMAN_SCALE_CUT', None); sx.collection.children.link(hs2); human(hs2, (lo['collar'][1]-0.6, 6.2, -1.0), 'HUMAN_SCALE_CUT')
    cx = camera('CAM_FDA5_ENGINE_CUTAWAY', cams, (mid_e-10, -38, 25), (mid_e-4, 0, 0), lens=32); sx.camera = cx
    renders.append((sx, cx, 'fda5_engine_cutaway'))
    sd = bpy.data.scenes.new('FDA5_DISTRICT_CUTAWAY'); setup(sd, A.samples, L)
    dc = coll('WORK_FDA5_DISTRICT_CUTAWAY', sd.collection, 'COLOR_06')
    for k, mw in enumerate(eng_mw):
        if k == 1:
            continue                                            # N2 withdrawn (shipyard exchange view)
        instance(eng['R3'], f'DC_ENGINE_N{k+1}', None, dc, mw)
    instance(hubcut, 'DC_HUB_CUT', (0, 0, 0), dc); instance(maint, 'DC_MRU', (0, 0, 0), dc)
    for n in ('CL_STRUCTURE',):
        if bpy.data.collections.get(n):
            instance(bpy.data.collections[n], f'DC_{n}', (0, 0, 0), dc)
    hs3 = coll('FDA5_HUMAN_SCALE_HUB', None); sd.collection.children.link(hs3); human(hs3, (-172.5, -2.0, 1.25), 'HUMAN_SCALE_HUB_DECK')
    cd = camera('CAM_FDA5_DISTRICT_CUTAWAY', cams, (-205, -58, 46), (-176, 0, 4), lens=30); sd.camera = cd
    renders.append((sd, cd, 'fda5_district_cutaway'))
    # comparisons with WSI-1.1
    ship_c = [c for c in gen.children_recursive if c.name.split('.')[0] == '10_SHIP'][0]
    sh = bpy.data.scenes.new('FDA5_COMPARE_SHIPS'); setup(sh, A.samples, L); holder = coll('FDA5_COMPARE_SHIPS_SET', sh.collection)
    instance(ship_c, 'CMPS_WSI_1_1_APPROVED', (0, 0, 0), holder)
    instance(base, 'CMPS_BASE_D2', (0, 0, -115), holder); instance(dist['R3'], 'CMPS_D2_R3', (0, 0, -115), holder)
    csh = camera('CAM_FDA5_COMPARE_SHIPS', cams, (0, -2000, -57), (0, 0, -57), ortho=480); sh.camera = csh
    renders.append((sh, csh, 'fda5_compare_ships'))
    appr = bpy.data.scenes.new('WSI_1_1_APPROVED'); setup(appr, A.samples, L); appr.collection.children.link(gen)
    for c in gen.children_recursive:
        if c.name.split('.')[0] in ('40_SIM_RIG', '30_CAMERAS', '20_HUMAN_SCALE'):
            layer_hide(appr, c)
    for v in ('aft3q', 'rear', 'district'):
        loc, tgt, lens, ortho = views[v]
        c = camera(f'CAM_WSI_{v.upper()}', cams, loc, tgt, lens=lens, ortho=ortho); renders.append((appr, c, f'fda5_wsi_{v}'))
    appr.camera = renders[-3][1]
    for s in bpy.data.scenes:
        s.collection.children.link(cams); layer_hide(s, cams)
    note = bpy.data.texts.new('README_FDA5')
    note.write(__doc__+f'\nGenerated from phase5/results/fda5.json (engine5.py part lists). Values: phase5/REPORT_P5.md. MRU rail radius {r_mru:.2f} m. '
               'Status: '+STATUS+'\n')
    if bpy.context.window_manager.windows:
        bpy.context.window_manager.windows[0].scene = first
    A.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(A.out), compress=True)
    print('SAVED', A.out, 'MRU r', r_mru, flush=True)
    if A.render:
        A.render.mkdir(parents=True, exist_ok=True)
        for s, cam, name in renders:
            if A.only and not any(x in name for x in A.only):
                continue
            s.camera = cam; s.render.filepath = str(A.render/f'{name}.png')
            bpy.ops.render.render(write_still=True, scene=s.name)
            print('RENDERED', name, flush=True)


main()
