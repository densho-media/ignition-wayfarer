"""Builds work/primary-structural-architecture/REVIEW_PSA_PHASE3.blend: the approved ship with the PSA Phase III lead (and the
compared variants, hidden) in WORK_ collections, one collection per review view, a framed camera, packed.

    /snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --python work/primary-structural-architecture/phase3/make_review_p3.py

Reads results/p3_review/*.json (post3.py). Production GEN_ content is untouched (only hidden where a WORK view replaces it).
"""
import json
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(bpy.path.abspath('//')).resolve() if bpy.data.filepath else Path.cwd()
ROOT = Path(__file__).resolve().parents[3]
WD = ROOT / 'work' / 'primary-structural-architecture'
RES = WD / 'results' / 'p3_review'
OUTF = WD / 'REVIEW_PSA_PHASE3.blend'
PINK = 'COLOR_06'
LEAD = 'D_byp_ring_HM_lead'

FAM_COL = {'rail': (0.85, 0.35, 0.2), 'trans': (0.85, 0.35, 0.2), 'ring': (0.6, 0.1, 0.1), 'pickup': (0.6, 0.1, 0.1), 'frame': (0.55, 0.55, 0.6),
           'modframe': (0.95, 0.75, 0.2), 'diag': (0.4, 0.6, 0.85), 'tie': (0.5, 0.5, 0.5), 'cone': (0.9, 0.2, 0.6), 'hubcone': (0.9, 0.2, 0.6),
           'spine': (0.2, 0.8, 0.5), 'hub': (0.2, 0.8, 0.5), 'collar': (0.6, 0.4, 0.9), 'keel': (0.85, 0.35, 0.2), 'deck': (0.95, 0.55, 0.1), 'guide': (0.3, 0.85, 0.85), 'slide': (0.5, 0.5, 0.5), 'iface': (0.3, 0.3, 0.3)}
MAT_COL = {'AL6061': (0.75, 0.78, 0.82), 'AL5083': (0.55, 0.62, 0.72), 'TI64': (0.55, 0.45, 0.85), 'ALAL2O3F': (0.95, 0.7, 0.25), 'CFPEEK': (0.12, 0.12, 0.14), 'CFRPHM': (0.1, 0.1, 0.12), 'FCNT': (0.3, 0.1, 0.4), 'IFACE': (0.3, 0.3, 0.3)}


def mat(name, rgb, alpha=1.0, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1.0); b.inputs['Alpha'].default_value = alpha
    if emit:
        b.inputs['Emission Color'].default_value = (*rgb, 1.0); b.inputs['Emission Strength'].default_value = emit
    m.diffuse_color = (*rgb, alpha)
    if alpha < 1:
        m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    return m


def coll(name, parent, color=PINK, hide=False):
    c = bpy.data.collections.new(name); parent.children.link(c); c.color_tag = color
    if hide:
        lc = find_layer(bpy.context.view_layer.layer_collection, name); lc.hide_viewport = True; c.hide_render = True
    return c


def find_layer(lc, name):
    if lc.collection.name == name:
        return lc
    for ch in lc.children:
        r = find_layer(ch, name)
        if r:
            return r


def tubes(name, segs, c, m, sides=8):
    """One mesh object of many cylinders: segs = [(p0, p1, r)]."""
    bm = bmesh.new()
    for p0, p1, r in segs:
        p0, p1 = Vector(p0), Vector(p1); d = p1-p0; L = d.length
        if L < 1e-6:
            continue
        q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        M = Matrix.Translation((p0+p1)/2) @ q
        bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r, radius2=r, depth=L, matrix=M)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(m)
    o = bpy.data.objects.new(name, me); c.objects.link(o); o['wf_owner'] = 'work.psa_phase3'
    return o


def box(name, ctr, size, c, m):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(ctr) @ Matrix.Diagonal((*size, 1.0)))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); c.objects.link(o); return o


def p(x, r, az):
    t = math.radians(az); return (x, r*math.cos(t), r*math.sin(t))


