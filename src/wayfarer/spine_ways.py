"""The refuge's doors, its second exit and the wide opening to the airlock: their places, pieces and moving parts, and the ship parts that give way.

Sizes come from data/spine_ways.toml (PROTOTYPE, issue #455); each of its three switches keeps its part out of the ship while it is off.
Metres in the vehicle frame: +X bow, angles about +X from port toward dorsal. Standard library only.
"""
from functools import lru_cache
from pathlib import Path
import math
import tomllib

import crew_transfer as ct
import hull_geometry
import layout

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT/'data/spine_ways.toml'
AIRLOCK_ROOM = ROOT/'data/eva_ops.toml'
SWITCHES = ('refuge_door', 'second_exit', 'airlock_opening')
CONTROLS = ('open', 'latch', 'valve', 'override')


@lru_cache(maxsize=1)
def table():
    return tomllib.loads(SOURCE.read_text())


@lru_cache(maxsize=1)
def airlock_room():
    """The airlock's inside as the walk and the spacewalk use it; the ship's model has it as a solid block."""
    return tomllib.loads(AIRLOCK_ROOM.read_text())['passage']


def on(switch):
    return table()['switch'][switch]


def any_on():
    return any(on(switch) for switch in SWITCHES)


def at(azimuth, x, out, aside=0.0):
    c, n = math.cos(azimuth), math.sin(azimuth)
    return (x, out*c-aside*n, out*n+aside*c)


@lru_cache(maxsize=4)
def _exit_stations(aft_x, cavity_x, trunk_skin):
    gallery, lock, door = (table()[k] for k in ('gallery', 'lock', 'lock_door'))
    slope = math.tan(math.radians(gallery['slant_deg']))
    aft = aft_x+lock['after_refuge_m']
    forward = aft+lock['length_m']
    vestibule = forward+lock['bulkhead_m']
    end = vestibule+lock['vestibule_m']
    bend = end+gallery['bend_after_vestibule_m']
    out = gallery['out_m']
    return dict(azimuth=math.radians(gallery['azimuth_deg']), out=out, cavity=cavity_x, aft=aft, forward=forward, vestibule=vestibule, end=end, bend=bend,
                mouth=bend+(out-trunk_skin)/slope, stop=bend+(out-gallery['end_out_m'])/slope, on_axis=bend+out/slope,
                lock_r=lock['clear_m']/2, door_r=lock['door_clear_m']/2, gallery_r=gallery['clear_m']/2, leaf_r=door['leaf_m']/2)


def second_exit(s):
    """Stations along the ship of the lock, its vestibule and the gallery, and their clear radii."""
    refuge = hull_geometry.refuge(s)
    return _exit_stations(refuge['x1'], refuge['cavity_x1'], layout.spine_core(s)[2])


def wall_m(s):
    return s['crew_transfer']['passage_wall_m']


def gallery_line(s):
    e = second_exit(s)
    return [at(e['azimuth'], x, out) for x, out in ((e['end'], e['out']), (e['bend'], e['out']), (e['stop'], table()['gallery']['end_out_m']))]


def mouth_cut(s, radius_m):
    """The slanted gallery's cylinder through spine and trunk wall; it ends short of the trunk's far side."""
    _, bend, stop = gallery_line(s)
    return bend, stop, radius_m


def refuge_cut(s):
    e = second_exit(s)
    return at(e['azimuth'], e['cavity']-0.1, e['out']), at(e['azimuth'], e['aft'], e['out']), e['door_r']+wall_m(s)


def airlock_x(s):
    return _airlock(s)['x']-table()['airlock_opening']['aft_of_airlock_m']


def _airlock(s):
    return next(f for f in hull_geometry.service_fittings(s) if f['name'] == 'Airlock_EVA')


def trunk_r(s):
    return s['crew_transfer']['trunk_clear_radius_m']


def widened(s, parts):
    """The ship's stationary crew parts, with the airlock's connector as an open tube of the wide opening while its switch is on."""
    if not on('airlock_opening'):
        return parts
    clear, x = table()['airlock_opening']['clear_m']/2, airlock_x(s)
    wide = lambda part: part | dict(points=[(x, *p[1:]) for p in part['points']], radius=clear+wall_m(s), hollow=clear)
    return [wide(part) if part.get('fitting') == 'Airlock_EVA' else part for part in parts]


