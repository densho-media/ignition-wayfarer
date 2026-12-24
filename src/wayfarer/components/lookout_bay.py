"""LOOK-001: the lookout (lookout) as meshes on its ring: the bay's lining, recliners, ledge and rails, the skylight and its shutters."""
import bmesh

import lookout
import rotor_interface
from common import material, mesh
from helm import _merged, _solid, finishes

BEVEL_M = {'cushion': 0.025, 'locker': 0.006, 'cover': 0.006, 'bezel': 0.003, 'frame': 0.004, 'window_frame': 0.008, 'shutter': 0.008}
BASIS = 'PROTOTYPE LOOK-001: a new space, its place, form and fittings are design choices'


def _paint():
    return dict(finishes(), ceiling=material('Interior_Overhead', (.62, .64, .66)), rail=material('CircRail', (.85, .62, .12)),
                window_frame=material('LookoutFrame', (.20, .22, .25)), glass=material('LookoutGlass', (.60, .78, .82), 0, .02),
                shutter=material('LookoutShutter', (.62, .63, .62)))


def _placed(s, q):
    if q['shape'] == 'arc':
        return rotor_interface.solid(*q['u'], *q['r'], *q['t'])
    vertices, faces = _solid(q)
    return [lookout.point(s, *v) for v in vertices], faces


def build(c, s, parent):
    _, failures = lookout.check(s)
    if failures:
        raise ValueError(f'LOOK-001 fit screen failed: {failures}')
    paint = _paint()
    for name, part in lookout.parts(s).items():
        obj = mesh(c, name, *_merged([_placed(s, q) for q in part['solids']]), paint[part['finish']], kind=part['kind'])
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        width = BEVEL_M.get(part['finish'])
        if width:
            bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.is_manifold and e.calc_face_angle() > 0.5], offset=width, segments=2, affect='EDGES', clamp_overlap=True)
        bm.to_mesh(obj.data)
        bm.free()
        obj.parent = parent
        obj['role'] = part['role']
        obj['evidence_ref'] = 'ring_circulation_direction'
        obj['geometry_basis'] = BASIS
        if part['kind'] == 'lookout_window':
            obj['engineering_status'] = 'OPEN: hoop strength round the opening, seals, glass life, shutter drive, balance trim'