def bins(members, key, edges, cols, nodes, label, c, rmin=0.04, scale_r=1.0, disp=None, dscale=0.0):
    groups = {}
    for mbr in members:
        v = key(mbr)
        if v is None:
            continue
        k = sum(1 for e in edges if v > e)
        a = Vector(nodes[mbr['a']]); b = Vector(nodes[mbr['b']])
        if disp is not None:
            a = a+Vector(disp[mbr['a']])*dscale; b = b+Vector(disp[mbr['b']])*dscale
        groups.setdefault(k, []).append((a, b, max(rmin, mbr['r']*scale_r)))
    for k, segs in sorted(groups.items()):
        lo = edges[k-1] if k else None; hi = edges[k] if k < len(edges) else None
        nm = f'{label}_{"" if lo is None else f"{lo:g}"}..{"" if hi is None else f"{hi:g}"}'
        tubes(nm, segs, c, mat('P3_'+nm, cols[k]))


def ramp(n, a=(0.15, 0.35, 0.9), b=(0.9, 0.9, 0.9), c_=(0.9, 0.15, 0.1)):
    out = []
    for i in range(n):
        t = i/(n-1)
        if t < 0.5:
            u = t/0.5; out.append(tuple(a[j]+(b[j]-a[j])*u for j in range(3)))
        else:
            u = (t-0.5)/0.5; out.append(tuple(b[j]+(c_[j]-b[j])*u for j in range(3)))
    return out




FS_COL = {'NOMINAL': (0.2, 0.75, 0.3), 'REDUCED': (0.95, 0.85, 0.2), 'COAST': (0.95, 0.55, 0.1), 'SHUTDOWN-ONLY': (0.9, 0.25, 0.1),
          'CATASTROPHIC': (0.6, 0.0, 0.6)}


def build_variant(d, root, hide):
    nodes = d['nodes']; mem = d['members']; T = d['tag']
    top = coll(f'WORK_PSA_P3_{T}', root, hide=hide)
    def V(name, h=True):
        return coll(f'WORK_{T[:14]}_{name}', top, hide=h)
    c = V('01_structure_by_family', h=False)
    for fam, rgb in FAM_COL.items():
        segs = [(nodes[m['a']], nodes[m['b']], max(0.04, m['r'])) for m in mem if m['fam'] == fam]
        if segs:
            tubes(f'{T}_fam_{fam}', segs, c, mat('P3_fam_'+fam, rgb))
    c = V('02_materials')
    for mid, rgb in MAT_COL.items():
        segs = [(nodes[m['a']], nodes[m['b']], max(0.04, m['r'])) for m in mem if m['mat'] == mid]
        if segs:
            tubes(f'{T}_mat_{mid}', segs, c, mat('P3_mat_'+mid, rgb))
    c = V('03_axial_force_departure_MN')
    bins(mem, lambda m: m['N'], [-8, -4, -2, -0.5, 0.5, 2, 4], ramp(8, (0.9, 0.1, 0.1), (0.85, 0.85, 0.85), (0.1, 0.3, 0.95)), nodes, f'{T}_N', c)
    c = V('04_utilisation')
    bins(mem, lambda m: m['util'] if m['mat'] != 'IFACE' else None, [0.5, 0.75, 0.9, 1.0], ramp(5, (0.2, 0.6, 0.3), (0.95, 0.85, 0.2), (0.9, 0.1, 0.1)), nodes, f'{T}_util', c)
    if d.get('buckle'):
        c = V(f'05_critical_buckling_mode_lambda_{d["lam"]:.2f}_x8m')
        bins(mem, lambda m: 0, [], [(0.9, 0.3, 0.6)], nodes, f'{T}_buckle', c, rmin=0.06, disp=d['buckle'], dscale=8.0)
    c = V(f'06_first_bending_mode_{d["f1"]:.3f}Hz_x8m')
    bins(mem, lambda m: 0, [], [(0.3, 0.6, 0.95)], nodes, f'{T}_mode1', c, rmin=0.06, disp=d['mode1'], dscale=8.0)
    if d.get('failsafe'):
        c = V('07_failsafe_joint_class')
        bins(mem, lambda m: 0, [], [(0.4, 0.4, 0.45)], nodes, f'{T}_fs_base', c, rmin=0.03, scale_r=0.5)
        for kind in ('joint', 'split', 'local'):
            for cls, rgb in FS_COL.items():
                pts = [(nodes[int(n)], Vector(nodes[int(n)])+Vector((0.01, 0, 0)), {'joint': 1.2, 'split': 0.8, 'local': 2.5}[kind])
                       for n, v in d['failsafe'].items() if v.get(kind) == cls]
                if pts:
                    tubes(f'{T}_fs_{kind}_{cls}', pts, c, mat(f'P3_fs_{cls}', rgb, alpha=0.7), sides=12)
    c = V('08_MRU_corridor_az270')
    q = d['mru']; tubes(f'{T}_MRU_envelope', [(p(q['x'][0], q['r'], q['az']), p(q['x'][1], q['r'], q['az']), q['half'])], c,
                        mat('P3_mru', (0.2, 0.8, 0.9), alpha=0.35), sides=12)
    c = V('09_WSI_bodies')
    for i, bd in enumerate(d['bodies']):
        if bd['kind'] == 'vessel' and 'R' in bd and bd['cls'] != 'PROPELLANT':
            tubes(f'WSI_{i:02d}_{bd["name"][:40]}', [(p(bd['x0'], bd['R'], bd['az']), p(bd['x1'], bd['R'], bd['az']), bd['a'])], c,
                  mat('P3_vessel', (0.4, 0.6, 0.95), alpha=0.25), sides=24)
        elif bd['kind'] not in ('vessel',):
            r = max(0.4, (bd['m_t'])**(1/3)*0.35)
            tubes(f'WSI_{i:02d}_{bd["name"][:40]}_{bd["m_t"]:.0f}t', [(bd['c'], Vector(bd['c'])+Vector((0.01, 0, 0)), r)], c,
                  mat('P3_body', (0.95, 0.7, 0.3), alpha=0.6), sides=12)
    return top