def trunk_cuts(s):
    return [mouth_cut(s, second_exit(s)['gallery_r'])] if on('second_exit') else []


def spine_cuts(s):
    return [mouth_cut(s, second_exit(s)['gallery_r']+wall_m(s))] if on('second_exit') else []


def refuge_cuts(s):
    return [refuge_cut(s)] if on('second_exit') else []


def refuge_hole_m3(s, wall_end_x):
    return sum(math.pi*radius**2*(wall_end_x-second_exit(s)['cavity']) for *_, radius in refuge_cuts(s))


def mouth_room(s, margin_m):
    """A test for points that stand in the gallery's mouth or nearer to it than the margin."""
    a, b, radius = mouth_cut(s, second_exit(s)['gallery_r'])
    return lambda point: ct.seg_solid(point, a, b, radius, True, True) < margin_m


def airlock_door_room(s, margin_m):
    """A test for points the curved door passes on its way round the trunk, or comes nearer to than the margin."""
    q, x0, azimuth, wall = table()['airlock_opening'], airlock_x(s), _airlock(s)['theta'], trunk_r(s)
    half = q['leaf_m']/2+margin_m
    reach = math.asin(min(1.0, half/wall))
    def passed(point):
        x, y, z = point
        turned = (math.atan2(z, y)-azimuth+reach) % math.tau
        return abs(x-x0) < half and math.hypot(y, z) < wall-q['seat_m'] and turned < 2*reach+math.radians(q['turn_deg'])
    return passed


def turning_room(s):
    """A test for points on the trunk's far side, where the legs of a carried person swing as the head enters the airlock."""
    q, x0, far, wall = table()['airlock_opening'], airlock_x(s), _airlock(s)['theta']+math.pi, trunk_r(s)
    def passed(point):
        x, y, z = point
        off = abs((math.atan2(z, y)-far+math.pi) % math.tau-math.pi)
        return -q['turning_room_aft_m'] < x-x0 < q['clear_m']/2 and off < math.radians(q['turning_room_deg']) and math.hypot(y, z) < wall-q['turning_room_off_wall_m']
    return passed


def taken_room(s):
    margin = table()['gallery']['give_way_margin_m']
    tests = ([mouth_room(s, margin)] if on('second_exit') else [])+([airlock_door_room(s, margin), turning_room(s)] if on('airlock_opening') else [])
    return lambda point: any(test(point) for test in tests)


def _spread(low, high, pitch=0.04):
    n = max(1, math.ceil((high-low)/pitch))
    return [low+(high-low)*i/n for i in range(n+1)]


def _along(a, b, pitch=0.02):
    n = max(1, math.ceil(math.dist(a, b)/pitch))
    return [ct.add(a, ct.sub(b, a), i/n) for i in range(n+1)]


def _free_runs(taken, samples):
    """Index ranges of a row of sample groups that stay out of the new ways."""
    runs = []
    for i, group in enumerate(samples):
        if any(taken(p) for p in group):
            continue
        if runs and runs[-1][1] == i-1:
            runs[-1][1] = i
        else:
            runs.append([i, i])
    return runs


def _shortened(item, runs, count, rebuilt, least_m):
    """The item itself when nothing of it stands in the way, else its free pieces: the aft one keeps its name, the forward one is a new part."""
    if runs == [[0, count-1]]:
        return [item]
    pieces = [rebuilt(*run) for run in runs]
    names = [item['name'] if run[0] == 0 else f"{item['name']}_Fwd" for run in runs]
    return [piece | dict(name=name) for name, (piece, length) in zip(names, pieces) if length >= least_m]


def _end_bracket(s, rail, end, inward):
    grip = ct.add(rail['points'][end], ct.unit(inward), 0.05)
    angle = math.atan2(grip[2], grip[1])
    return rail | dict(name=f"{rail['name']}_End_Bracket", role='handrail bracket', radius=rail['radius']*0.7,
                       points=[ct.radial(grip[0], math.hypot(*grip[1:])+rail['radius'], angle), ct.radial(grip[0], trunk_r(s), angle)])


