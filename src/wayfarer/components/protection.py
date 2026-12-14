"""EC-1 reconciled protection (#79): Stern Shield, Shield Skirt, Engine Armour, Strike Net and the stern Lance, all CANDIDATE."""
import math
from mathutils import Matrix, Vector
from common import cylinder_mesh, empty, line, material, mesh
import reconciled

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


def _panel(c, segment, mat, thickness_m):
    vs, fs, index = [], [], {}
    x = segment['x']

    def vertex(r, az_deg):
        key = (round(r, 4), round(az_deg, 4))
        if key not in index:
            index[key] = len(vs)
            vs.append((x, r*math.cos(math.radians(az_deg)), r*math.sin(math.radians(az_deg))))
        return index[key]
    for ra, rb, aa, ab in segment['cells']:
        fs.append((vertex(ra, aa), vertex(rb, aa), vertex(rb, ab), vertex(ra, ab)))
    obj = mesh(c, segment['id'], vs, fs, mat, kind='protection_segment')
    solid = obj.modifiers.new('Panel_Thickness', 'SOLIDIFY'); solid.thickness = thickness_m; solid.offset = 0
    obj['area_m2'] = round(segment['area_m2'], 2); obj['family'] = segment['family']
    return obj


def _frame(c, members, mat, role):
    for m in members:
        _candidate(line(c, m['name'], m['points'], m['r'], mat, kind='protection_frame'), role, 'Edge frame carrying the segments; unbolts per segment')


def _annular_plates(c, item, prefix, mat):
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
        yield mesh(c, f'{prefix}_{k:02}', vs, fs, mat, kind='engine_armour')


def _tile(c, tile, edge_m, thickness_m, mat):
    n = Vector(tile['n']).normalized()
    u = n.orthogonal().normalized(); v = n.cross(u)
    p = Vector(tile['p']); h = edge_m/2; t = thickness_m
    corners = [p+u*a*h+v*b*h for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    vs = [tuple(q) for q in corners]+[tuple(q+n*t) for q in corners]
    fs = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh(c, tile['id'], vs, fs, mat, kind='strike_net_tile')


def stern_protection(c, s):
    if not reconciled.dust_protection(s):
        return
    cfg = reconciled.config(s)
    panel = material('ProtectionPanel', (.36, .34, .31))
    frame = material('ProtectionFrame', (.62, .58, .50))
    armour = material('EngineArmour', (.22, .21, .20))
    refractory = material('StrikeNetRefractory', (.55, .30, .18))
    lance_mat = material('SternLance', (.34, .38, .42))
    for seg in reconciled.stern_shield_segments(s):
        _candidate(_panel(c, seg, panel, cfg['stern_shield']['panel_thickness_m']), 'Stern Shield segment',
                   'Fixed stern dust bumper on the hub, engine ports cut around each Vertex envelope')
    _frame(c, reconciled.stern_frame(s), frame, 'Stern Shield frame')
    for seg in reconciled.shield_skirt_segments(s):
        _candidate(_panel(c, seg, panel, cfg['shield_skirt']['panel_thickness_m']), 'Shield Skirt segment',
                   'Skirt aft of the Bow Shield rim, shadowing the rim aft face and the stowed EYE turrets engine first')
    _frame(c, reconciled.skirt_frame(s), frame, 'Shield Skirt frame')
    for item in reconciled.engine_armour(s):
        prefix = f"EA_{item['engine']}_{item['kind']}"
        for obj in _annular_plates(c, item, prefix, armour):
            _candidate(obj, f"Engine Armour {item['kind'].lower()}", 'Thin C/C plates on the fixed engine cowl face, inner edge outside the plasma envelope')
    edge = cfg['strike_net']['tile_m']
    for tile in reconciled.strike_net(s):
        obj = _candidate(_tile(c, tile, edge, reconciled.tile_thickness_m(s), refractory if reconciled.refractory_tile(tile['face']) else panel), 'Strike Net witness tile',
                         'Impact witness and sacrificial tile; records strikes, gives no protection credit')
        obj['face'] = tile['face']
    lance = reconciled.stern_lance(s)
    for st in lance['stages']:
        _candidate(tube(c, f"Stern_Lance_Stage_{st['stage']}", st['p0'], st['p1'], st['r'], lance_mat, kind='stern_lance'), 'stern Lance stage',
                   'Telescoping stern Lance, stowed; deployed length stays inside the 390 m envelope')
    tip = lance['tip']
    _candidate(tube(c, 'Stern_Lance_Tip', tip['p0'], tip['p1'], tip['r'], lance_mat, kind='stern_lance'), 'stern Lance tip', 'Lance tip, stowed')


def eye_turrets(c, s):
    if not reconciled.eye_on_turrets(s):
        return
    housing = material('EyeHousing', (.20, .30, .34))
    optical = material('Optical', (.10, .58, .64), .4)
    structure = material('Structure', (.30, .40, .48))
    lid = material('EyeLid', (.30, .32, .33))
    labels = s['eye']['facet_map']['labels']
    for t in reconciled.turrets(s):
        j = t['index']
        _candidate(tube(c, f'EYE_Pylon_{j:02}', *t['pylon'], structure), 'EYE turret pylon', 'Pylon from the Bow Shield aft truss to the turret hinge')
        _candidate(tube(c, f'EYE_Arm_{j:02}', *t['arm'], structure), 'EYE turret arm', 'Deploy arm; the head swings past the rim to look forward')
        head = tube(c, f'EYE_Facet_{j:02}', *t['head'], housing, 32, kind='eye_facet')
        head['canon_status'] = 'LOCKED'; head['source_ref'] = 'eye_architecture'; head['component_id'] = f'WF.EYE.FACET.{j:02}'
        head['owner_facet'] = labels[j-1]; head['facet_map_source'] = 'eye_facet_map'; head['mount'] = 'TURRET (stowed behind the closed Bow Shield)'
        head['geometry_status'] = 'PROTOTYPE'; head['configuration'] = reconciled.CANDIDATE
        tube(c, f'EYE_Aperture_{j:02}', *t['window'], optical, 32)
        _candidate(tube(c, f'EYE_Lid_{j:02}', *t['lid'], lid, 32), 'EYE turret lid', 'Lid closed over the window while stowed')
        empty(c, f'IF_EYE_FACET_{j:02}', t['window'][0])['owner_facet'] = labels[j-1]
