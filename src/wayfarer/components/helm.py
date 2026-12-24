"""HELM-001: the helm room (helm_room) as meshes in WF_SERVICE: the pressure shell opened by the trunk port, the lining, couches, consoles,
racks, screens and lights, and the hatch leaf driven by HELM_CTRL['hatch_open'] (0 closed, saved; 1 swung up against the aft wall)."""
import math

import bmesh

import fitout
import helm_room
from common import cut, cylinder_mesh, empty, material, mesh

BOX_FACES = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
BEVEL_M = {'cushion': 0.020, 'console': 0.010, 'wall': 0.003, 'deck': 0.003, 'cover': 0.003, 'locker': 0.006}
ROD_SIDES = 10
EVIDENCE = 'human_scale_entry_anchor'
BASIS = 'PROTOTYPE HELM-001: a new space, its place, form and fittings are design choices'


def finishes():
    palette = fitout.PALETTE
    return dict(deck=material('Interior_Deck', (.30, .32, .34)), wall=material('CircWall', (.70, .74, .72)), cushion=material('Interior_Burn_Couch', (.16, .17, .19)),
                frame=material('Fit_frame', palette['frame']), cover=material('Fit_cover', palette['cover']), bezel=material('Fit_bezel', palette['bezel']),
                locker=material('Interior_Stowage', (.58, .59, .60)), console=material('Interior_Operations', (.42, .45, .50)), safety=material('Fit_safety', palette['safety']),
                rail=material('EntryHandrail', (.92, .78, .22)), light=material('EntryLight', (1.0, .93, .80), 12.0), screen=material('EntryPanel', (.10, .16, .20), .6),
                data=material('Prod_ra2_data', (.25, .70, .95), 3.0), data_warm=material('Prod_ra2_data_warm', (1.0, .45, .14), 3.0),
                data_green=material('Prod_ra2_data_green', (.28, .82, .42), 3.0))


def _merged(solids):
    vertices, faces = [], []
    for vs, fs in solids:
        faces += [tuple(len(vertices)+i for i in f) for f in fs]
        vertices += vs
    return vertices, faces


def _solid(q):
    if q['shape'] == 'rod':
        return _merged([cylinder_mesh(a, b, q['radius'], ROD_SIDES) for a, b in zip(q['points'], q['points'][1:])])
    if q['shape'] == 'box':
        return q['corners'], BOX_FACES
    n = len(q['profile'])
    vertices = [(a, u, t) for t in q['t'] for a, u in q['profile']]
    return vertices, [tuple(reversed(range(n))), tuple(range(n, 2*n))]+[(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]


def _object(c, s, name, part, finish):
    vertices, faces = _merged([_solid(q) for q in part['solids']])
    obj = mesh(c, name, [helm_room.world(s, *v) for v in vertices], faces, finish, kind='helm_fixture')
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    width = BEVEL_M.get(part['finish'])
    if width:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.is_manifold and e.calc_face_angle() > 0.5], offset=width, segments=2 if width > 0.005 else 1, affect='EDGES', clamp_overlap=True)
    bm.to_mesh(obj.data)
    bm.free()
    obj['role'] = part['role']
    obj['evidence_ref'] = EVIDENCE
    obj['geometry_basis'] = BASIS
    return obj


def _shell(c, s):
    rings = helm_room.shell(s)
    n = len(rings[0])
    vertices = [helm_room.world(s, *p) for ring in rings for p in ring]
    faces = []
    for base, outward in ((0, True), (2*n, False)):
        ends = [tuple(base+k for k in range(n)), tuple(base+n+k for k in reversed(range(n)))]
        sides = [(base+(k+1) % n, base+k, base+n+k, base+n+(k+1) % n) for k in range(n)]
        faces += [f if outward else tuple(reversed(f)) for f in ends+sides]
    shell = mesh(c, 'Helm_Room_Shell', vertices, faces, material('HelmShell', (.62, .64, .66)), kind='helm_shell')
    p, deck = helm_room.port(s), helm_room.table(s)['deck_u_m']
    centre = helm_room.table(s)['port_x_m']
    wall = s['human_entry']['chamber_wall_m']
    shell = cut(shell, [(helm_room.world(s, centre, deck-2*wall, 0.0), helm_room.world(s, centre, deck+2*wall, 0.0), p['clear'])])
    shell['role'] = 'helm room pressure shell'
    shell['evidence_ref'] = EVIDENCE
    shell['geometry_basis'] = BASIS
    shell['engineering_status'] = 'OPEN: shell structure, door seals, air supply, cooling, fire detection and suppression, mass'
    shell['clear_m3'] = helm_room.clear_m3(s)
    shell['floor'] = 'aft wall (thrust, aft down)'


def _hatch(c, s):
    leaf = helm_room.leaf(s)
    port = helm_room.port(s)
    control = empty(c, 'HELM_CTRL', port['b'], kind='entry_control')
    control['hatch_open'] = 0.0
    control['role'] = 'IMPLEMENTATION display control: helm room hatch opening, saved closed (0)'
    pivot = helm_room.world(s, *leaf['hinge'])
    hinge = empty(c, 'Helm_Hatch_Hinge', pivot, kind='hatch_hinge')
    hinge.empty_display_size = .3
    sides, vertices = 32, []
    for height in (0.0, leaf['thickness']):
        for k in range(sides):
            angle = math.tau*k/sides
            point = helm_room.direction(s, leaf['radius']*(1+math.cos(angle)), height, leaf['radius']*math.sin(angle))
            vertices.append(point)
    faces = [(k, (k+1) % sides, sides+(k+1) % sides, sides+k) for k in range(sides)]+[tuple(reversed(range(sides))), tuple(range(sides, 2*sides))]
    disc = mesh(c, 'Helm_Hatch_Leaf', vertices, faces, material('EntryHatch', (.55, .60, .66)), kind='entry_fixture')
    disc.parent = hinge
    disc['role'] = 'helm room hatch leaf, room side (room pressure holds it shut if the trunk loses pressure)'
    disc['evidence_ref'] = EVIDENCE
    hinge['opens'] = f"{leaf['open_deg']:.0f} deg up against the aft wall"
    curve = hinge.driver_add('rotation_euler', 1)
    curve.driver.type = 'SCRIPTED'
    curve.driver.expression = f"o*{-math.radians(leaf['open_deg'])!r}"
    opening = curve.driver.variables.new()
    opening.name = 'o'
    opening.type = 'SINGLE_PROP'
    opening.targets[0].id_type = 'OBJECT'
    opening.targets[0].id = control
    opening.targets[0].data_path = '["hatch_open"]'
    empty(c, 'IF_HELM_ROOM', port['b'])['engineering_status'] = 'OPEN HELM-001: helm room hatch seal and latch, ventilation and fire isolation not designed'


def build(c, s):
    _, failures = helm_room.check(s)
    if failures and not s['human_entry'].get('study'):
        raise ValueError(f'HELM-001 fit screen failed: {failures}')
    _shell(c, s)
    paint = finishes()
    for name, part in helm_room.parts(s).items():
        _object(c, s, name, part, paint[part['finish']])
    fitout.build(c, helm_room.placards(s))
    _hatch(c, s)