def _shorter_rod(s, taken, item):
    row, bracket = _along(*item['points']), 'bracket' in item['role']
    def rebuilt(i, j):
        return item | dict(points=[row[i], row[j]]), math.dist(row[i], row[j])
    pieces = _shortened(item, _free_runs(taken, [[p] for p in row]), len(row), rebuilt, 0.01 if bracket else 0.4)
    if bracket:
        return [p for p in pieces if p == item]
    cut_ends = [(p, end) for p in pieces for end in (0, 1) if p['points'][end] != item['points'][end]]
    return pieces+[_end_bracket(s, p, end, ct.sub(p['points'][1-end], p['points'][end])) for p, end in cut_ends]


def _shorter_band(taken, item):
    row, angles = _spread(*item['x'], 0.02), _spread(*item['phi'], 2.0)
    groups = [[ct.radial(x, r, math.radians(a)) for r in item['rho'] for a in angles] for x in row]
    if item['x'][1]-item['x'][0] > 1.0:
        def rebuilt(i, j):
            return item | dict(x=(row[i], row[j])), row[j]-row[i]
        return _shortened(item, _free_runs(taken, groups), len(row), rebuilt, 0.3)
    columns = [[ct.radial(x, r, math.radians(a)) for r in item['rho'] for x in row] for a in angles]
    def rebuilt(i, j):
        return item | dict(phi=(angles[i], angles[j])), angles[j]-angles[i]
    return _shortened(item, _free_runs(taken, columns), len(angles), rebuilt, 15.0)


def _solid_points(item):
    if item['shape'] in ('box', 'wbox'):
        centre, axes = item.get('world_centre') or item['centre'], item['axes']
        rows = [_spread(-size/2, size/2, 0.1) for size in item['size']]
        return [ct.add(ct.add(ct.add(centre, axes[0], a), axes[1], b), axes[2], c) for a in rows[0] for b in rows[1] for c in rows[2]]
    if item['shape'] == 'rod':
        return [p for a, b in zip(item['points'], item['points'][1:]) for p in _along(a, b)]
    if item['shape'] == 'rods':
        return [p for a, b in item['segments'] for p in _along(a, b)]
    return []


def past_ways(s, items):
    """Trunk fixtures and fit-out without what stands in the gallery's mouth or in the path of the airlock's door: shortened or left out."""
    if not (on('second_exit') or on('airlock_opening')):
        return items
    taken, out = taken_room(s), []
    for item in items:
        if item['shape'] == 'rod' and len(item['points']) == 2:
            out += _shorter_rod(s, taken, item)
        elif item['shape'] == 'xarc':
            out += _shorter_band(taken, item)
        elif not any(taken(p) for p in _solid_points(item)):
            out.append(item)
    return out


def patch_in_mouth(s, radius_m, x0, x1, low_deg, high_deg):
    if not on('second_exit'):
        return False
    taken = mouth_room(s, table()['gallery']['give_way_margin_m'])
    return any(taken(ct.radial(x, radius_m, math.radians(a))) for x in _spread(x0, x1) for a in _spread(low_deg, high_deg, 3.0))


def piece(name, role, material, shape, mover=None, kind='spine_way', **form):
    return dict(name=f'Spine_Way_{name}', role=role, material=material, shape=shape, mover=mover, kind=kind, **form)


def tube(a, b, clear, outer, **more):
    length = math.dist(a, b)
    return dict(a=a, b=b, profile=[(0.0, clear), (length, clear), (length, outer), (0.0, outer)], **more)


def mover(key, door, origin, axis, by, prop, turns=True, parent=None, span=(0.0, 1.0)):
    return dict(key=key, door=door, origin=tuple(origin), axis=ct.unit(axis), by=by, prop=prop, turns=turns, parent=parent, span=span)


def _ring(centre, normal, radius, parts=24):
    u, v = ct.frame(ct.unit(normal))
    return [ct.add(ct.add(centre, u, radius*math.cos(math.tau*k/parts)), v, radius*math.sin(math.tau*k/parts)) for k in range(parts+1)]


def _wheel(door, side, centre, normal, parent):
    hand = table()['hand']
    normal = ct.unit(normal)
    key = f'{door}_Wheel_{side}'
    middle = ct.add(centre, normal, -hand['wheel_pocket_m']/2)
    rim = _ring(middle, normal, hand['wheel_radius_m'])
    spokes = [(middle, rim[k]) for k in (0, 8, 16)]
    turn = mover(key, door, middle, normal, math.radians(hand['wheel_turn_deg']), 'latch', parent=parent)
    return [turn], [piece(key, 'hand wheel of the latches, worked from this side', 'EntryHandrail', 'rods', key, segments=list(zip(rim, rim[1:]))+spokes, radius=hand['wheel_rod_m'])]


