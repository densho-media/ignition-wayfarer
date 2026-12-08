"""Build lab/studies/fiji-drive-architecture/REVIEW_FDA3_COMPACT_DRIVE.blend: the FDA Phase III compact-drive concepts A, B and C, each drawn
on the approved WSI-1.1 ship (opens showing Concept A, nothing to run), and with --render its stills. Work helper; nothing in src/ reads it.
Production geometry is not touched: the approved ship is appended once, made local, and shown through collection instances.

  /snap/bin/blender -b --factory-startup --python lab/studies/fiji-drive-architecture/phase3/make_review3.py -- [--render DIR] [--samples N]

Scenes
- FDA3_A_CROWN_CORE, FDA3_B_INTEGRATED_BARREL, FDA3_C_OPEN_LATTICE: the WSI-1.1 ship without its Vertex cluster, plus the concept in
  WORK_FDA3_<K> (Fiji core, forward shield, shadow collar, manifold, four channels, four Vertex-derived assemblies = the production
  WF_VERTEX_ENGINE instanced at the concept's pose, FORTRESS pickups, blade sweep marked in pink). Cameras aft 3/4, side, rear.
- FDA3_<K>_SECTION: the same concept with a 110-degree wedge cut out of the core district toward the camera.
- FDA3_COMPARE_STERNS: the three sterns at the same scale, behind one another with the approved Vertex stern at the back.
- FDA3_COMPARE_SHIPS: WSI-1.1 approved, A, B, C and the Phase II research configuration (764 m, not selected) side by side.
- WSI_1_1_APPROVED: the approved ship, unchanged.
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
A = argparse.ArgumentParser(); A.add_argument('--out', type=Path, default=TASK/'REVIEW_FDA3_COMPACT_DRIVE.blend')
A.add_argument('--render', type=Path); A.add_argument('--samples', type=int, default=16); A.add_argument('--size', type=int, nargs=2, default=(1600, 900))
A.add_argument('--only', nargs='*'); A.add_argument('--phase2', type=Path, default=Path('/mnt/project-files/fda2/REVIEW_FIJI_DRIVE_ARCHITECTURE.blend'))
A = A.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
J = json.loads((HERE/'results/fda3.json').read_text())
REF = J['reference']; CON = J['concepts']; ST = REF['stations_prod']
SHIP_BLEND = ROOT/'assets/wayfarer/WF_WAYFARER_001.blend'
STATUS = 'PROTOTYPE Track F concept geometry (FDA Phase III, lab/studies/fiji-drive-architecture/phase3); not production, not canon, not selected'
NAMES = {'A': 'A_CROWN_CORE', 'B': 'B_INTEGRATED_BARREL', 'C': 'C_OPEN_LATTICE'}
WEDGE = (math.radians(-145), math.radians(-35))            # cut toward the section camera (-y, slightly up)
BLADE_PHI = (30.0, 150.0, 270.0); BLADE_R = (6.5, 37.0)

MATS = {}
LOOK = {  # base colour, metallic, roughness, emission strength, alpha
    'structure': ((.55, .45, .36), .5, .45, 0, 1), 'shield_crew': ((.16, .17, .19), .7, .5, 0, 1), 'shield_heat': ((.48, .30, .22), .6, .45, 0, 1),
    'collar': ((.36, .33, .30), .7, .4, 0, 1), 'lattice': ((.34, .20, .52), .8, .25, 0, 1), 'hoop': ((.20, .28, .42), .7, .35, 0, 1),
    'channel': ((.62, .30, .22), .6, .35, 0, 1), 'channel_coil': ((.22, .30, .46), .7, .35, 0, 1), 'manifold': ((.52, .52, .55), .6, .4, 0, 1),
    'barrel': ((.46, .44, .42), .5, .5, 0, 1), 'pylon': ((.55, .45, .36), .5, .45, 0, 1), 'rim_rad': ((.75, .32, .14), .3, .5, .4, 1),
    'plasma': ((1.0, .55, .85), 0, .5, 8.0, .7), 'sweep': ((1.0, .45, .75), 0, .5, .3, .18), 'umbra': ((1.0, .85, .2), 0, .5, .2, .06),
    'label_bg': ((.05, .05, .06), 0, .8, 0, 1),
}


def mat(key):
    if key in MATS:
        return MATS[key]
    base, met, rough, em, alpha = LOOK[key]
    m = bpy.data.materials.new('FDA3_'+key); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Metallic'].default_value = met; b.inputs['Roughness'].default_value = rough
    if em:
        b.inputs['Emission Color'].default_value = (*base, 1); b.inputs['Emission Strength'].default_value = em
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    m.diffuse_color = (*base, alpha); MATS[key] = m
    return m


def coll(name, parent, color=None):
    c = bpy.data.collections.new(name); parent.children.link(c)
    if color:
        c.color_tag = color
    return c


def P(x, r, phi):
    return (x, r*math.cos(phi), r*math.sin(phi))


def obj(name, vs, fs, c, m, props=None):
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.validate(); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    o['wf_status'] = STATUS; o['wf_owner'] = 'work.fiji_drive_architecture.phase3'
    for k, v in (props or {}).items():
        o[k] = v
    return o


def tube(x0, x1, r0, r1, a0=0.0, a1=2*math.pi, n=64):
    """Annular solid between x0 and x1, radii r0..r1, azimuth a0..a1 (closed ends where the arc is partial)."""
    full = abs(a1-a0-2*math.pi) < 1e-9
    k = n if full else max(4, int(n*(a1-a0)/(2*math.pi)))+1
    vs, fs = [], []
    for x in (x0, x1):
        for r in (r0, r1):
            for i in range(k):
                vs.append(P(x, r, a0+(a1-a0)*i/(n if full else k-1)))
    def ix(xi, ri, i):
        return (xi*2+ri)*k+(i % k)
    rng = range(k) if full else range(k-1)
    for i in rng:
        j = i+1
        fs.append((ix(0, 1, i), ix(0, 1, j), ix(1, 1, j), ix(1, 1, i)))      # outer
        fs.append((ix(0, 0, i), ix(1, 0, i), ix(1, 0, j), ix(0, 0, j)))      # inner
        fs.append((ix(0, 0, i), ix(0, 0, j), ix(0, 1, j), ix(0, 1, i)))      # aft face
        fs.append((ix(1, 0, i), ix(1, 1, i), ix(1, 1, j), ix(1, 0, j)))      # fwd face
    if not full:
        for i in (0, k-1):
            fs.append((ix(0, 0, i), ix(0, 1, i), ix(1, 1, i), ix(1, 0, i)))
    return vs, fs


def disc(x0, x1, r, a0=0.0, a1=2*math.pi, n=64):
    return tube(x0, x1, 0.02, r, a0, a1, n)


def torus_x(x, R, tube_r, a0=0.0, a1=2*math.pi, nu=64, nv=10):
    full = abs(a1-a0-2*math.pi) < 1e-9
    ku = nu if full else max(3, int(nu*(a1-a0)/(2*math.pi)))+1
    vs, fs = [], []
    for i in range(ku):
        t = a0+(a1-a0)*i/(nu if full else ku-1)
        for j in range(nv):
            p = 2*math.pi*j/nv; rr = R+tube_r*math.cos(p)
            vs.append((x+tube_r*math.sin(p), rr*math.cos(t), rr*math.sin(t)))
    for i in range(ku if full else ku-1):
        for j in range(nv):
            fs.append((i*nv+j, ((i+1) % ku)*nv+j, ((i+1) % ku)*nv+(j+1) % nv, i*nv+(j+1) % nv))
    return vs, fs


def pipe(p0, p1, r, n=20):
    """Straight cylinder between two points."""
    p0 = mathutils.Vector(p0); p1 = mathutils.Vector(p1); d = (p1-p0).normalized()
    u = d.orthogonal().normalized(); v = d.cross(u)
    vs, fs = [], []
    for p in (p0, p1):
        for i in range(n):
            t = 2*math.pi*i/n; vs.append(tuple(p+r*(math.cos(t)*u+math.sin(t)*v)))
    for i in range(n):
        fs.append((i, (i+1) % n, n+(i+1) % n, n+i))
    fs.append(tuple(range(n-1, -1, -1))); fs.append(tuple(range(n, 2*n)))
    return vs, fs


def ring_along(p0, p1, R, tube_r, count, nu=32, nv=8):
    """Coil hoops around the segment p0-p1 (channel coils)."""
    p0 = mathutils.Vector(p0); p1 = mathutils.Vector(p1); d = (p1-p0).normalized()
    u = d.orthogonal().normalized(); v = d.cross(u)
    vs, fs = [], []
    for c in range(count):
        cen = p0+(p1-p0)*(c+0.5)/count; base = len(vs)
        for i in range(nu):
            t = 2*math.pi*i/nu
            for j in range(nv):
                q = 2*math.pi*j/nv; rr = R+tube_r*math.cos(q)
                vs.append(tuple(cen+rr*(math.cos(t)*u+math.sin(t)*v)+tube_r*math.sin(q)*d))
        for i in range(nu):
            for j in range(nv):
                fs.append((base+i*nv+j, base+((i+1) % nu)*nv+j, base+((i+1) % nu)*nv+(j+1) % nv, base+i*nv+(j+1) % nv))
    return vs, fs


def vane(x0, x1, r0, r1, phi, t):
    """Radial plate between radii r0..r1 at azimuth phi, thickness t."""
    tv = (0, -math.sin(phi)*t/2, math.cos(phi)*t/2)
    vs = []
    for x in (x0, x1):
        for r in (r0, r1):
            p = P(x, r, phi)
            for s in (-1, 1):
                vs.append((p[0], p[1]+tv[1]*s, p[2]+tv[2]*s))
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return vs, fs


def tri_plate(p0, p1, p2, t, phi):
    n = (0, -math.sin(phi)*t/2, math.cos(phi)*t/2)
    vs = [tuple(a+s*b for a, b in zip(p, n)) for s in (-1, 1) for p in (p0, p1, p2)]
    return vs, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]


def in_wedge(phi):
    phi = (phi+math.pi) % (2*math.pi)-math.pi
    return WEDGE[0] <= phi <= WEDGE[1]


def arcs_outside_wedge():
    """Azimuth ranges that remain after the section wedge is removed."""
    return [(WEDGE[1], WEDGE[0]+2*math.pi)]


# ------------------------------------------------------------------------------------------------------------------------------------
# one concept
# ------------------------------------------------------------------------------------------------------------------------------------

def build_concept(key, parent, eng_coll, engine_rot, cut=False):
    """Draw concept `key` into a new WORK_FDA3_<K>[_SECTION] collection. cut=True removes the section wedge from the core district."""
    c = CON[key]; g = c['geometry']; Asm = g['assembly']; R = g['radii']
    top = coll(f"WORK_FDA3_{key}{'_SECTION' if cut else ''}", parent, 'COLOR_06')
    core = coll(f"WORK_FDA3_{key}{'_S' if cut else ''}_12_DRIVE_CORE", top, 'COLOR_01')
    dist = coll(f"WORK_FDA3_{key}{'_S' if cut else ''}_12_DRIVE_DISTRIBUTION", top, 'COLOR_01')
    asm = coll(f"WORK_FDA3_{key}{'_S' if cut else ''}_12_DRIVE_ASSEMBLIES", top, 'COLOR_01')
    stru = coll(f"WORK_FDA3_{key}{'_S' if cut else ''}_11_STRUCTURE_FORTRESS", top, 'COLOR_02')
    therm = coll(f"WORK_FDA3_{key}{'_S' if cut else ''}_13_THERMAL", top, 'COLOR_02')
    arcs = arcs_outside_wedge() if cut else [(0.0, 2*math.pi)]
    tag = f'FDA3_{key}' + ('_S' if cut else '')
    px0, px1 = g['plasma_x']; a = g['plasma_radius_m']; Lp = px1-px0
    # plasma column (emissive), drawn whole even in the section so its place reads
    vs, fs = tube(px0, px1, 0.02, a, n=48)
    obj(f'{tag}_PLASMA', vs, fs, core, mat('plasma'), {'fda_role': 'D-He3 burn column (Fiji core)', 'beta': g['beta'], 'B_T': g['B_T']})
    for ai, (a0, a1) in enumerate(arcs):
        sfx = f'_{ai}' if cut else ''
        # forward radiation shield: crew-grade core + heat-grade outer ring
        sx0, sx1 = g['shield_x']; rc = g['shield_core_radius_m']; Rs = g['shield_radius_m']
        obj(f'{tag}_SHIELD_CREW{sfx}', *disc(sx0, sx1, rc, a0, a1), core, mat('shield_crew'), {'fda_role': 'forward shield, crew grade (LiH/W)'})
        obj(f'{tag}_SHIELD_HEAT{sfx}', *tube(sx0+0.6, sx1-0.6, rc, Rs, a0, a1), core, mat('shield_heat'), {'fda_role': 'forward shield, heat grade ring'})
        # lattice core: tip/lattice/root bands as rings, the field-cage hoops outside
        lat_x0, lat_x1 = px0-0.8, px1+0.8
        obj(f'{tag}_LATTICE_ROOT{sfx}', *tube(lat_x0, lat_x1, R['root'], R['band'][1], a0, a1), core, mat('hoop'), {'fda_role': 'root band (cage)'})
        nh = max(4, int(Lp/1.6))
        for i in range(nh+1):
            xh = lat_x0+(lat_x1-lat_x0)*i/nh
            obj(f'{tag}_CAGE_HOOP_{i:02d}{sfx}', *torus_x(xh, R['seed']+0.4, 0.32, a0, a1), core, mat('hoop'), {'fda_role': 'field-cage hoop (FT-14B)'})
        # aft shadow collar with its rim radiators
        cx0, cx1 = g['collar_x']; Rc = g['collar_radius_m']
        obj(f'{tag}_SHADOW_COLLAR{sfx}', *tube(cx0, cx1, 1.7, Rc, a0, a1), core, mat('collar'), {'fda_role': 'shadow collar (aft umbra)'})
        obj(f'{tag}_COLLAR_RIM_RADIATOR{sfx}', *tube(cx0-0.2, cx1+0.2, Rc, Rc+0.9, a0, a1), therm, mat('rim_rad'),
            {'fda_role': 'collar rim radiator, 3,000 K', 'area_m2': CON[key]['radiation']['rim_radiator_m2']})
        # manifold
        mx0, mx1 = g['manifold_x']
        obj(f'{tag}_MANIFOLD{sfx}', *tube(mx0, mx1, 1.2, 4.0, a0, a1), dist, mat('manifold'), {'fda_role': 'magnetic distribution manifold'})
    # lattice vanes (radial plates); the open lantern (C) runs them further out and longer
    nv = 36 if key == 'C' else 24; r_out = R['lattice'][1] if key != 'C' else R['seed']+1.6
    for i in range(nv):
        phi = 2*math.pi*(i+0.5)/nv
        if cut and in_wedge(phi):
            continue
        obj(f'{tag}_LATTICE_VANE_{i:02d}', *vane(px0-0.6, px1+0.6, R['lattice'][0], r_out, phi, 0.22), core, mat('lattice'),
            {'fda_role': 'Fiji lattice vane (FT-12/13)'})
    # channels + coils from the manifold to each assembly receiver
    xm = 0.5*sum(g['manifold_x'])
    for k, az in enumerate(Asm['azimuth_deg']):
        phi = math.radians(az)
        p0 = P(xm, 1.6, phi); p1 = P(Asm['front_x']+0.5, Asm['pitch_m'], phi)
        if g['arm'] == 'arc':                                  # C: an outward knee so the channel clears the collar rim
            pk = P(xm-1.0, g['collar_radius_m']+2.5, phi)
            segs = [(p0, pk), (pk, p1)]
        else:
            segs = [(p0, p1)]
        for si, (q0, q1) in enumerate(segs):
            obj(f'{tag}_CHANNEL_{k+1}_{si}', *pipe(q0, q1, 1.4), dist, mat('channel'), {'fda_role': 'distribution channel (40 T coil-lined)'})
            Ls = (mathutils.Vector(q1)-mathutils.Vector(q0)).length
            obj(f'{tag}_CHANNEL_COILS_{k+1}_{si}', *ring_along(q0, q1, 1.85, 0.3, max(2, int(Ls/2.2))), dist, mat('channel_coil'),
                {'fda_role': 'channel coils'})
        # FORTRESS pickup strut: thrust ring (r 14) to the assembly front collar
        obj(f'{tag}_FORTRESS_PICKUP_{k+1}', *pipe(P(ST['thrust_ring'], 14.0, phi), P(Asm['front_x']+0.3, Asm['pitch_m']-Asm['max_radius_m']*0.6, phi), 0.9),
            stru, mat('structure'), {'fda_role': 'FORTRESS nozzle pickup (braced core node)'})
        # assembly: the production Vertex engine, instanced at the concept pose
        e = bpy.data.objects.new(f'{tag}_ASSEMBLY_N{k+1}', None); e.instance_type = 'COLLECTION'; e.instance_collection = eng_coll
        rot = engine_rot[k].copy()
        if Asm['cant_deg'] != 2.0:                             # rescale the production cant
            rot = mathutils.Euler((rot.x, rot.y*Asm['cant_deg']/2.0, rot.z*Asm['cant_deg']/2.0))
        e.matrix_world = mathutils.Matrix.LocRotScale(mathutils.Vector(P(Asm['front_x'], Asm['pitch_m'], phi)), rot, mathutils.Vector((Asm['scale'],)*3))
        e['fda_role'] = 'Vertex-derived nozzle assembly (WF_VERTEX_ENGINE reused; fusion replaced by the core)'; e['wf_status'] = STATUS
        asm.objects.link(e)
        if key == 'C':                                         # pylons from the collar rim to each assembly
            obj(f'{tag}_PYLON_{k+1}', *pipe(P(g['collar_x'][0], g['collar_radius_m']*0.9, phi), P(Asm['front_x']-6.0, Asm['pitch_m']-Asm['max_radius_m']*0.5, phi), 0.8),
                stru, mat('pylon'), {'fda_role': 'assembly pylon'})
    if key == 'B':                                             # one barrel around the four assemblies
        Rb = Asm['pitch_m']+Asm['max_radius_m']+1.0; bx0 = Asm['aft_x']+4.0; bx1 = g['manifold_x'][1]+1.0
        for a0, a1 in arcs:
            sfx = '_cut' if cut else ''
            for i in range(7):
                obj(f'{tag}_BARREL_FRAME_{i}{sfx}', *torus_x(bx0+(bx1-bx0)*i/6, Rb, 0.55, a0, a1), stru, mat('structure'), {'fda_role': 'barrel frame'})
        if not cut:
            obj(f'{tag}_BARREL_SKIN', *tube(bx0+1.0, bx1-1.0, Rb-0.25, Rb+0.05, math.radians(-160), math.radians(160)), stru, mat('barrel'),
                {'fda_role': 'barrel skin (open to the aft-port side for the view and the service doors)'})
    if key == 'A':                                             # the moved production cluster frame and its hardware, shifted aft
        dx = Asm['shift_from_wsi_m']
        for n in ('CL_STRUCTURE', 'CL_CRYOGENIC', 'CL_SERVICE', 'CL_ELECTRICAL', 'CL_FUEL', 'CL_HOT_THERMAL', 'CL_INSTRUMENTATION'):
            src = bpy.data.collections.get(n)
            if src:
                e = bpy.data.objects.new(f'{tag}_{n}_MOVED', None); e.instance_type = 'COLLECTION'; e.instance_collection = src
                e.location = (dx, 0, 0); e['fda_role'] = f'production {n} reused, moved {dx:.1f} m aft'; asm.objects.link(e)
    # HOT blade sweep: the aft-root triangle each blade gives up (pink = removed area)
    hx0 = ST['hot_x'][0]; sw = g['blade_sweep_m']
    for b, ph in enumerate(BLADE_PHI):
        phi = math.radians(ph)
        obj(f'{tag}_BLADE_SWEEP_{b+1}', *tri_plate(P(hx0, BLADE_R[0], phi), P(hx0, BLADE_R[1], phi), P(hx0+sw, BLADE_R[1], phi), 0.6, phi), therm,
            mat('sweep'), {'fda_role': f'HOT blade aft-tip sweep removed ({sw:.0f} m)', 'area_share_lost': g.get('blade_area_lost_share', 0)})
    return top


# ------------------------------------------------------------------------------------------------------------------------------------
# scenes, cameras, the approved ship
# ------------------------------------------------------------------------------------------------------------------------------------

def camera(name, c, loc, target, lens=35, ortho=None):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 8000; cd.clip_start = 0.5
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


def setup(scene, samples, sun):
    scene.render.engine = 'CYCLES'; scene.cycles.samples = samples; scene.cycles.device = 'CPU'; scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = A.size; scene.render.film_transparent = False
    items = [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items]
    scene.view_settings.view_transform = 'AgX' if 'AgX' in items else 'Filmic'
    world(scene); scene.collection.objects.link(sun)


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
    return gen


def base_without_cluster(gen):
    """WSI-1.1 without the Vertex cluster, as instances of the approved system collections (no copy of approved data)."""
    base = bpy.data.collections.new('FDA3_BASE_WSI_1_1_WITHOUT_CLUSTER'); base.color_tag = 'NONE'
    ship = [c for c in gen.children_recursive if c.name.split('.')[0] == '10_SHIP'][0]
    for grp in ship.children:
        for o in grp.objects:
            if o.instance_collection and o.instance_collection.name.split('.')[0] != 'WF_PROPULSION_CLUSTER':
                e = bpy.data.objects.new('BASE_'+o.name, None); e.instance_type = 'COLLECTION'; e.instance_collection = o.instance_collection
                e.matrix_world = o.matrix_world.copy(); base.objects.link(e)
    return base


def instance(coll_, name, loc, parent):
    e = bpy.data.objects.new(name, None); e.instance_type = 'COLLECTION'; e.instance_collection = coll_; e.location = loc
    parent.objects.link(e)
    return e


def main():
    for s in list(bpy.data.scenes)[1:]:
        bpy.data.scenes.remove(s)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    first = bpy.data.scenes[0]
    gen = append_approved()
    eng = bpy.data.collections['WF_VERTEX_ENGINE']
    eng_rot = [bpy.data.objects[f'ENGINE_N{i}'].matrix_world.to_euler() for i in (1, 2, 3, 4)]
    base = base_without_cluster(gen)
    lib = bpy.data.collections.new('WORK_FDA3_LIBRARY')      # concept collections live here, scenes link them
    cams = bpy.data.collections.new('WORK_FDA3_CAMERAS'); cams.use_fake_user = True; lib.use_fake_user = True; base.use_fake_user = True
    sun_d = bpy.data.lights.new('FDA3_SUN', 'SUN'); sun_d.energy = 4.0
    sun = bpy.data.objects.new('FDA3_SUN', sun_d); sun.rotation_euler = (math.radians(55), math.radians(-30), math.radians(40))
    fill_d = bpy.data.lights.new('FDA3_FILL', 'SUN'); fill_d.energy = 0.8
    fill = bpy.data.objects.new('FDA3_FILL', fill_d); fill.rotation_euler = (math.radians(-60), math.radians(150), math.radians(-20))
    concept = {k: build_concept(k, lib, eng, eng_rot) for k in 'ABC'}
    section = {k: build_concept(k, lib, eng, eng_rot, cut=True) for k in 'ABC'}
    renders = []
    x_ring = ST['thrust_ring']
    first_scene = None
    for k in 'ABC':
        g = CON[k]['geometry']; aft = g['aft_x']; xc = 0.5*(aft+x_ring)
        sc = first if first_scene is None else bpy.data.scenes.new('x'); sc.name = f'FDA3_{NAMES[k]}'
        first_scene = first_scene or sc
        setup(sc, A.samples, sun); sc.collection.objects.link(fill)
        sc.collection.children.link(base); sc.collection.children.link(concept[k])
        c3 = camera(f'CAM_FDA3_{k}_AFT_3Q', cams, (aft-95, -120, 70), (xc+6, 0, -4), lens=35)
        cs = camera(f'CAM_FDA3_{k}_SIDE', cams, (-25, -900, 0), (-25, 0, 0), ortho=480)
        cr = camera(f'CAM_FDA3_{k}_REAR', cams, (aft-260, -40, 30), (aft+20, 0, 0), lens=40)
        cw = camera(f'CAM_FDA3_{k}_STERN_SIDE', cams, (xc, -170, 12), (xc, 0, 0), ortho=95)
        sc.camera = c3
        renders += [(sc, c3, f'fda3_{k}_aft3q'), (sc, cs, f'fda3_{k}_side'), (sc, cr, f'fda3_{k}_rear'), (sc, cw, f'fda3_{k}_stern_side')]
        ss = bpy.data.scenes.new(f'FDA3_{k}_SECTION'); setup(ss, A.samples, sun); ss.collection.objects.link(fill)
        ss.collection.children.link(base); ss.collection.children.link(section[k])
        mid = 0.5*(WEDGE[0]+WEDGE[1]); xs = 0.5*(g['shield_x'][1]+g['manifold_x'][0])
        cx = camera(f'CAM_FDA3_{k}_SECTION', cams, (xs-26, 58*math.cos(mid), 58*math.sin(mid)+10), (xs+1, 0, 0), lens=35)
        ss.camera = cx
        renders.append((ss, cx, f'fda3_{k}_section'))
    # approved ship and comparisons
    appr = bpy.data.scenes.new('WSI_1_1_APPROVED'); setup(appr, A.samples, sun); appr.collection.children.link(gen)
    for c in gen.children_recursive:
        if c.name.split('.')[0] in ('40_SIM_RIG', '30_CAMERAS', '20_HUMAN_SCALE'):
            layer_hide(appr, c)
    appr.camera = camera('CAM_WSI_AFT_3Q', cams, (-300, -120, 70), (-185, 0, -4), lens=35)
    st = bpy.data.scenes.new('FDA3_COMPARE_STERNS'); setup(st, A.samples, sun); st.collection.objects.link(fill)
    holder = coll('FDA3_COMPARE_STERNS_SET', st.collection)
    ship_c = [c for c in gen.children_recursive if c.name.split('.')[0] == '10_SHIP'][0]
    gap = 105.0
    for i, (name, cl) in enumerate((('WSI', None), ('A', concept['A']), ('B', concept['B']), ('C', concept['C']))):
        z = -i*gap
        if cl is None:
            instance(ship_c, 'CMP_WSI_1_1_APPROVED', (0, 0, z), holder)
        else:
            instance(base, f'CMP_BASE_{name}', (0, 0, z), holder); instance(cl, f'CMP_{name}', (0, 0, z), holder)
    cst = camera('CAM_FDA3_COMPARE_STERNS', cams, (-500, -400, -150), (-175, 0, -158), lens=26)
    st.camera = cst; renders.append((st, cst, 'fda3_compare_sterns'))
    sh = bpy.data.scenes.new('FDA3_COMPARE_SHIPS'); setup(sh, A.samples, sun); sh.collection.objects.link(fill)
    holder2 = coll('FDA3_COMPARE_SHIPS_SET', sh.collection)
    rows = [('WSI', None), ('A', concept['A']), ('B', concept['B']), ('C', concept['C'])]
    for i, (name, cl) in enumerate(rows):
        z = -i*115.0
        if cl is None:
            instance(ship_c, 'CMPS_WSI_1_1_APPROVED', (0, 0, z), holder2)
        else:
            instance(base, f'CMPS_BASE_{name}', (0, 0, z), holder2); instance(cl, f'CMPS_{name}', (0, 0, z), holder2)
    p2 = None
    if A.phase2.exists():
        with bpy.data.libraries.load(str(A.phase2), link=False) as (src, dst):
            dst.collections = [c for c in src.collections if c == 'WORK_FDA2']
        p2 = dst.collections[0]; p2.name = 'PHASE2_RESEARCH_CONFIGURATION_NOT_SELECTED'
        instance(p2, 'CMPS_PHASE2_764M', (0, 0, -len(rows)*115.0-20), holder2)
    csh = camera('CAM_FDA3_COMPARE_SHIPS', cams, (165, -2000, -272), (165, 0, -272), ortho=1200)
    sh.camera = csh; renders.append((sh, csh, 'fda3_compare_ships'))
    for sc in bpy.data.scenes:
        if sc.name.startswith('FDA3_') or sc.name == 'WSI_1_1_APPROVED':
            sc.collection.children.link(cams); layer_hide(sc, cams)
    note = bpy.data.texts.new('README_FDA3')
    note.write(__doc__+'\nGenerated from phase3/results/fda3.json. Values: phase3/REPORT_P3.md. Status: '+STATUS+'\n')
    if bpy.context.window_manager.windows:
        bpy.context.window_manager.windows[0].scene = first_scene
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
