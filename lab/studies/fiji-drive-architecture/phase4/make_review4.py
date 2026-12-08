"""Build lab/studies/fiji-drive-architecture/REVIEW_FDA4_DISTRIBUTED_CROWN.blend: FDA Phase IV Concept D (Distributed Fiji Crown) on the approved
WSI-1.1 ship (opens showing D, nothing to run), and with --render its stills. Work helper; nothing in src/ reads it. Production geometry is
not touched: the approved ship is appended once, made local, and shown through collection instances; the D engine is the production Vertex
generator run on adapted parameters (engine4.py), drawn here.

  /snap/bin/blender -b --factory-startup --python lab/studies/fiji-drive-architecture/phase4/make_review4.py -- [--render DIR] [--samples N] [--only ...]

Scenes
- FDA4_D2_OPEN (opens first): WSI-1.1 without its Vertex cluster + Concept D, treatment D2 "open technological" (lattice, hoop bands and
  seed rings exposed). FDA4_D1_COMPACT: the same architecture, treatment D1 "compact mechanical" (fusion region behind a service jacket).
- FDA4_D_ENGINE: one D2 engine alone at human scale; FDA4_D_CUTAWAY: the same engine with a quadrant removed (fusion region, lattice,
  seed rings, crown, injector ring, nozzle); FDA4_D1_D2_PAIR: the two treatments side by side.
- FDA4_COMPARE_STERNS: WSI-1.1 (Vertex), A Crown Core, C Open Lattice and D at the same scale (consistent camera and light).
- FDA4_COMPARE_SHIPS: WSI-1.1, A, C, D side by side; the Phase II 764 m research configuration (not selected) below as a separate row.
- WSI_1_1_APPROVED: the approved ship, unchanged.
Collections: WORK_FDA4_* (pink) hold the change; replaced production parts are not shown, never deleted.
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
import engine4                     # noqa: E402
import vertex_engine as ve         # noqa: E402  (engine4 put src/wayfarer on the path)

A = argparse.ArgumentParser(); A.add_argument('--out', type=Path, default=TASK/'REVIEW_FDA4_DISTRIBUTED_CROWN.blend')
A.add_argument('--render', type=Path); A.add_argument('--samples', type=int, default=16); A.add_argument('--size', type=int, nargs=2, default=(1600, 900))
A.add_argument('--only', nargs='*'); A.add_argument('--phase3', type=Path, default=Path('/mnt/project-files/fda3/REVIEW_FDA3_COMPACT_DRIVE.blend'))
A.add_argument('--phase2', type=Path, default=Path('/mnt/project-files/fda2/REVIEW_FIJI_DRIVE_ARCHITECTURE.blend'))
A = A.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
J = json.loads((HERE/'results/fda4.json').read_text())
G = J['geometry']
J3 = json.loads((TASK/'phase3/results/fda3.json').read_text()); ST = J3['reference']['stations_prod']
SHIP_BLEND = ROOT/'assets/wayfarer/WF_WAYFARER_001.blend'
STATUS = 'PROTOTYPE Track F concept geometry (FDA Phase IV Concept D, lab/studies/fiji-drive-architecture/phase4); not production, not canon, not selected'
OWNER = 'work.fiji_drive_architecture.phase4'
BLADE_PHI = (30.0, 150.0, 270.0); BLADE_R = (6.5, 37.0)
KEEP_CL = ('CL_STRUCTURE', 'CL_SERVICE', 'CL_INSTRUMENTATION', 'CL_HOT_THERMAL', 'CL_CRYOGENIC', 'CL_ELECTRICAL', 'CL_FUEL')

MATS = {}
EXTRA = {   # base colour, roughness, metallic, emission
    'plasma': ((1.0, 0.55, 0.92), 0.5, 0.0, 9.0), 'lattice': ((0.40, 0.24, 0.58), 0.28, 0.85, 0.0), 'hoop': ((0.24, 0.32, 0.46), 0.35, 0.8, 0.0),
    'rim': ((0.85, 0.36, 0.14), 0.5, 0.3, 0.5), 'jacket': ((0.46, 0.44, 0.40), 0.55, 0.6, 0.0), 'sweep': ((1.0, 0.45, 0.75), 0.5, 0.0, 0.3),
    'human': ((0.95, 0.75, 0.2), 0.6, 0.0, 0.4),
}


def mat(key):
    if key in MATS:
        return MATS[key]
    rgb, rough, metal, emit = EXTRA.get(key) or ve.MATERIALS.get(key) or ve.MATERIALS['sensor']
    m = bpy.data.materials.new('FDA4_'+key); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb, 1); b.inputs['Emission Strength'].default_value = emit
    if key == 'sweep':
        b.inputs['Alpha'].default_value = 0.2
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
    base = bpy.data.collections.new('FDA4_BASE_WSI_1_1_WITHOUT_CLUSTER'); base.color_tag = 'NONE'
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

def build_engine(treatment, lib, cut=None):
    top = coll(f"WORK_FDA4_ENGINE_{treatment}{'_CUTAWAY' if cut else ''}", lib, 'COLOR_06')
    draw_parts(engine4.d_parts(G, treatment), top, f"D{treatment[-1]}{'C' if cut else ''}", cut)
    top['wf_status'] = STATUS; top['frame'] = 'engine frame: origin at the forward face, +X forward (production Vertex frame)'
    return top


def build_district(treatment, lib, eng, eng_mw):
    """Concept D in the ship frame: four engines at the production poses, the kept cluster parts, the hub machinery, the blade sweep."""
    top = coll(f'WORK_FDA4_D_{treatment}', lib, 'COLOR_06')
    engs = coll(f'WORK_FDA4_D_{treatment}_12_DRIVE_ENGINES', top, 'COLOR_01')
    for k, mw in enumerate(eng_mw):
        e = instance(eng, f'D_{treatment}_ENGINE_N{k+1}', None, engs, mw)
        e['fda_role'] = 'Distributed Fiji Crown engine (Vertex evolution: own fusion region, lattice, crown, nozzle)'; e['wf_status'] = STATUS
    kept = coll(f'WORK_FDA4_D_{treatment}_12_DRIVE_CLUSTER_KEPT', top, 'COLOR_01')
    for n in KEEP_CL:
        src = bpy.data.collections.get(n)
        if src:
            e = instance(src, f'D_{treatment}_{n}_KEPT', (0, 0, 0), kept); e['fda_role'] = f'production {n} kept'
    sh = bpy.data.objects.get('CL_SHIELDING_shield')
    if sh:
        kept.objects.link(sh)                                  # the baffle core only; the cross-fire vanes are removed in D
    hub = coll(f'WORK_FDA4_D_{treatment}_12_DRIVE_HUB', top, 'COLOR_01')
    draw_parts(engine4.hub_parts(G), hub, f'HUB{treatment[-1]}')
    therm = coll(f'WORK_FDA4_D_{treatment}_13_THERMAL', top, 'COLOR_02')
    hx0 = ST['hot_x'][0]; sw = G['blade_sweep_m']
    for b, ph in enumerate(BLADE_PHI):
        phi = math.radians(ph)
        vs, fs = tri_plate(P(hx0, BLADE_R[0], phi), P(hx0, BLADE_R[1], phi), P(hx0+sw, BLADE_R[1], phi), 0.6, phi)
        obj(f'D_{treatment}_BLADE_SWEEP_{b+1}', make_mesh(f'D_{treatment}_BLADE_SWEEP_{b+1}', vs, fs, 'sweep', False), therm,
            dict(fda_role=f'HOT blade aft-tip sweep removed ({sw:.0f} m)', area_share_lost=J['hot_area_factor_D']))
    return top


def main():
    for s in list(bpy.data.scenes)[1:]:
        bpy.data.scenes.remove(s)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    first = bpy.data.scenes[0]
    gen = append_approved()
    eng_mw = [bpy.data.objects[f'ENGINE_N{i}'].matrix_basis.copy() for i in (1, 2, 3, 4)]   # no parent; matrix_world is stale before a depsgraph update
    base = base_without_cluster(gen)
    lib = bpy.data.collections.new('WORK_FDA4_LIBRARY'); lib.use_fake_user = True; base.use_fake_user = True
    cams = bpy.data.collections.new('WORK_FDA4_CAMERAS'); cams.use_fake_user = True
    sun_d = bpy.data.lights.new('FDA4_SUN', 'SUN'); sun_d.energy = 4.0
    sun = bpy.data.objects.new('FDA4_SUN', sun_d); sun.rotation_euler = (math.radians(55), math.radians(-30), math.radians(40))
    fill_d = bpy.data.lights.new('FDA4_FILL', 'SUN'); fill_d.energy = 0.8
    fill = bpy.data.objects.new('FDA4_FILL', fill_d); fill.rotation_euler = (math.radians(-60), math.radians(150), math.radians(-20))
    L = (sun, fill)
    eng = {t: build_engine(t, lib) for t in ('D2', 'D1')}
    cut = build_engine('D2', lib, cut=(-1, 1))
    dist = {t: build_district(t, lib, eng[t], eng_mw) for t in ('D2', 'D1')}
    renders = []
    aft = G['aft_x']; ring = ST['thrust_ring']; xc = 0.5*(aft+ring)
    lo = G['local']; mid_e = 0.5*(lo['shield'][0]+lo['crown'][0])
    for t, name in (('D2', 'FDA4_D2_OPEN'), ('D1', 'FDA4_D1_COMPACT')):
        sc = first if t == 'D2' else bpy.data.scenes.new('x'); sc.name = name
        setup(sc, A.samples, L); sc.collection.children.link(base); sc.collection.children.link(dist[t])
        c3 = camera(f'CAM_FDA4_{t}_AFT_3Q', cams, (aft-95, -120, 70), (xc+6, 0, -4), lens=35)
        cs = camera(f'CAM_FDA4_{t}_SIDE', cams, (-25, -900, 0), (-25, 0, 0), ortho=480)
        cr = camera(f'CAM_FDA4_{t}_REAR', cams, (aft-260, -40, 30), (aft+20, 0, 0), lens=40)
        cw = camera(f'CAM_FDA4_{t}_DISTRICT', cams, (xc-38, -62, 34), (xc+2, 0, 0), lens=30)
        sc.camera = c3
        tag = t.lower()
        renders += [(sc, c3, f'fda4_{tag}_aft3q'), (sc, cs, f'fda4_{tag}_side'), (sc, cr, f'fda4_{tag}_rear'), (sc, cw, f'fda4_{tag}_district')]
    # one engine, cutaway, pair
    se = bpy.data.scenes.new('FDA4_D_ENGINE'); setup(se, A.samples, L); se.collection.children.link(eng['D2'])
    hs = coll('FDA4_HUMAN_SCALE', None); se.collection.children.link(hs); human(hs, (lo['collar'][1]-0.6, -6.2, -1.0))
    ce = camera('CAM_FDA4_ENGINE', cams, (mid_e-48, -44, 22), (mid_e-5, 0, 0), lens=35)
    se.camera = ce; renders.append((se, ce, 'fda4_engine'))
    sx = bpy.data.scenes.new('FDA4_D_CUTAWAY'); setup(sx, A.samples, L); sx.collection.children.link(cut)
    cx = camera('CAM_FDA4_CUTAWAY', cams, (mid_e-8, -36, 24), (mid_e-4, 0, 0), lens=32)
    sx.camera = cx; renders.append((sx, cx, 'fda4_cutaway'))
    sp = bpy.data.scenes.new('FDA4_D1_D2_PAIR'); setup(sp, A.samples, L); hp = coll('FDA4_PAIR_SET', sp.collection)
    instance(eng['D1'], 'PAIR_D1', (0, 0, 13.5), hp); instance(eng['D2'], 'PAIR_D2', (0, 0, -13.5), hp)
    cpair = camera('CAM_FDA4_PAIR', cams, (mid_e-40, -52, 6), (mid_e-4, 0, 0), lens=32)
    sp.camera = cpair; renders.append((sp, cpair, 'fda4_d1_d2_pair'))
    # comparisons with Phase III A and C (appended from the Phase III review file) and the Phase II research configuration
    p3 = {}
    if A.phase3.exists():
        with bpy.data.libraries.load(str(A.phase3), link=False) as (src, dst):
            dst.collections = [c for c in src.collections if c in ('WORK_FDA3_A', 'WORK_FDA3_C')]
        for c in dst.collections:
            p3[c.name.split('.')[0][-1]] = c
        make_all_local()
    ship_c = [c for c in gen.children_recursive if c.name.split('.')[0] == '10_SHIP'][0]
    rows = [('WSI', None), ('A', p3.get('A')), ('C', p3.get('C')), ('D', dist['D2'])]
    st = bpy.data.scenes.new('FDA4_COMPARE_STERNS'); setup(st, A.samples, L); holder = coll('FDA4_COMPARE_STERNS_SET', st.collection)
    for i, (name, cl) in enumerate(rows):
        z = -i*105.0
        if cl is None and name == 'WSI':
            instance(ship_c, 'CMP_WSI_1_1_APPROVED', (0, 0, z), holder)
        elif cl is not None:
            instance(base, f'CMP_BASE_{name}', (0, 0, z), holder); instance(cl, f'CMP_{name}', (0, 0, z), holder)
    cst = camera('CAM_FDA4_COMPARE_STERNS', cams, (-500, -400, -150), (-175, 0, -158), lens=26)
    st.camera = cst; renders.append((st, cst, 'fda4_compare_sterns'))
    sh = bpy.data.scenes.new('FDA4_COMPARE_SHIPS'); setup(sh, A.samples, L); holder2 = coll('FDA4_COMPARE_SHIPS_SET', sh.collection)
    for i, (name, cl) in enumerate(rows):
        z = -i*115.0
        if cl is None and name == 'WSI':
            instance(ship_c, 'CMPS_WSI_1_1_APPROVED', (0, 0, z), holder2)
        elif cl is not None:
            instance(base, f'CMPS_BASE_{name}', (0, 0, z), holder2); instance(cl, f'CMPS_{name}', (0, 0, z), holder2)
    if A.phase2.exists():
        with bpy.data.libraries.load(str(A.phase2), link=False) as (src, dst):
            dst.collections = [c for c in src.collections if c == 'WORK_FDA2']
        p2 = dst.collections[0]; p2.name = 'PHASE2_RESEARCH_CONFIGURATION_NOT_SELECTED'
        make_all_local()
        instance(p2, 'CMPS_PHASE2_764M', (0, 0, -len(rows)*115.0-20), holder2)
    csh = camera('CAM_FDA4_COMPARE_SHIPS', cams, (165, -2000, -272), (165, 0, -272), ortho=1200)
    sh.camera = csh; renders.append((sh, csh, 'fda4_compare_ships'))
    appr = bpy.data.scenes.new('WSI_1_1_APPROVED'); setup(appr, A.samples, L); appr.collection.children.link(gen)
    for c in gen.children_recursive:
        if c.name.split('.')[0] in ('40_SIM_RIG', '30_CAMERAS', '20_HUMAN_SCALE'):
            layer_hide(appr, c)
    appr.camera = camera('CAM_WSI_AFT_3Q', cams, (aft-95, -120, 70), (xc+6, 0, -4), lens=35)
    renders.append((appr, appr.camera, 'fda4_wsi_aft3q'))
    for sc in bpy.data.scenes:
        sc.collection.children.link(cams); layer_hide(sc, cams)
    note = bpy.data.texts.new('README_FDA4')
    note.write(__doc__+'\nGenerated from phase4/results/fda4.json (engine4.py part lists). Values: phase4/REPORT_P4.md. Status: '+STATUS+'\n')
    if bpy.context.window_manager.windows:
        bpy.context.window_manager.windows[0].scene = first
    A.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(A.out), compress=True)
    print('SAVED', A.out, flush=True)
    if A.render:
        A.render.mkdir(parents=True, exist_ok=True)
        for sc, cam, name in renders:
            if A.only and not any(s in name for s in A.only):
                continue
            sc.camera = cam; sc.render.filepath = str(A.render/f'{name}.png')
            bpy.ops.render.render(write_still=True, scene=sc.name)
            print('RENDERED', name, flush=True)


main()