def _pockets(*faces):
    """Hollows in a door's two faces that hold its hand wheels flush: cutters as (from, to, radius)."""
    hand = table()['hand']
    return [(ct.add(centre, ct.unit(normal), -hand['wheel_pocket_m']), ct.add(centre, ct.unit(normal), 0.1), hand['wheel_radius_m']+0.025) for centre, normal in faces]


def _hand_controls(door, side, point, normal, along):
    """Beside a door, on one side of it: the valve that lets the pressure level out, the pull that frees the latches from their drive, and a gauge."""
    hand = table()['hand']
    normal, along = ct.unit(normal), ct.unit(along)
    place = lambda shift, height: ct.add(ct.add(point, along, shift), normal, height)
    lever, pull = f'{door}_Valve_{side}', f'{door}_Override_{side}'
    disc = lambda shift, radius, height: dict(a=place(shift, 0.0), b=place(shift, height), radius=radius)
    movers = [mover(lever, door, place(-0.11, 0.03), normal, math.radians(hand['valve_turn_deg']), 'valve'),
              mover(pull, door, place(0.11, 0.02), normal, hand['override_pull_m'], 'override', turns=False)]
    tee = ct.cross(normal, along)
    end = place(0.11, 0.05)
    pieces = [piece(f'{door}_Valve_Body_{side}', 'valve that levels the pressure across the door', 'EntryFrame', 'disc', **disc(-0.11, 0.045, 0.03)),
              piece(lever, 'lever of the levelling valve, worked from this side', 'EntryHandrail', 'rods', lever,
                    segments=[(place(-0.11, 0.035), place(-0.11-hand['valve_lever_m'], 0.035))], radius=0.010),
              piece(f'{door}_Gauge_{side}', 'gauge: the pressure on the other side of the door', 'EntryPanel', 'disc', **disc(0.0, 0.04, 0.02)),
              piece(f'{door}_Override_Body_{side}', 'housing of the latch override', 'EntryFrame', 'disc', **disc(0.11, 0.035, 0.02)),
              piece(pull, 'pull that frees the latches from their drive, worked from this side', 'RefugeShield', 'rods', pull,
                    segments=[(place(0.11, 0.0), end), (ct.add(end, tee, -0.05), ct.add(end, tee, 0.05))], radius=0.009)]
    return movers, pieces


def _joined(*groups):
    return [m for movers, _ in groups for m in movers], [p for _, pieces in groups for p in pieces]


def _door_to_refuge(s):
    """Between refuge and lock: on the refuge's side, so the refuge's own air holds it shut. It carries the shield and folds flat on the wall."""
    e, q = second_exit(s), table()['lock_door']
    face = e['cavity']-q['seat_m']
    depth = q['leaf_thickness_m']+q['shield_m']
    hinge_angle, lean = math.radians(q['refuge_side_hinge_deg']), e['azimuth']-math.radians(q['refuge_side_hinge_deg'])
    hinge = ct.radial(face-depth/2, e['out']*math.cos(lean), hinge_angle)
    place = lambda x, aside=0.0: at(e['azimuth'], x, e['out'], aside)
    aside = table()['hand']['control_ring_m']+0.06
    outward = ct.radial(0.0, 1.0, e['azimuth'])
    fixed = [], [piece('Lock_Aft_Seat', 'seat of the lock door on the wall of the refuge', 'EntryFrame', 'revolve', **tube(place(face), place(e['cavity']), e['door_r'], e['leaf_r']))]
    leaf = ([mover('Lock_Aft_Leaf', 'Lock_Aft', hinge, outward_of(hinge_angle), -math.pi, 'open')],
            [piece('Lock_Aft_Leaf', 'door of the lock on the side of the refuge, with the storm shield', 'RefugeShield', 'disc', 'Lock_Aft_Leaf', a=place(face-depth), b=place(face), radius=e['leaf_r'],
                   cuts=_pockets((place(face-depth), (-1.0, 0.0, 0.0)), (place(face), (1.0, 0.0, 0.0))))])
    return _joined(fixed, leaf, _wheel('Lock_Aft', 'Refuge', place(face-depth), (-1.0, 0.0, 0.0), 'Lock_Aft_Leaf'), _wheel('Lock_Aft', 'Lock', place(face), (1.0, 0.0, 0.0), 'Lock_Aft_Leaf'),
                   _hand_controls('Lock_Aft', 'Refuge', place(e['cavity'], aside), (-1.0, 0.0, 0.0), outward), _hand_controls('Lock_Aft', 'Lock', place(e['aft'], aside-0.06), (1.0, 0.0, 0.0), outward))


