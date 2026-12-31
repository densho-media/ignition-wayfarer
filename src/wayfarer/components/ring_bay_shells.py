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
ROUND_SIDES = 48
MESHES = {}


def paint():
    return dict(_paint(), panel=material('CircWall', (.70, .74, .72)), safety_panel=material('CircPortal', (.46, .52, .55)))


def _beside_axis(u, t, r, reach, turn):
    """A point beside the line that runs from the ring's axis through (u, angle t): reach away from it, turned from the bow toward growing angles."""
    across = reach*math.sin(turn)
    return u+reach*math.cos(turn), r*math.cos(t)-across*math.sin(t), r*math.sin(t)+across*math.cos(t)


def _circle(u, t, r, radius):
    return [_beside_axis(u, t, r, radius, math.tau*k/ROUND_SIDES) for k in range(ROUND_SIDES)]


def _bands_between(loops, closed):
    n = len(loops[0])
    pairs = list(zip(range(len(loops)), range(1, len(loops))))+([(len(loops)-1, 0)] if closed else [])
    return [(a*n+k, a*n+(k+1) % n, b*n+(k+1) % n, b*n+k) for a, b in pairs for k in range(n)]


def _pipe(floor, q):
    """A round body about the line toward the ring's axis; an inner radius of nothing makes it a disc."""
    (inner, outer), (low, high) = q['radii'], q['height']
    at = lambda radius, h: _circle(q['u'], q['t'], floor-h, radius)
    if inner:
        loops = [at(inner, low), at(outer, low), at(outer, high), at(inner, high)]
        return sum(loops, []), _bands_between(loops, True)
    loops, n = [at(outer, low), at(outer, high)], ROUND_SIDES
    return sum(loops, []), _bands_between(loops, False)+[tuple(reversed(range(n))), tuple(range(n, 2*n))]


def _spoke(floor, q):
    middle = (q['height'][0]+q['height'][1])/2
    ends = (_beside_axis(q['u'], q['t'], floor-middle, reach, q['turn']) for reach in (-q['reach'], q['reach']))
    return cylinder_mesh(*ends, (q['height'][1]-q['height'][0])/2, 8)


def _pierced(floor, q):
    """A plate that follows the ring, with a round hole: the hole's points each look out to the point of the plate's edge behind them."""
    (u0, u1), (t0, t1), (hole_u, hole_t, radius) = q['u'], q['t'], q['hole']
    corners = sorted(math.atan2((t-hole_t)*floor, u-hole_u) % math.tau for u in (u0, u1) for t in (t0, t1))
    turns = sorted(corners+[math.tau*(k+0.5)/ROUND_SIDES for k in range(ROUND_SIDES)])
    loops = []
    for r, wide in ((q['r'][0], False), (q['r'][0], True), (q['r'][1], True), (q['r'][1], False)):
        loop = []
        for turn in turns:
            c, along = math.cos(turn), math.sin(turn)
            reach = min(((u1 if c > 0 else u0)-hole_u)/c if abs(c) > 1e-9 else math.inf, ((t1 if along > 0 else t0)-hole_t)*floor/along if abs(along) > 1e-9 else math.inf)
            reach = reach if wide else radius
            loop.append(ring_circulation.radial(hole_u+reach*c, r, hole_t+reach*along/(floor if wide else r)))
        loops.append(loop)
    return sum(loops, []), _bands_between(loops, True)


ROUND = {'pipe': _pipe, 'spoke': _spoke, 'pierced': _pierced}


def _placed(s, q):
    floor = ring_circulation.floor_r(s)
    if q['shape'] == 'arc':
        t0, t1 = q['t']
        return habitat_ring.ring_solid(*q['u'], *q['r'], t0, t1, max(1, math.ceil(math.degrees(t1-t0)/FACET_DEG)))
    if q['shape'] in ROUND:
        return ROUND[q['shape']](floor, q)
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
