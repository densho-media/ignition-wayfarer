"""EC-1 reconciled protection (#79): Stern Shield, Rim Back Cover, Turret Guards, Engine Armour, Strike Net and the stern Lance, all CANDIDATE."""
import math
import bpy
from mathutils import Matrix, Vector
from common import cylinder_mesh, empty, line, material, mesh
import engine_collar
import eye_telescope
import forward_shield as fsh
from forward import add_driver
import front_arms
import front_drawing
from front_drawing import place, shared_mesh
import front_lances
import reconciled
import scouts
import stern_shield
import vertex_cluster

MASS_NOTE = 'CANDIDATE mass, not booked in the mission ledger (lab/variants/reconciled-wayfarer REPORT §11)'


def _candidate(obj, role, note):
    obj['geometry_status'] = 'PROTOTYPE'
    obj['configuration'] = reconciled.CANDIDATE
    obj['protection_credit'] = 'none'
    obj['protection_role'] = role
    obj['mass_owner'] = MASS_NOTE
    obj['geometry_basis'] = note
    return obj


def tube(c, name, p0, p1, radius_m, mat, sides=16, kind='geometry'):
    vs, fs = cylinder_mesh(p0, p1, radius_m, sides)
    return mesh(c, name, vs, fs, mat, kind=kind)


DISPLAY_ARC_STEP_M = 2.0


def _display_spans(cells):
    """The segment's polar cells merged into (r0, r1, a0, a1) spans: contiguous cells of a ring row join, and rows with the same spans join."""
    rows = {}
    for ra, rb, aa, ab in cells:
        rows.setdefault((ra, rb), []).append((aa, ab))
    merged = []
    for (ra, rb), arcs in sorted(rows.items()):
        spans = []
        for aa, ab in sorted(arcs):
            if spans and abs(spans[-1][1]-aa) < 1e-9:
                spans[-1][1] = ab
            else:
                spans.append([aa, ab])
        spans = tuple(tuple(sp) for sp in spans)
        if merged and abs(merged[-1][1]-ra) < 1e-9 and merged[-1][2] == spans:
            merged[-1][1] = rb
        else:
            merged.append([ra, rb, spans])
    return [(r0, r1, a0, a1) for r0, r1, spans in merged for a0, a1 in spans]


def _merged(parts):
    """One vertex and face list from (vertices, faces) parts."""
    vs, fs = [], []
    for part_vs, part_fs in parts:
        base = len(vs); vs += part_vs; fs += [tuple(base+i for i in f) for f in part_fs]
    return vs, fs


def _band_key(segment):
    return segment['id'].rsplit('_', 1)[0]


def _band(c, name, segments, mat, thickness_m):
    """The segments of one shield ring band as one display object; each segment stays a separate span of faces."""
    vs, fs, index = [], [], {}
    x = segments[0]['x']

    def vertex(r, az_deg):
        key = (round(r, 4), round(az_deg, 4))
        if key not in index:
            index[key] = len(vs)
            vs.append((x, r*math.cos(math.radians(az_deg)), r*math.sin(math.radians(az_deg))))
        return index[key]
    for segment in segments:
        for r0, r1, a0, a1 in _display_spans(segment['cells']):
            steps = max(1, math.ceil(math.radians(a1-a0)*r1/DISPLAY_ARC_STEP_M))
            arcs = [a0+(a1-a0)*i/steps for i in range(steps+1)]
            for aa, ab in zip(arcs, arcs[1:]):
                fs.append((vertex(r0, aa), vertex(r1, aa), vertex(r1, ab), vertex(r0, ab)))
    obj = mesh(c, name, vs, fs, mat, kind='protection_segment')
    solid = obj.modifiers.new('Panel_Thickness', 'SOLIDIFY'); solid.thickness = thickness_m; solid.offset = 0
    obj['area_m2'] = round(sum(sg['area_m2'] for sg in segments), 2); obj['family'] = segments[0]['family']
    obj['segments'] = len(segments)
    return obj


def _bands(c, segments, mat, thickness_m, role, note):
    bands = {}
    for segment in segments:
        bands.setdefault(_band_key(segment), []).append(segment)
    for name, members in bands.items():
        _candidate(_band(c, name, members, mat, thickness_m), role, note)


def _frame(c, members, mat, role):
    for m in members:
        _candidate(line(c, m['name'], m['points'], m['r'], mat, kind='protection_frame'), role, 'Edge frame carrying the segments; unbolts per segment')