def outward_of(angle):
    return ct.radial(0.0, 1.0, angle)


def _door_to_gallery(s):
    """Between lock and gallery: on the gallery's side, so the gallery's air holds it shut. Its hinge stands off the seat and parks it along the wall."""
    e, q, hand = second_exit(s), table()['lock_door'], table()['hand']
    face = e['vestibule']+q['seat_m']
    back, lift = face+q['leaf_thickness_m'], q['gallery_side_unseat_m']
    middle, parked_x, parked_aside = (face+back)/2+lift, e['vestibule']+q['gallery_side_parked_after_bulkhead_m'], q['gallery_side_parked_aside_m']
    hinge_aside = (parked_x+parked_aside-middle)/2
    hinge_x = parked_x-hinge_aside
    place = lambda x, aside=0.0: at(e['azimuth'], x, e['out'], aside)
    outward = outward_of(e['azimuth'])
    fixed = [], [piece('Lock_Fwd_Seat', 'seat of the lock door on the side of the gallery', 'EntryFrame', 'revolve', **tube(place(e['vestibule']), place(face), e['door_r'], e['leaf_r']))]
    leaf = ([mover('Lock_Fwd_Turn', 'Lock_Fwd', place(hinge_x, hinge_aside), outward, -math.pi/2, 'open', span=(0.1, 1.0)),
             mover('Lock_Fwd_Leaf', 'Lock_Fwd', place(hinge_x, hinge_aside), (1.0, 0.0, 0.0), lift, 'open', turns=False, parent='Lock_Fwd_Turn', span=(0.0, 0.1))],
            [piece('Lock_Fwd_Leaf', 'door of the lock on the side of the gallery', 'EntryHatch', 'disc', 'Lock_Fwd_Leaf', a=place(face), b=place(back), radius=e['leaf_r'], cuts=_pockets((place(face), (-1.0, 0.0, 0.0)), (place(back), (1.0, 0.0, 0.0))))])
    return _joined(fixed, leaf, _wheel('Lock_Fwd', 'Lock', place(face), (-1.0, 0.0, 0.0), 'Lock_Fwd_Leaf'), _wheel('Lock_Fwd', 'Gallery', place(back), (1.0, 0.0, 0.0), 'Lock_Fwd_Leaf'),
                   _hand_controls('Lock_Fwd', 'Lock', place(e['forward'], -hand['control_ring_m']), (-1.0, 0.0, 0.0), outward),
                   _hand_controls('Lock_Fwd', 'Gallery', place(e['vestibule'], -hand['control_ring_m']), (1.0, 0.0, 0.0), outward))


def way_over_open_refuge_door_m():
    return table()['refuge_door']['way_over_open_door_m'] if on('refuge_door') else 0.0


def refuge_port(s):
    port = next(p for p in ct.stationary(s) if p['role'] == 'REFUGE_PORT')
    return dict(x=port['points'][0][0], azimuth=math.atan2(port['points'][0][2], port['points'][0][1]), clear=port['hollow'])


def refuge_door_turn(s):
    """Hinge radius from the ship's axis, its angle from the port, and the turn that lays the door on the refuge's inner wall."""
    q, inner = table()['refuge_door'], hull_geometry.refuge(s)['inner']
    hinge_out, aside = q['seat_out_m']+q['leaf_thickness_m'], q['hinge_aside_m']
    reach, lean = math.hypot(hinge_out, aside), math.atan2(aside, hinge_out)
    wall_normal = lean+math.acos((inner+q['parked_off_wall_m'])/reach)
    return dict(hinge_out=hinge_out, aside=aside, turn=math.pi+wall_normal, lies_at=wall_normal-math.atan2(reach*math.sin(wall_normal-lean)-aside, inner))


