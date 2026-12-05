"""WSI-1.1 review file (owner brief 2026-12-03 20:58Z, deliverable 15): the built WSI-1.1 production ship (16,379 t, 355.99 m) with one
pink overlay, WORK_WSI_11, that shows what the owner has to judge and nothing to run:

- WORK_WSI_OPEN_CLASHES   OPEN clashes of data/architecture/clashes.toml (none after CL-09: the collection stays empty)
- WORK_WSI_R9_ZONES       the R9 damage zones: S-AFT (green, DC-3/DC-4 survivable with the R9-A stops) and S-HUB (red, DC-5 residual risk,
                          owner R9-OD1) as wire cylinders round the spine
- WORK_WSI_DESIGNED       the same for the designed contacts (PENETRATION, MOUNT; CL-01..03, CL-10..12), amber
- WORK_WSI_SHIELD_SHADOW  the forward shield's shadow cylinder r 37.0 m (DEV-11): what pokes through it is the PSA collar (WSI-P22)
- WORK_WSI_CREW_ROUTE     the HUM-001 suited route as 0.7 m tubes (the protected invariant the route clip and relocations keep clear)
- cameras                 whole ship, hub services and crew ports, storm shelter and storeroom, airlock and dock portals, aft radiator
                          datum frame, collar inside the shield shadow

Production GEN content is untouched. Libraries and images are packed so the file opens on its own.

    /snap/bin/blender -b assets/wayfarer/WF_WAYFARER_001.blend --python work/wayfarer-systems-integration/wsi/make_review_hardening.py
"""
from fnmatch import fnmatch
import math
import sys
import tomllib
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(bpy.data.filepath).resolve().parents[2]
W = ROOT/'work'/'wayfarer-systems-integration'
OUT = W/'REVIEW_WSI_11.blend'
for _q in (ROOT/'src/wayfarer', ROOT/'tools'):
    sys.path.insert(0, str(_q))
from spec import load  # noqa: E402
import human_entry  # noqa: E402

S = load(ROOT)[0]
PINK = 'COLOR_06'


def mat(name, rgb, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, alpha); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    if b:
        b.inputs['Base Color'].default_value = (*rgb, 1.0); b.inputs['Emission Color'].default_value = (*rgb, 1.0)
        b.inputs['Emission Strength'].default_value = 0.6; b.inputs['Alpha'].default_value = alpha
    if alpha < 1.0:
        m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    return m


def coll(name, parent):
    c = bpy.data.collections.new(name); parent.children.link(c); c.color_tag = PINK
    return c


def mesh_obj(name, bm, c, m, props=None):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    for k, v in (props or {}).items():
        o[k] = v
    return o


def placed(patterns):
    """(name, world bounds, world BVH) of every evaluated mesh or curve instance whose name matches a register pattern; the vehicle file
    instances its linked asset collections, so the BVH is built while iterating (instance objects are only valid inside the loop)."""
    out = []
    for it in bpy.context.evaluated_depsgraph_get().object_instances:
        o = it.object
        if o.type not in {'MESH', 'CURVE'} or not any(fnmatch(o.name, q) for q in patterns):
            continue
        mw = it.matrix_world.copy()
        try:
            me = o.to_mesh()
        except RuntimeError:
            continue
        if me is not None and me.polygons:
            v = [mw @ q.co for q in me.vertices]; f = [tuple(pl.vertices) for pl in me.polygons]
            out.append((o.name, Vector([min(q[i] for q in v) for i in range(3)]), Vector([max(q[i] for q in v) for i in range(3)]),
                        (BVHTree.FromPolygons(v, f), v, f)))
        o.to_mesh_clear()
    return out


def markers(c, clash, m, objs):
    A = [o for o in objs if any(fnmatch(o[0], p) for p in clash['a'])]
    B = [o for o in objs if any(fnmatch(o[0], p) for p in clash['b'])]; n = 0
    for a, la, ha, ea in A:
        for b, lb, hb, eb in B:
            if a == b:
                continue
            lo = Vector([max(la[i], lb[i]) for i in range(3)]); hi = Vector([min(ha[i], hb[i]) for i in range(3)])
            if any(lo[i] > hi[i] for i in range(3)):
                continue
            ta, tb = ea, eb
            hits = ta[0].overlap(tb[0])
            if not hits:
                continue
            pts = [sum((ta[1][k] for k in ta[2][i]), Vector())/len(ta[2][i]) for i, _ in hits[:200]]
            cen = sum(pts, Vector())/len(pts); r = max(0.3, min(1.5, max((q-cen).length for q in pts)))
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r); bmesh.ops.translate(bm, vec=cen, verts=bm.verts)
            mesh_obj(f'WSI_{clash["id"]}_{n:03d}', bm, c, m, {'clash': clash['id'], 'kind_clash': clash['kind'], 'problem': clash['problem'],
                                                              'a': a, 'b': b, 'overlapping_faces': len(hits)}).show_in_front = True
            n += 1
    return n


def tube(bm, p0, p1, r, sides=12):
    d = Vector(p1)-Vector(p0); L = d.length
    if L < 1e-6:
        return
    g = bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r, radius2=r, depth=L)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    bmesh.ops.rotate(bm, verts=g['verts'], cent=(0, 0, 0), matrix=q.to_matrix())
    bmesh.ops.translate(bm, verts=g['verts'], vec=(Vector(p0)+Vector(p1))/2)