def _tile(tile, edge_m, thickness_m):
    n = Vector(tile['n']).normalized()
    u = n.orthogonal().normalized(); v = n.cross(u)
    p = Vector(tile['p']); h = edge_m/2; t = thickness_m
    corners = [p+u*a*h+v*b*h for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    vs = [tuple(q) for q in corners]+[tuple(q+n*t) for q in corners]
    fs = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return vs, fs


def stern_dome(c, s, panel, frame):
    """The domed Stern Shield: the middle plate, one half of the plates placed twice, a frame per engine opening, the edge guard and the lance collar."""
    aft = Matrix.Translation((stern_shield.table(s)['apex_x_m'], 0.0, 0.0)) @ Matrix.Rotation(math.pi, 4, 'Z')

    def put(name, data, turn, role, note, **facts):
        obj = place(c, name, data, 'protection_segment'); obj.matrix_world = aft @ Matrix.Rotation(turn, 4, 'X'); _candidate(obj, role, note)
        for key, value in facts.items():
            obj[key] = value
    middle, half = (shared_mesh(f'SB_Plates_{label}_Mesh', *stern_shield.plates_mesh(s, k), panel, 5.0) for k, label in ((0, 'Middle'), (1, 'Half'))); count = [sum(p['half'] == k for p in stern_shield.plates(s)) for k in (0, 1)]
    note = 'Six-sided plates in the three sizes and the one curve of the Bow Shield, in hot carbon composite; each is held by locks at its back and comes out alone'
    put('SB_Plates_0', middle, 0.0, 'Stern Shield plates', note, plate_count=count[0])
    for k in range(stern_shield.HALVES):
        put(f'SB_Plates_{k+1}', half, k*math.pi, 'Stern Shield plates', note, plate_count=count[1])
    collar = shared_mesh('SB_Port_Frame_Mesh', *stern_shield.port_frame_mesh(s), frame)
    for k, (y, z, _) in enumerate(stern_shield.ports(s)):
        put(f'SB_Port_Frame_{k+1}', collar, math.atan2(z, y), 'Stern Shield engine opening', 'Frame round the opening an engine leaves through; it covers the trimmed plate edges')
    put('SB_Edge_Guard', shared_mesh('SB_Edge_Guard_Mesh', *stern_shield.edge_guard_mesh(s), frame), 0.0, 'Stern Shield edge guard', 'Equal segments over the trimmed plates at the rim')
    put('SB_Lance_Collar', shared_mesh('SB_Lance_Collar_Mesh', *stern_shield.lance_collar_mesh(s), frame), 0.0, 'Stern Shield lance opening', 'Collar round the opening of the stern Lance')


def engine_collars(c, s, armour, frame):
    """The collar of each engine: petals, throat ring and inner face, one mesh of each for all four engines."""
    parts = (('ARMOUR', engine_collar.petals_mesh, armour, 'Two rows of equal curved petals over the last magnet coil; each comes off alone after its lock', 2*engine_collar.table(s)['petals']),
             ('RIM', engine_collar.rim_mesh, frame, 'Ring round the outer edge of the petals', engine_collar.table(s)['petals']),
             ('THROAT', engine_collar.throat_mesh, frame, 'Ring that frames the exhaust opening and shades the coil behind the petals', engine_collar.table(s)['throat']['segments']),
             ('FACING', engine_collar.inner_face_mesh, armour, 'Plates at the back of the exhaust opening round the hydrogen injector', engine_collar.table(s)['inner_face']['plates']))
    for label, shape, mat, note, pieces in parts:
        data = shared_mesh(f'EA_{label}_Mesh', *shape(s), mat)
        for pl in engine_collar.placements(s):
            obj = place(c, f"EA_N{pl['n']}_{label}", data, 'engine_armour'); obj.matrix_world = Matrix(vertex_cluster.matrix(pl)); obj['plates'] = pieces
            _candidate(obj, f'Engine Armour {label.lower()}', note)


def stern_protection(c, s):
    if not reconciled.dust_protection(s):
        return
    cfg = reconciled.config(s)
    panel = material('ProtectionPanel', (.36, .34, .31))
    frame = material('ProtectionFrame', (.62, .58, .50))
    armour = material('EngineArmour', (.22, .21, .20))
    refractory = material('StrikeNetRefractory', (.55, .30, .18))
    lance_mat = material('SternLance', (.34, .38, .42))
    stern_dome(c, s, panel, frame)
    _frame(c, stern_shield.frame(s), frame, 'Stern Shield frame')
    cover = reconciled.rim_cover_segments(s); doors = {q['id']: reconciled.scout_door(s, q) for q in cover} if reconciled.eye_on_turrets(s) else {}
    for q in cover:
        if doors.get(q['id']):
            _candidate(_band(c, f"RC_Scout_Door_{doors[q['id']]:02}", [q], panel, cfg['rim_cover']['panel_thickness_m']), 'Rim Back Cover segment', 'Hinged segment behind a parked scout')
    _bands(c, [q for q in cover if not doors.get(q['id'])], panel, cfg['rim_cover']['panel_thickness_m'], 'Rim Back Cover segments',
           'Closes the back of the Bow Shield rim against dust while braking tail first; one object per ring band')
    _frame(c, reconciled.rim_cover_frame(s), frame, 'Rim Back Cover frame')
    if reconciled.eye_on_turrets(s):
        for guard in reconciled.turret_guards(s):
            obj = _candidate(tube(c, guard['name'], guard['p0'], guard['p1'], guard['r'], armour, kind='protection_segment'), 'Turret Guard',
                             'C/C sleeve round the pylon of an arm; the arm carries its own sleeve and the closed lid shadows the head')
            obj['plate_thickness_m'] = cfg['turret_guard']['plate_thickness_m']
    engine_collars(c, s, armour, frame)
    edge, thickness = cfg['strike_net']['tile_m'], reconciled.tile_thickness_m(s)
    faces = {}
    for tile in reconciled.strike_net(s):
        faces.setdefault(tile['face'], []).append(tile)
    for face, tiles in faces.items():
        vs, fs = _merged(_tile(tile, edge, thickness) for tile in tiles)
        obj = _candidate(mesh(c, 'SN_' + face.replace(' ', '_'), vs, fs, refractory if reconciled.refractory_tile(face) else panel, kind='strike_net_tile'),
                         'Strike Net witness tiles', 'Impact witness and sacrificial tiles; record strikes, give no protection credit')
        obj['face'] = face; obj['tiles'] = len(tiles)
    lance = reconciled.stern_lance(s)
    for st in lance['stages']:
        _candidate(tube(c, f"Stern_Lance_Stage_{st['stage']}", st['p0'], st['p1'], st['r'], lance_mat, kind='stern_lance'), 'stern Lance stage',
                   'Telescoping stern Lance, stowed; deployed length stays inside the 390 m envelope')
    tip = lance['tip']
    _candidate(tube(c, 'Stern_Lance_Tip', tip['p0'], tip['p1'], tip['r'], lance_mat, kind='stern_lance'), 'stern Lance tip', 'Lance tip, stowed')


def eye_turrets(c, s):
    if not reconciled.eye_on_turrets(s):
        return
    housing = material('EyeHousing', (.20, .30, .34)); optical = material('Optical', (.10, .58, .64), .4)
    structure = material('Structure', (.30, .40, .48)); lid = material('EyeLid', (.30, .32, .33))
    dark = material('EyeInner', (.02, .02, .025)); mirror = material('EyeMirror', (.80, .74, .56)); lines = material('EyeCooling', (.72, .45, .20))
    labels = s['eye']['facet_map']['labels']; q = reconciled.config(s)['telescope']; z = eye_telescope.sizes(s)
    barrel = shared_mesh('Eye_Barrel_Mesh', *eye_telescope.barrel_mesh(s), housing)
    ring = shared_mesh('Eye_Aperture_Mesh', *front_lances.turned_profile([(z['half']-0.02, z['aperture']), (z['half']+0.006, z['aperture']), (z['half']+0.006, z['aperture']-0.04), (z['half']-0.02, z['aperture'])], 40), optical)
    frame_mesh, glass_mesh = eye_telescope.laser_window_mesh(s); leaf = shared_mesh('Eye_Lid_Leaf_Mesh', *eye_telescope.leaf_mesh(s), lid, 25.0)
    details = [(name, shared_mesh(f'Eye_{name}_Mesh', *geometry, mat, smooth), role) for name, geometry, mat, smooth, role in (
        ('Tube', eye_telescope.inner_tube_mesh(s), dark, 20.0, 'Dark inner tube with rings that swallow stray light'),
        ('Mirror', eye_telescope.mirror_mesh(s), mirror, 1.0, 'Deep main mirror of 60 hexagonal cells'),
        ('Second_Mirror', eye_telescope.secondary_mesh(s), housing, 35.0, 'Second mirror on thin legs and the baffle cone'),
        ('Cooling', eye_telescope.cooling_mesh(s), lines, 35.0, 'Cooling lines and heat fins of detector and laser'),
        ('Bearing', eye_telescope.bearing_mesh(s), structure, 35.0, 'Pointing bearing between arm and barrel'),
        ('Laser_Frame', frame_mesh, housing, 35.0, 'Hood of the laser window'), ('Laser_Window', glass_mesh, optical, 35.0, 'Laser window: ranging and heating'))]
    joints = front_drawing.joint_meshes(s, front_arms.EYE, structure); note_part = lambda obj, kind, text: _candidate(obj, 'EYE telescope', text)
    windows = {t['index']: t['window'][0] for t in reconciled.turrets(s)}; control = _eye_arm_control(c, s)
    for row in front_arms.telescopes(s):
        j = row['index']; _, put, close_lid = front_drawing.arm(c, s, note_part, row, joints, dict(frame='eye_arm_frame', arm='eye_arm'))
        head = put(f'EYE_Facet_{j:02}', barrel, 'eye_facet', 'Telescope barrel')
        head['canon_status'] = 'LOCKED'; head['source_ref'] = 'eye_architecture'; head['component_id'] = f'WF.EYE.FACET.{j:02}'
        head['owner_facet'] = labels[j-1]; head['facet_map_source'] = 'eye_facet_map'; head['mount'] = 'TURRET (stowed behind the closed Bow Shield)'
        put(f'EYE_Aperture_{j:02}', ring, 'geometry', 'Rim of the 2.5 m opening')
        for name, data, role in details:
            put(f'EYE_{name}_{j:02}', data, 'geometry', role)
        close_lid(leaf, eye_telescope.leaf_hinge(s), 'geometry', 'Lid leaf, closed while the telescope is parked')
        empty(c, f'IF_EYE_FACET_{j:02}', windows[j])['owner_facet'] = labels[j-1]
    objects = {o.name: o for o in c.objects}
    for name, path, index, expression in front_arms.drivers(s, front_arms.EYE):
        add_driver(objects[name], path, index, expression, control)
    bpy.context.view_layer.update()


def _eye_arm_control(c, s):
    control = empty(c, front_arms.EYE_CONTROL, (fsh.stations(s)['truss_aft']-8.0, 0.0, -(fsh.shield_radius(s)+3.0)), ident='WF.EYE.ARM_CONTROL', kind='state_control'); control.empty_display_type = 'CUBE'; control.empty_display_size = .5
    for key in front_arms.EYE_CONTROLS:
        control[key] = 0.0
        control.id_properties_ui(key).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, description=fsh.PROPS[key])
        control.property_overridable_library_set(f'["{key}"]', True)
    return _candidate(control, 'EYE telescope', 'Normalized PROTOTYPE control of the four telescope arms, saved folded')