def _door_to_trunk(s):
    """The refuge's own door at the trunk: inside the refuge, so the refuge's air holds it shut. It lies on the inner wall when open."""
    port, q, refuge = refuge_port(s), table()['refuge_door'], hull_geometry.refuge(s)
    turn, azimuth = refuge_door_turn(s), port['azimuth']
    place = lambda out, aside=0.0: at(azimuth, port['x'], out, aside)
    seat, back = q['seat_out_m'], q['seat_out_m']+q['leaf_thickness_m']
    outward = outward_of(azimuth)
    beside = math.radians(q['controls_aside_deg'])
    inner_cylinder = ((refuge['x0'], 0.0, 0.0), (refuge['x1'], 0.0, 0.0), refuge['inner'])
    fixed = [], [piece('Refuge_Door_Seat', 'raised seat of the refuge door round the port', 'EntryFrame', 'revolve', **tube(place(refuge['inner']-0.2), place(seat), port['clear'], q['coaming_outer_m']/2), cuts=[inner_cylinder])]
    leaf = ([mover('Refuge_Door_Leaf', 'Refuge_Door', place(turn['hinge_out'], turn['aside']), (1.0, 0.0, 0.0), turn['turn'], 'open')],
            [piece('Refuge_Door_Leaf', 'door of the refuge at the trunk', 'EntryHatch', 'disc', 'Refuge_Door_Leaf', a=place(seat), b=place(back), radius=q['leaf_m']/2,
                   cuts=_pockets((place(seat), ct.sub((0, 0, 0), outward)), (place(back), outward)))])
    return _joined(fixed, leaf, _wheel('Refuge_Door', 'Trunk', place(seat), ct.sub((0, 0, 0), outward), 'Refuge_Door_Leaf'), _wheel('Refuge_Door', 'Refuge', place(back), outward, 'Refuge_Door_Leaf'),
                   _hand_controls('Refuge_Door', 'Trunk', ct.radial(port['x'], trunk_r(s), azimuth+beside), ct.sub((0, 0, 0), outward_of(azimuth+beside)), (1.0, 0.0, 0.0)),
                   _hand_controls('Refuge_Door', 'Refuge', ct.radial(port['x'], refuge['inner'], azimuth-beside), outward_of(azimuth-beside), (1.0, 0.0, 0.0)))


def _door_to_airlock(s):
    """The wide opening's door: curved like the trunk wall, held shut by the trunk's air. It comes off its seat and turns round the trunk, level under thrust."""
    q, lock, x, r = table()['airlock_opening'], _airlock(s), airlock_x(s), trunk_r(s)
    azimuth, half = lock['theta'], q['leaf_m']/2
    outward, inward = outward_of(azimuth), ct.sub((0, 0, 0), outward_of(azimuth))
    through = lambda radius: (at(azimuth, x, 0.1), at(azimuth, x, 1.0), radius)
    ring_of = lambda inner, outer, width: tube((x-width, 0.0, 0.0), (x+width, 0.0, 0.0), inner, outer)
    face = r-q['seat_m']
    back = face-q['leaf_thickness_m']
    beside = azimuth+math.radians(q['controls_aside_deg'])
    fixed = [], [piece('Airlock_Door_Seat', 'seat of the door to the airlock on the wall of the trunk', 'EntryFrame', 'revolve', **ring_of(face, r, half+0.1), keeps=[through(half)], cuts=[through(q['clear_m']/2)])]
    leaf = ([mover('Airlock_Door_Turn', 'Airlock_Door', (x, 0.0, 0.0), (1.0, 0.0, 0.0), math.radians(q['turn_deg']), 'open', span=(0.1, 1.0)),
             mover('Airlock_Door_Leaf', 'Airlock_Door', (x, 0.0, 0.0), inward, q['unseat_m'], 'open', turns=False, parent='Airlock_Door_Turn', span=(0.0, 0.1))],
            [piece('Airlock_Door_Leaf', 'door between trunk and airlock, curved like the trunk', 'EntryHatch', 'revolve', 'Airlock_Door_Leaf', **ring_of(back, face, half+0.1), keeps=[through(half)],
                   cuts=_pockets((at(azimuth, x, back), inward), (at(azimuth, x, face), outward)))])
    chamber = at(azimuth, lock['x'], airlock_room()['inner_bulkhead_r_m'])
    return _joined(fixed, leaf, _wheel('Airlock_Door', 'Trunk', at(azimuth, x, back), inward, 'Airlock_Door_Leaf'), _wheel('Airlock_Door', 'Airlock', at(azimuth, x, face), outward, 'Airlock_Door_Leaf'),
                   _hand_controls('Airlock_Door', 'Trunk', ct.radial(x, r, beside), ct.sub((0, 0, 0), outward_of(beside)), (1.0, 0.0, 0.0)),
                   _hand_controls('Airlock_Door', 'Airlock', ct.add(chamber, at(azimuth, 0.0, 0.0, 1.0), table()['hand']['control_ring_m']), outward, (1.0, 0.0, 0.0)))


