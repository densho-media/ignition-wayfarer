"""RING-BAYS: every opened bay's shell and its front, and the shut fronts of the closed bays (ring_bays), as meshes on their ring. Bays of one
shape share their meshes: a mesh is built about the angle zero and its object is turned to the bay's place."""
import math

import bmesh
import bpy

import habitat_ring
import ring_bays
import ring_circulation
from common import cylinder_mesh, material, mesh, tag
from helm import _merged, _solid
from lookout_bay import _paint

BEVEL_M = {'cover': 0.004, 'bezel': 0.003, 'frame': 0.003, 'safety': 0.003}
BASIS = 'PROTOTYPE RING-BAYS: place and size from the checked bay plan (issue 377); form and fittings are design choices'
FACET_DEG = ring_circulation.STEP_DEG
MESHES = {}


def paint():
    return dict(_paint(), panel=material('CircWall', (.70, .74, .72)), safety_panel=material('CircPortal', (.46, .52, .55)))


def _placed(s, q):
    floor = ring_circulation.floor_r(s)
    if q['shape'] == 'arc':
        t0, t1 = q['t']
        return habitat_ring.ring_solid(*q['u'], *q['r'], t0, t1, max(1, math.ceil(math.degrees(t1-t0)/FACET_DEG)))
    if q['shape'] == 'disc':
        a, b = ((q['u'], floor-h, q['along']) for h in q['height'])
        return cylinder_mesh(a, b, q['radius'], q['sides'])
    vertices, faces = _solid(q)
    return [(u, floor-h, along) for u, h, along in vertices], faces


def _tidy(obj, bevel_m):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel_m:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.is_manifold and e.calc_face_angle() > 0.5], offset=bevel_m, segments=1, affect='EDGES', clamp_overlap=True)
    bm.to_mesh(obj.data)
    bm.free()


def _build_mesh(c, s, name, finishes, solids_by_finish, kind, bevel_m):
    vertices, faces, slots = [], [], []
    for slot, solids in enumerate(solids_by_finish.values()):
        vs, fs = _merged([_placed(s, q) for q in solids])
        faces += [tuple(len(vertices)+i for i in f) for f in fs]
        vertices += vs
        slots += [slot]*len(fs)
    obj = mesh(c, name, vertices, faces, None, kind=kind)
    for finish in solids_by_finish:
        obj.data.materials.append(finishes[finish])
    obj.data.polygons.foreach_set('material_index', slots)
    _tidy(obj, bevel_m)
    return obj


def _put(c, s, parent, place, name, key, finishes, solids_by_finish, kind, bevel_m=0.0):
    data = MESHES.get(key)
    try:
        obj = tag(bpy.data.objects.new(name, data), name, kind) if data else None
    except ReferenceError:
        obj = None
    if obj is None:
        obj = _build_mesh(c, s, name, finishes, solids_by_finish, kind, bevel_m)
        MESHES[key] = obj.data
    else:
        c.objects.link(obj)
    obj.rotation_euler.x = place['middle']
    obj.parent = parent
    obj['bay_id'] = place['id']
    obj['evidence_ref'] = 'ring_circulation_direction'
    obj['geometry_basis'] = BASIS
    return obj


def build(c, s, parent, ring):
    _, failures = ring_bays.check(s)
    if failures:
        raise ValueError(f'RING-BAYS fit screen failed: {failures}')
    finishes = paint()
    MESHES.clear()
    for place in ring_bays.opened(s, ring):
        shape = ring_bays.shape_of(place)
        for part, q in ring_bays.parts(s, place).items():
            obj = _put(c, s, parent, place, f"{place['object']}_{part}", (shape, part), finishes, {q['finish']: q['solids']}, q['kind'], BEVEL_M.get(q['finish'], 0.0))
            obj['role'] = q['role']
        for leaf in ring_bays.front_parts(s, place):
            obj = _put(c, s, parent, place, leaf['object'], (shape, 'Front', leaf['number']), finishes, leaf['solids'], 'ring_bay_front')
            obj.scale = (1.0, leaf['parked_scale'], leaf['parked_scale'])
            obj['role'] = 'leaf of the bay\'s front, parked open; it slides down and latches when the rings stop'
            obj['engineering_status'] = 'OPEN: guides, drive, seals and latches'
    for place in ring_bays.shut(s, ring):
        obj = _put(c, s, parent, place, f"{place['object']}_Shut_Front", (place['length_m'].__round__(4), 'Shut'), finishes, ring_bays.shut_front(s, place), 'ring_bay_shut_front')
        obj['role'] = 'shut front of a bay that is not open yet'