def scout_probes(c, s):
    if not reconciled.eye_on_turrets(s):
        return
    body = material('ScoutBody', (.62, .60, .55)); film = material('ScoutFilm', (.70, .52, .20)); mirror = material('EyeMirror', (.80, .74, .56)); role = 'Scout probe: measures dust thousands of kilometres ahead; gives a warning, no protection credit'
    (film_mesh, frame_mesh) = scouts.film_petal_mesh(s); bus = shared_mesh('Scout_Body_Mesh', *scouts.bus_mesh(s), body, 25.0); dish = shared_mesh('Scout_Dish_Mesh', *scouts.dish_mesh(s), mirror)
    petal = shared_mesh('Scout_Film_Mesh', *scouts.whole_petal(film_mesh, frame_mesh), film, 25.0); hinge_x, hinge_r = scouts.petal_hinge(s)
    for p in scouts.parked(s):
        at = Matrix.Translation(p['p']) @ Matrix.Rotation(p['azimuth'], 4, 'X'); name = f"Scout_{p['index']:02}"
        for part, data in (('Body', bus), ('Dish', dish)):
            obj = place(c, f'{name}_{part}', data, 'scout_probe'); obj.matrix_world = at; _candidate(obj, 'Scout probe', role)
        for k in range(scouts.FILM_PETALS):
            obj = place(c, f'{name}_Petal_{k+1}', petal, 'scout_probe'); obj.matrix_world = at @ Matrix.Rotation(2*math.pi*k/scouts.FILM_PETALS, 4, 'X') @ Matrix.Translation((hinge_x, hinge_r, 0.0)); _candidate(obj, 'Scout probe', role)
