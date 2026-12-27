"""EC-1 reconciled protection (#79): Stern Shield, Rim Back Cover, Turret Guards, Engine Armour, Strike Net and the stern Lance, all CANDIDATE."""
import math
from mathutils import Matrix, Vector
from common import cylinder_mesh, empty, line, material, mesh
import eye_telescope
from front_drawing import place, shared_mesh
import front_lances
import reconciled
import scouts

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


def _annular_plates(item):
    centre, axis = Vector(item['centre']), Vector(item['axis']).normalized()
    turn = Matrix.Translation(centre) @ axis.to_track_quat('X', 'Z').to_matrix().to_4x4()
    steps, gap_deg = 8, 0.6
    for k in range(item['plates']):
        a0 = 360.0*k/item['plates']+gap_deg; a1 = 360.0*(k+1)/item['plates']-gap_deg
        vs, fs = [], []
        for i in range(steps+1):
            a = math.radians(a0+(a1-a0)*i/steps)
            for r in (item['r0'], item['r1']):
                for dx in (0.0, -item['thickness']):
                    vs.append(tuple(turn @ Vector((dx, r*math.cos(a), r*math.sin(a)))))
        for i in range(steps):
            b = 4*i
            fs += [(b, b+4, b+6, b+2), (b+1, b+3, b+7, b+5), (b, b+1, b+5, b+4), (b+2, b+6, b+7, b+3)]
        fs += [(0, 2, 3, 1), (4*steps, 4*steps+1, 4*steps+3, 4*steps+2)]
        yield vs, fs


def _tile(tile, edge_m, thickness_m):
    n = Vector(tile['n']).normalized()
    u = n.orthogonal().normalized(); v = n.cross(u)
    p = Vector(tile['p']); h = edge_m/2; t = thickness_m
    corners = [p+u*a*h+v*b*h for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    vs = [tuple(q) for q in corners]+[tuple(q+n*t) for q in corners]
    fs = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return vs, fs


def stern_protection(c, s):
    if not reconciled.dust_protection(s):
        return
    cfg = reconciled.config(s)
    panel = material('ProtectionPanel', (.36, .34, .31))
    frame = material('ProtectionFrame', (.62, .58, .50))
    armour = material('EngineArmour', (.22, .21, .20))
    refractory = material('StrikeNetRefractory', (.55, .30, .18))
    lance_mat = material('SternLance', (.34, .38, .42))
    _bands(c, reconciled.stern_shield_segments(s), panel, cfg['stern_shield']['panel_thickness_m'], 'Stern Shield segments',
           'Fixed stern dust bumper on the hub, engine ports cut around each Vertex envelope; one object per ring band')
    _frame(c, reconciled.stern_frame(s), frame, 'Stern Shield frame')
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
                             'C/C sleeve round the parked turret arm, hinge and pylon; the closed lid shadows the head')
            obj['plate_thickness_m'] = cfg['turret_guard']['plate_thickness_m']
    for item in reconciled.engine_armour(s):
        vs, fs = _merged(_annular_plates(item))
        obj = _candidate(mesh(c, f"EA_{item['engine']}_{item['kind']}", vs, fs, armour, kind='engine_armour'), f"Engine Armour {item['kind'].lower()}",
                         'Thin C/C plates on the fixed engine cowl face, inner edge outside the plasma envelope')
        obj['plates'] = item['plates']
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


def _head_matrix(t):
    """Head frame of a parked telescope: local X along its line of sight, local Y outward to the hinge."""
    a, b, _ = t['head']; sight = (Vector(b)-Vector(a)).normalized(); outward = Vector((0.0, *t['hinge'][1:])).normalized()
    frame = Matrix((sight, outward, sight.cross(outward))).transposed().to_4x4()
    return Matrix.Translation((Vector(a)+Vector(b))/2) @ frame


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
    hinge_x, hinge_r = eye_telescope.leaf_hinge(s); shares = eye_telescope.lid_leaf_count(s)
    for t in reconciled.turrets(s):
        j = t['index']; at = _head_matrix(t)
        def put(name, data, role, kind='geometry', local=Matrix.Identity(4)):
            obj = place(c, name, data, kind); obj.matrix_world = at @ local
            return _candidate(obj, 'EYE telescope', role)
        _candidate(tube(c, f'EYE_Pylon_{j:02}', *t['pylon'], structure), 'EYE turret pylon', 'Pylon from the Bow Shield aft truss to the turret hinge')
        hinge, centre, arm_r = t['arm']; end = tuple(Vector(centre)+Vector((0.0, *hinge[1:])).normalized()*z['radius'])
        _candidate(tube(c, f'EYE_Arm_{j:02}', hinge, end, arm_r, structure), 'EYE turret arm', 'Deploy arm; the head swings past the rim to look forward')
        u = Vector((0.0, *t['hinge'][1:])).normalized(); across = Vector((1.0, 0.0, 0.0)).cross(u); joint = Vector(t['hinge'])
        _candidate(tube(c, f'EYE_Hinge_{j:02}', tuple(joint-across*q['hinge_half_width_m']), tuple(joint+across*q['hinge_half_width_m']), q['hinge_radius_m'], structure, 28), 'EYE turret hinge', 'Hinge drum with its two motors')
        head = put(f'EYE_Facet_{j:02}', barrel, 'Telescope barrel', 'eye_facet')
        head['canon_status'] = 'LOCKED'; head['source_ref'] = 'eye_architecture'; head['component_id'] = f'WF.EYE.FACET.{j:02}'
        head['owner_facet'] = labels[j-1]; head['facet_map_source'] = 'eye_facet_map'; head['mount'] = 'TURRET (stowed behind the closed Bow Shield)'
        put(f'EYE_Aperture_{j:02}', ring, 'Rim of the 2.5 m opening')
        for name, data, role in details:
            put(f'EYE_{name}_{j:02}', data, role)
        for k in range(shares):
            local = Matrix.Rotation(2*math.pi*k/shares, 4, 'X') @ Matrix.Translation((hinge_x, hinge_r, 0.0))
            put(f'EYE_Lid_{j:02}_{k+1}', leaf, 'Lid leaf, closed while the telescope is parked', local=local)
        empty(c, f'IF_EYE_FACET_{j:02}', t['window'][0])['owner_facet'] = labels[j-1]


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