def camera(c, name, loc, target, lens=35):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 4000
    o = bpy.data.objects.new(name, cd); c.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def main():
    reg = tomllib.loads((ROOT/'data/architecture/clashes.toml').read_text())['clash']
    objs = placed({q for cl in reg for q in cl['a']+cl['b']})
    top = bpy.data.collections.new('WORK_WSI_11'); bpy.context.scene.collection.children.link(top); top.color_tag = PINK
    reg = tomllib.loads((ROOT/'data/architecture/clashes.toml').read_text())['clash']
    c_open = coll('WORK_WSI_OPEN_CLASHES', top); c_des = coll('WORK_WSI_DESIGNED', top)
    red = mat('WSI_REVIEW_OPEN', (0.95, 0.05, 0.1)); amber = mat('WSI_REVIEW_DESIGNED', (1.0, 0.6, 0.05))
    counts = {}
    for cl in reg:
        counts[cl['id']] = markers(c_open if cl['kind'] == 'OPEN' else c_des, cl, red if cl['kind'] == 'OPEN' else amber, objs)
    print('WSI review markers', counts)
    # shield shadow (DEV-11 limit r 37.0 m) from the shield's aft face to the stern
    c_sh = coll('WORK_WSI_SHIELD_SHADOW', top); L = 400.0
    bm = bmesh.new(); g = bmesh.ops.create_cone(bm, cap_ends=False, segments=96, radius1=37.0, radius2=37.0, depth=L)
    bmesh.ops.rotate(bm, verts=g['verts'], cent=(0, 0, 0), matrix=Vector((0, 0, 1)).rotation_difference(Vector((1, 0, 0))).to_matrix())
    o = mesh_obj('WSI_Shield_Shadow_r37', bm, c_sh, mat('WSI_REVIEW_SHADOW', (0.3, 0.6, 1.0), 0.12), {'deviation': 'DEV-11', 'problem': 'WSI-P22'})
    o.display_type = 'WIRE'; o.hide_render = True
    # HUM-001 suited route
    c_rt = coll('WORK_WSI_CREW_ROUTE', top); green = mat('WSI_REVIEW_ROUTE', (0.1, 0.9, 0.4), 0.35); n = 0
    for name, parts in human_entry.route_bodies(S).items():          # name -> [(zone, polyline)]; suited envelope 0.7 m
        bm = bmesh.new()
        for zone, pts in parts:
            for p0, p1 in zip(pts[::4], pts[4::4]):
                tube(bm, p0, p1, 0.35, 8)
        mesh_obj(f'WSI_Route_{name}', bm, c_rt, green, {'route': name, 'envelope_m': 0.7}).show_in_front = True; n += 1
    print('route segments', n)
    # R9 zones (WSI frame S-AFT -87.25..93.6, S-HUB 93.6..109.25; production X = WSI X + dx)
    import architecture
    dx = architecture.dx(S); c_r9 = coll('WORK_WSI_R9_ZONES', top)
    for name, (a, b), rgb in (('S_AFT_DC3_DC4_survivable_R9A', (-87.25, 93.6), (0.1, 0.8, 0.3)), ('S_HUB_DC5_residual_risk_R9OD1', (93.6, 109.25), (0.95, 0.1, 0.1))):
        bm = bmesh.new(); g = bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=4.5, radius2=4.5, depth=b-a)
        bmesh.ops.rotate(bm, verts=g['verts'], cent=(0, 0, 0), matrix=Vector((0, 0, 1)).rotation_difference(Vector((1, 0, 0))).to_matrix())
        bmesh.ops.translate(bm, verts=g['verts'], vec=((a+b)/2+dx, 0, 0))
        o = mesh_obj(f'WSI_R9_{name}', bm, c_r9, mat(f'WSI_REVIEW_{name[:5]}', rgb, 0.2), {'wsi_x': [a, b], 'radius_m': 4.5})
        o.display_type = 'WIRE'; o.hide_render = True
    c_cam = coll('WORK_WSI_CAMERAS', top)
    D = -7.02655                                   # WSI-1.1 frame: 7.027 m aft of the WSI-1.0 cameras
    cams = [camera(c_cam, 'WSI_CAM_Whole_Ship', (170, -460, 170), (0, 0, 0), 35),
            camera(c_cam, 'WSI_CAM_Farm_Stretch_Brow', (175, -150, 70), (130, 0, 0), 30),
            camera(c_cam, 'WSI_CAM_Hub_Services_Crew_Ports_Hatches', (70.5+D, -5.5, 4.5), (70.5+D, 0, 0.6), 24),
            camera(c_cam, 'WSI_CAM_Refuge_Store_Shelter_Storeroom_KBraces', (92+D, -16, 9), (84+D, 0, 0), 26),
            camera(c_cam, 'WSI_CAM_Airlock_Dock_Portals', (124+D, -24, 12), (106+D, 0, 0), 30),
            camera(c_cam, 'WSI_CAM_Radiator_Datum_Frame', (-62+D, -24, 14), (-79.3+D, 0, 0), 30),
            camera(c_cam, 'WSI_CAM_R9_Spine_Zones', (20, -90, 40), (30, 0, 0), 30)]
    bpy.context.scene.camera = cams[0]
    if bpy.data.libraries:
        bpy.ops.file.pack_libraries()
    print('packed libraries', sum(1 for l in bpy.data.libraries if l.packed_file), 'of', len(bpy.data.libraries))
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT), copy=True, compress=True)
    print('saved', OUT, 'libraries', len(bpy.data.libraries))


main()