def _gallery_frames(s):
    return ct.tube_frames(gallery_line(s), at(second_exit(s)['azimuth'], 0.0, 0.0, 1.0))


def _shells(s):
    e, w, lock, gallery = second_exit(s), wall_m(s), table()['lock'], table()['gallery']
    place = lambda x, out=e['out']: at(e['azimuth'], x, out)
    spine, trunk_skin = layout.spine_core(s)[2], trunk_r(s)+w
    whole = lambda radius: ((e['cavity'], 0.0, 0.0), (e['on_axis']+3.0, 0.0, 0.0), radius)
    plate = lambda x0, x1, hole: tube(place(x0), place(x1), hole, e['lock_r'])
    out = [piece('Lock_Frame', 'frame of the lock door through the storm shield', 'EntryFrame', 'revolve', **tube(place(e['cavity']), place(e['aft']-lock['bulkhead_m']), e['door_r'], e['door_r']+w)),
           piece('Lock_Shell', 'wall of the lock and its vestibule', 'CrewPassage', 'revolve', kind='spine_way_shell',
                 **tube(place(e['aft']-lock['bulkhead_m']), place(e['end']+lock['bulkhead_m']), e['lock_r'], e['lock_r']+w)),
           piece('Lock_Bulkhead_Aft', 'end wall of the lock toward the refuge', 'EntryFrame', 'revolve', **plate(e['aft']-lock['bulkhead_m'], e['aft'], e['door_r'])),
           piece('Lock_Bulkhead_Fwd', 'end wall of the lock toward the gallery', 'EntryFrame', 'revolve', **plate(e['forward'], e['vestibule'], e['door_r'])),
           piece('Vestibule_End', 'end wall of the vestibule', 'EntryFrame', 'revolve', **plate(e['end'], e['end']+lock['bulkhead_m'], e['gallery_r']+w)),
           piece('Gallery_Shell', 'wall of the gallery back into the trunk', 'CrewPassage', 'mitred', kind='spine_way_shell', frames=_gallery_frames(s), clear=e['gallery_r'], outer=e['gallery_r']+w, cuts=[whole(trunk_skin)])]
    _, bend, stop = gallery_line(s)
    out.append(piece('Gallery_Collar', 'collar that carries the spine\'s load round the gallery\'s mouth', 'EntryFrame', 'revolve',
                     **tube(bend, stop, e['gallery_r']+w, e['gallery_r']+w+gallery['collar_m']), cuts=[whole(spine)], keeps=[whole(spine+gallery['collar_height_m'])]))
    shell = (place(e['aft']-1.0), place(e['end']+1.0), e['lock_r']+w)
    for name, x in (('Aft', e['aft']+lock['saddle_from_ends_m']), ('Fwd', e['end']-lock['saddle_from_ends_m'])):
        out.append(piece(f'Saddle_{name}', 'foot of the lock on the spine', 'EntryFrame', 'disc', a=place(x, spine-0.1), b=place(x, e['out']), radius=lock['saddle_radius_m'], cuts=[whole(spine), shell]))
    return out


