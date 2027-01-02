"""Draws the refuge's doors, second exit and wide airlock opening from spine_ways, each only while its switch is on."""
import math

from mathutils import Matrix, Vector
import bpy
from common import cut, cylinder_mesh, empty, material, mesh, revolve_mesh
import crew
import spine_ways as ways

COLORS = {'EntryHandrail': ((.92, .78, .22),), 'EntryLight': ((1.0, .93, .80), 12.0), 'EntryFrame': ((.55, .58, .60),), 'EntryPanel': ((.10, .16, .20),),
          'EntryHatch': ((.55, .60, .66),), 'CrewPassage': ((.86, .78, .56),), 'RefugeShield': ((.30, .52, .55),)}
BOX_FACES = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
BASIS = 'PROTOTYPE data/spine_ways.toml after lab/studies/spine-heart; doors and openings checked by hand only'


def _box_mesh(q):
    corners = []
    for i in (-.5, .5):
        for j in (-.5, .5):
            for k in (-.5, .5):
                corners.append(tuple(Vector(q['centre'])+sum((Vector(a)*n*size for a, n, size in zip(q['axes'], (i, j, k), q['size'])), Vector())))
    return corners, BOX_FACES


def _solid(q):
    if q['shape'] == 'revolve':
        return revolve_mesh(q['a'], q['b'], q['profile'])
    if q['shape'] == 'disc':
        return cylinder_mesh(q['a'], q['b'], q['radius'])
    if q['shape'] == 'mitred':
        return crew.tube_mesh(q['frames'], q['outer'], q['clear'], n=64)
    return _box_mesh(q)


def _drawn(c, q):
    paint = material(q['material'], *COLORS[q['material']])
    if q['shape'] == 'rods':
        return crew.lines(c, q['name'], q['segments'], q['radius'], paint, q['kind'])
    obj = mesh(c, q['name'], *_solid(q), paint, kind=q['kind'])
    for cutters, operation in ((q.get('keeps'), 'INTERSECT'), (q.get('cuts'), 'DIFFERENCE')):
        if cutters:
            obj = cut(obj, cutters, operation=operation)
    return obj


def _control(c, door, origin):
    control = empty(c, f'SPINE_WAY_{door.upper()}_CTRL', origin, kind='entry_control')
    for name in ways.CONTROLS:
        control[name] = 0.0
    control['role'] = 'IMPLEMENTATION display control: open, latch, valve and override from 0 (saved: shut, latched, valve closed) to 1'
    return control


def _driven(obj, path, m, control):
    low, high = m['span']
    curve = obj.driver_add(path, 0)
    driver = curve.driver
    driver.type = 'SCRIPTED'
    driver.expression = f"{m['by']!r}*min(1,max(0,(o-{low!r})/{high-low!r}))"
    variable = driver.variables.new()
    variable.name, variable.type = 'o', 'SINGLE_PROP'
    variable.targets[0].id_type = 'OBJECT'
    variable.targets[0].id = control
    variable.targets[0].data_path = f'["{m["prop"]}"]'
    if not driver.is_simple_expression:
        raise ValueError(f'{obj.name}: driver is not a simple expression')


def _hinges(c, movers):
    """One still mount and one moving empty per mover, its local X along the axis it turns about or slides along. Returns name -> (empty, place when shut)."""
    controls, hinges = {}, {}
    for m in movers:
        control = controls.get(m['door']) or controls.setdefault(m['door'], _control(c, m['door'], m['origin']))
        place = Matrix.Translation(m['origin']) @ Vector((1, 0, 0)).rotation_difference(Vector(m['axis'])).to_matrix().to_4x4()
        mount = empty(c, f"Spine_Way_{m['key']}_Mount", kind='hatch_hinge')
        if m['parent']:
            carrier, carried_from = hinges[m['parent']]
            mount.parent = carrier
            mount.matrix_basis = carried_from.inverted() @ place
        else:
            mount.matrix_basis = place
        hinge = empty(c, f"Spine_Way_{m['key']}_Hinge", kind='hatch_hinge')
        hinge.parent = mount
        hinge.empty_display_size = .2
        _driven(hinge, 'rotation_euler' if m['turns'] else 'location', m, control)
        hinges[m['key']] = hinge, place
    return hinges


def _carry(obj, hinge, place):
    """Writes the shape in the frame of the thing that moves it, so the object itself stays untransformed."""
    back = place.inverted()
    if obj.type == 'MESH':
        obj.data.transform(back)
    else:
        for spline in obj.data.splines:
            for point in spline.points:
                point.co = (*(back @ Vector(point.co[:3])), 1)
    obj.parent = hinge


def build(c, s):
    for switch in ways.SWITCHES:
        if not ways.on(switch):
            continue
        movers, pieces = ways.moving_and_fixed(s, switch)
        hinges = _hinges(c, movers)
        for q in pieces:
            obj = _drawn(c, q)
            obj['role'], obj['geometry_basis'], obj['canon_status'], obj['source_ref'] = q['role'], BASIS, 'OPEN', 'storm_refuge'
            if q['mover']:
                _carry(obj, *hinges[q['mover']])