def note(root, ds):
    c = coll('WORK_PSA_P3_00_README', root)
    lines = ['PSA PHASE III REVIEW (STUDY / NONCANON, NOT APPROVED)', 'WSI-0.1 point, thrust at the four nozzle pickups']
    for d in ds:
        lines.append(f"{d['tag']}: {d['structure_t']:.0f} t, lambda {d['lam']:.2f}, f1 {d['f1']:.3f} Hz (departure)")
    lines += ['Toggle the WORK_ view collections (01 shown). Production structure and radiators hidden, never deleted.',
              '03 red compression / blue tension  04 utilisation (red > 1)  05/06 mode shapes scaled to 8 m',
              '07 fail-safe class: green nominal, yellow reduced, orange coast, red shutdown-only, violet catastrophic',
              '   large sphere whole joint, small sphere split fitting, very large local damage r 2.5 m']
    cu = bpy.data.curves.new('P3_readme', 'FONT'); cu.body = '\n'.join(lines); cu.size = 4.0
    o = bpy.data.objects.new('P3_README', cu); c.objects.link(o); o.location = (-140.0, 0.0, 60.0); o.rotation_euler = (math.radians(90), 0, 0)
    o.data.materials.append(mat('P3_text', (1, 1, 1), emit=1.0))


def camera(root):
    c = coll('WORK_PSA_P3_cameras', root)
    cam = bpy.data.cameras.new('P3_CAM'); cam.lens = 30; cam.clip_end = 5000
    o = bpy.data.objects.new('P3_CAM_three_quarter', cam); c.objects.link(o)
    o.location = (150.0, -260.0, 140.0)
    d = Vector((20.0, 0.0, 0.0))-o.location; o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = o


def main():
    root = coll('WORK_PSA_PHASE3', bpy.context.scene.collection)
    ds = [json.loads(f.read_text()) for f in sorted(RES.glob('*.json'))]
    ds.sort(key=lambda d: d['tag'] != LEAD)
    note(root, ds)
    for d in ds:
        build_variant(d, root, hide=(d['tag'] != LEAD))
    camera(root)
    for c in bpy.data.collections:
        if any(c.name.startswith(k) for k in ('11_STRUCTURE', '13_THERMAL')):
            lc = find_layer(bpy.context.view_layer.layer_collection, c.name)
            if lc:
                lc.hide_viewport = True
            c.hide_render = True
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTF), compress=True)
    print('saved', OUTF)


main()