def _fittings(s):
    """Rungs on one side, a rail on the other, both out of the plane in which a body has to turn; lights between them."""
    e, q = second_exit(s), table()['fittings']
    outward = (0.0, 1.0)
    runs = {'Lock': ((e['aft'], e['out']), (e['forward'], e['out']), e['lock_r']), 'Vestibule': ((e['vestibule'], e['out']), (e['end'], e['out']), e['lock_r']),
            'Gallery': ((e['bend'], e['out']), (e['mouth'], layout.spine_core(s)[2]), e['gallery_r'])}
    out = []
    for name, (start, end, radius) in runs.items():
        length = math.dist(start, end)
        way = tuple((b-a)/length for a, b in zip(start, end))
        normal = (-way[1], way[0]) if name == 'Gallery' else outward
        place = lambda t, up=0.0, aside=0.0: at(e['azimuth'], start[0]+way[0]*t+normal[0]*up, start[1]+way[1]*t+normal[1]*up, aside)
        side, first, last = radius-q['stand_off_m'], 0.25, length-0.2
        count = math.floor((last-first)/q['rung_pitch_m'])
        half = q['rung_m']/2
        reach = math.sqrt(radius**2-half**2)
        steps = [first+i*q['rung_pitch_m'] for i in range(count+1)]
        rungs = [seg for t in steps for seg in ((place(t, -half, -side), place(t, half, -side)), (place(t, -half, -side), place(t, -half, -reach)), (place(t, half, -side), place(t, half, -reach)))]
        out.append(piece(f'{name}_Rungs', 'rungs for climbing under thrust', 'EntryHandrail', 'rods', segments=rungs, radius=q['rod_radius_m']))
        if name != 'Vestibule':
            rail = [(place(first, 0.0, side), place(last, 0.0, side))]+[(place(t, 0.0, side), place(t, 0.0, radius)) for t in (first, (first+last)/2, last)]
            out.append(piece(f'{name}_Rail', 'hand rail, and under thrust the rail for the fall arrest', 'EntryHandrail', 'rods', segments=rail, radius=q['rod_radius_m']))
        along, across, high = q['light_m']
        for k in range(max(1, round(length/q['light_pitch_m']))):
            t, angle = length*(k+0.5)/max(1, round(length/q['light_pitch_m'])), math.radians(-45.0)
            up, aside = math.cos(angle), math.sin(angle)
            axes = (tuple(ct.sub(place(1.0), place(0.0))), tuple(ct.sub(place(0.0, -aside, up), place(0.0))), tuple(ct.sub(place(0.0, up, aside), place(0.0))))
            out.append(piece(f'{name}_Light_{k+1}', 'light strip', 'EntryLight', 'box', centre=place(t, (radius-high/2-0.004)*up, (radius-high/2-0.004)*aside), axes=axes, size=(along, across, high)))
    return out


def moving_and_fixed(s, switch):
    if switch == 'refuge_door':
        return _door_to_trunk(s)
    if switch == 'airlock_opening':
        return _door_to_airlock(s)
    movers, pieces = _joined(_door_to_refuge(s), _door_to_gallery(s))
    return movers, _shells(s)+_fittings(s)+pieces


def doors(s):
    """What holds each door shut and on which side its leaf lies, as unit directions in the vehicle frame: the push of the air that seats it."""
    lock, port = _airlock(s), refuge_port(s)
    size = table()['lock_door']['leaf_m']
    return {'Lock_Aft': dict(switch='second_exit', between=('refuge', 'lock'), seated_by='refuge', push=(1.0, 0.0, 0.0), leaf_m=size),
            'Lock_Fwd': dict(switch='second_exit', between=('lock', 'gallery'), seated_by='gallery', push=(-1.0, 0.0, 0.0), leaf_m=size),
            'Refuge_Door': dict(switch='refuge_door', between=('trunk', 'refuge'), seated_by='refuge', push=ct.sub((0, 0, 0), outward_of(port['azimuth'])), leaf_m=table()['refuge_door']['leaf_m']),
            'Airlock_Door': dict(switch='airlock_opening', between=('trunk', 'airlock'), seated_by='trunk', push=outward_of(lock['theta']), leaf_m=table()['airlock_opening']['leaf_m'])}


def moved(movers, key, state, point):
    """Where a point of a closed door stands for the given openings of its controls."""
    by_key = {m['key']: m for m in movers}
    while key:
        m = by_key[key]
        low, high = m['span']
        share = min(1.0, max(0.0, (state.get(m['prop'], 0.0)-low)/(high-low)))*m['by']
        if m['turns']:
            r = ct.sub(point, m['origin'])
            k, c, n = m['axis'], math.cos(share), math.sin(share)
            across = ct.cross(k, r)
            point = ct.add(m['origin'], tuple(c*a+n*b+(1-c)*ct.dot(k, r)*d for a, b, d in zip(r, across, k)))
        else:
            point = ct.add(point, m['axis'], share)
        key = m['parent']
    return point
