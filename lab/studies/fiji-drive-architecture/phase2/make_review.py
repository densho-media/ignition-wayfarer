"""Build lab/studies/fiji-drive-architecture/REVIEW_FIJI_DRIVE_ARCHITECTURE.blend: the FDA Phase II isolated review ship (opens showing it, nothing to
run) and, with --render, its stills. Work helper; nothing in src/ reads it. Production geometry is not touched: the approved WSI-1.1 ship
is appended unchanged into its own scene for comparison.

  /snap/bin/blender -b --factory-startup --python lab/studies/fiji-drive-architecture/phase2/make_review.py -- [--render DIR] [--samples N]

Scenes
- FDA2_SHIP: the 0.5 g Track F review ship from phase2/results/layout.json, one representation per component, in WORK_FDA2 groups
  (11 structure ... 16 service, Outliner colours of the system groups). Field, ray sample and clearance volumes are separate collections,
  hidden here.
- FDA2_DRIVE_SECTION: the Fiji Lattice Core with a 100-degree wedge removed toward the camera, the plasma and field region shown.
- FDA2_DRIVE_RAYS: the drive with the ray sample (hits coloured by tier, open-sky rays grey) and the clearance volumes.
- WSI_1_1_APPROVED: the approved ship (assets/wayfarer/WF_WAYFARER_001.blend), appended, unchanged.
- COMPARE: both ships side by side at the same scale.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
ROOT = HERE.parents[3]
A = argparse.ArgumentParser(); A.add_argument('--out', type=Path, default=TASK/'REVIEW_FIJI_DRIVE_ARCHITECTURE.blend')
A.add_argument('--render', type=Path); A.add_argument('--samples', type=int, default=24); A.add_argument('--size', type=int, nargs=2, default=(1920, 1080))
A.add_argument('--no-approved', action='store_true')
A = A.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
J = json.loads((HERE/'results/layout.json').read_text())
L = J['layout']; C = J['components']; HOT = J['hot']; MP = J['mass_properties']; GR = J['growth']; RAD = J['wsi_radiators']
SHIP_BLEND = ROOT/'assets/wayfarer/WF_WAYFARER_001.blend'
WEDGE = (math.radians(-10), math.radians(100))       # removed in the section view (toward its camera)
STATUS = 'PROTOTYPE Track F review geometry (FDA Phase II, lab/studies/fiji-drive-architecture); not production, not canon'

# ------------------------------------------------------------------------------------------------------------------------------------
# materials and collections
# ------------------------------------------------------------------------------------------------------------------------------------
MATS = {}
LOOK = {  # base colour, metallic, roughness, emission strength, alpha
    'structure': ((.55, .45, .36), .5, .45, 0, 1), 'casing': ((.58, .59, .60), .4, .5, 0, 1),
    'lattice': ((.30, .18, .45), .8, .25, 0, 1), 'tip': ((.25, .25, .27), .7, .45, 0, 1), 'coil': ((.20, .28, .40), .6, .35, 0, 1),
    'seed': ((.55, .75, .95), .3, .3, 0, 1), 'shield': ((.22, .22, .24), .7, .5, 0, 1), 'drive_metal': ((.60, .25, .20), .6, .4, 0, 1),
    'hot': ((.42, .16, .10), .3, .55, 0, 1), 'l2': ((.55, .35, .18), .3, .55, 0, 1), 'warm': ((.70, .55, .35), .2, .6, 0, 1),
    'low': ((.90, .90, .88), .0, .6, 0, 1), 'bulkhead': ((.30, .28, .26), .6, .5, 0, 1), 'habitat': ((.45, .65, .45), .2, .5, 0, 1),
    'forward': ((.40, .55, .80), .3, .5, 0, 1), 'tank_he3': ((.85, .82, .60), .2, .45, 0, 1), 'tank_d': ((.80, .70, .50), .2, .45, 0, 1),
    'tank_h': ((.88, .88, .80), .2, .45, 0, 1),
    'plasma': ((1.0, .55, .85), 0, .5, 6.0, .55), 'field': ((.35, .65, 1.0), 0, .5, .6, .12), 'clear': ((1.0, .85, .2), 0, .5, .3, .08),
    'ray_hot': ((1.0, .35, .15), 0, .5, 3.0, 1), 'ray_lattice': ((.75, .35, 1.0), 0, .5, 3.0, 1), 'ray_cryo': ((.4, .85, 1.0), 0, .5, 3.0, 1),
    'ray_open': ((.6, .6, .6), 0, .5, .6, .35),
}


def mat(key):
    if key in MATS:
        return MATS[key]
    base, met, rough, em, alpha = LOOK[key]
    m = bpy.data.materials.new('FDA2_'+key); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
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


# ------------------------------------------------------------------------------------------------------------------------------------
# meshes (ship frame: x forward, azimuth phi: y = r cos phi, z = r sin phi)
# ------------------------------------------------------------------------------------------------------------------------------------

def P(x, r, phi):
    return (x, r*math.cos(phi), r*math.sin(phi))


def obj(name, vs, fs, c, m, props=None):
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.validate(); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    o['wf_status'] = STATUS; o['wf_owner'] = 'work.fiji_drive_architecture'
    for k, v in (props or {}).items():
        o[k] = v
    return o


def annulus(x0, x1, r0, r1, a0=0.0, a1=2*math.pi, n=None):
    full = abs(a1-a0-2*math.pi) < 1e-9
    n = n or max(12, min(160, int((a1-a0)*max(r1, .5)/0.4)))
    vs, fs = [], []
    cnt = n if full else n+1
    for i in range(cnt):
        t = a0+(a1-a0)*i/n
        for x in (x0, x1):
            for r in (r0, r1):
                vs.append(P(x, r, t))
    idx = lambda i, xi, ri: (i % cnt)*4+xi*2+ri
    for i in range(n):
        j = i+1
        fs += [(idx(i, 0, 1), idx(j, 0, 1), idx(j, 1, 1), idx(i, 1, 1)), (idx(i, 0, 0), idx(i, 1, 0), idx(j, 1, 0), idx(j, 0, 0)),
               (idx(i, 0, 0), idx(j, 0, 0), idx(j, 0, 1), idx(i, 0, 1)), (idx(i, 1, 0), idx(i, 1, 1), idx(j, 1, 1), idx(j, 1, 0))]
        if r0 == 0:
            pass
    if not full:
        fs += [(idx(0, 0, 0), idx(0, 0, 1), idx(0, 1, 1), idx(0, 1, 0)), (idx(n, 0, 0), idx(n, 1, 0), idx(n, 1, 1), idx(n, 0, 1))]
    return vs, fs


def slab(x0, x1, r0, r1, phi, t):
    """Thin plate in the radial plane at azimuth phi (vanes, longerons, radiator blades)."""
    tv = (0.0, -math.sin(phi), math.cos(phi)); vs = []
    for x in (x0, x1):
        for r in (r0, r1):
            p = P(x, r, phi)
            for s in (-t/2, t/2):
                vs.append((p[0], p[1]+tv[1]*s, p[2]+tv[2]*s))
    fs = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return vs, fs


def torus_x(x, cy, cz, R, tube, nu=48, nv=10):
    vs, fs = [], []
    for i in range(nu):
        t = 2*math.pi*i/nu
        for j in range(nv):
            p = 2*math.pi*j/nv; rr = R+tube*math.cos(p)
            vs.append((x+tube*math.sin(p), cy+rr*math.cos(t), cz+rr*math.sin(t)))
    for i in range(nu):
        for j in range(nv):
            fs.append((i*nv+j, ((i+1) % nu)*nv+j, ((i+1) % nu)*nv+(j+1) % nv, i*nv+(j+1) % nv))
    return vs, fs


def capsule(x0, x1, cy, cz, a, n=32, m=6):
    """Cylindrical vessel with hemispherical heads along x."""
    prof = [(x0+a-a*math.cos(math.pi/2*k/m), a*math.sin(math.pi/2*k/m)) for k in range(m+1)]
    prof += [(x1-a+a*math.sin(math.pi/2*k/m), a*math.cos(math.pi/2*k/m)) for k in range(m+1)]
    vs, fs = [], []
    for x, r in prof:
        for i in range(n):
            t = 2*math.pi*i/n; vs.append((x, cy+r*math.cos(t), cz+r*math.sin(t)))
    for k in range(len(prof)-1):
        for i in range(n):
            fs.append((k*n+i, k*n+(i+1) % n, (k+1)*n+(i+1) % n, (k+1)*n+i))
    return vs, fs


def cone(apex_x, apex_y, apex_z, direction, half, length, n=40):
    dx, dy, dz = direction; vs = [(apex_x, apex_y, apex_z)]
    # orthonormal frame
    ux = (0.0, 1.0, 0.0) if abs(dx) > .9 else (1.0, 0.0, 0.0)
    cxv = (dy*ux[2]-dz*ux[1], dz*ux[0]-dx*ux[2], dx*ux[1]-dy*ux[0]); nn = math.sqrt(sum(c*c for c in cxv)); u = tuple(c/nn for c in cxv)
    v = (dy*u[2]-dz*u[1], dz*u[0]-dx*u[2], dx*u[1]-dy*u[0])
    R = length*math.tan(half)
    for i in range(n):
        t = 2*math.pi*i/n
        vs.append(tuple(c0+length*d+R*(math.cos(t)*uu+math.sin(t)*vv) for c0, d, uu, vv in zip((apex_x, apex_y, apex_z), direction, u, v)))
    fs = [(0, 1+i, 1+(i+1) % n) for i in range(n)]+[tuple(1+i for i in range(n))[::-1]]
    return vs, fs


def in_wedge(phi):
    a0, a1 = WEDGE
    return 0 <= math.remainder(phi-a0, 2*math.pi) % (2*math.pi) <= a1-a0


# ------------------------------------------------------------------------------------------------------------------------------------
# build
# ------------------------------------------------------------------------------------------------------------------------------------
GROUP_MAT = {'lattice tip blankets': 'tip', 'Fiji lattice bodies': 'lattice', 'field-cage hoop bands': 'coil', 'seed coils': 'seed',
             'forward end plug': 'tip', 'forward shadow shield': 'shield', 'magnetic manifold': 'coil', 'propulsion channels': 'coil',
             'nozzle coils': 'coil', 'thrust longerons': 'structure'}
CUT_RADIAL = {'field-cage hoop bands': 0.35, 'seed coils': 0.15, 'magnetic manifold': 0.3}


def build_ship(scene):
    top = scene.collection
    work = coll('WORK_FDA2', top, 'COLOR_06')            # pink: unapproved stage
    g = {k: coll(f'WORK_FDA2_{k}', work, col) for k, col in (('11_STRUCTURE', 'COLOR_02'), ('12_DRIVE', 'COLOR_01'), ('13_THERMAL', 'COLOR_02'),
                                                              ('14_HABITAT', 'COLOR_04'), ('15_FORWARD', 'COLOR_05'), ('16_SERVICE', 'COLOR_03'))}
    g['13_THERMAL'].color_tag = 'COLOR_02'
    wedge = coll('WORK_FDA2_12_DRIVE_SECTION_WEDGE', g['12_DRIVE'], 'COLOR_01')
    helpers = coll('WORK_FDA2_HELPERS', top)
    field = coll('WORK_FDA2_FIELD', helpers); rays = coll('WORK_FDA2_RAYS', helpers); clear = coll('WORK_FDA2_CLEARANCE', helpers)
    cams = coll('WORK_FDA2_CAMERAS', helpers)

    # 12 drive: every component once
    for c in C:
        m = mat(GROUP_MAT[c['group']]); props = {'fda_group': c['group'], 'fda_tier': c['tier'], 'fda_id': c['id']}
        if c['kind'] == 'vane':
            phi = math.radians(c['az']); target = wedge if in_wedge(phi) else g['12_DRIVE']
            obj(f"FDA2_{c['id']}", *slab(c['x'][0], c['x'][1], c['r'][0], c['r'][1], phi, c['t']), target, m, props)
        elif c['kind'] == 'cyl':
            dr = CUT_RADIAL.get(c['group'], .3)
            obj(f"FDA2_{c['id']}", *annulus(c['x'][0], c['x'][1], c['r'], c['r']+dr, WEDGE[1], WEDGE[0]+2*math.pi), g['12_DRIVE'], m, props)
            obj(f"FDA2_{c['id']}_W", *annulus(c['x'][0], c['x'][1], c['r'], c['r']+dr, WEDGE[0], WEDGE[1]), wedge, m, props)
        elif c['kind'] == 'disc':
            if c['id'] == 'SHIELD':
                x0, x1 = L['shield']['x']; r0, r1 = 0.0, J['drive_masses']['shield_radius_m']
            else:
                x0, x1 = L['plug']['x'][1]-0.3, L['plug']['x'][1]; r0, r1 = c['r']
            obj(f"FDA2_{c['id']}", *annulus(x0, x1, r0, r1, WEDGE[1], WEDGE[0]+2*math.pi), g['12_DRIVE'], m, props)
            obj(f"FDA2_{c['id']}_W", *annulus(x0, x1, r0, r1, WEDGE[0], WEDGE[1]), wedge, m, props)
        elif c['kind'] == 'ring':
            phi = math.radians(c['az']); cy, cz = c['rc']*math.cos(phi), c['rc']*math.sin(phi)
            target = wedge if in_wedge(phi) else g['12_DRIVE']
            obj(f"FDA2_{c['id']}", *torus_x(0.5*(c['x'][0]+c['x'][1]), cy, cz, c['r'], 0.5*(c['x'][1]-c['x'][0])), target, m, props)
    sb = L['service_bay']['x']
    obj('FDA2_SERVICE_BAY', *annulus(sb[0], sb[1], 5.5, 6.5), g['12_DRIVE'], mat('drive_metal'), {'fda_group': 'drive service bay'})

    # 11 structure: thrust ring, casing, Fortress keel
    xr = -135.25; x_fwd = MP['ship_x'][1]; farm = GR['farm_x']
    obj('FDA2_THRUST_RING', *torus_x(xr, 0, 0, 7.6, 0.9), g['11_STRUCTURE'], mat('structure'))
    obj('FDA2_CASING', *annulus(xr, x_fwd-3.0, 6.0, 6.5), g['11_STRUCTURE'], mat('casing'))
    side = 0.9
    for k in range(6):
        phi = math.radians(60*k)
        obj(f'FDA2_FORTRESS_KEEL_{k}', *slab(xr, farm[0], 10-side/2, 10+side/2, phi, side), g['11_STRUCTURE'], mat('structure'),
            {'fda_group': 'Fortress keel (lead load path)'})

    # 13 thermal: HOT blades (FT-15), P13, L2, WARM, LOW (WSI widths), LOW extension
    blades = [math.radians(b) for b in RAD['blades']]
    x0 = RAD['hot_x'][0]; x1 = x0+HOT['hot_length_m']
    for k, phi in enumerate(blades):
        obj(f'FDA2_HOT_BLADE_{k}', *slab(x0, x1, RAD['r_root'], HOT['r_outer_m'], phi, 0.4), g['13_THERMAL'], mat('hot'),
            {'fda_group': 'HOT 2,400 K (FT-15)', 'T_K': 2400})
    obj('FDA2_P13_BULKHEAD', *annulus(x1, x1+1.5, 0.0, 6.1), g['13_THERMAL'], mat('bulkhead'))
    x = x1+1.5
    l2 = RAD['l2_x'][1]-RAD['l2_x'][0]; warm = RAD['warm_x'][1]-RAD['warm_x'][0]; low = RAD['low_x'][1]-RAD['low_x'][0]+GR['low_extension_m']
    for name, length, key, gap in (('L2', l2, 'l2', 0.5), ('WARM', warm, 'warm', 0.5), ('LOW', low, 'low', 0.0)):
        for k, phi in enumerate(blades):
            obj(f'FDA2_{name}_BLADE_{k}', *slab(x, x+length, RAD['r_root'], RAD['r_outer'], phi, 0.3), g['13_THERMAL'], mat(key))
        x += length+gap
    tabs = RAD['low_tabs']
    for k, phi in enumerate(blades):
        obj(f'FDA2_LOW_TAB_{k}', *slab(x, x+(tabs['x'][1]-tabs['x'][0]), tabs['r'][0], tabs['r'][1], phi, 0.3), g['13_THERMAL'], mat('low'))
    x_low_end = x

    # 14 habitat: the two WSI rings (proxy), moved forward with everything forward of HOT
    shift = GR['forward_shift_m']
    for k, xc in enumerate((97.0+shift, 105.5+shift)):
        obj(f'FDA2_HABITAT_RING_{k}', *annulus(xc-3.0, xc+3.0, 26.0, 30.0), g['14_HABITAT'], mat('habitat'),
            {'fda_group': 'habitat ring (WSI-1.1 proxy, unchanged, moved forward)'})
        for s in range(6):
            phi = math.radians(60*s+15)
            obj(f'FDA2_HABITAT_SPOKE_{k}_{s}', *slab(xc-0.6, xc+0.6, 6.5, 26.0, phi, 0.8), g['14_HABITAT'], mat('habitat'))

    # 16 service: T-A farm, stretched
    sp = {'helium-3': 'tank_he3', 'deuterium': 'tank_d', 'hydrogen': 'tank_h'}
    for v in J['wsi_tanks']:
        phi = math.radians(v['az'])
        obj(f"FDA2_TA_{v['id']}", *capsule(farm[0], farm[1], v['R']*math.cos(phi), v['R']*math.sin(phi), v['a']), g['16_SERVICE'],
            mat(sp[v['species']]), {'fda_group': f"T-A vessel {v['id']} ({v['species']})"})

    # 15 forward: Brow (proxy disc)
    obj('FDA2_BROW', *annulus(x_fwd-3.0, x_fwd, 6.0, 45.0), g['15_FORWARD'], mat('forward'), {'fda_group': 'Brow (WSI-1.1 proxy)'})

    # helpers: plasma, field region, rays, clearances
    a = L['plasma_radius_m']; px = L['plasma_x']
    obj('FDA2_PLASMA', *annulus(px[0], px[1], 0.0, a), field, mat('plasma'), {'fda_group': 'plasma column'})
    obj('FDA2_FIELD_REGION', *annulus(px[0]-1.0, px[1]+1.0, 0.0, L['radii']['root']), field, mat('field'), {'fda_group': 'stored-field region'})
    tier_of = {c['group']: c['tier'] for c in C}
    for key, sel in (('ray_hot', 'HOT'), ('ray_lattice', 'LATTICE'), ('ray_cryo', 'CRYO'), ('ray_open', None)):
        cu = bpy.data.curves.new(f'FDA2_RAYS_{key}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.04
        for r in J['rays']:
            t = tier_of.get(r['group'])
            if (sel is None and r['group'] != 'open sky') or (sel is not None and t != sel):
                continue
            s = r['s']; o = r['o']; u = r['u']
            spl = cu.splines.new('POLY'); spl.points.add(1)
            spl.points[0].co = (*o, 1); spl.points[1].co = (o[0]+s*u[0], o[1]+s*u[1], o[2]+s*u[2], 1)
        cu.materials.append(mat(key)); ro = bpy.data.objects.new(f'FDA2_RAYS_{key}', cu); rays.objects.link(ro)
    nz = L['nozzles']
    for azd in nz['az_deg']:
        phi = math.radians(azd)
        obj(f'FDA2_PLUME_KEEPOUT_{azd:.0f}', *cone(nz['x'][0], nz['r_axis']*math.cos(phi), nz['r_axis']*math.sin(phi), (-1, 0, 0),
                                                   math.radians(nz['plume_half_angle_deg']), 160.0), clear, mat('clear'), {'fda_group': 'plume keepout'})
    # shadow cone: from the plasma's aft end through the shield rim, forward
    xs = L['shield']['x'][0]; Rs = J['drive_masses']['shield_radius_m']; d0 = xs-px[0]
    obj('FDA2_SHIELD_SHADOW', *cone(px[0], 0, 0, (1, 0, 0), math.atan(Rs/d0), (x_fwd-px[0])), clear, mat('clear'), {'fda_group': 'shield shadow cone'})
    return dict(work=work, g=g, wedge=wedge, field=field, rays=rays, clear=clear, cams=cams, x_fwd=x_fwd, x_low_end=x_low_end)


def camera(name, c, loc, target, lens=35, ortho=None):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 6000
    if ortho:
        cd.type = 'ORTHO'; cd.ortho_scale = ortho
    o = bpy.data.objects.new(name, cd); c.objects.link(o); o.location = loc
    d = [t-l for t, l in zip(target, loc)]
    import mathutils
    o.rotation_euler = mathutils.Vector(d).to_track_quat('-Z', 'Z').to_euler()
    return o


def light(scene_coll, name, rot, energy=4.0):
    ld = bpy.data.lights.new(name, 'SUN'); ld.energy = energy
    o = bpy.data.objects.new(name, ld); scene_coll.objects.link(o); o.rotation_euler = rot
    return o


def world(scene, strength=0.25):
    w = bpy.data.worlds.new(f'{scene.name}_WORLD'); w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.012, 0.014, 0.02, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = strength
    scene.world = w


def setup(scene, samples):
    scene.render.engine = 'CYCLES'; scene.cycles.samples = samples; scene.cycles.device = 'CPU'
    scene.render.resolution_x, scene.render.resolution_y = A.size; scene.render.film_transparent = False
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'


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


def main():
    J['wsi_tanks'] = json.loads((ROOT/'data/architecture/wsi_1_0.json').read_text())['tanks']['vessels']
    for s in list(bpy.data.scenes)[1:]:
        bpy.data.scenes.remove(s)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    ship = bpy.data.scenes[0]; ship.name = 'FDA2_SHIP'
    B = build_ship(ship)
    setup(ship, A.samples); world(ship)
    sun = light(ship.collection, 'FDA2_SUN', (math.radians(50), math.radians(-25), math.radians(35)))
    x_mid = 0.5*(MP['ship_x'][0]+MP['ship_x'][1]); length = MP['ship_length_m']
    cam_3q = camera('CAM_FDA2_SHIP_3Q', B['cams'], (x_mid-0.62*length, -1.05*length, 0.55*length), (x_mid+0.03*length, 0, -0.02*length), lens=40)
    cam_side = camera('CAM_FDA2_SHIP_SIDE', B['cams'], (x_mid, -1.6*length, 0.0), (x_mid, 0, 0), ortho=length*1.08)
    for c in (B['field'], B['rays'], B['clear']):
        layer_hide(ship, c)
    ship.camera = cam_3q

    # drive section: same collections linked into a new scene (one representation), wedge excluded, field shown
    sec = bpy.data.scenes.new('FDA2_DRIVE_SECTION'); sec.collection.children.link(B['work']); sec.collection.children.link(bpy.data.collections['WORK_FDA2_HELPERS'])
    setup(sec, A.samples); world(sec, 0.35); sec.collection.objects.link(sun)
    for c in (B['rays'], B['clear'], B['wedge']):
        layer_hide(sec, c)
    for k in ('13_THERMAL', '14_HABITAT', '15_FORWARD', '16_SERVICE'):
        layer_hide(sec, B['g'][k])
    xc = 0.5*(L['nozzles']['x'][0]+L['shield']['x'][1]); mid_phi = 0.5*(WEDGE[0]+WEDGE[1])
    cam_sec = camera('CAM_FDA2_DRIVE_SECTION', B['cams'], (xc-28, 62*math.cos(mid_phi), 62*math.sin(mid_phi)+8), (xc+4, 0, 0), lens=40)
    sec.camera = cam_sec

    rays = bpy.data.scenes.new('FDA2_DRIVE_RAYS'); rays.collection.children.link(B['work']); rays.collection.children.link(bpy.data.collections['WORK_FDA2_HELPERS'])
    setup(rays, A.samples); world(rays, 0.2); rays.collection.objects.link(sun)
    for c in (B['wedge'], B['field']):
        layer_hide(rays, c)
    for k in ('14_HABITAT', '15_FORWARD', '16_SERVICE'):
        layer_hide(rays, B['g'][k])
    cam_rays = camera('CAM_FDA2_DRIVE_RAYS', B['cams'], (xc-120, -150, 90), (xc+10, 0, 0), lens=35)
    rays.camera = cam_rays

    note = bpy.data.texts.new('README_FDA2')
    note.write(__doc__+'\nGenerated from phase2/results/layout.json. Values: phase2/REPORT_P2.md. Status: '+STATUS+'\n')

    if not A.no_approved and SHIP_BLEND.exists():
        appr = bpy.data.scenes.new('WSI_1_1_APPROVED')
        with bpy.data.libraries.load(str(SHIP_BLEND), link=False) as (src, dst):
            dst.collections = [c for c in src.collections if c.startswith('GEN_')][:1]
        gen = dst.collections[0]; appr.collection.children.link(gen)
        for _ in range(6):                                  # make every linked library datablock local: one self-contained file
            n = 0
            for attr in ('collections', 'objects', 'meshes', 'curves', 'materials', 'node_groups', 'actions', 'images', 'texts', 'lights',
                         'cameras', 'fonts'):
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
        for c in gen.children_recursive:
            if c.name.split('.')[0] in ('40_SIM_RIG', '30_CAMERAS', '20_HUMAN_SCALE'):
                layer_hide(appr, c)
        setup(appr, A.samples); world(appr); appr.collection.objects.link(sun)
        cam_a = camera('CAM_WSI_SIDE', B['cams'], (x_mid, -1.6*length, 0.0), (x_mid, 0, 0), ortho=length*1.08)
        appr.camera = cam_a
        comp = bpy.data.scenes.new('COMPARE'); setup(comp, A.samples); world(comp); comp.collection.objects.link(sun)
        comp.collection.children.link(B['work'])
        inst = bpy.data.objects.new('WSI_1_1_INSTANCE', None); inst.instance_type = 'COLLECTION'; inst.instance_collection = gen
        inst.location = (0, 0, -150); comp.collection.objects.link(inst)
        cam_c = camera('CAM_COMPARE_SIDE', B['cams'], (x_mid, -2.2*length, -75), (x_mid, 0, -75), ortho=length*1.12)
        comp.camera = cam_c
        comp.collection.children.link(bpy.data.collections['WORK_FDA2_HELPERS'])
        for c in (B['field'], B['rays'], B['clear']):
            layer_hide(comp, c)
    if bpy.context.window_manager.windows:
        bpy.context.window_manager.windows[0].scene = ship
    A.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(A.out), compress=True)
    print('SAVED', A.out)
    if A.render:
        A.render.mkdir(parents=True, exist_ok=True)
        for sc, cam, name in ((ship, cam_3q, 'fda2_ship_3q'), (ship, cam_side, 'fda2_ship_side'), (sec, cam_sec, 'fda2_drive_section'),
                              (rays, cam_rays, 'fda2_drive_rays')) + ((((bpy.data.scenes['COMPARE'], bpy.data.scenes['COMPARE'].camera, 'fda2_compare'),) if 'COMPARE' in bpy.data.scenes else ())):
            sc.camera = cam; sc.render.filepath = str(A.render/f'{name}.png')
            bpy.ops.render.render(write_still=True, scene=sc.name)
            print('RENDERED', name, flush=True)
        ship.camera = cam_3q


main()
